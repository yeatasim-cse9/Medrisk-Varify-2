# N9 Inference Limitations

**Date: 2026-12-09**
**Status: DRAFT — companion to `docs/N9_PROTOCOL.md` (§11, N9.08) and
`docs/N9_METRIC_DEFINITIONS.md`. Updated after the run with the actual outcomes;
until then this is the limitation register the protocol requires.**

N9 is a root-cause analysis of an already-observed negative result (N8: paired
difference 0.0 in both designs). Every limitation below binds the interpretation of
N9 outputs. Nothing in N9 converts a retrospective diagnostic into confirmatory
evidence.

## 1. H2: no formally valid p-value

- **H2 formal p = NA.** There is no formally valid H2 p-value (N8 locked decision
  (a)). The point estimate is 0.0 in both designs; the joint-fold bootstrap intervals
  (A81 [0.0, 0.148], B61 [0.0, 0.131], 10,000 reps) are empirical diagnostics only —
  not validated confidence intervals for the nonregular max-threshold functional.
- The fixed-split H2 p = 1.0 from N7 was never substituted and must never stand in for
  cross-fitted primary H2.
- **No population equivalence from a zero estimate.** A point estimate of 0.0 with a
  diagnostic interval starting at 0.0 is not evidence that the policies are equivalent
  in the population; the intervals extend to 0.148 (A81) and 0.131 (B61). Equivalence
  would require a prespecified equivalence margin and a valid test, neither of which
  exists here.

## 2. Holm: pending, no family-wide conclusion

- Primary Holm family: H1, H2, H3a (H3b outside). Components: H3a p 0.2977 VALID;
  H1 MISSING (historical p 0.4129 is not a valid primary-family input under the locked
  rules); H2 MISSING (p = NA). Family status `PRIMARY_HOLM_PENDING_VALID_INPUTS`;
  adjusted p-values NA.
- Holm p-values only, no adjusted CIs. A conservative p = 1 placeholder sensitivity is
  a separately labelled conservative testing device only if approved — not recovered
  evidence. N9 does not need to generate it, and generating it would not complete the
  family.
- **No final family-wide conclusion is declared in N9.**

## 3. H3a joint p-values are nominal / approximate

- `utils/multiplicity.py::noninferiority_p_bootstrap` uses uncentered percentile-tail
  proportions (observed sampling bootstrap at the margin). This is not automatically
  a calibrated null p-value, particularly for discontinuous retention. Max of two
  valid one-sided p-values is an intersection-union test, but the validity of each
  input must be established.
- N8 joint values (SciFact 0.2977, HealthFC 0.0105) are preserved as **nominal /
  approximate** unless a justified inference method is validated. Do not swap in a new
  p-value until a preapproved SAP and diagnostics establish suitability. Preserve point
  estimates and existing nominal intervals; no primary success.
- H3a remains only partially supported (SciFact primary NOT supported, HealthFC
  secondary supported), exactly as in N7/N8.

## 4. H1 X2 scope

- N7 H1 canonical (+0.0441282408, 95% CI [−0.063042, 0.149866], p_corrected 0.4129,
  NOT_ESTABLISHED) excludes X2. The pinned proposal assigns X2 a role in H1 and D
  prevalence, so the canonical-only p is not automatically proposal-aligned.
- Any X2-extended H1 estimate produced in N9.08 is a **labelled sensitivity**, computed
  after outcome access with an originally ambiguous scope. It does not silently replace
  the original primary estimate, and it carries **no new primary-family p by default**.
  If the scope remains ambiguous, N9.08 outputs BLOCKED_SCOPE.
- The four-state H1 (−0.0039, p 0.9342) is likewise historical.

## 5. A81 retrospective + B61 amended: not independent replications

- A81 includes 20 scorer/parameter/comparator selection clusters; B61 excludes them,
  but its outcomes are now known. Both designs reused the same underlying
  HealthContradict data and overlap; **do not treat them as independent replications**.
