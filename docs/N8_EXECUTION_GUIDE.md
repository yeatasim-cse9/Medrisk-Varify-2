# N8 Execution Guide — Leakage-Aware Three-Fold Pooled Cluster-Level Risk Certification

**Status: DRAFT_PENDING_APPROVAL — NOT LOCKED. N8 is not authorised to execute.**
Companion to `docs/N8_PROTOCOL.md` and `docs/N8_STATISTICAL_ANALYSIS_PLAN.md`.

- Project: MedRisk-Verify Phase 2
- Stage: N8 (module E8)
- Script: `scripts/08_crossfit_certification.py`
- Config: `configs/n8_config.json`
- Seed: `20261207`
- Compute: Kaggle CPU only, 0 GPU hours

## 1. What N8 does

N8 evaluates the frozen MRV policy (`q`) against the frozen simple comparator `a(1-b)` (`q_simple`) on the HealthContradict canonical MEI question-clusters, using three-fold cross-fitted cluster-level risk certification. Two designs are registered in advance and kept separate:

- **A81** (`A81_RETROSPECTIVE`): all 81 clusters, 54 cal / 27 test per fold. Retrospective reconstruction — the original 20 DEV clusters that selected the scorer/parameters/comparator are inside the evaluation population. No unconditional certification or fresh confirmation claim.
- **B61** (`B61_DEV_DISJOINT_AMENDED`): the 36 CAL + 25 TEST clusters only, 40/21, 41/20, 41/20 per fold. DEV excluded from both roles. Recommended main amended analysis — still retrospective, conditional risk statement.

No new training, no new inference, no new datasets, no human annotation. Only the two frozen score caches are read.

## 2. Preconditions (all must hold before any empirical mode)

1. `configs/n8_config.json` has `protocol_status: LOCKED` (currently `DRAFT_PENDING_APPROVAL`).
2. Licence status recorded — currently `GRANTED` (author permission + supervisor approval, evidence `DATA_LICENSING.md`; see protocol §1.3). The script refuses empirical modes while the licence status is unresolved.
3. N7 closure manifest written (`manifests/n7_closure_<run_id>.json`).
4. Input cache hashes match the N7 manifest (`hc_item_profiles.parquet` e61efb9e…, `e1_mei_scores.parquet` 4f1b096a…).
5. Fold registry frozen and fingerprinted before real evaluation.
6. Full test suite passes (80 N7 + N8 tests; see §6).

The script enforces 1–2 itself: `--full`, `--audit_only`, `--freeze_folds` and `--resume` exit 2 with a clear `BLOCKED` message while the protocol is DRAFT or the licence is unresolved. `--dry_run`, `--synthetic` and `--selftest` work without real data or write credentials. Do not mark DRAFT as a failure of synthetic development.

## 3. CLI modes

All modes are mutually exclusive (one per invocation). Common flags: `--config` (default `configs/n8_config.json`), `--run_id` (default auto-generated `n8-<UTC>-<hex>`), `--work_dir` (default `~/workspace/mrv_n8_private` locally; `/kaggle/working/mrv_n8_private/<run_id>` on Kaggle), `--no_push`, `--no_telegram`.

| Mode | What it does | Needs real data / secrets |
|---|---|---|
| `--selftest` | Runs the N8 unit + synthetic suite inside the script (148 checks + 7 synthetic checks) | No |
| `--dry_run` | Validates the config, prints the blocked/allowed mode table, writes nothing | No |
| `--synthetic` | Runs the §6.3 synthetic diagnostics on a synthetic config only | No (synthetic config only) |
| `--audit_only` | N8.01/N8.03/N8.04: clone reference, acquire + validate caches, write source/input manifests and the N7 closure manifest; pushes audit artifacts unless `--no_push` | Yes — refused while DRAFT/licence unresolved |
| `--freeze_folds` | N8.05: build + freeze the fold registries, publish only aggregate counts + hash | Yes — refused while DRAFT/licence unresolved |
| `--full` | N8.01–N8.12 in one integrated run: audit → freeze folds → execute both designs → joint-fold bootstrap → figures/LaTeX → gates → push + checkpoint | Yes — refused while DRAFT/licence unresolved |
| `--resume` | Re-run a staged run after validating code/config/input/fold/output hashes recorded in the run state; refuses on any mismatch | Yes — refused while DRAFT/licence unresolved |

`--no_push` genuinely prevents all remote writes (commits, releases, checkpoint writes). `--resume` validates hashes before reusing any partial output. Always fail closed on V2 identity mismatch.

## 4. Kaggle execution: exact order

### 4.1 Notebook settings

Name: `medrisk-verify-2-n8-crossfit-certification`. CPU / Accelerator None; Internet ON; private notebook; Python; same Kaggle account. Attach only `GITHUB_TOKEN_V2`, `GITHUB_REPO_V2`, `TG_BOT_TOKEN_V2`, `TG_CHAT_ID_V2`. Do not attach Phase 1 or dual-scope credentials. Expected V2 `yeatasim-cse9/Medrisk-Varify-2`. Verify no GPU assigned and record runtime. CPU-only scripts do not need CUDA, torch, transformers or model weights.

