# N11 — Execution Guide

MedRisk-Verify Phase 2, stage N11 (module E13).
SYNTHETIC / THEORETICAL ONLY: no real data, no model
inference, no new datasets, no human annotation, CPU only,
0 GPU-h. Read `docs/N11_PROTOCOL.md` and
`docs/N11_PROSPECTIVE_CALIBRATION_PLAN.md` before running
anything. This guide is the Kaggle sequence from protocol
§13, plus the verification steps and the lessons from N7–N9
runs. Do not paste commands before the script exists, is
tested, and the protocol is locked.

## 0. Preconditions (all must hold)

- The N11 protocol is LOCKED (`configs/n11_config.json`:
  `protocol_status: "LOCKED"`, licence GRANTED where
  applicable, fingerprint recorded in
  `docs/N11_PROTOCOL.md` Amendment 9). A DRAFT config runs
  only `--selftest` and `--dry_run`; `--full_synthetic`
  refuses with exit 2 while DRAFT.
- The execution commit is the approved one; the working
  tree is clean; the config fingerprint matches the locked
  fingerprint.
- The Kaggle notebook is **private, CPU (Accelerator None),
  Internet ON**, with **only the four V2 secrets** attached:
  `GITHUB_TOKEN_V2`, `GITHUB_REPO_V2`, `TG_BOT_TOKEN_V2`,
  `TG_CHAT_ID_V2`. Never attach Phase 1 secrets, never
  attach the original PAT. Never put a token in shell
  arguments or output.
- The user + supervisor blanket approval (2026-12-09) covers
  the approved N11 protocol and execution steps. It does not
  cover anything outside the thesis work (unrelated
  purchases, external communications, credentials,
  destructive actions).

## 1. Kaggle notebook setup

Create a new private Kaggle notebook (Python), Accelerator
None, Internet ON, only the four V2 secrets. The notebook
cells mirror the N9 notebook structure:

- **Cell 1 — clone.** Clone `yeatasim-cse9/Medrisk-Varify-2`
  at the approved execution commit (public read or the V2
  askpass helper; no token in the URL). Clone the Phase 1
  repo `yeatasim-cse9/medrisk-verify` read-only at the
  pinned commit `2e4e8ecd32d33333fb8a0577b509a2ab4e760519`
  (reference only — N11 reads no Phase 1 data, but the
  pinned reference is part of the locked provenance).
  Verify the HEAD SHA and that `git status` is clean.
  Disable push in the clone until publication is authorised.
- **Cell 2 — compile + pytest.**
- **Cell 3 — selftest + dry run.**
- **Cell 4 — review closure** (`--review_closure`).
- **Cell 5 — theory + simulations + power**
  (`--theory`, `--simulations`, `--power`).
- **Cell 6 — full synthetic run** (`--full_synthetic`).
  Only after the preflight cells pass and the lock is
  verified.

Every cell that can push or send Telegram must use
`--no_push --no_telegram` until publication is separately
authorised.

## 2. Preflight sequence

Run in the notebook, in order, and check the exit code of
every command (a Kaggle "Successful" label alone proves
nothing — see §5):

```bash
cd /kaggle/working/Medrisk-Varify-2
python -m compileall -q utils scripts tests
python -m pytest -q
python scripts/11_mathematical_design_refinement.py --selftest --no_push --no_telegram
python scripts/11_mathematical_design_refinement.py --dry_run --config configs/n11_config.json --no_push --no_telegram
```

Expected preflight results: pytest passes (N7 + N8 + N9 +
N11 suites); `--selftest` prints PASSED with the synthetic
checks 8/8; `--dry_run` prints VALID, exit 0, and reports
execution modes AVAILABLE (protocol LOCKED). If any of
these fail, stop and diagnose — do not proceed to
`--full_synthetic`.

## 3. Full synthetic run

Only after approval and fingerprint verification:

```bash
python scripts/11_mathematical_design_refinement.py --full_synthetic \
  --config configs/n11_config.json \
  --run_id <approved_unique_run_id> \
  --no_push --no_telegram
```

The run executes, in order: selftest → review closure
(N11.01) → theory checks (N11.04–N11.05) → simulations
(§8.1–§8.4) → prospective power (§9) → figures → gates
(N11-G01–G29) → decision (§14). It **never** pushes,
never sends Telegram, never runs N10 / E10 / a candidate,
and never touches real data. A real-data mode does not
exist; any attempt refuses unconditionally.

