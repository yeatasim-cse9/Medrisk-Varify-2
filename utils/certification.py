"""N7 certification engine (E2 / N7.05B, N7.08).

Cluster-level Conformal Risk Control plus exact order-statistic
certification, ported verbatim from the Phase 1 implementation
(scripts/05_cluster_crc_cert_and_stats.py, Appendix A calibration
contract) so legacy reproduction is faithful. The corrected N7
work uses the same calibration function; what changes is the
resampling around it (see utils/bootstrap.py).

Definitions (per eligible cluster G):
    Z(G)  = max{q_i : i in G, y_i != S}      (worst non-supported item)
    L_lam(G) = 1{Z(G) > lam}                 (empirical cluster loss)
    U_lam(G) = mean over S items of 1{q_i > lam}
               (evidence-consistent retention)
Release rule: release item x iff q(x) > lam_final (STRICT
inequality; a score exactly equal to the threshold is rejected,
S4). A score of lam_final = 1.0 is deterministic reject-all.

Designs (protocol N7.05B):
  guide per-group:      alpha Action 0.05 / General 0.15, delta* 0.025
  pooled sensitivity:   alpha 0.10, delta* 0.025
  proposal pooled:      alpha 0.10, delta* 0.05  (N7 bridge to N8)
"""

from __future__ import annotations

import math

from scipy.stats import binom

# Design registry (protocol N7.05B).
DESIGNS = {
    "guide_per_group": {
        "kind": "per-group",
        "alpha": {"Clinical-Action": 0.05, "General": 0.15},
        "delta_star": 0.025,
        "label": "Original guide per-group",
    },
    "pooled_sensitivity": {
        "kind": "pooled",
        "alpha": 0.10,
        "delta_star": 0.025,
        "label": "Original guide pooled sensitivity",
    },
    "proposal_pooled": {
        "kind": "pooled",
        "alpha": 0.10,
        "delta_star": 0.05,
        "label": "Original proposal pooled fixed split",
    },
}


def binom_cdf(j: int, n: int, alpha: float) -> float:
    """P(Binomial(n, alpha) <= j)."""
    return float(binom.cdf(j, n, alpha))


def feasible_k(n: int, alpha: float, delta_star: float) -> list:
    """All certification orders k with binom_cdf(k, n, alpha) <=
    delta*. This is the exact criterion; T38 pins the n=54 case:
    k=1 feasible at delta*=0.05 but NOT at delta*=0.05/3."""
    return [j for j in range(n) if binom_cdf(j, n, alpha) <= delta_star]


def cert_order_feasible(n: int, alpha: float, delta_star: float,
                        k: int) -> bool:
    return k in feasible_k(n, alpha, delta_star)


def crc_min_n(alpha: float) -> int:
    """Analytic minimum n_r for CRC with k=0 errors:
    (0+1)/(n+1) <= alpha  <=>  n >= 1/alpha - 1."""
    return int(math.ceil(1.0 / alpha - 1.0))


def cert_min_n(alpha: float, delta_star: float) -> int:
    """Analytic minimum n_r for k=0 order-statistic certification:
    (1-alpha)^n <= delta*  <=>  n >= log(delta*)/log(1-alpha)."""
    return int(math.ceil(math.log(delta_star) / math.log(1.0 - alpha)))


def calibrate(Z, alpha: float, delta_star: float):
    """Z: list of cluster-max scores q over non-supported items, one
    per eligible calibration cluster.
    Returns (lam_crc, lam_cert, lam_final). Verbatim from Phase 1.
    n == 0 -> (1.0, 1.0, 1.0): deterministic reject-all."""
    Z_sorted = sorted(Z)
    n = len(Z_sorted)
    if n == 0:
        return 1.0, 1.0, 1.0
    candidates = sorted({0.0, 1.0} | set(Z_sorted))
    lam_crc = next(
        (t for t in candidates
         if (sum(z > t for z in Z_sorted) + 1) / (n + 1) <= alpha),
        1.0)
    fk = feasible_k(n, alpha, delta_star)
    lam_cert = (Z_sorted[n - max(fk) - 1] if fk else 1.0)
    lam_final = max(lam_crc, lam_cert)
    return lam_crc, lam_cert, lam_final


# --- Cluster objects -------------------------------------------------
# A cluster is a plain dict:
#   {"cluster_id", "group", "split",
#    "eligible": bool,                       # has >= 1 non-S item
#    "z": {policy: float | None},            # max q over non-S items
#    "s_scores": {policy: [q of S items]},
#    "n_items": int, "n_s": int, "n_nons": int}

def build_clusters(items, policies) -> list:
    """Build cluster objects from item rows.

    ``items``: iterable of dicts with cluster_id, group, split,
    condition ("S"/"C"/"X"/"I0"/...), and one score column per
    policy (``q_<policy>`` or the policy name itself). A policy
    score of None means the item has no score under that policy.
    X2 and duplicate controls are excluded by the caller (they are
    not part of the primary certification item set, T16/T17).
    """
    by_cluster = {}
    for it in items:
        cid = it["cluster_id"]
        cl = by_cluster.setdefault(cid, {
            "cluster_id": cid,
            "group": it.get("group"),
            "split": it.get("split"),
            "z": {p: None for p in policies},
            "s_scores": {p: [] for p in policies},
            "n_items": 0, "n_s": 0, "n_nons": 0,
        })
        cl["n_items"] += 1
        is_s = it["condition"] == "S"
        if is_s:
            cl["n_s"] += 1
        else:
            cl["n_nons"] += 1
        for p in policies:
            q = it.get(f"q_{p}", it.get(p))
            if q is None:
                continue
            if is_s:
                cl["s_scores"][p].append(float(q))
            else:
                cur = cl["z"][p]
                cl["z"][p] = float(q) if cur is None else max(cur, float(q))
    out = []
    for cl in by_cluster.values():
        cl["eligible"] = cl["n_nons"] > 0
        out.append(cl)
    return out


