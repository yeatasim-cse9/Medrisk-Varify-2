# N9 Execution Guide — Root-Cause Analysis and Targeted Policy Refinement

**Status: DRAFT_PENDING_APPROVAL — NOT LOCKED. N9 is not authorised to execute.**
**PREPARATION ONLY — no Kaggle run, no GitHub push, no code changes, no config lock.**
Companion to `docs/N9_PROTOCOL.md` and `docs/N9_METRIC_DEFINITIONS.md`.

- Project: MedRisk-Verify Phase 2
- Stage: N9 (module E9; E10 window inference is conditional, not authorized in this protocol)
- Script: `scripts/09_root_cause_and_refinement.py` (implementation file, built
  separately; DRAFT — empirical modes refused until lock)
- Config: `configs/n9_config.json` (implementation file, built separately;
  `protocol_status: DRAFT_PENDING_APPROVAL`)
- Seed: `20261207`
- Compute: Kaggle CPU only, 0 GPU hours
- Predecessor: N8, run `n8-20261209-091500-v1` (Kaggle V7, 30m49s CPU, 0 GPU-h);
  N8 artifact commit `cc27978`, full SHA `cc27978031c78a2f0b8ce8d76ed12d3f3a859a64`

## 1. What N9 does

N9 explains why N8 found no observed utility advantage of the frozen MRV policy `q`
over the simple comparator `a(1-b)` in either design (pooled paired difference 0.0 in
both A81 and B61), rather than manufacturing improvement. It separates three
bottlenecks: (i) score overlap between S and non-S; (ii) loss of useful distinctions
through the frozen score and verdict gate; (iii) conservative finite-sample maximum
certification. The work packages are N9.01–N9.12 (protocol §3):

| ID | Task | Required status before proceeding |
|---|---|---|
| N9.01 | Pin source, scope, environment, permissions | prerequisites verified |
| N9.02 | N8 correction and gate reconciliation | correction verified; critical gates evidenced |
| N9.03 | Private cache and fold-registry validation | exact hashes, exact keys, canonical counts |
| N9.04 | Algebraic properties and invariance tests | proof and tests reviewed |
| N9.05 | Score separation / error-tail analysis | descriptive evidence complete |
| N9.06 | Certification bottleneck decomposition | same fixed folds, budgets, policies |
| N9.07 | Prespecified sensitivity and influence diagnostics | labelled exploratory, no selection |
| N9.08 | H1/X2 and rejection-definition closure | scope resolved or blocked explicitly |
| N9.09 | One candidate refinement design gate | written rationale or STOP |
| N9.10 | Optional locked candidate replay | only after explicit approval, otherwise NOT_RUN |
| N9.11 | Tests, reproducibility, figures, evidence ledger | required gates checked |
| N9.12 | Final review, remote readback and next-step decision | immutable run report |

The mandatory phase ends when the metrics are corrected, score/certification
attribution is reproduced from cache, gate evidence is reconciled, and a signed
decision is recorded: **STOP_AND_REPORT**, **DESIGN_REFINEMENT**, or
**TARGETED_INFERENCE_REQUIRED**. A positive result is not a pass criterion. Do not
start N10 or GPU inference automatically. **--full stops after the N9.08/decision
report; --candidate refuses unless separately locked.**

No new training, no new inference, no new datasets, no human annotation. Only the
verified score caches are read (plus the optional e3 native cache for a future
independent H3a method audit only; N9 does not redo transfer).

## 2. Preconditions (all must hold before any empirical mode)

1. `configs/n9_config.json` has `protocol_status: LOCKED` (currently
   `DRAFT_PENDING_APPROVAL`). The script must refuse empirical modes while DRAFT.
2. Licence status recorded — currently `GRANTED` (author permission + supervisor
   approval, evidence `DATA_LICENSING.md`; see protocol §4.5). The approved scope must
   cover the intended private cache analysis. The script refuses empirical modes while
   the licence is unresolved.
3. N8 closure: the N8 correction (coverage, calibration-count naming) verified and the
   26 N8 NOT_RUN gates reconciled in `n8_closure_<run_id>.json` (protocol §5.3).
