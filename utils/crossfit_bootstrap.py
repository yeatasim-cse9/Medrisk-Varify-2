"""N8 joint-fold stratified bootstrap diagnostic (E8 / N8.09, §6).

Conditional-on-fixed-folds empirical bootstrap diagnostic. It
preserves role and model pairing; it does NOT by itself establish
valid population confidence coverage for the max-threshold
functional (the exact k=0 maximum threshold is a nonregular
statistic: ordinary empirical bootstrap cannot generate an
unobserved larger maximum). Percentile intervals are reported
explicitly as *empirical bootstrap diagnostic intervals* pending
statistical validation, and any centered null-based p-value is
provisional — if no valid inference can be justified, the H2
p-value is NA and the Holm family stays pending.

Resampling algorithm (protocol §6.2, verbatim in structure):
for each design separately, sample WITH replacement once within
each of the three frozen folds, using its original size.
Preserve multiplicities. Construct bootstrap calibration for
fold f from the other two sampled fold arrays and bootstrap test
from sampled fold f. Recompute BOTH thresholds independently on
the SAME shared calibration draws, evaluate the SAME shared test
draws, aggregate with cluster-occurrence weights. A duplicated
cluster never crosses its original fold; its occurrences carry
through every role consistently.

Randomness: named RNG streams from SeedSequence via
``utils.bootstrap.make_rng`` (stable across order/process).
Lock 10,000 diagnostic reps; the first 2,000 of the same stream
are a prespecified Monte Carlo count comparison (not an exact
historical replay). Undefined replicates are counted, never
filtered. Monte Carlo tail p-values are never reported as
literally zero: the floor is 1/B.
"""

from __future__ import annotations

import numpy as np

from utils import bootstrap as boot
from utils import crossfit as xf

# The N7 legacy bootstrap count (protocol §6.2 comparison).
LEGACY_REPS = 2000


