# N9 Final Report — Root-Cause Analysis and Targeted Policy Refinement

## Part L — Completion Report

### 1. Execution identification

- **Stage:** N9 — Root-Cause Analysis and Targeted Policy Refinement (module E9)
- **Final run ID:** `n9-20261209-123000-v1` (Kaggle Version 3 of the notebook `medrisk-verify-2-n9-root-cause`, scriptVersionId `380326437`)
- **Run date:** 2026-12-09 18:28–18:33 +06 (12:28–12:33 UTC), 98.6 s CPU; run manifest created 2026-12-09T12:30:32Z
- **Frozen Phase 1 source:** repo `yeatasim-cse9/medrisk-verify`, commit `2e4e8ecd32d33333fb8a0577b509a2ab4e760519` ("N6: results/n6_summary.json", 2026-12-08T13:38:16Z). Reference clone detached at that commit, push URL DISABLED.
- **V2 source commit at execution:** `2de0f41` (full `2de0f41c9a9549e3b2bf9361c7d9a3936d100d82`; the V1-fix commits: functional T69 audit check, regression test T9-36). Script SHA-256 `e0aa5853d4616ce3c1e51f0f9346afb529259f9f36e45da8b2ede4e1b9e8d027`.
- **Protocol status:** LOCKED 2026-12-09 17:41 +06 (user + supervisor approval; blanket approval for approved protocol/execution steps). Protocol SHA-256 `e55ac09bff518b90036acb7c2a16e85600c9748a6b37ab5b14f0cbd5e3d4cf88`. Locked decisions: no formally valid H2 p-value (H2 p = NA); diagnostic intervals only; undefined replicates counted, never excluded; H3a repair approved and executed in N8 (SciFact primary, joint p = max); Holm p-values only, no adjusted CIs; DEV-only power diagnostic attempted with BLOCKED fallback; A81 retrospective + B61 main amended; licence GRANTED; candidate amendment SHA empty (no candidate registered).
- **Config fingerprint:** `1185a05556da494f` (full `1185a05556da494f4042b015fde32434d1cba89f7c0b556c008052d3e08b08d6`); master seed `20261207`; α = 0.10; δ\* = 0.05; δ_fold = 0.05/3 unrounded; diagnostic grid α [0.05, 0.10, 0.15, 0.20] × δ\* [0.025, 0.05, 0.10]; policies `mrv`, `simple_a_1mb`, `continuous_s` (+ `a_gated` diagnostic ablation); `allow_test_tuning` false; `allow_candidate` false.
- **Compute:** Kaggle CPU only, Accelerator None, Internet ON, private notebook, only the four V2 secrets attached. **GPU hours: 0.0.** No model training, no new inference, no new datasets, no human annotation.
- **Exit codes (final run):** selftest 0, audit 0, closure 0, diagnostics 0, figures 0, gates/decision 0, push 0. The run's state manifest records work packages N9.01–N9.09 and N9.11 as done; N9.02 (protocol lock) was completed before the run (2026-12-09 17:41 +06), not by the script. N9.10 (candidate replay) is NOT_RUN; N9.12 (final review) is completed by this report.

### 2. Prerequisites

- **N7 closure:** DONE — N7 final report `docs/N7_FINAL_REPORT.md` (156 lines); corrected stats H1 +0.0441, 95% CI [-0.063, 0.150], p_corrected 0.4129, NOT established; H3a only partially supported; Holm PENDING_N8.
- **N8 closure:** empirical COMPLETE, inference LIMITED — run `n8-20261209-091500-v1`, artifact commit `cc27978031c78a2f0b8ce8d76ed12d3f3a859a64`. H2 NOT established (paired diff 0.0, p = NA); H3a SciFact joint p 0.2977 NOT supported, HealthFC 0.0105 supported; Holm PENDING; power BLOCKED_POWER_DESIGN. N6 caches remain BLOCKED_SCHEMA_PENDING and are not an N9 dependency.
- **Protocol approval:** user + supervisor full approval 2026-12-09 16:39–16:42 +06, including the blanket approval for approved protocol/execution steps (lock, preflight, `--full`, uploads, Telegram notices). Licence GRANTED (author permission + supervisor approval, recorded 2026-12-09; evidence `DATA_LICENSING.md`).
- **Earlier N9 Kaggle versions — failure history, recorded honestly:**
  - V1 (57.5 s, 2026-12-09 17:55 +06): cells 1–3 PASSED (clone at `e855754`; pytest 184 passed / 33 skipped; selftest PASSED, synthetic 7/7, dry run VALID). Cell 4 `--audit_only` FAILED after verifying all inputs with `[N9] REFUSED: utils/automation.py lacks the T69 row-insertion fix`. This was a **false refusal, not a missing fix**: `run_audit` probed for the literal string `"inserted new table row"` in `utils/automation.py`, but that phrase never appears contiguously in the source — the log message is split across two f-string literals (`"inserted "` + `"new table row for step ..."`). The T69 fix was present the whole time (insertion code + T69 passing); the probe was wrong.
  - Fix: `run_audit` now calls `verify_t69_insertion_fix(automation)`, a functional check — it runs `update_checkpoint` on a temp CHECKPOINT.md with no N9 row and asserts the row is inserted. Regression test T9-36 added (suite 217 → 218): passes with the real module, refuses a fake module that never inserts, and pins the absent literal string as the V1 root cause. Verified locally: `--audit_only` passes end-to-end (dummy env secrets, `--no_push --no_telegram`, public cache downloads) with "T69 insertion fix verified functionally", exit 0; full `--selftest` 218 passed / 0 failed / 0 skipped, synthetic 7/7. Fix uploaded 2026-12-09 ~18:16 +06 in 4 commits (`f0f57c1`, `93c470e`, `dcfef8b`, `2de0f41`; repo 87 → 91); remote script and the regenerated 218-row test CSV verified on GitHub. Config UNCHANGED (fingerprint still `1185a05556da494f`) — a code-only fix after lock, same pattern as N8 V5→V6.
  - V2 (71.8 s, 2026-12-09 ~18:27 +06): preflight PASSED — all 6 cells; pytest 185 passed / 33 skipped (one more passing test than V1: T9-36 now runs on Kaggle); selftest PASSED, synthetic 7/7, dry run VALID; audit "T69 insertion fix verified functionally"; closure corrected coverage A81 0.0148 / B61 0.0164; diagnostics formula 6/6 PASS.
  - V3 (98.6 s): full integrated `--full` run — SUCCEEDED. This report.
  - **Log-display lesson (carried from N8 V5):** Kaggle's Logs tab can show a stale version's log; V3 was confirmed from the Notebook tab and the reloaded Logs tab agreeing, and from the pushed GitHub artifacts — do not trust a single tab.

