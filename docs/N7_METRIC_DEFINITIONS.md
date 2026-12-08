# N7 Metric Definitions — Legacy and Corrected Estimands

All definitions are implemented in `utils/metrics.py`,
`utils/certification.py` and `utils/bootstrap.py`. The legacy
definition is reproduced first, exactly as implemented in Phase 1,
including its known defects; the corrected definition is a separate
result. A methodological correction is never recorded as an
ordinary reproduction discrepancy.

## E1 — Conflict discrimination

Population: canonical HealthContradict items (S/C/X/I0; X2 and
duplicate controls excluded), splits DEV/CAL/TEST/ALL.

- **Binary Macro-F1**: conflict (X) vs single-stance (S/C/I0).
  Two-class Macro-F1 over {conflict, single-stance}.
- **Four-state Macro-F1**: Macro-F1 over {S, C, X, I}, where gold
  I0 and verdict I both denote the indeterminate state.
- **Brier loss**: mean (q − y)² with y=1 for S, 0 otherwise.
- **Hinge loss**: mean over matched S–X pairs (same cluster_id +
  proposed_answer) of max(0, 0.20 − q(S) + q(X)).
- **Paired objective**: Brier + hinge.
- **Score-based S–X rejection**: fraction of matched pairs with
  q(X) < q(S).
- **Verdict-based X rejection**: fraction of gold-X items whose
  verdict is X.
- Score-only comparators (simple, hard-gate) have NO verdict F1;
  no verdict is assigned to fill the gap.

Reference (TEST, recorded): MRV 0.574645 / 0.503079 / 0.200995;
DeBERTa 0.530516 / 0.506970 / 0.368500; joint prior 0.333333 /
0.363438 / 0.641031; joint raw 0.333333 / 0.187848 / 0.608653;
simple objective 0.278045; hard-gate objective 0.480418.

## E2 — Cluster-level risk and utility

For an eligible cluster G (has ≥1 non-supported item):

- Z(G) = max{q_i : i in G, y_i != S}
- L_λ(G) = 1{Z(G) > λ} (empirical cluster loss)
- U_λ(G) = mean over S items of 1{q_i > λ} (retention)

Release rule: release x iff q(x) > λ_final (STRICT inequality; a
score exactly equal to the threshold is rejected). λ_final = 1.0
is deterministic reject-all.

