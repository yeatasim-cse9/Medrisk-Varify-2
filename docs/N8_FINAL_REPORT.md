# N8 Final Report — Leakage-Aware Three-Fold Pooled Cluster-Level Risk Certification

## Part L — Completion Report

### 1. Execution identification

- **Stage:** N8 — Leakage-Aware Three-Fold Pooled Cluster-Level Risk Certification (module E8)
- **Final run ID:** `n8-20261209-091500-v1` (Kaggle Version 7 of the notebook `medrisk-verify-2-n8-crossfit-certification`)
- **Run date:** 2026-12-09 15:15–15:48 +06 (09:15–09:48 UTC), 30m 49s CPU
- **Frozen Phase 1 source:** repo `yeatasim-cse9/medrisk-verify`, commit `2e4e8ecd32d33333fb8a0577b509a2ab4e760519` ("N6: results/n6_summary.json", 2026-12-08T13:38:16Z). Reference clone detached at that commit, push URL DISABLED.
- **V2 source commit at execution:** `ee4c3c47cdd67eb9298355cd984f8788ba6c1f16` (V5-fix commits: `boot_result` rename, T67/T68 regression tests, selftest CSVs in push lists).
- **Protocol status:** LOCKED. Statistical Analysis Plan LOCKED 2026-12-09 10:28 +06 (user approval), with locked decisions (a)–(h): no formally valid H2 p-value (H2 p = NA); diagnostic intervals only; undefined replicates counted, never excluded; H3a repair approved and executed in N8; Holm p-values only, no adjusted CIs; DEV-only power diagnostic attempted with BLOCKED fallback; A81 retrospective + B61 main amended; licence GRANTED.
- **Config fingerprint:** `6f7f59ed6a13ba85` (full: `6f7f59ed6a13ba85f63ff4f5ec587dc1949aef2a037465ca70da7d108a063c8c`); master seed `20261207`; legacy bootstrap 2,000 reps; diagnostic bootstrap 10,000 reps; α = 0.10; δ\* = 0.05; δ_fold = 0.05/3 unrounded.
- **Compute:** Kaggle CPU only, Accelerator None, Internet ON, private notebook, only the four V2 secrets attached. **GPU hours: 0.0.** No model training, no new inference, no new datasets, no human annotation. Python 3.13.18; NumPy 2.1.3; pandas 2.3.3; SciPy 1.16.3; scikit-learn 1.6.1.
- **Exit codes (final run):** selftest 0, audit 0, freeze 0, execute 0, figures 0, push 0. The run's state manifest records work packages N8.01 and N8.03–N8.12 as done; N8.02 (protocol lock) was completed before the run (2026-12-09 10:28–10:55 +06), not by the script.

### 2. Prerequisites