### 3. Cache and dataset validation — audit (N9.03)

All three caches acquired from public GitHub releases and hash-verified against the N7-verified SHA-256 values (`manifests/n9/n9-20261209-123000-v1/n9_input_manifest.json`):

| Cache (release) | Rows | Size (B) | SHA-256 | Status |
|---|---:|---:|---|---|
| `hc_item_profiles.parquet` (n2-profile-cache) | 1,106 | 53,995 | `e61efb9ecbdd9e371fb58cece8c35417f3880dc16e19e5347fe3f0e7451e532f` | verified |
| `e1_mei_scores.parquet` (n3-baselines-cache) | 1,106 | 43,891 | `4f1b096a4ec1ebe763246acdb1dfd2243472b09147f00a616e499c606a857494` | verified |
| `hc_window_scores.parquet` (n2-profile-cache) | 28,626 | 186,133 | `92ff26cba12e731116f2ef2c612cc0a07a4ce5a93ba1c062ab493e1aeac6b6aa` | verified |

- Cross-cache join: **1,106/1,106** (0 unmatched); metadata mismatches 0; score diffs within tolerance (5e-7); `q_simple = a*(1-b)` within 1e-6. Join OK.
- Canonical counts: **81 clusters / 810 items** — DEV 20/200 (S 40), CAL 36/360 (S 72), TEST 25/250 (S 50). X2 (134) and DUP (162) items excluded from Z and U.
- Split verification: **PASS** — seeds 20261207, question counts 20/36/25, all pairwise question overlaps 0 (`results/n9/n9-20261209-123000-v1/n9_split_audit.csv`).
- Item-level caches were NOT uploaded to public GitHub/Releases or public Kaggle outputs; redistribution/use permissions were reviewed (N9-G02 PASS, licence GRANTED).

### 4. Fold registries (N9.03)

Deterministic fold assignment (cluster IDs sorted by exact UTF-8 bytes; `np.random.default_rng(20261207).permutation`; `np.array_split(ix, 3)`; same seed independently for both designs; no seed search). Registries are private; only aggregate counts and hashes are public. Both designs reproduce N8 exactly.

| Design | n | Test folds | Calibration folds | Registry hash | DEV |
|---|---:|---|---:|---|---:|
| A81_RETROSPECTIVE | 81 | [27, 27, 27] | [54, 54, 54] | `fc929f2722d16c52…` | 20 |
| B61_DEV_DISJOINT_AMENDED | 61 | [21, 20, 20] | [40, 41, 41] | `959c3abe5d57cd3a…` | 0 |

Each cluster is held out once and calibrated twice; no cluster is in its own test fold's calibration set; B61 DEV intersection is zero in both roles.

### 5. N8 closure — corrected coverage, gate reconciliation, threshold counts (N9.02)

**Coverage defect — confirmed and corrected.** `utils/crossfit.py` lines 479 and 548 originally computed `"coverage": (acc_s / sup_tot)` — supported-item retention, not coverage. The corrected definition is `coverage = total_accepted / total_items`, with `supported_item_retention` kept as a separate field. The fix was verified by a read-only replay on the local caches before lock and by the private replay in this run (replay `matches: true`, `differences: []`). Corrected pooled values (`results/n9/n9-20261209-123000-v1/n8_pooled_results_corrected.csv`; erratum `docs/N8_ERRATA.md`):

| Design | Policy | Mean U | Risk | Coverage (corrected) | Coverage (N8 original) | S accepted | non-S accepted | Total accepted / items | Item false acceptance | Accepted-set unsupported fraction |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A81 | MRV | 0.037037 | 0.012346 | **0.014815** (12/810) | 0.037037 | 6 / 162 | 6 / 648 | 12 / 810 | 0.009259 | 0.5 |
| A81 | simple | 0.037037 | 0.012346 | **0.014815** (12/810) | 0.037037 | 6 / 162 | 6 / 648 | 12 / 810 | 0.009259 | 0.5 |
| B61 | MRV | 0.032787 | 0.016393 | **0.016393** (10/610) | 0.032787 | 4 / 122 | 6 / 488 | 10 / 610 | 0.012295 | 0.6 |
| B61 | simple | 0.032787 | 0.016393 | **0.016393** (10/610) | 0.032787 | 4 / 122 | 6 / 488 | 10 / 610 | 0.012295 | 0.6 |

