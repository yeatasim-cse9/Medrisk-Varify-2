# N11 — Mathematical Proofs (Theorems A–D)

MedRisk-Verify Phase 2, stage N11 (module E13). Companion to
`docs/N11_PROTOCOL.md` §6 and `utils/n11_theory.py`. All
statements are proved here from the protocol's mathematical
contract (§5); every numerical claim is verified by the N11
code and pinned by tests T11-01–T11-20. Nothing in this
document is an empirical claim about a real dataset.

Conventions (protocol §5): scores in [0, 1]; release is STRICT
`q > t`; a threshold of 1.0 is deterministic reject-all; a
cluster with no non-S item is ineligible for risk calibration
(never invent Z = 0); a cluster with no S item has undefined U
(reported explicitly, never silently 0.0). For a frozen policy
j and a complete cluster G:

- `Z_j(G) = max_{x in G: y(x) != S} q_j(x)` (cluster-max
  non-supported score),
- `L_j(G, t) = 1{Z_j(G) > t}` (cluster error indicator),
- `R_j(t) = P(L_j(G_new, t) = 1 | eligible, frozen development)`
  (true cluster risk at threshold t),
- `U_j(G, t) = mean_{x in G: y(x)=S} 1{q_j(x) > t}` (supported
  retention).

Risk budget alpha = 0.10; per-policy confidence error
delta* = 0.05; family delta_total = 0.10; three-fold
per-policy-fold delta = 0.05/3 (exact division, never rounded
before a decision). Calibration and future eligible clusters
are i.i.d. from the same target population, conditional on the
frozen policy and frozen development; dependence within a
cluster is arbitrary. A finite benchmark is not evidence of
i.i.d.; the scope is a hypothetical same-distribution stream,
not clinical safety and not distribution shift.

## Theorem A — Order-statistic certification

**Statement.** Let Z_1, ..., Z_n be i.i.d. in [0, 1], with
order statistics Z_(1) <= ... <= Z_(n). For alpha in (0, 1)
and delta in (0, 1), choose the largest integer k in [0, n-1]
with B(k; n, alpha) = P(Binomial(n, alpha) <= k) <= delta. If
no such k exists, set t_cert = 1. Otherwise set
t_cert = Z_(n-k). Then

```
P_cal(R(t_cert) > alpha) <= B(k; n, alpha) <= delta.
```

**Proof.** Let F_Z be the distribution function of a
calibration Z, and define t_alpha = inf{t : F_Z(t) >= 1 -
alpha}, the (1 - alpha)-quantile (with the convention
inf(empty) = 1). The true risk at a threshold t is
R(t) = P(Z > t) = 1 - F_Z(t). Hence R(t) > alpha if and only
if F_Z(t) < 1 - alpha, i.e. (for the quantile defined above)
t < t_alpha, up to the endpoint convention discussed below.

Failure of the certificate means R(t_cert) > alpha, hence
t_cert < t_alpha. Since t_cert = Z_(n-k) is the (k+1)-th
largest calibration value, t_cert < t_alpha implies that at
least n - k of the n independent calibration values are
strictly below t_alpha. Each such value is below t_alpha with
probability F_Z(t_alpha-) <= 1 - alpha (the left limit of F
at the quantile is at most 1 - alpha, by definition of the
infimum). The number of calibration values strictly below
t_alpha is therefore stochastically dominated by
Binomial(n, 1 - alpha) in the upper tail; equivalently, the
number of values at or above t_alpha is stochastically
dominated below by Binomial(n, alpha), and

```
P_cal(R(t_cert) > alpha)
  <= P(Binomial(n, alpha) <= k)
  = B(k; n, alpha) <= delta.
```

The first inequality is the binomial tail bound on the event
"at most k calibration values reach t_alpha". The last
inequality is the choice of k. ∎

**Remarks.**

- *Sharpness.* For continuous F_Z strictly increasing on its
  support, equality holds in the failure probability: via the
  probability integral transform, Z_i = F_Z^{-1}(U_i) with U_i
  i.i.d. uniform, and the failure event is exactly
  {Binomial(n, alpha) <= k}. Sharpness is claimed only within
  the fixed-score order-statistic family; no claim is made
  that this is universally optimal among all possible
  algorithms.
