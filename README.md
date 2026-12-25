# BioResearch Memory Agent

**A multi-agent system that retains and reconciles methodological decisions across biomedical research sessions.**

[![Tests](https://github.com/suryaanand1/bio-research-memory-agent/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/suryaanand1/bio-research-memory-agent/actions/workflows/tests.yml) [![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](requirements.txt)

A seizure-detection study may establish subject-independent validation in one session, change its primary metric in another, and revisit preprocessing weeks later. Independent LLM calls have no inherent record of those decisions. This project explores maintaining a compact, searchable research memory rather than passing the full conversation history to every agent.

The EEG example tracks synthetic decisions about data selection, participant eligibility, validation splits, evaluation metrics and literature inclusion. It is a research-planning prototype, not an EEG analysis or clinical decision system.

**Key result:** On 24 labeled synthetic EEG research queries, semantic retrieval achieved **95.8% Recall@3** (23/24) versus **54.2%** (13/24) for keyword overlap. All three scripted EEG integration sessions and 32 automated tests passed. [Evaluation details](#evaluation).

## Architecture

![System architecture: session recall, four LangGraph roles, extraction and reconciliation through a local MCP memory service](docs/figures/architecture.png)

The four LangGraph roles share retrieved context and produce structured research plans, analysis pseudocode and a methods review. A local Model Context Protocol (MCP) subprocess exposes SQLite-backed memory tools. BGE-small-en-v1.5 (FastEmbed) encodes decisions into 384-dimensional vectors; NumPy ranks them by cosine similarity.

Three design choices keep the store manageable:

- **Shared retrieval:** one recall operation supplies context to the team rather than issuing separate searches from each role.
- **Source-aware reconciliation:** a batched model judgment skips detected duplicates, saves unrelated decisions and permits a researcher-sourced change to supersede an existing decision. Detected agent contradictions are blocked. Missing or invalid judgments defer the write.
- **Versioned decisions:** supersession retires the previous record and inserts its replacement atomically. Normal recall excludes retired records; history remains accessible.

See [architecture and data flow](docs/ARCHITECTURE.md) for component boundaries and write rules.

## Evaluation

### Biomedical semantic retrieval

A fixed synthetic corpus contains 12 active decisions and four superseded decisions, with 24 labeled queries covering paraphrases, confusing near-neighbors, current decisions and explicit historical lookups. The benchmark exercises the actual embedding model and SQLite search directly, against a token-overlap keyword baseline.

![Retrieval benchmark: semantic top-1 accuracy 62.5%, recall@3 95.8%; keyword 41.7% and 54.2%](docs/figures/retrieval.png)

| Method | Top-1 accuracy | Recall@3 | Median warm query latency |
|---|---:|---:|---:|
| BGE-small semantic | 15/24 (62.5%) | 23/24 (95.8%) | 4.674 ms |
| Keyword overlap | 10/24 (41.7%) | 13/24 (54.2%) | 0.050 ms |

Semantic search retrieves more relevant decisions but is slower and still ranks the wrong record first on five of eight distractor queries. Latency is local retrieval only, not end-to-end response time. Neither method returns retired decisions for active-only queries, by construction.

The [evaluation protocol](docs/EVALUATION.md) includes category-level results, failure analysis and reproducibility details. All [query labels](eval/eeg_retrieval_cases.json) and [recorded rankings](results/eeg_retrieval.json) are available.

### End-to-end EEG scenario

The scripted demonstration runs real LangGraph orchestration, MCP subprocesses, embeddings and SQLite across three sessions. Model replies are fixed to make the integration checks repeatable.

| Session | Research event | Result |
|---|---|---|
| 1 | Establish five methodological decisions | Five facts saved |
| 2 | Researcher replaces F1 with balanced accuracy; repeats the split requirement | One supersession, one duplicate skipped |
| 3 | Agent suggests a conflicting split | Contradiction blocked |

Each session performs one shared recall. The database ends with five active decisions and one superseded decision; all three research designs match the scripted expectations. The original software-engineering demo also passes. The automated suite passes **32 tests** (Python 3.12.16, macOS).

## Run locally

```bash
git clone https://github.com/suryaanand1/bio-research-memory-agent.git
cd bio-research-memory-agent
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt

python -m scripts.eeg_demo
python -m scripts.demo
python -m pytest -q
python -m eval.eeg_retrieval --out results/eeg_retrieval.json
python -m scripts.make_eeg_figures
```

The demos and benchmark require no API key. An internet connection is needed for the first embedding-model download. The pinned dependencies were tested on macOS; the offline test suite also passed on GitHub Actions (Ubuntu, Python 3.12).

For an optional live model run, copy `.env.example` to `.env`, set `ANTHROPIC_API_KEY` and, if needed, `AGENT_MODEL`, then run `python -m scripts.eeg_demo --live`. Live Claude usage incurs API charges and was not validated for this adaptation.

## Limitations

- The retrieval set is small, synthetic and hand-labeled; it is not a held-out clinical dataset or a measure of seizure-detection performance.
- The keyword baseline is simple token overlap, not BM25; latency reflects a tiny, warm store on one machine.
- The scripted demo validates infrastructure and reconciliation paths, not live LLM reasoning, extraction accuracy or token savings.
- Source attribution and contradiction detection depend on model outputs and candidate retrieval. Missed similarities or incorrect judgments can still cause inconsistent memory; a deferred write may omit a valid decision.
- Exact vector scanning is appropriate for a small store, not a demonstrated large-scale deployment. No patient data, actual EEG processing or literature database search is involved.

## Provenance

The biomedical scenario, retrieval benchmark and reconciliation hardening adapt Vaibhav's [Memory Agent](https://github.com/Vaibhav100968/memory_agent) architecture with permission. Its original software-engineering experiments and documentation are [archived separately](docs/inherited/README.md); their results are not biomedical validation.
