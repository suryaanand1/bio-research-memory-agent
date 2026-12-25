# BioResearch Memory Agent

**Persistent methodological memory for biomedical AI research workflows.**

BioResearch Memory Agent coordinates research planning, methodological design, analysis pseudocode and review across independent AI agent sessions. It uses a shared memory server to retrieve relevant decisions and reconcile updates, helping preserve experimental constraints as research plans evolve.

The demonstration focuses on synthetic EEG seizure-detection research decisions: dataset selection, participant eligibility, validation split, primary evaluation metric and literature inclusion criteria. It illustrates how a research team can retain participant-independent validation requirements and track researcher-approved changes.

**Scope:** The agents draft research plans and pseudocode. The project does not process patient data, train a seizure-detection model, diagnose patients or search literature databases.

## Architecture

```mermaid
flowchart TD
    B[Researcher brief] --> R[Shared recall]
    M[(SQLite facts and embeddings)] <-->|MCP tools| R
    R --> C[Research coordinator]
    C --> P[Methods planner]
    P --> A[Analysis developer]
    A --> V[Methods reviewer]
    V -->|If corrections| X[One revised sketch]
    V -->|Otherwise| W[Extract and reconcile decisions]
    X --> W
    W -->|MCP tools| M
```

LangGraph coordinates four sequential Claude roles with structured tool outputs. Its Python state shares the brief, recalled facts, tasks, research design and pseudocode. An MCP client launches a local server subprocess. FastEmbed generates 384-dimensional embeddings using BGE-small-en-v1.5; NumPy computes cosine similarity over active SQLite facts. All four agents receive one shared retrieval per session.

After the workflow finishes, the write pipeline uses a model to extract lasting facts with source labels and judge similar facts in a batch. It skips duplicates, saves new facts, supersedes a previous fact when the researcher changes it, and blocks detected agent-sourced contradictions. Old facts remain in SQLite as superseded. These safeguards rely on retrieval, extraction and judgment quality; the system can still make mistakes.

## Run

Python 3.12 recommended. From the project directory:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m scripts.demo
python -m scripts.eeg_demo
python -m pytest
```

The software-engineering compatibility demo is also included. The EEG demo runs the actual graph, MCP server, local embeddings and SQLite with scripted model replies. It opens the same database in a new server process each session, checks design consistency, and tests a researcher-approved metric change, a duplicate and an adversarial agent suggestion. It uses synthetic decisions and requires no API key, but the initial embedding-model download requires network access.

Optional live run (requires Anthropic API access and incurs model usage):

```bash
cp .env.example .env
# Set ANTHROPIC_API_KEY in .env; optionally set AGENT_MODEL to an available model.
python -m scripts.eeg_demo --live
```

The optional live run prints design-match checks and memory contents, and does not constitute a medical or scientific validation.

## Validation

Verified on macOS (Python 3.12.16) on December 24, 2026.

| Check | Result |
|---|---|
| Software compatibility demo | Passed with real MCP, embeddings and SQLite; scripted model replies |
| EEG end-to-end demo | All three sessions matched their expected research design; real LangGraph, MCP, embeddings and SQLite; scripted model replies |
| Automated test suite | 22 passed (0.45 s recorded in the interactive terminal; independently rerun: 22 passed in 0.32 s) |

| Live Claude run | Not run |

EEG demo observations:

| Session | Shared recall calls | Saved | Duplicates skipped | Superseded | Agent contradictions blocked |
|---|---:|---:|---:|---:|---:|
| 1: Establish research decisions | 1 | 5 | 0 | 0 | 0 |
| 2: Researcher updates metric | 1 | 0 | 1 | 1 | 0 |
| 3: Agent proposes conflicting split | 1 | 0 | 0 | 0 | 1 |

The final database retained five active research decisions, including the participant-independent split and updated balanced-accuracy metric, with the prior F1 choice retained as superseded. A fresh MCP server reopened the same database for each session.

The demo uses scripted LLM responses, including prepared extraction and judgment outputs. It validates integration and decision handling, not live LLM accuracy, real EEG analysis, clinical performance or token savings.

The offline check can be run separately when NumPy is available:

```bash
python -m unittest discover -s tests -p test_eeg.py -v
```

## Technical capabilities

- Configurable research decision schemas, role prompts and semantic retrieval queries.
- Shared retrieval over persistent facts using local 384-dimensional embeddings.
- Source-aware decision reconciliation with duplicate suppression, supersession and detected agent-contradiction blocking.
- Reproducible synthetic EEG scenarios and automated regression tests.

## Project structure

| Directory | Responsibility |
|---|---|
| `agents/` | Research profile, structured decision schema and LangGraph orchestration |
| `memory/` | MCP client/server, SQLite persistence and embedding retrieval |
| `pipeline/` | Decision extraction and reconciliation |
| `scripts/` | Demonstrations and utilities |
| `tests/` | Unit and integration checks |
| `docs/` | Technical documentation and interview notes |

Built by Surya Anand through AI-assisted development, adapting the existing [Memory Agent architecture](https://github.com/Vaibhav100968/memory_agent) with permission for public redistribution. The inherited software-engineering benchmark and its documentation are preserved for reproducibility; they are not biomedical results.

See [technical interview notes](docs/INTERVIEW.md) for the architecture, validation details and limitations.
