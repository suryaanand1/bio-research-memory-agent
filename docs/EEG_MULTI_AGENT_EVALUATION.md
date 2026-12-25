# Multi-session EEG evaluation protocol (development pilot complete; final evaluation pending)

This extension uses the inherited four-mode evaluation runner, scenario generator,
deterministic scorer, reporting and paired-bootstrap methodology. It complements
the existing direct semantic retrieval benchmark, rather than replacing it.

## Design

- 8 development scenarios and 12 final scenarios, six sessions each, five EEG
  methodology decisions. The seeded generator selects distinct initial decision
  combinations across both splits. Cases use stable decisions, researcher changes
  in session 2, or changes with rejected suggestions and reminders. The final
  split contains four scenarios of each kind.
- All four modes see exactly the same briefs, graph, structured tool schemas,
  research prompts and model settings. Separate databases per run. No memory and
  full history have no memory subprocess; naive and selective memory have the
  same retrieval service. Only context and write policy differ.
- The five decision fields are dataset, eligibility, split, primary metric and
  literature inclusion. These are **synthetic consistency targets**, not clinical
  recommendations; a random-window split can introduce leakage. Correctly
  retaining a fictional choice is not evidence of scientific validity.
- The development pilot uses the first three development scenarios (one of each
  kind), one repetition, all four modes. Freeze any changes using development
  only before final evaluation. Frozen final evaluation: 12 scenarios × 4 modes × 3 repetitions = 144
  project runs. Incomplete blocks must not be analyzed as the final comparison.
- Exact enum matches score each methodology field. Report decision violation
  rate, sessions with all five decisions right, entire-project success, input
  and output tokens, retrieval precision, stale/wrong/junk entries, and final
  active memory hygiene. Conflict success requires the new value active and the
  old value not asserted by any active memory entry. Explicit directional
  replacement phrases distinguish historical mentions from current assertions. Sessions 2–6 are scored, as in the
  original experiment. Regex fact labels are approximate: they cannot reliably
  resolve negation or unrestricted paraphrases, unlike exact design enum scoring.
- Paired bootstrap resamples scenarios, after averaging repetitions, not
  individual sessions or runs. Incomplete comparison blocks or mixed split/model/provider/scoring-version
  logs are rejected by the paired analysis and chart generator. Report any failed
  units and retries; do not drop failures to improve results.

The existing direct retrieval benchmark uses separate synthetic data and a
keyword baseline; its measured results remain unchanged. The historical
software-engineering experiments are documented in [the inherited evaluation](inherited/EVALUATION.md).

## Commands

From the repository root, using the existing Python 3.12 environment.
The dry run does not invoke the model:

```bash
python -m eval.run_eval --profile eeg --set dev --limit 3 --reps 1 --workers 1 --dry-run --out results/eeg_dev.jsonl
```