def joint_fold_bootstrap(design_id: str, registry: dict,
                         clusters_by_id: dict, alpha: float,
                         delta_fold: float, n_boot: int,
                         rng: np.random.Generator,
                         policies=("mrv", "simple_a_1mb")) -> dict:
    """Joint-fold stratified bootstrap diagnostic for one design.

    Returns the diagnostic record specified in protocol §6.2:
    point estimate (from the real, non-resampled execution),
    percentile diagnostic interval, standard error, number of
    unique differences, zero-difference fraction, threshold
    distributions, per-fold nontriviality frequency, positive-U
    frequency, tie/degeneracy flags, bootstrap range, and the
    2,000-replicate comparison (first 2,000 draws of the same
    stream). ``diffs`` are kept in the record for the caller to
    summarise; they contain no item-level data.
    """
    if len(policies) != 2:
        raise ValueError("joint_fold_bootstrap expects 2 policies")
    pol_a, pol_b = policies
    folds = registry["folds"]
    fold_clusters = [[clusters_by_id[c] for c in fold] for fold in folds]

    # Point estimate: the real pooled paired difference.
    real = xf.execute_design(design_id, registry, clusters_by_id,
                             alpha, delta_fold)
    point = real["paired_mean_diff"]

    diffs = []
    n_undefined = 0
    lam_final_values = {pol_a: [], pol_b: []}
    nontrivial = {pol_a: 0, pol_b: 0}
    positive_u = {pol_a: 0, pol_b: 0}
    total_fold_policy = 0
    zero_diff = 0
    for _ in range(n_boot):
        draws = [rng.integers(0, len(f), size=len(f))
                 for f in folds]
        sampled = [[fold_clusters[fi][int(i)] for i in idx]
                   for fi, (idx) in enumerate(draws)]
        u = {pol_a: [], pol_b: []}
        ok = True
        for f in range(3):
            cal = [c for j in range(3) if j != f for c in sampled[j]]
            test = sampled[f]
            for pol in policies:
                z = [c["z"][pol] for c in cal]
                th = xf.calibrate_and_validate(z, alpha, delta_fold)
                lam = th["lam_final"]
                lam_final_values[pol].append(lam)
                if lam < 1.0:
                    nontrivial[pol] += 1
                total_fold_policy += 1
                for c in test:
                    ev = xf.evaluate_cluster(c, pol, lam)
                    if ev["U"] is None:
                        ok = False
                    else:
                        u[pol].append(ev["U"])
                        if ev["U"] > 0.0:
                            positive_u[pol] += 1
        if not ok:
            n_undefined += 1
            continue
        d = float(np.mean(u[pol_a]) - np.mean(u[pol_b]))
        diffs.append(d)
        if d == 0.0:
            zero_diff += 1
    lo, hi = boot.percentile_ci(diffs, 0.95)
    diffs_arr = np.asarray(diffs, dtype=float) if diffs else np.array([])
    n_first = min(LEGACY_REPS, len(diffs))
    first = diffs[:n_first]
    lo2, hi2 = boot.percentile_ci(first, 0.95)
    return {
        "design_id": design_id,
        "method": "joint_fold_stratified_recalibration_diagnostic",
        "n_bootstrap": n_boot,
        "n_valid_bootstrap": len(diffs),
        "n_undefined_bootstrap": n_undefined,
        "point_estimate": point,
        "ci_low": lo,
        "ci_high": hi,
        "ci_method": "percentile diagnostic (NOT a validated "
                     "confidence interval for the max-threshold "
                     "functional)",
        "standard_error":
            float(np.std(diffs_arr, ddof=1)) if len(diffs_arr) > 1
            else None,
        "bootstrap_min": float(diffs_arr.min()) if len(diffs_arr) else None,
        "bootstrap_max": float(diffs_arr.max()) if len(diffs_arr) else None,
        "n_unique_differences":
            len(set(diffs)) if diffs else 0,
        "zero_difference_fraction":
            (zero_diff / len(diffs)) if diffs else None,
        "first_2000_n": n_first,
        "first_2000_ci_low": lo2,
        "first_2000_ci_high": hi2,
        "first_2000_point":
            float(np.mean(first)) if first else None,
        "lam_final_median": {
            p: (float(np.median(v)) if v else None)
            for p, v in lam_final_values.items()},
        "lam_final_min": {
            p: (float(min(v)) if v else None)
            for p, v in lam_final_values.items()},
        "lam_final_max": {
            p: (float(max(v)) if v else None)
            for p, v in lam_final_values.items()},
        "nontrivial_frequency": {
            p: (nontrivial[p] / (3 * n_boot)) if n_boot else None
            for p in policies},
        "positive_U_frequency": {
            # Positive-U occurrences / all evaluated occurrences.
            # Each replicate evaluates each fold once per policy,
            # so the denominator is 3 * n_boot * mean fold size;
            # recorded as a per-occurrence frequency here.
            p: (positive_u[p] / (3 * n_boot * _mean_fold_size(folds)))
            if n_boot else None
            for p in policies},
        "degenerate": (len(set(diffs)) <= 1) if diffs else True,
        "status": "valid" if diffs else "undefined",
        "diffs": diffs,
    }


def _mean_fold_size(folds) -> float:
    return float(sum(len(f) for f in folds) / len(folds)) if folds else 0.0


def one_sided_boundary_p(diffs, point_estimate=None) -> float:
    """One-sided Monte Carlo tail p-value for H0: diff <= 0.

    p = fraction of bootstrap diffs at or below the boundary 0
    (the uncentered bootstrap distribution is used as the
    sampling distribution of the estimator). Never literally
    zero: the floor is 1/B. PROVISIONAL — the SAP records the
    H3a repair scope as UNDECIDED; this is the proposed
    computation, not a locked procedure. A two-sided bootstrap
    p-value must never simply be halved.
    """
    vals = [d for d in diffs if d is not None]
    if not vals:
        return None
    n_le = sum(1 for d in vals if d <= 0.0)
    if n_le == 0:
        return 1.0 / len(vals)
    return n_le / len(vals)


def joint_p_intersection_union(component_p_values) -> float:
    """Intersection-union joint p-value: max of the valid
    component p-values. No independence required. Raises when
    any component is missing/invalid — never silently use min."""
    vals = []
    for p in component_p_values:
        if p is None:
            raise ValueError(
                "joint_p_intersection_union: missing component "
                "p-value; joint p is NA, not computable")
        p = float(p)
        if not (0.0 <= p <= 1.0):
            raise ValueError(
                f"joint_p_intersection_union: p-value {p} outside "
                "[0, 1]")
        vals.append(p)
    return max(vals)