Expected runtime: the utility simulation is the long pole
(7 scenarios × D0/D1 cells × 2,000 trials, vectorised);
the power design is 108 cells × 10,000 trials. On Kaggle
CPU the full run is expected to take minutes, not hours
(compare N8: 30m49s; N9: 98.6s). Record the actual CPU
time and 0 GPU-h in the run state.

**Failure semantics.** The run fails (N11Refusal) on hard
invariant violations: a feasibility-table mismatch, an
order-statistic recurrence disagreement, a calibration
regression against the historical implementations, a gate-
bound failure, an MC exact rate outside its Bonferroni
interval, a family-budget arithmetic failure, or a hard
gate failure. A null or negative utility result is a valid
result and does **not** fail the run.

## 4. Publication (only if separately authorised)

Once the user authorises aggregate-only publication to V2,
publish **the same versioned run** (no recomputation):

```bash
python scripts/11_mathematical_design_refinement.py --publish_verified \
  --config configs/n11_config.json \
  --run_id <same_run_id> \
  --no_telegram   # omit only if Telegram is also authorised
```

`--publish_verified` refuses unless: the protocol is
LOCKED, `allow_push=true`, the run state is complete, the
config fingerprint is unchanged since the run, and every
artifact hash in `n11_artifact_manifest.json` verifies.
It pushes only aggregate files (manifests/, results/,
figures/, tables/ under the run id), using the automation
push allow-list, `git pull --rebase` (safe, no force), and
the V2-only askpass helper. Then it inserts the checkpoint
row `N11 SYNTHETIC COMPLETE — REVIEW REQUIRED` and
optionally sends a sanitised Telegram summary (aggregate
numbers only, no item data). No N10 auto-run.

If publication is **not** authorised, keep the outputs
private; gates N11-G27/G28 stay NOT_RUN. Never claim full
completion based solely on exit 0.

## 5. Verification steps (the stale-log lesson)

N8 V5 taught this the hard way: Kaggle's Logs tab kept
showing the previous version's log for ~54 minutes, and a
failed run looked still-running. N9 V1 taught the
complementary lesson: a "Successful" notebook label can
hide a failed cell. Verify every run by **all** of the
following, never by the status tab alone:

1. **Notebook version and run ID.** Confirm the notebook
   version number and `scriptVersionId` in the Version tab
   match the version you committed; confirm the run ID in
   the log matches the `--run_id` you passed.
2. **Reload the Logs tab.** After the run finishes, reload
   and re-read; check that the log's timestamps, run ID,
   and commit SHA agree with the Version tab.
3. **Exit codes.** Every cell's exit code must be 0 for
   the preflight and the full run. A refusal is exit 2
   (expected while DRAFT or unauthorised) — record it as a
   refusal, not a failure.
4. **Manifests and hashes.** Read back the run artifacts
   from GitHub (raw/API) after any push: run state, quality
   gates, decision, summary, and the artifact manifest.
   Verify SHA-256 values; a local file is not proof of a
   remote file.
5. **Checkpoint.** Read the remote `CHECKPOINT.md` and
   confirm the N11 row and the Current Stage line
   (`N11 SYNTHETIC COMPLETE — REVIEW REQUIRED`). The local
   `CHECKPOINT.md` has been stale before (N7 V6, N8 V7);
   the remote copy is the authority.
6. **Telegram.** A completion notice is confirmed only by
   the Telegram response in the log or by the user's own
   confirmation — never by assuming the send succeeded.
7. **Counts.** Cross-check the reported counts against the
   artifacts: pytest passed/failed/skipped, synthetic
   checks 8/8, MC cells, utility rows, power cells,
   figures 5/5, gates 29 with their statuses, decision
   value. If any number disagrees, the run is not verified.

## 6. Resume

If a run is interrupted, resume only with matching config
and code fingerprints:

```bash
python scripts/11_mathematical_design_refinement.py --resume \
  --config configs/n11_config.json --run_id <same_run_id> \
  --no_push --no_telegram
```

`--resume` refuses if the config fingerprint or the script
hash changed since the run started. Completed packages are
not recomputed unless their outputs are missing or their
hashes changed.

## 7. What is never done in N11

- No real-data execution, no model inference, no new
  datasets, no human annotation, no GPU.
- No N10, E10, or candidate replay (the candidate
  r = s·max(a-b, 0) remains NOT_RUN).
- No editing of historical N7/N8/N9 reports or artifacts.
- No publishing of cluster ID lists or item-level data
  (counts/hashes only; `fold_registry_public_view` fails
  closed).
- No force-push, no token in a URL/argv/log, no Phase 1
  secret on a Phase 2 notebook.
