runs: 144; scenarios: 12

### ALL
| mode | field violation rate | session success | scenario success | tokens/scenario (total) | of which pipeline | retrieval precision | stale/wrong retrieved | active facts stored |
|---|---|---|---|---|---|---|---|---|
| no_memory | 47.4% (46.7%-48.7%) | 6.7% | 0.0% | 32,258 (32,110-32,424) | 0 | n/a | n/a | 0.0 |
| full_context | 10.9% (10.3%-11.7%) | 48.3% (46.7%-50.0%) | 38.9% (33.3%-41.7%) | 116,594 (116,100-117,511) | 0 | n/a | n/a | - |
| naive_memory | 14.6% (13.7%-16.0%) | 38.9% (28.3%-48.3%) | 27.8% (16.7%-41.7%) | 63,199 (61,990-63,973) | 15,023 (14,668-15,252) | 66% | 16% | 151.9 (148.2-155.8) |
| pipeline_memory | 12.4% (9.7%-14.7%) | 45.6% (40.0%-53.3%) | 30.6% (25.0%-33.3%) | 52,586 (52,328-52,800) | 16,595 (16,492-16,661) | 82% | 13% | 5.3 (5.2-5.3) |

### stable
| mode | field violation rate | session success | scenario success | tokens/scenario (total) | of which pipeline | retrieval precision | stale/wrong retrieved | active facts stored |
|---|---|---|---|---|---|---|---|---|
| no_memory | 48.0% (46.0%-50.0%) | 15.0% | 0.0% | 31,517 (30,002-32,632) | 0 | n/a | n/a | 0.0 |
| full_context | 10.7% (10.0%-12.0%) | 46.7% (40.0%-50.0%) | 41.7% (25.0%-50.0%) | 116,424 (111,120-120,578) | 0 | n/a | n/a | - |
| naive_memory | 16.0% (15.0%-17.0%) | 36.7% (25.0%-50.0%) | 33.3% (25.0%-50.0%) | 60,957 (59,875-62,630) | 14,798 (14,708-14,962) | 71% | 11% | 150.4 (146.0-155.8) |
| pipeline_memory | 14.3% (13.0%-15.0%) | 38.3% (35.0%-40.0%) | 25.0% | 51,134 (49,023-52,297) | 16,266 (15,892-16,578) | 83% | 10% | 5.2 (5.0-5.5) |

### change
| mode | field violation rate | session success | scenario success | tokens/scenario (total) | of which pipeline | retrieval precision | stale/wrong retrieved | active facts stored |
|---|---|---|---|---|---|---|---|---|
| no_memory | 52.7% (51.0%-54.0%) | 5.0% | 0.0% | 32,667 (31,808-33,463) | 0 | n/a | n/a | 0.0 |
| full_context | 17.7% (15.0%-21.0%) | 20.0% (15.0%-25.0%) | 8.3% (0.0%-25.0%) | 113,572 (109,507-117,324) | 0 | n/a | n/a | - |
| naive_memory | 20.0% (19.0%-21.0%) | 15.0% (10.0%-20.0%) | 0.0% | 66,009 (64,791-67,501) | 15,308 (14,536-15,859) | 61% | 20% | 154.9 (150.2-159.5) |
| pipeline_memory | 16.3% (11.0%-23.0%) | 31.7% (25.0%-45.0%) | 25.0% | 53,638 (52,877-54,086) | 16,676 (16,543-16,918) | 81% | 18% | 5.2 (5.0-5.2) |

### change_noise
| mode | field violation rate | session success | scenario success | tokens/scenario (total) | of which pipeline | retrieval precision | stale/wrong retrieved | active facts stored |
|---|---|---|---|---|---|---|---|---|
| no_memory | 41.7% (41.0%-42.0%) | 0.0% | 0.0% | 32,589 (31,178-33,598) | 0 | n/a | n/a | 0.0 |
| full_context | 4.3% (4.0%-5.0%) | 78.3% (75.0%-80.0%) | 66.7% (50.0%-75.0%) | 119,786 (118,069-121,219) | 0 | n/a | n/a | - |
| naive_memory | 7.7% (6.0%-10.0%) | 65.0% (50.0%-75.0%) | 50.0% (25.0%-75.0%) | 62,632 (60,813-64,544) | 14,962 (14,743-15,265) | 66% | 16% | 150.4 (148.5-152.2) |
| pipeline_memory | 6.7% (5.0%-9.0%) | 66.7% (55.0%-75.0%) | 41.7% (25.0%-50.0%) | 52,986 (51,644-55,082) | 16,844 (16,355-17,525) | 83% | 11% | 5.4 (5.2-5.8) |

### conflict handling (change scenarios: new value active AND old value gone)
- naive_memory: 0% of 24 change-runs
- pipeline_memory: 62% of 24 change-runs

### store hygiene at end (avg per scenario)
- naive_memory: active=151.9 (current=56.6, stale=13.2, wrong=11.0, junk=71.1); total incl. superseded=151.9
- pipeline_memory: active=5.3 (current=4.4, stale=0.4, wrong=0.2, junk=0.2); total incl. superseded=6.0

### cumulative tokens (agent + pipeline) through session k, mean per scenario
| mode | s1 | s2 | s3 | s4 | s5 | s6 |
|---|---|---|---|---|---|---|
| no_memory | 6,032 | 11,238 | 16,774 | 21,742 | 26,976 | 32,258 |
| full_context | 5,846 | 18,151 | 35,543 | 57,459 | 84,544 | 116,594 |
| naive_memory | 8,437 | 19,871 | 30,819 | 41,567 | 52,344 | 63,199 |
| pipeline_memory | 8,153 | 17,511 | 26,451 | 35,195 | 43,988 | 52,586 |

### memory-agent calls: avg memory searches per session (sessions>=2)
- naive_memory: 1.0 search calls/session
- pipeline_memory: 1.0 search calls/session
