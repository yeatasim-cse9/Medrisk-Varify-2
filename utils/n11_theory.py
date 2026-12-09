"""N11 theory helpers (E13 / N11.04–N11.05, N11.08).

Theorem A (order-statistic certification), Theorem B (CRC +
final max rule), Theorem C (rank invariance), Theorem D (frozen
gate bound by cases), exact feasibility, family budgets
(D0–D4), Hoeffding conditional inference (§9), and the
fold-registry public view (counts/hashes only — never ID lists).

All functions here are pure mathematics on synthetic or
aggregate inputs. Nothing here reads real data, downloads
anything, or touches a secret. The reference calibration
implementation is compared against the historical
``utils/certification.py::calibrate`` in regression tests
(T11-11–T11-15); the historical function is never modified.

Conventions (protocol §5): scores in [0, 1]; release is STRICT
``q > t``; a threshold of 1.0 is deterministic reject-all; an
empty non-S set makes a cluster ineligible for risk calibration
(never invent Z = 0); a cluster with no S items has undefined U
(reported explicitly, never silently 0.0).
"""

from __future__ import annotations

import hashlib
import math

from scipy.stats import binom

# --- Exact binomial CDF -----------------------------------------------
# Two independent implementations of P(Binomial(n, alpha) <= k):
# scipy (primary) and a direct recurrence (cross-check, T11-06).
# They must agree to 1e-12 on every grid cell; any disagreement is
# an implementation failure, not a tolerance question.


def binom_cdf(k: int, n: int, alpha: float) -> float:
    """P(Binomial(n, alpha) <= k) via scipy."""
    if n < 0 or k < 0:
        raise ValueError("n and k must be non-negative")
    if k >= n:
        return 1.0
    return float(binom.cdf(k, n, alpha))


def binom_cdf_recurrence(k: int, n: int, alpha: float) -> float:
    """P(Binomial(n, alpha) <= k) by direct recurrence on the
    probability mass function. Independent of scipy: P(0) =
    (1-alpha)^n, P(j+1) = P(j) * (n-j)/(j+1) * alpha/(1-alpha)."""
    if n < 0 or k < 0:
        raise ValueError("n and k must be non-negative")
    if k >= n:
        return 1.0
    if alpha <= 0.0:
        return 1.0
    if alpha >= 1.0:
        return 0.0
    p0 = (1.0 - alpha) ** n
    total = p0
    pj = p0
    for j in range(0, min(k, n - 1)):
        pj = pj * (n - j) / (j + 1) * alpha / (1.0 - alpha)
        total += pj
    return float(total)


def binom_cdf_checked(k: int, n: int, alpha: float,
                      tol: float = 1e-12) -> float:
    """Binomial CDF with the independent cross-check. Raises
    ArithmeticError if the two implementations disagree."""
    a = binom_cdf(k, n, alpha)
    b = binom_cdf_recurrence(k, n, alpha)
    if abs(a - b) > tol:
        raise ArithmeticError(
            f"binom.cdf implementations disagree at k={k}, n={n}, "
            f"alpha={alpha}: scipy={a!r} recurrence={b!r}")
    return a


# --- Theorem A: order-statistic certification --------------------------
# Largest k in [0, n-1] with B(k; n, alpha) <= delta. If none
# exists, t_cert = 1 (reject all). Otherwise t_cert = Z_(n-k),
# the (n-k)-th order statistic (1-indexed), i.e. the (k+1)-th
# largest calibration Z. Failure probability <= B(k) <= delta.


def feasible_ks(n: int, alpha: float, delta: float) -> list:
    """All k in [0, n-1] with B(k; n, alpha) <= delta."""
    if n <= 0:
        return []
    return [k for k in range(n)
            if binom_cdf_checked(k, n, alpha) <= delta]


def max_feasible_k(n: int, alpha: float, delta: float):
    """Largest feasible k, or None when no k in [0, n-1] works."""
    ks = feasible_ks(n, alpha, delta)
    return max(ks) if ks else None


def min_n_for_k(k: int, alpha: float, delta: float,
                n_max: int = 10000) -> int:
    """Smallest n with B(k; n, alpha) <= delta. Asserts the
    previous n fails (the boundary is exact, not approximate)."""
    for n in range(k + 1, n_max + 1):
        if binom_cdf_checked(k, n, alpha) <= delta:
            assert binom_cdf_checked(k, n - 1, alpha) > delta, (
                f"min-n boundary not tight at k={k}, n={n}")
            return n
    raise ValueError(f"no feasible n <= {n_max} for k={k}")


