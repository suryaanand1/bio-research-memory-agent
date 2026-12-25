# Held-out EEG execution and validation ledger

- Frozen collection commit: `a70c5ff2bccb01dc7ea38cf6fcf3acb6aaff1f1c` (local freeze made before held-out inference).
- Provider: TAMU AI Gateway; model: `claude-haiku-5-5`; scoring: `directional-replacement-v1`; all 144 records match.
- Initial detached attempt: 1:03:03 AM Central, December 25, 2026; 144 unit failures, all connection refused. See [redacted failure ledger](eeg_final_detached_failure_redacted.txt). The gateway dashboard did not count these failed connections.
- Successful launch: 1:03:27 AM Central; 92 units completed by 1:39:42 AM, no logged unit failures. Cause of interruption unknown. [Original successful-run log](eeg_final.log).
- Local Terminal resume: approximately 11:15 AM Central; 52 missing units completed by 11:36:54 AM, no logged unit failures. [Resume log](eeg_final_resume.log).
- Exactly 144 unique expected keys, no missing or extra keys, complete six-session sequences. No completed unit rerun. All original 92 records are the exact byte prefix of final JSONL.
- Offline verification: per-session truths and exact decision scores match frozen code; retrieval label sums match counts; token totals reconcile across sessions and usage categories; final store labels and conflict scores reproduce; successful logs match all 144 checkpoint keys and initial failures cover all 144 keys. Retrieved text is not saved, so individual retrieval labels cannot be independently reconstructed.
- Regression suite: 49 passed in 1.33 s (Python 3.12, macOS). Both frozen comparison figures visually checked.
- Final recorded usage: 4,612 successful requests; 7,437,666 input and 2,089,259 output tokens (9,526,925 combined; estimated $1.7883961 at pre-recorded catalog rates).
- University dashboard refreshed 11:46 AM Central: 5,033 requests, $2.00 commercial allowance consumed and $18.00 remaining; zero gateway-reported errors. Dashboard is cumulative daily usage (includes pilot, preflight, and any uncheckpointed calls), not a final-only invoice. No personal-billing services used for this evaluation.

## SHA-256 (original, unchanged local files)

| File | SHA-256 |
|---|---|
| eeg_final.jsonl | c65cd0bdaa9d57ae10b30b67a2be0a29d5e25222a57b57ce08fe5ca5e9df4208 |
| eeg_final_before_resume_20261225.jsonl | afa8cf025afbcbeef16fc6c9e2a36e6d8a6b119837d60cb913de5c18374a8f98 |
| eeg_final.log | b37600c5ad6ad8bcacc3a421d212ec2397302f9e7018dc2fbbed112a2dc7c0cc |
| eeg_final_resume.log | 10ef81be18e599f42982e91ea54f0ec4b57001d31089bf30aaf3d12b18daaf50 |
| eeg_final_detached_failure.log | 873dcb0fe943410a78b63fdf6fdb0ac16169131c9f7a35ca15f0807a7b2facc7 |

Raw final results and successful-run logs are included without edits; the backup
and full detached failure traceback remain local to avoid sharing redundant data
and local system paths. The redacted detached ledger preserves all failure keys
and error classification. Credential and environment files are excluded.