Full precision: A81 mean U `0.037037037037037035`, risk `0.012345679012345678`, coverage `0.014814814814814815`; B61 mean U `0.03278688524590164`, risk `0.01639344262295082`, coverage `0.01639344262295082`. Fold mean U: A81 [0.111111, 0.0, 0.0]; B61 [0.095238, 0.0, 0.0]. All retained utility comes from fold 0 alone in both designs; folds 1–2 retain nothing under either policy. **The two policies are identical on every pooled number in both designs** — paired difference 0.0, exactly as in N8.

**N8 report sentence corrected.** The N8 final report (§5) said "No fold shows a nontrivial certified policy with positive retained utility for either policy." That sentence is inconsistent with its own table: fold 0 in both designs has a feasible threshold below 1 (λ_final 0.821432) with positive observed U (A81 0.111111, B61 0.095238). The erratum (`docs/N8_ERRATA.md`) records the correction: both policies retain some supported items in fold 0 only; neither exhibits an advantage or positive utility in every fold. The true operative claim is **"no MRV advantage to certify"**, not "no fold with a nontrivial certified policy".

**Calibration-count naming — confirmed.** `calibrate_and_validate` returns `cal_any_error_count = above_crc`, the count of calibration Z values above λ_crc — CRC exceedances, not final-threshold exceedances. The threshold-count addendum (`results/n9/n9-20261209-123000-v1/n8_threshold_counts_addendum.csv`) separates the three counts explicitly: `cal_any_error_count_crc` is **4** (A81) and **3** (B61) in every fold and policy; `cal_any_error_count_final` and `cal_any_error_count_cert` are **0 in every fold and policy**, as the k = 0 construction requires (`final_exceedances_must_be_zero: True` everywhere). BinomCDF(k = 0): A81 0.003381391913522723 (n = 54); B61 fold 0 0.014780882941434585 (n = 40), folds 1–2 0.01330279464729112 (n = 41).

**N8 gate reconciliation.** N8's 34 gates reconciled from the N8 artifacts: **30 PASS / 2 BLOCKED / 2 NOT_RUN** (`manifests/n9/n9-20261209-123000-v1/n8_gate_closure_n9-20261209-123000-v1.json`). The 2 BLOCKED and 2 NOT_RUN are the known N8 limitations (power BLOCKED by design; Holm pending; N6-schema-dependent gates). This reconciliation is the reason N9-G09 fails — see §12.

### 6. Score algebra and separation (N9.04–N9.05)

**Formula checks 6/6 PASS** (`results/n9/n9-20261209-123000-v1/n9_score_formula_checks.csv`; tolerance 1e-6 on cached 6-decimal scores; 1e-12 exactness asserted on full-precision synthetic clusters):

| Check | Statement | n checked | n failed | Max abs error |
|---|---|---:|---:|---:|
| a | `q ≤ s ≤ simple ≤ 1` | 810 | 0 | 9.49e-07 |
| b | non-S verdict implies `s ≤ τ₀ = 0.4` | 402 | 0 | 0.0 |
| c | `q` gate (`q = s·1[V=S]`) | 810 | 0 | 0.0 |
| d | `D = 0` iff single unique source | 810 | 0 | 0.0 |
| e | no-k inactive (η = 0, ζ = 1) | 810 | 0 | 9.49e-07 |
| f | `q_simple = a·(1-b)` | 810 | 0 | 9.49e-07 |

The bound argument holds: at η = 0, ζ = 1, τ₀ = 0.4, τₓ = 0.7, `0 ≤ q ≤ s ≤ simple ≤ 1`, and for predicted verdict V ≠ S, `s ≤ simple ≤ 0.4`. All N8 λ_crc (0.644–0.761) and λ_final (0.821432 / 0.860765 / 0.96097) exceed 0.4, so the verdict gate is binding at every operating threshold.

**q/s equivalence — verified on every fold** (`n9_qs_equivalence.csv`): λ_crc and λ_final are identical for q (MRV) and s (continuous) in all 6 folds (A81: 0.704363 / 0.821432, 0.682557 / 0.96097, 0.704363 / 0.96097; B61: 0.704363 / 0.821432, 0.704363 / 0.96097, 0.643975 / 0.96097); `crc_equal`, `final_equal`, `acceptance_agrees_above_0.4` and the `t > 0.4` condition are all True in every fold. The frozen hard gate `1[V=S]` therefore contributes nothing at the thresholds that matter — q and s release exactly the same items. Any difference between MRV and continuous s can only appear below 0.4, where no certified threshold lives.

**Score separation — S vs non-S** (`n9_score_ranking.csv`; AP / AUROC, n_pos / n_neg):