- A81 is a retrospective reconstruction with selection overlap — no unconditional
  certification or fresh confirmation claim. B61 is the main amended design — it is
  not the exact original H2 and cannot be relabelled preregistered confirmatory H2.
- Any N9 refinement informed by these outcomes is **exploratory, even if coefficients
  are subsequently selected only on original DEV**. A new protocol lock cannot make
  B61 an unseen test.

## 6. Power: BLOCKED by design

- The DEV-only power diagnostic is **BLOCKED_POWER_DESIGN for both designs**. The
  original DEV power diagnostic was not reproduced in N8; no invented power estimate,
  and no power estimate from observed N8 test results. N9 retains the block; no
  post-hoc observed-power calculation.
- With only 61 development-disjoint clusters, three-fold calibration cannot attain
  58 per fold (the minimum n for k = 1 at δ_fold = 0.05/3). Larger calibration sets
  need additional independent clusters or a different preapproved design, not
  oversampling or treating variants as independent.

## 7. Sensitivity cells are exploratory

- The 12-cell α × δ\* grid (α ∈ {.05, .10, .15, .20}, δ\* ∈ {.025, .05, .10}) is a
  prespecified descriptive sweep. The original .10/.05 cell is the reference cell.
- All other cells are exploratory tradeoff descriptors, not alternatives to claim the
  original H2. They carry their own nominal per-design budgets for TWO original
  policies only; **do not claim simultaneous coverage across the grid or added
  variants**. No best-cell headline, no data-dependent pruning, no selection of a
  winning cell.
- The risk–utility envelope is a descriptive upper-envelope/oracle: equal-risk
  comparisons using test labels are never valid operating points. Do not optimize any
  threshold on TEST.
- Influence (leave-one-out) results are counterfactual sensitivity, never an improved
  certified result and never proof of causal semantic failure. No test-sample deletion,
  no outlier-removal policy, no seed shopping.

## 8. Candidate (if any): exploratory post-outcome, never certified success

- The N9.09 decision point may register at most one targeted candidate (e.g.
  r = s·max(a−b, 0)), and only after the N9.01–N9.08 evidence is reviewed. The
  candidate is **not preapproved** by this protocol.
- Any candidate replay (N9.10) is labelled **EXPLORATORY_POST_OUTCOME** on known
  A81/B61 data. It is never certified comparative success, even if it looks better
  than q/simple on these folds — the data were already seen when the candidate was
  chosen. If three-policy simultaneous confidence is ever discussed, a new budget
  must be allocated prospectively for a future independent study.
- A later independent evaluation requires a separately registered suitable annotated
  benchmark with comparable conflict/evidence targets, provenance checks, licence,
  genuine fresh holdout, separate selection/cal/test roles, and sample-size
  feasibility. If no suitable benchmark exists, the outcome is BLOCKED, not invented
  synthetic labels.
- No new human annotation, no patient recruitment, no GPU use authorized for the
  candidate in this protocol.

## 9. No clinical safety claim

- Support is evidence-relative, not medical truth. An evidence-relative verifier is
  not a factual truth oracle.
- Cluster-level risk control on HealthContradict is a benchmark property of the frozen
  policies on this population. It implies nothing about clinical safety, truth,
  out-of-distribution behaviour, or universal hallucination detection.
- Low risk achieved by near-universal abstention is not a useful hallucination filter
  (see the §7.3 estimand note in `docs/N9_METRIC_DEFINITIONS.md`).

## 10. Retrospective data and selection lineage

- All existing CAL/TEST data have already been scored and analyzed in Phase 1 and N7.
  N9 reuses the same frozen caches; it adds no fresh evaluation population.
- The N8 synthetic checks (1/200 exceedance, 50/50 coverage) are small descriptive
  checks, not proof of theorems or bootstrap validity.
- The q/s high-threshold equivalence (§7.2) is a mathematical consequence of the
  frozen definitions that still requires cache verification; it is an analytic
  prediction conditional on the cached formulas, not a measured N9 result.
- Do not publish raw text, item-level scores, per-cluster predictions, or individual
  bootstrap records that risk disclosure. Public aggregate results and content hashes
  only.
