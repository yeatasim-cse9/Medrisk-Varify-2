# N11 Final Report — Mathematical Design Refinement and Prospective Calibration

## Part L — Completion Report

### 1. Execution identification

- **Stage:** N11 — Mathematical Design Refinement and Prospective Calibration (module E13)
- **Final run ID:** `n11-20261209-170421-996397` (Kaggle Version 5 of the notebook `medrisk-verify-2-n11-math-refinement`, scriptVersionId `380460959`)
- **Run date:** 2026-12-10 00:21–00:29 +06 (18:21–18:29 UTC), 491.4 s CPU; run manifest created 2026-12-09T18:22:53Z, summary created 2026-12-09T18:29:23Z
- **Frozen Phase 1 source:** repo `yeatasim-cse9/medrisk-verify`, commit `2e4e8ecd32d33333fb8a0577b509a2ab4e760519` ("N6: results/n6_summary.json", 2026-12-08T13:38:16Z). Reference clone detached at that commit, push URL DISABLED.
- **V2 source commit at execution:** `754f97f` (full `754f97fe9ac84a3af853eabce464a9a756d20a99`). Script SHA-256 `120b96b7b92a93f3a0a5f4105a3a1998be96396d7ec87f5e33a5ac68ce2acaf9`.
- **Protocol status:** LOCKED 2026-12-09 20:10 +06, re-locked for publication 2026-12-09 23:04 +06 (Amendment 10, see §8). Protocol SHA-256 `8d1342abb9fb9cb3b08e534a998a0fe019fce5f8a857b0757afe5e2c4f27a33d`. Locked decisions: synthetic/theoretical only, `allow_real_data=false`, `allow_gpu=false`, `allow_push=true` (re-lock), `allow_candidate=false`; α = 0.10; per-policy δ\* = 0.05; two-policy family δ_total = 0.10; three-fold per-policy-fold δ = 0.05/3 unrounded; H2 formal p-value NA (diagnostic bootstrap only); H3a repair approved and executed in N8 (SciFact primary, joint p = max); Holm p-values only, no adjusted CIs; DEV-only power diagnostic attempted with BLOCKED fallback; A81 retrospective + B61 main amended; licence GRANTED; candidate amendment SHA empty (no candidate registered).
- **Config fingerprint:** `9ef0b3053c95de68` (full `9ef0b3053c95de685313c41e6413432c2b3a421803ef6dc39cca936943ee7140`); lock hash `021ee04de4977d17…` (full `021ee04de4977d172facd4f2dfecbdee3178cc583006ecf5c794b35fb5dca667`); master seed `20261207`.
- **Compute:** Kaggle CPU only, Accelerator None, Internet ON, private notebook, only the four V2 secrets attached. **GPU hours: 0.0.** No model training, no new inference, no new datasets, no human annotation. Environment: Python 3.13.18, NumPy 2.1.3, SciPy 1.16.3.
- **Exit codes (final run):** selftest 0, dry run 0, full synthetic 0, publish 0. The run's state records work packages N11.01–N11.12 as done; N11.02 (protocol lock) was completed before the run, not by the script.

### 2. Prerequisites

