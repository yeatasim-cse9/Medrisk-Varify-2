"""N9 risk diagnostics (protocol N9 §5–§10).

Pure functions only: no I/O, no secrets, no network. All calibration
reuses :mod:`utils.crossfit` (``calibrate_and_validate``,
``make_folds``, ``build_fold_registry``, ``build_canonical_clusters``,
``binom_cdf_le``, ``max_feasible_k``, ``DESIGNS``) rather than
reimplementing it.

Policy definitions (protocol §8):

* ``mrv`` — frozen MRV score ``q = s`` if the predicted verdict
  ``V == "S"`` else ``0``.
* ``simple_a_1mb`` — frozen simple comparator ``q_simple = a*(1-b)``.
* ``continuous_s`` — the ungated continuous score ``s``.
* ``a_gated`` — the protocol §8 diagnostic ablation: the raw support
  score ``a`` gated by the predicted verdict, i.e. ``a`` if ``V ==
  "S"`` else ``0``. This is distinct from ``q = s*1[V=S]``: ``q``
  gates the conflict-discounted score ``s``, while ``a_gated`` gates
  the raw support ``a`` (no ``(1-b)`` opposition discount, no ``D``
  discount). It exists only to separate the effect of the verdict
  gate from the effect of the conflict discount; it is not a
  release candidate.

Metric conventions (protocol §5.1, corrected):

* ``coverage`` is all-item coverage (total accepted / total items).
* ``supported_item_retention`` is accepted S / total S.
* ``mean_U`` / ``U`` is the cluster mean of per-cluster U.
* Release is strict ``score > lambda``; ties are rejected.
* Zero denominators give ``None`` (undefined), never ``0.0``.
* Sensitivity cells are labelled ``exploratory`` except the original
  ``(alpha=0.10, delta_star=0.05)`` reference cell. No best-cell
  selection is performed anywhere.
* Risk–utility curves are descriptive/oracle (test-label-based) and
  are never valid operating points.
"""

from __future__ import annotations

import math

import numpy as np

from utils import crossfit as xf
from utils import metrics as _metrics

POLICIES_N9 = ("mrv", "simple_a_1mb", "continuous_s", "a_gated")

# Frozen score-formula parameters (protocol §7.1).
TAU0 = 0.4
TAU_X = 0.7
ETA_DEFAULT = 0.0
ZETA_DEFAULT = 1.0

# Reference budget (protocol §9): the original (alpha, delta_star).
REFERENCE_ALPHA = 0.10
REFERENCE_DELTA_STAR = 0.05

_REQUIRED_PROFILE_COLUMNS = (
    "a", "b", "D", "s", "V", "n_unique_sources",
)


# --- Cluster construction -------------------------------------------------
def build_n9_clusters(profiles_df) -> dict:
    """Build N9-format clusters from the validated profile frame.

    Calls :func:`utils.crossfit.build_canonical_clusters` for
    structural validation (raises on violations), then attaches
    per-item arrays in frame order (``a``, ``b``, ``D``, ``s``,
    ``V``, ``n_unique_sources``) plus ``policy_scores``,
    ``z_by_policy`` (max over non-S items) and
    ``s_items_by_policy`` (scores of S items) for all four
    :data:`POLICIES_N9` policies.

    Missing required score columns raise :class:`ValueError`;
    missing/non-finite/out-of-range frozen scores raise via
    ``build_canonical_clusters``. No score is ever defaulted.
    """
    import pandas as pd

    missing = [c for c in _REQUIRED_PROFILE_COLUMNS
               if c not in profiles_df.columns]
    if missing:
        raise xf.CrossfitError(
            f"build_n9_clusters: missing required columns {missing}; "
            "no score filling is performed")
    df = profiles_df.copy()
    df["split"] = df["split"].astype(str).str.lower()
    clusters = xf.build_canonical_clusters(df)
    canon = df[df["condition"].isin(xf.CANONICAL_CONDITIONS)]
    by_id = {str(cid): grp for cid, grp in
             canon.groupby("cluster_id")}
    for cid, cl in clusters.items():
        grp = by_id[cid]
        a = [float(v) for v in grp["a"].tolist()]
        b = [float(v) for v in grp["b"].tolist()]
        d = [float(v) for v in grp["D"].tolist()]
        s = [float(v) for v in grp["s"].tolist()]
        v = [str(x) for x in grp["V"].tolist()]
        n_unique = [int(x) for x in grp["n_unique_sources"].tolist()]
        for col, vals in (("a", a), ("b", b), ("D", d), ("s", s)):
            for val in vals:
                if not math.isfinite(val) or not (0.0 <= val <= 1.0):
                    raise xf.CrossfitError(
                        f"cluster {cid}: {col} value {val} not finite "
                        "in [0,1]")
        policy_scores = {
            "mrv": list(cl["q_mrv"]),
            "simple_a_1mb": list(cl["q_simple"]),
            "continuous_s": list(s),
            "a_gated": [av if vv == "S" else 0.0
                        for av, vv in zip(a, v)],
        }
        is_supported = cl["is_supported"]
        cl["a"] = a
        cl["b"] = b
        cl["D"] = d
        cl["s"] = s
        cl["V"] = v
        cl["n_unique_sources"] = n_unique
        cl["policy_scores"] = policy_scores
        cl["z_by_policy"] = {
            p: max(sc for sc, sup in zip(scores, is_supported)
                   if not sup)
            for p, scores in policy_scores.items()
        }
        cl["s_items_by_policy"] = {
            p: [sc for sc, sup in zip(scores, is_supported) if sup]
            for p, scores in policy_scores.items()
        }
    return clusters