def min_n_k0_formula(alpha: float, delta: float) -> int:
    """Closed form for k = 0: n >= log(delta)/log(1-alpha)."""
    return int(math.ceil(math.log(delta) / math.log(1.0 - alpha)))


def cert_threshold(z_values, alpha: float, delta: float) -> dict:
    """Order-statistic certification threshold (Theorem A).

    Returns {lam_cert, k, failure_bound, n, reject_all}. ``k`` is
    the largest feasible order; ``failure_bound`` is B(k; n,
    alpha) <= delta. Strict release: a score exactly equal to
    lam_cert is rejected. Empty calibration set -> reject all.
    """
    z = sorted(float(v) for v in z_values)
    n = len(z)
    if n == 0:
        return {"lam_cert": 1.0, "k": None, "failure_bound": 0.0,
                "n": 0, "reject_all": True}
    for v in z:
        if not (0.0 <= v <= 1.0):
            raise ValueError(f"calibration Z out of [0, 1]: {v!r}")
    k = max_feasible_k(n, alpha, delta)
    if k is None:
        return {"lam_cert": 1.0, "k": None,
                "failure_bound": None, "n": n, "reject_all": True}
    # Z_(n-k): 1-indexed order statistic; index n-k-1 in 0-based.
    lam = z[n - k - 1]
    return {"lam_cert": lam, "k": k,
            "failure_bound": binom_cdf_checked(k, n, alpha),
            "n": n, "reject_all": False}


def crc_threshold(z_values, alpha: float) -> dict:
    """CRC candidate (Theorem B): smallest t in {0, 1} U unique Z
    with (#{Z > t} + 1) / (n + 1) <= alpha, else 1.0."""
    z = sorted(float(v) for v in z_values)
    n = len(z)
    if n == 0:
        return {"lam_crc": 1.0, "n": 0, "reject_all": True}
    for v in z:
        if not (0.0 <= v <= 1.0):
            raise ValueError(f"calibration Z out of [0, 1]: {v!r}")
    candidates = sorted({0.0, 1.0} | set(z))
    for t in candidates:
        if (sum(1 for v in z if v > t) + 1) / (n + 1) <= alpha:
            return {"lam_crc": t, "n": n, "reject_all": False}
    return {"lam_crc": 1.0, "n": n, "reject_all": True}


def calibrate_n11(z_values, alpha: float, delta: float) -> dict:
    """Reference calibration: (lam_crc, lam_cert, lam_final) with
    lam_final = max(lam_crc, lam_cert). Must agree exactly with
    utils.certification.calibrate (regression T11-11)."""
    crc = crc_threshold(z_values, alpha)
    cert = cert_threshold(z_values, alpha, delta)
    return {"lam_crc": crc["lam_crc"],
            "lam_cert": cert["lam_cert"],
            "lam_final": max(crc["lam_crc"], cert["lam_cert"]),
            "k": cert["k"],
            "failure_bound": cert["failure_bound"],
            "n": cert["n"]}


def check_calibrate_matches_certification(z_values, alpha: float,
                                          delta: float) -> dict:
    """Compare the N11 reference calibration against the
    historical utils/certification.py::calibrate on the same
    inputs. Returns {match, n11, historical}. Never modifies
    the historical function."""
    from utils import certification as cert_mod

    n11 = calibrate_n11(z_values, alpha, delta)
    hist = cert_mod.calibrate(list(z_values), alpha, delta)
    match = (n11["lam_crc"] == hist[0]
             and n11["lam_cert"] == hist[1]
             and n11["lam_final"] == hist[2])
    return {"match": match, "n11": n11, "historical": hist}


def fast_final_threshold(z_values, alpha: float, delta: float,
                         k=None) -> float:
    """Vectorised equivalent of calibrate_n11()['lam_final'] for
    a precomputed k (the largest feasible order for this
    (n, alpha, delta)). The simulation loop calls this with the
    k computed once per cell via max_feasible_k; it returns
    exactly the same value as calibrate_n11 (pinned by
    regression test T11-15). Pass k=None to compute it (slow
    path, used by tests)."""
    import numpy as np

    z = np.asarray(sorted(float(v) for v in z_values), dtype=float)
    n = len(z)
    if n == 0:
        return 1.0
    if k is None:
        k = max_feasible_k(n, alpha, delta)
    lam_cert = 1.0 if k is None else float(z[n - k - 1])
    candidates = np.unique(np.concatenate(
        ([0.0, 1.0], z)))
    above = n - np.searchsorted(z, candidates, side="right")
    ok = (above + 1) / (n + 1) <= alpha
    lam_crc = float(candidates[ok][0]) if ok.any() else 1.0
    return max(lam_crc, lam_cert)