- **N7 closure:** DONE — report `docs/N7_FINAL_REPORT.md` (156 lines); corrected stats H1 +0.0441, 95% CI [-0.063, 0.150], p_corrected 0.4129, NOT established; H3a only partially supported; Holm PENDING_N8.
- **N8 closure:** empirical COMPLETE, inference LIMITED — run `n8-20261209-091500-v1`, artifact commit `cc27978031c78a2f0b8ce8d76ed12d3f3a859a64`. H2 NOT established (paired diff 0.0, p = NA); H3a SciFact joint p 0.2977 NOT supported, HealthFC 0.0105 supported; Holm PENDING; power BLOCKED_POWER_DESIGN. N6 caches remain BLOCKED_SCHEMA_PENDING and are not an N11 dependency.
- **N9 closure:** DONE — report `docs/N9_FINAL_REPORT.md` (256 lines); gates 28 PASS / 1 FAIL (N9-G09) / 0 BLOCKED; decision DESIGN_REFINEMENT, accepted with corrections under N11 §2. Corrected coverage A81 0.014815, B61 0.016393; CRC-final gap 0.3115 > 0.05; candidate NOT approved.
- **Protocol approval:** user + supervisor full approval 2026-12-09 18:53 +06, including the blanket approval for approved protocol/execution steps (lock, preflight, `--full_synthetic`, uploads, Telegram notices). Licence GRANTED (author permission + supervisor approval, recorded 2026-12-09; evidence `DATA_LICENSING.md`).
- **Earlier N11 Kaggle versions — failure history, recorded honestly:**
  - V1 (59.7 s, 2026-12-09 20:16–20:23 +06): cells 1–2 passed (HEAD `6968d74`, config LOCKED verified); cell 3 pytest **2 failed / 247 passed / 33 skipped** — T11-46 and T11-49 assumed the repo config is still DRAFT. Root cause was test-side: the suite had only ever run pre-lock; the lock was valid and unchanged. Fix: the `draft_cfg` fixture builds a DRAFT config in-memory from the repo config, T11-49 passes the draft config explicitly, new regression test T11-65 asserts the repo config validates at any lock stage (suite 282 → 283). Verified locally: full suite 283 passed / 0 failed / 0 skipped, synthetic 8/8. Fix uploaded 2026-12-09 ~22:47 +06 (3 commits, repo 107 → 110, HEAD `e416ea9`). Note: the first upload's `results/n11_unit_tests.csv` on main was an N11-only subset (46 rows) — the fix upload replaced it with the full 283-row file.
  - V2 (88.3 s, 2026-12-09 22:47–22:51 +06): preflight PASSED — pytest 250 passed / 33 skipped (the known Kaggle pattern; locally all 283 run); selftest PASSED, synthetic 8/8, dry run VALID, fingerprint `a381c88918a7c5c4`.
  - V3 (485.6 s, 2026-12-09 22:51–23:03 +06): `--full_synthetic` SUCCEEDED under run id `n11-20261209-141001-c81564` (`--no_push --no_telegram`): decision PROSPECTIVE_DESIGN_READY_FOR_REVIEW, gates 26 PASS / 0 FAIL / 1 BLOCKED / 2 NOT_RUN, 426 output files (10.01 MB) in the Kaggle working directory only — nothing pushed, no Telegram. V3 could NOT be published as-is: `--publish_verified` requires `allow_push=true` AND a config fingerprint matching the run-time config, and flipping the flag changes the fingerprint (verified `a381c88918a7c5c4` → `416b4a6cff8b8704`). The protocol intends `allow_push=true` as a lock decision, so the lock was re-issued (Amendment 10, §8) and the deterministic run repeated.
  - V4 (483.6 s, 2026-12-09 23:24–23:39 +06): cells 1–5 REPRODUCED V3 exactly (decision + gates, run id `n11-20261209-170421-996397`); cell 6 `--publish_verified` FAILED at `git pull --rebase` ("cannot pull with rebase: You have unstaged changes"). Root cause: the run's selftest rewrites the repo-root `results/n11_unit_tests.csv` (Kaggle counts 250/33 vs HEAD's 283/0), which is NOT in the publish path set, so `git_push_outputs` committed only the run dirs and the tree stayed dirty. Fix in `utils/automation.py:git_push_outputs` (shared by N7/N8/N9 scripts): after committing the publish paths, stash remaining tracked modifications, pull --rebase + push, then `git stash pop` (warning + stash left recoverable if the pop fails). Git mechanics verified locally against a bare remote. Second fix in the same pass: `tests/test_n11_cli.py:_write_smoke_unit_tests_csv` (T11-61) used to overwrite the repo-root evidence CSV with only the 46 non-CLI N11 rows — that caused the first upload's 46-row subset and the local file going stale again after a plain pytest run; it now writes to a temp dir, so the repo-root file is only ever written by `run_selftest` with the full suite. Full suite re-run with both fixes: 283 passed / 0 failed / 0 skipped, synthetic 8/8; local CSV regenerated to 284 lines. Fix uploaded 2026-12-10 00:15–00:18 +06 (4 commits, repo 114 → 118, HEAD `754f97f`; config untouched, same run id, no re-lock needed).
  - V5 (491.4 s): full + publish — SUCCEEDED. This report.
  - **Log-display lesson (carried from N8 V5):** Kaggle's Logs tab can show a stale version's log; V5 was confirmed from the Notebook tab, the reloaded Logs tab, and the pushed GitHub artifacts — do not trust a single tab.