def policy_scores(cluster: dict, policy: str) -> list:
    """Per-item scores (10 floats, frame order) for one policy.

    Raises ``ValueError`` for an unknown policy or a cluster with
    no scores for the policy — never defaults to zeros.
    """
    if policy not in POLICIES_N9:
        raise ValueError(
            f"unknown N9 policy {policy!r}; expected one of "
            f"{list(POLICIES_N9)}")
    stored = cluster.get("policy_scores")
    if stored is not None:
        if policy in stored:
            return [float(v) for v in stored[policy]]
        # A cluster that carries a policy_scores map is
        # authoritative for it: a missing policy is refused, never
        # derived from another array (that would silently fill).
        raise ValueError(
            f"cluster {cluster.get('cluster_id')!r} has no scores "
            f"for policy {policy!r}; refusing to fill with defaults")
    # Fallback derivation, only for crossfit-format clusters that
    # carry no policy_scores map at all.
    if policy == "mrv" and "q_mrv" in cluster:
        return [float(v) for v in cluster["q_mrv"]]
    if policy == "simple_a_1mb" and "q_simple" in cluster:
        return [float(v) for v in cluster["q_simple"]]
    if policy == "continuous_s" and "s" in cluster:
        return [float(v) for v in cluster["s"]]
    if policy == "a_gated" and "a" in cluster and "V" in cluster:
        return [float(av) if vv == "S" else 0.0
                for av, vv in zip(cluster["a"], cluster["V"])]
    raise ValueError(
        f"cluster {cluster.get('cluster_id')!r} has no scores for "
        f"policy {policy!r}; refusing to fill with defaults")


def _cluster_z(cluster: dict, policy: str) -> float:
    """Max non-S (gold) score for a policy in one cluster."""
    stored = cluster.get("z_by_policy")
    if stored is not None and policy in stored:
        return float(stored[policy])
    scores = policy_scores(cluster, policy)
    is_supported = cluster["is_supported"]
    return max(sc for sc, sup in zip(scores, is_supported)
               if not sup)


# --- Descriptive summaries ------------------------------------------------
def score_distribution(values) -> dict:
    """Distribution summary (protocol §8).

    Quantiles use ``numpy.percentile`` with ``method="linear"``.
    Empty input gives ``n == 0`` and ``None`` statistics.
    """
    vals = [float(v) for v in values]
    for v in vals:
        if not math.isfinite(v):
            raise ValueError(
                "score_distribution: non-finite value encountered")
    if not vals:
        return {"n": 0, "n_zero": 0, "n_unique": 0, "mean": None,
                "median": None, "q05": None, "q25": None,
                "q75": None, "q90": None, "q95": None, "q99": None,
                "min": None, "max": None}
    arr = np.asarray(vals, dtype=float)
    qs = np.percentile(arr, [5, 25, 50, 75, 90, 95, 99],
                       method="linear")
    return {"n": len(vals),
            "n_zero": sum(1 for v in vals if v == 0.0),
            "n_unique": len(set(vals)),
            "mean": float(np.mean(arr)),
            "median": float(qs[2]),
            "q05": float(qs[0]),
            "q25": float(qs[1]),
            "q75": float(qs[3]),
            "q90": float(qs[4]),
            "q95": float(qs[5]),
            "q99": float(qs[6]),
            "min": float(np.min(arr)),
            "max": float(np.max(arr))}


def cluster_margins(cluster: dict, policy: str) -> dict:
    """Within-cluster margins ``S_i - Z`` (protocol §8).

    ``Z`` is the max non-S score; margins are per supported item.
    A large local margin does not guarantee release under a global
    threshold.
    """
    scores = policy_scores(cluster, policy)
    is_supported = cluster["is_supported"]
    nons = [sc for sc, sup in zip(scores, is_supported) if not sup]
    s_items = [sc for sc, sup in zip(scores, is_supported) if sup]
    z = max(nons) if nons else None
    if z is None or not s_items:
        return {"Z": z,
                "Smin": min(s_items) if s_items else None,
                "Smax": max(s_items) if s_items else None,
                "Smean": (sum(s_items) / len(s_items))
                         if s_items else None,
                "margins": [],
                "n_positive_margins": 0,
                "any_positive": False,
                "both_positive": False,
                "none_positive": True,
                "n_s_gt_z": 0}
    margins = [float(sv - z) for sv in s_items]
    n_pos = sum(1 for m in margins if m > 0.0)
    return {"Z": float(z),
            "Smin": float(min(s_items)),
            "Smax": float(max(s_items)),
            "Smean": float(sum(s_items) / len(s_items)),
            "margins": margins,
            "n_positive_margins": n_pos,
            "any_positive": n_pos > 0,
            "both_positive": len(margins) == 2 and n_pos == 2,
            "none_positive": n_pos == 0,
            "n_s_gt_z": n_pos}


def ap_auroc(scores, labels) -> dict:
    """AP and AUROC for S vs non-S (protocol §8).

    Positive class is S. Labels may be booleans, 0/1 ints, or
    condition strings (``"S"`` is positive). Tie handling matches
    sklearn: :func:`utils.metrics.average_precision` groups tied
    scores into one threshold (verified against
    ``sklearn.metrics.average_precision_score`` in the N7 suite)
    and :func:`utils.metrics.auroc` is the Mann-Whitney U statistic
    with ties counting 0.5 (verified against
    ``sklearn.metrics.roc_auc_score``). Either metric is ``None``
    when its denominator is empty (no positives / no negatives).
    """
    y = []
    for lab in labels:
        if isinstance(lab, str):
            y.append(1 if lab == "S" else 0)
        else:
            y.append(1 if bool(lab) else 0)
    s = [float(v) for v in scores]
    if len(y) != len(s):
        raise ValueError("ap_auroc: scores/labels length mismatch")
    return {"AP": _metrics.average_precision(y, s),
            "AUROC": _metrics.auroc(y, s),
            "n_pos": sum(y),
            "n_neg": len(y) - sum(y),
            "positive_class": "S"}


