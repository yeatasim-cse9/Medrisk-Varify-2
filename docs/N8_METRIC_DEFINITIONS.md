# N8 Metric Definitions — Cross-Fitted Cluster-Level Risk Certification

All definitions are implemented in `utils/crossfit.py`, `utils/crossfit_bootstrap.py` and `utils/n8_reporting.py`, reusing the validated N7 utilities `utils/certification.py`, `utils/bootstrap.py`, `utils/metrics.py` and `utils/multiplicity.py` after inspection. Full precision is kept in computation and recorded tables; one/two-decimal percentages in text are the caller's job.

## Population and clusters

Population: HealthContradict canonical MEI question-clusters (conditions S/C/X/I0; X2 and duplicate controls excluded from Z and U).

- **Canonical cluster G**: exactly 10 items — 2 polarities (yes/no), each containing one S, one C, two X orders and one I0. 2 S + 8 non-S items.
- **Expected counts**: All 81 clusters / 810 items (S 162, non-S 648, X 324); DEV 20/200; CAL 36/360; TEST 25/250; B61 61/610 (S 122, non-S 488, X 244).
- **Diagnostics excluded**: 134 X2 + 162 DUP items are excluded from Z and U.
- **Eligible cluster**: has ≥1 non-supported item (all canonical clusters are eligible if counts verify). Zero eligibility/support denominators are reported null/undefined, not zero.
- **Support is evidence-relative, not medical truth.** No claim about medical truth or OOD/clinical risk follows from these metrics.

## Cluster-level quantities (per eligible cluster G, fixed policy p)

- **Z_p(G)** = max of q_p over the eight non-supported canonical items. Z excludes S items and all X2/DUP diagnostics.
- **L_p(G, t)** = 1[Z_p(G) > t] — any-error cluster loss at threshold t.
- **U_p(G, t)** = mean over the two S-item indicators 1[q_p > t] — evidence-supported retention.
- **Accepted S count** = number of S items with q_p > t (0, 1 or 2).
- **Accepted non-S count** = number of non-S items with q_p > t (0–8).
- **Total accepted** = accepted S + accepted non-S; **total items** = 10.
- **Coverage** = total accepted / total items.
- **Item false acceptance** = accepted non-S / non-S total.
- **Accepted-set unsupported fraction** = accepted non-S / total accepted; **undefined (None) when total accepted is 0** — never silently 0.0.

## Thresholds (per design × fold × policy, from calibration clusters only)

- **λ_crc (CRC threshold)**: smallest candidate t in {0,1} ∪ sorted unique Z such that `(#{z>t}+1)/(n+1) ≤ α` (α=0.10). If no candidate is feasible or n=0, return 1 (deterministic reject-all for scores in [0,1]).
- **λ_cert (certification threshold)**: largest integer k in [0,n−1] with `scipy.stats.binom.cdf(k, n, α) ≤ δ_fold` (δ_fold = 0.05/3 unrounded); λ_cert = Z_sorted[n−k−1]. If no feasible k, λ_cert = 1 and the fold is flagged infeasible for nontrivial certification.
- **λ_final** = max(λ_crc, λ_cert). Thresholds are the only fold-fitted quantities; test scores never fit thresholds.
- **k=0 feasibility (verified with scipy)**: needs n≥39 at δ_fold=0.05/3 (n=36/38 NOT feasible); n≥29 at δ=0.05; CRC needs n≥9 at α=0.1. A81 cal n=54, B61 cal n=40/41 — all k=0 feasible. For n=40/41/54 and k=0, λ_cert is the largest observed non-S calibration score and λ_final equals the calibration max.
- **Strict release**: acceptance is `score > λ_final`; ties at the threshold are rejected exactly.
- **Threshold states** (distinguished, never conflated):
  - `threshold_feasible = False` (λ_final = 1): no nontrivial certification possible.
  - `FEASIBLE_THRESHOLD_ZERO_OBSERVED_UTILITY`: λ_final < 1 but observed U = 0.
  - A threshold below 1 does not establish positive observed U.

## Fold-level metrics (12 rows: 2 designs × 3 folds × 2 policies)

