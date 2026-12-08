# Medrisk-Varify-2 — Changelog

## 2026-12-08 — N00-B (in progress): environment security hardening

- `utils/automation.py`: removed the cross-project credential
  fallback entirely (no `_V2_ALIASES`, no plain-name reads). All
  secrets are V2-only (`GITHUB_TOKEN_V2`, `GITHUB_REPO_V2`,
  `TG_BOT_TOKEN_V2`, `TG_CHAT_ID_V2`); a missing V2 secret fails
  loudly instead of borrowing a phase-1 credential.
- `utils/automation.py`: `git_push_outputs()` now authenticates via
  a temporary `GIT_ASKPASS` script (mode 0600, deleted in a
  `finally` block) against the plain URL `https://github.com/<repo>.git`
  with `GIT_TERMINAL_PROMPT=0`; the token never appears in a URL,
  argv, or log. Added `git pull --rebase` before committing (aborts
  the push on failure). Added `_redact()` applied to all printed
  subprocess output, request errors, and Telegram errors.
- `utils/automation.py`: `upload_release_asset()` no longer deletes
  a same-name asset; on collision it uploads under a versioned name
  `{stem}-{UTC YYYYMMDD-HHMMSS}{suffix}` and returns that final
  asset name (str) on success, False on failure. Added
  `delete_release()` for smoke-test probe cleanup only.
- `utils/automation.py`: `update_checkpoint()` now supports the V2
  stage rows (Setup, Day 1, N00-B, Plan, N0) and the V2
  `CHECKPOINT.md` table; added `test_redaction()` unit test.
- `scripts/00_smoke_test.py`: extended from a Day 1 read-only check
  into the N00-B verification script (Phases A–E): Telegram +
  GitHub read; scratch-branch write + readback (branch deleted);
  probe release upload + asset check (release deleted); checkpoint
  sync via askpass + rebase push; no-fallback source scan +
  redaction unit test. `--dry_run` runs Phase E locally, no network.
- `README.md`: corrected the phase-1 record (mixed, not all-pass —
  N6 Gate 3 FAIL, N2 Gate 2 FAIL, H1 not significant, E2
  HealthContradict U=0.0, E3 wins significant); secrets table now
  lists `GITHUB_TOKEN_V2` and states the phase-1 `GITHUB_TOKEN` is
  never read by V2 code; hardening noted.
- `CHECKPOINT.md`: Setup DONE, Day 1 smoke DONE (Telegram 200,
  GitHub read 200, 34.8s CPU, 0 GPU-h, 2026-12-08 21:51 +06, user
  confirmed the Telegram message arrived); stage N00-B IN PROGRESS.
- New docs: `DATA_LICENSING.md`, `REPRODUCIBILITY.md`,
  `EXPERIMENT_REGISTRY.md`, `PROTOCOL_AMENDMENTS.md`,
  `MASTER_PLAYBOOK.md` (DRAFT skeleton, NOT LOCKED),
  `docs/QUALITY_GATES.md`, `docs/PHASE_1_AUDIT.md`,
  `requirements.txt`.
- `KAGGLE_SETUP.md`, `DAY_01_TO_03_EXECUTION_GUIDE.md`: V2-only
  PAT instructions (the old dual-scope wording removed).

## 2026-12-08 — N00-A: environment setup (DONE)

- Repo `yeatasim-cse9/Medrisk-Varify-2` created (public); 8-file
  scaffold pushed (README, CHECKPOINT, KAGGLE_SETUP, Day 1–3 guide,
  utils/automation.py, scripts/00_smoke_test.py, .gitignore).
- Day 1 smoke test PASSED on Kaggle CPU (34.8s, 0 GPU-h):
  Telegram 200, GitHub repo read 200; user confirmed the Telegram
  message arrived.
