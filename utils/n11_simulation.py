"""N11 simulation helpers (E13 / N11.06–N11.09).

Synthetic clusters only — no real data, no item-level scores, no
fitted parameters. The toy model is an oracle-labelled generative
scenario, NOT a deployable algorithm and NOT fitted to A81/B61
outputs: the grid, seeds, scenarios, n, metrics and analysis code
are frozen before execution (protocol §8).

Toy cluster model (§8.2): each synthetic question cluster has
2 S and 8 non-S items. One shared H ~ Normal(0, 1) per cluster
and independent eps_i ~ Normal(0, 1) per item. Per item two
latent logits (support / opposition) share H; the frozen
score construction of Theorem D applies with D = 0 (single
source), so s = a(1 - b) and q = s * 1[V == S]. Policies:
  simple:       a0(1 - b0) from base logits;
  continuous_s: a1(1 - b1) from adjusted logits (non-S support
                reduced by gamma, S support reduced by epsilon);
  mrv (q):      continuous_s gated by the frozen verdict rule.
Scenarios (registry, §8.2): identical, improved ordering,
adverse support cost, rare tail contamination, tie/saturation,
stronger dependence, distribution shift. The shift scenario is
deliberately outside the guarantee.

Distribution-free checks (§8.1), the bootstrap-max diagnostic
(§8.3), analytic counterexamples (§8.4) and the prospective
power design (§9) live here too. Every function records its
denominators; nothing here claims a medical result from a
simulation.
"""

from __future__ import annotations

import hashlib
import math

import numpy as np
from scipy.stats import beta as beta_dist
from scipy.stats import binom as binom_dist
from scipy.stats import norm as norm_dist

from utils import n11_theory as th

MASTER_SEED = 20261207

# --- Named deterministic RNG streams -------------------------------------
# Stable SHA-256 derivation: the same (master seed, stream name)
# always gives the same stream, on any machine. Streams are
# independent by construction; calibration and evaluation streams
# are never shared within a single D1 trial.


def stream_seed(master_seed: int, stream_name: str) -> int:
    """32-bit stream seed derived from (master_seed, name)."""
    digest = hashlib.sha256(stream_name.encode("utf-8")).digest()
    return (int.from_bytes(digest[:4], "little") + int(master_seed)) \
        % (2 ** 32)


def named_stream(master_seed: int, stream_name: str):
    """np.random.Generator for one named stream."""
    seq = np.random.SeedSequence(
        [int(master_seed),
         int.from_bytes(hashlib.sha256(
             stream_name.encode("utf-8")).digest()[:4], "little")])
    return np.random.default_rng(seq)


def sigmoid(x):
    return 1.0 / (1.0 + math.exp(-x)) if abs(x) < 700 else (
        0.0 if x < 0 else 1.0)


# --- Synthetic cluster model (§8.2) ---------------------------------------
# Scenario registry: (gamma, epsilon, h_coef, contamination_p,
# contamination_value, round_decimals, shift_mu_n).
# gamma: non-S support-logit reduction for the MRV branch.
# epsilon: S support-logit cost for the MRV branch.

SCENARIOS = {
    "identical": {
        "gamma": 0.0, "epsilon": 0.0, "h_coef": 0.7,
        "contamination_p": 0.0, "contamination_value": 0.98,
        "round_decimals": None, "shift_mu_n": 0.0,
        "description": "identical policies (gamma=0, epsilon=0)",
    },
    "improved_ordering": {
        "gamma": 0.4, "epsilon": 0.05, "h_coef": 0.7,
        "contamination_p": 0.0, "contamination_value": 0.98,
        "round_decimals": None, "shift_mu_n": 0.0,
        "description": "improved ordering (gamma=.4, epsilon=.05)",
    },
    "adverse_cost": {
        "gamma": 0.2, "epsilon": 0.5, "h_coef": 0.7,
        "contamination_p": 0.0, "contamination_value": 0.98,
        "round_decimals": None, "shift_mu_n": 0.0,
        "description": "adverse support cost (gamma=.2, "
                       "epsilon=.5)",
    },
    "tail_contamination": {
        "gamma": 0.4, "epsilon": 0.05, "h_coef": 0.7,
        "contamination_p": 0.02, "contamination_value": 0.98,
        "round_decimals": None, "shift_mu_n": 0.0,
        "description": "rare non-S high-tail contamination "
                       "(Bernoulli .02 per cluster -> one non-S "
                       "score .98 under both policies)",
    },
    "tie_saturation": {
        "gamma": 0.4, "epsilon": 0.05, "h_coef": 0.7,
        "contamination_p": 0.0, "contamination_value": 0.98,
        "round_decimals": 1, "shift_mu_n": 0.0,
        "description": "tie/saturation (all scores rounded to "
                       "1 decimal)",
    },
    "strong_dependence": {
        "gamma": 0.4, "epsilon": 0.05, "h_coef": 1.5,
        "contamination_p": 0.0, "contamination_value": 0.98,
        "round_decimals": None, "shift_mu_n": 0.0,
        "description": "within-cluster dependence (shared H "
                       "stronger, 1.5)",
    },
    "distribution_shift": {
        "gamma": 0.4, "epsilon": 0.05, "h_coef": 0.7,
        "contamination_p": 0.0, "contamination_value": 0.98,
        "round_decimals": None, "shift_mu_n": 1.0,
        "description": "distribution shift (test mu_N + 1, "
                       "deliberately outside the guarantee)",
    },
}

MU_S = 1.5
MU_N = -0.5
POLICIES = ("mrv", "simple_a_1mb", "continuous_s")