# --- Score-formula checks (protocol §7.1) ---------------------------------
def score_formula_checks(clusters, eta: float = 0.0,
                         zeta: float = 1.0, tau0: float = 0.4,
                         tau_x: float = 0.7) -> list:
    """Independent float64 recomputation of the frozen identities.

    ``clusters`` is a dict of N9 clusters (or an iterable of them).
    One dict per check with ``passed``/``failed`` and counts:

    (a) ``q <= s <= simple <= 1`` for every canonical item, with
        ``simple = a*(1-b)`` recomputed independently;
    (b) ``V != "S"`` implies ``s <= tau0`` (boundary cases
        included: ``h < tau0``, ``min(a,b) >= tau_x``, ``a <= b``);
    (c) ``q == s`` if ``V == "S"`` else ``0.0``;
    (d) ``D == 0`` iff ``n_unique_sources < 2``;
    (e) no-k inactive: at ``eta == 0``,
        ``s == a*(1-b)*(1-zeta*D)``. Tolerance is 1e-6, not 1e-12:
        the cached ``a``/``b``/``D``/``s`` values are stored at 6
        decimals, so recomputation from the stored values differs
        from the stored ``s`` by up to 9.49e-07 (measured on the
        local cache); 1e-12 holds only for full-precision
        recomputation. The same 1e-6 storage tolerance applies to
        check (a) (measured max ``s - simple`` is 9.49e-07);
    (f) ``q_simple == a*(1-b)`` within 1e-6.

    The original metric is never called twice: every quantity is
    recomputed from the stored ``a``/``b``/``D``/``V`` primitives.
    """
    if isinstance(clusters, dict):
        cluster_list = list(clusters.values())
    else:
        cluster_list = list(clusters)
    checks = {
        "a": {"id": "a", "name": "q_le_s_le_simple_le_1",
              "n_checked": 0, "n_failed": 0, "max_abs_error": 0.0},
        "b": {"id": "b", "name": "nons_verdict_implies_s_le_tau0",
              "n_checked": 0, "n_failed": 0, "max_abs_error": 0.0},
        "c": {"id": "c", "name": "q_gate",
              "n_checked": 0, "n_failed": 0, "max_abs_error": 0.0},
        "d": {"id": "d", "name": "D_zero_iff_single_source",
              "n_checked": 0, "n_failed": 0, "max_abs_error": 0.0,
              "n_missing": 0},
        "e": {"id": "e", "name": "no_k_inactive",
              "n_checked": 0, "n_failed": 0, "max_abs_error": 0.0},
        "f": {"id": "f", "name": "q_simple_formula",
              "n_checked": 0, "n_failed": 0, "max_abs_error": 0.0},
    }
    for cl in cluster_list:
        q = policy_scores(cl, "mrv")
        q_simple = policy_scores(cl, "simple_a_1mb")
        s_list = policy_scores(cl, "continuous_s")
        a_list = [float(v) for v in cl["a"]]
        b_list = [float(v) for v in cl["b"]]
        d_list = [float(v) for v in cl["D"]]
        v_list = [str(x) for x in cl["V"]]
        n_unique = cl.get("n_unique_sources")
        k_list = cl.get("k")
        n = len(a_list)
        if not (len(b_list) == len(d_list) == len(s_list)
                == len(v_list) == len(q) == len(q_simple) == n):
            raise ValueError(
                f"cluster {cl.get('cluster_id')!r}: per-item arrays "
                "have mismatched lengths; refusing to check")
        for i in range(n):
            a, b, dval = a_list[i], b_list[i], d_list[i]
            s, qv, qs = s_list[i], q[i], q_simple[i]
            vv = v_list[i]
            simple = float(a * (1.0 - b))
            # (a) q <= s <= simple <= 1 (1e-6 storage tolerance;
            # cached values are rounded to 6 decimals).
            checks["a"]["n_checked"] += 1
            viol = max(0.0, qv - s, s - simple, simple - 1.0)
            if viol > 1e-6:
                checks["a"]["n_failed"] += 1
            checks["a"]["max_abs_error"] = max(
                checks["a"]["max_abs_error"], viol)
            # (b) V != S implies s <= tau0.
            if vv != "S":
                checks["b"]["n_checked"] += 1
                viol_b = max(0.0, s - tau0)
                if viol_b > 1e-12:
                    checks["b"]["n_failed"] += 1
                checks["b"]["max_abs_error"] = max(
                    checks["b"]["max_abs_error"], viol_b)
            # (c) q == s if V == S else 0.
            checks["c"]["n_checked"] += 1
            expected_q = s if vv == "S" else 0.0
            err_c = abs(qv - expected_q)
            if err_c > 1e-12:
                checks["c"]["n_failed"] += 1
            checks["c"]["max_abs_error"] = max(
                checks["c"]["max_abs_error"], err_c)
            # (d) D == 0 iff n_unique_sources < 2.
            if n_unique is None:
                checks["d"]["n_missing"] += 1
            else:
                checks["d"]["n_checked"] += 1
                single = int(n_unique[i]) < 2
                if (dval == 0.0) != single:
                    checks["d"]["n_failed"] += 1
                    checks["d"]["max_abs_error"] = max(
                        checks["d"]["max_abs_error"],
                        abs(dval) if single else 1.0)
            # (e) no-k inactive at eta == 0.
            checks["e"]["n_checked"] += 1
            if eta == 0.0:
                expected_s = float(a * (1.0 - b) * (1.0 - zeta * dval))
            else:
                if k_list is None:
                    raise ValueError(
                        "score_formula_checks: eta != 0 requires "
                        "the cluster 'k' array")
                expected_s = float(a * (1.0 - b)
                                   * (1.0 - eta * float(k_list[i]))
                                   * (1.0 - zeta * dval))
            err_e = abs(s - expected_s)
            if err_e > 1e-6:
                checks["e"]["n_failed"] += 1
            checks["e"]["max_abs_error"] = max(
                checks["e"]["max_abs_error"], err_e)
            # (f) q_simple == a*(1-b) within 1e-6.
            checks["f"]["n_checked"] += 1
            err_f = abs(qs - simple)
            if err_f > 1e-6:
                checks["f"]["n_failed"] += 1
            checks["f"]["max_abs_error"] = max(
                checks["f"]["max_abs_error"], err_f)
    out = []
    for key in ("a", "b", "c", "d", "e", "f"):
        row = checks[key]
        row["passed"] = row["n_failed"] == 0
        row["failed"] = not row["passed"]
        out.append(row)
    return out


