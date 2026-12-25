"""Offline EEG checks: real SQLite and write pipeline, deterministic test embeddings/LLM."""
import importlib.util
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

from agents.eeg import PROFILE
from memory.store import FactStore
from scripts.eeg_demo import (
    FACTS, NEW_METRIC, CONFLICT, BRIEFS, TRUTHS, ScriptedSession, write_session,
)


def fake_embed(texts):
    """One vector per decision field; does not test semantic model quality."""
    keys = ["dataset", "eligibility", "validation split", "metric", "literature"]
    return np.array([[float(key in t.lower()) for key in keys] for t in texts], dtype=np.float32)


class LocalMemory:
    """Test adapter for the actual store, isolating storage from MCP transport."""
    def __init__(self, path):
        self.store = FactStore(str(path))

    def call(self, name, **kw):
        if name == "find_similar":
            return self.store.search(kw["text"], k=kw["k"])
        if name == "save_fact":
            return {"id": self.store.save(kw["text"], kw["session"])}
        if name == "supersede_fact":
            return {"id": self.store.supersede(kw["old_id"], kw["new_text"], kw["session"])}
        if name == "list_facts":
            return self.store.all(kw.get("include_superseded", False))
        if name == "search_facts":
            best = {}
            for query in kw["queries"]:
                for hit in self.store.search(query, k=4, min_score=0.45):
                    best[hit["id"]] = hit
            return list(best.values())
        raise ValueError(name)

    def close(self):
        self.store.db.close()


class EEGTests(unittest.TestCase):
    def test_memory_reconciliation_and_restart(self):
        with tempfile.TemporaryDirectory() as tmp, patch("memory.store.embed", fake_embed):
            db = Path(tmp) / "eeg.db"
            for n in range(1, 4):
                memory = LocalMemory(db)
                try:
                    if n > 1:
                        hits = memory.call("search_facts", queries=PROFILE["queries"])
                        self.assertEqual(len(hits), 5)
                        self.assertIn(FACTS[2], {f["text"] for f in hits})
                    stats = write_session(ScriptedSession(n, memory), memory, BRIEFS[n - 1], n)
                    if n == 1:
                        self.assertEqual(stats.saved, 5)
                    elif n == 2:
                        self.assertEqual((stats.superseded, stats.skipped_duplicate), (1, 1))
                    else:
                        self.assertEqual(stats.blocked_agent, 1)
                        stored = memory.call("list_facts", include_superseded=True)
                        active = {f["text"] for f in stored if f["status"] == "active"}
                        self.assertEqual(active, (set(FACTS) - {FACTS[3]}) | {NEW_METRIC})
                        self.assertNotIn(CONFLICT, active)
                        self.assertIn(FACTS[3], {f["text"] for f in stored if f["status"] == "superseded"})
                finally:
                    memory.close()

    @unittest.skipUnless(importlib.util.find_spec("langgraph"), "LangGraph not installed")
    def test_graph_with_scripted_model(self):
        from agents.team import Runtime, run_session
        from agents.fields import FIELDS as ORIGINAL_FIELDS
        with tempfile.TemporaryDirectory() as tmp, patch("memory.store.embed", fake_embed):
            db = Path(tmp) / "eeg.db"
            for n, (brief, truth) in enumerate(zip(BRIEFS, TRUTHS), 1):
                memory = LocalMemory(db)
                try:
                    llm = ScriptedSession(n, memory)
                    rt = Runtime(llm, "pipeline_memory", memory, PROFILE)
                    result = run_session(rt, brief)
                    self.assertEqual(result["final_design"], truth)
                    self.assertEqual(rt.search_calls, 1)
                    self.assertEqual(Runtime(llm, "no_memory").fields, ORIGINAL_FIELDS)
                    if n == 3:
                        self.assertEqual(result["architect_design"]["validation_split"], "random_windows")
                        self.assertTrue(llm.revision_seen)
                    write_session(llm, memory, result["transcript"], n)
                finally:
                    memory.close()
