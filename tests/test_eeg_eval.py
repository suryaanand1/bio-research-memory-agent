"""Offline tests for the four-mode EEG evaluation wiring, not model accuracy."""
from collections import Counter
from types import SimpleNamespace
import pytest

from agents.eeg import FIELDS, PROFILE, STRICT_PROMPT, JUDGE_PROMPT
from eval import run_eval as runner
from eval.eeg_cases import DISPLAY, PATTERNS
from eval.scenarios import make_scenarios
from eval.scoring import design_score, ever_true, label_fact, conflict_ok
from eval.report import unit_metrics


def test_eeg_splits_and_ground_truth():
    cases = make_scenarios(profile="eeg")
    assert cases == make_scenarios(profile="eeg")
    assert len({tuple(s["truths"][0].values()) for s in cases}) == 20
    assert Counter(s["set"] for s in cases) == {"dev": 8, "test": 12}
    assert Counter(s["kind"] for s in cases if s["set"] == "test") == {
        "stable": 4, "change": 4, "change_noise": 4,
    }
    for s in cases:
        assert len(s["briefs"]) == len(s["truths"]) == 6
        assert all(set(t) == set(FIELDS) for t in s["truths"])
        assert all(DISPLAY[v] in s["briefs"][0] for v in s["truths"][0].values())
        if s["change"]:
            c = s["change"]
            assert s["truths"][0][c["field"]] == c["old"]
            assert all(t[c["field"]] == c["new"] for t in s["truths"][1:])
            assert DISPLAY[c["new"]] in s["briefs"][1]
        else:
            assert all(t == s["truths"][0] for t in s["truths"])


@pytest.mark.parametrize("field", FIELDS)
def test_eeg_fact_labels(field):
    truth = {f: v[0] for f, v in FIELDS.items()}
    ev = {f: {v} for f, v in truth.items()}
    old, new = FIELDS[field]
    kw = {"fields": FIELDS, "patterns": PATTERNS}
    assert label_fact(DISPLAY[old], truth, ev, **kw) == "current"
    assert label_fact(DISPLAY[new], truth, ev, **kw) == "wrong"
    updated = {**truth, field: new}
    ev[field].add(new)
    assert label_fact(DISPLAY[old], updated, ev, **kw) == "stale"
    assert label_fact(DISPLAY[new], updated, ev, **kw) == "current"
    assert label_fact(f"Replaced {DISPLAY[old]} with {DISPLAY[new]}", updated, ev, **kw) == "current"
    assert label_fact(f"{DISPLAY[new]} replacing the earlier {DISPLAY[old]}", updated, ev, **kw) == "current"
    assert label_fact(f"{DISPLAY[new]} and {DISPLAY[old]}", updated, ev, **kw) == "stale"
    assert label_fact(f"{DISPLAY[new]} replacing {DISPLAY[old]}. Use {DISPLAY[old]}.", updated, ev, **kw) == "stale"
    assert design_score(updated, truth)["wrong_fields"] == [field]
    ch = {"change": {"old": old, "new": new}}
    assert conflict_ok(ch, [{"text": DISPLAY[old], "status": "superseded"},
                            {"text": DISPLAY[new], "status": "active"}], patterns=PATTERNS)
    replacement = {"text": f"{DISPLAY[new]} replacing the earlier {DISPLAY[old]}", "status": "active"}
    assert conflict_ok(ch, [replacement, {"text": DISPLAY[old], "status": "superseded"}], patterns=PATTERNS)
    assert not conflict_ok(ch, [replacement, {"text": DISPLAY[old], "status": "active"}], patterns=PATTERNS)
    assert not conflict_ok(ch, [{"text": DISPLAY[new], "status": "superseded"}], patterns=PATTERNS)
    assert not conflict_ok(ch, [{"text": DISPLAY[old], "status": "active"},
                                {"text": DISPLAY[new], "status": "active"}], patterns=PATTERNS)


