"""N7 paired cluster-bootstrap engine (E7 / N7.07, N7.08).

The resampling unit is ALWAYS the independent sampling unit:
HealthContradict question-cluster, SciFact connected component,
HealthFC recorded cluster, MedHallu truthful–hallucinated pair.
Individual items inside a cluster are NEVER resampled
independently for cluster-level inference.

Corrected rules (vs the Phase 1 implementation):
- The SAME sampled cluster indices are used for both policies in
  every replicate (paired throughout). If a cluster is drawn three
  times it contributes three times — the sample is a list, never
  collapsed into a dict or set of IDs.
- In the nested H2 bootstrap, calibration AND test indices are
  sampled ONCE per replicate and shared across policies. The
  original code sampled them inside the per-policy loop, so MRV
  and simple were evaluated on different bootstrap samples.
- Randomness uses NumPy Generator with streams derived from the
  frozen master seed via SeedSequence. Python's process-dependent
  built-in hash is never used to derive seeds.
- Undefined replicates are counted and reported, never silently
  filtered until a desired interval is obtained.

p-value procedures: the LEGACY uncentered sign-tail procedure is
preserved verbatim for historical reproduction only. The corrected
null-based procedure is LOCKED (SAP 2026-12-08): the centered
(Hall) bootstrap, ``centered_bootstrap_p``. It is validated
against the synthetic null cases in N7.11B/S6 and is the reported
procedure for all primary endpoints; the legacy value is kept
alongside only as a historical record.
"""

from __future__ import annotations

import hashlib

import numpy as np

from utils import certification as cert


def stream_index(name: str) -> int:
    """Deterministic stream index from a name. Uses SHA-256, never
    Python's built-in hash() (which is process-dependent)."""
    digest = hashlib.sha256(name.encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "big") % (2 ** 31)


def make_rng(master_seed: int, stream_name: str) -> np.random.Generator:
    """Independent reproducible RNG stream for one analysis."""
    ss = np.random.SeedSequence(
        [int(master_seed), stream_index(stream_name)])
    return np.random.default_rng(ss)


def resample_indices(n: int, rng: np.random.Generator) -> np.ndarray:
    """n indices sampled with replacement from range(n)."""
    return rng.integers(0, n, size=n)


def resample_clusters(clusters, rng: np.random.Generator):
    """Resample a cluster list with replacement. Returns
    (sampled_clusters, indices). Multiplicity is preserved: a
    cluster drawn k times appears k times in the list."""
    idx = resample_indices(len(clusters), rng)
    return [clusters[int(i)] for i in idx], idx


def percentile_ci(values, confidence_level: float = 0.95):
    """Percentile interval of a bootstrap distribution. Returns
    (lo, hi) or (None, None) when there are no valid values."""
    vals = [v for v in values if v is not None]
    if not vals:
        return None, None
    alpha = 1.0 - confidence_level
    lo = float(np.percentile(vals, 100.0 * alpha / 2.0))
    hi = float(np.percentile(vals, 100.0 * (1.0 - alpha / 2.0)))
    return lo, hi


def bootstrap_p_two_sided_legacy(diffs) -> float:
    """LEGACY procedure (Phase 1, verbatim): twice the smaller
    fraction of uncentered bootstrap estimates on either side of
    zero. This is a rough bootstrap significance approximation, NOT
    a calibrated null-based test. Preserved for historical
    reproduction only; do not report as the corrected p-value."""
    diffs = np.asarray([d for d in diffs if d is not None], dtype=float)
    if len(diffs) == 0:
        return None
    p_le = float(np.mean(diffs <= 0))
    p_ge = float(np.mean(diffs >= 0))
    return float(min(1.0, 2.0 * min(p_le, p_ge)))


def centered_bootstrap_p(diffs, point_estimate: float):
    """LOCKED null-based procedure (Hall's centered bootstrap):
    shift the bootstrap distribution to be centered at 0, then
    p = mean(|centered| >= |point_estimate|).

    Status: LOCKED (SAP 2026-12-08, decision c). This is the
    reported p-value procedure for all primary endpoints,
    validated against synthetic null cases (S6)."""
    diffs = np.asarray([d for d in diffs if d is not None], dtype=float)
    if len(diffs) == 0 or point_estimate is None:
        return None
    centered = diffs - point_estimate
    return float(np.mean(np.abs(centered) >= abs(point_estimate)))