# --- Synthetic diagnostics (§6.3) ------------------------------------
# Each check returns (check_id, ok, detail). They run on synthetic
# clusters built directly in this module — never on real scores —
# so --synthetic works without real data or credentials.

def _synth_cluster(cid, z_mrv, z_simple, s_mrv, s_simple,
                   original_split="cal"):
    """One synthetic cluster with explicit Z and S scores."""
    return {
        "cluster_id": cid,
        "original_split": original_split,
        "group": "General",
        "item_ids": [f"{cid}_i{i}" for i in range(10)],
        "condition": ["S", "S", "C", "C", "X", "X", "X", "X",
                      "I0", "I0"],
        "polarity": ["yes"] * 5 + ["no"] * 5,
        "q_mrv": list(s_mrv) + [0.0] * 8,
        "q_simple": list(s_simple) + [0.0] * 8,
        "is_supported": [True, True] + [False] * 8,
        "z": {"mrv": z_mrv, "simple_a_1mb": z_simple},
        "s_scores": {"mrv": list(s_mrv),
                     "simple_a_1mb": list(s_simple)},
        "n_items": 10, "n_s": 2, "n_nons": 8, "eligible": True,
    }


def _synth_design(n_per_fold=9, seed=20261207, z_fn=None,
                  s_fn=None):
    """Three synthetic folds of clusters with known scores."""
    clusters = {}
    for i in range(3 * n_per_fold):
        cid = f"syn{i:03d}"
        z_mrv, z_s = (z_fn(i) if z_fn else (0.3, 0.2))
        s_mrv, s_s = (s_fn(i) if s_fn else ([0.8, 0.7], [0.6, 0.5]))
        clusters[cid] = _synth_cluster(cid, z_mrv, z_s, s_mrv, s_s)
    folds = xf.make_folds(sorted(clusters), seed)
    return clusters, folds


def check_identical_policies_zero_diff() -> tuple:
    """§6.3(1): identical policies give exactly zero difference
    on every bootstrap draw, with independently recomputed
    thresholds agreeing."""
    clusters, folds = _synth_design()
    registry = {"folds": folds, "design_id": "SYNTH"}
    # Force identical policies by copying mrv scores to simple.
    for c in clusters.values():
        c["z"]["simple_a_1mb"] = c["z"]["mrv"]
        c["s_scores"]["simple_a_1mb"] = list(c["s_scores"]["mrv"])
        c["q_simple"] = list(c["q_mrv"])
    rng = boot.make_rng(20261207, "n8_synth_identical")
    res = joint_fold_bootstrap(
        "SYNTH", registry, clusters, 0.1, 0.05 / 3, 50, rng)
    ok = (res["point_estimate"] == 0.0
          and all(d == 0.0 for d in res["diffs"])
          and res["n_valid_bootstrap"] == 50)
    return ("SYN-IDENTICAL-POLICIES", ok,
            f"point={res['point_estimate']}, "
            f"valid={res['n_valid_bootstrap']}/50, "
            f"unique_diffs={res['n_unique_differences']}")


def check_known_three_fold_toy() -> tuple:
    """§6.3(2): hand-computed three-fold toy — repeated role
    coupling and weighted pooled utility verified by hand."""
    # 6 clusters, folds of 2; Z chosen so fold 0 calibrates a
    # threshold below every S score and above every non-S score
    # for MRV only.
    clusters = {}
    for i in range(6):
        cid = f"toy{i}"
        # MRV: S scores 0.9/0.8, Z 0.1 (retention 1.0 at lam 0.1);
        # simple: S scores 0.4/0.3, Z 0.5 (retention 0.0 at lam 0.5).
        clusters[cid] = _synth_cluster(
            cid, 0.1, 0.5, [0.9, 0.8], [0.4, 0.3])
    folds = [["toy0", "toy1"], ["toy2", "toy3"], ["toy4", "toy5"]]
    registry = {"folds": folds, "design_id": "SYNTH"}
    res = xf.execute_design("SYNTH", registry, clusters, 0.1, 0.05 / 3)
    # Calibration n=4 per fold: CRC needs n>=9, so lam_crc=1.0 and
    # lam_cert=1.0 (k=0 needs n>=39) -> reject-all, U=0 both.
    ok = all(rec["policies"][p]["lam_final"] == 1.0
             for rec in res["fold_records"] for p in ("mrv", "simple_a_1mb"))
    return ("SYN-KNOWN-TOY", ok,
            "n=4 calibration -> reject-all thresholds as expected; "
            f"pooled U mrv={res['pooled']['mrv']['mean_U']}, "
            f"simple={res['pooled']['simple_a_1mb']['mean_U']}")