# --- Exact feasibility table (protocol §6) -----------------------------
# Columns: 3-fold separate (delta = .05/3), single fixed pair
# (delta = .05), joint-envelope fold (delta = .10/3, diagnostic
# only — a different marginal contract). Values verified against
# SciPy on 2026-12-09; the table is recomputed here, never
# hard-coded, and the tests assert the verified values.

FEASIBILITY_DELTAS = {
    "three_fold_separate": 0.05 / 3.0,
    "single_fixed_pair": 0.05,
    "joint_envelope_fold": 0.10 / 3.0,
}

VERIFIED_FEASIBILITY = {
    # k: (three_fold_separate, single_fixed_pair,
    #     joint_envelope_fold)
    0: (39, 29, 33),
    1: (58, 46, 51),
    2: (75, 61, 66),
    3: (91, 76, 81),
    4: (106, 89, 96),
    5: (120, 103, 109),
}


def feasibility_table(k_max: int = 5, alpha: float = 0.10) -> list:
    """Rows {k, three_fold_separate, single_fixed_pair,
    joint_envelope_fold} of minimum calibration n for each k.
    Each entry is the first n with B(k; n, alpha) <= delta, with
    the previous n verified to fail."""
    rows = []
    for k in range(k_max + 1):
        row = {"k": k}
        for name, delta in FEASIBILITY_DELTAS.items():
            row[name] = min_n_for_k(k, alpha, delta)
        rows.append(row)
    return rows


def balanced_total_for_cal(cal_n: int, folds: int = 3) -> int:
    """Smallest total N such that the smallest calibration fold
    (2 of 3 folds) has at least cal_n clusters: smallest cal =
    floor(2N/3). E.g. cal 58 -> N 87; cal 75 -> N 113."""
    n = cal_n
    while (2 * n) // folds < cal_n:
        n += 1
    return n


# --- Theorem B: CRC vs cert dominance in the tested regime -------------
def crc_dominated_by_cert(z_values, alpha: float,
                          delta: float) -> dict:
    """Check whether lam_cert >= lam_crc on these calibration Z
    (cert dominates CRC in the tested regime). Returns the two
    thresholds and the dominance verdict. This is a check on the
    given regime, not a universal claim."""
    cal = calibrate_n11(z_values, alpha, delta)
    return {"lam_crc": cal["lam_crc"],
            "lam_cert": cal["lam_cert"],
            "lam_final": cal["lam_final"],
            "cert_dominates": cal["lam_cert"] >= cal["lam_crc"],
            "k": cal["k"]}


# --- Theorem C: rank invariance ----------------------------------------
def apply_strictly_increasing(f, values):
    """Apply a strictly increasing transform f to a list of
    scores. Raises if f is not strictly increasing on the
    given values (checked pairwise on the sorted values)."""
    vals = sorted(float(v) for v in values)
    mapped = [float(f(v)) for v in vals]
    for a, b in zip(mapped, mapped[1:]):
        if not b > a:
            raise ValueError(
                "transform is not strictly increasing on the "
                f"given values: {a!r} !< {b!r}")
    return mapped


def rank_invariance_check(z_values, thresholds, f) -> dict:
    """Theorem C: for a strictly increasing f, the order
    statistics map (f(Z_(r)) is the r-th order statistic of
    f(Z)) and strict-release acceptance is identical:
    f(q) > f(t) iff q > t. Returns {order_statistics_map,
    acceptance_identical, n_checked}."""
    z = sorted(float(v) for v in z_values)
    fz = apply_strictly_increasing(f, z)
    n = len(z)
    order_ok = True
    for r in range(n):
        if fz[r] != float(f(z[r])):
            order_ok = False
    # Acceptance: compare q > t vs f(q) > f(t) over a grid of
    # (q, t) pairs drawn from the values themselves.
    checked = 0
    identical = True
    for q in z:
        for t in thresholds:
            checked += 1
            if (float(f(q)) > float(f(t))) != (q > t):
                identical = False
    return {"order_statistics_map": order_ok,
            "acceptance_identical": identical,
            "n_checked": checked}