### 3. Theory — Theorems A–D and exact feasibility (N11.04–N11.05)

Theorem A (order-statistic certification): for n independent calibration clusters and k observed non-S releases, the exact one-sided binomial tail B(k; n, α) must be ≤ δ for the threshold to certify. Theorem B (expected CRC plus final maximum rule): the CRC threshold controls expected loss; the final maximum rule takes the max of the CRC and order-statistic thresholds. Theorem C (rank invariance): a strictly increasing rescaling of the score cannot change order statistics, thresholds, or acceptance — score calibration alone cannot create utility. Theorem D (frozen gate redundancy): V≠S implies s ≤ 0.4, so for every threshold λ > 0.4 the verdict-gated q and the continuous s release exactly the same items; all N8 λ_crc / λ_final exceed 0.4 (5 gate cases verified).

Exact feasibility — minimum calibration n for k allowed non-S releases (binomial tail, verified by 20 order-statistic checks and 50 calibration regressions, all passing):

| k | Three-fold, per-policy δ = 0.05/3 | Single fixed pair, δ = 0.05 | Joint envelope, δ = 0.10/3 |
|---:|---:|---:|---:|
| 0 | 39 | 29 | 33 |
| 1 | 58 | 46 | 51 |
| 2 | 75 | 61 | 66 |
| 3 | 91 | 76 | 81 |
| 4 | 106 | 89 | 96 |
| 5 | 120 | 103 | 109 |

Consequence: a balanced three-fold design needs ≥ 87 total clusters for calibration n ≥ 58 and ≥ 113 for n ≥ 75. The historical A81 (calibration 54) and B61 (calibration 40/41) cannot certify k ≥ 1 at δ = 0.05/3 — the N8 bottleneck is arithmetic, not a scoring failure.

### 4. Designs D0–D4 (N11.06)

| Design | Per-policy δ | Family total | Feasible k≥1 at n=54 | Feasible k≥1 at n=40 | Verdict |
|---|---:|---:|---:|---|---|
| D0 — registered three-fold reference | 0.05 (0.05/3 per fold) | 0.10 | No | No | Reference only; A81 retrospective, B61 amended |
| **D1 — RECOMMENDED prospective amendment** | 0.05 | 0.10 | **Yes** | No | One frozen independent calibration set + one untouched test set, two separate policies; feasibility n ≥ 46 for k ≥ 1, planning target ≥ 76 for k ≥ 3 and ≥ 103 for k ≥ 5. Never split already-seen B61 and call it independent. Not retroactively the original H2. |
| D2 — joint envelope, theory-only | 0.10 | 0.10 | Yes | No | At joint δ = 0.10/3 the per-policy bound is only 0.10, NOT 0.05; cannot replace D0/D1 if per-policy 0.05 is mandatory |
| D3 — unequal allocation, arithmetic only | 0.05 | 0.05 | Yes | No | e.g. A81 (0.025, 0.0125, 0.0125); B61 n=40/41 cannot k=1 even at 0.05; not recommended for empirical replay now |
| D4 — Learn-then-Test (Angelopoulos et al., arXiv:2110.01052) | — | — | — | — | Literature method, NOT an invented algorithm; mathematical demonstration only unless a separate protocol is approved |

