# Statistical Analysis Plan — N8

**Status: LOCKED 2026-12-09 10:28 +06 (user approval: "I approved everything", plus standing blanket approval for N7/N8 execution steps). The decisions below are locked. The one protocol-listed open item that remains honestly limited is (a)/(b): the joint-fold bootstrap is a diagnostic only — no formally valid H2 p-value is claimed. Do not silently change any locked decision without a dated amendment and re-approval.**

- Project: MedRisk-Verify Phase 2
- Stage: N8 (module E8)
- Script: `scripts/08_crossfit_certification.py`
- Config: `configs/n8_config.json`
- Seed: `20261207`
- Companion docs: `docs/N8_PROTOCOL.md`, `docs/N8_EXECUTION_GUIDE.md`, `docs/N8_METRIC_DEFINITIONS.md`
- Approval: user, 2026-12-09 10:28 +06 ("I approved everything"); design A81-retrospective + B61-main-amended explicitly approved. Lock recorded after prep verification (158 tests pass, 7/7 synthetic).

- Project: MedRisk-Verify Phase 2
- Stage: N8 (module E8)
- Script: `scripts/08_crossfit_certification.py`
- Config: `configs/n8_config.json`
- Seed: `20261207`
- Companion docs: `docs/N8_PROTOCOL.md`, `docs/N8_EXECUTION_GUIDE.md`, `docs/N8_METRIC_DEFINITIONS.md`

## DECIDED (locked by the protocol and verified at preparation)

- **Master seed**: 20261207. Randomness uses NumPy `Generator` with streams derived from the master seed via `SeedSequence` (`utils/bootstrap.py::make_rng`). Python's process-dependent built-in hash is never used to derive seeds. Each analysis has its own named stream.
- **Designs**: A81 (`A81_RETROSPECTIVE`, all 81 clusters, 54 cal / 27 test per fold) and B61 (`B61_DEV_DISJOINT_AMENDED`, 36 CAL + 25 TEST only, 40/21, 41/20, 41/20 per fold). Folds are `0,1,2`; each cluster occurs once as held-out and twice as calibration across the three folds. Fold assignment: sort cluster IDs by exact UTF-8 bytes, `np.random.default_rng(seed).permutation`, `np.array_split(ix, 3)` (protocol §3.2, implemented in `utils/crossfit.py::make_folds`). Seed 20261207 independently for both designs. No score-, label-, group- or outcome-based search for folds.
- **Policies**: frozen MRV (`q`, scorer C: Qwen2.5-1.5B-Instruct + empty-context prior subtraction) vs frozen simple `a(1-b)` (`q_simple`). Frozen parameters: β=0, γ=0.25, τ₀=0.4, τₓ=0.7, η=0, ζ=1.0; max 16 windows/source; lengths 256/512.
- **Risk budget**: α=0.10, δ\*=0.05, δ_fold=0.05/3 unrounded. Simultaneous budget 0.10 over the six policy-fold events within one design. Do not round δ_fold to 0.0167 before feasibility arithmetic.
- **Release rule**: strict `score > λ_final`; ties rejected exactly.
- **Thresholds**: λ_crc (smallest t in {0,1} ∪ unique Z with `(#{z>t}+1)/(n+1) ≤ α`; 1 if infeasible/n=0) and λ_cert (largest k in [0,n−1] with `BinomCDF(k,n,α) ≤ δ_fold`; λ_cert = Z_sorted[n−k−1]; 1 if no feasible k). λ_final = max(λ_crc, λ_cert). Thresholds are the only fold-fitted quantities.
- **Feasibility arithmetic (verified with scipy at preparation)**: CRC needs n≥9 at α=0.1; k=0 needs n≥29 at δ=0.05; k=0 needs n≥39 at δ_fold=0.05/3. A81 cal n=54, B61 cal n=40/41 — all k=0 feasible. For n=40/41/54 and k=0, λ_final equals the calibration max.
- **Resampling unit**: the HealthContradict question-cluster. Items inside a cluster are never resampled independently.
- **Pairing**: the same sampled cluster indices feed both policies in every replicate; a cluster drawn k times contributes k times. In the joint-fold bootstrap, calibration and test indices are sampled once per replicate and shared across policies AND roles.
- **Bootstrap repetitions**: legacy 2,000; diagnostic 10,000, plus the first 2,000 of the same stream as a prespecified Monte Carlo count comparison.
- **Confidence level**: 0.95. **Significance level**: 0.05 (hypothesis-testing; distinct from the α/δ risk-certification budget).
- **Practical H2 effect**: ≥0.05 (5 pp) absolute retention gain.
- **H3a non-inferiority margin**: −0.02 (F1 leg). Retention leg: one-sided boundary H0: retention difference ≤ 0 (no invented margin; CI rule lower ≥ 0 still reported).
- **Holm family**: H1, H2, H3a (H3b outside). Step-down adjustment, factors 3/2/1, monotonicity enforced, cap 1.0. Declaration only with all three valid p-values; else `PRIMARY_HOLM_PENDING_VALID_INPUTS`, adjusted values NA.
- **Undefined quantities**: reported as undefined (None), never silently 0.0. Undefined bootstrap replicates are counted (`n_undefined_bootstrap`) and reported, never silently filtered.
- **No test-set tuning, no retrospective model selection.** The model stays frozen even if a corrected objective suggests another configuration would have been selected.
- **No selective omission**: all folds reported, even when one has zero utility.
- **Monte Carlo tail reporting never literally zero**: floor 1/B; prefer `(exceedances+1)/(B+1)` where appropriate.
- **H2 fixed-split p=1.0 (N7) is diagnostic and must never stand in for cross-fitted primary H2.**
- **H3a joint p = max of valid component p-values (intersection-union), never min.** A two-sided bootstrap p cannot simply be halved. H3a NI p=0.0002 alone is not p_joint.
- **Licence status: GRANTED** (see below) — this is the one open decision the protocol listed that is now resolved by recorded approvals.