- *Atoms and ties.* With atoms, strict acceptance (`>`) is
  conservative: a calibration value exactly equal to t_alpha
  does not count as "below", so the bound above still holds
  with the left-limit argument. The endpoint must be stated
  explicitly in any implementation (see "Boundary and tie
  handling" below).
- *Reject-all.* At t_cert = 1, no score can strictly exceed
  the threshold (scores lie in [0, 1]), so R(1) = 0
  deterministically. This is the correct fallback when no k
  is feasible, and it is also the correct fallback for an
  empty calibration set (n = 0).
- *Invalidation.* Selecting k by looking at test outcomes
  invalidates the guarantee: the proof requires k to be fixed
  before the test clusters are examined (k is a function of
  n, alpha, delta only).

**Implementation.** `utils/n11_theory.py::cert_threshold`
computes the largest feasible k by scanning k = 0, ..., n-1
with `binom_cdf_checked` (SciPy `binom.cdf` cross-checked
against an independent recurrence to 1e-12, T11-01/T11-06).
`feasibility_table` recomputes the minimum-n table; the
values are asserted against the verified table (T11-02).

## Theorem B — Expected CRC and the final max rule

**Statement.** Let t_crc be the CRC candidate

```
t_crc = min { t in {0, 1} ∪ unique Z : (#{Z_i > t} + 1) / (n + 1) <= alpha },
```

or 1 if no candidate satisfies the inequality. Let
t_cert be the Theorem A threshold. Then the final threshold
t_final = max(t_crc, t_cert) preserves both guarantees: the
expected (marginal) CRC risk bound and the high-probability
order-statistic bound.

**Proof sketch.** The CRC guarantee is the conformal risk
control theorem of Angelopoulos et al. (ICLR 2024) for a
monotone, right-continuous, nonincreasing loss, applied to
complete cluster objects that are independent/exchangeable:
with the candidate rule above, the expected risk over a fresh
calibration draw and a fresh cluster satisfies E[R(t_crc)]
<= alpha. (The full CRC argument, including the
upper-bound/right-continuity/nonincreasing-loss checks, is in
Angelopoulos et al.; this protocol invokes it, it does not
re-prove it.) The order-statistic guarantee of Theorem A is
a high-probability statement about t_cert. Raising a
threshold can only decrease the true risk R(t) (R is
nonincreasing in t) and can only decrease the retained
utility U. Hence t_final >= t_cert implies
R(t_final) <= R(t_cert), so the Theorem A failure bound
P_cal(R(t_final) > alpha) <= P_cal(R(t_cert) > alpha) <=
delta is preserved; and t_final >= t_crc preserves the CRC
expected-risk bound by the same monotonicity. ∎

**What must not be confused.**

- The CRC guarantee is a *finite-sample marginal expected*
  risk over calibration + future data. Theorem A is a
  *high-probability* guarantee over the calibration draw.
  They are different statements; neither implies the other.
- CRC-only utility is not proof of simultaneous
  high-probability safety. In N8/N9 the CRC-only utility was
  large (B61 continuous_s CRC-only U = 42/122) while the
  final (max-rule) utility was small (4/122): the gap is the
  certification cost, and it must be reported, not hidden.
- *Dominance in the tested regime.* For k feasible and n
  fixed, whether t_cert dominates t_crc (t_cert >= t_crc)
  is checked exactly on the given calibration Z, not
  asserted universally (`crc_dominated_by_cert`, T11-13).
  In the N8 regime the certification threshold dominated:
  all lambda_crc were 0.644–0.761 and all lambda_final were
  0.821–0.961.

**Implementation.** `crc_threshold`, `cert_threshold`,
`calibrate_n11` in `utils/n11_theory.py`; regression against
`utils/certification.py::calibrate` and
`utils/crossfit.py::calibrate_and_validate` (T11-11/T11-12).
The historical functions are never modified.

## Theorem C — Rank invariance

**Statement.** Let f be strictly increasing on [0, 1], with
consistently transformed thresholds (including reject-all at
f(1) = 1 under the convention that the transformed score
range is re-normalised, or equivalently by comparing f(q) >
f(t) directly). Then f(Z_(r)) is the r-th order statistic of
f(Z), and with strict release, f(q) > f(t) if and only if
q > t. The order-statistic policy is invariant under f.

**Proof.** A strictly increasing f preserves order: for any
two values x < y, f(x) < f(y), and f(x) = f(y) implies x = y.
Hence sorting commutes with f: the sorted list of f(Z_i) is
f applied to the sorted list of Z_i, so the r-th order
statistics map. Strict release is preserved because the
inequality is preserved in both directions. The CRC candidate
rule is also rank-based (it depends only on counts #{Z_i >
t}), so with a correctly mapped lower endpoint it is
invariant too. ∎

**Consequences.** No monotone rescaling, sigmoid, or
temperature transform of the final scalar score alone
improves acceptance when recalibrated by the same ranks. A
score change must improve supported vs non-supported
ordering at the upper tail, or the calibration design must
change. Ties or non-strict clipping can change decisions and
must be analysed separately, not claimed as a benefit.
Counterexample CE-06 in `utils/n11_simulation.py` exhibits
the invariance on a synthetic Z list.

