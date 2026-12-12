# E07-D2 — Expanded matched symbolic regression benchmark

## Status
**COMPLETE_DEVELOPMENT — 18/18 conditions completed on 2026-12-12.** 162 primary evaluations (159 successes), 36 sensitivity evaluations, 36 GP searches and 176 Bayesian candidate attempts. The final numerical archive was audited: all 1,897 included evidence hashes match, 5,403 metrics independently recomputed. See [final scientific audit](results/final/FINAL_AUDIT.md), [machine-readable audit](results/final/audit.json), and [method comparison](results/final/method_summary.csv). Development only; no confirmation seeds used. Prior progress records are historical. E07-C, D1, D1R and D1R2 remain unchanged.

## Frozen protocol
- 18 development conditions: six mechanism regimes × three fresh seed clusters (64901–64903); four balanced clients; prespecified noise, strength and overlap settings. No confirmatory claims or protected confirmation experiment used.
- Six fixed-dictionary methods: Adaptive Group with supplied assumption, Adaptive Group blind, Structured Group, Pooled BIC, DSL sample and Dirty sample. Use exact E06C/E07C frozen estimator sources; record failures. DSL and Dirty are paper-objective implementations. Exact E07C worker SHA-256 c5029755c389e8d9766b3a01c0c1520e33bbdca8241279b5948c0d34db6e1414. Runtime epigraph objective check required.
- Three primary open-search arms: native BFSR parser/sampler, domain-consistent BFSR and centralized GP point predictor. Original/domain share identical federated GP candidate objects. Centralized GP runs separate pooled search. Matched nominal grammar, population 100, generations 50, two CPU workers, search seed and max 8 retained candidates. Ranking uses training-only pooled BIC proxy. This is 25× original pilot nominal population-generation slots, not guaranteed identical fitness calls, wall time, or author full budget. Bayesian arms use four chains × 500 draws per client, n0=96; native marginal-likelihood winner and separate diagnostic-screened sensitivity arms. Report failure denominators and common-success paired errors. No test-set tuning.
- 36 searches, at most 288 Bayesian candidate fits, 162 primary and 36 sensitivity evaluation receipts. Fixed-library structure estimates only where identifiable; open-search shared/local decomposition not comparable. Native fixture and external solver gates precede execution.
- First run one weak/high-noise condition at the full expanded budget, D2_01_02. After pilot audit set MAX_NEW_CONDITIONS=None. All committed receipts verified on resume. The operational recovery amendment now preserves GP generation boundaries; incomplete Bayesian candidate fits still repeat. Dedicated output E07D2_expanded_matched_v1. No extra competitor modifications during comparison.

## Local validation
22 local engineering checks passed, including three actual frozen ZIPs, all 18 deterministic data partitions, 24 historical client-training fingerprints, four actual frozen fixed-dictionary fits, prediction/coverage fixture, diagnostic gate, mock receipt recovery/export, corruption rejection, and readable single-cell notebook compilation. Native BFSR GP, Bayesian sampling, DSL/Dirty, and Drive execution have since run in Colab; see logs and the pilot tables. The original local validation is a historical record, not an assertion of full scientific completion. Worker SHA-256 7ce401b997055bb4d675dd129f15e33350d13065b62b1bdccaf197ce7c10083e. Recovery notebook, exact worker, operational adapter, source fingerprints, selected pilot tables, and progress records are now archived below. The final audit and selected summary table are now included. The full final ZIP and omitted checkpoint/posterior binaries remain outside GitHub.

## Current repository layout
- [Recovery notebook](source/FedFalsify_E07D2_Resume.ipynb) and [readable Python](source/FedFalsify_E07D2_Resume.py)
- [Frozen scientific worker](source/E07D2_worker.py) and [recovery adapter](source/E07D2_gp_recovery.py)
- [Local engineering validation](source/FedFalsify_E07D2_Resume_Validation.json) — 21 checks; native runtime validation subsequently reported in logs
- [Audited numerical pilot](results/pilot_D2_01_02/README.md) — selected tables from one condition only
- [Execution logs](logs/) and [historical December 9 progress](progress/2026-12-09_RECOVERY_STATUS.md)
- [Final results audit](results/final/FINAL_AUDIT.md) — December 12, 2026

## Historical resume configuration (E07-D2 is complete; do not rerun)
Use CPU, the same Drive directory and the same recovery notebook. Set MAX_NEW_CONDITIONS = None and STAGE_TIMEOUT_SECONDS = 21600. Keep the scientific budget unchanged. Preserve all checkpoint files on Drive. Do not launch a second concurrent writer.
