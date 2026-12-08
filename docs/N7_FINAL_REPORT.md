# N7 Final Report — Independent Reproducibility Audit and Statistical Correction

## Part L — Completion Report

### 1. Execution identification

- **Stage:** N7 — Independent Reproducibility Audit and Statistical Correction (modules E6 reproduction, E7 corrected statistics)
- **Final run ID:** `n7-20261208-190717-f6b933` (Kaggle Version 6 of the notebook `medrisk-verify-2-n7-reproducibility-stats`)
- **Run date (UTC):** 2026-12-08T19:51:53Z; committed 01:06 +06 on 2026-12-09, finished 01:52 +06 (45m 22s)
- **Frozen Phase 1 source:** repo `yeatasim-cse9/medrisk-verify`, commit `2e4e8ecd32d33333fb8a0577b509a2ab4e760519` ("N6: results/n6_summary.json", 2026-12-08T13:38:16Z). Reference clone detached at that commit, push URL DISABLED.
- **V2 source commit at execution:** the N7 code as of GitHub commit `fd29600` (figures `import csv` fix), with all prior lock/legacy/figure fixes.
- **Protocol status:** LOCKED. Statistical Analysis Plan LOCKED 2026-12-08 23:05 +06 (percentile 95% CIs; centered (Hall) bootstrap p-values; H3a retention leg: paired retention-difference 95% CI lower limit ≥ 0).
- **Config fingerprint:** `cbba16776048451383c02e9405e30be1fd3a6abe455e7c62012fe46b30e8e06b`; master seed `20261207`; legacy bootstrap 2,000 reps; corrected bootstrap 10,000 reps.
- **Compute:** Kaggle CPU only, Accelerator None, Internet ON, private notebook, only the four V2 secrets attached. **GPU hours: 0.0.** No model training, no new inference, no new datasets, no human annotation.
- **Exit codes (final run):** audit 0, legacy 0, corrected 0. Legacy exit 0 means no unclassified mismatches and no unavailable metrics — it does NOT mean all metrics matched (see §5).

### 2. Prerequisites

- **N00-B (G01–G15):** DONE 2026-12-08 22:48 +06, all five verification phases PASS, manifest `manifests/n00b_verification_20261208-164900.json`. V2-only credentials, no Phase 1 fallback, askpass auth, redacted logs, write/readback/release proof.
- **Protocol approval:** user approved and locked the N7 protocol 2026-12-08 23:05 +06 (blanket approval for N7 execution steps; does not cover unrelated purchases, external communications, credentials, or destructive actions).
- **Earlier N7 Kaggle versions:** V1 (51.1s, selftest 69/2, audit 2 PASS / 3 FAIL / 2 BLOCKED — validator false positives), V2 (47.5s, selftest 75/1, audit 5 PASS, split-audit case bug), V3 (54.1s, selftest 77/0, audit clean), V4 (48.6s, selftest 79/0, legacy 40/2), V5 (37m35s, corrected stats), V6 (45m22s, full integrated run). Each version's defects were diagnosed against the real files, fixed locally, verified, and re-run; nothing was forced to match.

### 3. Cache and dataset validation (N7.02–N7.03)

Source manifest: **22/22 reference files verified** (CHECKPOINT, proposal TeX/changelog, N0/N1/N2/N2a manifests, split ID manifests, N6 retrieval manifest, E1/E2/E3/E4/E5/N3/N4/N5/N6 result files) with SHA-256 in `manifests/n7_source_manifest.json`.

| Cache (release) | Rows | Status |
|---|---:|---|
| `hc_item_profiles.parquet` (n2-profile-cache) | 1,106 | PASS |
| `hc_window_scores.parquet` (n2-profile-cache) | 28,626 | PASS |
| `e1_mei_scores.parquet` (n3-baselines-cache) | 1,106 | PASS |
| `e3_native_scores.parquet` (n3-baselines-cache) | 1,859 | PASS |
| `e4_medhallu_scores.parquet` (n4-medhallu-cache) | 2,000 | PASS |
| `m1_7b_scores.parquet` (n6-stress-cache) | 250 | BLOCKED_SCHEMA_PENDING |
| `n6_scores.parquet` (n6-stress-cache) | 400 | BLOCKED_SCHEMA_PENDING |

