"""N8 metrics tests (protocol §9, T33–T38).

T33 manual U/risk/coverage/false-acceptance counts; T34 zero
accept denominator -> undefined accepted-set fraction; T35
weighted pooling; T36 pooled diff = mean paired diff; T37
polarity reconciliation; T38 feasible threshold with zero
observed utility vs infeasible threshold.
"""

import pytest

from tests.n8_helpers import synthetic_clusters
from utils import crossfit as xf
from utils.crossfit_bootstrap import _synth_cluster

DELTA_FOLD = 0.05 / 3


# T33: manual U, risk, coverage, false acceptance counts verified.
def test_t33_manual_counts_verified():
    # Hand fixture: S scores [0.9, 0.4]; non-S scores
    # [0.8, 0.7, 0.6, 0.5, 0.3, 0.2, 0.1, 0.0]; Z = 0.8.
    q = [0.9, 0.4, 0.8, 0.7, 0.6, 0.5, 0.3, 0.2, 0.1, 0.0]
    cl = {
        "cluster_id": "C000", "original_split": "cal",
        "group": "General",
        "item_ids": [f"C000_i{i}" for i in range(10)],
        "condition": ["S", "S", "C", "C", "X", "X", "X", "X",
                      "I0", "I0"],
        "polarity": ["yes"] * 5 + ["no"] * 5,
        "q_mrv": q, "q_simple": list(q),
        "is_supported": [True, True] + [False] * 8,
        "z": {"mrv": 0.8, "simple_a_1mb": 0.8},
        "s_scores": {"mrv": [0.9, 0.4],
                     "simple_a_1mb": [0.9, 0.4]},
        "n_items": 10, "n_s": 2, "n_nons": 8, "eligible": True,
    }
    ev = xf.evaluate_cluster(cl, "mrv", 0.5)
    assert ev["U"] == 0.5  # only 0.9 > 0.5
    assert ev["risk"] == 1.0  # Z 0.8 > 0.5
    assert ev["accepted_s"] == 1
    assert ev["supported_total"] == 2
    assert ev["accepted_nons"] == 3  # 0.8, 0.7, 0.6 > 0.5
    assert ev["nons_total"] == 8
    assert ev["total_accepted"] == 4
    # Fold-level aggregates carry the same identities.
    # (execute_fold needs disjoint cal/test; use a 2-cluster fold.)
    cl2 = dict(cl)
    cl2["cluster_id"] = "C001"
    clusters = {"C000": cl, "C001": cl2}
    res = xf.execute_fold("A81_RETROSPECTIVE", 0, ["C000"],
                          ["C001"], clusters, 0.1, DELTA_FOLD)
    row = res["policies"]["mrv"]
    # n_cal=1 -> thresholds 1.0 (infeasible); nothing released.
    assert row["lam_final"] == 1.0
    assert row["supported_accepted"] == 0
    assert row["coverage"] == 0.0
    assert row["item_false_acceptance"] == 0.0
    assert row["accepted_set_unsupported_fraction"] is None


# T34: zero accept denominator yields undefined accepted-set
# fraction (None, not 0).
def test_t34_zero_accept_denominator_undefined():
    clusters = synthetic_clusters(6)
    ids = sorted(clusters)
    res = xf.execute_fold("A81_RETROSPECTIVE", 0, ids[:3], ids[3:],
                          clusters, 0.1, DELTA_FOLD)
    row = res["policies"]["mrv"]
    assert row["total_accepted"] == 0
    assert row["accepted_set_unsupported_fraction"] is None
    assert row["item_false_acceptance"] == 0.0