# --- Per-cluster evaluation with explicit scores ---------------------------
def evaluate_cluster_scores(cluster: dict, scores, lam: float) -> dict:
    """Mirror of :func:`utils.crossfit.evaluate_cluster` taking an
    explicit per-item score list.

    Needed for ``continuous_s`` and ``a_gated``, which
    ``xf.evaluate_cluster`` cannot evaluate. Strict ``>`` release;
    ``U`` is ``None`` when the cluster has no S items; ``risk``
    is ``0.0`` when it has no non-S items. Length mismatch or
    non-finite scores raise ``ValueError`` (never filled).
    """
    is_supported = list(cluster["is_supported"])
    sc = [float(v) for v in scores]
    if len(sc) != len(is_supported):
        raise ValueError(
            f"cluster {cluster.get('cluster_id')!r}: {len(sc)} scores "
            f"for {len(is_supported)} items; refusing to fill")
    for v in sc:
        if not math.isfinite(v):
            raise ValueError(
                f"cluster {cluster.get('cluster_id')!r}: non-finite "
                "score; refusing to evaluate")
    if not math.isfinite(float(lam)):
        raise ValueError("evaluate_cluster_scores: non-finite lambda")
    s_scores = [v for v, sup in zip(sc, is_supported) if sup]
    nons = [v for v, sup in zip(sc, is_supported) if not sup]
    accepted_s = sum(1 for v in s_scores if v > lam)
    accepted_nons = sum(1 for v in nons if v > lam)
    z = max(nons) if nons else None
    return {
        "cluster_id": cluster["cluster_id"],
        "U": (accepted_s / len(s_scores)) if s_scores else None,
        "risk": (1.0 if z > lam else 0.0) if z is not None else 0.0,
        "accepted_s": accepted_s,
        "supported_total": len(s_scores),
        "accepted_nons": accepted_nons,
        "nons_total": len(nons),
        "total_accepted": accepted_s + accepted_nons,
        "total_items": len(sc),
        "lam": float(lam),
    }


def _aggregate_evals(evals) -> dict:
    """Fold/pooled aggregates from per-cluster evaluations.

    ``U`` is the cluster mean over clusters with a defined U;
    ``risk`` the cluster mean of any-error; ``coverage`` is
    all-item coverage; denominators of zero give ``None``.
    """
    u_vals = [e["U"] for e in evals if e["U"] is not None]
    r_vals = [e["risk"] for e in evals]
    acc_s = sum(e["accepted_s"] for e in evals)
    sup_tot = sum(e["supported_total"] for e in evals)
    acc_nons = sum(e["accepted_nons"] for e in evals)
    nons_tot = sum(e["nons_total"] for e in evals)
    tot_acc = sum(e["total_accepted"] for e in evals)
    tot_items = sum(e["total_items"] for e in evals)
    return {
        "n_S_total": sup_tot,
        "n_S_accepted": acc_s,
        "n_nonS_total": nons_tot,
        "n_nonS_accepted": acc_nons,
        "n_total": tot_items,
        "n_accepted": tot_acc,
        "U": (sum(u_vals) / len(u_vals)) if u_vals else None,
        "risk": (sum(r_vals) / len(r_vals)) if r_vals else None,
        "coverage": (tot_acc / tot_items) if tot_items else None,
        "supported_item_retention":
            (acc_s / sup_tot) if sup_tot else None,
        "item_FA": (acc_nons / nons_tot) if nons_tot else None,
        "unsupported_fraction":
            (acc_nons / tot_acc) if tot_acc else None,
    }


def _scope_strings(design_id: str) -> tuple:
    """(scope, assumption_status) for a design id."""
    info = xf.DESIGNS.get(design_id, {})
    interpretation = info.get("interpretation", design_id)
    if interpretation == "retrospective":
        return ("retrospective",
                "retrospective — conditional on fixed selection; "
                "no unconditional certification")
    if interpretation == "amended":
        return ("amended",
                "amended — retrospective, development-disjoint; "
                "no unconditional certification")
    return (str(design_id), "descriptive — synthetic or unregistered "
            "design; no certification claim")


def _calibrate_fold(cal_clusters, policy: str, alpha: float,
                    delta_fold: float) -> dict:
    """Calibrate one policy on one calibration set via crossfit."""
    z_values = [_cluster_z(c, policy) for c in cal_clusters]
    return xf.calibrate_and_validate(z_values, alpha, delta_fold)