## LOCKED DECISIONS (resolved at lock, 2026-12-09 10:28 +06)

Each item below was UNDECIDED at preparation and is now LOCKED as stated. The script reports the corresponding status; no decision is invented beyond the protocol's own proposals, which the user approved.

### (a) Null-inference status — LOCKED: NO FORMALLY VALID H2 p-value

The joint-fold bootstrap is a **conditional-on-fixed-folds empirical diagnostic only**. The §6.3 synthetic gate ran at preparation (SYN-BOOTSTRAP-COVERAGE: null coverage 50/50 = 1.00, descriptive only) — 50 null datasets with over-coverage do not establish uniform validity for a nonregular max-threshold functional, and the protocol states a small simulation cannot prove it. **H2 p-value = NA. Final Holm inference remains pending.** N8 finishes with H2 empirical calculation complete and formal inference blocked rather than inventing a test.

### (b) Interval interpretation — LOCKED: DIAGNOSTIC INTERVALS ONLY

Percentile 2.5%/97.5% endpoints are reported with the exact label **"empirical bootstrap diagnostic interval"** and nothing stronger. A degenerate [0,0] interval is a diagnostic, not an equivalence proof.

### (c) Missing-replicate rule — LOCKED: COUNT, NEVER EXCLUDE

Undefined bootstrap replicates are counted (`n_undefined_bootstrap`) and reported, never silently filtered and never excluded from any denominator. In this fully observed canonical population all U denominators should be defined; any undefined required replicate signals an error and fails the run (fail closed).

### (d) H3a repair scope — LOCKED: APPROVED AND EXECUTED IN N8

SciFact primary (NI leg + retention leg; joint p = max of valid component p-values, intersection-union, never min), using the N7-verified `e3_native_scores.parquet` cache with paired calibration/test resampling and selection/discontinuity caveats. HealthFC reported separately as extended secondary. Retention leg uses the one-sided boundary test H0: retention difference ≤ 0 (no invented margin); the CI rule (lower ≥ 0) is still reported.

### (e) Multiplicity method — LOCKED: HOLM p-VALUES ONLY, NO ADJUSTED CIs

Holm step-down p-adjustment for the primary family (H1, H2, H3a) and only when all three p-values are valid; since H2 p = NA (see (a)), the family stays `PRIMARY_HOLM_PENDING_VALID_INPUTS` with adjusted values NA. Formal adjusted CIs are UNAVAILABLE — no prespecified valid simultaneous procedure exists in N8, and Holm p-adjustment does not make marginal CIs simultaneous. The conservative p=1 placeholder sensitivity procedure is NOT used in N8.

### (f) Power diagnostic — LOCKED: DEV-ONLY SIMULATION ATTEMPTED, BLOCKED FALLBACK

