"""N8 cross-fitting engine (E8 / N8.03–N8.08).

Leakage-aware three-fold pooled cluster-level risk certification
for the frozen MRV policy (``q``) vs the frozen simple comparator
(``q_simple`` = a*(1-b)) on HealthContradict canonical MEI
question-clusters.

Designs (protocol §0, §3.2):
  A81_RETROSPECTIVE — all 81 clusters; 54 cal / 27 test per fold.
    Proposal-aligned retrospective threshold cross-fitting; the
    original 20 DEV clusters are inside the evaluation population,
    so no unconditional certification or fresh confirmation claim.
  B61_DEV_DISJOINT_AMENDED — original 36 CAL + 25 TEST clusters
    only; 40/21, 41/20, 41/20 per fold. Recommended amended,
    development-disjoint frozen-policy evaluation. Still
    retrospective (all CAL/TEST data were scored and analysed in
    Phase 1 / N7); the risk statement is conditional on the fixed
    selection procedure and the i.i.d. eligible-cluster assumption.

Calibration (protocol §4.2–§4.3, exact arithmetic):
  CRC: smallest candidate t in {0,1} ∪ unique Z with
    (#{z > t} + 1) / (n + 1) <= alpha.
  Exact certification: largest k in [0, n-1] with
    BinomCDF(k, n, alpha) <= delta_fold, delta_fold = 0.05/3
    UNROUNDED; lambda_cert = Z_sorted[n-k-1]. No feasible k ->
    lambda_cert = 1.0 (infeasible nontrivial certification).
  lambda_final = max(lambda_crc, lambda_cert).
  Release rule: STRICT ``score > lambda_final``.
  Feasibility (verified): k=0 needs n>=39 at delta_fold=0.05/3;
  n=54 k=1 is NOT feasible at 0.05/3 (P=0.02367) but IS at 0.05.

The fast calibration here is cross-checked against the N7
reference ``utils.certification.calibrate`` in the test suite
(test_n8_certification.py::test_fast_calibrate_matches_n7);
it must agree exactly on every fixture, including ties.
"""

from __future__ import annotations

import bisect
import hashlib
import math
from functools import lru_cache as _lru_cache

import numpy as np
from scipy.stats import binom

from utils import certification as cert

# --- Design registry (protocol §0, §3.2) ---------------------------
DESIGNS = {
    "A81_RETROSPECTIVE": {
        "id": "A81_RETROSPECTIVE",
        "label": "A81 retrospective (all 81 clusters)",
        "n_clusters": 81,
        "include_original_splits": ("dev", "cal", "test"),
        "interpretation": "retrospective",
    },
    "B61_DEV_DISJOINT_AMENDED": {
        "id": "B61_DEV_DISJOINT_AMENDED",
        "label": "B61 amended development-disjoint (61 clusters)",
        "n_clusters": 61,
        "include_original_splits": ("cal", "test"),
        "interpretation": "amended",
    },
}

POLICIES = ("mrv", "simple_a_1mb")
POLICY_SCORE_COLUMN = {"mrv": "q", "simple_a_1mb": "q_simple"}

# Cross-cache join tolerance (protocol §2.3): scores compared
# without rounding first; 5e-7 is the N7 cross-cache tolerance.
JOIN_TOLERANCE = 5e-7
# q_simple = a*(1-b) is checked to recorded storage precision:
# a and b are stored at 6 decimals, so recomputation from the
# stored values can differ from stored q_simple by up to ~1e-6
# (observed max 9.49e-07 on the real cache).
QSIMPLE_FORMULA_TOLERANCE = 1e-6


class CrossfitError(ValueError):
    """Raised when an N8 input, fold or calibration invariant fails."""


# --- Feasibility arithmetic (protocol §4.3) -------------------------
def binom_cdf_le(k: int, n: int, alpha: float) -> float:
    """P(Binomial(n, alpha) <= k)."""
    return float(binom.cdf(k, n, alpha))


