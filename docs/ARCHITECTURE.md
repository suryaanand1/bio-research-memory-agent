# Architecture and data flow

The EEG profile uses the existing agent graph and memory service. The profile defines domain-specific decision slots, prompts and recall queries; it does not introduce a separate model or storage stack.

![Session workflow and local memory service](figures/architecture.png)

## Session execution

| Component | Responsibility |
|---|---|
| `agents/` | LangGraph state, four roles, domain profiles and structured tool output |
| `memory/client.py` | MCP client that launches and communicates with the server over stdio |
| `memory/server.py` | MCP tools for search, insertion, similarity lookup and supersession |
| `memory/store.py` | SQLite persistence, local BGE-small embeddings and exact cosine ranking |
| `pipeline/write.py` | Extract durable decisions and reconcile against active memory |
| `scripts/eeg_demo.py` | Three-session integration scenario with scripted or optional live model replies |

At the beginning of each session, the graph recalls relevant facts with a single tool call containing the domain's retrieval queries. The coordinator, methods planner, analysis developer and methods reviewer use the session state. A requested correction permits one revised analysis sketch. The completed transcript is passed to the write pipeline, which executes separately from graph orchestration.

## Memory model

Every record contains an integer ID, decision text, 384-dimensional normalized float32 embedding, active/superseded status, replacement ID, originating session and timestamp. The source label is used during reconciliation, not stored as a separate database field.

| MCP tool | Behavior |
|---|---|
| `search_facts` | Combines matches from multiple queries, deduplicating active facts |
| `find_similar` | Returns nearby active records for the write-side judge |
| `save_fact` | Inserts a decision and its embedding |
| `supersede_fact` | Atomically retires an active record and inserts a replacement |
| `list_facts` | Lists current records or includes history |

The store loads eligible vectors and computes cosine similarity with the embedded query. No external vector database, remote embedding API or approximate nearest-neighbor index is required.

## Write rules

The extractor emits standalone decisions tagged with researcher/stakeholder or agent source. The pipeline searches for neighbors (up to eight, similarity threshold 0.45). Candidates without qualifying neighbors are saved; all other candidates are evaluated together in one model judgment call.

| Judgment | Action |
|---|---|
| Duplicate with valid active target | Skip |
| Unrelated | Save |
| Contradiction with valid active target, researcher source | Supersede |
| Contradiction with valid active target, agent source | Block |
| Missing, ambiguous or invalid judgment; invalid or already-retired comparison target | Defer without a new write |

This is a conservative reconciliation policy, not a guarantee that all recorded decisions are correct. A source label can be misclassified, and an incorrect or missing retrieval candidate can undermine the comparison. Deferral is reported in write statistics; no retry mechanism is added.

The server-side transaction also rejects supersession of absent or inactive records, preventing orphan replacement rows if a target is invalid.

## Execution modes

Scripted demos use the real graph (EEG), memory tools and embedding store with deterministic model outputs. The optional live mode replaces the scripted model with the configured Claude client. The standalone retrieval benchmark tests the store without model generation or MCP transport so retrieval quality and latency can be isolated.