def cluster_retention(cluster: dict, policy: str, lam: float):
    """U_lam(G): fraction of S items released. None when the cluster
    contains no S items (denominator zero — reported explicitly,
    never silently 0.0)."""
    scores = cluster["s_scores"][policy]
    if not scores:
        return None
    return float(sum(1 for q in scores if q > lam)) / len(scores)


def cluster_risk(cluster: dict, policy: str, lam: float):
    """L_lam(G): 1 if the cluster-max non-S score exceeds lam.
    None when the cluster is not eligible (no non-S items)."""
    if not cluster["eligible"]:
        return None
    z = cluster["z"][policy]
    if z is None:
        return None
    return 1.0 if z > lam else 0.0


def evaluate_policy_on_clusters(clusters, lam_by_group, policy,
                                group_key="group") -> dict:
    """Evaluate one policy on test clusters at per-group thresholds.

    ``lam_by_group``: {group: lam} or {"pooled": lam} (applied to
    every cluster). Returns per-cluster rows plus aggregates with
    denominators recorded. Undefined quantities are None.
    """
    def lam_for(cl):
        if "pooled" in lam_by_group:
            return lam_by_group["pooled"]
        return lam_by_group[cl[group_key]]

    rows = []
    for cl in clusters:
        lam = lam_for(cl)
        u = cluster_retention(cl, policy, lam)
        r = cluster_risk(cl, policy, lam)
        rows.append({
            "cluster_id": cl["cluster_id"],
            "group": cl[group_key],
            "lam": lam,
            "U": u,
            "risk": r,
            "n_s": cl["n_s"],
            "n_nons": cl["n_nons"],
            "accepted_s": sum(1 for q in cl["s_scores"][policy]
                              if q > lam),
            "accepted_nons": None,  # needs item-level scores; see below
        })
    u_vals = [r["U"] for r in rows if r["U"] is not None]
    r_vals = [r["risk"] for r in rows if r["risk"] is not None]
    n_s_total = sum(r["n_s"] for r in rows)
    accepted_s = sum(r["accepted_s"] for r in rows)
    return {
        "rows": rows,
        "U_mean": (float(sum(u_vals) / len(u_vals)) if u_vals else None),
        "n_clusters_with_s": len(u_vals),
        "n_clusters": len(rows),
        "risk": (float(sum(r_vals) / len(r_vals)) if r_vals else None),
        "n_eligible_clusters": len(r_vals),
        "coverage_s": (accepted_s / n_s_total) if n_s_total else None,
        "n_s_items": n_s_total,
        "accepted_s_items": accepted_s,
        "nontrivial": any(r["lam"] < 1.0 for r in rows),
    }


def calibrate_design(cal_clusters, policy: str, design: dict) -> dict:
    """Calibrate thresholds for one policy under one design.

    Returns {group: {"lam_crc", "lam_cert", "lam_final",
    "n_eligible", "feasible_k"}} for per-group designs, or
    {"pooled": {...}} for pooled designs. Groups with no eligible
    calibration clusters get lam_final 1.0 (reject-all)."""
    kind = design["kind"]
    delta_star = design["delta_star"]
    out = {}
    if kind == "per-group":
        groups = sorted({c["group"] for c in cal_clusters})
        for g in groups:
            zs = [c["z"][policy] for c in cal_clusters
                  if c["group"] == g and c["eligible"]
                  and c["z"][policy] is not None]
            alpha = design["alpha"][g]
            lam_crc, lam_cert, lam_final = calibrate(zs, alpha, delta_star)
            out[g] = {
                "lam_crc": lam_crc, "lam_cert": lam_cert,
                "lam_final": lam_final, "n_eligible": len(zs),
                "feasible_k": feasible_k(len(zs), alpha, delta_star),
            }
    elif kind == "pooled":
        zs = [c["z"][policy] for c in cal_clusters
              if c["eligible"] and c["z"][policy] is not None]
        alpha = design["alpha"]
        lam_crc, lam_cert, lam_final = calibrate(zs, alpha, delta_star)
        out["pooled"] = {
            "lam_crc": lam_crc, "lam_cert": lam_cert,
            "lam_final": lam_final, "n_eligible": len(zs),
            "feasible_k": feasible_k(len(zs), alpha, delta_star),
        }
    else:
        raise ValueError(f"unknown design kind {kind!r}")
    return out


def run_e2_for_dataset(cal_clusters, test_clusters, policy: str,
                       design: dict) -> dict:
    """One (dataset, policy, design) E2 cell: calibrate on CAL,
    evaluate on TEST. Returns thresholds, retention, risk and
    feasibility — the quantities in results/e2_e5_final.csv."""
    cal_out = calibrate_design(cal_clusters, policy, design)
    if design["kind"] == "per-group":
        lam = {g: v["lam_final"] for g, v in cal_out.items()}
    else:
        lam = {"pooled": cal_out["pooled"]["lam_final"]}
    ev = evaluate_policy_on_clusters(test_clusters, lam, policy)
    return {
        "design": design["label"],
        "policy": policy,
        "calibration": cal_out,
        "U_mean": ev["U_mean"],
        "risk": ev["risk"],
        "coverage_s": ev["coverage_s"],
        "n_clusters_with_s": ev["n_clusters_with_s"],
        "n_eligible_clusters": ev["n_eligible_clusters"],
        "nontrivial": ev["nontrivial"],
        "feasible": ev["U_mean"] is not None,
    }
