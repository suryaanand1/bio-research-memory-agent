# BioResearch Memory Agent

Four AI agents share a local memory of research decisions across planning sessions.

## Overview

A researcher switches the primary metric from F1 to balanced accuracy. In the next session, the agent writing the analysis plan needs the new metric, while the reviewer may still need to see what changed.

The team looks up current decisions once per session. Afterward, a write pipeline filters duplicates, checks who proposed each change and keeps the old version available for review.

## Key results

**Selective memory used 54.9% fewer model tokens than full history**, including the calls needed to update memory. Full history had the highest session success rate.

| Context strategy | Tokens per project | Successful sessions | Retrieval precision |
|---|---:|---:|---:|
| No memory | 32,258 | 6.7% | — |
| Full history | 116,594 | 48.3% | — |
| Naive memory | 63,199 | 38.9% | 66% |
| Selective memory | 52,586 | 45.6% | 82% |

The benchmark tracked five decisions across 12 synthetic EEG study scenarios, with three repetitions per strategy and 144 project runs in total. A session passed only if all five decisions matched. The difference between selective memory and full history was inconclusive. The most common failure was losing the requested validation split.

| Token use over six sessions | Sessions with all five decisions correct |
|:---:|:---:|
| ![Cumulative model tokens by strategy](docs/figures/eeg_test_cumulative_tokens.png) | ![Session success with 95% scenario bootstrap intervals](docs/figures/eeg_test_session_success.png) |

## How it works

![One shared recall feeds the four LangGraph roles. The write pipeline reconciles decisions through the local MCP server.](docs/figures/architecture.png)

- **Recall once.** A local MCP server searches active decisions in SQLite using BGE embeddings and cosine similarity. The coordinator, planner, developer and reviewer share the results.
- **Check proposed changes.** The pipeline compares extracted decisions with nearby records in one batch. It skips duplicates, blocks detected agent contradictions and defers writes when the judgment is invalid.
- **Keep a history.** When a researcher changes a decision, one SQLite transaction retires the old record and inserts its replacement. Only the current version appears in normal searches.

Selective memory kept an average of **5.3 active decisions per project**, compared with 151.9 for naive memory. Missed matches and incorrect source labels can still let conflicts through.

## Quick demo

Run three scripted sessions with the real LangGraph workflow, MCP server and SQLite store. No API key is needed. The first run downloads the embedding model.

```bash
git clone https://github.com/suryaanand1/bio-research-memory-agent.git
cd bio-research-memory-agent
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m scripts.eeg_demo
```

In session 2 the researcher changes the metric and repeats an existing rule. In session 3 an agent suggests a conflicting split. The demo prints the following lines.

```text
Session 2: design matches expected=True; recall calls=1
  saved=0, duplicate=1, superseded=1, blocked=0, deferred=0
Session 3: design matches expected=True; recall calls=1
  saved=0, duplicate=0, superseded=0, blocked=1, deferred=0
```

## Repository structure

```text
agents/     LangGraph roles and domain profiles
memory/     MCP client, server and SQLite store
pipeline/   Decision extraction and reconciliation
eval/       Scenarios, scoring and statistical analysis
scripts/    Demos and figure generation
tests/      Offline regression tests
results/    Recorded runs, reports and execution logs
```

## Documentation

- [Architecture and write rules](docs/ARCHITECTURE.md)
- [EEG benchmark, limitations and offline reproduction](docs/EEG_MULTI_AGENT_EVALUATION.md) · [Full results](results/eeg_final_report.md) · [Paired statistics](results/eeg_final_stats.txt)
- [Retrieval benchmark and failure cases](docs/EVALUATION.md) · [Execution ledger](results/eeg_final_execution.md)

The live benchmark used Claude Haiku 5.5 to plan fictional studies. It measures consistency across sessions. No patient data or EEG signals were processed.

Built with Python, LangGraph, MCP, SQLite, FastEmbed and NumPy. Adapted with permission from Vaibhav Gollapalli’s [Memory Agent](https://github.com/Vaibhav100968/memory_agent). This version adds the EEG planning workflow, stricter write checks and biomedical benchmarks.
