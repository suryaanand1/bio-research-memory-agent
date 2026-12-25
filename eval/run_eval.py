"""Run scenarios in four modes and log everything to a JSONL file (resumable).

modes:
  no_memory        each session starts blank (only the current brief)
  full_context     prompt-passing baseline: all earlier sessions' transcripts are pasted into every agent prompt
  naive_memory     MCP memory, write everything extracted as-is, no dedupe/supersede
  pipeline_memory  MCP memory + extraction filter + dedupe + supersede-on-conflict
"""
import argparse
import json
import os
import tempfile
import threading
import time
import traceback
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

from common.llm import LLM, Usage, MODEL, PROVIDER
from agents.team import Runtime, run_session
from memory.client import MemoryClient
from pipeline.write import naive_write, pipeline_write
from eval.scenarios import make_scenarios
from eval.scoring import design_score, ever_true, label_all, conflict_ok, SCORING_VERSION

MODES = ["no_memory", "full_context", "naive_memory", "pipeline_memory"]
_lock = threading.Lock()


def run_unit(sc, mode, rep, profile="software"):
    score_args, write_args, naive_args, agent_profile = {}, {}, {}, None
    if profile == "eeg":
        from agents.eeg import PROFILE, STRICT_PROMPT, JUDGE_PROMPT
        from eval.eeg_cases import FIELDS, PATTERNS
        agent_profile = PROFILE
        score_args = {"fields": FIELDS, "patterns": PATTERNS}
        write_args = {"strict_prompt": STRICT_PROMPT, "judge_prompt": JUDGE_PROMPT}
        naive_args = {"lax_prompt": "List every fact stated in this session record as short standalone sentences (research decisions, people, dates, tasks, anything)."}
    started = time.monotonic()
    usage = Usage()
    llm = LLM(usage)
    mem = None
    tmp = tempfile.TemporaryDirectory()
    history, sessions = "", []
    try:
        if mode in ("naive_memory", "pipeline_memory"):
            mem = MemoryClient(os.path.join(tmp.name, "mem.db"))
        rt = Runtime(llm, mode, mem, profile=agent_profile)
        for s, (brief, truth) in enumerate(zip(sc["briefs"], sc["truths"]), 1):
            rt.retrieved, rt.search_calls = [], 0
            before = usage.total()
            res = run_session(rt, brief, history if mode == "full_context" else "")
            mid = usage.total()
            sc_ = design_score(res["final_design"], truth)
            arch = design_score(res["architect_design"], truth)
            rec = {"session": s, "final_design": res["final_design"], "truth": truth,
                   "violations": sc_["violations"], "wrong_fields": sc_["wrong_fields"], "success": sc_["success"],
                   "architect_violations": arch["violations"], "search_calls": rt.search_calls,
                   "retrieved_n": len(rt.retrieved),
                   "retrieved_labels": label_all(rt.retrieved, truth, ever_true(sc, s), **score_args),
                   "agent_tokens": {"in": mid["in"] - before["in"], "out": mid["out"] - before["out"]}}
            w = None
            if mode == "naive_memory":
                w = naive_write(llm, mem, res["transcript"], s, **naive_args)
            elif mode == "pipeline_memory":
                w = pipeline_write(llm, mem, res["transcript"], s, **write_args)
            after = usage.total()
            rec["pipeline_tokens"] = {"in": after["in"] - mid["in"], "out": after["out"] - mid["out"]}
            if w:
                rec["write"] = {k: getattr(w, k) for k in ("extracted", "saved", "skipped_duplicate", "superseded", "blocked_agent", "deferred", "judge_calls")}
            sessions.append(rec)
            history += f"\n=== SESSION {s} ===\n{res['transcript']}\n"
        store = mem.call("list_facts", include_superseded=True) if mem else []
        final_truth = sc["truths"][-1]
        active = [f for f in store if f["status"] == "active"]
        out = {"key": f"{sc['id']}|{mode}|{rep}", "scenario": sc["id"], "set": sc["set"], "kind": sc["kind"],
               "mode": mode, "rep": rep, "profile": profile, "model": MODEL, "provider": PROVIDER, "scoring_version": SCORING_VERSION, "sessions": sessions, "usage": usage.by_tag,
               "store_total": len(store), "store_active": len(active),
               "store_active_labels": label_all(active, final_truth, ever_true(sc, len(sc["briefs"])), **score_args),
               "conflict_ok": conflict_ok(sc, store, **({"patterns": score_args["patterns"]} if score_args else {})) if mem else None,
               "store": store, "elapsed_seconds": round(time.monotonic() - started, 3)}
        return out
    finally:
        if mem:
            mem.close()
        tmp.cleanup()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--profile", default="software", choices=["software", "eeg"])
    ap.add_argument("--dry-run", action="store_true", help="list units without making model calls")
    ap.add_argument("--set", default="dev", choices=["dev", "test", "all"])
    ap.add_argument("--modes", default=",".join(MODES))
    ap.add_argument("--reps", type=int, default=1)
    ap.add_argument("--limit", type=int, default=0, help="only first N scenarios of the set")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    scs = [s for s in make_scenarios(profile=a.profile) if a.set == "all" or s["set"] == a.set]
    if a.limit:
        scs = scs[:a.limit]
    modes = a.modes.split(",")
    if len(set(modes)) != len(modes) or any(m not in MODES for m in modes):
        ap.error("invalid or duplicate mode")
    if a.reps < 1 or a.workers < 1 or a.limit < 0:
        ap.error("reps and workers must be positive; limit must be nonnegative")
    done = set()
    if os.path.exists(a.out):
        with open(a.out) as f:
            records = [json.loads(l) for l in f if l.strip()]
        if any(r.get("profile", "software") != a.profile or r.get("model", MODEL) != MODEL or r.get("provider", "anthropic") != PROVIDER or r.get("scoring_version", "legacy") != SCORING_VERSION for r in records):
            ap.error("existing output contains a different profile, model, provider or scoring version")
        done = {r["key"] for r in records}
    units = [(sc, m, r) for r in range(a.reps) for sc in scs for m in modes
             if f"{sc['id']}|{m}|{r}" not in done]
    print(f"{len(units)} units to run ({len(done)} already done)", flush=True)
    if a.dry_run:
        print(f"Profile: {a.profile}; model: {MODEL}; provider: {PROVIDER}; scenarios: {[s['id'] for s in scs]}; modes: {modes}")
        return
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    n = 0
    failures = 0
    with ThreadPoolExecutor(a.workers) as ex:
        futs = {ex.submit(run_unit, *u, profile=a.profile): u for u in units}
        for fut in as_completed(futs):
            sc, m, r = futs[fut]
            try:
                res = fut.result()
                with _lock, open(a.out, "a") as f:
                    f.write(json.dumps(res) + "\n")
                n += 1
                print(f"[{n}/{len(units)}] {sc['id']} {m} rep{r} ok", flush=True)
            except Exception:
                failures += 1
                print(f"[FAIL] {sc['id']} {m} rep{r}\n{traceback.format_exc()[-600:]}", flush=True)

    if failures:
        raise SystemExit(f"{failures} units failed; output is incomplete. Resume with the same configuration.")


if __name__ == "__main__":
    main()