### 5. Simulations (N11.08)

All simulations use seed 20261207 and named deterministic streams; no synthetic parameter was fit to A81/B61 outputs.

- **Utility simulation (252 rows, D0 + D1, policies mrv / simple_a_1mb / continuous_s / paired_mrv_minus_simple):** mean U (MRV, D0, averaged over calibration sizes) — identical 0.447, improved ordering (γ = 0.4, ε = 0.05) 0.536, adverse (γ = 0.2, ε = 0.5) 0.373, strong dependence 0.442, tie saturation 0.443, tail contamination (Bernoulli 0.02 → 0.98) 0.286 with P(U > 0) = 0.799, distribution shift 0.124 with P(U > 0) = 0.999. Mean risk stays 0.015–0.029 across scenarios. The guarantee is void by construction under shift (D1 test applies the shift, calibration does not).
- **Bootstrap-max nonregularity:** P\*(M\* = M) observed 0.6306 / 0.636 / 0.640 / 0.6398 at n = 40 / 54 / 76 / 103 (5,000 reps each), against theory 0.6368 / 0.6356 / 0.6346 / 0.6339 (≈ 1 − 1/e = 0.6321). A bootstrap maximum that equals the observed maximum in ~63% of resamples cannot generate an unobserved larger maximum; percentile intervals for the exact-k threshold are therefore not automatically calibrated.
- **Counterexamples (6, all exhibited):** CE-01 high AUROC (0.99) with certifiable U = 0.00 — rank quality does not imply certifiable utility; CE-02 duplicated calibration clusters (true n = 27, not 54) — the order-statistic guarantee needs independent clusters; CE-03 item-level resampling claims the n = 100 bound while the valid cluster-level bound is 0.3487; CE-04 accepted-set unsupported fraction (1.0) vs cluster risk (0.01) measure different things; CE-05 the verdict gate is non-binding at operating thresholds (Theorem D); CE-06 a strictly increasing score transform leaves acceptance identical (Theorem C).
- **Distribution-free checks:** 20,000 uniform + 5,000 nonuniform repetitions, all passing; 20 order-statistic checks + 50 calibration regressions, all passing.

### 6. Prospective power (N11.09)

108 cells (mean gap 0 / 0.03 / 0.05 / 0.10 × n_test 25…3200, 10,000 trials/cell, paired cluster differences D_i ∈ {−1, −0.5, 0, 0.5, 1}). Headline: at gap 0.10 the joint point-and-lower power reaches 1.0 by m = 1600; at gap 0.05 the maximum over the grid is 0.5099 at m = 3200; at gap 0.03 the maximum is 0.0845 at m = 2400; at gap 0.0 power is 0.0 throughout (no effect, no power), as it must be. Conditional Hoeffding inference on frozen thresholds is specified for the prospective plan; the power table is a planning input, not a claim about the historical data.

### 7. Gates and decision (N11.12)

29 gates: **26 PASS / 0 FAIL / 1 BLOCKED / 2 NOT_RUN**; `hard_gates_clear=true`, `critical_complete=true`, no hard-gate failures. Blocked: **N11-G22** — fresh-data feasibility remains TO BE DETERMINED (expected for a synthetic-only run; the prospective plan defines D1 criteria but no dataset is claimed to exist). Not run: **N11-G27** (versioned artifact hash/readback, publish-only) and **N11-G28** (checkpoint row + Telegram, publish-only) — see §8 for the honest record of what the publish step actually did, since the gates file is evaluated at `--full_synthetic` time and stays NOT_RUN in it.