# --- Theorem D: frozen gate bound by cases ------------------------------
# Phase 1 profile_q verdict rule (scripts/02_stance_and_profile_
# cache.py, frozen reference): h = max(a, b); verdict I if
# h < tau0 (0.4); X if min(a, b) >= taux (0.7); S if a > b;
# C if b > a; I if a == b. Score s = a(1-b)(1-D) at eta = 0,
# zeta = 1; q = s * 1[V == S]. Theorem D: V != S implies
# s <= 0.4 in every branch.

TAU0 = 0.4
TAUX = 0.7


def verdict_branch(a: float, b: float) -> str:
    """Frozen verdict rule, branch order as implemented in
    Phase 1. Returns one of 'I', 'X', 'S', 'C'."""
    h = max(a, b)
    if h < TAU0:
        return "I"
    if min(a, b) >= TAUX:
        return "X"
    if a > b:
        return "S"
    if b > a:
        return "C"
    return "I"  # a == b


def frozen_scores(a: float, b: float, d: float) -> dict:
    """Frozen score construction at eta = 0, zeta = 1:
    s = a(1-b)(1-D), q = s * 1[V == S]."""
    if not (0.0 <= a <= 1.0 and 0.0 <= b <= 1.0
            and 0.0 <= d <= 1.0):
        raise ValueError("a, b, D must lie in [0, 1]")
    s = a * (1.0 - b) * (1.0 - d)
    v = verdict_branch(a, b)
    q = s if v == "S" else 0.0
    return {"a": a, "b": b, "D": d, "V": v, "s": s, "q": q}


def gate_bound_by_cases(a: float, b: float, d: float) -> dict:
    """Theorem D case analysis. For V != S, s <= 0.4 in every
    branch:
      h < 0.4        -> s <= a < 0.4
      min(a, b) >= 0.7 -> s <= 1 - b <= 0.3
      b >= a (C or tie I) -> s <= a(1-a) <= 0.25
    Returns {V, s, q, bound, bound_holds, branch}. The bound is
    the sharp per-branch upper bound on s."""
    out = frozen_scores(a, b, d)
    v, s = out["V"], out["s"]
    if v == "S":
        return {**out, "bound": None, "bound_holds": True,
                "branch": "S (gate active, no bound claimed)"}
    h = max(a, b)
    if h < TAU0:
        bound, branch = a, "h<tau0: s<=a<0.4"
    elif min(a, b) >= TAUX:
        bound, branch = 1.0 - b, "min>=taux: s<=1-b<=0.3"
    else:
        bound, branch = a * (1.0 - a), "b>=a: s<=a(1-a)<=0.25"
    return {**out, "bound": bound, "bound_holds": s <= bound + 1e-12,
            "branch": branch}


def gate_acceptance_above_bound(a: float, b: float, d: float,
                                t: float) -> dict:
    """For a threshold t >= 0.4, q and s release identically
    (strict release). Below 0.4 they can differ; the function
    reports the fact instead of hiding it."""
    out = frozen_scores(a, b, d)
    q_rel = out["q"] > t
    s_rel = out["s"] > t
    return {"t": t, "q_release": q_rel, "s_release": s_rel,
            "identical": q_rel == s_rel,
            "above_bound": t >= TAU0}


def d_zero_one_way(n_unique_sources: int, d: float) -> dict:
    """D = 0 labelling, corrected (protocol §2 item 3 / N11
    Amendment 4). Theorem (one way): n_unique_sources < 2
    implies D = 0, because the second-largest of fewer than
    two values is 0 by definition. The converse is FALSE in
    general: two or more sources can have zero second-largest
    opposition. Returns {implication_holds, converse_counterexample}.
    The converse counterexample is exhibited explicitly:
    two sources with opposition (0.0, 0.0) give D = 0."""
    implication = (d == 0.0) if n_unique_sources < 2 else None
    converse_counterexample = {
        "n_unique_sources": 2,
        "oppositions": [0.0, 0.0],
        "D": 0.0,
        "note": "two sources, second-largest opposition 0: "
                "D == 0 with n_unique_sources >= 2, so the "
                "converse of the N9 iff is false",
    }
    return {"implication_holds": implication,
            "converse_counterexample": converse_counterexample}


# --- Family budgets (D0–D3) ---------------------------------------------
# All budgets are exact divisions, never rounded before decisions.

