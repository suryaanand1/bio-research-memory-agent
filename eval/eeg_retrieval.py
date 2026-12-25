"""Evaluate the actual local fact store against a token-overlap baseline."""
import argparse
import json
import platform
import re
import tempfile
import time
from collections import defaultdict
from importlib.metadata import version
from pathlib import Path
from statistics import median

from memory.store import FactStore

CASES = Path(__file__).with_name("eeg_retrieval_cases.json")
K = 3
MIN_SCORE = 0.45
REPEATS = 3
STOP = set("a an and are as at be by do for from how in is it of on or the to used use was what when which with".split())


def tokens(text):
    return set(re.findall(r"[a-z0-9]+", text.lower())) - STOP


def keyword_search(store, query, history):
    terms = tokens(query)
    scored = []
    for fact in store.all(include_superseded=history):
        overlap = len(terms & tokens(fact["text"]))
        if overlap:
            scored.append((overlap, fact))
    return [f for _, f in sorted(scored, key=lambda pair: (-pair[0], pair[1]["id"]))[:K]]


def populate(store, cases):
    ids = {key: store.save(text, session=1) for key, text in cases["initial"].items()}
    for previous, (key, text) in cases["updates"].items():
        ids[key] = store.supersede(ids[previous], text, session=2)
    return ids


def summarize(rows):
    n = len(rows)
    return {
        "queries": n,
        "top1": sum(row["rank"] == 1 for row in rows),
        "recall_at_3": sum(row["rank"] is not None for row in rows),
        "empty": sum(not row["retrieved"] for row in rows),
        "median_latency_ms": round(median(t for row in rows for t in row["latency_ms"]), 3),
        "stale_exposures_active": sum(row["stale_exposure"] for row in rows),
    }


def evaluate(store, cases, ids):
    lookup = {i: key for key, i in ids.items()}
    methods = {
        "semantic": lambda q, h: store.search(q, k=K, min_score=MIN_SCORE, include_superseded=h),
        "keyword": lambda q, h: keyword_search(store, q, h),
    }
    results = defaultdict(list)
    # Warm both paths before measuring; no model construction or corpus indexing in timings.
    for search in methods.values():
        search("EEG research", False)
    for item in cases["queries"]:
        history = item["scope"] == "history"
        for name, search in methods.items():
            times = []
            for _ in range(REPEATS):
                start = time.perf_counter_ns()
                hits = search(item["query"], history)
                times.append((time.perf_counter_ns() - start) / 1_000_000)
            retrieved = [lookup[h["id"]] for h in hits]
            results[name].append({
                **item, "retrieved": retrieved,
                "rank": retrieved.index(item["target"]) + 1 if item["target"] in retrieved else None,
                "stale_exposure": not history and any(h["status"] == "superseded" for h in hits),
                "latency_ms": [round(t, 4) for t in times],
            })
    return dict(results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("results/eeg_retrieval.json"))
    args = parser.parse_args()
    cases = json.loads(CASES.read_text())
    with tempfile.TemporaryDirectory() as directory:
        store = FactStore(str(Path(directory) / "benchmark.db"))
        try:
            ids = populate(store, cases)
            results = evaluate(store, cases, ids)
            corpus = store.all()
        finally:
            store.db.close()
    groups = list(dict.fromkeys(item["group"] for item in cases["queries"]))
    report = {
        "model": "BAAI/bge-small-en-v1.5",
        "environment": {
            "python": platform.python_version(), "platform": platform.platform(),
            "machine": platform.machine(), "fastembed": version("fastembed"),
            "onnxruntime": version("onnxruntime"), "numpy": version("numpy"),
        },
        "settings": {"k": K, "semantic_min_score": MIN_SCORE, "timing_repeats": REPEATS,
                     "active_facts": sum(f["status"] == "active" for f in corpus),
                     "superseded_facts": sum(f["status"] == "superseded" for f in corpus)},
        "summary": {method: summarize(rows) for method, rows in results.items()},
        "by_group": {
            method: {group: summarize([row for row in rows if row["group"] == group])
                     for group in groups} for method, rows in results.items()
        },
        "queries": results,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report["summary"], indent=2))


if __name__ == "__main__":
    main()