4. Input cache hashes match the N7/N8 manifests (`hc_item_profiles.parquet`
   `e61efb9e…`, `e1_mei_scores.parquet` `4f1b096a…`, `hc_window_scores.parquet`
   `92ff26cb…`; optional e3 `2eb70fe7…`).
5. Fold registries frozen and fingerprinted before real evaluation; full N8 hashes
   A81 `fc929f2722d16c5263b6fc9e88b260c8e8e5b8a4475c395e77fbd2e47b57c6d0`, B61
   `959c3abe5d57cd3af43c15d163b6604014d928c8499ee0178d58a5219be1e26f`, using the exact
   N8 serialization, not a new hash convention.
6. Full test suite passes (164 N7/N8 tests as the local baseline — see §6 — plus the
   N9 tests T9-01–T9-35).
7. A preexisting N9 checkpoint row exists in `CHECKPOINT.md` (added during prep,
   2026-12-09, status PENDING). `update_checkpoint` must insert/update/read back the
   row with no duplicate and only for known steps (protocol §4.2, test T9-34).

The script enforces 1–2 itself: `--full`, `--audit_only`, `--closure`,
`--diagnostics`, `--figures` and `--resume` exit 2 with a clear `BLOCKED` message
while the protocol is DRAFT or the licence is unresolved. `--dry_run` and
`--selftest` work without real data or write credentials; synthetic runs before lock
must not falsely PASS empirical gates. Do not mark DRAFT as a failure of synthetic
development.

## 3. CLI modes

All modes are mutually exclusive (one per invocation). Common flags: `--config`
(default `configs/n9_config.json`), `--run_id` (default auto-generated
`n9-<UTC>-<hex>`), `--work_dir` (default `~/workspace/mrv_n9_private` locally;
`/kaggle/working/mrv_n9_private/<run_id>` on Kaggle), `--no_push`, `--no_telegram`.

| Mode | What it does | Needs real data / secrets |
|---|---|---|
| `--selftest` | Runs the N9 unit + synthetic suite inside the script | No |
| `--dry_run` | Validates the config, prints the blocked/allowed mode table, writes nothing | No |
| `--audit_only` | N9.01/N9.03: clone reference, acquire + validate caches, write source/input manifests; pushes audit artifacts unless `--no_push` | Yes — refused while DRAFT/licence unresolved |
| `--closure` | N9.02: N8 correction + gate reconciliation, writes `n8_closure_<run_id>.json` and the corrected coverage CSVs | Yes — refused while DRAFT/licence unresolved |
| `--diagnostics` | N9.04–N9.08: algebraic checks, score/tail audit, threshold decomposition, sensitivity/influence, H1/X2 scope | Yes — refused while DRAFT/licence unresolved |
| `--figures` | N9.11 figures from validated aggregates only | Yes — refused while DRAFT/licence unresolved |
| `--full` | N9.01–N9.09 + N9.11–N9.12 in one integrated run: audit → closure → diagnostics → figures → gates → decision report → push + checkpoint | Yes — refused while DRAFT/licence unresolved |
| `--candidate` | N9.10 optional locked candidate replay only | Yes — refused unless a separate amendment lock exists and a separate run ID is used |
| `--resume` | Re-run a staged run after validating code/config/input/fold/output hashes recorded in the run state; refuses on any mismatch | Yes — refused while DRAFT/licence unresolved |

`--no_push` genuinely prevents all remote writes (commits, releases, checkpoint
writes). `--resume` validates hashes before reusing any partial output. Always fail
closed on V2 identity mismatch. **--full stops after the mandatory N9.08/decision
report; it never runs the candidate.** The candidate path is a separate invocation
with its own run ID and its own lock.

## 4. Kaggle execution: exact order

### 4.1 Notebook settings

Name: `medrisk-verify-2-n9-root-cause`. CPU / Accelerator None; Internet ON; private
notebook; Python; same Kaggle account. Attach only `GITHUB_TOKEN_V2`,
`GITHUB_REPO_V2`, `TG_BOT_TOKEN_V2`, `TG_CHAT_ID_V2`. Do not attach Phase 1 or
dual-scope credentials. Expected V2 `yeatasim-cse9/Medrisk-Varify-2`. Verify no GPU
assigned and record runtime. CPU-only scripts do not need CUDA, torch, transformers
or model weights. Nominal shared project remaining GPU budget 35.577 h (Phase 1
4.423/40) is a bookkeeping figure, not a Kaggle entitlement and not an N9 budget:
N9 mandatory phase consumes 0 GPU-h.