Calibration (verbatim from Phase 1, Appendix A):
- λ_crc: smallest candidate t with (#{Z > t} + 1)/(n + 1) ≤ α.
- λ_cert: order statistic from feasible k = {j : BinomCDF(j, n, α)
  ≤ δ\*}, λ_cert = Z_sorted[n − max(k) − 1]; 1.0 if no feasible k.
- λ_final = max(λ_crc, λ_cert).

Designs: guide per-group (α Action 0.05 / General 0.15, δ\* 0.025);
pooled sensitivity (α 0.10, δ\* 0.025); proposal pooled (α 0.10,
δ\* 0.05) — the N7 bridge to N8.

Where a denominator is zero the quantity is undefined (None),
never silently 0.0. A zero accepted-set error fraction with zero
accepted items is undefined, not evidence of zero error.

Reference (proposal-pooled): SciFact MRV U=0.436544 risk 0.083333,
DeBERTa U=0.382263 risk 0.053030; HealthFC MRV U=0.735294 risk
0.083333, DeBERTa U=0.544118 risk 0.128205; HealthContradict MRV
and simple U=0.0.

## E3 — Native-label verification

Three-way Macro-F1 over {SUPPORTS, REFUTES, NOT_ENOUGH_INFO},
plus per-class F1, NEI recall, support AUPRC and X prediction
rate where defined. MiniCheck is a binary-support baseline that
never predicts REFUTES; that limitation is retained in the
interpretation (its REFUTES F1 is 0 by construction).

Reference (TEST): SciFact MRV 0.647915, DeBERTa 0.534112,
MiniCheck 0.454695; HealthFC MRV 0.605838, DeBERTa 0.505685,
MiniCheck 0.501589.

## E4 — MedHallu

Pair-aware analysis on 1,000 pairs (2,000 answers). Positive label
for ranking metrics is the truthful answer.

- AUPRC: threshold-grouped average precision (sklearn-compatible).
- AUROC: Mann-Whitney U with ties counting 0.5.
- Strict paired accuracy: truthful score > hallucinated score;
  ties (including 0.0 == 0.0) count as failures.
- Tie-excluded paired accuracy is a separate diagnostic only.

Reference: MRV AUPRC 0.564583, AUROC 0.576678, strict paired
accuracy 0.253; Qwen joint 0.571527 / 0.597853 / 0.600; MiniCheck
0.624328 / 0.650698 / 0.659. Zero-tie fraction 0.658 (658/1000).

## E5 — Ablations (paired objective, corrected)

Frozen config: β=0.0, γ=0.25, τ₀=0.4, τₓ=0.7, η=0.0, ζ=1.0;
hinge margin 0.20.

Variants recomputed from cached window primitives: frozen (must
reproduce the cache), no_qualifier (γ=0), no_k (η=0; degenerate —
frozen η is already 0, so an identical output is not evidence the
k penalty is generally useless), no_persistence (ζ=0). Score-only
variants read from the cache: hard_gate (q_hard_gate), continuous
(s).

**Three modes** (`utils/metrics.py::paired_objective`):
- `legacy` — one hinge pair per (cluster, answer) group; if two X
  orders exist the LAST in input order overwrites the first (the
  original defect, reproduced faithfully).
- `multiplicity_corrected` — same pair set as legacy, but
  per-cluster sufficient statistics (brier_sum, brier_count,
  hinge_sum, hinge_pair_count) are aggregated with sampled
  multiplicity, so bootstrap resampling does not collapse
  duplicate clusters.
- `both_orders` — every (S, X) combination inside a group is a
  separate hinge pair; both X document orders are preserved.

The original TEST population has 50 cluster–polarity groups and
100 canonical X items — different denominators, never conflated.

Reference (TEST objectives): frozen 0.200995, no_qualifier
0.231647, no_persistence 0.280555, hard_gate 0.480418, continuous
0.183251. Continuous scoring performed better than frozen MRV on
this recorded objective; the corrected analysis must preserve that
finding if reproduced. The original model remains frozen — no
reselection after observing corrected test metrics.

## H2 — Nested bootstrap (corrected)

Per replicate: sample calibration indices ONCE and test indices
ONCE, shared across policies; re-estimate both policies'
thresholds on the shared calibration sample; evaluate both on the
shared test sample; record the paired retention difference. For
per-group designs, sampling is stratified within group but shared
across policies within each group. Diagnostics: feasibility
frequency, reject-all frequency, positive-retention frequency,
threshold distributions. A bootstrap replicate satisfying the
finite-sample certification calculation is not a new independent
risk guarantee.

## Hypothesis testing

- H1: paired cluster bootstrap on TEST clusters, MRV vs DeBERTa,
  binary Macro-F1 primary.
- H2: fixed-split statistics reanalysed in N7; the cross-fitted
  primary endpoint is NOT_RUN until N8.
- H3a: paired component bootstrap on SciFact/HealthFC 3-way
  Macro-F1; non-inferiority at margin −0.02, with the null
  boundary AT the margin (H0: Δ ≤ −0.02). A zero-margin
  superiority p-value is never substituted.
- Holm: step-down adjustment over the H1/H2/H3a family, factors 3,
  2, 1 with cumulative monotonicity and cap 1.0. The final family
  is PENDING_N8. A Holm-adjusted p-value does not convert an
  ordinary 95% CI into an adjusted interval.

## Rounding and tolerances

Six-decimal published metrics: agreement after applying the
original rounding convention, allowing only a prespecified small
floating-point tolerance (1e-6). Counts must match exactly.
Full numerical precision is kept internally; early rounding is a
defect, not a convention.