**Implementation.** `rank_invariance_check` (T11-14);
`apply_strictly_increasing` raises if f is not strictly
increasing on the given values.

## Theorem D — Frozen gate redundancy

**Statement.** With a, b, D in [0, 1], eta = 0, zeta = 1,
tau0 = 0.4, taux = 0.7, s = a(1 - b)(1 - D),
q = s * 1[V = S], where V is the frozen Phase 1 verdict rule
(`scripts/02_stance_and_profile_cache.py` in the frozen
Phase 1 reference): V = I if h = max(a, b) < tau0; V = X if
min(a, b) >= taux; V = S if a > b; V = C if b > a; V = I if
a = b. Then V != S implies s <= 0.4. For every threshold
t >= 0.4, strict release is identical under q and s.

**Proof by cases.** Let V != S.

- *Case h < 0.4.* Then a <= h < 0.4, and s <= a(1 - b)(1 - D)
  <= a < 0.4.
- *Case min(a, b) >= 0.7.* Then b >= 0.7, so
  s <= a(1 - b) <= 1 - b <= 0.3.
- *Case b >= a (with h >= 0.4 and min(a, b) < 0.7).*
  Then V is C (if b > a) or I (if a = b), and
  s <= a(1 - b) <= a(1 - a) <= 0.25 (the maximum of
  a(1 - a) on [0, 1] is 1/4 at a = 1/2).

In every branch s <= 0.4. Hence for any t >= 0.4, q > t
implies s > t (since q <= s and q = s when V = S), and
s > t implies V = S (otherwise s <= 0.4 <= t, contradicting
strict release), hence q = s > t. So the acceptance sets
coincide. ∎

**Consequences.**