def family_budgets() -> dict:
    """The four budget contracts (protocol §6–§7).
    D0: 3-fold, per-policy per-fold delta .05/3, 6 events <= .10.
    D1: one frozen pair, per-policy delta .05, pair union <= .10.
    D2: joint envelope, common threshold, union loss.
    D3: deterministic unequal allocation, per-policy fold sum .05.
    """
    return {
        "D0": {
            "description": "registered three-fold, separate "
                           "per-policy thresholds",
            "per_policy_fold_delta": 0.05 / 3.0,
            "per_policy_total": 0.05,
            "family_total": 0.10,
            "n_events": 6,
            "union_bound": 6 * (0.05 / 3.0),
        },
        "D1": {
            "description": "one frozen independent calibration "
                           "set, one untouched test set, two "
                           "separate policies",
            "per_policy_delta": 0.05,
            "family_total": 0.10,
            "n_events": 2,
            "union_bound": 2 * 0.05,
        },
        "D2": {
            "description": "joint envelope, common threshold, "
                           "union loss (theory-only comparator)",
            "joint_delta_three_fold": 0.10 / 3.0,
            "joint_delta_strong": 0.05 / 3.0,
            "per_policy_bound_at_joint_010_over_3": 0.10,
            "note": "per-policy across folds bound is only .10, "
                    "NOT .05, at joint delta .10/3",
        },
        "D3": {
            "description": "deterministic unequal allocation "
                           "(arithmetic only)",
            "example_allocation_A81": (0.025, 0.0125, 0.0125),
            "allocation_sum": 0.025 + 0.0125 + 0.0125,
            "per_policy_total": 0.05,
        },
    }


def check_family_budgets() -> dict:
    """Validate every budget contract arithmetically. Returns
    {all_valid, checks}. A failed check is an implementation
    error, not a design choice."""
    b = family_budgets()
    checks = {
        "D0_union_le_family": b["D0"]["union_bound"] <= 0.10 + 1e-15,
        "D0_per_policy_sum": abs(
            3 * b["D0"]["per_policy_fold_delta"] - 0.05) < 1e-15,
        "D1_union_le_family": b["D1"]["union_bound"] <= 0.10 + 1e-15,
        "D3_allocation_sum": abs(
            b["D3"]["allocation_sum"] - 0.05) < 1e-15,
        "D3_first_fold_k1_at_n54": (
            binom_cdf_checked(1, 54, 0.10) <= 0.025
            and binom_cdf_checked(1, 54, 0.10) > 0.05 / 3.0),
        "D3_other_folds_k0_at_n54": (
            binom_cdf_checked(0, 54, 0.10) <= 0.0125),
        "D3_B61_no_k1_even_at_05": (
            binom_cdf_checked(1, 40, 0.10) > 0.05
            and binom_cdf_checked(1, 41, 0.10) > 0.05),
    }
    return {"all_valid": all(checks.values()), "checks": checks}


def joint_union_z(z_policy_1, z_policy_2):
    """D2 joint envelope: Z_union = max(Z_1, Z_2) per cluster.
    A common threshold calibrated on Z_union controls the union
    loss, hence each policy's risk, but at a different (joint)
    budget contract — see family_budgets()['D2']."""
    if len(z_policy_1) != len(z_policy_2):
        raise ValueError("policy Z lists must have equal length")
    return [max(a, b) for a, b in zip(z_policy_1, z_policy_2)]


# --- Hoeffding conditional inference (protocol §9) -----------------------
# Paired D_i = U_MRV(G_i) - U_simple(G_i) in [-1, 1], conditional
# on frozen thresholds and i.i.d. test clusters. One-sided lower
# bound L = mean(D) - sqrt(2 log(1/eta) / m), clipped to [-1, 1].
# Two-sided radius sqrt(2 log(2/eta) / m). Formal one-sided p =
# min(1, exp(-m max(mean(D), 0)^2 / 2)) under null mean <= 0.


def hoeffding_lower_bound(mean_d: float, m: int,
                          eta: float = 0.05) -> float:
    """One-sided Hoeffding lower bound on mean paired gain,
    clipped to [-1, 1]."""
    if m <= 0:
        raise ValueError("m must be positive")
    if not 0.0 < eta < 1.0:
        raise ValueError("eta must lie in (0, 1)")
    radius = math.sqrt(2.0 * math.log(1.0 / eta) / m)
    return max(-1.0, min(1.0, mean_d - radius))


