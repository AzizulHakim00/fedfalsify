# E07-D1R pilot audit and continuation

## Verified evidence
- Uploaded partial ZIP SHA-256: `0e8ce8f6aed4465f6e0d41d2df769c77b88c925ca1dcb9ec57edcad2ed7e872f`, matching the execution log.
- ZIP corruption check passed; 24/24 included manifest entries verified. All four receipt artifact references agree with the manifest. Nine omitted binary files cannot be independently verified from the ZIP.
- 4/76 attempts committed, 2/38 pairs, 0/12 selected-model evaluations. Partial is expected by the pilot limit.

| Condition | Candidate | Historical | Original replay | Sqrt-consistent replay |
|---|---:|---|---|---|
| D1_04 | 0 | FAIL | FAIL | PASS |
| D1_01 | 0 | PASS | PASS | PASS |

D1_04 candidate 0: original GP predictions finite 768/768; original Bayesian predictions contain 381 NaNs (59,136,60,126 per client), initial likelihood -inf, SMC ValueError. Sqrt-consistent predictions finite 768/768, equal to GP outputs on all four clients; initial outcome log probability -239.8, four sampling calls returned, log marginal -857.5462202115096, maximum reported R-hat 1.00. D1_01 control retained identical log marginal -684.8635634405399 and identical posterior diagnostic summaries. These findings support the specific square-root failure mechanism for the tested candidate only.

Native fixtures: original sqrt and nested sqrt disagree with GP in NumPy and PyTensor (4/7 finite), corrected variants agree (7/7 finite). Log and division discrepancies remain unchanged; power matched but had 6/7 finite. No other operator modifications approved during this replay.

## Continuation decision
Proceed with remaining 72 attempts, keeping original data, candidate inventory, pinned environment, 200 draws, 2 chains and seed fixed. Existing four attempts must be reused only after receipt verification. Full-budget E07-D2 remains pending the full diagnostic audit. No confirmation seeds used. Two-chain posterior summaries are not a convergence guarantee.

## Readability revision
A clean single-cell continuation notebook and standalone Python source were generated locally. Exact worker SHA-256 retained: `e8e92a6b02b503f1877ce225179d4297a627b9e7e4bbe603b071aa16a65336de`; protocol construction unchanged. Default run limit None. Cleaner stage, candidate, result and progress messages; full subprocess logs in run_logs; archive hash in archive_export.json. Local validation 23/23, including schema, frozen worker/protocol, archived evidence, mock exports, subprocess error and timeout handling. Actual new launcher has not been run end-to-end in Colab. Source package synchronization remains pending; its included sync script publishes into research/E07D1R/source_clean without overwriting conflicts. This commit publishes audit text, not the notebook or binary evidence.