def feasible_ks(n: int, alpha: float, delta_fold: float) -> list:
    """All k in [0, n-1] with BinomCDF(k, n, alpha) <= delta_fold."""
    return [k for k in range(n)
            if binom_cdf_le(k, n, alpha) <= delta_fold]


@_lru_cache(maxsize=None)
def _max_feasible_k_cached(n: int, alpha: float,
                           delta_fold: float):
    """Cached max feasible k: k depends only on (n, alpha,
    delta_fold), never on the Z values, so the bootstrap can reuse
    it across all 10,000 replicates of one fold size."""
    ks = feasible_ks(n, alpha, delta_fold)
    return max(ks) if ks else None


def max_feasible_k(n: int, alpha: float, delta_fold: float):
    """Largest feasible k, or None when no k is feasible."""
    return _max_feasible_k_cached(n, alpha, delta_fold)


def crc_min_n(alpha: float) -> int:
    """Analytic minimum n for CRC: (0+1)/(n+1) <= alpha."""
    return int(math.ceil(1.0 / alpha - 1.0))


def cert_min_n(alpha: float, delta_fold: float) -> int:
    """Analytic minimum n for k=0 certification:
    (1-alpha)^n <= delta_fold."""
    return int(math.ceil(math.log(delta_fold) / math.log(1.0 - alpha)))


def six_event_total(delta_fold: float) -> float:
    """Union bound over the six prespecified policy-fold events."""
    return 6.0 * delta_fold


# --- Calibration (fast, N7-equivalent) ------------------------------
def calibrate_and_validate(z_values, alpha: float,
                           delta_fold: float) -> dict:
    """Calibrate one policy on one calibration set.

    ``z_values``: cluster-max non-S scores, one per eligible
    calibration cluster. Returns lam_crc, lam_cert, lam_final,
    k (max feasible order, None if infeasible), binom_cdf_k,
    n_eligible, threshold_feasible (k exists), and the CRC
    correction value (#{z > lam_crc} + 1) / (n + 1).

    Equivalent to ``certification.calibrate`` with
    delta_star=delta_fold; the test suite pins exact agreement,
    including ties and the n=0 reject-all case.
    """
    z_sorted = sorted(float(z) for z in z_values)
    n = len(z_sorted)
    if n == 0:
        return {
            "lam_crc": 1.0, "lam_cert": 1.0, "lam_final": 1.0,
            "k": None, "binom_cdf_k": None, "n_eligible": 0,
            "threshold_feasible": False,
            "crc_correction_value": None,
            "cal_any_error_count": None,
            "cal_any_error_count_crc": None,
            "cal_any_error_count_final": None,
            "cal_any_error_count_cert": None,
        }
    # CRC: smallest candidate t with (#{z>t}+1)/(n+1) <= alpha.
    # Candidates are {0, 1} union unique Z, scanned ascending.
    # With sorted Z, #{z > t} = n - bisect_right(Z, t).
    candidates = sorted({0.0, 1.0} | set(z_sorted))
    lam_crc = 1.0
    for t in candidates:
        above = n - bisect.bisect_right(z_sorted, t)
        if (above + 1) / (n + 1) <= alpha:
            lam_crc = t
            break
    above_crc = n - bisect.bisect_right(z_sorted, lam_crc)
    k = max_feasible_k(n, alpha, delta_fold)
    if k is None:
        lam_cert = 1.0
        cdf_k = None
    else:
        lam_cert = z_sorted[n - k - 1]
        cdf_k = binom_cdf_le(k, n, alpha)
    lam_final = max(lam_crc, lam_cert)
    # Calibration exceedance counts, named separately (N9 §5.2):
    # CRC count is #{Z > lam_crc}; final/cert counts are #{Z > lam}
    # at the corresponding threshold. For k=0 and strict >, the
    # final count MUST be zero (lam_final = max Z); the CRC count
    # may be nonzero. ``cal_any_error_count`` is kept as the CRC
    # count for backward compatibility with N8 readers; new code
    # must use the named counts.
    return {
        "lam_crc": float(lam_crc),
        "lam_cert": float(lam_cert),
        "lam_final": float(lam_final),
        "k": k,
        "binom_cdf_k": cdf_k,
        "n_eligible": n,
        "threshold_feasible": k is not None,
        "crc_correction_value": (above_crc + 1) / (n + 1),
        "cal_any_error_count": above_crc,
        "cal_any_error_count_crc": above_crc,
        "cal_any_error_count_final":
            n - bisect.bisect_right(z_sorted, lam_final),
        "cal_any_error_count_cert":
            n - bisect.bisect_right(z_sorted, lam_cert),
    }