def generate_clusters(rng, n_clusters: int, scenario: str,
                      mu_s: float = MU_S, mu_n: float = MU_N,
                      n_s: int = 2, n_nons: int = 8,
                      apply_shift: bool = True) -> list:
    """Generate ``n_clusters`` synthetic clusters under one
    scenario. Each cluster is a dict with per-policy S scores
    (list) and per-policy Z (max non-S score). The same latent
    draws drive all policies (paired comparison); the MRV branch
    adjusts logits by (gamma, epsilon) as registered. Returns
    clusters only — no IDs that could be confused with real
    cluster identifiers (synthetic indices are 0-based ints).

    ``apply_shift``: the distribution-shift scenario moves the
    non-S mean by shift_mu_n. D1 passes False for the
    calibration batch (calibration unchanged, test shifted —
    the guarantee is void by construction) and True for the
    test batch; D0 passes True (the whole population is
    shifted, calibration and test exchangeable)."""
    if scenario not in SCENARIOS:
        raise ValueError(f"unknown scenario {scenario!r}")
    cfg = SCENARIOS[scenario]
    gamma = cfg["gamma"]
    epsilon = cfg["epsilon"]
    h_coef = cfg["h_coef"]
    # The distribution-shift scenario moves the TEST non-S mean
    # by shift_mu_n; calibration draws use the unshifted mean.
    # D1 passes apply_shift=False for calibration batches and
    # True for test batches; D0 passes True (whole population
    # shifted, calibration and test exchangeable).
    if apply_shift:
        mu_n = mu_n + cfg["shift_mu_n"]
    clusters = []
    for _ in range(n_clusters):
        h = float(rng.normal(0.0, 1.0))
        s_scores = {p: [] for p in POLICIES}
        nons_scores = {p: [] for p in POLICIES}
        z = {p: 0.0 for p in POLICIES}
        contaminated = (cfg["contamination_p"] > 0.0 and
                        float(rng.random()) < cfg["contamination_p"])
        nons_idx = 0
        for is_s in ([True] * n_s) + ([False] * n_nons):
            mu = mu_s if is_s else mu_n
            logit_a = mu + h_coef * h + float(rng.normal(0.0, 1.0))
            logit_b = -mu + h_coef * h + float(rng.normal(0.0, 1.0))
            a0 = sigmoid(logit_a)
            b0 = sigmoid(logit_b)
            # MRV branch: reduce support logits.
            adj = epsilon if is_s else gamma
            a1 = sigmoid(logit_a - adj)
            b1 = b0
            simple = a0 * (1.0 - b0)
            cont = a1 * (1.0 - b1)
            v = th.verdict_branch(a1, b1)
            q = cont if v == "S" else 0.0
            # Policies (protocol §8.2, N8 frozen design):
            # mrv and simple_a_1mb are BOTH verdict-gated
            # (q = s * 1[V == S]); only continuous_s is the
            # ungated s(E) of the N6 distinction. An ungated
            # simple would not reproduce the N8/N9 finding
            # that q and simple release identically.
            q_simple = simple if v == "S" else 0.0
            scores = {"simple_a_1mb": q_simple,
                      "continuous_s": cont, "mrv": q}
            if cfg["round_decimals"] is not None:
                scores = {p: round(vv, cfg["round_decimals"])
                          for p, vv in scores.items()}
            if (not is_s) and contaminated and nons_idx == 0:
                # One non-S item replaced by the contamination
                # value under BOTH policies (shared tail shock).
                for p in POLICIES:
                    scores[p] = cfg["contamination_value"]
            nons_idx += 0 if is_s else 1
            if is_s:
                for p in POLICIES:
                    s_scores[p].append(scores[p])
            else:
                for p in POLICIES:
                    z[p] = max(z[p], scores[p])
                    nons_scores[p].append(scores[p])
        clusters.append({"s_scores": s_scores,
                         "nons_scores": nons_scores, "z": z,
                         "n_s": n_s, "n_nons": n_nons})
    return clusters


def cluster_utility(cluster: dict, policy: str, lam: float):
    """U_lam(G): fraction of S items released (strict >).
    None when the cluster has no S items."""
    scores = cluster["s_scores"][policy]
    if not scores:
        return None
    return float(sum(1 for q in scores if q > lam)) / len(scores)


def cluster_risk(cluster: dict, policy: str, lam: float):
    """L_lam(G): 1 if the cluster-max non-S score exceeds lam."""
    return 1.0 if cluster["z"][policy] > lam else 0.0


def evaluate_clusters(clusters, lam: float, policy: str) -> dict:
    """Aggregate U / risk / coverage / accepted-set unsupported
    fraction for one policy at one threshold. All denominators
    are recorded; coverage is all accepted / all items."""
    u_vals, r_vals = [], []
    acc_s = acc_nons = tot_s = tot_nons = 0
    for cl in clusters:
        u = cluster_utility(cl, policy, lam)
        if u is not None:
            u_vals.append(u)
        r_vals.append(cluster_risk(cl, policy, lam))
        acc_s += sum(1 for q in cl["s_scores"][policy] if q > lam)
        acc_nons += sum(1 for q in cl["nons_scores"][policy]
                        if q > lam)
        tot_s += cl["n_s"]
        tot_nons += cl["n_nons"]
    n_items = tot_s + tot_nons
    n_accepted = acc_s + acc_nons
    return {
        "U_mean": (float(sum(u_vals) / len(u_vals))
                   if u_vals else None),
        "n_clusters_with_s": len(u_vals),
        "risk": (float(sum(r_vals) / len(r_vals))
                 if r_vals else None),
        "n_eligible_clusters": len(r_vals),
        "accepted_s": acc_s,
        "accepted_nons": acc_nons,
        "n_s_items": tot_s,
        "n_nons_items": tot_nons,
        "coverage": (n_accepted / n_items) if n_items else None,
        "accepted_set_unsupported_fraction": (
            (acc_nons / n_accepted) if n_accepted else None),
        "n_items": n_items,
    }


