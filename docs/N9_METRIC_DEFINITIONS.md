# N9 Metric Definitions — Root-Cause Analysis and Targeted Policy Refinement

Companion to `docs/N9_PROTOCOL.md` (DRAFT, 2026-12-09). All definitions apply to the
HealthContradict canonical MEI question-clusters, designs A81 (retrospective, all 81
clusters) and B61 (DEV-disjoint amended, 61 clusters), and the frozen policies plus the
N9 diagnostic policies. Full precision is kept in computation and recorded tables;
rounded values in text are the caller's job.

**Status: DRAFT — definitions for the N9 protocol. Not locked. No N9 experiment has
been run; no value below is an N9 result unless it is explicitly labelled as an N8
value carried forward for verification.**

## 0. Notation and population

- **Canonical cluster G**: exactly 10 items — 2 polarities (yes/no), each containing one
  S, one C, two X orders and one I0. 2 S + 8 non-S items.
- **Expected counts**: All 81 clusters / 810 items (S 162, C 162, X 324, I0 162);
  DEV 20/200 (S 40), CAL 36/360 (S 72), TEST 25/250 (S 50); B61 61/610 (S 122,
  non-S 488, X 244). X2 (134) and DUP (162) items are excluded from Z and U and are
  separate diagnostics only.
- **Eligible cluster**: has ≥1 non-supported item (all canonical clusters are eligible
  if counts verify). Zero eligibility/support denominators are reported
  null/undefined, not zero.
- **Support is evidence-relative, not medical truth.** No claim about medical truth or
  OOD/clinical risk follows from these metrics.
- **Scores**: `a` = support score, `b` = opposition score, `h = max(a, b)`,
  `k = 2ab/(a+b+ε)`, `D` = second-largest distinct-source opposition (D = 0 with a
  single unique source), `V` = predicted verdict (I / X / S / C), `s` = continuous
  MRV score, `q` = frozen MRV policy score. All scores are in [0, 1]; verify finite
  domain, no default zeros for missing required scores.
- **Frozen score formulas** (protocol §7.1, from `scripts/02_stance_and_profile_cache.py::profile_q`):
  `s = a*(1-b)*(1-eta*k)*(1-zeta*D)`, `q = s if V == S else 0`,
  `simple = a*(1-b)`. At eta = 0, zeta = 1, tau0 = .4, tau_x = .7:
  `0 <= q <= s <= simple <= 1`, assuming scores in their domains. The no-k ablation
  is inactive; do not advertise it as a benefit. Verify these identities on cached
  canonical and diagnostic items by independent float64 recomputation, not by calling
  the original metric twice; formula tolerance 1e-6, record measured error.

## 1. Cluster-level quantities (per eligible cluster G, fixed policy p)

- **Z_p(G)** = max of the policy score over the eight non-supported canonical items.
  Z excludes S items and all X2/DUP diagnostics. For the continuous policy s this is
  **Z_s(G)**; for q it is **Z(G)** (often written Z_q).
- **L_p(G, t)** = 1[Z_p(G) > t] — any-error cluster loss at threshold t.
- **U_p(G, t)** = mean over the two S-item indicators 1[score_p > t] — evidence-supported
  retention. Takes values 0, 0.5 or 1 per cluster.
- **Accepted S count** = number of S items with score_p > t (0, 1 or 2).
- **Accepted non-S count** = number of non-S items with score_p > t (0–8).
- **Total accepted** = accepted S + accepted non-S; **total items** = 10 per cluster.

## 2. The four policies (protocol §8)

| Policy | Score | Definition |
|---|---|---|
| MRV (frozen) | `q` | `q = s if V == S else 0` |
| Simple (frozen comparator) | `simple` | `simple = a*(1-b)` |
| Continuous s (exploratory) | `s` | `s = a*(1-b)*(1-eta*k)*(1-zeta*D)` (no verdict gate) |
| Gated-a ablation (diagnostic only) | `a_gated` | `a_gated = a if V == S else 0` — the raw support score `a` gated by the predicted verdict |

**Amendment 3 (2026-12-09):** the §8 "hard gate a\*1[V=S]" is the `a_gated` ablation
defined above — the raw support score `a` gated by predicted verdict (a if V == S
else 0). It is **distinct from q = s·1[V=S]**: `q` gates the penalised score `s`
(which already multiplies by (1 − ηk)(1 − ζD)), while `a_gated` gates the raw
support score `a` with no opposition, conflict or D penalty. Comparing `a_gated`
against `q` isolates the effect of the s-penalties under the same verdict gate;
comparing `a_gated` against `a` (ungated raw support, not a registered policy)
would isolate the gate itself. `a_gated` is a diagnostic ablation only — it is not
a candidate certified policy and no certification claim is made for it.