def calibrate_matches_n7(z_values, alpha: float,
                         delta_fold: float) -> bool:
    """Cross-check the fast calibration against the N7 reference
    implementation (same inputs, same delta). Returns True only
    when lam_crc, lam_cert and lam_final agree exactly."""
    fast = calibrate_and_validate(z_values, alpha, delta_fold)
    ref_crc, ref_cert, ref_final = cert.calibrate(
        list(z_values), alpha, delta_fold)
    return (fast["lam_crc"] == ref_crc
            and fast["lam_cert"] == ref_cert
            and fast["lam_final"] == ref_final)


# --- Deterministic fold registry (protocol §3.2) --------------------
def make_folds(cluster_ids, seed: int = 20261207) -> list:
    """Deterministic 3-fold assignment (protocol §3.2, verbatim).

    Cluster IDs are sorted by exact UTF-8 bytes so the order is
    independent of parquet row ordering; a single permutation of
    the master seed is split into three folds. No score-, label-,
    group- or outcome-based search for folds.
    """
    ids = sorted((str(c) for c in cluster_ids),
                 key=lambda s: s.encode("utf-8"))
    if len(ids) != len(set(ids)):
        raise CrossfitError("duplicate cluster id in fold input")
    ix = np.random.default_rng(seed).permutation(len(ids))
    return [[ids[int(i)] for i in part]
            for part in np.array_split(ix, 3)]