# --- Distribution-free certification MC checks (§8.1) ---------------------
# For each (n, delta) cell: draw ``reps`` independent calibration
# sets from the chosen Z distribution, compute lam_cert, evaluate
# the TRUE risk R(lam_cert) analytically (not a finite test
# estimate), and count the failure fraction. The exact failure
# probability is B(k; n, alpha) (or 0 for reject-all). A
# predeclared Bonferroni-adjusted Clopper-Pearson MC interval
# over all tested cells is the simultaneity criterion; a flagged
# cell triggers implementation investigation, never selective
# rerun.

ATOM_SUPPORT = (0.0, 0.2, 0.8, 1.0)
ATOM_WEIGHTS = (0.1, 0.3, 0.5, 0.1)


def true_risk(z_threshold: float, dist: str) -> float:
    """Analytic true risk R(t) = P(Z > t) for the named Z
    distribution. ``dist`` is 'uniform', 'beta25', 'beta52' or
    'atoms'."""
    if dist == "uniform":
        return max(0.0, 1.0 - z_threshold)
    if dist == "beta25":
        return float(1.0 - beta_dist.cdf(z_threshold, 2, 5))
    if dist == "beta52":
        return float(1.0 - beta_dist.cdf(z_threshold, 5, 2))
    if dist == "atoms":
        return float(sum(w for z, w in zip(ATOM_SUPPORT, ATOM_WEIGHTS)
                         if z > z_threshold))
    raise ValueError(f"unknown Z distribution {dist!r}")


def sample_z(rng, n: int, dist: str):
    """Draw n i.i.d. Z values from the named distribution."""
    if dist == "uniform":
        return [float(v) for v in rng.random(n)]
    if dist == "beta25":
        return [float(v) for v in rng.beta(2, 5, size=n)]
    if dist == "beta52":
        return [float(v) for v in rng.beta(5, 2, size=n)]
    if dist == "atoms":
        return [float(v) for v in rng.choice(
            np.array(ATOM_SUPPORT), size=n,
            p=np.array(ATOM_WEIGHTS))]
    raise ValueError(f"unknown Z distribution {dist!r}")


def mc_certification_cell(n: int, alpha: float, delta: float,
                          reps: int, dist: str, rng) -> dict:
    """One MC cell: ``reps`` independent calibration sets of size
    ``n``. Returns the exact failure probability, the observed
    failure count/rate, the Clopper-Pearson MC interval, the
    exact k, and the threshold quantiles. True risk is analytic;
    no finite test sample is used."""
    k = th.max_feasible_k(n, alpha, delta)
    exact = (0.0 if k is None else
             th.binom_cdf_checked(k, n, alpha))
    failures = 0
    lams = []
    for _ in range(reps):
        z = sample_z(rng, n, dist)
        cert = th.cert_threshold(z, alpha, delta)
        lam = cert["lam_cert"]
        lams.append(lam)
        if true_risk(lam, dist) > alpha:
            failures += 1
    lo, hi = binom_dist.interval(0.95, reps, exact) \
        if 0.0 < exact < 1.0 else (0, 0)
    # Clopper-Pearson interval on the observed failure rate.
    obs_lo, obs_hi = clopper_pearson(failures, reps, 0.95)
    lams_sorted = sorted(lams)
    return {
        "n": n, "alpha": alpha, "delta": delta, "dist": dist,
        "reps": reps, "k": k,
        "exact_failure_prob": exact,
        "observed_failures": failures,
        "observed_failure_rate": failures / reps if reps else None,
        "expected_failures": exact * reps,
        "cp_interval_exact": (float(lo) / reps, float(hi) / reps)
        if reps else (None, None),
        "cp_interval_observed": (obs_lo, obs_hi),
        "lam_median": float(np.median(lams_sorted)) if lams else None,
        "lam_q05": float(np.quantile(lams_sorted, 0.05))
        if lams else None,
        "lam_q95": float(np.quantile(lams_sorted, 0.95))
        if lams else None,
    }


def clopper_pearson(k: int, n: int, level: float = 0.95) -> tuple:
    """Exact Clopper-Pearson interval for a binomial proportion."""
    from scipy.stats import beta as _beta

    alpha = 1.0 - level
    if n == 0:
        return (0.0, 1.0)
    lo = 0.0 if k == 0 else float(
        _beta.ppf(alpha / 2.0, k, n - k + 1))
    hi = 1.0 if k == n else float(
        _beta.ppf(1.0 - alpha / 2.0, k + 1, n - k))
    return (lo, hi)


# --- Bootstrap-max diagnostic (§8.3) --------------------------------------
def bootstrap_max_diagnostic(n: int, reps: int, rng,
                             dist: str = "uniform") -> dict:
    """Ordinary n-out-of-n bootstrap of the maximum: draw a
    continuous sample of size n, resample n with replacement
    ``reps`` times, record how often M* == M. Theory:
    P*(M* = M) = 1 - (1 - 1/n)^n ≈ 0.632; P*(M* > M) = 0 always.
    The bootstrap cannot produce a larger maximum, so percentile
    intervals for the maximum are not validated CIs."""
    theory = th.bootstrap_max_prob(n)
    equal = 0
    for _ in range(reps):
        z = np.array(sample_z(rng, n, dist))
        m = float(z.max())
        # One bootstrap resample per calibration draw (the
        # diagnostic is about the resampling distribution).
        boot = rng.choice(z, size=n, replace=True)
        if float(boot.max()) == m:
            equal += 1
    lo, hi = clopper_pearson(equal, reps, 0.95)
    return {"n": n, "reps": reps, "dist": dist,
            "theory_p_equal": theory,
            "observed_equal": equal,
            "observed_p_equal": equal / reps if reps else None,
            "cp_interval": (lo, hi),
            "p_greater_is_zero": True}


