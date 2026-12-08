# Medrisk-Varify-2 — Quality Gates (N00-B)

The 15 setup gates required before any research execution. A failed
gate blocks GPU runs: GO for environment hardening; NO-GO for GPU
experiments until every setup gate passes.

| # | Gate | Acceptance criterion | Evidence |
| :--- | :--- | :--- | :--- |
| G01 | Credential isolation | No Phase 1 fallback | N00-B Phase E source scan (no plain-name `get_secret()` calls, no alias map) |
| G02 | Repository isolation | Writes restricted to V2 | Phase E + Phase B (all writes target `yeatasim-cse9/Medrisk-Varify-2` only) |
| G03 | Secret protection | No credential values in logs or URLs | Phase E `_redact()` unit test; askpass auth, no token in URL/argv/logs |
| G04 | GitHub read | Authenticated access verified | Phase A: repo read 200 |
| G05 | GitHub write | Test artifact committed successfully | Phase B: probe file created on scratch branch |
| G06 | Readback | Artifact contents independently verified | Phase B: readback byte-compare MATCH |
| G07 | Release backup | Versioned artifact uploaded and verified | Phase C: probe release upload + asset listing |
| G08 | Artifact immutability | Existing experimental artifacts protected from replacement | `upload_release_asset()` never deletes; collisions get versioned names. `delete_release()` is probe-cleanup only, called only with `n00b-probe-*` tags |
| G09 | Git synchronization | Safe synchronization without force-push | Phase D: `git pull --rebase` before push; no force-push anywhere in code |
| G10 | Telegram | V2 notification delivered | Phase A: Telegram send 200 + message arrives on the phase-2 bot |
| G11 | Checkpoint | Remote checkpoint reflects actual execution state | Phase D: `update_checkpoint()` + push; verified on GitHub after the run |
| G12 | Data protection | Raw and restricted data excluded from commits and releases | Push allow-list + `data/raw/` refusal + `.gitignore` (verified on GitHub); probe files are tiny JSON, no dataset content |
| G13 | Software tests | All required unit tests pass | Phase E + `automation.py --smoke` (redaction, checkpoint tests) + `py_compile` |
| G14 | Environment manifest | Runtime, dependencies and source commit recorded | `manifests/n00b_verification_<timestamp>.json` (python/platform/requests versions, source commit SHA) |
| G15 | Compute accounting | Setup uses zero GPU hours | Kaggle CPU notebook (Accelerator: None); manifest records `gpu_hours: 0.0` |

## The blocking rule

- Gates G01–G04 are verified (N00-A did G04/G10 read/connectivity;
  G01–G03 are implemented in code and proven by Phase E locally,
  pending the Kaggle end-to-end run).
- Gates G05–G11 and G14–G15 are verified only by the N00-B Kaggle
  run passing all five phases and the manifest reaching GitHub.
- Gate G12 is enforced by code (allow-list, refusals, `.gitignore`)
  and by inspection of every pushed file; no dataset content is
  ever pushed.
- The statistical analysis plan (N00-D) cannot lock before the
  topic decision — no plan can be locked for experiments that do
  not exist yet. That is a real blocker for GPU work, not a
  formality.
- Until all 15 gates pass: no GPU experiment runs. CPU
  verification and documentation work may continue.

## Gate history

- 2026-12-08: 11-gate list from the first audit superseded by this
  15-gate list (G12–G15 added: data protection, software tests,
  environment manifest, compute accounting).