- Expected counts all verified: 81 question-clusters, 920 source records, 810 canonical MEI items, 134 X2 items, 162 duplicate controls, 1,106 item profiles, 28,626 window scores, 1,109 SciFact items, 750 HealthFC items, 1,000 MedHallu pairs / 2,000 answers.
- Two validator false positives were found and fixed during N7 (not hidden): `gold_brier_y` nulls are exactly the 296 diagnostic rows (X2 134 + DUP 162) by design; `q_joint` is non-null only on the 200 DEV canonical items by design; the 2,529 duplicate window keys are exact-duplicate DUP rows with identical scores (a documented Phase 1 quirk, not corruption).
- The two N6 caches remain **BLOCKED_SCHEMA_PENDING**: their schemas were never established from the N6 implementation/manifest, so they were read but not ingested and no N6 reproduction is claimed. This is a limitation, not a pass.
- Item-level caches were NOT uploaded to public GitHub/Releases or public Kaggle outputs; redistribution/use permissions were reviewed (QG04 PASS).

### 4. Split integrity and leakage (N7.04)

Split audit: **all 13 checks PASS** — manifest question counts 20/36/25, cluster counts 20/36/25, all pairwise cluster overlaps 0, 10 canonical items per cluster (5 yes / 5 no), one S + one C + two X + one I0 per answer, 2 supported items per cluster, one split per cluster. SciFact components 142/257/173 and HealthFC items 188/338/224 match the expected splits.

Leakage audit: cluster-ID overlap across splits PASS (0). Source-ID overlap and semantic duplication are **NOT_VERIFIABLE_FROM_CACHE** — the caches do not carry the provenance needed to check them, and zero cluster-ID intersection does not prove absence of semantic duplication, source leakage, or pretraining contamination. This limitation is recorded, not passed.

### 5. Reproduction (E6, N7.05–N7.06)

**42 compared metrics: 40 match, 2 mismatch, 0 unavailable.**

| Experiment | Compared | Match | Mismatch |
|---|---:|---:|---:|
| E1 (MEI) | 14 | 12 | 2 |
| E2 (certification) | 8 | 8 | 0 |
| E3 (native) | 6 | 6 | 0 |
| E4 (MedHallu) | 9 | 9 | 0 |
| E5 (ablation) | 5 | 5 | 0 |

Reproduced exactly (TEST unless noted): MRV Macro-F1 0.574645, four-state 0.503079, paired objective 0.200995; DeBERTa 0.530516 / 0.506970 / 0.368500; joint verdict F1s (prior 0.333333 / 0.363438; raw 0.333333 / 0.187848); simple 0.278045; hard-gate 0.480418; E2/E3/E4/E5 all matched.

**The 2 mismatches — a genuine Phase 1 discrepancy, recorded as a finding:**
- E1 paired objective, TEST, `joint_prior`: original 0.641031 vs reproduced 0.610701 (diff 0.030330).
- E1 paired objective, TEST, `joint_raw`: original 0.608653 vs reproduced 0.599999 (diff 0.008654).

Investigation (recorded in `results/n7_discrepancy_ledger.csv`, action `report_as_finding`): no split (DEV/CAL/TEST/ALL), bootstrap mode (legacy/both-orders), item order, or X-order rule (last/first/max/min) reproduces the summary values from the released cache, and the joint score-based S–X rejection also differs (0.56/0.60 vs 0.48/0.48) while every other system reproduces exactly, including the joint verdict F1s. The summary's joint objectives therefore do not follow from the released cache — most likely computed from joint scores later superseded by the N3 resume. Root cause is not established; N3 resume is a possible provenance path, not a proven cause. The paired-objective machinery itself is exonerated (MRV/DeBERTa/simple/hard-gate match exactly). Do not force-match this.

Two reproduction-code bugs were found and fixed during N7 (both in the audit code, not in Phase 1): (1) the caches store split/dataset labels lowercase (`dev`/`cal`/`test`, `scifact`/`healthfc`) while the code compared uppercase — silently producing empty rows; fixed by normalising at the load boundary. (2) The E1 verdict F1s used the wrong item set — the original N3 definitions exclude I0 from binary X-vs-(S/C) and exclude X2/duplicates from both F1s, and verdict X-rejection means verdict ≠ S; fixed, and E1 `n_items` now reports canonical counts (TEST 250, not 342). Regression tests R12–R13 cover both.

### 6. Corrected H1 (N7.07, N7.10)

Paired cluster bootstrap, 10,000 reps, 25 TEST clusters, percentile 95% CI, centered (Hall) p-value:

| Endpoint | MRV | DeBERTa | Diff | 95% CI | p_corrected |
|---|---:|---:|---:|---|---:|
| Binary Macro-F1 | 0.5746 | 0.5305 | **+0.0441** | [−0.063, 0.150] | 0.4129 |
| Four-state Macro-F1 | 0.5031 | 0.5070 | −0.0039 | [−0.096, 0.087] | 0.9342 |

**H1 is NOT established.** The pre-registered criterion (gain ≥ 3 points AND CI excluding zero) is not met: the binary CI includes zero and p = 0.4129. Legacy uncentered p (0.406) is reported alongside as a historical record only. 10,000/10,000 bootstrap reps valid.