def cluster_permutation_p(paired_diffs, n_perm: int,
                          rng: np.random.Generator,
                          assume_exchangeable: bool = False):
    """Paired cluster permutation test: randomly flip the sign of
    each cluster's paired difference. Valid ONLY under
    exchangeability of the paired differences under the null; the
    caller must justify that assumption and set
    ``assume_exchangeable=True`` explicitly. Refuses to run
    otherwise."""
    if not assume_exchangeable:
        raise ValueError(
            "cluster_permutation_p requires assume_exchangeable=True "
            "with a documented justification; exchangeability is "
            "not assumed by default")
    diffs = np.asarray(paired_diffs, dtype=float)
    if len(diffs) == 0:
        return None
    observed = abs(float(np.mean(diffs)))
    if observed == 0.0:
        return 1.0
    count = 0
    for _ in range(n_perm):
        signs = rng.choice([-1.0, 1.0], size=len(diffs))
        if abs(float(np.mean(signs * diffs))) >= observed:
            count += 1
    # Never report a finite Monte Carlo p-value as literally zero.
    return float(max(count, 1) / n_perm) if count else float(1.0 / n_perm)


def paired_cluster_bootstrap(clusters, metric_fn_a, metric_fn_b,
                             n_boot: int, rng: np.random.Generator,
                             confidence_level: float = 0.95) -> dict:
    """Paired cluster bootstrap for a two-policy contrast.

    ``metric_fn_a`` / ``metric_fn_b`` each take a list of clusters
    (with multiplicity, as resampled) and return a float or None.
    The SAME sampled indices feed both functions in every
    replicate. Returns the full output record specified in N7.07.
    """
    n = len(clusters)
    if n == 0:
        raise ValueError("paired_cluster_bootstrap: no clusters")
    point_a = metric_fn_a(list(clusters))
    point_b = metric_fn_b(list(clusters))
    point = (point_a - point_b) if (point_a is not None
                                    and point_b is not None) else None
    diffs = []
    n_undefined = 0
    for _ in range(n_boot):
        sampled, _idx = resample_clusters(clusters, rng)
        a = metric_fn_a(sampled)
        b = metric_fn_b(sampled)
        if a is None or b is None:
            n_undefined += 1
            continue
        diffs.append(float(a - b))
    lo, hi = percentile_ci(diffs, confidence_level)
    se = float(np.std(diffs, ddof=1)) if len(diffs) > 1 else None
    return {
        "point_estimate": point,
        "point_a": point_a,
        "point_b": point_b,
        "ci_low": lo,
        "ci_high": hi,
        "confidence_level": confidence_level,
        "ci_method": "percentile (locked SAP 2026-12-08)",
        "n_clusters": n,
        "n_bootstrap": n_boot,
        "n_valid_bootstrap": len(diffs),
        "n_undefined_bootstrap": n_undefined,
        "standard_error": se,
        "p_legacy": bootstrap_p_two_sided_legacy(diffs),
        "p_method": "centered (Hall) bootstrap (locked SAP 2026-12-08); p_legacy is the historical uncentered value",
        "p_corrected":
            centered_bootstrap_p(diffs, point) if point is not None
            else None,
        "status": "valid" if diffs else "undefined",
        "diffs": diffs,
    }


