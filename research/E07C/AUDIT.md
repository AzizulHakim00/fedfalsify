# E07-C matched structured baselines

The completed export contains 432 synthetic development conditions and 12 methods, with 5,184 unique prediction rows and the same condition/method keys in the structure table. The audit recomputed the 24 aggregate prediction rows from condition-level errors and the exact-recovery and term confusion counts for the 24 genuine-heterogeneity summary rows. The archive contains 2,640 reported paired contrasts across five CSVs.

| Method | Standard average NMSE (288 conditions) | Weak average NMSE (144 conditions) |
| --- | ---: | ---: |
| Adaptive Group | 0.002870 | 0.003641 |
| Data Shared Lasso, sample weights | 0.003831 | 0.004734 |
| Dirty Model, sample weights | 0.004211 | 0.005069 |

The standard and weak NMSE differences favor Adaptive Group in the archive's descriptive paired intervals across 12 seed clusters. Adaptive Group has 86.95% term precision overall in standard conditions and 69.21% recall under weak signals. On the 288 genuine-heterogeneity conditions, it recovered the exact structure in 28 (23/144 standard and 5/144 weak). Standard common-distribution NMSE in genuine heterogeneity was 0.008808 for Adaptive Group, 0.006843 for Data Shared Lasso, and 0.007295 for Dirty Model. The choice of endpoint therefore matters.

The comparison uses a shared fixed feature library, matched splits, and implementations of the published baseline objectives. It provides synthetic development evidence for the tested endpoints. Open symbolic search, external datasets, protected confirmation and general superiority remain unestablished.

[Prediction summary](results/prediction_summary.csv) · [Heterogeneous predictions](results/prediction_heterogeneous.csv) · [Heterogeneous structural results](results/structure_heterogeneous.csv) · [Reported prediction contrasts](results/prediction_paired.csv) · [Protocol](protocols/protocol.json) · [Executed worker](source/FedFalsify_E07C_Worker.py)