| Population | Policy | AP | AUROC | n_pos / n_neg |
|---|---|---:|---:|---:|
| DEV | mrv | 0.6344 | 0.8606 | 40 / 160 |
| DEV | simple_a_1mb | 0.5179 | 0.8363 | 40 / 160 |
| DEV | continuous_s | 0.6476 | **0.8738** | 40 / 160 |
| DEV | a_gated | 0.3411 | 0.7594 | 40 / 160 |
| CAL | mrv | 0.5286 | 0.8056 | 72 / 288 |
| CAL | simple_a_1mb | 0.4543 | 0.7836 | 72 / 288 |
| CAL | continuous_s | 0.5430 | 0.8297 | 72 / 288 |
| CAL | a_gated | 0.3065 | 0.7130 | 72 / 288 |
| TEST | mrv | 0.5753 | 0.7842 | 50 / 200 |
| TEST | simple_a_1mb | 0.5089 | 0.7562 | 50 / 200 |
| TEST | continuous_s | 0.5920 | 0.8126 | 50 / 200 |
| TEST | a_gated | 0.4392 | 0.7362 | 50 / 200 |
| A81 pooled | mrv | 0.5533 | 0.8136 | 162 / 648 |
| A81 pooled | simple_a_1mb | 0.4764 | 0.7930 | 162 / 648 |
| A81 pooled | continuous_s | 0.5684 | 0.8372 | 162 / 648 |
| A81 pooled | a_gated | 0.3320 | 0.7308 | 162 / 648 |
| B61 pooled | mrv | 0.5349 | 0.7968 | 122 / 488 |
| B61 pooled | simple_a_1mb | 0.4676 | 0.7749 | 122 / 488 |
| B61 pooled | continuous_s | 0.5498 | 0.8219 | 122 / 488 |
| B61 pooled | a_gated | 0.3473 | 0.7224 | 122 / 488 |

Score ordering is better than chance in every population and policy, and `continuous_s` outranks `mrv`, which outranks `simple_a_1mb` everywhere — but the ranking advantage does not survive the certification threshold (see §7).

**Score distributions (DEV, `n9_score_distribution.csv`).** MRV S items: mean 0.5647, median 0.6313, q05 0.0, q75 0.7300, q95 0.8630, max 0.9056 (n = 40, 4 zeros). MRV non-S items: mean 0.1510, median 0.0, q75 0.2965, q95 0.7079, max 0.7614 (n = 160, 108 zeros). Simple S items: mean 0.5766, median 0.6313, max 0.9056. Simple X items: mean 0.3471 vs MRV X mean 0.2186 — the gate suppresses opposing-verdict scores, as designed. I0 items are 0.0 under both policies. The S and non-S distributions overlap heavily: the non-S q95 (0.7079) sits above the S median (0.6313), so no threshold separates the two populations cleanly.

**High non-S tail attribution** (`n9_tail_attribution.csv`). Above 0.8 in CAL, MRV has 8 hits (max 0.96097, conditions C and X, 2 clusters); above 0.9, 2 hits (max 0.96097, condition C, 1 cluster). In DEV, simple has 4 hits above 0.8 (max 0.860765, condition X, 1 cluster). The ungated `a_gated` ablation saturates: 52 hits above 0.8 in DEV (30 above 0.9), 108 in CAL — the raw `a` score alone cannot separate S from non-S at high values; the opposition term is doing the work, and the verdict gate then discards it.

**Paired decision overlap** (`n9_policy_overlap.csv`). MRV vs simple and MRV vs continuous_s: symmetric difference **0**, Jaccard **1.0** in both designs — the three policies release exactly the same accepted sets (12 items A81, 10 items B61). MRV vs `a_gated`: symmetric difference 12 (Jaccard 0.4) in A81 and 4 (Jaccard 0.667) in B61 — the ablation releases different items, but it is a diagnostic only, not a candidate. Exact tie cases: 0 everywhere.

### 7. Threshold decomposition — the certification bottleneck (N9.06)

`results/n9/n9-20261209-123000-v1/n9_threshold_decomposition.csv`: five threshold modes (zero / crc / cert / final / reject_all) × 3 policies × 3 folds × 2 designs. Fold 0 (the only fold with positive final utility):

| Design | Fold | Policy | λ_crc | λ_cert | λ_final | U (zero) | U (crc) | U (cert/final) | Accepted (final) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| A81 | 0 | mrv | 0.704363 | 0.821432 | 0.821432 | 0.8519 (126/270) | 0.2963 (28/270) | **0.1111** (12/270) | 12 |
| A81 | 0 | simple | 0.719785 | 0.860765 | 0.860765 | 1.0 (216/270) | 0.2963 (32/270) | **0.1111** (12/270) | 12 |
| A81 | 0 | continuous_s | 0.704363 | 0.821432 | 0.821432 | 1.0 (216/270) | 0.2963 (28/270) | **0.1111** (12/270) | 12 |
| B61 | 0 | mrv | 0.704363 | 0.821432 | 0.821432 | 0.8095 (110/210) | 0.2857 (18/210) | **0.0952** (10/210) | 10 |
| B61 | 0 | simple | 0.721653 | 0.821432 | 0.821432 | 1.0 (168/210) | 0.2857 (18/210) | **0.0952** (10/210) | 10 |
| B61 | 0 | continuous_s | 0.704363 | 0.821432 | 0.821432 | 1.0 (168/210) | 0.2857 (18/210) | **0.0952** (10/210) | 10 |

Folds 1–2: λ_final 0.96097 in every design and policy, final U **0.0** (0 accepted) — the calibration maximum is higher than every test Z, so nothing is released. The CRC-only thresholds already cut utility hard (fold-0 CRC U 0.2857–0.2963 vs zero-threshold U 0.8095–1.0), and the exact-certification step (λ_cert = calibration maximum, k = 0) cuts it again (fold-0 final U 0.0952–0.1111). **The largest CRC-vs-final gap is B61 continuous_s: CRC-mode pooled U 0.3443 (42/122 S accepted) vs certified final U 0.0328 (4/122), gap 0.3115** — the decision evidence (§13). The decomposition shows the loss is not in the scores: at threshold 0 the same policies retain U 0.81–1.0. It is in the thresholds — CRC at α = 0.10, then the k = 0 exact maximum, applied to 40–54 calibration clusters.

