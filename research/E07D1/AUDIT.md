# E07-D1 — Controlled BFSR engineering pilot audit

## Status
COMPLETE_ENGINEERING_WITH_FAILURES. All 6 conditions committed; 60/60 planned GP generations recorded. Successful checkpoint continuation after runtime disconnection. The final archive is not a full scientific benchmark and should be frozen as engineering evidence.

## Evidence
- Final archive SHA-256: 04aabc7520456bcd3cc992c8cf856edafa3c6a3a8f6016691b8525b5c3cee4db (1,395,304 bytes).
- Partial archive SHA-256: 7db4d4547f5e61928eb46f683fede4c9ec2e085445983858edc325aba9ff2606 (1,295,194 bytes).
- CRC checks passed. Final 174/174 included manifest hashes, partial 161/161. Final manifest 267 entries; 93 omitted binary artifacts not independently inspected.
- First five case directories unchanged between partial and final ZIPs. 117 included receipt references verified; 93 omitted receipt references match manifest fingerprints.
- Executed worker SHA-256: e1f1008817fb99706666b8f8782f65dbcf8bee761fefb2f267d20932d2e51455, matches supplied worker.
- BFSR pinned commit 111a153460c7df310b8ded05f6f25a58e0bff6a6, 39 source manifest entries. Environment lock SHA-256 791026c84142efdbb8c5d8941a892e0c2d8f265f97dbc3cf64be4e2277033c13.
- Recomputed 443 numerical values from 34,816 prediction records, 68 client-method records, 17 successful method-condition records and 40 client/domain coverage rows; max absolute discrepancy 8.88e-16. Predictions unique within method/client/domain/row, finite, matched targets; nested intervals verified. 18 planned method-condition records, one explicit BFSR failure.

## Results
Population 20; 10 generations per condition; 200 SMC draws, 2 chains; K=4; training 192 per client, independent test 256 per client per domain. Original BFSR grammar extended by existing sin/cos operators. No test features or outcomes supplied to GP or Bayesian fitting by worker design. Engineering seeds 63991–63996; not confirmation seeds.

| Case | Regime | Adaptive NMSE | Pooled BIC NMSE | BFSR NMSE | Successful candidates |
|---|---|---:|---:|---:|---:|
| D1_01 | Covariate only | .000197 | .000096 | .794777 | 2/2 |
| D1_02 | Weak minority sparse | .003403 | .016309 | .538497 | 4/4 |
| D1_03 | Mean centered | .001265 | .331795 | 1.031487 | 8/8 |
| D1_04 | Reference anchor | .002953 | .101409 | 1.138535 | 8/20 |
| D1_05 | Unconstrained | .000671 | .096225 | .734015 | 3/3 |
| D1_06 | Rank alias | .004586 | .035192 | N/A (all failed) | 0/1 |

25/38 candidates passed (65.79%); 5/6 BFSR cases produced predictions, 4/6 all candidates passed. All successful winners maximize the recorded sum of client log marginals; all 25 sums verified. D1_02 winner gap 0.437562 log units, limited model-selection separation.

Matched five successful BFSR cases (descriptive averages only): Adaptive NMSE .001698 / common NMSE .005881 / worst-client MSE .009915; Pooled BIC .109167 / .226990 / .573487; BFSR .847462 / .770708 / 4.286313. Do not impute a zero for the sixth failed case. All six Adaptive NMSE .002179; pooled .096838. Pooled BIC beats Adaptive in the covariate-only case.

BFSR coverage among the five successful cases: shifted 95% coverage 93.6523%, 50% coverage 54.8242%, width95 5.847416; common 95% coverage 96.5039%, 50% coverage 59.4922%, width95 5.844470. Coverage on independent noisy outcomes, prediction error on noiseless mechanisms; not coefficient-level inference. Broad intervals may mask poor point prediction.

## Failure analysis
All 13 failed candidates report ValueError: cannot convert float NaN to integer in PyMC SMC update_beta_and_weights. Every failed expression contains Sqrt; at least one successful expression also contains Sqrt, so presence alone is not a sufficient condition. Likely mismatch of protected GP operators and Bayesian expression evaluation or invalid likelihood proposals, not proven without reproducing likelihood evaluations. D1_04 12/20 fail; D1_06 only candidate fails. Final selected posterior rounded R-hat <=1.01 across all five winners, minimum bulk ESS 281 and tail ESS 233. Two nonwinning D1_03 candidates have final reported max R-hat 1.02; earlier client-level warnings remain. Two chains and 200 draws are insufficient for strong convergence claims.

## Decision and limitations
Freeze E07-D1 as completed engineering evidence, not superiority evidence. No full-budget rerun of this pilot. Next: E07-D2 readiness work, reproduce protected operator/Bayesian domain discrepancy with deterministic fixtures; distinguish original unmodified BFSR from any explicitly labeled domain-consistent adaptation. Pre-register full-budget configuration, candidate-failure rules, shared-predictor versus heterogeneous comparisons, matched dictionary and open search tracks, independent seeds, intermediate diagnostics and failure-aware summaries. Do not tune on these test outcomes. Report all failures. Structural equivalence, coefficient certification, communication performance and protected confirmation are not validated here. Omitted binary models/checkpoints and raw posterior traces not independently inspected; GP/SMC not re-executed for this audit.