## 3. Pooled and fold-level aggregate metrics

- **mean_U** (cluster mean) = mean of U_p(G, t) over test clusters containing supported
  items. Pooled mean_U averages per-cluster U over all held-out assignments (81 or 61
  unique clusters), cluster-weighted — never the unweighted mean of unequal fold means.
  For HC each cluster has two S items, so item S retention equals cluster mean U;
  this equality is **not** generally true on native data.
- **supported_item_retention** = accepted S / total S (item-level). Distinct from
  mean_U in general; equal to it on HC only because every cluster has exactly 2 S items.
- **coverage** = total accepted / total items. **N9 §5.1 correction (see
  `docs/N8_ERRATA.md`):** N8's `utils/crossfit.py` lines 479 and 548 computed
  `coverage = acc_s / sup_tot`, i.e. supported-item retention, not coverage. The
  corrected definition is `coverage = tot_acc / tot_items`. Never reuse coverage as an
  alias for U. N8 corrected pooled values: A81 12/810 = 0.014815, B61 10/610 = 0.016393.
- **item_false_acceptance** = accepted non-S / total non-S.
- **accepted_set_unsupported_fraction** = accepted non-S / total accepted;
  **undefined (None) when total accepted is 0** — never silently 0.0.
- **risk** (cluster any-error risk) = mean of L_p(G, t) over eligible test clusters
  = any-error clusters / eligible clusters. Pooled risk = total any-error clusters /
  eligible held-out clusters.
- **N8 reference values (carried forward, to be reproduced by private replay):**
  pooled A81 U 0.037037 (6/162), risk 0.012346 (1/81); B61 U 0.032787 (4/122),
  risk 0.016393 (1/61). Fold mean U: A81 [0.111111, 0.0, 0.0]; B61 [0.095238, 0.0, 0.0].
  Item false acceptance: A81 0.009259, B61 0.012295; accepted-set unsupported fraction:
  A81 0.5, B61 0.6.

## 4. Score-separation and tail quantities (protocol §8, N9.05)

Per policy, per population (DEV, original CAL, original TEST, B61, A81; canonical
S/C/X/I0 separately; X2 and DUP as separate diagnostics). Descriptive only; do not
treat overlapping populations as independent.

- **Score distribution**: n, zero count, unique values, mean, median, quantiles
  0.05 / 0.25 / 0.75 / 0.90 / 0.95 / 0.99, min, max. Specify the NumPy percentile
  method; use full precision. Report count of ties at thresholds. Include a, b, D
  and V stratification.
- **Cluster margins**: for each cluster, **Smin** = min S-item score, **Smax** = max
  S-item score, **Smean** = mean S-item score, **Z** = max non-S score, and margins
  **S_i − Z** for both supported items, and count of S_i > Z. Report the proportion
  of clusters with any positive local margin, both positive, none, and the empirical
  distributions. Distinguish within-cluster discrimination from global calibration
  ranking; a large local margin does not guarantee release under a global threshold.
- **AP / AUROC (S vs non-S)**: average precision and area under the ROC curve with
  positive class S, fixed tie handling, computed per population; plus S-vs-C and
  S-vs-X contrasts (diagnostic). These are score-ranking metrics, not verdict H1.
- **Score-reduction contrasts**: `simple − q`, `simple − s`, `s − q` on S vs non-S,
  with separate analysis of top non-S maxima. Count how often score penalties change
  the ranking of decisive non-S maxima.
- **High non-S tail**: count non-S items with score > 0.8 and ≥ 0.9 (exact thresholds).
  For those items record only cache attributes: condition, verdict, support/opposition
  values, D, number of sources/windows and polarity aggregated. Never infer the
  semantic reason from numbers alone. If text review is needed, use
  permission-controlled local inspection, no new human labels, no public text.
- **Policy overlap**: verify whether MRV and simple accept identical item IDs, not
  merely equal aggregate counts. Report symmetric difference size, supported/non-S
  overlap, Jaccard if union nonempty, exact tie cases. For the N8 report's "identical
  policies" claim, distinguish identical observed decisions from identical formulas
  or equal pooled metrics.

## 5. Thresholds (per design × fold × policy, from calibration clusters only)

