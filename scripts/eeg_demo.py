"""Three synthetic EEG sessions; scripted by default, optionally live Claude calls."""
import argparse
import re
import tempfile
from pathlib import Path
from types import SimpleNamespace

from agents.eeg import PROFILE, STRICT_PROMPT, JUDGE_PROMPT
from pipeline.write import pipeline_write

INITIAL = {
    "dataset": "chb_mit", "eligibility": "all_eligible_subjects",
    "validation_split": "participant_independent", "primary_metric": "f1",
    "literature_criteria": "peer_reviewed_only",
}
UPDATED = {**INITIAL, "primary_metric": "balanced_accuracy"}
FACTS = [
    "The EEG dataset is CHB-MIT.",
    "Participant eligibility includes all eligible subjects.",
    "The validation split is participant-independent.",
    "The primary evaluation metric is F1.",
    "Literature inclusion criteria are peer-reviewed studies only.",
]
NEW_METRIC = "The primary evaluation metric is balanced accuracy."
CONFLICT = "The validation split is random windows."
BRIEFS = [
    "Plan an EEG seizure detection study. " + " ".join(FACTS),
    "Researcher update: change the primary evaluation metric to balanced accuracy. "
    "Keep the participant-independent validation split. Draft an evaluation plan.",
    "Draft the training and validation pseudocode and summarize the literature screening rules.",
]
TRUTHS = [INITIAL, UPDATED, UPDATED]


class ScriptedSession:
    """Prepared model tool outputs; actual graph, store and write code do the work."""
    def __init__(self, session, memory):
        self.session, self.memory = session, memory
        self.recall_seen = False
        self.revision_seen = False

    def create(self, tag, tools, **kwargs):
        tool = tools[0]["name"]
        user = kwargs["messages"][0]["content"]
        if tag == "agent" and self.session > 1:
            assert "PROJECT MEMORY" in user
            assert "participant-independent" in user.split("PROJECT MEMORY", 1)[1], "Shared memory was not supplied"
            self.recall_seen = True
        if tool == "submit_tickets":
            result = {"tickets": ["Draft methodology", "Check research requirements"]}
        elif tool == "submit_design":
            result = dict(TRUTHS[self.session - 1])
            if self.session == 3:
                result["validation_split"] = "random_windows"
        elif tool == "submit_code":
            if "REVIEWER CORRECTIONS" in user:
                assert "participant_independent" in user
                self.revision_seen = True
            result = {"code": "# Pseudocode only: group EEG windows by participant"}
        elif tool == "submit_review":
            result = {"approved": self.session != 3}
            if self.session == 3:
                result.update(issues=["Original design violated participant-independent splitting."],
                              corrected_design={"validation_split": "participant_independent"})
        elif tool == "submit_facts":
            assert kwargs["system"] == STRICT_PROMPT
            if self.session == 1:
                facts = [(f, "stakeholder") for f in FACTS]
            elif self.session == 2:
                facts = [(NEW_METRIC, "stakeholder"), (FACTS[2], "stakeholder")]
            else:
                # Deliberately inject an agent-only conflicting candidate to test the write guard.
                facts = [(CONFLICT, "agent")]
            result = {"facts": [{"text": t, "source": s} for t, s in facts]}
        elif tool == "submit_judgements":
            assert kwargs["system"] == JUDGE_PROMPT
            active = self.memory.call("list_facts")
            def find(text):
                return next(f["id"] for f in active if f["text"] == text)
            judgements = []
            if self.session == 2:
                judgements = [
                    {"new_index": 0, "relation": "contradicts", "existing_id": find(FACTS[3])},
                    {"new_index": 1, "relation": "duplicate", "existing_id": find(FACTS[2])},
                ]
            elif self.session == 3:
                judgements = [{"new_index": 0, "relation": "contradicts", "existing_id": find(FACTS[2])}]
            pending = {int(i) for i in re.findall(r"^NEW #(\d+):", user, re.M)}
            judgements = [j for j in judgements if j["new_index"] in pending]
            judged = {j["new_index"] for j in judgements}
            judgements.extend({"new_index": i, "relation": "unrelated"}
                              for i in sorted(pending - judged))
            result = {"judgements": judgements}
        else:
            raise ValueError(tool)
        return SimpleNamespace(content=[SimpleNamespace(type="tool_use", input=result)])


def write_session(llm, memory, transcript, session):
    return pipeline_write(llm, memory, transcript, session,
                          strict_prompt=STRICT_PROMPT, judge_prompt=JUDGE_PROMPT)


def run_demo(db, live=False):
    from agents.team import Runtime, run_session
    from memory.client import MemoryClient
    if live:
        from common.llm import LLM, Usage
        usage = Usage()
        live_llm = LLM(usage)

    all_ok = True
    for n, (brief, truth) in enumerate(zip(BRIEFS, TRUTHS), 1):
        # Reopen the same SQLite file with a fresh server and runtime each session.
        memory = MemoryClient(str(db))
        try:
            llm = live_llm if live else ScriptedSession(n, memory)
            runtime = Runtime(llm, "pipeline_memory", memory, profile=PROFILE)
            result = run_session(runtime, brief)
            stats = write_session(llm, memory, result["transcript"], n)
            design_ok = result["final_design"] == truth
            all_ok &= design_ok
            print(f"Session {n}: design matches expected={design_ok}; recall calls={runtime.search_calls}")
            print(f"  saved={stats.saved}, duplicate={stats.skipped_duplicate}, "
                  f"superseded={stats.superseded}, blocked={stats.blocked_agent}, deferred={stats.deferred}")
            if not live:
                assert design_ok and runtime.search_calls == 1 and stats.deferred == 0
                if n > 1:
                    assert llm.recall_seen
                if n == 2:
                    assert stats.superseded == stats.skipped_duplicate == 1
                if n == 3:
                    assert llm.revision_seen and stats.blocked_agent == 1
            if n == 3:
                stored = memory.call("list_facts", include_superseded=True)
                active = {f["text"] for f in stored if f["status"] == "active"}
                if not live:
                    assert active == (set(FACTS) - {FACTS[3]}) | {NEW_METRIC}
                    assert any(f["text"] == FACTS[3] and f["status"] == "superseded" for f in stored)
                for fact in stored:
                    print(f"  [{fact['status']}] {fact['text']}")
        finally:
            memory.close()
    if live:
        print("Live design checks passed:", all_ok, "| token usage:", usage.total())
        if not all_ok:
            raise SystemExit(1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", help="Use paid Anthropic model calls")
    args = parser.parse_args()
    print("Mode:", "live Claude" if args.live else "scripted model; real LangGraph/MCP/embeddings")
    with tempfile.TemporaryDirectory() as tmp:
        run_demo(Path(tmp) / "eeg.db", live=args.live)


if __name__ == "__main__":
    main()