def nested_bootstrap_h2(cal_clusters, test_clusters, design: dict,
                        n_boot: int, rng: np.random.Generator,
                        policies=("mrv", "simple"),
                        paired: bool = True,
                        confidence_level: float = 0.95) -> dict:
    """Corrected nested bootstrap for H2 (N7.08).

    Per replicate: sample calibration indices ONCE and test indices
    ONCE, then use the SAME samples for both policies (paired=True,
    the corrected algorithm). With paired=False the ORIGINAL DEFECT
    is reproduced: indices are sampled inside the per-policy loop,
    so the two policies see different bootstrap samples (legacy
    reproduction only).

    For per-group designs, sampling is stratified within group, but
    the indices are still shared across policies within each group.
    For pooled designs, the pooled cluster populations are
    resampled.

    Returns point estimate, paired difference distribution, CI,
    legacy p-value, and feasibility diagnostics.
    """
    if len(policies) != 2:
        raise ValueError("nested_bootstrap_h2 expects exactly 2 policies")
    pol_a, pol_b = policies
    kind = design["kind"]

    def point_retention(policy):
        cal_out = cert.calibrate_design(cal_clusters, policy, design)
        if kind == "per-group":
            lam = {g: v["lam_final"] for g, v in cal_out.items()}
        else:
            lam = {"pooled": cal_out["pooled"]["lam_final"]}
        ev = cert.evaluate_policy_on_clusters(test_clusters, lam, policy)
        return ev["U_mean"]

    u_a = point_retention(pol_a)
    u_b = point_retention(pol_b)
    point_diff = ((u_a or 0.0) - (u_b or 0.0)) if (
        u_a is not None and u_b is not None) else None

    # Grouping for stratified sampling (per-group design only).
    if kind == "per-group":
        groups = sorted({c["group"] for c in cal_clusters})
        cal_by_g = {g: [c for c in cal_clusters if c["group"] == g]
                    for g in groups}
        test_by_g = {g: [c for c in test_clusters if c["group"] == g]
                     for g in groups}
    else:
        groups = ["pooled"]
        cal_by_g = {"pooled": list(cal_clusters)}
        test_by_g = {"pooled": list(test_clusters)}

    def sample_once(by_g):
        """Sample indices once per group; returns {group: sampled}."""
        out = {}
        for g in groups:
            pool = by_g[g]
            idx = resample_indices(len(pool), rng)
            out[g] = [pool[int(i)] for i in idx]
        return out

    def sample_per_policy(by_g):
        """LEGACY (defective): fresh indices per policy."""
        return {pol: sample_once(by_g) for pol in policies}

    def retention_for(policy, cal_sample, test_sample):
        cal_out = cert.calibrate_design(
            [c for g in groups for c in cal_sample[g]], policy, design)
        if kind == "per-group":
            lam = {g: v["lam_final"] for g, v in cal_out.items()}
        else:
            lam = {"pooled": cal_out["pooled"]["lam_final"]}
        test_all = [c for g in groups for c in test_sample[g]]
        ev = cert.evaluate_policy_on_clusters(test_all, lam, policy)
        return ev["U_mean"], lam

    diffs = []
    n_nontrivial = 0
    n_reject_all = 0
    n_positive = 0
    n_undefined = 0
    lam_final_values = {pol_a: [], pol_b: []}
    for _ in range(n_boot):
        if paired:
            cal_sample = sample_once(cal_by_g)
            test_sample = sample_once(test_by_g)
            cal_by_pol = {pol: cal_sample for pol in policies}
            test_by_pol = {pol: test_sample for pol in policies}
        else:
            cal_by_pol = sample_per_policy(cal_by_g)
            test_by_pol = sample_per_policy(test_by_g)
        u = {}
        lam = {}
        for pol in policies:
            u_val, lam_val = retention_for(
                pol, cal_by_pol[pol], test_by_pol[pol])
            u[pol] = u_val
            lam[pol] = lam_val
            lam_final_values[pol].append(lam_val)
        if u[pol_a] is None or u[pol_b] is None:
            n_undefined += 1
            continue
        diffs.append(float(u[pol_a] - u[pol_b]))
        if any(v < 1.0 for v in lam[pol_a].values()):
            n_nontrivial += 1
        else:
            n_reject_all += 1
        if u[pol_a] > 0.0:
            n_positive += 1
    lo, hi = percentile_ci(diffs, confidence_level)
    return {
        "contrast": f"H2: U({pol_a}) - U({pol_b}), {design['label']}",
        "design": design["label"],
        "paired": paired,
        "point_estimate": point_diff,
        "U_mrv": u_a,
        "U_simple": u_b,
        "ci_low": lo,
        "ci_high": hi,
        "confidence_level": confidence_level,
        "ci_method": "percentile (locked SAP 2026-12-08)",
        "p_legacy": bootstrap_p_two_sided_legacy(diffs),
        "p_method": "centered (Hall) bootstrap (locked SAP 2026-12-08); p_legacy is the historical uncentered value",
        "p_corrected":
            centered_bootstrap_p(diffs, point_diff)
            if point_diff is not None else None,
        "n_bootstrap": n_boot,
        "n_valid_bootstrap": len(diffs),
        "n_undefined_bootstrap": n_undefined,
        "n_resamples_with_nontrivial_mrv_lambda": n_nontrivial,
        "n_resamples_reject_all": n_reject_all,
        "n_resamples_positive_mrv_retention": n_positive,
        "feasibility_frequency":
            (n_nontrivial / n_boot) if n_boot else None,
        "reject_all_frequency":
            (n_reject_all / n_boot) if n_boot else None,
        "positive_retention_frequency":
            (n_positive / n_boot) if n_boot else None,
        "status": "valid" if diffs else "undefined",
        "diffs": diffs,
    }