# --- Certification bottleneck decomposition (protocol §9) ------------------
def threshold_decomposition(design_id, registry, clusters, policies,
                            alpha, delta_star) -> list:
    """One row per (fold, policy, threshold_mode) (protocol §9).

    Modes: ``zero`` (lambda 0, strict positive-score reference, not
    certified), ``crc``, ``cert``, ``final`` (max of crc/cert),
    ``reject_all`` (lambda 1). Thresholds are calibrated per policy
    on the same calibration IDs via ``xf.calibrate_and_validate``;
    held-out evaluation uses strict ``>``; no gold is used to
    select release. ``delta_fold = delta_star / 3`` (unrounded).
    """
    delta_fold = float(delta_star) / 3.0
    scope, assumption_status = _scope_strings(design_id)
    folds = registry["folds"]
    rows = []
    for fold_id in range(3):
        test_ids = list(folds[fold_id])
        cal_ids = [c for j in range(3) if j != fold_id
                   for c in folds[j]]
        cal_clusters = [clusters[c] for c in cal_ids]
        test_clusters = [clusters[c] for c in test_ids]
        for policy in policies:
            cal = _calibrate_fold(cal_clusters, policy, alpha,
                                  delta_fold)
            modes = {"zero": 0.0, "crc": cal["lam_crc"],
                     "cert": cal["lam_cert"],
                     "final": cal["lam_final"], "reject_all": 1.0}
            for mode, lam in modes.items():
                evals = [evaluate_cluster_scores(
                    c, policy_scores(c, policy), lam)
                    for c in test_clusters]
                agg = _aggregate_evals(evals)
                rows.append({
                    "design_id": design_id,
                    "fold_id": fold_id,
                    "policy": policy,
                    "threshold_mode": mode,
                    "n_cal_eligible": cal["n_eligible"],
                    "n_test_eligible": len(test_ids),
                    "k": cal["k"],
                    "alpha": float(alpha),
                    "delta": delta_fold,
                    "lambda_crc": cal["lam_crc"],
                    "lambda_cert": cal["lam_cert"],
                    "lambda_used": float(lam),
                    "cal_exceedances_crc":
                        cal["cal_any_error_count_crc"],
                    "cal_exceedances_final":
                        cal["cal_any_error_count_final"],
                    "cal_exceedances_cert":
                        cal["cal_any_error_count_cert"],
                    "n_S_total": agg["n_S_total"],
                    "n_S_accepted": agg["n_S_accepted"],
                    "n_nonS_total": agg["n_nonS_total"],
                    "n_nonS_accepted": agg["n_nonS_accepted"],
                    "n_total": agg["n_total"],
                    "n_accepted": agg["n_accepted"],
                    "U": agg["U"],
                    "risk": agg["risk"],
                    "coverage": agg["coverage"],
                    "item_FA": agg["item_FA"],
                    "unsupported_fraction":
                        agg["unsupported_fraction"],
                    "scope": scope,
                    "assumption_status": assumption_status,
                })
    return rows


# --- Sensitivity grid (protocol §10) ---------------------------------------
def _sensitivity_fold_row(design_id, registry, clusters, policy,
                          alpha, delta_star, fold_id, label,
                          is_reference) -> tuple:
    """Final-threshold fold row + its held-out evaluations."""
    delta_fold = float(delta_star) / 3.0
    folds = registry["folds"]
    test_ids = list(folds[fold_id])
    cal_ids = [c for j in range(3) if j != fold_id
               for c in folds[j]]
    cal_clusters = [clusters[c] for c in cal_ids]
    test_clusters = [clusters[c] for c in test_ids]
    cal = _calibrate_fold(cal_clusters, policy, alpha, delta_fold)
    lam = cal["lam_final"]
    evals = [evaluate_cluster_scores(c, policy_scores(c, policy), lam)
             for c in test_clusters]
    agg = _aggregate_evals(evals)
    row = {
        "design_id": design_id,
        "fold_id": fold_id,
        "policy": policy,
        "alpha": float(alpha),
        "delta_star": float(delta_star),
        "delta_fold": delta_fold,
        "k": cal["k"],
        "lambda_crc": cal["lam_crc"],
        "lambda_cert": cal["lam_cert"],
        "lambda_final": lam,
        "n_cal_eligible": cal["n_eligible"],
        "n_test_eligible": len(test_ids),
        "cal_exceedances_crc": cal["cal_any_error_count_crc"],
        "cal_exceedances_final": cal["cal_any_error_count_final"],
        "cal_exceedances_cert": cal["cal_any_error_count_cert"],
        "n_S_total": agg["n_S_total"],
        "n_S_accepted": agg["n_S_accepted"],
        "n_nonS_total": agg["n_nonS_total"],
        "n_nonS_accepted": agg["n_nonS_accepted"],
        "n_total": agg["n_total"],
        "n_accepted": agg["n_accepted"],
        "U": agg["U"],
        "risk": agg["risk"],
        "coverage": agg["coverage"],
        "item_FA": agg["item_FA"],
        "unsupported_fraction": agg["unsupported_fraction"],
        "label": label,
        "is_reference": is_reference,
    }
    return row, evals