# --- Counterexamples (§8.4, analytic / synthetic only) ---------------------
def counterexample_high_auroc_poor_tail() -> dict:
    """High AUROC but poor upper-tail utility: 99 non-S items at
    0.1 and one non-S item at 0.99; S items at 0.5. Global AUROC
    is high (the single extreme non-S item is 1 of 100), yet the
    exact certificate threshold is the calibration maximum
    0.99, so no S item is released (U = 0). Analytic, no data."""
    non_s = [0.1] * 99 + [0.99]
    s_items = [0.5] * 10
    # AUROC: P(S score > non-S score) with ties counted 1/2.
    wins = sum(1 for s in s_items for x in non_s if s > x)
    ties = sum(1 for s in s_items for x in non_s if s == x)
    auroc = (wins + 0.5 * ties) / (len(s_items) * len(non_s))
    z = [0.99]  # single calibration cluster max
    cert = th.cert_threshold(z, 0.10, 0.05 / 3.0)
    u = float(sum(1 for s in s_items if s > cert["lam_cert"])
              ) / len(s_items)
    return {"name": "high_auroc_poor_tail",
            "auroc": auroc, "lam_cert": cert["lam_cert"],
            "U": u, "n_nonS": len(non_s),
            "interpretation": "AUROC 0.99 with U = 0: ranking "
                              "does not control the upper tail"}


def counterexample_duplicated_calibration(n: int = 54,
                                          alpha: float = 0.10,
                                          z_value: float = 0.5) -> dict:
    """Duplicated calibration clusters break i.i.d.: one latent
    draw replicated n times. The order-statistic bound assumes
    n independent draws; with one effective draw the true
    failure probability is P(Z > alpha-quantile) = 1 - F(t),
    not B(k; n, alpha). With Z = 0.5 fixed and threshold the
    maximum 0.5, R(t) = P(Z_new > 0.5) which the duplicated
    sample cannot estimate. Analytic demonstration."""
    # True risk of the threshold t = z_value under a uniform
    # future Z: R = 1 - t.
    true_r = 1.0 - z_value
    claimed = th.binom_cdf_checked(0, n, alpha)
    return {"name": "duplicated_calibration",
            "n_replicated": n, "effective_n": 1,
            "threshold": z_value, "true_risk": true_r,
            "claimed_failure_bound": claimed,
            "iid_assumption_violated": True,
            "interpretation": "one latent draw replicated n "
                              "times: the nominal bound "
                              "B(0; n, alpha) is meaningless"}


def counterexample_item_resampling() -> dict:
    """Item-level resampling of dependent cluster rows overstates
    n: 10 clusters x 10 items resampled as 100 independent items
    treats the effective sample size as 100, while the
    cluster-level guarantee only ever sees n = 10 independent
    objects. Analytic: the binomial bound with n = 100 at
    k = 0 needs (1-alpha)^100 <= delta, but the true failure
    probability is governed by the 10 cluster maxima."""
    return {"name": "item_resampling_overstates_n",
            "n_clusters": 10, "items_per_cluster": 10,
            "n_items": 100,
            "bound_at_n_items": th.binom_cdf_checked(0, 100, 0.10),
            "bound_at_n_clusters": th.binom_cdf_checked(0, 10, 0.10),
            "interpretation": "item resampling claims the "
                              "n=100 bound; the valid bound is "
                              "the n=10 one"}


def counterexample_accepted_set_fraction() -> dict:
    """Accepted-set error fraction can be 1 while cluster risk
    is small: 100 clusters; one cluster releases ten
    unsupported items and no supported items. Empirical cluster
    risk = 1/100 = 0.01, but the accepted-set unsupported
    fraction = 10/10 = 1.0. (Generic mathematics; the
    HealthContradict maximum is 8 non-S per cluster, so the
    realizable version uses 8.)"""
    return {"name": "accepted_set_fraction_vs_cluster_risk",
            "n_clusters": 100,
            "bad_clusters": 1,
            "unsupported_released": 10,
            "supported_released": 0,
            "cluster_risk": 0.01,
            "accepted_set_unsupported_fraction": 1.0,
            "realizable_max_nonS_per_cluster": 8,
            "interpretation": "cluster risk and accepted-set "
                              "error fraction are different "
                              "estimands"}


def counterexample_gate_and_transform() -> dict:
    """Gate redundancy and monotone-transform invariance on a
    synthetic corner: a = b = 0.4 (tie, V = I), a = 0.9, b = 0.1
    (V = S), a = 0.1, b = 0.9 (V = C, s <= 0.25). Plus a
    strictly increasing transform (sigmoid rescale) applied to
    a synthetic Z list: acceptance identical."""
    cases = []
    for a, b in ((0.4, 0.4), (0.9, 0.1), (0.1, 0.9),
                 (0.7, 0.7), (0.39, 0.2)):
        cases.append(th.gate_bound_by_cases(a, b, 0.0))
    z = [0.1, 0.3, 0.5, 0.7, 0.9]
    inv = th.rank_invariance_check(
        z, [0.4, 0.6],
        lambda x: 1.0 / (1.0 + math.exp(-4.0 * (x - 0.5))))
    return {"name": "gate_redundancy_and_transform_invariance",
            "cases": cases, "rank_invariance": inv}