### 4.2 Clone securely and record state

Use a fresh run directory; never automatically delete older directories with unbacked artifacts.

```bash
# In a %%bash notebook cell; set -euo pipefail.
set -euo pipefail
V2=/kaggle/working/Medrisk-Varify-2-n8
REF=/kaggle/working/mrv_phase1_n8_reference
SRC=2e4e8ecd32d33333fb8a0577b509a2ab4e760519
test ! -e "$V2" && git clone https://github.com/yeatasim-cse9/Medrisk-Varify-2.git "$V2"
test ! -e "$REF" && git clone https://github.com/yeatasim-cse9/medrisk-verify.git "$REF"
git -C "$REF" checkout --detach "$SRC"
git -C "$REF" remote set-url --push origin DISABLED
test "$(git -C "$REF" rev-parse HEAD)" = "$SRC"
cd "$V2"
git rev-parse HEAD
git status --short
cat CHECKPOINT.md
```

If a directory exists, inspect status/remote/hash explicitly and use a fresh verified path or resume; do not run the example blindly. Never print URLs containing credentials. Record the approved V2 full commit SHA and ensure code matches it; use a named run ID and a stable private work directory. Install only verified necessary CPU dependencies; record Python, NumPy, pandas, PyArrow, SciPy, scikit-learn, pytest, matplotlib and requests versions and available CPU/disk. Do not print environment variables or Kaggle secret values.

### 4.3 Compile, selftest, dry run (no real scores required)

```bash
cd /kaggle/working/Medrisk-Varify-2-n8
python -m compileall -q scripts utils tests
python -m pytest -q tests
python scripts/08_crossfit_certification.py --selftest --no_push --no_telegram
python scripts/08_crossfit_certification.py --dry_run --config configs/n8_config.json --no_push --no_telegram
```

Record exit codes and actual tests. If protocol DRAFT, dry run must clearly say empirical execution blocked; it may return a distinct documented status. Do not mark DRAFT as a failure of synthetic development. Review N7 regression coverage and new tests. Run `--synthetic` no-push with the approved synthetic configuration; store simulation aggregate outputs. If an error occurs, fix code, add regression, commit a new version and rerun before real metrics. No post-hoc method/threshold changes after results without protocol amendment.

### 4.4 Lock and acquire real data only after permission/preflight

Example commands once protocol approved, tests pass, and paths exist:

```bash
RUN_ID=n8-<UTC-timestamp>-<unique-suffix>  # replace placeholder with a real stable run ID
WORK=/kaggle/working/mrv_n8_private/$RUN_ID
python scripts/08_crossfit_certification.py --audit_only --config configs/n8_config.json --run_id "$RUN_ID" --work_dir "$WORK" --no_push
python scripts/08_crossfit_certification.py --freeze_folds --config configs/n8_config.json --run_id "$RUN_ID" --work_dir "$WORK" --no_push
```

Do not run the placeholder literally (angle brackets are shell syntax). Verify cache fingerprints and fold registry. Publish approved aggregate registry fingerprint to V2 and lock before viewing results; save private registry locally or in approved private storage. If a fresh notebook session is used for final execution, regenerate exact fold membership from locked algorithm/seed and verify hash. Do not publish actual cluster IDs or scores without permission.

### 4.5 Final integrated run

One integrated script call after setup, using an approved commit and locked config. Example:

```bash
python scripts/08_crossfit_certification.py --full \
  --config configs/n8_config.json \
  --run_id "$RUN_ID" --work_dir "$WORK"
```

For a staged execution, `--resume` must verify all hashes before using completed steps; if a new source commit changes logic, new run ID and clear separation. Kaggle Save Version → Save & Run All in private notebook, single approved execution path. Do not execute both a full exploratory analysis and another hidden final run to pick favorable output. Record notebook URL/version, full V2 commit, start/end, elapsed seconds and actual GPU hours (expected zero). All public logs aggregate-only; check output visibility before saving. A queue/scheduler success label does not prove scientific success.

## 5. Outputs

Per-run directories `results/n8/<run_id>/`, `figures/n8/<run_id>/`, `manifests/n8/<run_id>/`, `tables/n8/<run_id>/`. See protocol §11 for the full artifact inventory. Public artifacts are aggregate-only; private files (cluster membership/IDs, item-level q arrays, bootstrap draws, downloaded caches) are never committed or released.

Key outputs:

- `n8_fold_results.csv` — 12 policy-fold rows, full §5.3 columns.
- `n8_pooled_results.csv` — 4 design×policy rows.
- `n8_paired_effects.csv`, `n8_polarity_diagnostics.csv`, `n8_bootstrap_diagnostics.csv`, `n8_cert_feasibility.csv`, `n8_hypothesis_status.csv`, `n8_power_diagnostics.csv` (BLOCKED_POWER_DESIGN unless the DEV-only power design is reproduced).
- `n8_bootstrap_manifest.json`, `n8_holm_status.json`, `n8_inference_status.json`, `n8_environment_manifest.json` (secret-presence booleans only), `n8_artifact_manifest.json` (per-file SHA-256, written last, before push).
- `manifests/n7_closure_<run_id>.json` — N7 closure, original `n7_quality_gates.json` preserved byte-for-byte.
- Figures `fig_n8_01`–`fig_n8_06` (from validated aggregates only; blocked ones omitted with reason) and `tables/n8_results.tex`.