def sensitivity_grid(design_id, registry, clusters, policies,
                     alphas=(0.05, 0.10, 0.15, 0.20),
                     delta_stars=(0.025, 0.05, 0.10)) -> tuple:
    """Prespecified sensitivity grid (protocol §10).

    Returns ``(fold_rows, pooled_rows)``. For one design with the
    default grid and three policies this is 12 combinations x 3
    policies x 3 folds = 108 fold rows and 36 pooled rows; across
    both designs that is 216 fold cells and 72 pooled rows. Each
    cell is labelled ``exploratory`` except the original
    ``(0.10, 0.05)`` reference cell. Pooled rows are
    cluster-weighted (mean over held-out clusters) and item-count
    summed — never an unweighted fold average. No best-cell
    selection is performed.
    """
    fold_rows, pooled_rows = [], []
    for alpha in alphas:
        for delta_star in delta_stars:
            is_reference = (float(alpha) == REFERENCE_ALPHA
                            and float(delta_star)
                            == REFERENCE_DELTA_STAR)
            label = "reference" if is_reference else "exploratory"
            for policy in policies:
                all_evals = []
                for fold_id in range(3):
                    row, evals = _sensitivity_fold_row(
                        design_id, registry, clusters, policy,
                        alpha, delta_star, fold_id, label,
                        is_reference)
                    fold_rows.append(row)
                    all_evals.extend(evals)
                agg = _aggregate_evals(all_evals)
                pooled_rows.append({
                    "design_id": design_id,
                    "policy": policy,
                    "alpha": float(alpha),
                    "delta_star": float(delta_star),
                    "delta_fold": float(delta_star) / 3.0,
                    "n_clusters": len(all_evals),
                    "n_S_total": agg["n_S_total"],
                    "n_S_accepted": agg["n_S_accepted"],
                    "n_nonS_total": agg["n_nonS_total"],
                    "n_nonS_accepted": agg["n_nonS_accepted"],
                    "n_total": agg["n_total"],
                    "n_accepted": agg["n_accepted"],
                    "U": agg["U"],
                    "risk": agg["risk"],
                    "coverage": agg["coverage"],
                    "item_FA": agg["item_FA"],
                    "unsupported_fraction":
                        agg["unsupported_fraction"],
                    "label": label,
                    "is_reference": is_reference,
                })
    return fold_rows, pooled_rows


# --- Extreme-cluster influence (protocol §10) ------------------------------
def extreme_influence(design_id, registry, clusters, policy,
                      alpha, delta_fold) -> list:
    """Top-Z and leave-one-calibration-cluster-out influence.

    Returns a flat list of dicts: one ``row_kind == "fold"`` dict
    per fold (top-3 calibration Z values, number tied at the max,
    gap to the second distinct value, original threshold and U),
    plus one ``row_kind == "loo"`` dict per calibration cluster
    (removed cluster id, threshold change, U change, infeasible
    flag). LOO thresholds are recomputed with the reduced n and
    the original ``alpha``/``delta_fold`` and evaluated on the
    same held-out clusters. This is counterfactual sensitivity,
    never an improved certified result; no cluster is deleted.
    """
    folds = registry["folds"]
    out = []
    for fold_id in range(3):
        test_ids = list(folds[fold_id])
        cal_ids = [c for j in range(3) if j != fold_id
                   for c in folds[j]]
        cal_clusters = [clusters[c] for c in cal_ids]
        test_clusters = [clusters[c] for c in test_ids]
        z_values = [_cluster_z(c, policy) for c in cal_clusters]
        cal = xf.calibrate_and_validate(z_values, alpha, delta_fold)
        lam = cal["lam_final"]
        evals = [evaluate_cluster_scores(
            c, policy_scores(c, policy), lam) for c in test_clusters]
        u_orig = _aggregate_evals(evals)["U"]
        z_sorted_desc = sorted(z_values, reverse=True)
        top3 = z_sorted_desc[:3]
        z_max = z_sorted_desc[0] if z_sorted_desc else None
        n_tied = sum(1 for z in z_values if z == z_max)
        distinct_below = [z for z in set(z_values) if z < z_max]
        second = max(distinct_below) if distinct_below else None
        gap = (z_max - second) if second is not None else None
        out.append({
            "row_kind": "fold",
            "design_id": design_id,
            "fold_id": fold_id,
            "policy": policy,
            "n_cal": len(cal_ids),
            "top3_z": top3,
            "n_tied_at_max": n_tied,
            "gap_to_second_distinct": gap,
            "lam_final": lam,
            "U": u_orig,
            "k": cal["k"],
        })
        for removed_id, removed_z in zip(cal_ids, z_values):
            z_loo = [z for cid, z in zip(cal_ids, z_values)
                     if cid != removed_id]
            cal_loo = xf.calibrate_and_validate(
                z_loo, alpha, delta_fold)
            lam_loo = cal_loo["lam_final"]
            evals_loo = [evaluate_cluster_scores(
                c, policy_scores(c, policy), lam_loo)
                for c in test_clusters]
            u_loo = _aggregate_evals(evals_loo)["U"]
            out.append({
                "row_kind": "loo",
                "design_id": design_id,
                "fold_id": fold_id,
                "policy": policy,
                "removed_cluster_id": removed_id,
                "n_cal_loo": len(z_loo),
                "lam_final_original": lam,
                "lam_final_loo": lam_loo,
                "threshold_change": lam_loo - lam,
                "U_original": u_orig,
                "U_loo": u_loo,
                "U_change": ((u_loo - u_orig)
                             if u_loo is not None
                             and u_orig is not None else None),
                "infeasible": cal_loo["k"] is None,
                "k_loo": cal_loo["k"],
            })
    return out


