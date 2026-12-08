# Statistical Analysis Plan — N7

**Status: DRAFT — NOT LOCKED.**

This plan records the inference procedures for N7 (E6 + E7). Items
marked DECIDED are locked for N7. Items marked UNDECIDED are open
decisions that must be resolved, documented and approved before
`configs/n7_config.json` protocol_status may change to LOCKED and
before any corrected analysis runs. The script enforces this: all
execution modes refuse while the protocol is DRAFT.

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

## UNDECIDED — open decisions (must be resolved before lock)

### (a) H3a retention requirement interpretation — UNDECIDED

The proposal requires H3a to show Macro-F1 non-inferiority "and
no reduction in retention", but it specifies no permissible
retention-loss margin. N7 therefore cannot declare H3a supported
on the retention leg without an approved interpretation. Options
to be decided with the supervisor:

1. Retention difference CI must exclude any loss (lower limit ≥ 0).
2. A prespecified retention-loss margin (value to be justified,
   e.g. −0.02 by analogy with the F1 margin — not chosen here).
3. Retention reported descriptively only, with H3a declared on
   the F1 leg alone and the retention result disclosed.

Until one is chosen and recorded, H3a status is
REANALYSED_OR_PARTIALLY_BLOCKED and the hypothesis-level testing
procedure for the two-requirement combination is not final.

### (b) CI method for corrected bootstrap intervals — UNDECIDED

Current candidate (implemented, not locked): percentile intervals
of the paired bootstrap distribution. Alternatives to be evaluated
against the simulation checks (S6) before lock:

1. Percentile (candidate).
2. Bias-corrected and accelerated (BCa) — needs a jackknife
   acceleration estimate per estimand; stability must be checked
   on the degenerate cases (U=0.0, reject-all).
3. Studentized (bootstrap-t) — needs a per-replicate variance
   estimate; stability must be checked on discontinuous
   statistics (retention, certification thresholds).

The choice must be prespecified per estimand family before the
corrected run, and the same method must be used for the legacy
reproduction comparison where the original used percentile
intervals. A Holm-adjusted p-value does not convert an ordinary
95% CI into a multiplicity-adjusted interval.

### (c) Null-based p-value procedure for each endpoint — UNDECIDED

The original `bootstrap_p_two_sided()` (twice the smaller
fraction of uncentered bootstrap estimates on either side of
zero) is preserved verbatim for historical reproduction only. It
is a rough bootstrap significance approximation, not a calibrated
null-based test. Candidates to be validated against synthetic
null cases (S6) before lock:

1. Centered (Hall) bootstrap p-value — implemented as a
   candidate in `utils/bootstrap.py::centered_bootstrap_p`:
   shift the bootstrap distribution to be centred at 0, then
   p = mean(|centred| ≥ |point estimate|).
2. Studentized bootstrap p-value (paired with the bootstrap-t CI
   if that is chosen under (b)).
3. Cluster-level permutation — only where exchangeability of the
   paired differences under the null is justified and documented
   (`utils/bootstrap.py::cluster_permutation_p` refuses to run
   without an explicit `assume_exchangeable=True`).

Per-endpoint assignment (H1 Macro-F1 difference, H2 retention
difference, H3a Macro-F1 difference, E5 objective differences)
must be prespecified. Degenerate, discontinuous or undefined
statistics are treated explicitly. A finite Monte Carlo p-value
is never reported as literally zero (minimum 1/n_replicates).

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
