# N11 — Prospective Calibration Plan (D1)

MedRisk-Verify Phase 2, stage N11 (module E13). Companion to
`docs/N11_PROTOCOL.md` §7/§9 and `docs/N11_MATHEMATICAL_PROOFS.md`.
This plan is written with **no real-data access and no score
evaluation at this stage**: only metadata, literature, and
rights checks are in scope for the dataset question. Nothing
here claims that a dataset exists or has enough eligible
components until that is verified.

## 1. Primary recommendation: D1

**D1 — one frozen independent calibration set, one untouched
test set, two separate policies** (frozen MRV q vs frozen
simple a(1-b)), is the primary prospective recommendation.

- A single pair of thresholds is selected on one eligible
  calibration set; each policy delta = .05, pair union <=
  .10. No per-fold multiplicity, because there is one fixed
  deployed pair, not three crossfit thresholds.
- Same alpha (.10), same per-policy and family budgets as
  the original study; different design and estimand (one
  calibrated pair's conditional test utility versus the
  crossfit procedure of D0). Proof by Theorems A/B and the
  union bound; no dependence assumption between the two
  policies beyond i.i.d. clusters.
- D1 should first compare frozen MRV q vs frozen simple
  a(1-b), **not** a candidate selected by N9 outcomes.
  Additional candidate scores require a separate approved
  development protocol and untouched data, and multiplicity
  accounting for extra certified policies. The N9 candidate
  r = s·max(a-b, 0) remains NOT_RUN; no new candidate is
  registered here.
- This is a **proposed amendment, not the original
  preregistered H2**. D1 must never be retroactively called
  the original confirmatory H2.
- **Do not split the previously seen B61 into 46/15 and
  call it independent.** That split, if ever explored under
  separate approval, is retrospective and underpowered for
  many effects. B61's outcomes are known; no lock can make
  it an unseen test.

## 2. Feasibility criteria (all must be met)

A fresh dataset is feasible for D1 only if **all** of the
following hold:

1. **Independent.** No HealthContradict DEV/CAL/TEST reuse
   as new confirmation. No same-questions-with-new-variants
   counted as independent n. No SciFact/HealthFC pooling
   merely to inflate HC n. Calibration and test must be
   independent of all score design and model selection
   (including the N7/N8/N9 development lineage).
2. **Labelled.** Supported, contradicted, conflicting, and
   insufficient labels — or a defensible, independently
   specified mapping to them. No automatic label invention.
   New labels must support task alignment and source
   provenance.
3. **Grouped.** Connected-component grouping over
   question/source/document hashes and duplicates, so that
   the eligible unit is the cluster, not the item.
   Pretraining and semantic overlap limits must be
   separately disclosed.
4. **Licensed and permitted.** Author/supervisor permissions,
   licence, and access terms verified; prior exposure of the
   model and of the researchers disclosed. Aggregate-only
   reporting.
5. **Large enough.** Calibration: n >= 46 for k >= 1 at
   delta = .05 (B(1; 46, .10) = 0.04800); preferred planning
   target >= 76 for k >= 3 if obtainable, potentially >=
   103 for k >= 5. Test: sized by the §9 power design
   below, locked before looking at new labels or scores.
   The planning target must be fixed without using new
   labels/scores. Both the calibration eligibility
   denominator and the supported-test denominator must be
   reported; the unit is eligible calibration clusters, not
   items.
6. **Domain-defined.** A new independent target population
   may differ from HealthContradict. Define the domain and
   the conditional guarantee explicitly; make no transfer
   claim to another population.

If any criterion cannot be met, record
`BLOCKED_FRESH_CALIBRATION` and use the stop-and-report
path. Do not relax the target to win, and do not invent n.

## 3. Dataset verdict

**TO BE DETERMINED.**

No dataset is claimed to exist, and no dataset is claimed
to have enough eligible components. The verdict is to be
determined by the run's metadata / literature / rights
checks (protocol §9): identify whether an existing
independent, licensed, labelled biomedical claim-evidence
conflict dataset can supply enough connected components,
without collecting new annotations (0% new human
annotation, 100% public data, Kaggle-only compute).

This section must be filled by a verified check, not by
assertion: name the dataset, its licence and access terms,
its label schema and mapping, its connected-component
counts (eligible calibration clusters and supported test
clusters), its overlap analysis against HealthContradict
and against the models' pretraining exposure, and the
permission record. Until that check exists, the N11
decision's dataset verdict stays TO_BE_DETERMINED and gate
N11-G22 stays BLOCKED (explicitly, not as a failure of the
mathematics).

## 4. Conditional inference (§9)

Given independent held-out clusters with S, define the
paired difference D_i = U_MRV(G_i) - U_simple(G_i) in
[-1, 1]. Conditional on the frozen calibration and i.i.d.
test clusters in the target supported population, mean(D)
estimates the conditional utility gain.

- **One-sided lower bound** (Hoeffding, eta = .05):
  L = mean(D) - sqrt(2 log(1/eta) / m), clipped to [-1, 1].
- **Two-sided interval radius**:
  sqrt(2 log(2/eta) / m).