### 4.2 Clone securely and record state

Use a fresh run directory; never automatically delete older directories with unbacked
artifacts. Mirror the N8 pattern:

```bash
# In a %%bash notebook cell; set -euo pipefail.
set -euo pipefail
V2=/kaggle/working/Medrisk-Varify-2-n9
REF=/kaggle/working/mrv_phase1_n9_reference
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

If a directory exists, inspect status/remote/hash explicitly and use a fresh verified
path or resume; do not run the example blindly. Never print URLs containing
credentials. Record the approved V2 full commit SHA and ensure code matches it; use
a named run ID and a stable private work directory. Install only verified necessary
CPU dependencies; record Python, NumPy, pandas, PyArrow, SciPy, scikit-learn,
pytest, matplotlib and requests versions and available CPU/disk. Do not print
environment variables or Kaggle secret values. Plan a separate private working
directory `/kaggle/working/mrv_n9_private/<run_id>` and immutable public output
directory `results/n9/<run_id>`; verify free space and no collision. Use local temp
files then atomic rename.

### 4.3 Compile, selftest, dry run (no real scores required)

```bash
cd /kaggle/working/Medrisk-Varify-2-n9
python -m compileall -q scripts utils tests
python -m pytest -q tests
python scripts/09_root_cause_and_refinement.py --selftest --no_push --no_telegram
python scripts/09_root_cause_and_refinement.py --dry_run --config configs/n9_config.json --no_push --no_telegram
```

Record exit codes and actual tests. If protocol DRAFT, dry run must clearly say
empirical execution blocked; it may return a distinct documented status. Do not mark
DRAFT as a failure of synthetic development. Review N7/N8 regression coverage and new
tests. If an error occurs, fix code, add regression, commit a new version and rerun
before real metrics. No post-hoc method/threshold changes after results without
protocol amendment. Ensure a synthetic end-to-end `--full` smoke test exercises
figures, gate writer, push-list construction and checkpoint update with a fake/no-write
backend before the Kaggle integrated run.

### 4.4 Lock and acquire real data only after permission/preflight

Example commands once protocol approved, tests pass, and paths exist. Use a fresh run
ID (replace the placeholder with a real stable run ID; do not run the placeholder
literally — angle brackets are shell syntax):

```bash
RUN_ID=n9-<UTC-timestamp>-<unique-suffix>
WORK=/kaggle/working/mrv_n9_private/$RUN_ID
python scripts/09_root_cause_and_refinement.py --audit_only --config configs/n9_config.json --run_id "$RUN_ID" --work_dir "$WORK" --no_push
python scripts/09_root_cause_and_refinement.py --closure --config configs/n9_config.json --run_id "$RUN_ID" --work_dir "$WORK" --no_push
python scripts/09_root_cause_and_refinement.py --diagnostics --config configs/n9_config.json --run_id "$RUN_ID" --work_dir "$WORK" --no_push
```

Verify cache fingerprints and fold registry. Publish approved aggregate registry
fingerprints to V2 and lock before viewing results; save the private registry locally
or in approved private storage. If a fresh notebook session is used for final
execution, regenerate exact fold membership from the locked algorithm/seed and verify
the hash. Do not publish actual cluster IDs or scores without permission.

**Preflight cell pattern (mirror N8 V3–V7):** run the compile/selftest/dry-run cells
above, then `--audit_only --no_push`, then `--closure --no_push`, then
`--diagnostics --no_push`, each in its own cell, and confirm each cell's exit code
and summary lines before proceeding to the next. The V3–V7 preflights passed
pytest/selftest/audit before `--full` was attempted; the V5 failure (an
`UnboundLocalError` in `run_execute` that no test had ever called) is the reason the
synthetic end-to-end smoke test in §4.3 is mandatory.

### 4.5 Final integrated run

One integrated script call after setup, using an approved commit and locked config.
Example:

```bash
python scripts/09_root_cause_and_refinement.py --full \
  --config configs/n9_config.json \
  --run_id "$RUN_ID" --work_dir "$WORK"