def all_counterexamples() -> list:
    """The §8.4 counterexample set (analytic / synthetic only)."""
    return [
        counterexample_high_auroc_poor_tail(),
        counterexample_duplicated_calibration(),
        counterexample_item_resampling(),
        counterexample_accepted_set_fraction(),
        counterexample_gate_and_transform(),
    ]


# --- Prospective power design (§9) -----------------------------------------
# D_i in {-1, -.5, 0, .5, 1} with a prespecified mean and
# variance, constructed exactly (no fitting to N8 test effects).
# Construction: positive mass P+ split between +1 and +0.5 in
# proportion w, negative mass P- likewise; with A = 0.5 + 0.5w
# and B = 0.25 + 0.75w, mean = (P+ - P-) * A and E[D^2] =
# (P+ + P-) * B. Solved exactly; feasibility asserted.

D_SUPPORT = (-1.0, -0.5, 0.0, 0.5, 1.0)


def discrete_d_distribution(mean: float, variance: float,
                            w: float = 0.5) -> dict:
    """Exact 5-point distribution over D_SUPPORT with the given
    mean and variance. Raises ValueError when no such
    distribution exists for the requested (mean, variance)."""
    if not -1.0 <= mean <= 1.0:
        raise ValueError("mean must lie in [-1, 1]")
    if variance < 0.0 or variance > 1.0 - mean ** 2 + 1e-12:
        raise ValueError("variance infeasible for this mean")
    a = 0.5 + 0.5 * w
    b = 0.25 + 0.75 * w
    diff = mean / a
    total = (variance + mean ** 2) / b
    p_plus = (total + diff) / 2.0
    p_minus = (total - diff) / 2.0
    if p_plus < -1e-12 or p_minus < -1e-12 or total > 1.0 + 1e-12:
        raise ValueError(
            f"no 5-point distribution with mean={mean}, "
            f"variance={variance} (w={w})")
    p_plus = max(0.0, p_plus)
    p_minus = max(0.0, p_minus)
    probs = {
        1.0: p_plus * w,
        0.5: p_plus * (1.0 - w),
        0.0: 1.0 - p_plus - p_minus,
        -0.5: p_minus * (1.0 - w),
        -1.0: p_minus * w,
    }
    # Verify the construction exactly.
    m = sum(v * p for v, p in probs.items())
    v2 = sum(v * v * p for v, p in probs.items()) - m ** 2
    if abs(m - mean) > 1e-9 or abs(v2 - variance) > 1e-9:
        raise ArithmeticError(
            f"constructed distribution misses moments: "
            f"mean {m} vs {mean}, var {v2} vs {variance}")
    return {"support": list(D_SUPPORT),
            "probs": [probs[v] for v in D_SUPPORT],
            "mean": m, "variance": v2}


def power_cell(mean_gap: float, variance: float, m: int,
               trials: int, rng, eta: float = 0.05,
               target: float = 0.05, w: float = 0.5) -> dict:
    """One prospective power cell (§9): ``trials`` simulated
    test sets of ``m`` clusters with paired differences drawn
    from the prespecified discrete distribution. Power of the
    chosen valid procedure: (a) point estimate >= target AND
    one-sided Hoeffding lower bound > 0; (b) one-sided Hoeffding
    p < eta. Exact MC binomial intervals on the power. Power at
    a true gap exactly equal to the target is around one half
    asymptotically — never promised >= 0.8 at the boundary."""
    dist = discrete_d_distribution(mean_gap, variance, w)
    support = np.array(dist["support"])
    probs = np.array(dist["probs"])
    success_joint = 0
    success_p = 0
    for _ in range(trials):
        d = rng.choice(support, size=m, p=probs)
        mean_d = float(d.mean())
        crit = th.hoeffding_gain_criteria(mean_d, m, eta, target)
        if crit["success"]:
            success_joint += 1
        if th.hoeffding_p_value(mean_d, m) < eta:
            success_p += 1
    lo_j, hi_j = clopper_pearson(success_joint, trials, 0.95)
    lo_p, hi_p = clopper_pearson(success_p, trials, 0.95)
    return {
        "mean_gap": mean_gap, "variance": variance, "m": m,
        "trials": trials, "eta": eta, "target": target,
        "power_joint_point_and_lower": success_joint / trials,
        "power_joint_ci": (lo_j, hi_j),
        "power_hoeffding_p": success_p / trials,
        "power_hoeffding_p_ci": (lo_p, hi_p),
    }

# --- Paired utility simulation (§8.2): D0 / D1 ---------------------------
# The loop generate_clusters above is the reference (tests pin
# its semantics). The trial loop below uses a vectorised batch
# generator with identical distributions (pinned by T11-31):
# same latent structure, same verdict rule, same rounding and
# contamination order. Thresholds use th.fast_final_threshold
# with the k precomputed once per cell (exact agreement with
# th.calibrate_n11 is pinned by T11-15).


def fixed_fold_assignment(n_total: int, seed: int):
    """Deterministic 3-fold assignment for the D0 simulation:
    one permutation of the master seed, split into three folds.
    Fixed per (design, N) — the same folds for every trial."""
    perm = np.random.default_rng(seed).permutation(n_total)
    return [list(map(int, f)) for f in np.array_split(perm, 3)]