def hoeffding_two_sided_radius(m: int, eta: float = 0.05) -> float:
    """Two-sided Hoeffding interval half-width."""
    if m <= 0:
        raise ValueError("m must be positive")
    if not 0.0 < eta < 1.0:
        raise ValueError("eta must lie in (0, 1)")
    return math.sqrt(2.0 * math.log(2.0 / eta) / m)


def hoeffding_p_value(mean_d: float, m: int) -> float:
    """One-sided Hoeffding p-value for H0: mean(D) <= 0."""
    if m <= 0:
        raise ValueError("m must be positive")
    return min(1.0, math.exp(-m * max(mean_d, 0.0) ** 2 / 2.0))


def hoeffding_min_m_one_sided(eta: float, gap: float) -> float:
    """m needed for the one-sided lower bound to exceed 0 when
    the observed mean equals ``gap``: m > 2 ln(1/eta) / gap^2.
    At eta = .05, gap = .05: about 2397 (protocol §9)."""
    return 2.0 * math.log(1.0 / eta) / gap ** 2


def hoeffding_min_m_two_sided(eta: float, radius: float) -> float:
    """m needed for the two-sided radius to fall below
    ``radius``: m > 2 ln(2/eta) / radius^2. At eta = .05,
    radius = .05: about 2952 (protocol §9)."""
    return 2.0 * math.log(2.0 / eta) / radius ** 2


def hoeffding_gain_criteria(mean_d: float, m: int,
                            eta: float = 0.05,
                            target: float = 0.05) -> dict:
    """Practical success criteria (§9): point estimate >= target
    AND one-sided lower bound > 0. Both must hold; the point
    criterion alone is not a success."""
    lower = hoeffding_lower_bound(mean_d, m, eta)
    return {"mean_d": mean_d, "m": m, "eta": eta, "target": target,
            "lower_bound": lower,
            "point_meets_target": mean_d >= target,
            "lower_above_zero": lower > 0.0,
            "success": mean_d >= target and lower > 0.0}


# --- Bootstrap-max degeneracy (§8.3) -------------------------------------
def bootstrap_max_prob(n: int) -> float:
    """P*(M* = M) for the n-out-of-n bootstrap maximum of a
    continuous sample with a unique max: 1 - (1 - 1/n)^n.
    Approaches 1 - 1/e ≈ 0.632 as n grows. The bootstrap cannot
    produce M* > M, so ordinary percentile intervals for the
    maximum are not validated confidence intervals."""
    if n <= 0:
        raise ValueError("n must be positive")
    return 1.0 - (1.0 - 1.0 / n) ** n


# --- Fold-registry public view (Amendment 8) -----------------------------
# A fold registry may contain cluster ID lists internally (the N9
# manifest does, despite its "private" prose). Any public view
# must contain counts and hashes only. This function strips ID
# lists and refuses to return a view that still contains one.

ID_LIST_KEYS = ("cluster_ids", "clusters", "ids", "members",
                "fold_ids", "test_ids", "calibration_ids")


def fold_registry_public_view(registry: dict) -> dict:
    """Public view of a fold registry: counts and hashes only.
    Raises ValueError if any ID list survives the strip (fail
    closed — never publish an ID list)."""
    if not isinstance(registry, dict):
        raise ValueError("registry must be a mapping")
    view = {}
    for key, value in registry.items():
        low = key.lower()
        if any(tok in low for tok in ("id", "member", "cluster")) \
                and isinstance(value, (list, tuple, set)):
            # Any list under an ID-ish key is an ID list: drop it
            # and record that it was dropped, never its contents.
            view[f"{key}_withheld"] = "ID_LIST_WITHHELD"
            continue
        if isinstance(value, dict):
            view[key] = fold_registry_public_view(value)
        elif isinstance(value, (list, tuple)):
            # A list of non-ID scalars (e.g. fold sizes) is safe
            # only if it contains no strings that look like IDs.
            if any(isinstance(v, str) for v in value):
                view[f"{key}_withheld"] = "ID_LIST_WITHHELD"
            else:
                view[key] = list(value)
        else:
            view[key] = value
    # Fail closed: no withheld marker may leak a list, and no
    # remaining value may be an ID list.
    for key, value in view.items():
        if isinstance(value, (list, tuple, set)) and any(
                isinstance(v, str) for v in value):
            raise ValueError(
                f"public view still contains an ID list under "
                f"{key!r}")
    return view


def sha256_text(text: str) -> str:
    """SHA-256 of a UTF-8 string (seed derivation / registry
    hashing)."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()