Per policy-fold row (§5.3): `n_cal`, `n_eligible_cal`, `n_test`, `n_test_eligible`, `n_test_with_S`, `original_dev_cal_count`, `original_dev_test_count`, `alpha`, `delta_fold`, `k`, `binom_cdf_k`, `lambda_crc`, `lambda_cert`, `lambda_final`, `cal_any_error_count`, `test_any_error_count`, `risk`, `supported_accepted`, `supported_total`, `nonS_accepted`, `nonS_total`, `total_accepted`, `total_items`, `mean_U`, `coverage`, `item_false_acceptance`, `accepted_set_unsupported_fraction`, `threshold_feasible`, `threshold_below_one`, `observed_positive_U`, `scope`, `assumption_status`, `status`.

- **risk** = mean L over eligible test clusters (any-error cluster risk).
- **mean_U** = mean U over test clusters containing supported items.
- **coverage**, **item_false_acceptance**, **accepted_set_unsupported_fraction** as defined above, aggregated over the fold's test clusters.
- Each A81 held-out fold has 270 items, 54 S, 216 non-S; B61 folds 210/200/200 items, 42/40/40 S, 168/160/160 non-S. Exact observed counts are asserted.

## Pooled comparison (4 rows: 2 designs × 2 policies)

- **Pooled mean_U**: average of per-cluster U over all held-out assignments (81 or 61 unique clusters), cluster-weighted — never the unweighted mean of unequal fold means.
- **Pooled risk**: total any-error clusters / eligible held-out clusters.
- **Pooled coverage**: all item denominators.
- **Paired difference**: `mean(U_mrv(G) − U_simple(G))` with identical held-out clusters and each fold's thresholds. Verified equal to the difference of pooled means to tolerance.
- **Positive-retention count**: number of clusters with U_mrv > 0 (and per-fold positive-U flags).
- Because all clusters have two S items, item-pooled S retention equals mean cluster U here; don't generalize that identity to other datasets.
- **Polarity diagnostics**: yes/no polarity recorded separately as evidence-relative diagnostics using the same thresholds (no extra certification for polarity or clinical groups). Polarity counts reconcile to the aggregate.
- **Clinical-action / General subgroups**: described only with observed denominators; no group-specific guarantee under pooled α.

## Joint-fold bootstrap diagnostic (§6.2)

- **Method**: joint-fold stratified recalibration diagnostic, conditional on fixed folds. For each design separately, sample WITH replacement once within each of the three frozen folds, using its original size. Multiplicities preserved (occurrence IDs/array indices). Bootstrap calibration for fold f comes from the other two sampled fold arrays; bootstrap test from sampled fold f. Both thresholds are recomputed independently on the same shared calibration draws; the same shared test draws are evaluated for both policies; aggregation uses cluster-occurrence weights. A duplicated cluster never crosses its original fold.
- **Repetitions**: 10,000 diagnostic reps, plus the first 2,000 of the same stream as a prespecified Monte Carlo count comparison. Named RNG streams from `SeedSequence` (`utils/bootstrap.py::make_rng`), stable across order and process. Shared draws across policies AND roles.
- **Reported**: percentile 2.5%/97.5% endpoints explicitly labelled *empirical bootstrap diagnostic interval* (pending statistical validation), standard error, number of unique differences, zero-difference fraction, threshold distributions (λ_final median/min/max per policy), per-fold nontriviality frequency, positive U frequency, tie/degeneracy flags, actual observed point estimate, bootstrap range, 2,000/10,000 comparison.
- **Undefined replicates**: counted (`n_undefined_bootstrap`), never filtered; in this fully observed canonical population all U denominators should be defined, so undefined required replicates signal error.
- **Degenerate interval**: a [0,0] or all-zero bootstrap distribution is a diagnostic, NOT an equivalence proof.
- **Centered p-value**: provisional only (`one_sided_boundary_p`, floor 1/B, never literally 0). Monte Carlo tail reporting never literally zero; prefer `(exceedances+1)/(B+1)` where appropriate. If no valid inference exists, H2 p = NA and Holm remains pending.
- **Not done**: naive item-level t-test, fold-level t-test with n=3, sign permutation without justified exchangeability, bootstrap CI on six policy-fold events.

## H2 decision rubric

