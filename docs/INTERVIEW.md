# BioResearch Memory Agent — interview notes

## 30-second explanation

I adapted a multi-agent memory system created by a friend, with his permission, for EEG seizure-detection research. Four Claude roles coordinate tasks, choose methodology, draft analysis pseudocode and review consistency. A shared MCP server supplies relevant past decisions from SQLite via local semantic embeddings. The write pipeline keeps durable decisions, skips duplicates and allows detected changes from the researcher while blocking detected contradictory agent suggestions. My contributions were the EEG domain profile, integration and validation scenarios, implemented with AI assistance.

## What to be able to explain

| Question | Answer |
|---|---|
| Why external memory? | Independent model calls need context. Retrieving a handful of relevant decisions avoids sending the entire preceding history. |
| What is an embedding? | A numerical representation of a text's meaning. The local BGE model produces a 384-dimensional vector; normalized vectors are compared by dot product (cosine similarity). |
| What does MCP do? | It standardizes tool communication between the Python client and a separate local memory-server process. It is a protocol, not the database or the LLM. |
| How do agents communicate? | LangGraph passes a shared Python state between sequential role-specific calls to Claude. The architect produces fixed-choice fields; the reviewer can correct them and request one revision. |
| Why SQLite? | The project has a small fact store. SQLite persists text, vectors, session numbers and active/superseded status without a hosted database. Vector search is an exhaustive scan with NumPy. |
| How does memory update? | An LLM extracts decisions and tags their source; similar active facts are retrieved; one batched LLM judgment classifies duplicate, contradiction or unrelated. A detected contradiction from an agent is blocked; a valid researcher update retires the previous fact. |
| Why participant-independent splitting? | Windows from one participant can be highly related. Keeping a person's windows in one split reduces the risk that training and testing share subject-specific information. |
| What changed in this adaptation? | The graph receives a research profile with five enum fields, search queries and role prompts; the write pipeline accepts research extraction and comparison prompts. The original architecture and storage algorithm stay in place. |
| What is the limitation? | The source labels and semantic judgments are fallible. Missing retrieval or an incorrect judgment can allow bad memory. Fixed fields are illustrative, not a universal research schema. |
| How did you test it? | The offline test reopens the real SQLite database across three sessions with test vectors and scripted replies. It checks the stored active decisions, duplicate, replacement and agent-conflict behavior. Both demos passed with the actual MCP server and embeddings; the EEG demo also exercised real LangGraph across three sessions, with all three designs matching expected outcomes. All 22 automated tests passed. Model replies were scripted; a live Claude run was not performed. |

## Resume bullets

- Adapted a Python multi-agent memory architecture for EEG research, adding structured methodology fields, domain-specific prompts and semantic recall queries to a LangGraph/MCP workflow.
- Validated cross-session retrieval, SQLite persistence and decision reconciliation across three scripted EEG scenarios using real LangGraph, MCP and embeddings; passed all 22 automated tests.

Do not claim ownership of the underlying memory architecture or benchmark gains. The original repository reports software-engineering benchmarks; they do not establish EEG-domain performance.