def _batch_scores(rng, n_clusters: int, scenario: str,
                  mu_s: float = MU_S, mu_n: float = MU_N,
                  apply_shift: bool = True):
    """Vectorised batch generation. Returns (s_scores,
    nons_scores, z): s_scores is (n, 2, 3) — the two S items' q
    under (mrv, simple_a_1mb, continuous_s); nons_scores is
    (n, 8, 3); z is (n, 3) — the max q over the eight non-S
    items per policy. Same distributions as generate_clusters."""
    if scenario not in SCENARIOS:
        raise ValueError(f"unknown scenario {scenario!r}")
    cfg = SCENARIOS[scenario]
    if apply_shift:
        mu_n = mu_n + cfg["shift_mu_n"]
    h = rng.normal(0.0, 1.0, size=n_clusters)
    mu = np.array([mu_s, mu_s] + [mu_n] * 8, dtype=float)
    eps_a = rng.normal(0.0, 1.0, size=(n_clusters, 10))
    eps_b = rng.normal(0.0, 1.0, size=(n_clusters, 10))
    logit_a = mu[None, :] + cfg["h_coef"] * h[:, None] + eps_a
    logit_b = -mu[None, :] + cfg["h_coef"] * h[:, None] + eps_b
    adj = np.array([cfg["epsilon"]] * 2 + [cfg["gamma"]] * 8)
    a0 = 1.0 / (1.0 + np.exp(-logit_a))
    b0 = 1.0 / (1.0 + np.exp(-logit_b))
    a1 = 1.0 / (1.0 + np.exp(-(logit_a - adj[None, :])))
    # Verdict from UNROUNDED (a1, b0), exactly as in
    # generate_clusters (rounding happens to the scores after).
    h_max = np.maximum(a1, b0)
    h_min = np.minimum(a1, b0)
    verdict = np.where(
        h_max < 0.4, 0,
        np.where(h_min >= 0.7, 1,
                 np.where(a1 > b0, 2,
                          np.where(b0 > a1, 3, 0))))
    is_s = verdict == 2
    simple = a0 * (1.0 - b0)
    cont = a1 * (1.0 - b0)
    q_mrv = np.where(is_s, cont, 0.0)
    q_simple = np.where(is_s, simple, 0.0)
    if cfg["round_decimals"] is not None:
        q_mrv = np.round(q_mrv, cfg["round_decimals"])
        q_simple = np.round(q_simple, cfg["round_decimals"])
        cont = np.round(cont, cfg["round_decimals"])
    s_scores = np.stack(
        [q_mrv[:, :2], q_simple[:, :2], cont[:, :2]], axis=2)
    nons_scores = np.stack(
        [q_mrv[:, 2:], q_simple[:, 2:], cont[:, 2:]], axis=2)
    if cfg["contamination_p"] > 0.0:
        hit = rng.random(n_clusters) < cfg["contamination_p"]
        nons_scores[hit, 0, :] = cfg["contamination_value"]
    z = nons_scores.max(axis=1)
    return s_scores, nons_scores, z


def _evaluate_batch(s_scores, nons_scores, z, lam_by_policy):
    """Evaluate one batch of clusters at per-policy thresholds.
    Returns per-policy aggregates (means over clusters). The
    unsupported fraction is None when nothing is accepted."""
    n = s_scores.shape[0]
    out = {}
    for pi, pol in enumerate(POLICIES):
        lam = lam_by_policy[pi]
        s_acc = s_scores[:, :, pi] > lam
        nons_acc = nons_scores[:, :, pi] > lam
        n_s_acc = int(s_acc.sum())
        n_nons_acc = int(nons_acc.sum())
        total_acc = n_s_acc + n_nons_acc
        out[pol] = {
            "U": float(s_acc.mean(axis=1).mean()),
            "risk": float((z[:, pi] > lam).mean()),
            "coverage": total_acc / (n * 10),
            "unsupported_fraction": (
                n_nons_acc / total_acc if total_acc else None),
            "n_s_accepted": n_s_acc,
            "n_nons_accepted": n_nons_acc,
        }
    return out


def _aggregate_trials(acc, paired_diff):
    """Aggregate per-trial lists into the §11 utility row shape."""
    result = {}
    for pol in POLICIES:
        a = acc[pol]
        uns = [v for v in a["unsupported_fraction"]
               if v is not None]
        result[pol] = {
            "U_mean": float(np.mean(a["U"])),
            "risk_mean": float(np.mean(a["risk"])),
            "coverage_mean": float(np.mean(a["coverage"])),
            "unsupported_fraction_mean": (
                float(np.mean(uns)) if uns else None),
            "unsupported_fraction_n_defined": len(uns),
            "p_positive_U": float(np.mean(
                np.array(a["U"]) > 0.0)),
            "lam_final_median": float(np.median(a["lam"])),
            "lam_final_q05": float(np.quantile(a["lam"], 0.05)),
            "lam_final_q95": float(np.quantile(a["lam"], 0.95)),
        }
    d = np.array(paired_diff)
    result["paired"] = {
        "mean_diff": float(np.mean(d)),
        "p_mrv_gt_simple": float(np.mean(d > 0.0)),
        "p_mrv_eq_simple": float(np.mean(d == 0.0)),
        "p_mrv_lt_simple": float(np.mean(d < 0.0)),
    }
    return result


