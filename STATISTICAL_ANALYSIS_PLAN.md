# Statistical Analysis Plan — N7

**Status: LOCKED — approved by the user 2026-12-08 23:05 +06.**
All three open decisions below were resolved as recorded and the
protocol was approved in full; no further approval is required
for N7 execution steps. Items marked DECIDED are locked for N7.
The script enforces this: all execution modes refuse while the
protocol is DRAFT, and run once it is LOCKED.

## DECIDED

- **Master seed**: 20261207. Randomness uses NumPy `Generator`
  with streams derived from the master seed via `SeedSequence`
  (`utils/bootstrap.py::make_rng`). Python's process-dependent
  built-in hash is never used to derive seeds. Each analysis has
  its own named stream (h1, h2, e5, h3a, ...).
- **Bootstrap repetitions**: legacy reproduction 2,000;
  corrected analysis 10,000 (proposed; the runtime requirement is
  established through dry runs — a larger count alone does not
  correct an invalid testing procedure).
- **Resampling unit**: the independent sampling unit —
  HealthContradict question-cluster, SciFact connected component,
  HealthFC recorded cluster, MedHallu truthful–hallucinated pair.
  Items inside a cluster are never resampled independently.
- **Pairing**: the same sampled cluster indices feed both policies
  in every replicate; a cluster drawn k times contributes k times.
  In the nested H2 bootstrap, calibration and test indices are
  sampled once per replicate and shared across policies.
- **Confidence level**: 0.95. **Significance level**: 0.05.
- **Hinge margin**: 0.20. **Frozen config**: β=0.0, γ=0.25,
  τ₀=0.4, τₓ=0.7, η=0.0, ζ=1.0.
- **H1 practical effect**: ≥0.03 (3 pp). **H2 practical effect**:
  ≥0.05 (5 pp). **H3a non-inferiority margin**: −0.02.
- **Holm family**: H1, H2, H3a (H3b is extended programme).
  Step-down adjustment, factors 3/2/1, monotonicity enforced, cap
  1.0. The final family declaration is PENDING until N8 (the
  cross-fitted primary H2 is NOT_RUN in N7; the fixed-split H2
  must never be substituted).
- **H3a null boundary**: H0: Δ ≤ −0.02. The non-inferiority
  p-value is computed at the margin, not at zero.
- **Calibration designs**: guide per-group (α Action 0.05 /
  General 0.15, δ\* 0.025), pooled sensitivity (α 0.10,
  δ\* 0.025), proposal pooled (α 0.10, δ\* 0.05). The proposal
  pooled design is the N7 bridge to N8.
- **Cross-fitting budget**: at n=54, α=0.10, the per-fold
  certification error is δ\*/3 ≈ 0.016667; k=1 is NOT feasible at
  that budget (regression test T38). N8 must implement the
  divided budget, not the unadjusted 0.05.
- **Undefined quantities**: reported as undefined (None), never
  silently 0.0. Undefined bootstrap replicates are counted
  (n_undefined_bootstrap) and reported, never silently filtered.
- **No test-set tuning, no retrospective model selection.** The
  model stays frozen even if a corrected objective suggests
  another configuration would have been selected.
- **No selective omission**: ties count as failures in strict
  paired accuracy; tie-excluded accuracy is a separate diagnostic.

## DECIDED AT LOCK (user approval 2026-12-08 23:05 +06)

### (a) H3a retention requirement interpretation — DECIDED: option 1

H3a is supported only if BOTH legs hold: (i) Macro-F1
non-inferiority at the −0.02 margin (non-inferiority p-value
computed at the margin, H0: Δ ≤ −0.02), AND (ii) the paired
evidence-consistent retention difference 95% CI excludes any
loss (lower limit ≥ 0). No retention-loss margin is invented —
this is the literal reading of the proposal's "does not reduce
retention". Options 2 (invented margin) and 3 (F1 leg alone)
were NOT chosen. If leg (ii) fails, H3a is
REANALYSED_OR_PARTIALLY_BLOCKED, with both legs disclosed. The
hypothesis-level procedure for the two-requirement combination
is therefore: H3a supported ⟺ (non-inferiority p < 0.05) AND
(retention CI lower limit ≥ 0); no combined p-value is
fabricated across the two legs.

### (b) CI method for corrected bootstrap intervals — DECIDED: percentile

Corrected bootstrap intervals are percentile intervals of the
paired bootstrap distribution, at 95%, prespecified for every
estimand family. BCa and bootstrap-t were considered and NOT
chosen for N7 (BCa needs a jackknife acceleration estimate
whose stability on degenerate U=0.0 / reject-all cases is
unproven; bootstrap-t needs per-replicate variance estimates
whose stability on discontinuous retention/threshold statistics
is unproven). The same percentile method is used for the legacy
reproduction comparison, where the original used percentile
intervals. A Holm-adjusted p-value does not convert an ordinary
95% CI into a multiplicity-adjusted interval.

### (c) Null-based p-value procedure for each endpoint — DECIDED: centered (Hall) bootstrap

For every primary endpoint (H1 Macro-F1 difference, H2
fixed-split retention difference, H3a Macro-F1 difference, E5
objective differences) the p-value is the centered (Hall)
bootstrap p-value implemented in
`utils/bootstrap.py::centered_bootstrap_p`: shift the
bootstrap distribution to be centred at 0, then
p = mean(|centred| ≥ |point estimate|). The original
uncentered `bootstrap_p_two_sided()` is preserved verbatim for
historical reproduction only and is never reported as the
corrected p-value. Studentized p-values were NOT chosen (paired
with the bootstrap-t CI rejected under (b)). Cluster-level
permutation is NOT used in N7: no exchangeability assumption
was approved, and `cluster_permutation_p` refuses to run
without one. Degenerate, discontinuous or undefined statistics
are treated explicitly. A finite Monte Carlo p-value is never
reported as literally zero (minimum 1/n_replicates).

## Analysis populations

- E1/E2/E5: HealthContradict canonical items (S/C/X/I0; X2 and
  duplicates excluded from the primary set), DEV/CAL/TEST/ALL.
- E3: SciFact (1,109 items) + HealthFC (750 items), native labels.
- E4: MedHallu 1,000 pairs / 2,000 answers.
- H1 primary population: TEST clusters (25 HealthContradict
  clusters).
- H2 fixed-split: CAL 36 clusters for calibration, TEST 25
  clusters for evaluation; cross-fitted primary H2 is N8.

## Reporting

Every contrast records: point estimate, CI limits, CI method,
confidence level, n_clusters, n_bootstrap, n_valid_bootstrap,
n_undefined_bootstrap, seed/stream, standard error, p-value,
p-value method, adjusted p-value where applicable,
analysis_scope (primary / secondary / retrospective), and status
(valid / provisional / undefined / blocked). The bootstrap
distribution is never silently filtered until a desired interval
is obtained.