### 7. Corrected fixed-split H2 (N7.08)

Nested bootstrap (calibration and test clusters resampled once per replicate, shared between policies), 10,000 reps:

| Design | Mode | Diff (MRV − simple) | 95% CI |
|---|---|---:|---|
| Guide per-group | corrected paired | 0.0 | [0.0, 0.0] |
| Guide per-group | legacy unpaired | 0.0 | [−0.08, 0.08] |
| Proposal pooled | corrected paired | 0.0 | [0.0, 0.0] |
| Proposal pooled | legacy unpaired | 0.0 | [−0.08, 0.08] |

Both policies retain 0 on HealthContradict test under every design, so the paired difference is degenerate 0.0. This is a **diagnostic reanalysis only — NOT the primary endpoint**. **PRIMARY_H2_STATUS = NOT_RUN**: the cross-fitted primary H2 runs in N8. Fixed-split H2 must never be substituted for it. The corrected paired interval [0.0, 0.0] replaces the legacy unpaired interval [−0.08, 0.08] as the honest statement of the fixed-split result (the unpaired resampling defect is what N7 corrected).

### 8. Corrected E5 (N7.09)

TEST paired-objective differences vs frozen MRV (both-orders mode, paired cluster bootstrap, 10,000 reps; negative = variant worse):

| Variant | Diff | 95% CI |
|---|---|---:|
| no_qualifier | −0.0307 | [−0.0670, −0.0004] |
| no_persistence | −0.0796 | [−0.1151, −0.0462] |
| hard_gate | −0.2794 | [−0.4005, −0.1625] |
| continuous | +0.0177 | [−0.0009, 0.0418] |

Removing the qualifier, the persistence term, or the soft profile (hard gate) all worsen the paired objective; the continuous variant is statistically indistinguishable from frozen (CI includes zero). The no-k ablation remains structurally inactive under η = 0 and is not interpreted. Cluster sufficient statistics preserve bootstrap multiplicity; both X orders are handled explicitly.

### 9. H3a (N7.10)

Non-inferiority margin −0.02 at the null boundary + retention leg (paired retention-difference 95% CI lower limit ≥ 0), 10,000 reps:

| Dataset | Macro-F1 diff | 95% CI | NI p | NI decision | Retention diff [95% CI] | Retention leg | Supported |
|---|---:|---|---:|---|---|---|---:|---:|
| SciFact | 0.1138 | [0.0387, 0.1894] | 0.0002 | NON_INFERIOR | 0.054 [−0.129, 0.217] | FAIL | **NO** |
| HealthFC | 0.1002 | [0.0282, 0.1709] | 0.0006 | NON_INFERIOR | 0.191 [0.042, 0.381] | PASS | **YES** |

**H3a is only PARTIALLY supported.** Non-inferiority holds on both datasets, but the retention leg fails on SciFact (its CI lower limit is below 0), so the combined criterion is met only on HealthFC. Status: REANALYSED_OR_PARTIALLY_BLOCKED. No combined p-value is fabricated across the two legs.

### 10. Multiplicity

Primary Holm family: **H1, H2, H3a — PENDING_N8**. H1 p_corrected 0.4129; H3a p_corrected 0.0002 (the smaller of the two dataset NI p-values, as recorded); H2 primary is NOT_RUN, so no final family-wide conclusion is declared and fixed-split H2 is not substituted. The Holm function itself is validated (synthetic checks S1–S6 PASS, including the Holm example test). Ordinary 95% marginal CIs are not multiplicity-adjusted intervals. Monte Carlo p-values are never reported as literally zero.

### 11. Automated tests (N7.11)

- **Unit/regression suite: 80 passed, 0 failed, 0 skipped** (pytest, in the V6 run itself: "80 passed in 12.30s"). Covers T01–T60, synthetic checks S1–S6 (all PASS), and regressions R1–R14 (R1/R2 pinned-source defect presence; R5/R6 locked-procedure labels and H3a retention-leg call path; R7–R11 cache-validation rules; R12/R13 lowercase-label reproduction; R14 legacy exit code for documented findings).
- The suite caught and fixed real bugs during N7: `validate_join` inner-merge hiding unmatched rows; `average_precision` tie handling vs sklearn; the lowercase-label and verdict-F1 definition bugs (§5); the missing `csv` import in the figure writer (figures 2–6 silently skipped — caught by a local smoke test before V6).
- No test-set tuning or retrospective model selection: frozen config enforced, `allow_test_tuning` false.

### 12. Quality gates (QG01–QG25)

**22 PASS, 0 FAIL, 3 NOT_RUN** (`manifests/n7_quality_gates.json`).