def simulate_d0(rng, scenario: str, n_total: int, fold_assign,
                alpha: float, delta_fold: float, trials: int):
    """D0: balanced N, three-fold cross-fit, pooled OOF utility.
    The whole population is drawn from the scenario
    distribution (for the shift scenario: calibration and test
    exchangeable, both shifted). Returns per-policy aggregates
    over trials plus the paired MRV-minus-simple summary.

    Folds are validated: they must partition range(n_total)
    exactly (disjoint, complete). An injected overlap or gap
    raises ValueError — a fold assignment that double-counts or
    drops clusters is a hard error, never silently pooled."""
    if len(fold_assign) != 3:
        raise ValueError("D0 needs exactly 3 folds")
    flat = [i for f in fold_assign for i in f]
    if sorted(flat) != list(range(n_total)):
        raise ValueError(
            "fold assignment must partition range(n_total) "
            "exactly (disjoint, complete)")
    cal_sizes = sorted(
        len([i for g in range(3) if g != f
             for i in fold_assign[g]]) for f in range(3))
    k_by_cal = {n: th.max_feasible_k(n, alpha, delta_fold)
                for n in set(cal_sizes)}
    acc = {pol: {"U": [], "risk": [], "coverage": [],
                 "unsupported_fraction": [], "lam": []}
           for pol in POLICIES}
    paired_diff = []
    fold_w = np.array([len(f) for f in fold_assign], dtype=float)
    fold_w = fold_w / fold_w.sum()
    for _ in range(trials):
        s_scores, nons_scores, z = _batch_scores(
            rng, n_total, scenario)
        trial = {pol: {"U": [], "risk": [], "coverage": [],
                       "unsupported_fraction": [], "lam": []}
                 for pol in POLICIES}
        for f, test_idx in enumerate(fold_assign):
            cal_idx = [i for g in range(3) if g != f
                       for i in fold_assign[g]]
            n_cal = len(cal_idx)
            lam_by_policy = [
                th.fast_final_threshold(
                    z[cal_idx, pi], alpha, delta_fold,
                    k_by_cal[n_cal])
                for pi in range(3)]
            ev = _evaluate_batch(
                s_scores[test_idx], nons_scores[test_idx],
                z[test_idx], lam_by_policy)
            for pi, pol in enumerate(POLICIES):
                trial[pol]["U"].append(ev[pol]["U"])
                trial[pol]["risk"].append(ev[pol]["risk"])
                trial[pol]["coverage"].append(
                    ev[pol]["coverage"])
                trial[pol]["unsupported_fraction"].append(
                    ev[pol]["unsupported_fraction"])
                trial[pol]["lam"].append(lam_by_policy[pi])
        for pol in POLICIES:
            acc[pol]["U"].append(float(np.dot(
                trial[pol]["U"], fold_w)))
            acc[pol]["risk"].append(float(np.dot(
                trial[pol]["risk"], fold_w)))
            acc[pol]["coverage"].append(float(np.dot(
                trial[pol]["coverage"], fold_w)))
            defined = [(w, v) for w, v in zip(
                fold_w, trial[pol]["unsupported_fraction"])
                if v is not None]
            acc[pol]["unsupported_fraction"].append(
                float(sum(w * v for w, v in defined)
                      / sum(w for w, _v in defined))
                if defined else None)
            acc[pol]["lam"].append(float(np.mean(
                trial[pol]["lam"])))
        paired_diff.append(acc["mrv"]["U"][-1]
                           - acc["simple_a_1mb"]["U"][-1])
    return _aggregate_trials(acc, paired_diff)


def simulate_d1(rng, scenario: str, n_cal: int, n_test: int,
                alpha: float, delta_policy: float, trials: int):
    """D1: one frozen independent calibration set + one
    untouched test set. Calibration and test draws are separate
    draws within each trial (never reused inside a trial). For
    the shift scenario the calibration batch is unshifted and
    the test batch is shifted — the guarantee is void by
    construction."""
    k_cal = th.max_feasible_k(n_cal, alpha, delta_policy)
    acc = {pol: {"U": [], "risk": [], "coverage": [],
                 "unsupported_fraction": [], "lam": []}
           for pol in POLICIES}
    paired_diff = []
    for _ in range(trials):
        _s_cal, _n_cal, z_cal = _batch_scores(
            rng, n_cal, scenario, apply_shift=False)
        s_test, nons_test, z_test = _batch_scores(
            rng, n_test, scenario, apply_shift=True)
        lam_by_policy = [
            th.fast_final_threshold(
                z_cal[:, pi], alpha, delta_policy, k_cal)
            for pi in range(3)]
        ev = _evaluate_batch(s_test, nons_test, z_test,
                             lam_by_policy)
        for pi, pol in enumerate(POLICIES):
            acc[pol]["U"].append(ev[pol]["U"])
            acc[pol]["risk"].append(ev[pol]["risk"])
            acc[pol]["coverage"].append(ev[pol]["coverage"])
            acc[pol]["unsupported_fraction"].append(
                ev[pol]["unsupported_fraction"])
            acc[pol]["lam"].append(lam_by_policy[pi])
        paired_diff.append(ev["mrv"]["U"]
                           - ev["simple_a_1mb"]["U"])
    return _aggregate_trials(acc, paired_diff)


# --- Vectorised §8.1 MC checks (full grid) ------------------------------
# mc_certification_cell above is the per-replicate reference
# (used by tests). The full 20,000-rep grid uses these blocked
# vectorised versions, which compute the exact k ONCE per cell
# and evaluate the true risk analytically. Same estimand, same
# exact failure rate B(k; n, alpha).


def mc_failure_rate(n: int, alpha: float, delta: float, reps: int,
                    rng, block: int = 2000) -> dict:
    """Uniform Z: fraction of calibration sets whose exact-k
    threshold has true risk 1 - lam_cert > alpha."""
    k = th.max_feasible_k(n, alpha, delta)
    if k is None:
        return {"failure_rate": 0.0, "n_failures": 0,
                "reps": reps, "k": None}
    fails = 0
    done = 0
    while done < reps:
        m = min(block, reps - done)
        z = rng.uniform(0.0, 1.0, size=(m, n))
        z.sort(axis=1)
        t = z[:, n - k - 1]
        fails += int(np.sum((1.0 - t) > alpha))
        done += m
    return {"failure_rate": fails / reps, "n_failures": fails,
            "reps": reps, "k": k}