- **λ_crc (CRC threshold)**: smallest candidate t in {0, 1} ∪ sorted unique Z such
  that `(# {z > t} + 1) / (n + 1) ≤ α` (α = 0.10). If no candidate is feasible or
  n = 0, return 1 (deterministic reject-all for scores in [0, 1]).
- **λ_cert (certification threshold)**: largest integer k in [0, n−1] with
  `scipy.stats.binom.cdf(k, n, α) ≤ δ_fold` (δ_fold = 0.05/3 unrounded);
  λ_cert = Z_sorted[n−k−1]. If no feasible k, λ_cert = 1 and the fold is flagged
  infeasible for nontrivial certification.
- **λ_final** = max(λ_crc, λ_cert). Thresholds are the only fold-fitted quantities;
  test scores never fit thresholds.
- **k** = the feasible exceedance count used by λ_cert (largest k with
  binom.cdf(k, n, α) ≤ δ_fold). At k = 0 and sufficient n, λ_final = max calibration Z.
  If no feasible k use λ = 1; zero support denominator is undefined, not zero.
  No floating rounding before comparison.
- **Feasibility (exact binomial CDF)**: α = .10, δ = .05/3: minimum n for k = 0 is 39,
  k = 1 is 58, k = 2 is 75, k = 3 is 91. At n = 54, CDF0 = .0033813919,
  CDF1 = .0236697434 > .0166667; n = 40, CDF0 = .0147808829; n = 41,
  CDF0 = .0133027946. These are mathematical values, not experiment outcomes.
  Verify independently with `scipy.stats.binom.cdf` and a direct stable binomial sum.
- **Strict release**: acceptance is `score > λ_final`; ties at the threshold are
  rejected exactly.
- **Threshold states** (distinguished, never conflated):
  - `threshold_feasible = False` (λ_final = 1): no nontrivial certification possible.
  - `FEASIBLE_THRESHOLD_ZERO_OBSERVED_UTILITY`: λ_final < 1 but observed U = 0.
  - A threshold below 1 does not establish positive observed U.
  - `threshold_feasible`, `threshold_below_one`, `observed_positive_U` and MRV
    superiority are four distinct statuses.
- **N8 reference λ values (to be reproduced)**: A81 fold 0 MRV λ_crc 0.704363,
  λ_cert 0.821432, λ_final 0.821432; B61 fold 0 MRV λ_crc 0.704363, λ_cert 0.821432,
  λ_final 0.821432. All N8 λ_crc lie in 0.644–0.761 and all N8 λ_final exceed 0.4.

## 6. Calibration counts (protocol §5.2 — naming correction)

`utils/crossfit.py::calibrate_and_validate` returns `cal_any_error_count = above_crc`
(line 180) — i.e. the count of calibration clusters whose Z exceeds λ_crc. That name
is ambiguous; N9 renames and splits it:

- **cal_any_error_count_crc** = #{calibration clusters with Z > λ_crc} (the original
  count, renamed). N8 values: A81 = 4, B61 = 3 in every fold (verified against
  `n8_fold_results.csv`).
- **cal_any_error_count_final** = #{calibration clusters with Z > λ_final}.
  **k = 0 rule: for k = 0 and strict >, final calibration exceedances MUST be zero**,
  because λ_final = max calibration Z at k = 0. A nonzero value at k = 0 signals a
  computation error.
- **cal_any_error_count_cert** = #{calibration clusters with Z > λ_cert}.
- CRC exceedances may be nonzero (N8 A81 4, B61 3); do not change thresholds solely
  to repair a label. Do not conflate the three counts in any table.

## 7. The q/s equivalence and the t > 0.4 condition (protocol §7.2)

**Amendment 4 (2026-12-09):** the equivalence argument is conditional, and the
condition is stated explicitly here.

- For any non-S *predicted verdict* (not gold):
  - If h < .4, simple ≤ a < .4.
  - If min(a, b) ≥ .7 (X verdict), simple ≤ 1·(1 − .7) = .3.
  - If a ≤ b (C verdict or tie), simple ≤ a·(1 − a) ≤ .25.
  - Thus on all V != S items, **s ≤ simple ≤ .4**.
- **Condition: for t > 0.4, {Z > t} and {Z_s > t} coincide cluster-wise**, because
  V != S items cannot exceed 0.4 while S-verdict items have s = q. Consequences that
  hold only under this condition: for any λ ≥ .4, q > λ iff s > λ; for any
  calibration set whose max q > .4, max s equals max q; at k = 0, if final thresholds
  are calibration maxima > .4, CRC cannot increase past the max when feasible, and
  the ungated (s) and gated (q) policies have identical final thresholds and identical
  release decisions for these particular folds.