- **Decision: PROSPECTIVE_DESIGN_READY_FOR_REVIEW** (`human_review_required=true`, `candidate_approved=false`, `candidate_run_id=null`, `real_data_authorized=false`). The D1 design is complete and ready for review; the review must settle the fresh-dataset question before any real-data amendment. This decision does NOT authorize real-data collection or execution.
- **Review closure (N11.01):** the four N8 residual gates are classified and preserved — G12 NOT_RUN (no reconciliation check defined; N11 defines the private B61/DEV intersection check, counts/hashes only), G19 BLOCKED (historical coverage defect; corrected values verified, never pretend the N8 run was correct), G20 NOT_RUN (shared-draws evidence not found; code-verified trace is distinct from a historical per-replicate trace), G23 BLOCKED (BLOCKED_POWER_DESIGN by design; N11 prospective planning cannot retroactively establish power). **N9-G09 remains FAIL** — never force PASS; a new stage-specific authorization may permit synthetic-only work with the limitations acknowledged. N8 reconciliation: 30 PASS / 2 BLOCKED / 2 NOT_RUN. One record-keeping note: the closure JSON records a fetch error (HTTP 404) for the N9 gate-closure file at its expected path, so the 30/2/2 counts are carried from the N9 report's reconciliation record and preserved in `n11_gate_closure.csv`, not re-derived from that file.

### 8. Publication record

- **Re-lock (Amendment 10, 2026-12-09 23:04 +06):** V3 could not be published after a flag flip (fingerprint gate, §2). Re-lock: `expected_run_id: n11-20261209-170421-996397`, `allow_push: true`, `lock_hash: 021ee04de4977d17…`, post-re-lock fingerprint `9ef0b3053c95de68`; `draft_cfg` fixture also forces `allow_push=false` (canonical DRAFT config per protocol §11). Aggregate-only publication authorized under the user's 100% blanket approval for all thesis work (uploads + Telegram notices in the approved N11 scope); no item data.
- **Publish (V5, `--publish_verified`, run id `n11-20261209-170421-996397`):** 32 aggregate files pushed in one commit `17c5486ac6565b452f58a2ebdebb0675d7d858c6` ("N11: publish verified aggregates n11-20261209-170421-996397", 2026-12-09T18:29:26Z, parent `754f97f`): 5 figures, 8 manifest files, 17 result files, 2 LaTeX tables, under `manifests/n11/`, `results/n11/`, `figures/n11/`, `tables/n11/` for the run id. Verification, stated precisely (corrected 2026-12-10 after the N13 review caught the count): the GitHub tree lists 32 blobs. The publish step (`_verify_run_artifacts`) hash-verified the 30 files listed in `n11_artifact_manifest.json` (existence + SHA-256) before pushing. The artifact manifest itself and the run-state JSON (`n11_run_state_n11-20261209-170421-996397.json`) are not listed in the manifest and were not hash-verified at publish. Independent post-publish content reads covered the decision record, gates file, feasibility/design/power/utility/bootstrap-max/counterexample CSVs, and the environment manifest — not all 32 file hashes.
- **G27/G28, honestly:** the run's gates record keeps G27/G28 NOT_RUN because gates are evaluated at `--full_synthetic` time. What actually happened under `--publish_verified`: `_verify_run_artifacts` re-verified the run state (decision + fingerprint match + all 32 files present) before pushing; the push landed as commit `17c5486`; the Telegram notice was sent by the same step (the code prints nothing on success and logs only on failure — no Telegram error appears in the Kaggle log, and the secrets were verified attached). User confirmation of Telegram receipt is still awaited at the time of writing. The checkpoint row is NOT written by the script — `update_checkpoint` is never called in the N11 code path — so the row was inserted manually as part of this delivery: `CHECKPOINT.md` N11 → DONE, "N11 SYNTHETIC COMPLETE — REVIEW REQUIRED". G27/G28 are therefore satisfied in substance (verified push + Telegram sent + checkpoint row) while remaining NOT_RUN in the run-time gates record; that is recorded here rather than back-edited into the gates file.
- **Telegram:** notice sent on publish (`[N11] Synthetic run n11-20261209-170421-996397 published: decision PROSPECTIVE_DESIGN_READY_FOR_REVIEW. Aggregate-only outputs, no item data.`); user confirmation of receipt still awaited.