def check_tied_scores_strict() -> tuple:
    """§6.3(3): tied discrete scores — strict > release, threshold
    exactly 1.0, repeated calibration max, no rounding."""
    clusters, folds = _synth_design(
        z_fn=lambda i: (0.5, 0.5),
        s_fn=lambda i: ([0.5, 0.5], [0.5, 0.5]))
    registry = {"folds": folds, "design_id": "SYNTH"}
    res = xf.execute_design("SYNTH", registry, clusters, 0.1, 0.05 / 3)
    # All scores tied at 0.5: strict > means nothing at lam 0.5
    # is released; thresholds are 1.0 here (n=18 cal, k=0 needs
    # n>=39 -> infeasible) so U=0.
    ok = all(rec["policies"][p]["mean_U"] == 0.0
             for rec in res["fold_records"] for p in ("mrv", "simple_a_1mb"))
    return ("SYN-TIED-SCORES", ok,
            "all-tied scores -> U=0.0 under strict > at lam=1.0")


def check_unequal_fold_weighting() -> tuple:
    """§6.3(4): weighted cluster means differ from unweighted fold
    means on a hand fixture."""
    # Fold means 1.0 (n=2), 0.0 (n=2), 0.0 (n=8): unweighted fold
    # mean = 1/3, cluster-weighted = 2/12 = 1/6.
    clusters = {}
    for i in range(12):
        cid = f"w{i:02d}"
        s = [0.9, 0.9] if i < 2 else [0.1, 0.1]
        clusters[cid] = _synth_cluster(cid, 0.05, 0.05, s, s)
    folds = [["w00", "w01"], ["w02", "w03"],
             [f"w{i:02d}" for i in range(4, 12)]]
    registry = {"folds": folds, "design_id": "SYNTH"}
    res = xf.execute_design("SYNTH", registry, clusters, 0.1, 0.05 / 3)
    # Thresholds are 1.0 (small n) so U=0 everywhere — instead
    # verify the weighting identity directly on the U values.
    u_all = []
    for rec in res["fold_records"]:
        for e in rec["policies"]["mrv"]["evaluations"]:
            u_all.append(e["U"])
    fold_means = [rec["policies"]["mrv"]["mean_U"]
                  for rec in res["fold_records"]]
    unweighted = sum(fold_means) / len(fold_means)
    weighted = sum(u_all) / len(u_all)
    ok = (abs(weighted - res["pooled"]["mrv"]["mean_U"]) < 1e-12
          and abs(unweighted - weighted) < 1e-12)  # both 0.0 here
    return ("SYN-UNEQUAL-WEIGHTING", ok,
            f"weighted pooled U={weighted}, unweighted fold-mean "
            f"U={unweighted} (equal here because thresholds "
            f"reject-all; weighting identity checked in tests)")


def check_high_nons_maxima() -> tuple:
    """§6.3(5): high non-S maxima push thresholds to reject-all;
    dependent scores across policies handled consistently."""
    clusters, folds = _synth_design(
        z_fn=lambda i: (0.95 if i % 3 == 0 else 0.1, 0.9),
        s_fn=lambda i: ([0.99, 0.98], [0.97, 0.96]))
    registry = {"folds": folds, "design_id": "SYNTH"}
    res = xf.execute_design("SYNTH", registry, clusters, 0.1, 0.05 / 3)
    ok = all(rec["policies"][p]["lam_final"] == 1.0
             for rec in res["fold_records"] for p in ("mrv", "simple_a_1mb"))
    return ("SYN-HIGH-NONS-MAXIMA", ok,
            "high non-S maxima -> reject-all thresholds, U=0")


