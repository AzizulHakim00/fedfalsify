# E07-D2 final audit — 2026-12-12

**COMPLETE_DEVELOPMENT.** 18 conditions, 162 primary receipts (159 successes), 36 sensitivity receipts, 36 GP searches at 50 generations, 176 Bayesian attempts. All included evidence hashes match. This audit is based on the uploaded final ZIP, not a rerun.

## Evidence integrity
Archive SHA-256: 95e4cf92f44319c81a8342b940696e0b8ca0edcf6273e014f9d55aa8009e31d8. 1,897 included hashes matched; 429 receipts and 2,096 references reconciled; all six pinned source hashes match. Independently recomputed 5,403 exported metrics from 378,880 prediction records (max absolute discrepancy 8.88e-16); no target mismatch, duplicate rows within evaluation, nonfinite values or invalid interval ordering. All 176 diagnostic flags reproduced from exported per-client summaries (6,585 parameter records, 663 sampling events). This does not recompute diagnostics from raw draws. 648 binary artifacts (486 PKL, 162 NetCDF) are omitted from the ZIP, so their contents cannot be independently verified. Preserve on Drive. All 108 selected fixed solvers report convergence and no fallback.

## Main findings
See method_summary.csv (exported numeric values). Adaptive Group shifted/common NMSE .002361/.017020; blind .002253/.022295; structured .002756/.017519; DSL .003693/.026948; Dirty .004833/.027335. Adaptive has 36.05% and 51.14% lower mean shifted NMSE than DSL and Dirty; 14.33% lower than structured. Blind is 4.60% lower than Adaptive on shifted NMSE, but common NMSE is 30.99% higher. All three seed clusters favor blind for shifted mean. Fixed dictionary contains true generating terms: do not claim open-search superiority in general.

Identifiable structure (12 conditions): Adaptive TP/FP/FN=128/19/31, exact 3/12; blind 134/15/25, exact 3/12; structured 136/29/23, exact 2/12; DSL 138/52/21, exact 0/12; Dirty 142/59/17, exact 0/12. Weak subset: Adaptive recall 69.79%, blind 75.00%, DSL 81.25%, Dirty 85.42%; no fixed method achieves exact recovery on weak subset. Shared/local scoring uses declared recentering even for blind predictions; not assumption-free structural identification.

## Paired BFSR
88 shared candidates: original 77/88 PASS; domain 85/88 PASS; eight rescued, zero sampling regressions, three both fail. Eight original-only failures are NaN-to-integer errors; three pairs fail IndexError in D2_02_02, unresolved. Diagnostic qualification original 50/88, domain 54/88 (five gained, one lost). Primary condition success 15/18 vs 18/18; screened success 12/18 vs 14/18. On 15 common-success conditions, corrected shifted NMSE .193121 vs original .199658 (3.27% lower, 3 better, 10 tied, 2 worse); no general predictive superiority. Nine of 18 corrected primary winners pass diagnostics, so convergence remains an issue. Across successful fits 104/162 qualify. Observed worst Rhat 2.845, bulk ESS 4.66. No selective failure deletion.

## Recovery
D2_02_05 earlier failed checkpoint population validation; final recovery receipt shows resumed generation 0, completed 50, same adapter hash, native source unchanged as declared. Do not claim root cause fixed; record retry provenance. Nine searches report generation resumption; recorded search time 58.76 h plus 2.62 h fit time, excluding abandoned work and other overhead. Native multiprocessing not bitwise guaranteed.

## Decision
Freeze E07-D2. Prioritize E07-E weak mechanism recovery with train-only selection, blind vs supplied-assumption ablation, conservative support expansion and worst-client/common domain error. Use small prespecified development pilots before a larger comparison; retain exact failures and all earlier stages. External validation and independent confirmation remain pending. Only three independent development seed clusters, not a confirmatory statistical study. No further GP rerun needed just to complete E07-D2.
