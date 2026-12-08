# Medrisk-Varify-2 — Data Licensing

Rules for every dataset this repo touches. This repo is PUBLIC: anything
pushed here is visible to everyone, so the rules below are enforced by
`.gitignore` AND by the push allow-list in `utils/automation.py`
(`_is_push_allowed()` refuses `data/raw/` and anything outside the
allow-list). When in doubt, do not push it.

## HealthContradict

- Source: public repo `github.com/tinaboya/HealthContradict`
  (checked commit `97925bf`), paper arXiv:2512.02299.
- **The public repo has NO LICENSE file.** Default position: no
  redistribution; non-commercial academic use only.
- Permission request SENT 2026-12-08 from the university address to
  the corresponding author, Boya Zhang (Faculty of Medicine,
  University of Geneva, `boya.zhang@unige.ch`), asking for permission
  for non-commercial academic thesis use with citation, including any
  conditions on sharing derived numeric window-level scores without
  raw text, and any licence text to cite.
- Reply requested by **12 December 2026**. Decision point:
  **14 December 2026**. If no reply, or if the terms block use, raise
  it with the supervisor (Dr. Tania Islam) before the supervisor
  topic decision on **18 December 2026**.
- Until written permission arrives: use the data for analysis only.
  Never push HealthContradict raw text, documents, or question text
  to this repo. Derived numeric scores (window-level scores, hashes,
  aggregate metrics) only, as the permission request describes.

## HealthFC

- Licence: **CC BY-NC-ND 4.0**.
- Never push raw or transformed HealthFC data to this public repo —
  not the claims, not the evidence text, not derived datasets. Only
  split IDs / hashes and aggregate metrics.

## Other public datasets (SciFact, MedHallu)

- Use only their public releases, downloaded fresh inside Kaggle.
- Same public-repo rule: no raw text in the repo, no raw text in
  manifests (hashes and IDs only), aggregate metrics only.

## Public-repo rules (apply to every dataset)

1. Only code, split IDs / hashes, aggregate CSV metrics, plots, and
   `CHECKPOINT.md` are ever pushed.
2. `data/raw/` is blocked by `.gitignore` and refused by
   `git_push_outputs()`; `*.parquet`, model files (`*.pt`, `*.bin`,
   `*.safetensors`), `.env`, and `*.log` are blocked by `.gitignore`.
3. Files over 50 MB are refused by `git_push_outputs()` — large
   artifacts go to GitHub Releases via `upload_release_asset()`,
   which uploads under a versioned name on collision and never
   deletes an existing asset.
4. Manifests contain hashes, IDs, and numbers only — never raw
   dataset text.
5. A licence question is a blocker, not a footnote: if a dataset's
   terms are unclear, stop and ask before using it.