```

Kaggle Save Version → Save & Run All in the private notebook, single approved
execution path. Do not execute both a full exploratory analysis and another hidden
final run to pick favorable output. Record notebook URL/version, full V2 commit,
start/end, elapsed seconds and actual GPU hours (expected zero). All public logs
aggregate-only; check output visibility before saving. A queue/scheduler success
label does not prove scientific success. **--full stops after the mandatory
N9.08/decision report** (`n9_decision.json` + `docs/N9_FINAL_REPORT.md` content);
it does not run the candidate, does not start N10, and does not run GPU inference.

## 5. Outputs

Per-run directories `results/n9/<run_id>/`, `figures/n9/<run_id>/`,
`manifests/n9/<run_id>/`. See protocol §16 for the full artifact inventory. Public
artifacts are aggregate-only; private files (cluster membership/IDs, item-level score
arrays, bootstrap draws, downloaded caches, detailed item/cluster traces) are never
committed or released.

Key outputs:

- `manifests/n9/<run_id>/n9_input_manifest.json`, `n9_environment_manifest.json`,
  `n9_protocol_lock.json`, `n9_gate_closure.json`, `n9_quality_gates.json`,
  `n9_summary.json`, `n9_artifact_manifest.json`; `n8_closure_<run_id>.json`.
- Corrected N8 coverage fold/pooled CSVs (e.g. `n8_pooled_results_corrected.csv`)
  under the N9 correction namespace; original N8 run bytes preserved.
- `n9_score_distribution.csv`, `n9_cluster_margin_summary.csv`,
  `n9_tail_attribution.csv`, `n9_policy_overlap.csv`, `n9_score_formula_checks.csv`.
- `n9_threshold_decomposition.csv`, `n9_feasibility_grid.csv`,
  `n9_sensitivity_fold.csv`, `n9_sensitivity_pooled.csv`,
  `n9_extreme_influence.csv`, `n9_risk_utility_curve.csv`.
- `n9_h1_scope_and_pairs.csv`, `n9_unit_tests.csv`, `n9_evidence_ledger.csv`,
  `n9_decision.json`.
- Figures (vector PDF; PNG optional), at most 4: (1) S/non-S tail distribution by
  q/simple/s, (2) CRC vs final risk/utility with true coverage denominators,
  (3) exact feasibility vs n and fixed-budget sensitivity, (4) maximum-cluster
  influence / score separation. Label all curves and candidate analyses
  retrospective/diagnostic where appropriate. No placeholders presented as
  measurements. Verify every plotted point from the ledger; no misleading confidence
  bands.
- `docs/N8_ERRATA.md` (dated; see the prep version already written), and after the
  run `docs/N9_FINAL_REPORT.md` (populated from the protocol §17 template only after
  the run — not part of preparation).

## 6. Tests

Run locally with the venv at `~/workspace/.n7-venv` (system Python lacks
pytest/sklearn/PyArrow):

```bash
cd ~/workspace/medrisk-verify-2
~/workspace/.n7-venv/bin/python -m pytest tests/ -q
~/workspace/.n7-venv/bin/python scripts/09_root_cause_and_refinement.py --selftest
~/workspace/.n7-venv/bin/python scripts/09_root_cause_and_refinement.py --dry_run
```

Minimum 35 checks (protocol §15), not a claim of existing tests:

| ID | Test |
|---|---|
| T9-01 | wrong repo rejected, no parent write path |
| T9-02 | missing V2 secret fails, no fallback |
| T9-03 | input SHA mismatch stops |
| T9-04 | incomplete item joins stop |
| T9-05 | missing score/invalid domain rejected |
| T9-06 | exact canonical counts and diagnostic exclusion |
| T9-07 | deterministic fold hashes match N8 |
| T9-08 | B61 excludes DEV, within-fold role disjoint |
| T9-09 | coverage differs from U when expected |
| T9-10 | fold and pooled coverage use all items |
| T9-11 | unequal folds weighted correctly |
| T9-12 | zero accepted unsupported fraction undefined |
| T9-13 | zero support/eligible denominator undefined |
| T9-14 | strict > ties rejected |
| T9-15 | CRC and final exceedances separately named |
| T9-16 | k0 final calibration exceedances zero |
| T9-17 | exact n=39,58,75,91 feasibility |
| T9-18 | n=54 k1 not feasible at delta/3 |
| T9-19 | q<=s<=simple with frozen domains |
| T9-20 | V!=S implies s<=.4 (boundary cases) |
| T9-21 | q/s identical acceptance above .4 |
| T9-22 | same max-cal threshold q/s when max q>.4 |
| T9-23 | D=0 for one unique source; no-k inactive |
| T9-24 | no score filling on missing items |
| T9-25 | tied max removal preserves max if tie remains |
| T9-26 | influence recalculates reduced n and k |
| T9-27 | sensitivity grid exact expected cells and labels |
| T9-28 | paired item overlap distinct from equal counts |
| T9-29 | X2 extension excludes I0/DUP, scope locked |
| T9-30 | paired release/rejection both orders, denominators |
| T9-31 | candidate blocked unless separate lock |
| T9-32 | formal H2 p NA, no invalid Holm |
| T9-33 | NOT_RUN hard gate prevents full scientific PASS |
| T9-34 | checkpoint insert/update/readback, no duplicate row |
| T9-35 | synthetic integrated execution including figures/push allowlist |

Add tests for candidate range/monotonicity if approved, deterministic rerun hashes
(exclude timestamps/runtime fields), independent calculation of binomial CDF, public
artifact scanning and failed push semantics. Record test command, exact counts,
skips and reasons, commit. Tests requiring actual input should run after acquisition
or be explicitly replaced by equivalent audit checks; never claim skipped tests
passed. Preserve original N7/N8 tests (local baseline 164 passed after T69). A
negative effect is not a failed unit test.

## 7. Automation, publication and checkpoint

- Before any remote write, resolve only V2 secrets, verify exact repo, sanitized auth,
  V2-only PAT scope and no old fallback. Use hardened askpass mechanism (no token in
  URL/command output); never print requests exception URLs with Telegram token. No
  force-push. Do not use Phase 1 as a destination even for a smoke test.
- Telegram start: run ID, source SHA, config hash, stage, CPU, design labels.
  Progress: validated inputs, fold registry, closure completion, diagnostic
  completion, blocker. Final: actual statuses and public artifact link only after
  verified. No data rows/secret values. Record delivery response status and **user
  confirmation separately** — the N8 notice was confirmed by the user 2026-12-09
  16:40 +06; an HTTP 200 alone is not confirmation. Telegram failures are logged
  with redaction and are independent of science status.
- Atomic local output writes; record code/config/input/fold hashes and per-file
  hashes. Keep unique run IDs and immutable versioned release names, subject to
  actual redistribution rights. Git commits and releases are not substitutes for a
  license.
- Push only explicit reviewed paths with aggregate artifacts; audit staged
  diff/allow-list, avoid `git add .` and forced ignores. Rebase safely before push;
  conflicts abort for human review. Verify remote bytes/hash and record remote commit
  and release asset metadata. No deletion/overwrite of original results or earlier
  releases. **N8 historical files are immutable; corrected values live under
  `results/n9/`.**
- `CHECKPOINT.md`: the N9 row already exists (added during prep, PENDING). Sync N9
  running state after preflight; on completion reflect actual outcomes and reasons,
  not automatic GO for N10. Update remote only after artifacts verified. The N7 V6
  and N8 V7 checkpoint-sync failures (row missing → header-only update) were fixed by
  row insertion for known steps, pinned by T69 and T9-34; do not repeat the pattern.
  If science done but backup failed, mark `SCIENCE_COMPLETE_BACKUP_PENDING`.
- Read parent main SHA before/after for audit (a changed parent main due to another
  actor does not prove this run wrote it; investigate; compare pinned source and
  write log). Never try writing to the old repo to test restrictions.

## 8. Failure modes and refusal behaviour

| Situation | Behaviour |
|---|---|
| Protocol DRAFT or licence unresolved | Empirical modes exit 2, `BLOCKED` message; `--dry_run`/`--selftest` still work |
| Wrong destination repo (`GITHUB_REPO_V2` mismatch) | Abort (T9-01) |
| Old (non-V2) secrets requested | Refused; only V2 secret names are used (T9-02) |
| Cache hash mismatch vs N7/N8 manifest | Stop; do not assume same score version even if size matches (T9-03) |
| Fold registry hash mismatch on `--resume` | Refuse reuse (T9-07) |
| `--candidate` without separate amendment lock | Refuse; candidate is NOT_RUN (T9-31) |
| Hard gate fails (N9 G01–08, G10–12, G15–17, G21–27 critical) | Stop real-data execution/publication (T9-33) |
| `--no_push` | No commits, releases or checkpoint writes |
| Telegram delivery fails | Logged with redaction; science status unaffected; user confirmation recorded separately |

## 9. Verification steps after each stage

- **After selftest/dry run:** exit codes 0; test counts recorded (pass/fail/skip with
  reasons); dry run states empirical execution blocked while DRAFT.
- **After audit:** input manifest hashes match the N7/N8 values exactly; join
  1,106/1,106; canonical counts 81/810 (DEV 200, CAL 360, TEST 250); source manifest
  records the frozen parent SHA and the V2 execution SHA. Verify on GitHub that the
  audit commit contains the manifests and nothing private.
- **After closure:** `n8_closure_<run_id>.json` lists all 26 N8 NOT_RUN gates with
  evidence path/hash, independent check, status and residual limitations; corrected
  coverage CSVs match `docs/N8_ERRATA.md` values; `docs/N8_ERRATA.md` is the dated
  addendum (N8 historical files untouched).
- **After diagnostics:** fold hashes match N8 exactly; q ≤ s ≤ simple verified by
  independent float64 recomputation; q/s equivalence verified numerically per fold
  (t > 0.4 condition); threshold decomposition rows reconcile to the N8 fold CSVs;
  sensitivity grid has exactly the expected cells (216 fold-policy, 72 pooled) with
  no best-cell headline; H1/X2 scope is resolved or BLOCKED_SCOPE.
- **After figures:** every plotted point traced to the evidence ledger; figures are
  vector PDF; no misleading confidence bands; candidate analyses (if any) labelled
  retrospective/diagnostic.
- **After push:** verify remote bytes/hash for each output (read back from GitHub,
  do not trust the local push exit code alone); record remote commit(s); update
  CHECKPOINT.md only after verification.

### The V5 lesson: do not trust the Logs tab alone

In N8 V5, Kaggle's Logs tab kept showing the V4 log for ~54 minutes, so V5 looked
still-running long after it had failed at 13:15. **Confirm run status from the
Notebook tab and the reloaded Logs tab agreeing**, and from the actual artifacts on
GitHub — never from a single tab. A queue/scheduler success label does not prove
scientific success, and a stale log does not prove a run is still alive.

## 10. Stopping rule

- **--full stops after the N9.08/decision report.** The mandatory phase ends with
  `n9_decision.json` recording exactly one of STOP_AND_REPORT, DESIGN_REFINEMENT or
  TARGETED_INFERENCE_REQUIRED, with the evidence for it. A complete negative result
  may justify stopping the empirical programme after necessary theory, scope-aligned
  external validation and final audit.
- **--candidate refuses unless separately locked.** The optional candidate replay
  (N9.10) requires its own amendment lock (`docs/N9_REFINEMENT_AMENDMENT.md`),
  its own run ID, and explicit approval; without those it is NOT_RUN.
- Do not start N10 or GPU inference automatically. Do not run the E10 window sweep:
  it is deferred by the protocol until root-cause evidence justifies further inference.

## 11. What is NOT part of N9 preparation

- No Kaggle notebook run, no GitHub push, no real-data evaluation, no `--full`
  execution, no config lock.
- `docs/N9_FINAL_REPORT.md` is populated from the protocol §17 template only after
  the run — not part of preparation.
- `configs/n9_config.json` and `scripts/09_root_cause_and_refinement.py` are
  implementation files, not preparation documents: they are built and locked in a
  separate step, and their existence does not lock the protocol or authorise
  execution. (Note, 2026-12-09: a config and script were in fact created during
  preparation by concurrent implementation work; they remain DRAFT — the protocol
  is NOT locked and no empirical mode is authorised until the lock step.)
- N10 (and the E10 window sweep) is not authorized by this document; do not start
  N10 until N9 is reviewed and its decision recorded.