# --- Risk–utility curve (protocol §10) -------------------------------------
def risk_utility_curve(design_id, registry, clusters, policy,
                       thresholds=None) -> list:
    """Descriptive risk–utility envelope over a threshold grid.

    Grid is 0, 0.05, ..., 1.0 plus the exact observed-score
    breakpoints for the policy. Evaluated over all clusters in the
    design (test labels used, hence oracle/descriptive). Every row
    is marked ``curve_kind == "descriptive_oracle"``: the curve is
    never a valid operating point and no threshold on it is
    certified.
    """
    design_ids = [c for fold in registry["folds"] for c in fold]
    design_clusters = [clusters[c] for c in design_ids]
    if thresholds is None:
        grid = [round(i * 0.05, 10) for i in range(21)]
        observed = set()
        for c in design_clusters:
            observed.update(policy_scores(c, policy))
        thresholds = sorted(set(grid) | set(float(v)
                                            for v in observed))
    rows = []
    for lam in thresholds:
        lam = float(lam)
        evals = [evaluate_cluster_scores(
            c, policy_scores(c, policy), lam) for c in design_clusters]
        agg = _aggregate_evals(evals)
        rows.append({
            "design_id": design_id,
            "policy": policy,
            "threshold": lam,
            "risk": agg["risk"],
            "U": agg["U"],
            "coverage": agg["coverage"],
            "unsupported_fraction": agg["unsupported_fraction"],
            "n_clusters": len(evals),
            "n_items": agg["n_total"],
            "n_accepted": agg["n_accepted"],
            "n_S_accepted": agg["n_S_accepted"],
            "n_nonS_accepted": agg["n_nonS_accepted"],
            "curve_kind": "descriptive_oracle",
            "note": "TEST-label-based descriptive curve; never a "
                    "valid operating point",
        })
    return rows


# --- Policy overlap (protocol §8) ------------------------------------------
def _threshold_for(thresholds, policy, fold_id: int) -> float:
    """Resolve a frozen per-fold threshold from ``thresholds``.

    Accepted shapes: ``{policy: {fold_id: lam}}``,
    ``{policy: lam}``, or ``{(fold_id, policy): lam}``.
    """
    if not isinstance(thresholds, dict):
        raise ValueError("thresholds must be a dict")
    if policy in thresholds:
        value = thresholds[policy]
        if isinstance(value, dict):
            if fold_id not in value:
                raise ValueError(
                    f"no threshold for policy {policy!r} fold "
                    f"{fold_id}")
            return float(value[fold_id])
        return float(value)
    key = (fold_id, policy)
    if key in thresholds:
        return float(thresholds[key])
    raise ValueError(
        f"no threshold for policy {policy!r} fold {fold_id}")


def policy_overlap(design_id, registry, clusters, policy_a,
                   policy_b, thresholds) -> dict:
    """Accepted item-ID overlap between two policies (protocol §8).

    Accepted sets are taken at the frozen per-fold thresholds for
    each policy. Reports the symmetric difference size, the
    supported / non-S overlap counts, the Jaccard index (``None``
    when the union is empty), and ``exact_tie_cases`` — the number
    of items whose score is exactly equal to either policy's frozen
    fold threshold (boundary ties; strict ``>`` rejects them).
    Equal aggregate counts with different accepted item IDs give a
    nonzero symmetric difference: overlap is a paired item-level
    comparison, not a count comparison.
    """
    folds = registry["folds"]
    accepted_a, accepted_b = set(), set()
    accepted_a_s, accepted_b_s = set(), set()
    accepted_a_nons, accepted_b_nons = set(), set()
    exact_ties = 0
    n_clusters = 0
    for fold_id in range(3):
        lam_a = _threshold_for(thresholds, policy_a, fold_id)
        lam_b = _threshold_for(thresholds, policy_b, fold_id)
        for cid in folds[fold_id]:
            cl = clusters[cid]
            n_clusters += 1
            scores_a = policy_scores(cl, policy_a)
            scores_b = policy_scores(cl, policy_b)
            for item_id, sa, sb, sup in zip(
                    cl["item_ids"], scores_a, scores_b,
                    cl["is_supported"]):
                if sa == lam_a or sb == lam_b:
                    exact_ties += 1
                if sa > lam_a:
                    accepted_a.add(item_id)
                    (accepted_a_s if sup else accepted_a_nons).add(
                        item_id)
                if sb > lam_b:
                    accepted_b.add(item_id)
                    (accepted_b_s if sup else accepted_b_nons).add(
                        item_id)
    union = accepted_a | accepted_b
    inter = accepted_a & accepted_b
    return {
        "design_id": design_id,
        "policy_a": policy_a,
        "policy_b": policy_b,
        "n_clusters": n_clusters,
        "n_accepted_a": len(accepted_a),
        "n_accepted_b": len(accepted_b),
        "n_overlap": len(inter),
        "symmetric_difference_size": len(accepted_a ^ accepted_b),
        "overlap_S": len(accepted_a_s & accepted_b_s),
        "overlap_nonS": len(accepted_a_nons & accepted_b_nons),
        "jaccard": (len(inter) / len(union)) if union else None,
        "exact_tie_cases": exact_ties,
    }


# --- Feasibility arithmetic (protocol §9) -----------------------------------
def feasibility_table(ns, alpha: float = 0.10,
                      delta_fold: float = 0.05 / 3) -> list:
    """Exact feasible certification order per n (scipy binom).

    ``max_feasible_k`` is the largest ``k`` in ``[0, n-1]`` with
    ``BinomCDF(k, n, alpha) <= delta_fold`` — the order the
    calibration actually uses; ``None`` when no k is feasible.
    Its inverse is :func:`min_n_for_k`: the smallest n at which a
    given k becomes feasible. Verified values at ``alpha=0.10``,
    ``delta_fold=0.05/3``: k=0 min n=39, k=1 min n=58, k=2 min
    n=75, k=3 min n=91.
    """
    rows = []
    for n in ns:
        n = int(n)
        if n < 1:
            raise ValueError("feasibility_table: n must be >= 1")
        found = xf.max_feasible_k(n, alpha, delta_fold)
        cdf_found = (xf.binom_cdf_le(found, n, alpha)
                     if found is not None else None)
        rows.append({"n": n, "max_feasible_k": found,
                     "binom_cdf_k": cdf_found,
                     "feasible": found is not None})
    return rows