- **Formal one-sided p** (if a test of positive gain is
  needed): p = min(1, exp(-m max(mean(D), 0)^2 / 2)) under
  the null mean(D) <= 0.
- **Practical target +0.05:** require point >= .05 AND
  lower bound > 0 under a separately locked analysis. Do not
  change the original success criteria. A formal test of
  gain > .05 subtracts .05 in the null — a distinct and
  stronger claim.
- If a two-sided interval and one-sided tests are both used,
  label their roles and allocate confidence appropriately.
- Conditional inference on fixed thresholds does **not**
  resolve the original crossfit H2. It is valid for bounded
  paired cluster outcomes, conservative, includes degenerate
  cases, and is conditional on thresholds — not a CI
  integrating calibration-procedure variability.
- Use m independent clusters with defined U under both
  policies; missing scores are not silently excluded;
  predeclare eligibility and missing-data rules.
- If a tighter empirical Bernstein or exact multinomial
  method is adopted, prove its assumptions and validity in
  a new SAP rather than selecting it after results.

**Conservatism, illustrated.** At eta = .05 and observed
mean .05, a conservative one-sided lower bound > 0 needs
m > 2 log(20)/.05^2 ≈ 2397. A two-sided radius < .05 needs
m > 2 log(40)/.05^2 ≈ 2952. These numbers illustrate bound
conservatism, not a universal sample size; practical power
planning must use prespecified synthetic effect
distributions, not observed N8 test effects.

## 5. Prospective power design (§9)

Simulate D_i in {-1, -0.5, 0, 0.5, 1} for two-S clusters,
with prespecified mean gaps 0, .03, .05, .10 and multiple
variances (feasible discrete probability vectors,
constructed exactly and verified for actual mean and
variance — `utils/n11_simulation.py::discrete_d_distribution`).

- n_test candidates: [25, 50, 100, 200, 400, 800, 1600,
  2400, 3200]; 10,000 trials per cell.
- Power of the **chosen valid procedure** under its actual
  null/alternative, with exact MC binomial intervals:
  (a) point >= .05 AND one-sided Hoeffding lower bound > 0;
  (b) one-sided Hoeffding p < .05.
- Distinguish the point >= .05 criterion, the positivity
  test, and the risk-certification probability.
- **Power at a true gap exactly .05 for a requirement
  estimate >= .05 may be around one half asymptotically**
  under symmetric sampling, not automatically >= .8. Do not
  promise 80% joint success at the boundary.
- Include conservative design sizing and sensitivity; lock
  the target sample size and data scope before looking at
  new labels or scores. If power is inadequate, report
  underpowered rather than relaxing the target.
- Do not fabricate a DEV-only original power estimate.
  Power diagnostics remain BLOCKED_POWER_DESIGN for the
  historical data by design.

The power table is generated from
`results/n11/<run_id>/n11_prospective_power.csv` (LaTeX:
`tables/n11/<run_id>/n11_power.tex`); the curves are
figure 5 (`fig_n11_05_power_curves.pdf`).

## 6. What this plan does not do

- It does not repair the historical Holm family. The
  original formal family remains incomplete: Holm is
  `INCOMPLETE_VALID_INPUTS` (historical PENDING_N8),
  adjusted p NA. Report nominal H3a components and the
  historical H1 unless independently justified.
- It does not create a new formal p by halving, centering,
  or rounding a tail without a justified testing method and
  preregistered scope. The N8 percentile-tail p-values are
  not automatically valid, especially with a recalibrated
  nonregular threshold.
- If any new confirmatory hypothesis family arises, it must
  be registered prospectively, including alpha and
  multiplicity, before new data.
- H1 canonical remains +0.044128, CI [-.06304, .14987],
  nominal historical p .4129 (not established). The N9 X2
  extension (MRV 0.585389 vs DeBERTa 0.532687) is
  descriptive. No H1 positive claim.
- H3a: NI margin -.02; SciFact primary not supported;
  HealthFC secondary nominally satisfies both legs;
  intersection-union max is valid only if both component
  tests are valid.
- H3b remains not established; blocked N6 schemas remain
  separate, deferred until needed.
- No final 10/10 or superiority claim.

## 7. Decision and next stages

The N11 decision (protocol §14) is one of
PROSPECTIVE_DESIGN_READY_FOR_REVIEW /
BLOCKED_FRESH_CALIBRATION /
MATHEMATICAL_REFINEMENT_NOT_JUSTIFIED /
TARGETED_SCORE_REFINEMENT_REVIEW /
IMPLEMENTATION_BLOCKED. The decision is a proposal for
human review (`human_review_required: True`); it never
authorizes real-data work by itself.

If a valid and feasible D1 is approved, a subsequent N13
can be **one** independent focused validation of frozen
MRV vs simple at the same guarantee, optionally with a
targeted N10 component analysis only if needed to explain
ranking. N12 robustness is conditional on the same
mechanism, not unrelated tasks. N14 independent audit and
N15 manuscript are required. If no feasible fresh design
exists, stop with limitations rather than prolonging
experiments. E10 window inference, N10, and N12 remain
deferred unless separately justified. No GPU until a
specific required inference is approved.