The DEV-only power simulation (3, 5 and 10 pp gains; Phase 1 `bootstrap_power_dev` definition as historical reference, plus a prelocked synthetic paired cluster model with known target effect and the same registered thresholds/fold coupling) is executed in N8. If the DEV data or a valid effect-generation mechanism proves unavailable, the diagnostic is marked `BLOCKED_POWER_DESIGN` — never an invented power estimate. No power estimate from observed N8 test results. H2's 5 pp target is never modified after seeing power.

### (g) Selection overlap — LOCKED: A81 RETROSPECTIVE + B61 MAIN AMENDED (user-approved)

Report A81 as a faithful retrospective reconstruction and B61 as the main amended analysis. B61 is not the exact original H2 design and cannot be relabelled as preregistered confirmatory H2. Any genuinely independent confirmation requires a new appropriately isolated dataset or evidence population, planned separately in N13. A fully nested design is NOT authorized in N8. No unconditional certification claim from either design; B61's theoretical statement remains conditional on the fixed selection procedure and the i.i.d. eligible-cluster assumption, with the historical-exposure caveat.

### (h) Licensing status — GRANTED (resolved at preparation, 2026-12-09)

**Not UNDECIDED.** The HealthContradict permission request was sent 2026-12-08 09:45 +06 from ybillah22.cse@bu.ac.bd to Boya Zhang (boya.zhang@unige.ch), reply requested by 12 Dec 2026, decision point 14 Dec 2026. Recorded approvals:

- Supervisor **Dr. Tania Islam** approved use of HealthContradict (user reported 2026-12-09 10:34 +06) — the supervisor-determination path accepted by protocol gate G04 as an alternative to author permission.
- Author **Boya Zhang** also approved use of the dataset (user reported 2026-12-09 10:36 +06). No email from her was found in either Gmail mailbox checked; the approval message exists on another email account.
- User instruction 2026-12-09 10:37 +06: simply record that ALL approvals are in place, for everything — no further evidence requested. Private correspondence is not copied.

`licence_status: GRANTED` in `configs/n8_config.json`, `licence_evidence_ref: DATA_LICENSING.md`. **Empirical execution is still blocked** because `protocol_status` remains `DRAFT_PENDING_APPROVAL` — the DRAFT gate alone blocks all empirical modes. The licence no longer blocks; the design lock does.

## Analysis populations

- **A81**: all 81 canonical clusters (DEV 20 + CAL 36 + TEST 25). Retrospective; selection overlap flagged per fold/role (`selection_overlap`, `theoretical_claim_not_established`).
- **B61**: original 36 CAL + 25 TEST clusters only. DEV excluded from both roles in every fold (verified by `assert_role_integrity`).
- **Canonical counts**: 81/810 (S 162, non-S 648, X 324); B61 61/610 (S 122, non-S 488, X 244). X2 (134) and DUP (162) items excluded from Z and U.
- **Fold sizes**: A81 test 27/27/27, cal 54/54/54; B61 test 21/20/20, cal 40/41/41.

## Estimands and outputs

See `docs/N8_METRIC_DEFINITIONS.md` for the full definitions (Z, L, U, λ_crc, λ_cert, λ_final, pooled comparison, bootstrap diagnostics, H2 rubric, H3a repair, Holm family, power diagnostic, simultaneous error budget).

Required outputs: `results/n8_fold_results.csv` (12 rows, §5.3 columns), `results/n8_pooled_results.csv` (4 rows), `results/n8_paired_effects.csv`, `results/n8_polarity_diagnostics.csv`, `results/n8_bootstrap_diagnostics.csv`, `results/n8_cert_feasibility.csv`, `results/n8_hypothesis_status.csv`, `results/n8_power_diagnostics.csv`, `results/n8_holm_status.json`, `results/n8_inference_status.json`, figures `fig_n8_01`–`fig_n8_06`, `tables/n8_results.tex`.

## Historical values carried into N8 (not re-decided here)