**Maximum-cluster influence** (`n9_extreme_influence.csv`; 580 rows: 12 fold rows + 568 leave-one-out rows). λ_final is the calibration maximum, so one cluster sets the threshold. Top-3 calibration Z values are untied in every fold (n_tied_at_max = 1; gaps 0.039–0.239). Removing one calibration cluster changes U in **9 of 568** LOO rows and the threshold in 12; no removal makes any fold infeasible (0 infeasible). The influential clusters are **118** (the fold-0 maximum) and **173** (the folds-1–2 maximum):

| Design | Fold | Policy | Removed cluster | U: original → LOO | λ_final: original → LOO |
|---|---|---|---|---|---|
| A81 | 0 | mrv | 118 | 0.1111 → 0.2963 | 0.821432 → 0.759542 |
| A81 | 1 | mrv | 173 | 0.0 → 0.1111 | 0.96097 → 0.821432 |
| A81 | 2 | mrv | 173 | 0.0 → 0.1111 | 0.96097 → 0.761411 |
| A81 | 1 | simple | 173 | 0.0 → 0.0741 | 0.96097 → 0.860765 |
| A81 | 2 | simple | 173 | 0.0 → 0.0741 | 0.96097 → 0.777018 |
| B61 | 0 | mrv | 118 | 0.0952 → 0.2857 | 0.821432 → 0.721653 |
| B61 | 1 | mrv | 173 | 0.0 → 0.4 | 0.96097 → 0.721653 |
| B61 | 0 | simple | 118 | 0.0952 → 0.2857 | 0.821432 → 0.761259 |
| B61 | 1 | simple | 173 | 0.0 → 0.25 | 0.96097 → 0.761259 |

Removing cluster 173 from B61 fold 1 raises MRV U from 0.0 to 0.4 — the entire zero-utility outcome in that fold hangs on one cluster's Z. The certified policy is a single-cluster statistic; this is influence as sensitivity, not deletion (N9-G19 PASS) — no cluster was removed from the analysis.

**Risk–utility curve** (`n9_risk_utility_curve.csv`) is a TEST-label-based descriptive oracle curve, **never a valid operating point** (labelled as such in every row). At threshold 0, A81 MRV shows risk 0.6543, U 0.8642, coverage 0.5037, accepted-set unsupported fraction 0.6569 (408/810 accepted: 140 S, 268 non-S). It is included only to show what the scores could do without certification — the gap between 0.8642 (oracle) and 0.0370 (certified) is the price of the finite-sample certification, not of the scores.

### 8. Sensitivity and feasibility (N9.07)

**Exact feasibility** (`n9_feasibility_grid.csv`; α = 0.10, δ_fold = 0.05/3). Minimum calibration n for k = 0 is **39** (BinomCDF 0.0164232); k = 1 needs **58** (0.0165157); k = 2 needs **75** (0.0161288); k = 3 needs **91** (0.0156530). All N8 calibration sizes (40, 41, 54) clear the k = 0 bar with no slack to spare at n = 40–41 (CDF 0.0148 / 0.0133); dropping one calibration cluster from 40 to 39 stays feasible, from 39 to 38 does not. The design lives one cluster above infeasibility.

**Sensitivity grid** (`n9_sensitivity_pooled.csv`, 72 pooled cells; `n9_sensitivity_fold.csv`, 216 fold cells; 12 α × δ\* combinations × 3 policies × 2 designs). At the registered reference (α = 0.10, δ\* = 0.05) all three policies give the same U in each design (A81 0.037037, 12 accepted; B61 0.032787, 10 accepted). At the strictest corner (α = 0.05, δ\* = 0.025) U = **0.0 for all policies in both designs**. At the loosest corner (α = 0.20, δ\* = 0.10) A81 MRV and continuous_s reach U 0.3580 (86 accepted, risk 0.0988, coverage 0.1062) and simple U 0.2840 (80 accepted, risk 0.0864) — but every non-reference cell is labelled **exploratory**, no winner is selected, and no α/δ\* relaxation is proposed (see §13). The grid shows the outcome is threshold-driven: loosening the risk budget moves U a lot, changing the policy moves it not at all at the registered setting.

### 9. H1 / X2 scope (N9.08)

**H1 scope is NOT blocked** (`manifests/n9/n9-20261209-123000-v1/n9_h1_scope.json`; `results/n9/n9-20261209-123000-v1/n9_h1_scope_and_pairs.csv`). Scope: TEST only; S/C/canonical X; X2 → X optional; I0 and DUP excluded. TEST rows: 342. X2 total: **42 rows in 21 clusters** (21 "yes" / 21 "no"). Binary Macro-F1, canonical (n = 200) vs X2-extended (n = 242):

| Policy | Canonical F1 | X2-extended F1 |
|---|---:|---:|
| MRV | 0.574645 | 0.585389 |
| DeBERTa | 0.530516 | 0.532687 |

X2 verdict distribution (MRV): X 24, S 18. Extending the population with X2 moves MRV's F1 by +0.0107 and DeBERTa's by +0.0022 — the same direction, a small change, and no scope expansion is claimed: the canonical H1 (+0.0441, p 0.4129, NOT_ESTABLISHED) remains the historical result, and the X2-extended values are descriptive scope diagnostics, not a re-estimated H1.

**Paired rejection** (the rejection-definition closure). Pairs are the two polarities of the same question; a pair "succeeds" when the policy releases the S item and rejects the paired non-S item under the frozen final thresholds:

| Design | Policy | n pairs | Successes | Success rate | S released | Success given S released |
|---|---|---:|---:|---:|---:|---:|
| A81 | mrv | 324 | 8 | 0.0247 | 6 | 0.6667 |
| A81 | simple | 324 | 8 | 0.0247 | 6 | 0.6667 |
| B61 | mrv | 244 | 4 | 0.0164 | 4 | 0.5 |
| B61 | simple | 244 | 4 | 0.0164 | 4 | 0.5 |

Identical for both policies in both designs, as expected from the identical accepted sets (§6). No undefined pairs occurred.

### 10. Inference status — H2, Holm, H3a, power

- **H2 formal p = NA.** No formally valid H2 p-value exists for the cross-fitted designs (locked decision (a)); the N8 joint-fold bootstrap intervals are diagnostics only, and the fixed-split H2 p = 1.0 from N7 was never substituted. Paired difference is 0.0 in both designs; H2 is NOT established.
- **Holm: PENDING_N8 / PRIMARY_HOLM_PENDING_VALID_INPUTS.** Primary family H1/H2/H3a: H3a p 0.2977 VALID; H1 MISSING (historical p 0.4129 is not a valid primary-family input under the locked rules); H2 MISSING (p = NA). Adjusted p-values NA. Holm p-values only, no adjusted CIs.
- **H3a: nominal/approximate.** The N8 joint p-values (SciFact 0.2977, HealthFC 0.0105) come from `multiplicity.noninferiority_p_bootstrap`, an uncentered percentile-tail proportion — not the locked centered (Hall) bootstrap p-value for primary endpoints. They are labelled nominal/approximate unless a justified inference method is validated. Point estimates, intervals, legs and support conclusions are preserved: SciFact NOT supported, HealthFC supported (secondary).
- **H1 (historical, N7 canonical):** MRV − DeBERTa binary Macro-F1 **+0.0441282408**, 95% CI **[-0.0630419562, 0.1498663082]**, p 0.4129, **NOT_ESTABLISHED**. X2 scope unresolved as a confirmatory question; the §9 diagnostics do not change it.
- **Power: BLOCKED_POWER_DESIGN** for both designs. No invented power estimate, and no power estimate from observed N8/N9 results.

### 11. Automated tests (N9.11)