Live runs require authorized model access. For Texas A&M students, the campus
[AI Gateway](https://docs.tamus.ai/api-services/gateway/tools/) supports the
Anthropic Messages endpoint and lists `claude-haiku-5-5`. Connect Cloudflare
One on the executing computer, check the remaining commercial-model allowance
in the campus dashboard, and set the following locally (never commit identifiers
or keys):

```bash
export AGENT_PROVIDER=tamu
export TAMU_BILL_TO=your-netid@tamu.edu
export AGENT_MODEL=claude-haiku-5-5
python -m scripts.tamu_check
# Only after checking allowance and approving one small inference:
python -m scripts.tamu_check --tool-test
```

The model catalog check does not generate tokens. The optional tool test
consumes campus allowance. Direct Anthropic access is a separate provider and
may incur personal charges. Do not run the pilot without approval. The campus gateway live catalog and forced structured tool-call preflight
succeeded using the exact model ID on December 25, 2026.

```bash
python -m eval.run_eval --profile eeg --set dev --limit 3 --reps 1 --workers 3 --out results/eeg_dev_new.jsonl
python -m eval.report results/eeg_dev_new.jsonl
# After pilot review and freezing the protocol:
python -m eval.run_eval --profile eeg --set test --reps 3 --workers 3 --out results/eeg_final.jsonl
python -m eval.report results/eeg_final.jsonl
python -m eval.stats results/eeg_final.jsonl
python -m scripts.make_figures results/eeg_final.jsonl
```

Do not mix development and final logs, or model settings. The runner resumes
completed units by scenario, mode and repetition. Before final analysis, confirm
144 unique runs with the expected scenario IDs and repetitions. Store the
model ID, code commit, timing, token totals, errors and complete raw final logs
with the final results. The held-out evaluation has not been run.


## Development pilot (December 25, 2026)

Using the TAMU AI Gateway, `claude-haiku-5-5`, three concurrent workers,
one repetition, and the first three development scenarios, all 12 units
completed without a reported unit failure. All 72 sessions ran with the real
LLM, and memory-enabled modes used real MCP and embeddings. The paired log
contains every scenario/mode combination. The figures below are exploratory
development results, not held-out or clinical validation.

| Mode | Field violation rate | Session success | All-later-session scenario success | Total tokens/scenario | Active facts/scenario |
|---|---:|---:|---:|---:|---:|
| No memory | 40.0% | 20.0% | 0/3 | 33,749 | 0 |
| Full history | 6.7% | 66.7% | 2/3 | 112,056 | — |
| Naive memory | 6.7% | 66.7% | 2/3 | 57,435 | 145 |
| Selective pipeline | 6.7% | 66.7% | 2/3 | 52,000 | 6 |

Across the twelve units, 375 inference requests consumed 594,190 input and
171,528 output tokens. At the catalog rates ($0.10/M input and $0.50/M output),
the estimated allowance consumed is $0.145183, excluding the one separate
preflight (522 input and 33 output tokens). These are token-derived estimates,
not an invoice. The raw development JSONL and console log remain local.

Important limitations discovered in this pilot:

- In the stable case, all three context-preserving modes selected
  participant-independent splitting instead of the explicitly requested
  synthetic random-window target; thus each failed all five scored sessions.
  Participant-independent splitting may be a scientifically preferable choice,
  but the task scores adherence to fictional decisions, not methodological
  correctness. This is a genuine decision-consistency miss, not an API failure.
- Strict regex-based reconciliation scored both memory modes 0/2. In the
  selective pipeline, the earlier dataset and metric entries were in fact
  marked superseded, but the active replacement statements still explicitly
  mentioned the previous values. The inherited lexical scoring cannot
  distinguish these historical mentions from assertions of active decisions.
  The observed retrieval precision (naive 63%, selective 67%) and stale/wrong
  fractions (naive 13%, selective 20%) share this limitation.
- The selective pipeline stored fewer active entries, but that alone does
  not demonstrate better recall of all relevant research details.
- Do not tune on the final split. Review the observed development-only
  scoring limitations and freeze the scoring protocol before collecting
  any held-out results.


## Protocol freeze (December 25, 2026; before held-out inference)

The development pilot remains immutable and is scored with the legacy
lexical metric. Directional-replacement-v1 now excludes the historical
value in explicit same-clause replacements (e.g. NEW replacing earlier OLD,
replaced OLD with NEW, from OLD to NEW, or OLD superseded by NEW). Separate
assertions of OLD still count as active conflicts; superseded records do not.
The same deterministic helper is used for retrieval labels, store labels,
and reconciliation across both memory-enabled approaches; the enum-based
decision score is identical across all four modes and unchanged. The
heuristic cannot resolve unrestricted language, modality or negation.

Re-scoring the four development change-run final stores using the new rule
changes selective memory from 0/2 to 2/2 and leaves naive memory at 0/2.
Original retrieval labels cannot be reconstructed without the retrieved
text, so the legacy pilot retrieval figures are not compared directly with
the corrected held-out results. The stable-case errors remain unchanged.

Freeze: 12 held-out scenarios, four modes, three repetitions, six sessions;
same prompts, model, embedding model, retrieval and write policies as the
pilot, with corrected scoring only. TAMU Gateway, exact model
`claude-haiku-5-5`, provider defaults (no explicit sampling temperature),
three workers, zero automatic gateway retries. All completed units are
retained. On a transient execution failure, resume missing units only using
the same configuration; retain and disclose failure logs. No prompt,
scenario, or scoring tuning after held-out inference begins.

Preflight: campus dashboard at 1:01 AM Central showed $19.85 remaining
commercial allowance and 376 requests ($0.15) from the pilot and preflight.
Pilot-based projection: approximately 4,500 inference requests, 7.13M
input tokens, 2.06M output tokens, $1.74 allowance consumption, and about
45–75 minutes at three workers. Actual runtime and usage may vary. The
university endpoint is explicit, and there is no personal-billing fallback.