- **N00-B (G01–G15):** DONE 2026-12-08 22:48 +06, all five verification phases PASS, manifest `manifests/n00b_verification_20261208-164900.json`. V2-only credentials, no Phase 1 fallback, askpass auth, redacted logs, write/readback/release proof.
- **N7 closure:** DONE — the N7 closure manifest `manifests/n7_closure_n8-20261209-091500-v1.json` records QG01 VERIFIED (N00-B overall PASS), QG22 VERIFIED (N7 CSV on GitHub: 80 rows, all passed, matching the 80 pytest tests; the earlier stale local 79-row copy was refreshed — no recording gap remains), QG24 VERIFIED (checkpoint contains N7 DONE; the V6 checkpoint-sync failure is documented and repaired). The N7 final report line count is 156 (protocol §16 says 157 — trailing-newline counting difference, same file). N6 caches remain BLOCKED_SCHEMA_PENDING and are not an E8 dependency.
- **Protocol approval:** user approved the A81 + B61 two-design plan and the N8 protocol 2026-12-09 10:28 +06 (blanket approval for N8 execution steps; does not cover unrelated purchases, external communications, credentials, or destructive actions). Licence GRANTED (author permission + supervisor approval, recorded 2026-12-09; evidence `DATA_LICENSING.md`).
- **Earlier N8 Kaggle versions — failure history, recorded honestly:**
  - V1 (36.5s): pytest collection failed — all 7 N8 test files raised `ModuleNotFoundError: No module named 'tests.n8_helpers'`; `tests/` had no `__init__.py`, so the package import failed on Kaggle (Python 3.13) although it worked locally. Same class as N7's R10. Fix: `tests/__init__.py` added; 3 lock-conformance test fixes found during verification (config test asserts LOCKED; T15 builds its DRAFT case from a copy; closure test asserts 80/80 VERIFIED).
  - V2 (46.6s): 1 failed, 133 passed, 24 skipped. T56 hard-coded the local venv python `/root/workspace/.n7-venv/bin/python`, absent in the Kaggle container. Fix: T56 uses `sys.executable`. The 24 skips are by design (tests needing local Phase 1 caches skip when absent; cache validation is the audit step's job).
  - V3 (86.5s): preflight PASSED — 134 passed / 24 skipped, selftest PASSED, synthetic 7/7, audit clean, folds A81 [27, 27, 27] / B61 [21, 20, 20].
  - V4 (96.6s): preflight PASSED — 136 passed / 25 skipped, audit all 3 caches verified including e3 (1,859 rows), folds unchanged.
  - V5 (73.9s): `--full` failed at the very start of `run_execute` with `UnboundLocalError` — `boot` is the `utils.bootstrap` module, but `run_execute` rebound the local name `boot` to the bootstrap result dict. No test ever called `run_execute`, so it was never caught locally. Also the audit/freeze push attempts failed on unstaged changes (non-fatal in V5, but the final push would fail the same way): the selftest CSVs rewritten by `run_full` were in neither the audit nor the final push list. Fixes: local renamed to `boot_result`; selftest CSVs added to the audit and final push lists; regression test T67 calls `run_execute` end-to-end on fully synthetic frames and was proven to raise the exact V5 error against a temp copy with the old code.
  - V6: preflight PASSED on the fixed code — 138 passed / 25 skipped, selftest PASSED, synthetic 7/7, audit all 3 caches verified, folds unchanged.
  - V7 (30m 49s): full integrated `--full` run — SUCCEEDED. This report.
  - **Log-display lesson (V5):** Kaggle's Logs tab kept showing the V4 log for ~54 minutes, so V5 looked still-running long after it had failed at 13:15. V7 was confirmed from the Notebook tab and the reloaded Logs tab agreeing — do not trust a single tab.

### 3. Cache and dataset validation (N8.03–N8.04)

All three caches acquired from public GitHub releases and hash-verified against the N7-verified SHA-256 values (`manifests/n8/n8-20261209-091500-v1/n8_input_manifest.json`):

| Cache (release) | Rows | Size (B) | SHA-256 | Status |
|---|---:|---:|---|---|
| `hc_item_profiles.parquet` (n2-profile-cache) | 1,106 | 53,995 | `e61efb9ecbdd9e371fb58cece8c35417f3880dc16e19e5347fe3f0e7451e532f` | verified |
| `e1_mei_scores.parquet` (n3-baselines-cache) | 1,106 | 43,891 | `4f1b096a4ec1ebe763246acdb1dfd2243472b09147f00a616e499c606a857494` | verified |
| `e3_native_scores.parquet` (n3-baselines-cache, H3a repair only) | 1,859 | 228,050 | `2eb70fe785dde9c0e1b2f7b3fdcb4bbd1941f8afc4575403f4678ca2f7cae4dd` | verified |

- Cross-cache join: **1,106/1,106** (0 left-only, 0 right-only); metadata mismatches 0 (cluster, split, condition, group, polarity suffix); score diffs 0.0 (tolerance 5e-7); `q_simple = a*(1-b)` within 1e-6 (max abs diff 9.49e-07). Join OK.
- Canonical counts: **81 clusters / 810 items** — DEV 20/200 (S 40), CAL 36/360 (S 72), TEST 25/250 (S 50). X2 (134) and DUP (162) items excluded from Z and U.
- Split verification: **PASS** — split-manifest seeds 20261207, question counts 20/36/25, all pairwise question overlaps 0 (`manifests/n8/n8-20261209-091500-v1/n8_split_verification.json`).
- Leakage audit: cluster-ID overlap across splits PASS (0). Source-ID overlap and semantic duplication are **NOT_VERIFIABLE_FROM_CACHE** — the item-profile cache carries no source-level provenance, and zero cluster-ID intersection does not prove absence of semantic duplication, source leakage, or pretraining contamination. This limitation is recorded, not passed.
- Item-level caches were NOT uploaded to public GitHub/Releases or public Kaggle outputs; redistribution/use permissions were reviewed (N8-G04 PASS, licence GRANTED).

### 4. Fold registries (N8.05)

Deterministic fold assignment (cluster IDs sorted by exact UTF-8 bytes; `np.random.default_rng(20261207).permutation`; `np.array_split(ix, 3)`; same seed independently for both designs; no seed search). Registries are private; only aggregate counts and hashes are public.

| Design | n | Test folds | Calibration folds | Registry hash | DEV |
|---|---:|---|---:|---|---:|
| A81_RETROSPECTIVE | 81 | [27, 27, 27] | [54, 54, 54] | `fc929f2722d16c52…` | 20 |
| B61_DEV_DISJOINT_AMENDED | 61 | [21, 20, 20] | [40, 41, 41] | `959c3abe5d57cd3a…` | 0 |

Each cluster is held out once and calibrated twice; no cluster is in its own test fold's calibration set; B61 DEV intersection is zero in both roles. The execute stage re-verified the private registries against the public fold manifest before use (a tampered registry fails there).

### 5. Pooled crossfit results (N8.06–N8.07)

Frozen policies: MRV `q` vs simple `q_simple = a(1-b)`. Strict release (`score > λ_final`); ties rejected. Risk budget α = 0.10, per-fold δ_fold = 0.05/3, simultaneous budget 0.10 across the six policy-fold events within one design. All numbers are aggregates (`results/n8/n8-20261209-091500-v1/n8_pooled_results.csv`).

| Design | Policy | Mean U | Risk | Coverage | S accepted | non-S accepted | Total accepted / items |
|---|---|---:|---:|---:|---:|---:|---:|
| A81 | MRV | 0.037037 | 0.012346 | 0.037037 | 6 / 162 | 6 / 648 | 12 / 810 |
| A81 | simple | 0.037037 | 0.012346 | 0.037037 | 6 / 162 | 6 / 648 | 12 / 810 |
| B61 | MRV | 0.032787 | 0.016393 | 0.032787 | 4 / 122 | 6 / 488 | 10 / 610 |
| B61 | simple | 0.032787 | 0.016393 | 0.032787 | 4 / 122 | 6 / 488 | 10 / 610 |

Full precision: A81 mean U `0.037037037037037035`, risk `0.012345679012345678`; B61 mean U `0.03278688524590164`, risk `0.01639344262295082`. Item false acceptance: A81 0.009259, B61 0.012295; accepted-set unsupported fraction: A81 0.5, B61 0.6.

**The two policies are identical on every pooled number in both designs.** Paired difference (MRV - simple) is **0.0** in both designs (A81: 81 paired clusters, fold diffs [0.0, 0.0, 0.0]; B61: 61 paired clusters, fold diffs [0.0, 0.0, 0.0]). Positive-retention clusters: A81 3 per policy; B61 2 per policy. Fold mean U: A81 [0.111111, 0.0, 0.0]; B61 [0.095238, 0.0, 0.0]. All retained utility comes from fold 0 alone in both designs; folds 1–2 retain nothing under either policy. Polarity diagnostics are symmetric (yes/no retention equal within every fold).

Fold detail (`n8_fold_results.csv`; λ values are per-policy frozen maxima):

| Design | Fold | Policy | n_cal / n_test | k | BinomCDF(k) | λ_crc | λ_cert | λ_final | Mean U |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| A81 | 0 | MRV | 54 / 27 | 0 | 0.00338139 | 0.704363 | 0.821432 | **0.821432** | 0.111111 |
| A81 | 0 | simple | 54 / 27 | 0 | 0.00338139 | 0.719785 | 0.860765 | 0.860765 | 0.111111 |
| A81 | 1 | MRV | 54 / 27 | 0 | 0.00338139 | 0.682557 | 0.960970 | 0.960970 | 0.0 |
| A81 | 2 | MRV | 54 / 27 | 0 | 0.00338139 | 0.704363 | 0.960970 | 0.960970 | 0.0 |
| B61 | 0 | MRV | 40 / 21 | 0 | 0.01478088 | 0.704363 | 0.821432 | **0.821432** | 0.095238 |
| B61 | 0 | simple | 40 / 21 | 0 | 0.01478088 | 0.721653 | 0.821432 | 0.821432 | 0.095238 |
| B61 | 1 | MRV | 41 / 20 | 0 | 0.01330279 | 0.704363 | 0.960970 | 0.960970 | 0.0 |
| B61 | 2 | MRV | 41 / 20 | 0 | 0.01330279 | 0.643975 | 0.960970 | 0.960970 | 0.0 |

k = 0 in every fold (feasible at δ_fold = 0.05/3 for all calibration sizes 40–54, as the protocol's binomial table requires n ≥ 39). λ_final equals the calibration maximum in every fold, as expected for k = 0. Thresholds are feasible (below 1) in every fold, but with observed utility 0.0 in folds 1–2 the certification there is `FEASIBLE_THRESHOLD_ZERO_OBSERVED_UTILITY` — a feasible threshold with no observed utility is not useful certification. No fold shows a nontrivial certified policy with positive retained utility for either policy: the only positive U (fold 0 in both designs) is identical for MRV and simple, so there is no MRV advantage to certify.

### 6. Joint-fold bootstrap diagnostic — H2 (N8.08)

Joint-fold stratified bootstrap, 10,000 reps, one shared draw per replicate across folds, policies and roles; thresholds recomputed per replicate; occurrence-weighted aggregation. Named RNG streams `SeedSequence(20261207, n8_<design>)`. **Intervals are empirical bootstrap diagnostics only (locked decision (b)) — not validated confidence intervals for the nonregular max-threshold functional.**

| Design | Point (MRV - simple) | Diagnostic interval | First-2000 CI | p_centered_provisional | Zero-diff fraction | SE | Valid / undefined |
|---|---:|---|---|---:|---:|---:|---:|
| A81 | 0.0 | [0.0, 0.148148] | [0.0, 0.148148] | 0.547 | 0.547 | 0.0427 | 10,000 / 0 |
| B61 | 0.0 | [0.0, 0.131148] | [0.0, 0.131148] | 0.7324 | 0.7324 | 0.0395 | 10,000 / 0 |

Full precision: A81 CI high `0.14814814814814814`; B61 CI high `0.13114754098360656`. Both diagnostics status `valid`, degenerate `False`, 10,000 valid / 0 undefined replicates — no undefined required replicate occurred, so the count-never-exclude rule (locked decision (c)) was not triggered. The first-2,000 CIs are identical to the full 10,000-rep CIs, so there is no legacy-vs-diagnostic Monte Carlo discrepancy to report.

**H2 is NOT established.** Point estimate 0.0 in both designs; the diagnostic intervals start at 0.0 and the provisional one-sided p-values (0.547 A81, 0.7324 B61) are diagnostics only — per locked decision (a) there is **no formally valid H2 p-value: H2 p = NA**. The original H2 criterion (gain ≥ 0.05, CI excluding zero in the positive direction, nontrivial certification in every fold) is not met on any leg: the gain is 0.0, the intervals include 0.0, and no fold certifies a positive MRV advantage. B61 is the main amended design — it is **not** the exact original H2 and cannot be relabelled preregistered confirmatory H2. A81 is a retrospective reconstruction with selection overlap (DEV clusters used to select the scorer, MRV parameters and comparator); it cannot support unconditional certification or fresh confirmation. Even strong empirical results would only have been `RETROSPECTIVE_SUPPORT` or `AMENDED_DESIGN_EMPIRICAL_SUPPORT` — and the empirical results are not strong. The fixed-split H2 p = 1.0 from N7 was never substituted.

### 7. H3a repair (N8, locked decision (d))

Executed in N8 from the N7-verified e3 cache (10,000 reps, margin -0.02, named stream `h3a_noninferiority`), recomputing both legs with paired calibration/test resampling. Retention one-sided p = fraction of paired bootstrap replicates ≤ 0 — never the two-sided p halved. Joint p = max of the valid component p-values (intersection-union, never min). Status REPAIRED (`results/n8/n8-20261209-091500-v1/n8_h3a_repair.csv`).

| Dataset | F1 diff [95% CI] | NI p | NI decision | Retention diff [95% CI] | Retention 2-sided p | Retention 1-sided p | Retention leg | Joint p | Supported |
|---|---:|---:|---|---|---:|---:|---|---:|---:|
| SciFact (primary) | 0.113803 [0.038736, 0.189390] | 0.0002 | NON_INFERIOR | 0.054281 [-0.129904, 0.216350] | 0.5284 | 0.2977 | FAIL | 0.2977 | **NO** |
| HealthFC (secondary) | 0.100153 [0.028920, 0.171445] | 0.0005 | NON_INFERIOR | 0.191176 [0.042254, 0.380952] | 0.0339 | 0.0105 | PASS | 0.0105 | **YES** |

Retention U: SciFact MRV 0.436544 vs DeBERTa 0.382263; HealthFC MRV 0.735294 vs DeBERTa 0.544118. SciFact clusters 173, HealthFC 224.

**H3a SciFact primary is NOT supported.** Non-inferiority holds (NI p 0.0002), but the retention leg fails (one-sided p 0.2977; CI lower limit -0.129904 < 0), so the combined criterion is not met — the joint p 0.2977 is the intersection-union p-value, not the NI component alone. HealthFC as extended secondary meets both legs (joint p 0.0105, supported YES). H3a remains only partially supported, exactly as in N7.

**Monte Carlo caveat, recorded honestly:** the repair does not reproduce N7's Monte Carlo components bit-for-bit. HealthFC NI is 0.0005 vs N7's 0.0006 (one replicate) and SciFact retention two-sided p is 0.5284 vs N7's 0.5386 (CI within ~0.001). This is ordinary stream sensitivity — the exact N7 stream state is not recoverable from the published artifacts — and the repair's own stream is fully documented and deterministic. All point estimates, U values, legs and support conclusions match N7 exactly.

### 8. H1 (historical, N7 canonical)

H1 remains the N7 canonical result, carried forward as history — not re-estimated in N8: MRV - DeBERTa binary Macro-F1 **+0.0441282408**, 95% CI **[-0.0630419562, 0.1498663082]**, p 0.4129, **NOT_ESTABLISHED**. X2 scope unresolved; the proposal assigns X2 a role, so the canonical-only p is not automatically proposal-aligned. The four-state H1 (-0.0039, p 0.9342) is likewise historical.

### 9. Holm / multiplicity

Primary Holm family: **H1, H2, H3a** (H3b outside). Components: H3a p 0.2977 VALID; H1 MISSING (historical p 0.4129 is not a valid primary-family input under the locked rules); H2 MISSING (p = NA, locked decision (a)). Family status **PENDING_N8 / PRIMARY_HOLM_PENDING_VALID_INPUTS**; adjusted p-values NA; eligible for joint adjustment: false. Holm p-values only, no adjusted CIs (locked decision (e)) — the conservative p = 1 placeholder sensitivity was not used. No final family-wide conclusion is declared, and fixed-split H2 was not substituted. Ordinary 95% marginal CIs are not multiplicity-adjusted intervals.

### 10. Power diagnostics (locked decision (f))

DEV-only power simulation: **BLOCKED_POWER_DESIGN for both designs** (`n8_power_diagnostics.csv`). The original DEV power diagnostic was not reproduced in N8; no invented power estimate, and no power estimate from observed N8 test results. H2's 5-point target was never modified after seeing power.

### 11. Automated tests (N8.11)

- **Unit/regression suite in the V7 run: 138 passed, 0 failed, 25 skipped** (163 total; pytest in the run itself). The 25 skips are by design: T64 (H3a repair on the local e3 cache, ~16 min locally) plus the 24 tests needing local Phase 1 caches skip when absent on Kaggle. Locally the full suite is **163 passed, 0 failed, 0 skipped**.
- **Synthetic checks §6.3: 7/7 PASS** (SYN-IDENTICAL-POLICIES, SYN-TIED-SCORES, SYN-HIGH-NONS-MAXIMA, SYN-KNOWN-TOY, SYN-UNEQUAL-WEIGHTING, SYN-CALIBRATION-BOUND — uniform-Z failure rate 1/200 = 0.0050 vs bound 0.0167 — SYN-BOOTSTRAP-COVERAGE — null coverage 50/50 = 1.00, descriptive only).
- The suite caught and fixed real bugs during N8: the `tests/__init__.py` import failure (V1), the T56 hard-coded venv path (V2), the `boot` shadowing in `run_execute` (V5, pinned by new regression test T67, which calls `run_execute` end-to-end on fully synthetic frames and was proven to raise the exact V5 error against pre-fix code), the selftest-CSV push-list gap (V5, pinned by T68), the stale QG22 "79 rows" claim, and the H3a repair's missing implementation (found at V3 preflight, fixed before `--full`).
- No test-set tuning or retrospective model selection: frozen config enforced, `allow_test_tuning` false.

### 12. Quality gates (N8-G01–G34)

**8 PASS, 0 FAIL, 0 BLOCKED, 26 NOT_RUN** (`manifests/n8/n8-20261209-091500-v1/n8_quality_gates.json`). Hard gates clear: true; no hard-gate failures.

PASS gates: **N8-G04** (licence GRANTED), **N8-G05** (protocol LOCKED), **N8-G06** (input hashes verified against N7), **N8-G07** (schema + join validation), **N8-G13** (fold registry hash locked), **N8-G27** (pytest suite + synthetic checks), **N8-G30** (aggregate-only public artifacts), **N8-G33** (CPU-only, GPU budget 0 h).

NOT_RUN (26 gates, including G01, G02, G03, G08–G12, G14–G26, G28, G29, G31, G32, G34): these gates have no evidence recorded in this run — the run's gate writer only evidences gates with in-run evidence, and the rest are recorded as NOT_RUN rather than passed by default. That is a reporting limitation of this run, not a pass: the underlying facts for several of them were verified independently (e.g. canonical 81/810 counts in the audit, B61 DEV exclusion in the fold registry, fold hashes, bootstrap sharing in the manifest), but they are NOT claimed as gate passes here. No gate was hidden or reclassified to pass. A negative research result (H2 not established, H3a SciFact not supported, Holm pending) is not a software failure.

### 13. Artifact verification

Pushed to GitHub by the V7 run and verified on github.com (37 files in `manifests/n8/n8-20261209-091500-v1/n8_artifact_manifest.json`):

- Audit push (commit `6762dbf`, 2026-12-09T09:16:31Z): audit manifests + N7 closure. Fold push (commit `c0577ed`, 09:16:34Z): fold manifest + fold audit. These intermediate pushes succeeded in V7 — the V5 push-list fix worked.
- Final push (commit `cc27978`, 09:45:55Z): results, figures, tables, gates — 11 manifests, 16 result CSVs, 6 figures, 1 LaTeX table, plus the N7 closure manifest.
- Manifests: `n8_summary.json` (gpu_hours 0.0, run_id `n8-20261209-091500-v1`), `n8_quality_gates.json`, `n8_input_manifest.json`, `n8_fold_manifest.json`, `n8_split_verification.json`, `n8_run_state_n8-20261209-091500-v1.json` (work packages N8.01, N8.03–N8.12; config fingerprint `6f7f59ed6a13ba85…`; script SHA-256 `ea4e00a5e50323483c45160b2d1ae31264acf5612407849f6b5ed7c66c2502bf`), `n8_bootstrap_manifest.json`, `n8_environment_manifest.json`, `n8_holm_status.json`, `n8_inference_status.json`, `n8_source_manifest.json`, `n8_artifact_manifest.json`.
- Results: `n8_fold_results.csv`, `n8_pooled_results.csv`, `n8_paired_effects.csv`, `n8_polarity_diagnostics.csv`, `n8_bootstrap_diagnostics.csv`, `n8_cert_feasibility.csv`, `n8_hypothesis_status.csv`, `n8_h3a_repair.csv`, `n8_power_diagnostics.csv`, `n8_quality_gates.csv`, `n8_evidence_ledger.csv`, `n8_cache_validation.csv`, `n8_split_audit.csv`, `n8_leakage_audit.csv`, `n8_fold_audit.csv`, `n8_feasibility_A81_RETROSPECTIVE.csv`, `n8_feasibility_B61_DEV_DISJOINT_AMENDED.csv`, `n8_selection_lineage.csv`.
- Figures (all 6 made, none skipped, PDF): `fig_n8_01_fold_retention_risk.pdf`, `fig_n8_02_thresholds.pdf`, `fig_n8_03_pooled_effects.pdf`, `fig_n8_04_calibration_feasibility.pdf`, `fig_n8_05_bootstrap_degeneracy.pdf`, `fig_n8_06_selection_lineage.pdf`.
- LaTeX table: `tables/n8/n8-20261209-091500-v1/n8_results.tex` (pooled U/risk/coverage per design × policy; header states thresholds are frozen per-fold maxima and intervals are empirical bootstrap diagnostics, not validated CIs).
- This report: `docs/N8_FINAL_REPORT.md` (this file; the script-generated template was replaced by this Part L report, populated from the same verified artifacts).

**Checkpoint sync — deviation found and fixed after V7:** the V7 run pushed CHECKPOINT.md (commit `425630f`, 09:45:58Z) and its header said N8 DONE, but the run's `update_checkpoint` found no table row for step "N8" and appended only a log line — the same class of failure as N7 V6, where `update_checkpoint` had no N7 row. The N8 table row was added locally after the run (V7 30m49s CPU, 0 GPU-h; selftest 138 passed / 25 skipped; A81 U 0.037, B61 0.033, paired diff 0.0; H3a SciFact joint p 0.2977 NO, HealthFC 0.0105 YES; Holm PENDING_N8; gates 8 PASS / 0 FAIL / 26 NOT_RUN; 6/6 figures). The code fix was also applied after V7 and ships with this upload: `update_checkpoint` now inserts a table row for a known step that has none (pinned by regression test T69), so N9+ runs cannot repeat the V6/V7 pattern; the fixed CHECKPOINT.md is uploaded together with this report.

**Telegram completion notice:** the run called `send_telegram` (push + Telegram enabled in V7); delivery confirmation was not independently verified from the available evidence. The run itself completed and pushed successfully; only the notification is unconfirmed.

### 14. Final status

- **Empirical completion:** COMPLETE — the integrated `--full` run finished all work packages N8.01–N8.12 on Kaggle CPU in 30m 49s, 0 GPU-h, with all artifacts pushed and verified on GitHub.
- **Inference:** LIMITED — H2 is NOT established (point 0.0, p = NA, diagnostic intervals only); H3a SciFact primary is NOT supported (joint p 0.2977); H3a HealthFC secondary is supported (joint p 0.0105); H1 remains historical and not established; Holm family PENDING (H1/H2 missing); power diagnostic BLOCKED by design. No unconditional certification claim is made from either design, and B61 is not presented as preregistered confirmatory H2.
- **Scientific hypothesis support:** H1 NOT established; H2 NOT established; H3a partially supported (HealthFC only). The frozen MRV policy shows no advantage over the simple `a(1-b)` comparator anywhere in this experiment: identical pooled utility, identical fold utility, paired difference 0.0, and bootstrap zero-difference fractions 0.547 (A81) and 0.7324 (B61). The N5-era finding that continuous `s(E)` beats hard-gated `q(E)` is untouched by this result — N8 certifies the frozen hard-gated policies only.
- **What N8 does and does not settle:** N8 settles that, under the frozen policies and the registered three-fold designs, no MRV advantage is detectable and no nontrivial certified policy exists. It does not settle whether a different policy, a continuous score, open retrieval, or a genuinely independent evaluation population would change that — those are separate questions for later stages.
- **Next step:** draft the final Results & Discussion in LaTeX from these verified numbers. **N9 requires independent review after N8 — do not start N9 until this evidence has been reviewed.**