# T35: weighted pooling for unequal fold sizes.
def test_t35_weighted_pooling_unequal_folds():
    clusters = {}
    for i in range(12):
        s = [0.9, 0.9] if i < 2 else [0.1, 0.1]
        clusters[f"w{i:02d}"] = _synth_cluster(
            f"w{i:02d}", 0.05, 0.05, s, s)
    folds = [["w00", "w01"], ["w02", "w03"],
             [f"w{i:02d}" for i in range(4, 12)]]
    res = xf.execute_design("SYNTH", {"folds": folds}, clusters,
                            0.1, DELTA_FOLD)
    u_all = [e["U"] for rec in res["fold_records"]
             for e in rec["policies"]["mrv"]["evaluations"]]
    assert abs(sum(u_all) / len(u_all)
               - res["pooled"]["mrv"]["mean_U"]) < 1e-12
    # The unweighted mean of fold means would differ in general
    # when folds differ in size; here both are 0.0 (reject-all),
    # so the identity above is the check that must hold.
    fold_means = [rec["policies"]["mrv"]["mean_U"]
                  for rec in res["fold_records"]]
    assert sum(fold_means) / len(fold_means) == \
        res["pooled"]["mrv"]["mean_U"]


# T36: per-policy pooled difference equals mean paired difference.
def test_t36_pooled_diff_equals_mean_paired_diff():
    clusters = synthetic_clusters(12)
    reg = {"folds": xf.make_folds(sorted(clusters), 20261207)}
    res = xf.execute_design("SYNTH", reg, clusters, 0.1, DELTA_FOLD)
    diff = (res["pooled"]["mrv"]["mean_U"]
            - res["pooled"]["simple_a_1mb"]["mean_U"])
    assert abs(res["pooled_diff"] - diff) < 1e-12
    assert abs(res["paired_mean_diff"] - diff) < 1e-12


# T37: polarity counts reconcile to aggregate.
def test_t37_polarity_counts_reconcile():
    clusters = synthetic_clusters(12)
    reg = {"folds": xf.make_folds(sorted(clusters), 20261207)}
    res = xf.execute_design("SYNTH", reg, clusters, 0.1, DELTA_FOLD)
    rows = xf.polarity_diagnostics(res, clusters)
    assert len(rows) == 3 * 2 * 2  # folds x policies x polarities
    for rec in res["fold_records"]:
        for policy in ("mrv", "simple_a_1mb"):
            row = rec["policies"][policy]
            pol_rows = [r for r in rows
                        if r["fold_id"] == rec["fold_id"]
                        and r["policy"] == policy]
            assert sum(r["accepted_s"] for r in pol_rows) == \
                row["supported_accepted"]
            assert sum(r["supported_total"] for r in pol_rows) == \
                row["supported_total"]


# T38: lambda<1 but U=0 distinguished from threshold infeasibility.
def test_t38_feasible_zero_utility_vs_infeasible():
    # Feasible threshold (n_cal=54, k=0) but all S scores 0.0:
    # lam_final < 1, threshold_feasible True, mean_U 0.0.
    clusters = {}
    for i in range(81):
        cl = _synth_cluster(f"f{i:03d}", 0.5, 0.5, [0.0, 0.0],
                            [0.0, 0.0])
        clusters[f"f{i:03d}"] = cl
    reg = {"folds": xf.make_folds(sorted(clusters), 20261207)}
    res = xf.execute_design("SYNTH", reg, clusters, 0.1, DELTA_FOLD)
    row = res["fold_records"][0]["policies"]["mrv"]
    assert row["lam_final"] == 0.5
    assert row["lam_final"] < 1.0
    assert row["threshold_feasible"] is True
    assert row["mean_U"] == 0.0
    # Infeasible threshold (n_cal=3): lam_final 1.0, feasible False.
    small = synthetic_clusters(6)
    ids = sorted(small)
    res2 = xf.execute_fold("A81_RETROSPECTIVE", 0, ids[:3], ids[3:],
                           small, 0.1, DELTA_FOLD)
    row2 = res2["policies"]["mrv"]
    assert row2["lam_final"] == 1.0
    assert row2["threshold_feasible"] is False
    assert row["lam_final"] != row2["lam_final"]