def min_n_for_k(k: int, alpha: float = 0.10,
                delta_fold: float = 0.05 / 3) -> int:
    """Smallest n for which k is feasible (``k`` in ``[0, n-1]``)."""
    k = int(k)
    if k < 0:
        raise ValueError("min_n_for_k: k must be >= 0")
    n = k + 1
    while n <= 100000:
        if xf.binom_cdf_le(k, n, alpha) <= delta_fold:
            return n
        n += 1
    raise ValueError("min_n_for_k: no feasible n <= 100000")


# --- X2 counting and paired release/rejection (protocol §11) ---------------
def count_x2_by_cluster(profiles_df, population=None) -> dict:
    """Count X2-condition items by cluster and polarity.

    Pure counting over rows with ``condition == "X2"`` only — I0
    and DUP rows never contribute. ``population`` locks the scope
    and is required: pass a non-empty string naming the scope
    (e.g. ``"original TEST only"``; the caller supplies the
    already-scoped frame) or a non-empty iterable of split labels
    to filter on. Missing or empty ``population`` raises
    ``ValueError`` (undefined scope is refused).
    """
    if population is None:
        raise ValueError(
            "count_x2_by_cluster: population scope is required; "
            "pass an explicit population definition (scope string "
            "or split labels)")
    if isinstance(population, str):
        if not population.strip():
            raise ValueError(
                "count_x2_by_cluster: population scope must not be "
                "empty")
        scope_label = population.strip()
        frame = profiles_df
    elif isinstance(population, (list, tuple, set, frozenset)):
        if len(population) == 0:
            raise ValueError(
                "count_x2_by_cluster: population scope must not be "
                "empty")
        wanted = {str(s).lower() for s in population}
        frame = profiles_df[
            profiles_df["split"].astype(str).str.lower().isin(wanted)]
        scope_label = sorted(wanted)
    else:
        raise ValueError(
            "count_x2_by_cluster: population must be a scope string "
            "or an iterable of split labels")
    for col in ("condition", "cluster_id", "proposed_answer"):
        if col not in profiles_df.columns:
            raise ValueError(
                f"count_x2_by_cluster: missing column {col!r}")
    x2 = frame[frame["condition"].astype(str) == "X2"]
    by_cluster: dict = {}
    by_polarity = {"yes": 0, "no": 0}
    for _, row in x2.iterrows():
        cid = str(row["cluster_id"])
        pol = str(row["proposed_answer"]).lower()
        entry = by_cluster.setdefault(cid, {"yes": 0, "no": 0})
        if pol in ("yes", "no"):
            entry[pol] += 1
            by_polarity[pol] += 1
    return {"n_x2_total": int(len(x2)),
            "n_clusters_with_x2": len(by_cluster),
            "by_cluster": by_cluster,
            "by_polarity": by_polarity,
            "population": scope_label}


def paired_release_rejection(clusters_by_id, fold_thresholds,
                             policy: str = "mrv") -> dict:
    """Paired S-release / X-rejection (protocol §11).

    For each cluster, using its per-fold frozen threshold
    (``fold_thresholds`` maps ``cluster_id -> lam`` for the fold
    the cluster was tested in) and the policy's per-item scores:
    an S item is released iff its score is strictly ``> lam``; an
    X item is rejected iff its score is ``<= lam``. A pair
    succeeds iff its S is released AND both X items of that
    polarity are rejected. Denominator is all valid S-X pairs
    (one S x two X orders per polarity = 4 pairs per cluster when
    all items are present). The conditional rate is success among
    pairs whose S was released; it is ``None`` (``undefined``
    ``True``) when no S was released. Strict ``>`` for S and
    ``<=`` for X; ties never count as release.
    """
    n_pairs = 0
    n_success = 0
    n_s_released = 0
    denominator_s_released = 0
    for cid, cl in clusters_by_id.items():
        if cid not in fold_thresholds:
            raise ValueError(
                f"paired_release_rejection: no frozen threshold "
                f"for cluster {cid!r}")
        lam = float(fold_thresholds[cid])
        scores = policy_scores(cl, policy)
        conditions = [str(c) for c in cl["condition"]]
        polarities = [str(p) for p in cl["polarity"]]
        if not (len(scores) == len(conditions)
                == len(polarities)):
            raise ValueError(
                f"paired_release_rejection: cluster {cid!r} arrays "
                "have mismatched lengths")
        for pol in ("yes", "no"):
            s_idx = [i for i, (c, p) in
                     enumerate(zip(conditions, polarities))
                     if c == "S" and p == pol]
            x_idx = [i for i, (c, p) in
                     enumerate(zip(conditions, polarities))
                     if c == "X" and p == pol]
            if not s_idx or not x_idx:
                continue
            x_both_rejected = all(scores[i] <= lam for i in x_idx)
            for si in s_idx:
                released = scores[si] > lam
                if released:
                    n_s_released += 1
                    denominator_s_released += len(x_idx)
                for _ in x_idx:
                    n_pairs += 1
                    if released and x_both_rejected:
                        n_success += 1
    return {
        "policy": policy,
        "n_pairs": n_pairs,
        "n_success": n_success,
        "success_rate": (n_success / n_pairs) if n_pairs else None,
        "n_s_released": n_s_released,
        "success_given_s_released":
            (n_success / denominator_s_released)
            if denominator_s_released else None,
        "denominator_s_released": denominator_s_released,
        "undefined": denominator_s_released == 0,
    }
