# FedFalsify-IS — Research workspace

A longitudinal experimental research project on federated symbolic discovery, heterogeneous mechanisms, identifiability, and guarded scientific inference. **Development research, not a validated clinical system or a publication-ready superiority claim.**

Start with [research/JOURNEY.md](research/JOURNEY.md) and [research/NEXT.md](research/NEXT.md). The latest milestone is [E07-D1](research/E07D1/AUDIT.md), a completed engineering pilot with recorded Bayesian failures. Do not rerun completed milestones simply to populate GitHub.

## Organization

- `research/E01-E02/`: historical reproduction and diagnostic experiments.
- `research/E03/`, `E04/`, `E05/`, `E05C/`, `E05D/`, `E05E/`: discovery, revisions and inference.
- `research/E06A/`, `E06B/`, `E06C/`: genuine heterogeneity and identifiability.
- `research/E07A/`, `E07B/`, `E07C/`, `E07D1/`: external competitor protocol, author reproduction, matched structured baselines and symbolic-regression pilot.
- Each stage uses `source/` for notebooks, scripts and validation reports; `evidence/` for immutable original archives; `results/` for readable tables. See the [archive catalog](research/ARCHIVE_CATALOG.csv) for available evidence fingerprints. **A catalog entry is not proof that the corresponding ZIP is already on GitHub.** Binary archive transfer is pending until the organized backup is synchronized from a local authenticated Git client.
- Existing historical notebooks at the repository root and under `fedfalsify-mvi/` are retained unchanged. Output-heavy legacy notebooks, raw execution logs and drafts are held in the private backup pending publication review.

## Reproduction and continuation

Use the stage's exact frozen notebook and matching original archive; never substitute an archive with a different SHA-256. Default environment and seeds are recorded in the notebook, worker and protocol. Run one active Colab CPU session unless the specific protocol says otherwise. Save complete model/checkpoint artifacts to Google Drive, export lightweight evidence, independently audit, then commit source, tables, fingerprints and failures to GitHub. Never overwrite frozen evidence or use protected confirmation seeds for development.

Next: E07-D1R operator-domain diagnosis, followed by a fair full-budget E07-D2 comparison, external validation, independent confirmation, and manuscript. The earlier stages are development evidence, not independent pooled confirmatory samples.