def fold_registry_hash(folds, seed: int, algorithm: str = "make_folds") -> str:
    """Fingerprint of a frozen fold registry: SHA-256 over the
    canonical JSON of {algorithm, seed, folds}."""
    import json

    canonical = json.dumps(
        {"algorithm": algorithm, "seed": seed, "folds": folds},
        sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def build_fold_registry(clusters_by_id: dict, design_id: str,
                        seed: int = 20261207) -> dict:
    """Build the frozen fold registry for one design.

    ``clusters_by_id``: {cluster_id: cluster dict with
    ``original_split``}. Returns the registry dict with folds,
    hash, per-fold original-split counts and DEV overlap counts.
    Raises CrossfitError on any role violation (e.g. DEV present
    in a B61 design).
    """
    design = DESIGNS[design_id]
    allowed = set(design["include_original_splits"])
    selected = sorted(
        (cid for cid, cl in clusters_by_id.items()
         if cl["original_split"] in allowed),
        key=lambda s: str(s).encode("utf-8"))
    if len(selected) != design["n_clusters"]:
        raise CrossfitError(
            f"{design_id}: expected {design['n_clusters']} clusters, "
            f"found {len(selected)} with splits in {sorted(allowed)}")
    folds = make_folds(selected, seed)
    registry = {
        "design_id": design_id,
        "algorithm": "make_folds",
        "seed": seed,
        "folds": folds,
        "fold_sizes": [len(f) for f in folds],
        "registry_hash": fold_registry_hash(folds, seed),
        "n_clusters": len(selected),
    }
    # Per-fold original-split counts (selection lineage, §3.2).
    lineage = []
    for fi, fold in enumerate(folds):
        counts = {}
        for cid in fold:
            s = clusters_by_id[cid]["original_split"]
            counts[s] = counts.get(s, 0) + 1
        lineage.append({"fold_id": fi, "n_clusters": len(fold),
                        "original_split_counts": counts,
                        "original_dev_count": counts.get("dev", 0)})
        if design_id == "B61_DEV_DISJOINT_AMENDED" and counts.get("dev", 0):
            raise CrossfitError(
                f"B61 fold {fi} contains {counts['dev']} original DEV "
                f"clusters (must be zero in both roles)")
    registry["fold_lineage"] = lineage
    registry["total_original_dev"] = sum(
        l["original_dev_count"] for l in lineage)
    return registry


def assert_role_integrity(design_id: str, cal_ids, test_ids,
                          clusters_by_id: dict) -> None:
    """Per-fold role checks (§5.1): calibration/test disjoint,
    same IDs for both policies (enforced by construction — the
    caller passes one ID list per role), no DEV in B61 either role,
    and every test cluster calibrated twice across the three folds
    (checked by the caller over the full registry)."""
    cal, test = set(cal_ids), set(test_ids)
    if cal & test:
        raise CrossfitError(
            f"{design_id}: calibration/test overlap: "
            f"{sorted(cal & test)[:5]}")
    if design_id == "B61_DEV_DISJOINT_AMENDED":
        for role, ids in (("calibration", cal), ("test", test)):
            dev = [c for c in ids
                   if clusters_by_id[c]["original_split"] == "dev"]
            if dev:
                raise CrossfitError(
                    f"B61 {role} contains original DEV clusters: "
                    f"{dev[:5]}")


# --- Canonical cluster objects (protocol §2.3) ----------------------
CANONICAL_CONDITIONS = ("S", "C", "X", "I0")


def build_canonical_clusters(profiles_df) -> dict:
    """Build canonical cluster objects from the validated profile
    cache.

    ``profiles_df``: the validated frame (lowercase split labels,
    canonical + diagnostic rows). The e1 cross-cache join is
    validated separately by the caller before this runs. Returns
    {cluster_id: cluster dict} with private item arrays: q_mrv[10],
    q_simple[10], is_supported[10], condition[10], polarity[10],
    Z per policy, S scores per policy, counts, and original
    split/group. X2 and duplicate controls are excluded from Z and
    U (they are not canonical items).

    Raises CrossfitError on any structural violation (wrong
    canonical count, wrong per-polarity composition, missing
    scores, non-finite or out-of-range scores).
    """
    import pandas as pd

    canon = profiles_df[
        profiles_df["condition"].isin(CANONICAL_CONDITIONS)].copy()
    if len(canon) != 810:
        raise CrossfitError(
            f"canonical item count {len(canon)} != 810")
    clusters = {}
    for cid, grp in canon.groupby("cluster_id"):
        cid = str(cid)
        if len(grp) != 10:
            raise CrossfitError(
                f"cluster {cid}: {len(grp)} canonical items != 10")
        splits = set(str(s) for s in grp["split"].unique())
        if len(splits) != 1:
            raise CrossfitError(
                f"cluster {cid}: multiple splits {splits}")
        groups = set(str(g) for g in grp["group"].unique())
        if len(groups) != 1:
            raise CrossfitError(
                f"cluster {cid}: multiple groups {groups}")
        # Per-polarity composition: 1 S, 1 C, 2 X, 1 I0 each.
        for ans, sub in grp.groupby("proposed_answer"):
            conds = sorted(sub["condition"].tolist())
            if conds != ["C", "I0", "S", "X", "X"]:
                raise CrossfitError(
                    f"cluster {cid} answer {ans}: composition "
                    f"{conds} != ['C','I0','S','X','X']")
        q_mrv = [float(v) for v in grp["q"].tolist()]
        q_simple = [float(v) for v in grp["q_simple"].tolist()]
        for col, vals in (("q", q_mrv), ("q_simple", q_simple)):
            for v in vals:
                if not math.isfinite(v) or not (0.0 <= v <= 1.0):
                    raise CrossfitError(
                        f"cluster {cid}: {col} value {v} not finite "
                        f"in [0,1]")
        is_supported = [c == "S" for c in grp["condition"].tolist()]
        if sum(is_supported) != 2:
            raise CrossfitError(
                f"cluster {cid}: {sum(is_supported)} S items != 2")
        clusters[cid] = {
            "cluster_id": cid,
            "original_split": str(grp["split"].iloc[0]),
            "group": str(grp["group"].iloc[0]),
            "item_ids": [str(i) for i in grp["item_id"].tolist()],
            "condition": grp["condition"].tolist(),
            "polarity": [str(a) for a in
                         grp["proposed_answer"].tolist()],
            "q_mrv": q_mrv,
            "q_simple": q_simple,
            "is_supported": is_supported,
            "z": {
                "mrv": max(q for q, s in zip(q_mrv, is_supported)
                           if not s),
                "simple_a_1mb": max(
                    q for q, s in zip(q_simple, is_supported) if not s),
            },
            "s_scores": {
                "mrv": [q for q, s in zip(q_mrv, is_supported) if s],
                "simple_a_1mb": [q for q, s in
                                 zip(q_simple, is_supported) if s],
            },
            "n_items": 10,
            "n_s": 2,
            "n_nons": 8,
            "eligible": True,
        }
    if len(clusters) != 81:
        raise CrossfitError(
            f"canonical cluster count {len(clusters)} != 81")
    return clusters


# --- Fold execution (protocol §5) ------------------------------------
def evaluate_cluster(cluster: dict, policy: str, lam: float) -> dict:
    """Evaluate one cluster at a frozen threshold (strict >).

    Returns per-cluster counts; the caller aggregates. Z alone is
    NOT used to reconstruct item-level coverage (§5.2).
    """
    scores = (cluster["q_mrv"] if policy == "mrv"
              else cluster["q_simple"])
    s_scores = cluster["s_scores"][policy]
    accepted_s = sum(1 for q in s_scores if q > lam)
    accepted_nons = sum(
        1 for q, s in zip(scores, cluster["is_supported"])
        if not s and q > lam)
    z = cluster["z"][policy]
    return {
        "cluster_id": cluster["cluster_id"],
        "U": accepted_s / len(s_scores) if s_scores else None,
        "risk": 1.0 if z > lam else 0.0,
        "accepted_s": accepted_s,
        "supported_total": len(s_scores),
        "accepted_nons": accepted_nons,
        "nons_total": cluster["n_nons"],
        "total_accepted": accepted_s + accepted_nons,
        "total_items": cluster["n_items"],
        "lam": lam,
    }


def execute_fold(design_id: str, fold_id: int, cal_ids, test_ids,
                 clusters_by_id: dict, alpha: float,
                 delta_fold: float) -> dict:
    """Execute one fold for both policies (§5.1–§5.2).

    Thresholds are calibrated separately per policy on the SAME
    calibration IDs, frozen (hashed by the caller), and only then
    applied to the held-out fold. Returns the fold record with
    per-policy threshold records and test aggregates.
    """
    assert_role_integrity(design_id, cal_ids, test_ids, clusters_by_id)
    cal_clusters = [clusters_by_id[c] for c in cal_ids]
    test_clusters = [clusters_by_id[c] for c in test_ids]
    thresholds = {}
    for policy in POLICIES:
        z = [c["z"][policy] for c in cal_clusters]
        thresholds[policy] = calibrate_and_validate(
            z, alpha, delta_fold)
    rows = {}
    for policy in POLICIES:
        lam = thresholds[policy]["lam_final"]
        evals = [evaluate_cluster(c, policy, lam)
                 for c in test_clusters]
        n_test = len(evals)
        u_vals = [e["U"] for e in evals if e["U"] is not None]
        r_vals = [e["risk"] for e in evals]
        acc_s = sum(e["accepted_s"] for e in evals)
        sup_tot = sum(e["supported_total"] for e in evals)
        acc_nons = sum(e["accepted_nons"] for e in evals)
        nons_tot = sum(e["nons_total"] for e in evals)
        tot_acc = sum(e["total_accepted"] for e in evals)
        tot_items = sum(e["total_items"] for e in evals)
        rows[policy] = {
            "policy": policy,
            "n_cal": len(cal_clusters),
            "n_eligible_cal": thresholds[policy]["n_eligible"],
            "n_test": n_test,
            "n_test_eligible": n_test,
            "n_test_with_S": len(u_vals),
            "lam_crc": thresholds[policy]["lam_crc"],
            "lam_cert": thresholds[policy]["lam_cert"],
            "lam_final": lam,
            "k": thresholds[policy]["k"],
            "binom_cdf_k": thresholds[policy]["binom_cdf_k"],
            "threshold_feasible":
                thresholds[policy]["threshold_feasible"],
            "threshold_below_one": lam < 1.0,
            "cal_any_error_count":
                thresholds[policy]["cal_any_error_count"],
            # Named calibration exceedance counts (N9 §5.2):
            # CRC / final / cert thresholds separately. For k=0
            # and strict >, the final count must be zero.
            "cal_any_error_count_crc":
                thresholds[policy]["cal_any_error_count_crc"],
            "cal_any_error_count_final":
                thresholds[policy]["cal_any_error_count_final"],
            "cal_any_error_count_cert":
                thresholds[policy]["cal_any_error_count_cert"],
            "test_any_error_count": int(sum(r_vals)),
            "risk": (sum(r_vals) / len(r_vals)) if r_vals else None,
            "supported_accepted": acc_s,
            "supported_total": sup_tot,
            "nonS_accepted": acc_nons,
            "nonS_total": nons_tot,
            "total_accepted": tot_acc,
            "total_items": tot_items,
            "mean_U": (sum(u_vals) / len(u_vals)) if u_vals else None,
            # Coverage is ALL-item coverage (total accepted /
            # total items). Corrected in N9 (§5.1): N8 computed
            # acc_s / sup_tot here, which is supported-item
            # retention, not coverage. Retention is kept as its
            # own column; mean_U is the cluster mean of U.
            "coverage": (tot_acc / tot_items) if tot_items else None,
            "supported_item_retention":
                (acc_s / sup_tot) if sup_tot else None,
            "item_false_acceptance":
                (acc_nons / nons_tot) if nons_tot else None,
            "accepted_set_unsupported_fraction":
                (acc_nons / tot_acc) if tot_acc else None,
            "observed_positive_U":
                any(e["U"] is not None and e["U"] > 0.0
                    for e in evals),
            "evaluations": evals,
        }
    return {
        "design_id": design_id,
        "fold_id": fold_id,
        "n_cal": len(cal_ids),
        "n_test": len(test_ids),
        "thresholds": thresholds,
        "policies": rows,
    }


def execute_design(design_id: str, registry: dict,
                   clusters_by_id: dict, alpha: float,
                   delta_fold: float) -> dict:
    """Execute all three folds of one design (§5.2–§5.4).

    Returns fold records plus pooled aggregates (cluster-weighted
    means over held-out assignments) and the paired difference.
    """
    folds = registry["folds"]
    fold_records = []
    for f in range(3):
        test_ids = folds[f]
        cal_ids = [c for j in range(3) if j != f for c in folds[j]]
        fold_records.append(execute_fold(
            design_id, f, cal_ids, test_ids, clusters_by_id,
            alpha, delta_fold))
    # Pooled: average per-cluster U over all held-out assignments
    # (each cluster exactly once); risk = any-error clusters /
    # eligible held-out clusters; coverage from item denominators.
    pooled = {}
    for policy in POLICIES:
        u_all, r_all = [], []
        acc_s = sup_tot = acc_nons = nons_tot = 0
        tot_acc = tot_items = 0
        fold_us = []
        for rec in fold_records:
            row = rec["policies"][policy]
            for e in row["evaluations"]:
                if e["U"] is not None:
                    u_all.append(e["U"])
                r_all.append(e["risk"])
            acc_s += row["supported_accepted"]
            sup_tot += row["supported_total"]
            acc_nons += row["nonS_accepted"]
            nons_tot += row["nonS_total"]
            tot_acc += row["total_accepted"]
            tot_items += row["total_items"]
            fold_us.append(row["mean_U"])
        pooled[policy] = {
            "policy": policy,
            "n_clusters": len(u_all),
            "mean_U": (sum(u_all) / len(u_all)) if u_all else None,
            "risk": (sum(r_all) / len(r_all)) if r_all else None,
            "supported_accepted": acc_s,
            "supported_total": sup_tot,
            "nonS_accepted": acc_nons,
            "nonS_total": nons_tot,
            "total_accepted": tot_acc,
            "total_items": tot_items,
            # See the fold-row note above: coverage is all-item
            # coverage (N9 §5.1 correction); supported-item
            # retention is a separate column.
            "coverage": (tot_acc / tot_items) if tot_items else None,
            "supported_item_retention":
                (acc_s / sup_tot) if sup_tot else None,
            "item_false_acceptance":
                (acc_nons / nons_tot) if nons_tot else None,
            "accepted_set_unsupported_fraction":
                (acc_nons / tot_acc) if tot_acc else None,
            "fold_mean_U": fold_us,
        }
    # Paired difference: mean over held-out clusters of
    # (U_mrv - U_simple); must equal the difference of pooled
    # means to tolerance (checked by the caller / tests).
    paired = []
    for rec in fold_records:
        for e_m, e_s in zip(rec["policies"]["mrv"]["evaluations"],
                            rec["policies"]["simple_a_1mb"]
                            ["evaluations"]):
            if e_m["U"] is not None and e_s["U"] is not None:
                paired.append(e_m["U"] - e_s["U"])
    pooled_diff = ((pooled["mrv"]["mean_U"] - pooled["simple_a_1mb"]
                    ["mean_U"]) if pooled["mrv"]["mean_U"] is not None
                   and pooled["simple_a_1mb"]["mean_U"] is not None
                   else None)
    return {
        "design_id": design_id,
        "fold_records": fold_records,
        "pooled": pooled,
        "paired_diffs": paired,
        "pooled_diff": pooled_diff,
        "paired_mean_diff":
            (sum(paired) / len(paired)) if paired else None,
        "n_paired_clusters": len(paired),
        "positive_retention_count": {
            policy: sum(
                1 for rec in fold_records
                for e in rec["policies"][policy]["evaluations"]
                if e["U"] is not None and e["U"] > 0.0)
            for policy in POLICIES
        },
    }


def polarity_diagnostics(design_result: dict,
                         clusters_by_id: dict) -> list:
    """Yes/no polarity diagnostics (§5.4): aggregate per-polarity
    S retention at the frozen fold thresholds. Evidence-relative
    diagnostics only; no extra certification for polarity groups.
    """
    rows = []
    for rec in design_result["fold_records"]:
        for policy in POLICIES:
            lam = rec["policies"][policy]["lam_final"]
            for polarity in ("yes", "no"):
                acc = tot = 0
                for e in rec["policies"][policy]["evaluations"]:
                    cl = clusters_by_id[e["cluster_id"]]
                    for q, s, p in zip(
                            cl["q_mrv"] if policy == "mrv"
                            else cl["q_simple"],
                            cl["is_supported"], cl["polarity"]):
                        if s and p == polarity:
                            tot += 1
                            if q > lam:
                                acc += 1
                rows.append({
                    "design_id": design_result["design_id"],
                    "fold_id": rec["fold_id"],
                    "policy": policy,
                    "polarity": polarity,
                    "accepted_s": acc,
                    "supported_total": tot,
                    "retention": (acc / tot) if tot else None,
                })
    return rows