def mc_failure_rate_nonuniform(n: int, alpha: float, delta: float,
                               reps: int, rng, dist: str,
                               block: int = 2000, **kwargs) -> dict:
    """Non-uniform Z (Beta(2,5), Beta(5,2), or the atom mixture):
    true risk at threshold t is 1 - F(t)."""
    k = th.max_feasible_k(n, alpha, delta)
    if k is None:
        return {"failure_rate": 0.0, "n_failures": 0,
                "reps": reps, "k": None}
    fails = 0
    done = 0
    while done < reps:
        m = min(block, reps - done)
        if dist in ("beta25", "beta52"):
            z = rng.beta(kwargs["a"], kwargs["b"], size=(m, n))
        elif dist == "atoms":
            values = np.asarray(kwargs["values"], dtype=float)
            weights = np.asarray(kwargs["weights"], dtype=float)
            idx = rng.choice(len(values), size=(m, n), p=weights)
            z = values[idx]
        else:
            raise ValueError(f"unknown distribution {dist!r}")
        z.sort(axis=1)
        t = z[:, n - k - 1]
        if dist in ("beta25", "beta52"):
            risk = 1.0 - beta_dist.cdf(
                t, kwargs["a"], kwargs["b"])
        else:  # atoms: F(t) = sum of weights with value <= t
            values = np.asarray(kwargs["values"], dtype=float)
            weights = np.asarray(kwargs["weights"], dtype=float)
            cdf = (t[:, None] >= values[None, :]) @ weights
            risk = 1.0 - cdf
        fails += int(np.sum(risk > alpha))
        done += m
    return {"failure_rate": fails / reps, "n_failures": fails,
            "reps": reps, "k": k}


# --- §8.4 counterexamples as uniform rows --------------------------------
def counterexamples() -> list:
    """The §8.4 counterexample set as uniform rows
    (id, claim, construction, result, implication). Analytic /
    synthetic only — no empirical dataset rows."""
    hi = counterexample_high_auroc_poor_tail()
    dup = counterexample_duplicated_calibration()
    item = counterexample_item_resampling()
    acc = counterexample_accepted_set_fraction()
    gate = counterexample_gate_and_transform()
    return [
        {
            "id": "CE-01",
            "claim": "High AUROC implies a certifiable policy.",
            "construction": "S items at 0.5; 99 non-S items at "
                            "0.1 and one non-S item at 0.99.",
            "result": f"AUROC {hi['auroc']:.2f}, yet the "
                      f"calibration maximum is "
                      f"{hi['lam_cert']:.2f} and retained "
                      f"U = {hi['U']:.2f}.",
            "implication": "Rank quality does not imply "
                           "certifiable utility. Report the tail, "
                           "not only AUROC.",
        },
        {
            "id": "CE-02",
            "claim": "Duplicated calibration clusters are "
                     "harmless.",
            "construction": "n=54 calibration clusters formed "
                            "by duplicating 27 unique clusters.",
            "result": "True independent n is 27, not 54. True "
                      "failure rate is BinomCDF(k; 27, 0.10), "
                      "which exceeds delta for the nominal k; "
                      "claimed bound "
                      f"{dup['claimed_failure_bound']:.4f} is "
                      "meaningless.",
            "implication": "The order-statistic guarantee needs "
                           "independent clusters. Duplication "
                           "breaks it silently.",
        },
        {
            "id": "CE-03",
            "claim": "Item-level resampling estimates cluster "
                     "uncertainty.",
            "construction": "10 clusters x 10 items resampled "
                            "as 100 independent items.",
            "result": "Item-level resampling claims the n=100 "
                      f"bound {item['bound_at_n_items']:.4f}; "
                      "the valid cluster-level bound is "
                      f"{item['bound_at_n_clusters']:.4f}.",
            "implication": "Resampling must be at cluster level. "
                           "Item-level intervals are "
                           "anti-conservative.",
        },
        {
            "id": "CE-04",
            "claim": "Accepted-set unsupported fraction and "
                     "cluster risk are interchangeable.",
            "construction": "100 clusters; one cluster releases "
                            "10 unsupported items and no "
                            "supported items. (Generic arithmetic; "
                            "HC has at most 8 non-S per cluster.)",
            "result": "Empirical cluster risk 0.01, "
                      "accepted-set unsupported fraction 1.0.",
            "implication": "The two estimands measure different "
                           "things. Report both, with their "
                           "denominators.",
        },
        {
            "id": "CE-05",
            "claim": "The verdict gate binds at operating "
                     "thresholds.",
            "construction": "Theorem D: for every (a, b), V != S "
                            "implies s <= 0.4. Take any threshold "
                            "lambda > 0.4.",
            "result": "q and s release exactly the same items "
                      "for every lambda > 0.4; all N8 "
                      "lambda_crc / lambda_final exceed 0.4 "
                      "(gate cases verified: "
                      f"{len(gate['cases'])}).",
            "implication": "The gate is NON-binding / redundant "
                           "at operating thresholds. N9 report "
                           "line 87 is reversed (manuscript "
                           "correction, protocol §2 item 2).",
        },
        {
            "id": "CE-06",
            "claim": "A better-calibrated score changes the "
                     "certified policy.",
            "construction": "Apply a strictly increasing "
                            "transform, e.g. q' = 1 / (1 + "
                            "exp(-4 (q - 0.5))), to all scores.",
            "result": "Order statistics, thresholds and "
                      "acceptance are identical (Theorem C; "
                      "acceptance identical: "
                      f"{gate['rank_invariance']['acceptance_identical']}).",
            "implication": "Only ranks matter for the certified "
                           "policy. Score calibration alone "
                           "cannot create utility.",
        },
    ]
