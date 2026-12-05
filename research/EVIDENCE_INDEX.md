# Research evidence index

Start with the [research timeline](JOURNEY.md) for claims and the [continuation guide](NEXT.md) for the next experiment. Each milestone folder holds source, protocols, lightweight evidence or result tables as available.

| Stage | Start with | Finding and decision |
| --- | --- | --- |
| Legacy | [Notebook index](legacy/NOTEBOOKS.csv) · [sealed Phase 1 review](legacy/PHASE1_FORENSIC_REPORT.md) | Exploratory lineage. The sealed review reconstructed eight harms and two PQCR-only repairs. Keep spent development evidence frozen. |
| E01–E02 | [Method summary](E01-E02/results/method_summary.csv) · [diagnostic decisions](E01-E02/results/diagnostic_decision.csv) | E01 matched 600 historical records with zero replay mismatches. E02 showed where oracle support improves recovery. Oracle results establish diagnostic headroom. |
| E03 | [Diagnostic decisions](E03/results/diagnostic_decision.csv) | Oracle nuisance conditioning improved support. The no-structural-oracle arm stayed on HOLD. |
| E04 | [Diagnostic decisions](E04/results/diagnostic_decision.csv) | J4 improved exact recovery from 174/192 to 185/192 and advanced to a pilot. The other joint arms stayed on HOLD. |
| E05 | [Gate ablation](E05/results/gate_ablation_summary.csv) · [decision](E05/results/diagnostic_decision.csv) | J4 rose to 356/384 exact versus 341/384 for A2 and failed the null-safety gate. |
| E05C | [Certificate summary](E05C/results/certification_summary.csv) · [decision](E05C/results/diagnostic_decision.csv) | C0 improved recovery to 370/384 versus 351/384 for A2 and stayed on HOLD due to null-local failures. |
| E05D | [Mechanism summary](E05D/results/mechanism_summary.csv) · [decision](E05D/results/diagnostic_decision.csv) | C0 reached 186/192 versus 177/192 for A2 and passed predictive gates. Certificate criteria are reported separately. |
| E05E | [Guarded inference](E05E/results/guarded_summary.csv) · [omitted-term screen](E05E/results/omitted_screen_summary.csv) | Natural high-noise guarded fallback improved truth-complete simultaneous coverage from 89.58% (naive reduced) to 90.63%. It flagged one of two naturally incomplete high-noise cases. The forced omission scenarios probe the screen under controlled omissions. |
| E06A | [Decomposition](E06A/results/decomposition_summary.csv) · [diagnostics](E06A/results/diagnostic_summary.csv) | The declared guard abstains on all 48 rank-alias and all 48 unconstrained cases. The legacy exact_n fields are evaluable denominators, including cases whose recovery indicator is zero. |
| E06B | [Development gates](E06B/results/development_decision.json) | Structured regression raised predictive and recovery performance on selected comparisons. Five of nine gates passed. |
| E06C | [Development gates](E06C/results/development_decision.json) · [inference summary](E06C/results/inference_summary.csv) | HOLD, seven of nine gates passed. Expanded hybrid complete certification recall was 33.81% for standard and 9.64% for weak signals. |
| E07A | [Comparison protocol](E07A/source/FedFalsify_E07A_Protocol.md) | Define separate fixed-library and open-search questions. |
| E07B | [Interrupted smoke attempt](E07B/results/interrupted) · [Recovery V3](E07B/results/recovery_v3) | Original smoke attempt stopped. Recovery V3 completed the author example with 7/7 candidates and R² 0.6922; this is checkpoint continuation under the native evaluation procedure. |
| E07C | [Matched-baseline audit](E07C/AUDIT.md) | Lower average NMSE and fewer false terms against the tested sample-weighted baselines. Weak-signal recall and exact heterogeneous recovery remain limited. |
| E07D1 | [Engineering audit](E07D1/AUDIT.md) · [audited results](E07D1/results/independent_audit) | Five of six cases produced BFSR predictions. The published audit records 25/38 candidate successes. Its original ZIPs are outside this upload batch. |

## Audit and provenance

- [Uploaded archive inventory](UPLOADED_ARCHIVES.csv) records actual uploaded names, fingerprints, CRC checks, and the number of checksummed members physically present. Both E06A filenames have identical bytes. The E01–E02 audit ZIP has a different outer hash from the earlier final-table export in the [historical archive catalog](ARCHIVE_CATALOG.csv). Preserve both identities.
- [Evidence provenance](EVIDENCE_PROVENANCE.csv) maps each published extract to its original ZIP member and SHA-256. [Archived source](ARCHIVED_SOURCE.csv) maps scientific source directly to the existing or imported file and records alternate snapshots.
- All 15 supplied FedFalsify ZIP copies passed their CRC checks. Across distinct outer ZIPs, the audit verified all 1,379 included members listed in their embedded SHA-256 manifests. The E01–E02 audit also contains 12 operational files absent from its manifest. Its outer checksum covers those bytes.
- Manifest entries for high-volume predictions, checkpoints and earlier dependencies may refer to files outside a table export. Retain the original private ZIPs and experiment directories to support replay. The pasted discussion is a record of the earlier audit and is kept outside Git.
- This review checked integrity, summary calculations and provenance. It did not rerun the Colab scientific experiments. Keep all numerical conclusions scoped to their original development cohorts.
