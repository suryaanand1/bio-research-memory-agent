# Supporting biomedical validation

Two complementary checks were run: a scripted multi-session EEG integration scenario and a local semantic retrieval microbenchmark. Neither involves real patient recordings or live LLM evaluation. For the separate 144-run live study, see the [held-out EEG evaluation](EEG_MULTI_AGENT_EVALUATION.md).

## Retrieval protocol

- Corpus: 16 synthetic EEG research decisions, including 12 active and four superseded records inserted using the real store.
- Query set: 24 hand-authored queries, one labeled relevant decision per query. Eight paraphrases, eight distractor cases, four current-decision queries and four historical queries.
- Semantic method: BAAI/bge-small-en-v1.5 via FastEmbed, 384-dimensional normalized vectors, exact cosine similarity, minimum score 0.45, top three.
- Baseline: lowercase regex tokenization, fixed stop-word exclusion, rank by the number of distinct overlapping query terms, break ties by record ID, and omit zero-overlap matches.
- Both methods use the same corpus and eligibility filter. Historical queries explicitly request inclusion of superseded records; all others restrict to active records.
- Top-1 accuracy is the fraction of queries placing the labeled record first; recall@3 is the fraction retrieving that record within three results. Empty results are failures.
- After warm-up, each query is timed three times per method. Reported latency is the median of 72 timings per method, including database reads and, for semantic search, query embedding and ranking. Model initialization, corpus insertion and MCP transport are excluded.

The full [corpus and query labels](../eval/eeg_retrieval_cases.json), [implementation](../eval/eeg_retrieval.py) and [raw result file](../results/eeg_retrieval.json) are included.

## Results

| Query category | n | Semantic top-1 | Semantic recall@3 | Keyword top-1 | Keyword recall@3 |
|---|---:|---:|---:|---:|---:|
| Paraphrase | 8 | 5/8 | 7/8 | 1/8 | 1/8 |
| Distractor | 8 | 3/8 | 8/8 | 2/8 | 5/8 |
| Current | 4 | 3/4 | 4/4 | 3/4 | 3/4 |
| Historical | 4 | 4/4 | 4/4 | 4/4 | 4/4 |
| Total | 24 | 15/24 | 23/24 | 10/24 | 13/24 |

| Method | Median query latency | Empty results | Retired records retrieved on active-only queries |
|---|---:|---:|---:|
| Semantic | 4.674 ms | 0/24 | 0/20 |
| Keyword | 0.050 ms | 6/24 | 0/20 |

![Measured retrieval accuracy and recall](figures/retrieval.png)

Semantic retrieval improves top-three coverage by ten queries over token overlap. Ranking is still imperfect: five distractor cases retrieve the right fact only below rank one. The paraphrase “Which collection of recordings do we analyze?” misses the labeled dataset altogether, returning sampling, windowing and artifact decisions instead. The history results do not show automatic temporal reasoning: the caller enables history and the queries name prior options. Active-only exclusion is a deterministic storage filter.

Recorded environment: Python 3.12.16, macOS arm64, FastEmbed 0.10.0, ONNX Runtime 1.32.0, NumPy 2.3.5. These numbers are descriptive of a small fixed synthetic set, not generalization estimates. No confidence intervals or biomedical threshold tuning were performed.

## Integration and regression validation

The original software compatibility demo and all three EEG sessions passed with real infrastructure and scripted model outputs. In the EEG scenario the first session saves five decisions; the second supersedes the F1 metric with balanced accuracy and skips a duplicate; the third blocks a conflicting agent split. The final store contains five active and one retired decision. No writes are deferred in this scripted scenario.

The final automated suite passes 49 tests, including cases for missing and ambiguous judgments, invalid comparison targets and transactional supersession. These tests use controlled inputs and do not establish live model accuracy.

## Reproduce

From the repository root after installing `requirements-dev.txt`:

```bash
python -m pytest -q
python -m scripts.demo
python -m scripts.eeg_demo
python -m eval.eeg_retrieval --out /tmp/eeg_retrieval.json
```

The first embedding run downloads the model. Retrieval timings will vary with hardware and runtime conditions. The temporary output path preserves the recorded benchmark and its figure; the original figure-generation script is in `scripts/make_eeg_figures.py`. The original software-engineering experiments are preserved as [historical evaluation](inherited/EVALUATION.md), with their original logs in `results/test_*.jsonl`; they were not rerun or used as EEG results.
