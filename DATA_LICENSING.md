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
- **Author permission GRANTED (2026-12-09 10:36 +06): Boya Zhang
  approved use of the HealthContradict dataset (reported by the
  user).** No email from her was found in either Gmail mailbox as
  of 10:36 +06 (university + personal checked), so the approval came
  via another channel. N8 protocol §1.3 hard gate #4 is fully
  satisfied (author permission + supervisor approval both in hand).
- **Supervisor determination (2026-12-09 10:34 +06): the supervisor,
  Dr. Tania Islam, approved use of HealthContradict in the thesis
  (reported by the user).** Per N8 protocol §1.3 hard gate #4, a
  supervisor/institutional determination is an accepted alternative
  to the author's permission; it now stands as the fallback to the
  author's grant above.
- **Evidence reference (recorded 2026-12-09 10:37 +06, per user
  instruction): ALL approvals are in place.** The author's approval
  message exists on another email account (not the two Gmail
  accounts checked — university + personal, no email from her there
  as of 10:36 +06). The user instructed that no further evidence be
  requested: author permission (Boya Zhang, reported 10:36 +06) +
  supervisor approval (Dr. Tania Islam, reported 10:34 +06) are
  recorded as in place for everything. Do not copy private
  correspondence into the repo. `configs/n8_config.json` keeps
  `protocol_status: DRAFT_PENDING_APPROVAL`, which alone blocks all
  empirical modes until the protocol/config lock.
- Re-checked 2026-12-09 10:33 +06: the public repo still has NO
  LICENSE file (`LICENSE` / `LICENSE.md` / `LICENSE.txt` / `COPYING`
  all 404 on main). The repo is public and the paper is published
  (npj Digital Medicine), but "public" is not a licence; the
  supervisor determination above is the authority for use.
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