- **H1 (N7 canonical)**: effect +0.0441, CI [−0.063, 0.150], p_corrected 0.4129, NOT established. X2 scope unresolved; N7 canonical p is historical, not automatic proposal-aligned.
- **H2 (N7 fixed-split)**: both retentions zero; paired diff CI [0,0]; diagnostic only. Positive MRV retention frequency 0.0896–0.0914 (896–914/10000 resamples). N5 nominal interval [−0.24,0.24] vs N7 legacy [−0.08,0.08] vs corrected [0,0] — discrepancy recorded in the N7 closure manifest.
- **H3a (N7)**: SciFact F1 NI p=0.0002 (component only); SciFact retention two-sided p=0.5386; HealthFC 0.0339. SciFact primary criterion NOT established (retention leg FAIL); HealthFC extended criterion met.
- **N7 legacy reproduction**: 40/42 match; 2 mismatch (joint paired objectives: prior 0.641031 vs 0.610701; raw 0.608653 vs 0.599999) — genuine Phase 1 discrepancy, recorded in the discrepancy ledger; does not directly affect H2 (uses `q` and `q_simple` only).
- **N7 test-recording check**: the LOCAL `results/n7_unit_tests.csv` was stale (79 rows, pre-R14 stage); the GitHub copy was verified 2026-12-09 to have 80 rows, all passed, and the local copy was refreshed from GitHub. No mismatch in the evidence. QG22 closure: N7 selftest 80/80 verified on GitHub, matching the V6 run log.
- **N7 report line count**: 156 lines as counted at preparation; protocol §16 says 157 (trailing-newline counting difference, same file).

## Lock record

Locked 2026-12-09 (prep verified 10:54 +06; user approval 10:28 +06). Input hashes (N7-verified): `hc_item_profiles.parquet` SHA-256 `e61efb9ecbdd9e371fb58cece8c35417f3880dc16e19e5347fe3f0e7451e532f`; `e1_mei_scores.parquet` `4f1b096a4ec1ebe763246acdb1dfd2243472b09147f00a616e499c606a857494`; `e3_native_scores.parquet` (H3a repair only) `2eb70fe785dde9c0e1b2f7b3fdcb4bbd1941f8afc4575403f4678ca2f7cae4dd`. V2 commit at lock: the prep+lock upload commits (recorded in CHANGELOG after upload); pre-upload HEAD `3cde2b6b7848a2f42b1a6dadec36bd1dcd4a2101` (tree `2f0caab749ce5a6f6bef7ef14b610ef89f8ad5dd` — the protocol's §1.1 "tree SHA" was in fact this commit SHA; corrected at preparation). Dated amendment acknowledging A81/B61, previous exposure, conditional guarantee and inferential limitations: `PROTOCOL_AMENDMENTS.md` 2026-12-09 entry. Configuration fingerprint (SHA-256, from `--dry_run` after the lock edit): `6f7f59ed6a13ba85` (full value printed by the script; dry run reports config VALID, modes AVAILABLE).

## Dated amendment — N9 (2026-12-09, LOCKED 17:41 +06)

N9 (root-cause analysis + targeted policy refinement, module E9) amends this plan without rewriting it. N9 reuses the N8 designs (A81 retrospective, B61 main amended), folds, and frozen policies; it adds only diagnostics and a decision gate — no new formal inference. Key N9 statistical positions (full text: `docs/N9_PROTOCOL.md` Amendment 7, `docs/N9_METRIC_DEFINITIONS.md`, `docs/N9_INFERENCE_LIMITATIONS.md`):

- **Coverage correction (N8 erratum):** N8's published "coverage" was supported-item retention (`acc_s / sup_tot`). Correct all-item coverage is `total_accepted / total_items`: pooled A81 12/810 = 0.0148148148, B61 10/610 = 0.0163934426; fold-0 A81 12/270, B61 10/210. Corrected values live under `results/n9/`; N8 historical files are immutable (`docs/N8_ERRATA.md`).
- **Calibration counts:** N8's `cal_any_error_count` is CRC exceedances (A81 = 4, B61 = 3 every fold/policy). N9 reports `_crc` / `_final` / `_cert` counts separately.
- **H2 formal p stays NA; Holm stays PENDING.** Joint-fold bootstrap intervals are diagnostic only ("empirical bootstrap diagnostic interval").
- **H3a joint p-values are nominal/approximate** (uncentered percentile-tail from `noninferiority_p_bootstrap`): SciFact 0.2977 NOT supported, HealthFC 0.0105 supported. Point estimates and nominal intervals are preserved; no new Holm result.
- **Candidate:** none registered (`candidate_amendment_sha: ""`); replay blocked until a separate amendment lock. N9 ends at the N9.09 decision (STOP_AND_REPORT / DESIGN_REFINEMENT / TARGETED_INFERENCE_REQUIRED).
- N9 locked config fingerprint `1185a05556da494f`; approved protocol SHA-256 `e55ac09bff518b90036acb7c2a16e85600c9748a6b37ab5b14f0cbd5e3d4cf88`.
