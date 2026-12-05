# FedFalsify-IS E07-A: external comparison protocol (draft v1)
Date: 2026-12-04. Status: targeted literature audit; no external benchmark results yet. Freeze this design only after competitor engineering pilots; record amendments before scientific evaluation.

## Frozen evidence
- E05E archive SHA256: ba96808ace176f40ba456ecd8f4851851d1ec259310deec48ba529605eab1ffa
- E06C archive SHA256: b2ff6eece7d2b509080c1441f796917bc3ed797f7ab0559b84cfa7da3a4a9413
- E06C worker SHA256 (standalone file): 38f5e8658a941a6d1bc62943d557e85f380b60d5ff6199427a168ec239993816
- C0 and Adaptive Group remain distinct candidates; Full Direct is the conservative inference reference. Hybrid Complete is exploratory. E06C HOLD (7/9); do not reinterpret as a pass.

## Literature map
| Reference | Role | Source | Readiness |
|---|---|---|---|
| Dong et al. (2023), FSL-GEP | direct federated SR | https://doi.org/10.1109/TETCI.2022.3201299 | author code not verified; paper-based reproduction only if independently validated |
| Billa et al. (2025), BFSR | direct federated Bayesian SR | https://doi.org/10.1109/ICDM65498.2025.00114 | public supplementary repo https://github.com/mattiabilla/BFSR; execution pending |
| Russeil et al. (2024), MvSR | multi-dataset parametric SR | https://doi.org/10.1145/3638529.3654087 | analysis code https://github.com/erusseil/MvSR-analysis; execution pending |
| Symbolic Regression for Shared Expressions (2026) | partial parameter sharing | https://link.springer.com/book/10.1007/978-3-032-36229-2 | chapter/code full audit pending |
| FedKANs | distributed dynamical symbolic models | https://doi.org/10.1016/j.jai.2025.11.005 | scope and implementation pending |
| Gross & Tibshirani (2016), Data Shared Lasso | shared/deviation sparse baseline | https://pmc.ncbi.nlm.nih.gov/articles/PMC5650251/ | implement original weighted objective and validate |
| Ollier & Viallon (2017), stratified Lasso | reference-stratum overlap | https://academic.oup.com/biomet/article-abstract/104/1/83/2929347 | implement documented variant if distinct |
| Jalali et al. (2010), Dirty Model | multi-task support overlap | https://proceedings.neurips.cc/paper/2010/hash/00e26af6ac3b1c1c49d7c3d79c60d000-Abstract.html | MuTaR candidate https://hichamjanati.github.io/mutar/; verify objective |
| Zou (2006), Adaptive Lasso | established adaptive weighting | https://doi.org/10.1198/016214506000000735 | conceptual antecedent |
| Simon et al. (2013), Sparse-Group Lasso | established group/within group penalties | https://doi.org/10.1080/10618600.2012.681250 | conceptual antecedent |
| Meinshausen & Buehlmann (2010), Stability Selection | established selection framework | https://doi.org/10.1111/j.1467-9868.2010.00740.x | no formal control claimed for E06C |
| Berk et al. (2013), Valid Post-Selection Inference | inference after model choice | https://doi.org/10.1214/12-AOS1077 | conceptual antecedent |
| Distilling identifiable and interpretable dynamic models from biological data (2023) | identifiability in scientific discovery | https://pmc.ncbi.nlm.nih.gov/articles/PMC10615316/ | distinct dynamic setting |
| SRBench | external benchmarks | https://github.com/cavalab/srbench | pin dataset/release and license before execution |

## Comparison tracks
A. Fixed grammar: same basis matrix, partitions and identification metadata for all eligible methods. Compare adaptive/group/DSL/dirty/ridge/pooled/local. Also run unrestricted shared/local DSL with its native objective and recenter only for declared target evaluation. A hard constraint variant is a separate adaptation.
B. Native expression search: BFSR, FSL-GEP if reproducible, MvSR (centralized/multiview), and a strong centralized symbolic baseline chosen before test. Run authors' original settings on a public example first; separately label common-budget and grammar-restricted adaptations. C0/Adaptive Group are fixed-library comparators, not unrestricted search. Report grammar representability and access to precomputed basis. No oracle grammar chosen using test truths.
C. Inference: same estimands and independent inference data, full-dictionary HC3 versus reduced conditional intervals, native Bayesian posterior summaries separately. Report marginal and simultaneous coverage, declaration rate, false declaration rate, true support recall, abstention, and ambiguity. Never interpret an absent native uncertainty output as zero risk. Compare Bayesian and frequentist outputs by empirical coverage only for aligned targets.

## Planned evaluation (not executed)
- Engineering pilot: six E06 scenario types; independent engineering seeds, not protected. Validate published implementation against public examples, objective values and small exact fixtures. Record version/commit, dependencies, license, data checksums and numerical agreement. Missing or broken code stays explicitly unavailable, not silently substituted.
- Proposed development comparison seeds: 61001–61012, E06C-style 432 conditions for fixed grammar. E05 track uses a fresh disjoint seed range (proposed 63001–63012); verify source's reserved ranges before using either. Keep protected 11001–11999 untouched. Source/dataset checksums frozen before scientific runs.
- Native SR initial benchmark: F5-noise and public Pollen/Houses/Breast T. datasets if available; private DEXA excluded unless lawful access; Feynman known-law cases selected before outcomes, including out-of-library cases. Record actual versions, split and partition manifests.
- Equal data partitions where possible (60% training with internal 45/15 split, 20% validation/revision, 20% inference, separate test), no leakage from test truth. All methods get same identification metadata when applicable; those lacking decomposition output are N/A for native recovery. Optional postprocessing clearly named and scored separately.
- Native budget and common resource budget separate; log CPU threads, time, memory, objective evaluations, search trials, messages and bytes by direction; distinguish simulated communication from network measurements. Do not infer privacy guarantees.
- Primary fixed-dictionary endpoints: in-distribution and common-distribution NMSE, support precision/recall and exact recovery separately for homogeneous and genuine heterogeneous conditions (standard/weak); compare Adaptive Group against DSL and Dirty Model. Primary native SR endpoints: test NMSE, expression complexity, recovery on known-law representable tasks. Record failures, timeouts and unrepresentable cases; no complete-case deletion without sensitivity analysis.
- Paired comparisons by shared seed/dataset; 10,000 cluster bootstrap draws, multiplicity-aware prespecified confirmatory contrasts; separate development exploratory results. Report per-dataset results and uncertainty rather than pooling all repeated rows as independent. No changes based on protected test outcomes.
- Persist CSV/PKL/NPZ and native equation/posterior artifacts, original source pins, run manifest, progress and resumable checkpoints. Report all failed runs. E07A is a protocol proposal, not a completed reproduction, exhaustive systematic review, or novelty proof.

## Claim boundaries
Known: federation, adaptive Lasso, sparse-group penalties, shared/local decomposition, reference strata, estimable contrasts, Bayesian uncertainty, and sample-splitting are established ideas. Candidate contribution: evidence-aware separation of predictive revision, declared-estimand mechanism recovery, and independent scientific declarations across covariate shifts, mechanism shifts and observational equivalences. Stronger novelty claims require source-level comparison and external tests. Do not claim first, guaranteed certification, causal discovery, formal privacy or client fairness. E06C genuine heterogeneous exact recovery 21/288, Full Direct eligible coverage 328/336 with low recall, Hybrid Complete 321/336 and conditional intervals. Preserve the negative findings.