- The verdict gate is NON-binding / redundant at operating
  thresholds: all N8 lambda_crc (0.644–0.761) and lambda_final
  (0.821–0.961) exceed 0.4, so q and s released exactly the
  same items in N8. The N9 report line 87 ("the verdict gate
  is binding at every operating threshold") is reversed; the
  correct statement is that the gate is non-binding/redundant
  at operating thresholds. This is recorded as a manuscript
  correction in `docs/N11_PROTOCOL.md` Amendment 3; the
  historical N9 report is not edited.
- Do not infer equality at low thresholds: below 0.4, q and s
  can differ (e.g. a = 0.3, b = 0.1 gives V = I, s = 0.27,
  q = 0; at t = 0.2, s releases and q does not — T11-17).
- The bound is sharp per branch: the three branch bounds are
  a (< 0.4), 1 - b (<= 0.3), and a(1 - a) (<= 0.25).
- General coefficients only if the penalties are bounded
  nonnegative and the verdict rule is unchanged.

**Implementation.** `verdict_branch`, `frozen_scores`,
`gate_bound_by_cases`, `gate_acceptance_above_bound`
(T11-16/T11-17). The case analysis was verified against the
Phase 1 `profile_q` source.

## D = 0 labelling (corrected)

N9 check (d) asserted "D == 0 iff n_unique_sources < 2" and
passed 810/810 on the cache. That is an EMPIRICAL cache
property, not a general theorem:

- *Theorem (one way):* n_unique_sources < 2 implies D = 0,
  because the second-largest of fewer than two values is 0
  by definition.
- *Converse (false in general):* two or more sources can
  have zero second-largest opposition. Counterexample: two
  sources with oppositions (0.0, 0.0) give D = 0 with
  n_unique_sources = 2.

In N11 the check is relabelled as a one-way theorem plus a
cache observation; the iff is never presented as a theorem
(`d_zero_one_way`, T11-18; protocol Amendment 4). Also
`a_gated` is gated a (a if V == S else 0), not ungated a.

## Exact feasibility table

Minimum calibration n for each k (alpha = 0.10), recomputed
by `feasibility_table` and asserted against the verified
values (T11-02). For k = 0 the closed form is
n >= ceil(log(delta)/log(1 - alpha)); for higher k the first
n with B(k; n, alpha) <= delta is found, with the previous n
verified to fail (T11-03). Delta is never rounded before a
decision.

| k | 3-fold separate (delta=.05/3) | single fixed pair (delta=.05) | joint-envelope fold (delta=.10/3) |
|---:|---:|---:|---:|
| 0 | 39 | 29 | 33 |
| 1 | 58 | 46 | 51 |
| 2 | 75 | 61 | 66 |
| 3 | 91 | 76 | 81 |
| 4 | 106 | 89 | 96 |
| 5 | 120 | 103 | 109 |

Boundary facts used by the design: at n = 54, delta =
.05/3, B(1) = 0.02367 > 0.01667, so k = 1 is rejected
(T11-04); at n = 46, delta = .05, B(1) = 0.04800 (accepted),
while at n = 45, B(1) = 0.05237 (rejected) (T11-05). A
three-fold balanced disjoint design needs at least 87 total
independent clusters for >= 58 calibration clusters each
(smallest calibration fold = floor(2N/3)); for k >= 2 at
calibration 75, balanced total >= 113. More clusters do not
guarantee more retained utility; they reduce sampling
conservatism and may reveal worse tails.

## Family budgets (D0–D3)

All budgets are exact divisions, never rounded before
decisions (`family_budgets`, `check_family_budgets`,
T11-19):

- **D0** (registered three-fold, separate per-policy
  thresholds): per-policy per-fold delta .05/3, 6 events,
  union bound 6 * (.05/3) = .10; per-policy across folds
  <= .05.
- **D1** (one frozen pair): per-policy delta .05, pair union
  <= .10; no per-fold multiplicity (one fixed deployed
  pair, not three crossfit thresholds).
- **D2** (joint envelope, theory-only comparator): at joint
  delta .10/3 in three folds the union bound gives joint
  failure <= .10, but the per-policy across-folds bound is
  only .10, NOT .05. D2 cannot replace D0/D1 if per-policy
  .05 is mandatory. At joint delta .05/3 it preserves the
  stronger per-policy family bound but may be more
  conservative. A common threshold can reduce utility; no
  benefit is promised.
- **D3** (deterministic unequal allocation, arithmetic only):
  per-policy fold budgets summing to .05, e.g. A81
  (.025, .0125, .0125) allows k = 1 for the first fold at
  n = 54 (B(1; 54, .10) = 0.02367 <= 0.025) and k = 0 for
  the others; B61 n = 40/41 cannot do k = 1 even at .05.
  This is an unequal-fold-confidence arithmetic sensitivity,
  not a confirmatory replacement; never select fold 0
  because it previously retained utility.

## Boundary and tie handling

- **Strict release.** Acceptance is `q > t`, never `>=`.
  A score exactly equal to the threshold is rejected. This
  matters at atoms: a calibration Z exactly equal to
  t_alpha does not count as "below" in Theorem A's proof.
- **Ties in Z.** With tied calibration values, the
  order-statistic threshold Z_(n-k) is still well defined
  (sorted list, index n-k-1). The CRC candidate set uses
  unique Z values plus {0, 1}; tied values do not create
  distinct candidates.
- **Verdict ties.** a = b gives V = I (not S), by the frozen
  branch order. At a = b = 0.4, h = 0.4 is not < tau0, and
  min = 0.4 < taux, so the tie branch returns I. At
  a = b = 0.7, min >= taux gives X.
- **Threshold exactly 0.4.** Theorem D gives identical
  q/s release for t >= 0.4 (strict > t, so t = 0.4 itself
  is included: s <= 0.4 means s > 0.4 is impossible for
  V != S).
- **Empty sets.** Empty calibration set -> reject all
  (t = 1). Empty non-S set -> cluster ineligible, never
  invent Z = 0. No S items -> U undefined, denominator
  reported separately.
- **D = 0 / D = 1.** D = 0 means no second-largest
  opposition; D = 1 means full opposition persistence.
  The gate bound uses s = a(1-b)(1-D) <= a(1-b), so the
  D = 0 case is the worst case for the bound.

## Literature

- Angelopoulos, A. N., Bates, S., Fisch, A., Lei, L., &
  Schuster, T. Conformal Risk Control. ICLR 2024. (CRC
  theorem invoked by Theorem B; monotone-loss, exchangeable
  cluster objects.)
- Angelopoulos, A. N., Bates, S., et al. Learn then Test:
  Calibrating Predictive Algorithms to Achieve Risk Control.
  arXiv:2110.01052. (D4: fixed-candidate exact lower-tail
  p = B(K; n, alpha); family-wise correction before
  choosing certified candidates.)
- Wilks, S. S. Determination of sample sizes for setting
  tolerance limits. Ann. Math. Statist. 1941. (Distribution-
  free one-sided order-statistic tolerance limits; the
  classical form of Theorem A.)
- Hoeffding, W. Probability inequalities for sums of bounded
  random variables. JASA 1963. (Bounded-variable inequality
  used for the §9 conditional inference: one-sided lower
  bound L = mean(D) - sqrt(2 log(1/eta) / m), two-sided
  radius sqrt(2 log(2/eta) / m), one-sided p =
  min(1, exp(-m max(mean(D), 0)^2 / 2)).)