Report separately: (i) empirical benchmark outcomes, (ii) per-fold arithmetic feasibility, (iii) assumptions/selection independence, (iv) uncertainty diagnostic, (v) whether the original H2 was established. The original H2 criterion includes a gain ≥ 0.05, CI excluding zero in positive direction, and nontrivial certification in every fold. Report positive observed U for both policies per fold (at minimum MRV must have positive U in all folds; require both-policy nontriviality for strict comparator interpretation unless the approved amendment says otherwise). A81 cannot establish the original confirmatory H2 (selection overlap). B61 cannot retrospectively satisfy an untouched preregistration claim. Even if point gain ≥ 0.05 and diagnostic interval excludes zero, label `RETROSPECTIVE_SUPPORT` or `AMENDED_DESIGN_EMPIRICAL_SUPPORT` only, with assumptions and inference limitations. If effect smaller, nontriviality fails or interval includes zero, explicitly report the unmet criteria.

## H3a repair (§7)

- **Primary dataset**: SciFact only. HealthFC is an extended secondary criterion, reported separately.
- **NI component**: F1 difference ≤ −0.02 (margin); N7 SciFact F1 NI p = 0.0002 (component only).
- **Retention component**: one-sided boundary H0: retention difference ≤ 0 (no invented margin; CI rule lower ≥ 0 still reported). N7 SciFact retention two-sided p = 0.5386, HealthFC 0.0339.
- **Joint p (intersection-union)**: `p_joint = max(p_NI, p_retention)` over valid component p-values — never min. A two-sided bootstrap p cannot simply be halved. H3a NI p=0.0002 alone is not p_joint. If either component is missing/invalid, p_joint = NA (pending).
- **H3a status (N7, carried into closure)**: SciFact primary criterion NOT established (retention leg FAIL); HealthFC extended criterion met.

## Holm family (§7)

- **Family**: H1, H2, H3a (H3b outside). Step-down adjustment: sort ascending; adjusted values are the cumulative max of `(3−rank)*p`, capped at 1.
- **Declaration rule**: only with all three valid p-values; else `PRIMARY_HOLM_PENDING_VALID_INPUTS`, adjusted values NA. A conservative no-rejection placeholder p=1 for unavailable tests may be shown as a separately labelled sensitivity procedure only if approved — not a computed p and not a substitute for original evidence.
- **H1 (N7, historical)**: canonical effect +0.0441, CI [−0.063, 0.150], p_corrected 0.4129, NOT established. The proposal assigns X2 a role that N7's canonical analysis excluded; scope/weighting must be resolved before a proposal-aligned primary family.
- **H2 (N7, historical)**: fixed-split p=1.0 is diagnostic and must never stand in for cross-fitted primary H2. Positive MRV retention frequency in fixed-split bootstrap resamples: 0.0896–0.0914 (896–914/10000).
- **Holm p adjustment does not automatically make marginal CIs simultaneous.** If formal adjusted CIs are required, use a prespecified valid simultaneous procedure or explicitly state unavailable.

## Power diagnostic (§6.4)

- The proposal requires a DEV-only power simulation for 3, 5 and 10 pp gains (Phase 1 `bootstrap_power_dev` definition as historical reference).
- If original DEV data or a valid effect-generation mechanism is unavailable, mark `BLOCKED_POWER_DESIGN` — never invent a power estimate. No power estimate from observed N8 test results. Never modify H2's 5 pp target or analysis after seeing power.

## Simultaneous error budget

- δ_fold = 0.05/3 unrounded, per policy per fold. Union bound: at most 6 × δ_fold = 0.10 for the six prespecified events within ONE design (no independence among events required).
- Do NOT claim 90% simultaneous confidence over both A81 and B61 (12 events) with the six-event allocation. B61 is the proposed main amended design; A81 is descriptive.
- Risk certification α/δ is distinct from hypothesis-testing significance level and bootstrap confidence level. The latter cannot repair the former.

## What can be claimed

- For a policy chosen independently of its calibration sample, if eligible cluster maxima are i.i.d. conditional on the development artefacts, the k order statistic bound controls the probability that population any-error risk exceeds α. The guarantee is about a hypothetical eligible-cluster stream, not a bound on observed benchmark error, truth, or OOD/clinical risk.
- A81: numerical order statistics for retrospective comparison only; flag `selection_overlap`, `theoretical_claim_not_established`. No unconditional certification.
- B61: mathematical implication remains conditional on actual sampling/design assumptions and prior selection lineage; empirical benchmark performance remains retrospective. Do not claim i.i.d. merely because split IDs differ.
- If λ_final=1, deterministic zero release is safe for bounded scores but fails nontriviality.