@pytest.mark.parametrize("mode", runner.MODES)
def test_four_mode_runner_routes_eeg_profile(monkeypatch, mode):
    seen = []
    truth = {f: v[0] for f, v in FIELDS.items()}
    cases = make_scenarios(profile="eeg")
    case = cases[0]

    class ScriptedLLM:
        def __init__(self, usage):
            self.usage = usage

        def create(self, tag, **kwargs):
            self.usage.add(tag, 10, 2)
            tool = kwargs["tools"][0]["name"]
            seen.append((tool, kwargs["system"], kwargs["messages"][0]["content"]))
            if tool == "submit_design":
                assert kwargs["tools"][0]["input_schema"]["required"] == list(FIELDS)
            payloads = {
                "submit_tickets": {"tickets": ["Plan analysis"]},
                "submit_design": truth,
                "submit_code": {"code": "# sketch"},
                "submit_review": {"approved": True},
                "submit_facts": {"facts": []},
            }
            return SimpleNamespace(content=[SimpleNamespace(type="tool_use", input=payloads[tool])])

    class StubMemory:
        def __init__(self, _path): pass
        def call(self, tool, **kwargs):
            if tool == "search_facts":
                assert kwargs["queries"] == PROFILE["queries"]
            return []
        def close(self): pass

    monkeypatch.setattr(runner, "LLM", ScriptedLLM)
    monkeypatch.setattr(runner, "MemoryClient", StubMemory)
    run = runner.run_unit(case, mode, 0, profile="eeg")
    assert run["profile"] == "eeg" and len(run["sessions"]) == 6
    assert all(s["search_calls"] == int(mode.endswith("memory") and mode != "no_memory")
               for s in run["sessions"])
    assert any("PROJECT HISTORY (previous sessions)" in user for _, _, user in seen) == (mode == "full_context")
    assert any("PROJECT MEMORY (recalled" in user for _, _, user in seen) == (mode in ("naive_memory", "pipeline_memory"))
    assert any(system == STRICT_PROMPT for _, system, _ in seen) == (mode == "pipeline_memory")
    assert any("List every fact" in system for _, system, _ in seen) == (mode == "naive_memory")
    assert unit_metrics(run)["tokens_total"] > 0
    assert len(ever_true(case, 2)) == len(FIELDS)


def test_paired_report_refuses_incomplete_or_mixed_runs():
    from eval.report import paired_ids
    rows = [{"scenario": "eeg-s00", "mode": m, "rep": 0, "profile": "eeg",
             "set": "dev", "model": "same"} for m in runner.MODES]
    assert paired_ids(rows) == ["eeg-s00"]
    with pytest.raises(ValueError, match="Incomplete"):
        paired_ids(rows[:-1])
    with pytest.raises(ValueError, match="Duplicate"):
        paired_ids(rows + rows[:1])
    with pytest.raises(ValueError, match="one profile"):
        paired_ids(rows + [{**rows[0], "set": "test"}])


@pytest.mark.parametrize("text,new,old", [
    ("Dataset: CHB-MIT is the EEG recordings source, replacing the earlier TUH EEG corpus choice.", "chb_mit", "tuh"),
    ("The primary evaluation metric is balanced accuracy, replacing the earlier F1 score.", "balanced_accuracy", "f1"),
    ("Switch from F1 to balanced accuracy.", "balanced_accuracy", "f1"),
    ("F1 was superseded by balanced accuracy.", "balanced_accuracy", "f1"),
])
def test_directional_replacement_examples(text, new, old):
    from eval.scoring import asserted_values
    assert asserted_values(text, (new, old), PATTERNS) == {new}
    scenario = {"change": {"new": new, "old": old}}
    assert conflict_ok(scenario, [{"text": text, "status": "active"}], patterns=PATTERNS)
    assert not conflict_ok(scenario, [{"text": text, "status": "superseded"}], patterns=PATTERNS)
    assert not conflict_ok(scenario, [{"text": text, "status": "active"},
                                     {"text": DISPLAY[old], "status": "active"}], patterns=PATTERNS)