## 6. Tests

Run locally with the venv at `~/workspace/.n7-venv` (system Python lacks pytest/sklearn/PyArrow):

```bash
cd ~/workspace/medrisk-verify-2
~/workspace/.n7-venv/bin/python -m pytest tests/ -q
~/workspace/.n7-venv/bin/python scripts/08_crossfit_certification.py --selftest
~/workspace/.n7-venv/bin/python scripts/08_crossfit_certification.py --dry_run
~/workspace/.n7-venv/bin/python scripts/08_crossfit_certification.py --synthetic --config <synthetic-config>
```

Test files and protocol §9 coverage:

| File | Tests |
|---|---|
| `tests/test_n8_inputs.py` | T01–T15 (inputs/lineage) + config/closure supporting tests |
| `tests/test_n8_folds.py` | T16–T32 (folds/calibration) |
| `tests/test_n8_certification.py` | T33–T38 (metrics) |
| `tests/test_n8_crossfit.py` | Supporting: T13/T14 design lineage, T17 determinism, T18/T19 fold sizes, T22/T23 thresholds, T36 paired difference, T33 identities |
| `tests/test_n8_bootstrap.py` | T39–T47 + §6.3 synthetic diagnostics |
| `tests/test_n8_inference.py` | T48–T53 (inference) |
| `tests/test_n8_integration.py` | T54–T63 (integration/safety) |

All 80 existing N7 tests must keep passing. Report actual test counts; no artificial count requirement.

## 7. Automation, publication and checkpoint

- Before any remote write, resolve only V2 secrets, verify exact repo, sanitized auth, V2-only PAT scope and no old fallback. Use hardened askpass mechanism (no token in URL/command output); never print requests exception URLs with Telegram token. No force-push. Do not use Phase 1 as a destination even for a smoke test.
- Telegram start: run ID, source SHA, config hash, stage, CPU, design labels. Progress: validated inputs, fold registry, per-design completion, bootstrap summary, gate failure. Final: actual statuses and public artifact link only after verified. No data rows/secret values. Record delivery response status and user confirmation separately. Telegram failures are logged with redaction and are independent of science status.
- Atomic local output writes; record code/config/input/fold hashes and per-file hashes. Keep unique run IDs and immutable versioned release names, subject to actual redistribution rights. Git commits and releases are not substitutes for a license.
- Push only explicit reviewed paths with aggregate artifacts; audit staged diff/allow-list, avoid `git add .` and forced ignores. Rebase safely before push; conflicts abort for human review. Verify remote bytes/hash and record remote commit and release asset metadata. No deletion/overwrite of original results or earlier releases.
- `CHECKPOINT.md`: add explicit N8 row before run; sync N8 running state after preflight; on completion reflect actual outcomes and reasons, not automatic GO for N9. Update remote only after artifacts verified. Test checkpoint sync (N7 V6 had this bug: `update_checkpoint` had no N7 row and `run_full` never pushed CHECKPOINT.md; both fixed). A failed notification is a separate operational issue. If science done but backup failed, mark `SCIENCE_COMPLETE_BACKUP_PENDING`.
- Read parent main SHA before/after for audit (a changed parent main due to another actor does not prove this run wrote it; investigate; compare pinned source and write log). Never try writing to the old repo to test restrictions.

## 8. Failure modes and refusal behaviour

| Situation | Behaviour |
|---|---|
| Protocol DRAFT or licence unresolved | Empirical modes exit 2, `BLOCKED` message; `--dry_run`/`--synthetic`/`--selftest` still work |
| Wrong destination repo (`GITHUB_REPO_V2` mismatch) | Abort (T54) |
| Old (non-V2) secrets requested | Refused; only V2 secret names are used (T55) |
| Cache hash mismatch vs N7 manifest | Stop; do not assume same score version even if size matches (T03) |
| Fold registry hash mismatch on `--resume` | Refuse reuse (T59) |
| Hard gate fails (G04/G05/G06/G07/G12/G13/G15/G16/G17/G18/G20/G27/G30 + isolation) | Stop real-data execution/publication (T60) |
| `--no_push` | No commits, releases or checkpoint writes (T57) |
| Telegram delivery fails | Logged with redaction; science status unaffected (T62) |

## 9. What is NOT part of N8 preparation

- No Kaggle notebook run, no GitHub push, no real-data evaluation, no `--full` execution, no config lock.
- `docs/N8_FINAL_REPORT.md` is populated from the protocol §15 template only after the run — not part of preparation.
- N9 (sensitivity analysis) is not authorized by this document; do not start N9 until N8 is reviewed.