### 9. Limitations — what N11 does NOT establish

- **H1 is not established** (N7: +0.0441, CI [−0.063, 0.150], p_corrected 0.4129). N11 adds no empirical evidence for or against H1.
- **H2 is not established.** Formal p remains NA. The paired difference is 0.0 in both historical designs, and the D1 design is prospective, not retroactively the original H2.
- **H3a SciFact is not established; HealthFC is secondary/nominal.** N11 does not change either.
- **Holm remains incomplete** because valid inputs are incomplete; adjusted p remains NA.
- **Power remains BLOCKED_POWER_DESIGN for the historical empirical design.** §6 is prospective planning only.
- **N9-G09 remains a historical failed hard gate.**
- **N6 caches remain BLOCKED_SCHEMA_PENDING**; not an N11 dependency.
- **No dataset is claimed to exist.** The prospective plan (`docs/N11_PROSPECTIVE_CALIBRATION_PLAN.md`) is metadata/literature/rights checks only; if fresh calibration proves impossible, the record is `BLOCKED_FRESH_CALIBRATION`.
- **No novelty is claimed from standard facts:** conformal risk control (Angelopoulos et al., ICLR 2024), Learn-then-Test (arXiv:2110.01052), Wilks order-statistic tolerance limits, and the Hoeffding inequality are cited as the literature they are.

### 10. Manuscript corrections carried from N11 §2 (N9.09 decision ACCEPTED_WITH_CORRECTIONS)

1. Say "score overlap and conservative finite-sample maximum certification jointly limit utility." Do not claim the scorer is conclusively adequate; AUC > 0.5 does not rule out upper-tail failure. Threshold-zero high utility comes with high risk (A81 MRV U 0.8642, risk 0.6543) and is not evidence for a useful safe policy.
2. q and s give the same release decisions above the bound, not identical scores. The verdict gate is **non-binding/redundant** at operating thresholds. N9 report line 87's "binding" wording is reversed; line 225's "certification is the binding constraint" is correct. Removing the gate does not solve N8.
3. N9 check "D=0 iff single unique source" is not a general theorem. `n_unique<2 ⟹ D=0` is a theorem; the converse was a cache-empirical coincidence (810/810 on cache). Relabel as one-way theorem plus cache observation. `a_gated` is gated a, not ungated a.
4. Paired rejection denominators: A81 324 comparisons, 8 successes, 12 S-release pair occurrences, 6 unique accepted S items; B61 244 comparisons, 4 successes, 8 pair occurrences, 4 unique accepted S items. Conditional rates 8/12 and 4/8. Distinguish unique items from pair occurrences.
5. Coverage is all accepted divided by all items, separate from supported retention. Risk is eligible-cluster any-error, not accepted-set unsupported fraction.
6. "One cluster above infeasibility" applies only to B61 fold 0, n = 40 versus minimum 39. B61 folds 1–2 have 2 clusters of slack; A81 has 15. N9 report §8/line 225 overgeneralized this.

### 11. Next steps

1. **Human review** of the D1 prospective design (required by the decision) — including the fresh-dataset question (metadata/literature/rights checks in `docs/N11_PROSPECTIVE_CALIBRATION_PLAN.md`).
2. **No real-data work** until a separately approved amendment addresses prerequisites and claim scope (N11 explicitly does not authorize it).
3. **Manuscript:** draft the final Results & Discussion in LaTeX from verified numbers, applying the six corrections in §10 and the honest limits in §9; N7/N8/N9/N11 reports are the source record.
4. **Thesis timeline:** the 30-day goal (due 2027-01-06) continues; the Week-1 checkpoint/outline (2026-12-10) and OSF preregistration / development freeze (2026-12-12) are the next dated milestones, not yet confirmed as completed.