- NOT_RUN: **QG01** (N00-B prerequisite — the gate record defers to CHECKPOINT.md; N00-B is in fact DONE and verified, see §2, but the gate itself was not re-evidenced in the run); **QG22** (software tests — the selftest ran in the same V6 session, 80/80 passed, and `results/n7_unit_tests.csv` was pushed, but `run_full` does not wire the selftest result into the gate); **QG24** (GitHub backup/readback/checkpoint sync — the push succeeded and was verified on GitHub, but the checkpoint sync failed in V6: `update_checkpoint` had no table row for step "N7" and the updated file was never pushed; fixed after V6, see §13).
- All other gates PASS, including paired H2 resampling (QG15/QG16), E5 multiplicity (QG17), both X orders (QG18), locked corrected procedures (QG19), H3a specification (QG20), Holm validation with incomplete-family flag (QG21), and CPU-only / 0 GPU-h (QG25).
- No gate was hidden or reclassified to pass. A negative research result (H1 not established, H2 retention 0, H3a partial) is not a software failure.

### 13. Artifact verification

Pushed to GitHub by the V6 run (commit `3a2097c` "N7 n7-20261208-190717-f6b933: full run artifacts", verified on github.com; plus audit commit `faea23a`, 8 files):

- Manifests: `n7_summary.json` (audit_rc 0, legacy_rc 0, corrected_rc 0, gpu_hours 0.0, primary_h2_status NOT_RUN, holm PENDING_N8), `n7_quality_gates.json`, `n7_cache_manifest.json`, `n7_split_verification.json` (audit commit).
- Results: `n7_h1_corrected.csv`, `n7_h2_fixedsplit_corrected.csv`, `n7_e5_corrected.csv` (now with CI columns), `n7_h3a_corrected.csv`, `n7_hypothesis_reanalysis.csv`, `n7_reproduction_ledger.csv`, `n7_discrepancy_ledger.csv`, `n7_evidence_ledger.csv`, `n7_e1/e2/e3/e4/e5/n6_reproduced.csv`, `n7_cache_inventory.csv`, `n7_schema_validation.csv`, `n7_split_audit.csv`, `n7_leakage_audit.csv`, `n7_unit_tests.csv`, `n7_simulation_checks.csv`.
- Figures (all 6 made, none skipped): `fig_n7_01_reproduction.pdf`, `fig_n7_02_h2_bootstrap.pdf`, `fig_n7_03_ablation_forest.pdf`, `fig_n7_04_hypothesis_effects.pdf`, `fig_n7_05_certification_feasibility.pdf`, `fig_n7_06_medhallu_ties.pdf`.
- This report: `docs/N7_FINAL_REPORT.md` (this file; the script-generated version was replaced by this Part L report, which is populated from the same verified artifacts).

**Checkpoint sync — deviation found and fixed after V6:** the V6 run's `update_checkpoint("N7", ...)` could not update the table because `utils/automation.py` had no row for step "N7", and `run_full` never pushed CHECKPOINT.md anyway, so the remote checkpoint still said READY FOR PLAN LOCK with no N7 entry. Both were fixed after V6 (N7 row support added to `update_checkpoint` with the N7 DONE → READY FOR N8 REVIEW transition; `run_full` now pushes CHECKPOINT.md after updating it) and the checkpoint was reconciled and uploaded: N7 [x] DONE, Plan [x] DONE (protocol locked), current stage N7 DONE — READY FOR N8 REVIEW. The code fixes are in the repo for N8+ runs.

**Telegram completion notice:** the V6 log contains no Telegram confirmation line, so delivery of the completion notice is UNVERIFIED from the available evidence. (The run itself completed and pushed successfully; only the notification is unconfirmed.)

### 14. Final status

- **Infrastructure:** DONE — N00-B gates pass; pinned source; caches acquired and fingerprinted; CPU-only, 0 GPU-h.
- **Software correctness:** DONE — 80/80 tests, S1–S6 pass, all reported defects fixed with regression tests.
- **Descriptive reproduction:** DONE with a disclosed finding — 40/42 metrics match; the 2 joint-objective mismatches are an investigated, genuine Phase 1 discrepancy (the released cache's joint scores do not reproduce the summary's joint TEST objectives).
- **Statistical reanalysis:** DONE — H1 reanalysed (not established), fixed-split H2 reanalysed (degenerate 0.0, diagnostic only), E5 reanalysed, H3a reanalysed (partially supported). Primary H2 NOT_RUN by design; Holm family PENDING_N8.
- **Scientific hypothesis support:** H1 NOT established; H2 primary not run; H3a partially supported. N7 does not improve model performance by design — it establishes what Phase 1's numbers do and do not support.
- **Next step:** review this evidence, then N8 (full three-fold cross-fitted primary H2). **Do not start N8 until this evidence has been reviewed.**