- **Unit/regression suite in the V3 run: 185 passed, 0 failed, 33 skipped** (218 total; pytest in the run itself). The 33 skips are by design: tests needing local Phase 1 caches skip when absent on Kaggle (cache validation is the audit step's job), plus T64 (H3a repair on the local e3 cache). Locally the full suite is **218 passed, 0 failed, 0 skipped** (verified after the V1 fix; `results/n9_unit_tests.csv`, 218 rows, all passed; `results/n9_synthetic_checks.csv`, 7 rows).
- **Synthetic checks: 7/7 PASS** (SYN-IDENTICAL-POLICIES, SYN-TIED-SCORES, SYN-HIGH-NONS-MAXIMA, SYN-KNOWN-TOY, SYN-UNEQUAL-WEIGHTING, SYN-CALIBRATION-BOUND, SYN-BOOTSTRAP-COVERAGE).
- The suite caught and fixed a real bug during N9: the brittle T69 string probe in `run_audit` (V1 false refusal, pinned by new regression test T9-36, which calls the functional check on the real module and on a fake module that never inserts, and asserts the literal string is absent from `automation.py`). No test-set tuning or retrospective model selection: frozen config enforced, `allow_test_tuning` false.

### 12. Quality gates (N9-G01–G29)

**28 PASS / 1 FAIL / 0 BLOCKED / 0 NOT_RUN** (`results/n9/n9-20261209-123000-v1/n9_quality_gates.json` and `.csv`; summary: `hard_gate_failures: ["N9-G09"]`, `hard_gates_clear: false`, `critical_gates_without_pass: []`, `critical_complete: true`).

PASS gates (28): **G01** credentials / parent protection (V2-only, no parent write path); **G02** licence scope; **G03** protocol lock; **G04** input fingerprints match N7/N8; **G05** joins / canonical counts; **G06** fold identities reproduce N8 hashes; **G07** N8 coverage fix verified; **G08** calibration-count correction verified; **G10** no formal-p mislabel (H2 p NA, H3a nominal); **G11** score-formula verification; **G12** high-threshold equivalence (t > 0.4); **G13** correct score/population denominators; **G14** paired decision overlap; **G15** calibration-only thresholds; **G16** correct exact delta/k feasibility; **G17** strict ties and reject-all handling; **G18** sensitivity with no selection, no best-cell headline; **G19** influence as sensitivity, not deletion; **G20** H1 scope resolved; **G21** candidate separation and approval (blocked unless separately locked); **G22** tests pass with skip evidence; **G23** deterministic benchmark agreement (private replay matches N8 counts/U/risk); **G24** figures/ledger reconcile with results; **G25** aggregate-only public artifacts, no secret/data leakage; **G26** CPU actual usage, GPU budget 0 h; **G27** remote hash readback verified; **G28** checkpoint and Telegram status recorded; **G29** explicit decision and limitations recorded.

**Sole FAIL: N9-G09** — "N8 gate reconciliation complete (no critical underlying prerequisite unresolved)", detail `counts={'PASS': 30, 'BLOCKED': 2, 'NOT_RUN': 2} [HARD GATE — stops real-data execution/publication]`. The failure is inherited from N8's own unresolved gates (power BLOCKED by design; Holm pending), not from any N9 computation. The protocol's critical-gate set (G01–08, G10–12, G15–17, G21–27) is fully passed (`critical_complete: true`), so the mandatory scientific work is complete — but G09 FAIL means the phase is **empirically complete with a proposed decision, not "scientifically complete" per the gate**. The N9.09 human review must confirm or override the decision; nothing is published as settled until then.

### 13. Decision (N9.09 — proposed, awaiting human review)

**Proposed decision: DESIGN_REFINEMENT** (`results/n9/n9-20261209-123000-v1/n9_decision.json`). Candidate approved: **false**. Candidate run ID: **null**. The run stopped after the N9.08/decision report and never auto-ran the candidate.

Rationale (verbatim): *"CRC-only utility exceeds certified utility by 0.3115 (> 0.05 practical effect) and score ordering is better than chance (AUROC 0.874): certification/sample-size bottleneck — mathematical study (N11) and a fresh calibration plan are warranted. No alpha/delta relaxation to win."*

Evidence: `max_crc_final_gap` 0.3114754098360656 (B61 continuous_s: CRC-mode pooled U 0.3443 vs certified final U 0.0328); `best_s_vs_nons_auroc` 0.87375 (DEV continuous_s); `h1_scope_blocked` false; `qs_identical_at_high_thresholds` true. The pre-registered descriptive proposal rule (§8, `propose_decision`) pointed the same way: DESIGN_REFINEMENT when the CRC-final gap exceeds 0.05 and S-vs-nonS AUROC exceeds 0.5. Every decision record carries `human_review_required: True`.

**What DESIGN_REFINEMENT means here, concretely:** the frozen policies are not the problem in the way a scorer failure would be — the scores order S above non-S (AUROC 0.81–0.87) and the ungated oracle retains U 0.86. The loss happens in two steps that are both design choices, not data accidents: (1) the hard verdict gate `1[V=S]` plus the qualifier/persistence formula compress the score into a range where the certified threshold cannot distinguish the populations (q = s at every operating threshold); (2) the k = 0 exact-certification threshold is the calibration maximum, a single-cluster statistic, on 40–54 calibration clusters — one cluster above infeasibility. The refinement to study (N11) is therefore mathematical — a certification construction that does not throw away the score ordering, and a fresh calibration plan with more calibration clusters — not a new scorer, not a looser α/δ\*, and not another pass over the same test data to find a winning configuration. **No α/δ\* relaxation to win:** the loosest sensitivity corner (α = 0.20, δ\* = 0.10) lifts U, but it is exploratory and was not selected.

**Candidate replay: NOT_RUN.** No candidate was approved and no candidate exists. The discussed candidate `r = s·max(a−b, 0)` remains a discussion candidate only; replaying it would require a separate N9.10 amendment lock with an explicit policy choice (`r` or `r_gate = r·1[V=S]`), a separate run ID, and an EXPLORATORY_POST_OUTCOME label. It must never be relabelled certified comparative success.

### 14. Root-cause attribution

**Attribution: both — frozen score/verdict-gate loss AND conservative finite-sample maximum certification.** Not score overlap alone, and not calibration alone:

- **Score overlap is real but not the whole story.** S and non-S distributions overlap (DEV non-S q95 0.7079 > S median 0.6313), and the high non-S tail is dominated by C/X items. But the scores still order S above non-S (AUROC 0.78–0.87 across populations; AP 0.51–0.65). A scorer failure would show AUROC near 0.5; this is not that.
- **The frozen gate discards the ordering.** At every threshold above 0.4 — every threshold the certification ever uses — q and s are identical, so the MRV policy cannot beat the continuous score, and the continuous score cannot beat the simple comparator either (identical accepted sets, symmetric difference 0). The gate `1[V=S]` and the qualifier/persistence compression cost the ranking advantage exactly where it would matter.
- **The certification is the binding constraint.** The CRC step alone cuts fold-0 U from 0.81–1.0 to 0.29–0.30; the k = 0 exact maximum cuts it to 0.095–0.111; folds 1–2 go to 0.0 because the calibration maximum (0.96097) exceeds every test Z. The threshold is set by one cluster (118 in fold 0, 173 in folds 1–2); removing 173 from B61 fold 1 lifts U from 0.0 to 0.4. With 40–54 calibration clusters and δ_fold = 0.05/3, k = 0 is the only feasible choice, and k = 0 means the maximum. The design has one cluster of slack above infeasibility (n = 39 minimum).
- **What this rules out:** the N2-era hypothesis of a stance-scorer failure (already closed by N2a/N2-v3), and a pure data-quality explanation (caches, joins, folds and formulae all verify). What it does not settle: whether a different certification construction, a continuous-score policy, open retrieval, or a genuinely independent evaluation population would change the result — those are separate questions for N11 and later stages.

### 15. Artifact verification

Pushed to GitHub by the V3 run and verified on github.com (repo 91 → 97 commits; HEAD `9c31ae1`):

| Commit | Contents |
|---|---|
| `f0f72a7` | N9 audit manifests (input + folds) |
| `79eb591` | N9 closure (corrected N8 values + gate reconciliation) |
| `636acce` | N9 diagnostics (separation, decomposition, sensitivity, H1 scope) |
| `170aae5` | N9 figures + LaTeX table |
| `bc2e416` | N9 root-cause + refinement — DESIGN_REFINEMENT (proposed) |
| `9c31ae1` | CHECKPOINT.md |

- Manifests (`manifests/n9/n9-20261209-123000-v1/`): `n9_summary.json` (gpu_hours 0.0, run_id `n9-20261209-123000-v1`, created 2026-12-09T12:30:32Z), `n9_quality_gates.json`, `n9_input_manifest.json`, `n9_fold_manifest.json`, `n9_h1_scope.json`, `n9_replay_check.json` (matches true, differences []), `n9_run_state_n9-20261209-123000-v1.json` (packages N9.01–N9.09, N9.11; config fingerprint `1185a05556da494f…`; script SHA-256 `e0aa5853…`; N8 artifact commit `cc27978031c78a2f0b8ce8d76ed12d3f3a859a64`), `n8_gate_closure_n9-20261209-123000-v1.json`.
- Results (`results/n9/n9-20261209-123000-v1/`, 23 files): `n8_fold_results_corrected.csv`, `n8_pooled_results_corrected.csv`, `n8_threshold_counts_addendum.csv`, `n9_cache_validation.csv`, `n9_cluster_margin_summary.csv`, `n9_decision.json` (sha256 `b9b44715…`), `n9_evidence_ledger.csv` (33 rows: 29 gate claims + 4 artifact hashes; gates CSV sha256 `0491599c…`), `n9_extreme_influence.csv`, `n9_feasibility_grid.csv`, `n9_h1_scope_and_pairs.csv`, `n9_policy_overlap.csv`, `n9_qs_equivalence.csv`, `n9_quality_gates.csv`, `n9_quality_gates.json`, `n9_risk_utility_curve.csv`, `n9_score_distribution.csv`, `n9_score_formula_checks.csv`, `n9_score_ranking.csv`, `n9_sensitivity_fold.csv`, `n9_sensitivity_pooled.csv`, `n9_split_audit.csv`, `n9_tail_attribution.csv`, `n9_threshold_decomposition.csv`.
- Figures (all 4 made, none skipped, PDF): `figures/n9/n9-20261209-123000-v1/fig_n9_01_score_tails.pdf` (16,681 B), `fig_n9_02_crc_vs_final.pdf` (15,407 B), `fig_n9_03_feasibility.pdf` (15,333 B), `fig_n9_04_influence.pdf` (13,642 B).
- LaTeX table: `tables/n9/n9-20261209-123000-v1/n9_results.tex` (833 B; pooled U/risk/coverage per design × policy with corrected coverage denominators).
- This report: `docs/N9_FINAL_REPORT.md` (this file; the script-generated template was replaced by this Part L report, populated from the same verified artifacts).
- **Checkpoint:** `CHECKPOINT.md` — Last Updated 2026-12-09 12:30 UTC; Current Stage **"N9 DONE — DECISION RECORDED"**; N9 row DONE with "28/29 gates PASS; decision proposed DESIGN_REFINEMENT". The T69 row-insertion fix worked: the row was inserted by the run itself (unlike N7 V6 and N8 V7, where the row had to be added after the run).
- **Telegram completion notice:** the run called `send_telegram` (push + Telegram enabled in V3). Delivery was **confirmed by the user in chat on 2026-12-09 18:33 +06** ("আমি এই ম্যাসেজ পেয়েছি" — "I received this message"): "MedRisk-Verify N9: DONE (run n9-20261209-123000-v1). Decision proposed: DESIGN_REFINEMENT (awaiting N9.09 review). Gates: 28 PASS / 1 FAIL / 0 BLOCKED / 0 NOT_RUN. CRC-final gap 0.3115; best S-vs-nonS AUROC 0.874."
- **Parent repo unchanged:** Phase 1 repo `yeatasim-cse9/medrisk-verify` was not written to; the reference clone stayed detached at `2e4e8ec` with push DISABLED. N8 historical files are immutable; the N8 correction lives in `docs/N8_ERRATA.md` and the N9 corrected CSVs, not in edited N8 files.

### 16. Final status

- **Empirical completion:** COMPLETE — the integrated `--full` run finished work packages N9.01–N9.09 and N9.11 on Kaggle CPU in 98.6 s, 0 GPU-h, with all artifacts pushed and verified on GitHub. The V1 false refusal was diagnosed, fixed with a functional check and a regression test, and the fix was verified on Kaggle in V2 before `--full` ran.
- **Inference:** LIMITED — H2 is NOT established (point 0.0, p = NA, diagnostic intervals only); H3a joint p-values are nominal/approximate; H1 remains historical and not established; Holm family PENDING; power diagnostic BLOCKED by design. N9-G09 FAIL means the mandatory phase is empirically complete with a proposed decision but not "scientifically complete" per the gate — the N9.09 review must confirm or override the DESIGN_REFINEMENT proposal.
- **Scientific hypothesis support:** H1 NOT established; H2 NOT established; H3a partially supported (HealthFC secondary only). The frozen MRV policy shows no advantage over the simple `a(1-b)` comparator anywhere in this experiment: identical pooled utility, identical fold utility, identical accepted sets, paired difference 0.0. The N5-era finding that continuous `s(E)` beats hard-gated `q(E)` is untouched by this result — N9 shows the two are identical above 0.4, which is where every certified threshold lives.
- **What N9 does and does not settle:** N9 settles why N8 found no utility advantage: the frozen hard gate discards the score ordering at operating thresholds, and the k = 0 exact-certification maximum on 40–54 calibration clusters admits almost nothing — a certification/sample-size bottleneck, with the outcome hanging on single clusters (118, 173). It does not settle whether a different certification construction, a continuous-score policy, open retrieval, or a genuinely independent evaluation population would change that — those are the N11 questions.
- **Next step:** N9.09 human review of the DESIGN_REFINEMENT proposal (confirm or override). Then, if confirmed: the N11 mathematical study and a fresh calibration plan. **Do not start N10 or GPU inference automatically. Do not run the candidate replay without a separate N9.10 amendment lock. Do not run E10 window inference — it is not authorized.**