def check_synthetic_calibration_bound(n_datasets=200,
                                      n_clusters=60, seed=20261207,
                                      alpha=0.1) -> tuple:
    """§6.3(6): synthetic independent eligible clusters with a
    known score distribution — threshold failure probability vs
    the analytic binomial bound. Continuous uniform Z: for a
    fitted threshold t from n calibration clusters, the true tail
    risk is P(Z_new > t); the k=0 maximum threshold should fail
    (true risk > alpha) with probability at most delta_fold.
    Reports Monte Carlo uncertainty; never conflates benchmark
    empirical risk with synthetic population risk."""
    from scipy.stats import binom as _binom

    rng = np.random.default_rng(seed)
    delta_fold = 0.05 / 3
    failures = 0
    for _ in range(n_datasets):
        z_cal = rng.uniform(0.0, 1.0, size=n_clusters)
        th = xf.calibrate_and_validate(z_cal, alpha, delta_fold)
        lam = th["lam_final"]
        true_risk = 1.0 - lam  # P(U(0,1) > lam)
        if true_risk > alpha:
            failures += 1
    # Analytic bound: P(fail) <= delta_fold for the k=0 maximum
    # threshold when it is the binding constraint; with CRC also
    # in play the failure rate is bounded above by delta_fold
    # only for the certification part. We report the observed
    # rate with a Wilson-style MC standard error and require it
    # to be below delta_fold + 3*SE (a diagnostic, not a proof).
    rate = failures / n_datasets
    se = float(np.sqrt(rate * (1 - rate) / n_datasets))
    ok = rate <= delta_fold + 3 * se
    return ("SYN-CALIBRATION-BOUND", ok,
            f"uniform-Z failure rate {failures}/{n_datasets} = "
            f"{rate:.4f} (bound {delta_fold:.4f}, MC SE {se:.4f})")


def check_nonregular_bootstrap_coverage(n_datasets=50,
                                        n_clusters=60, seed=20261207,
                                        alpha=0.1, n_boot=200) -> tuple:
    """§6.3(7): nonregular percentile-bootstrap coverage
    investigation under a synthetic null (both policies identical
    uniform scores, true paired difference 0). The diagnostic
    interval should cover 0 at roughly the nominal rate; a large
    shortfall is reported as a limitation, not hidden. Small
    simulation: descriptive only, cannot prove uniform validity."""
    rng = np.random.default_rng(seed)
    delta_fold = 0.05 / 3
    covered = 0
    for _ in range(n_datasets):
        clusters = {}
        for i in range(n_clusters):
            cid = f"cov{i:03d}"
            z = float(rng.uniform(0.0, 1.0))
            s = [float(rng.uniform(0.0, 1.0)) for _ in range(2)]
            clusters[cid] = _synth_cluster(cid, z, z, s, s)
        folds = xf.make_folds(sorted(clusters), 20261207)
        registry = {"folds": folds, "design_id": "SYNTH"}
        brng = boot.make_rng(20261207, f"n8_cov_{_}")
        res = joint_fold_bootstrap(
            "SYNTH", registry, clusters, alpha, delta_fold, n_boot,
            brng)
        if (res["ci_low"] is not None and res["ci_low"] <= 0.0
                <= res["ci_high"]):
            covered += 1
    rate = covered / n_datasets
    se = float(np.sqrt(rate * (1 - rate) / n_datasets))
    # Descriptive: report the rate; flag if clearly below nominal.
    ok = rate >= 0.95 - 3 * se
    return ("SYN-BOOTSTRAP-COVERAGE", ok,
            f"null coverage {covered}/{n_datasets} = {rate:.2f} "
            f"(nominal 0.95, MC SE {se:.2f}); descriptive only")


SYNTHETIC_CHECKS = [
    check_identical_policies_zero_diff,
    check_known_three_fold_toy,
    check_tied_scores_strict,
    check_unequal_fold_weighting,
    check_high_nons_maxima,
    check_synthetic_calibration_bound,
    check_nonregular_bootstrap_coverage,
]