- **Scope check:** all N8 λ_crc are 0.644–0.761 and all N8 λ_final exceed 0.4, so the
  condition holds for the N8 folds. **Verify numerically on every fold in the N9
  diagnostics** — the equivalence is an analytic prediction conditional on the cached
  formulas, not a measured N9 result. If q and s diverge unexpectedly, inspect the
  actual score lineage, precision, tie rule and verdict implementation before any
  interpretation.
- **Below the bound:** for q at .4 or lower the gate may matter; compare in the
  prespecified descriptive sweep (protocol §7.2). Continuous s may improve
  Brier/hinge on lower scores and MedHallu ranking; this does NOT imply it rescues
  N8 certified utility. Do not remove the four-state verdict from the framework
  without a separate approved method change.

## 8. Risk estimand versus accepted-set error (protocol §7.3)

- Cluster-level risk (the certified estimand) and the accepted-set unsupported
  fraction are different quantities; no implication of ≤ α follows from cluster-level
  risk without additional assumptions.
- **Amendment 5 (2026-12-09):** the protocol's counterexample (one cluster releasing
  ten unsupported items, no supported items released; empirical cluster risk 1%,
  accepted-set unsupported fraction 100%) is **generic mathematics only — an HC
  cluster has at most 8 non-S items, so it is not realizable within HC**. A realizable
  version uses 8: one cluster releases all eight of its non-S items and no supported
  items; empirical cluster risk 1%, accepted-set unsupported fraction 100%. The
  logical point is unchanged: low risk achieved by near-universal abstention is not
  a useful hallucination filter. Report both quantities; do not silently change the
  estimand. An additional selective-risk guarantee would be a different
  theorem/endpoint and requires a separate proposal amendment and independent
  validation, not a quick fix.

## 9. Certification bottleneck decomposition (protocol §9, N9.06)

For each frozen policy q/simple/s and both exact N8 fold designs, on calibration only,
separately:

1. λ = 0 (strict positive-score reference, not certified).
2. λ_crc with finite correction (# {Z > t} + 1)/(n + 1) ≤ α.
3. λ_cert using exact binomial CDF and δ_fold = .05/3.
4. λ_final = max(λ_crc, λ_cert).
5. λ = 1 reject-all control.

For each threshold evaluate the held-out fold using strict >, no gold used to select
release. Report: exact k, binomial CDF, feasibility, CRC and final exceedances,
threshold below one, observed U, **gap λ_final − λ_crc** and **utility loss
U_crc − U_final** (nonnegative by nesting), **risk change L_crc − L_final**,
coverage change and accepted-set unsupported fraction. CRC-only expected risk bound
under applicable exchangeability is not the high-probability order-statistic bound;
retrospective A81 cannot support unconditional inference. For s as an added
exploratory policy, the original 0.10 family applies to q/simple within design only;
its comparable nominal δ is not simultaneous control for three policies, two designs
or the sensitivity sweep. No family guarantee for post-hoc score selection.

`n9_threshold_decomposition.csv` rows: design, fold, policy, threshold_mode,
n_cal_eligible, n_test_eligible, k, alpha, delta, lambda_crc, lambda_cert, lambda_used,
cal_exceedances, n_S_total, n_S_accepted, n_nonS_total, n_nonS_accepted, n_total,
n_accepted, U, risk, coverage, item_FA, unsupported_fraction, scope,
assumption_status. Pooled rows weight cluster U/risk by valid denominators, item
counts by counts; no unweighted fold average on unequal B61. Include the fixed split
as reference if already verified, not a new primary result. Report the decomposition
without causal attribution claims about an unseen population.

## 10. Sensitivity grid and influence (protocol §10, N9.07)

- **Sensitivity cells**: α ∈ {.05, .10, .15, .20}, per-policy δ\* ∈ {.025, .05, .10},
  with δ_fold = δ\*/3. In each design and frozen q/simple/s evaluate 12 combinations
  (3 policies × 2 designs × 3 folds × 12 = 216 fold-policy cells; pooled 72). The
  original **.10/.05 cell is the reference cell**. All other cells are exploratory
  tradeoff descriptors, not alternatives to claim the original H2. They carry their
  own nominal per-design budgets for TWO original policies only; do not claim
  simultaneous coverage across the grid or added variants. Report infeasible cells
  even when there is no acceptance. No best-cell headline, no data-dependent pruning.
- **Feasibility planning counts** (arithmetic, not fabricated extra data): exact
  feasibility for n = 10, 20, 29, 36, 39, 40, 41, 46, 54, 58, 61, 75, 81, 91, 100.
  Any sample-size experiment that subsamples existing clusters is dependent and may
  not create a fresh population; keep out of the mandatory phase.
- **Influence (leave-one-out)**: for each fixed fold and q/simple, privately compute
  the top three calibration Z values, number tied at max, gap to second distinct and
  second rank. For each calibration cluster, remove exactly that cluster, recalculate
  the threshold using reduced n and original α/δ_fold, evaluate the same held-out
  clusters. Report aggregate range, median, max absolute threshold/utility changes,
  fraction of removals changing the threshold, and number infeasible. Show removal
  of the max cluster separately as *counterfactual sensitivity*, never an improved
  certified result. At n = 40, reduction to 39 remains k0-feasible; at 39 to 38 it
  would not. If ties, removing one may not affect the max. No test-sample deletion,
  no outlier-removal policy, no seed shopping. Do not claim influence proves causal
  semantic failure.
- **Risk–utility curve (descriptive / oracle)**: evaluate a prespecified threshold
  grid including 0, .05, .10, …, 1 and exact observed-score breakpoints (if using
  exact breakpoints, mark the TEST label-based curve strictly retrospective). Report
  risk, U, coverage and accepted-set unsupported fraction per threshold.
  Equal-risk comparisons using test labels are descriptive upper-envelope/oracle,
  never valid operating points. Keep actual calibration-derived threshold markers.
  Annotate the original .10 budget; no curve with pseudo-certification. Do not
  optimize any threshold on TEST.
- **Diagnostic resampling** (only if uncertainty is requested for descriptive
  contrasts): paired cluster-level diagnostic resampling, 2,000 pilot only for
  performance then 10,000 if required by lock, same shared fold draws and labels,
  not formal max-statistic CIs. Do not turn sensitivity into p-value search.

## 11. H1 / X2 scope and paired release/rejection (protocol §11, N9.08)

- **H1 (N7 canonical, historical)**: MRV − DeBERTa binary Macro-F1 +0.0441282408,
  95% CI [−0.0630419562, 0.1498663082], p_corrected 0.4129, NOT_ESTABLISHED. The
  proposal assigns X2 a role in H1 and D prevalence; N7 H1 canonical excludes X2.
  **H1 X2 scope**: before computing the extension, register the exact population —
  original TEST only; S, C, canonical X and optionally X2 mapped to X under an
  explicitly approved definition; I0 and DUP excluded. Count X2 by cluster and
  polarity from cache; do not assume equal representation; report missing X2 as
  design absence, not missing scores. Compare canonical MRV/DeBERTa and an
  X2-extended binary macro-F1 as labelled sensitivity, not a silent replacement of
  the original primary estimate. Report X2-only recall and D distribution (no F1
  for a single-label subset unless fixed labels and interpretation are explicitly
  defined). If scope remains ambiguous, output BLOCKED_SCOPE. All resampling
  question-cluster paired; use fixed label list, actual denominators, no tuning,
  preserve two X orders, document item weighting vs cluster weighting and report
  separate estimates if approved. No invented labels.
- **Paired release/rejection**: proposal states S released and X rejected, not score
  ranking or X verdict != S alone. Use each N8 policy's frozen fold threshold, match
  cluster/polarity and both X orders, strict > for S and ≤ for X; denominator all
  valid S–X pairs; report both **unconditional success** (S released AND X rejected)
  and **conditional on S released** (with its denominator; undefined if none). Report
  both orders. For the fixed split use the applicable frozen threshold and mark it
  historical diagnostic. Do not use a threshold chosen from TEST or claim a
  score-only comparator has verdict F1. Preserve the legacy score-drop statistic as
  distinct. Since the new H1 extension is after outcome access and the original scope
  is ambiguous, no new primary-family p by default. No automatic Holm completion.
  Output: `n9_h1_scope_and_pairs.csv` and `docs/N9_INFERENCE_LIMITATIONS.md`.

## 12. H2, Holm and H3a status carried into N9

- **H2 formal p = NA.** There is no formally valid H2 p-value (N8 locked decision (a)).
  Point estimate 0.0 in both designs; diagnostic bootstrap intervals A81 [0.0, 0.148],
  B61 [0.0, 0.131] (10,000 reps, empirical diagnostics only — not validated CIs for
  the nonregular max-threshold functional). H2 is NOT established. The fixed-split
  H2 p = 1.0 from N7 was never substituted and must never stand in for cross-fitted
  primary H2.
- **Holm: PENDING.** Primary family H1, H2, H3a (H3b outside). Components: H3a p
  0.2977 VALID; H1 MISSING (historical p 0.4129 is not a valid primary-family input
  under the locked rules); H2 MISSING (p = NA). Family status
  `PRIMARY_HOLM_PENDING_VALID_INPUTS`; adjusted p-values NA. Holm p-values only, no
  adjusted CIs. A conservative p = 1 placeholder sensitivity is a separately labelled
  conservative testing device only if approved — not recovered evidence. N9 does not
  need to generate it.
- **H3a joint p-values are nominal / approximate.** `utils/multiplicity.py::noninferiority_p_bootstrap`
  uses uncentered percentile-tail proportions (observed sampling bootstrap at the
  margin). This is not automatically a calibrated null p-value, particularly for
  discontinuous retention. Joint p = max of the two component p-values
  (intersection-union, never min). N8 values: SciFact joint p 0.2977 (supported NO),
  HealthFC joint p 0.0105 (supported YES). Label them nominal/approximate unless a
  justified inference method is validated; do not swap in a new p-value until a
  preapproved SAP and diagnostics establish suitability. Preserve point estimates and
  existing nominal intervals; no primary success.

## 13. Candidate refinement (protocol §12, N9.09–10 — conditional only)

- **Candidate r (discussion only, not preapproved or required)**:
  `r = s * max(a − b, 0)`. Deterministic, in [0, 1] (since s ∈ [0, 1] and
  max(a − b, 0) ∈ [0, 1]). **Range**: r ∈ [0, 1]; r = 0 whenever b ≥ a (no net
  support) and r ≤ s always, with equality only when a − b = 1 (i.e. a = 1, b = 0).
  **Monotonicity**: for fixed a, r is monotone nonincreasing as b increases and as D
  increases (through s), all else fixed; for fixed b and D, r is nondecreasing in a.
  It penalises weak net support, but may also reduce S scores and could fail when an
  incorrect non-S item has high a / low b; it is not known to improve rank separation.
  Confirm its theoretical reason using the observed error mode, not its TEST
  performance. If a different targeted candidate is warranted, register it INSTEAD,
  not in addition.
- **Gated candidate**: if the original veto is kept, define `r_gate = r * 1[V = S]`
  as the chosen policy (choose one in lock; no test comparison to select). Do not
  silently switch semantics. Note that ungating can permit release of a non-S
  predicted verdict at low thresholds; explicitly choose and approve whether the gate
  is retained, with interpretation.
- **Candidate rules**: new score must be deterministic, in [0, 1],
  answer/evidence-relative, strict release, no additional tuning on B61/A81. A
  formula with a negative factor or a post-hoc threshold is invalid. Keep the
  four-state verdict diagnostic separate. Do not assume independent windows from
  overlapping chunks; do not use number of documents as a gold proxy; do not use
  gold labels for inference.
- **Candidate replay**: only one optional candidate replay on known A81/B61 after
  review; label all as EXPLORATORY_POST_OUTCOME. Same folds, same original α/δ,
  exact same release calibration procedure. Comparators q and simple retained; if
  discussing simultaneous three-policy theoretical confidence, allocate a new budget
  prospectively for a future independent study; never relabel this adaptive replay as
  certified comparative success. Report all candidate outcomes, positive or negative;
  do not select it on existing test. **--candidate refuses unless separately locked.**

## 14. What can and cannot be claimed

- A81 is a retrospective reconstruction with selection overlap (DEV clusters used to
  select the scorer, MRV parameters and comparator); it cannot support unconditional
  certification or fresh confirmation. B61 is the main amended design — it is not the
  exact original H2 and cannot be relabelled preregistered confirmatory H2. A81 and
  B61 reused the same underlying HealthContradict data and overlap; do not treat them
  as independent replications.
- Sensitivity cells are exploratory tradeoff descriptors; no best-cell headline, no
  data-dependent pruning, no simultaneous coverage claim across the grid or added
  variants.
- A candidate (if any) is exploratory post-outcome, never certified comparative
  success. No clinical safety claim. No population equivalence from a zero estimate.
  No unconditional certification from retrospective data.
- An evidence-relative verifier is not a factual truth oracle.
