# BioResearch Memory Agent

A multi-agent system for preserving and reconciling methodological decisions across biomedical research sessions.

[![Tests](https://github.com/suryaanand1/bio-research-memory-agent/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/suryaanand1/bio-research-memory-agent/actions/workflows/tests.yml)

Research-planning agents can lose track of decisions about participant eligibility, validation splits, preprocessing and evaluation metrics across sessions. This project adapts a shared memory architecture to retain a compact set of decisions instead of sending the entire conversation history to every agent.

**Held-out result:** Across 144 experimental project runs and 864 synthetic EEG research sessions, selective memory used **54.9% fewer model tokens** than full-history prompting (95% paired-bootstrap CI: 53.0–56.7% lower). All-five-decision session success was 45.6% versus 48.3% for full history; the difference was inconclusive (95% CI: −12.8 to +6.7 percentage points). These results establish token savings in this setting, not accuracy equivalence or clinical performance.

## Held-out EEG research-planning evaluation

A frozen four-mode experiment used Claude Haiku 5.5 via the Texas A&M AI Gateway, real LangGraph orchestration, and real MCP/SQLite/semantic retrieval for memory-enabled modes. All **144 project runs** completed (12 synthetic held-out scenarios × four modes × three repetitions; 864 sessions, of which 720 were scored). The target is consistency with five fictional research decisions, not seizure detection or clinical accuracy. Each mode has 36 project runs; sessions 2–6 are scored.

| Mode | Field violation rate | All-five-decision session success | Entire-project success | Total tokens/project | Retrieval precision |
|---|---:|---:|---:|---:|---:|
| No memory | 47.4% | 6.7% | 0/36 | 32,258 | — |
| Full history | 10.9% | 48.3% | 14/36 | 116,594 | — |
| Naive memory | 14.6% | 38.9% | 10/36 | 63,199 | 66% |
| Selective memory | 12.4% | 45.6% | 11/36 | 52,586 | 82% |

Selective memory used **54.9% fewer total model tokens than full history** (95% paired-bootstrap CI: 53.0–56.7% lower) and 16.8% fewer than naive memory (13.7–19.9% lower). Its session success was 2.8 percentage points below full history (95% CI: −12.8 to +6.7 points) and 6.7 points above naive memory (−0.6 to +16.7 points). Neither accuracy contrast excludes zero; equivalence or superiority is not established. The selective pipeline retained 5.3 active facts per project versus 151.9 for naive memory, and reconciled 15/24 change runs versus 0/24 under the frozen lexical rule.

![Held-out cumulative model token use, including write pipeline calls](docs/figures/eeg_test_cumulative_tokens.png)

*Mean cumulative input and output tokens per project, including memory-write model calls.*

![Held-out all-five-decision session success with scenario-bootstrap 95% confidence intervals](docs/figures/eeg_test_session_success.png)

*Session success requires all five decisions to match; 95% intervals resample the 12 scenarios, averaging repetitions first.*

The primary failure was retaining prescribed synthetic validation splits. Full history had the highest overall session and project success; selective memory had the stronger token/store efficiency among context-preserving approaches, not the highest accuracy. This benchmark is small and uses one model; it is not clinical validation.

Read the [frozen protocol and full interpretation](docs/EEG_MULTI_AGENT_EVALUATION.md), [complete aggregate report](results/eeg_final_report.md), [paired statistical output](results/eeg_final_stats.txt), [execution and validation ledger](results/eeg_final_execution.md), and [raw held-out records](results/eeg_final.jsonl). Initial network failures and the resumed run are disclosed in the ledger.

## Architecture

![System architecture: session recall, four LangGraph roles, extraction and reconciliation through a local MCP memory service](docs/figures/architecture.png)

The four LangGraph roles share retrieved context and produce structured research plans, analysis pseudocode and a methods review. A local Model Context Protocol (MCP) subprocess exposes SQLite-backed memory tools. BGE-small-en-v1.5 (FastEmbed) encodes decisions into 384-dimensional vectors; NumPy ranks them by cosine similarity.

Three design choices keep the store manageable:

- **Shared retrieval:** one recall operation supplies context to the team rather than issuing separate searches from each role.
- **Source-aware reconciliation:** a batched model judgment skips detected duplicates, saves unrelated decisions and permits a researcher-sourced change to supersede an existing decision. Detected agent contradictions are blocked. Missing or invalid judgments defer the write.
- **Versioned decisions:** supersession retires the previous record and inserts its replacement atomically. Normal recall excludes retired records; history remains accessible.

See [architecture and data flow](docs/ARCHITECTURE.md) for component boundaries and write rules.

## Supporting validation

### Semantic retrieval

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

Each session performs one shared recall. The database ends with five active decisions and one superseded decision; all three research designs match the scripted expectations. The original software-engineering demo also passes. The offline regression suite passes **49 tests** (Python 3.12).

## Reproduce locally

Python 3.12 is used for development and CI. The following commands require no paid model API or Gateway credentials. Installing dependencies and downloading the embedding model for the first time require internet access.

```bash
git clone https://github.com/suryaanand1/bio-research-memory-agent.git
cd bio-research-memory-agent
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt

python -m pytest -q
```

Reproduce the held-out tables, paired statistics and figures directly from the archived records, without generating new model responses:

```bash
python -m eval.stats results/eeg_final.jsonl
python -m eval.report results/eeg_final.jsonl
python -m scripts.make_figures results/eeg_final.jsonl --out-dir /tmp/eeg-figures
```

The paired statistics and figure generator reject missing or duplicate experimental units. The aggregate report alone does not perform that validation. The figure output goes to a temporary directory to preserve the published artifacts.

To run the scripted EEG and inherited software integration demos, or reproduce the supporting retrieval benchmark without overwriting its recorded results:

```bash
python -m scripts.eeg_demo
python -m scripts.demo
python -m eval.eeg_retrieval --out /tmp/eeg_retrieval.json
```

The [Tests workflow](.github/workflows/tests.yml) runs the offline suite on Ubuntu with Python 3.12. The recorded live study used the authorized Texas A&M AI Gateway, not a personally billed API. See the [frozen evaluation protocol](docs/EEG_MULTI_AGENT_EVALUATION.md) for live configuration, quota checks and execution details; new live calls are not required for reproduction of the reported analysis.

## Repository guide

| Path | Contents |
|---|---|
| [`agents/`](agents/) | LangGraph orchestration, EEG and software decision profiles |
| [`memory/`](memory/) and [`pipeline/`](pipeline/) | MCP client/server, SQLite store, decision extraction and reconciliation |
| [`eval/`](eval/) | Frozen scenario definitions, scoring, retrieval benchmark and statistical analysis |
| [`results/`](results/) | Recorded runs, reports, statistics and execution logs |
| [`tests/`](tests/) and [`scripts/`](scripts/) | Offline regression tests, demos and figure generation |
| [`docs/`](docs/) | Architecture, evaluation protocols, figures and inherited documentation |

## Limitations

- The retrieval set is small, synthetic and hand-labeled; it is not a held-out clinical dataset or a measure of seizure-detection performance.
- The keyword baseline is simple token overlap, not BM25; latency reflects a tiny, warm store on one machine.
- The scripted demo validates infrastructure and reconciliation paths. The separate live held-out experiment evaluates synthetic decision consistency and model-token efficiency, not clinical correctness, general-purpose reasoning, or deployment at scale.
- Source attribution and contradiction detection depend on model outputs and candidate retrieval. Missed similarities or incorrect judgments can still cause inconsistent memory; a deferred write may omit a valid decision.
- Exact vector scanning is appropriate for a small store, not a demonstrated large-scale deployment. No patient data, actual EEG processing or literature database search is involved.

## Attribution and contributions

This project adapts Vaibhav's [Memory Agent](https://github.com/Vaibhav100968/memory_agent) architecture with permission. The inherited system includes the four-agent graph, MCP memory service, shared retrieval and software-engineering evaluation framework. Surya Anand’s adaptation adds the biomedical decision profile, synthetic EEG scenarios and retrieval benchmark, reconciliation hardening, and the held-out biomedical evaluation and analysis. The original software-engineering experiments and documentation are [archived separately](docs/inherited/README.md); their results are not biomedical validation.
