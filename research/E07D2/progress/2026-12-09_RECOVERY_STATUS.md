# E07-D2 progress — 9 December 2026

**PARTIAL — 7/18 conditions (38.89%).** Evidence level: user-supplied console logs, not an independent audit of the latest result ZIP.

| Condition | Regime | Status |
|---|---|---|
| D2_01_01 | covariate_only | Complete |
| D2_01_02 | minority_sparse | Complete; numerical pilot independently audited |
| D2_01_03 | mean_centered | Complete after timeout and generation-46 recovery |
| D2_01_04 | reference_anchor | Complete |
| D2_01_05 | unconstrained | Complete |
| D2_01_06 | rank_alias | Complete |
| D2_02_01 | covariate_only | Complete |
| D2_02_02 | minority_sparse | Partial: six fixed methods PASS, federated search PASS, centralized GP generation 33/50 |
| D2_02_03 through D2_03_06 | Remaining regimes | Pending (10 conditions) |

Latest console: 147 receipts verified on resume, 69/162 primary evaluations committed, 15/36 searches committed, 40 Bayesian fits committed, 783/1800 nominal GP generations saved. Latest stop was KeyboardInterrupt while waiting on the centralized GP subprocess, after the 60-second heartbeat at generation 33. This is not evidence of a numerical failure; exact cause and time lost are unknown.

Original BFSR: 14/20 fits PASS, 6 FAIL; domain-consistent BFSR: 20/20 PASS. Primary successful condition evaluations 5/7 vs 7/7. Diagnostic-screened successful conditions 3/7 vs 4/7. These are log-derived descriptive counts, not predictive performance or convergence claims. Preserve failures, do not selectively rerun failed models.

## Recovery engineering

The local 21-check validation is archived unchanged. Subsequent user runtime logs report the native two-generation fixture PASS, then actual benchmark resume of D2_01_03 from generation 46 after a 14,400-second timeout; the search completed all 50 generations. D2_01_06 centralized GP also resumed from generation 33 and completed. The adapter keeps three committed snapshots outside the stage folder; the original scientific worker and protocol remain unchanged. A partial generation can be lost. Multiprocessing scheduling means bitwise replay is not guaranteed. Retain restart provenance for runtime interpretation.

## Continue

Open source/FedFalsify_E07D2_Resume.ipynb in Colab, choose CPU, mount the same Drive, and set MAX_NEW_CONDITIONS = None and STAGE_TIMEOUT_SECONDS = 21600. Run the same single cell. Skip completed conditions and expect the current centralized search to restore generation 33 and work on 34, subject to checkpoint verification. Do not run two copies against the same output directory. Preserve gp_recovery, source, cases, fixtures and run_logs on Drive. Do not modify the frozen 100 population, 50 generations, two workers, candidate cap 8, four chains and 500 draws.

Next numerical audit: upload the latest FedFalsify_E07D2_Partial_Tables.zip; only the earlier one-condition archive is currently available to the reviewer. Final milestone: 18 conditions and 162 primary receipts, with failure denominators and sensitivity evaluations. Subsequent plan: E07-E method improvements; E08 external validation; E09 independent confirmation; E10 manuscript. No protected confirmation seeds used.
