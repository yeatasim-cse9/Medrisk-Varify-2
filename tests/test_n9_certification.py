"""N9 certification tests (protocol §15, T9-17, T9-18, T9-25–T9-27,
T9-31).

T9-17 exact n=39,58,75,91 feasibility; T9-18 n=54 k=1 not feasible
at delta/3; T9-25 tied max removal preserves max if tie remains;
T9-26 influence recalculates reduced n and k; T9-27 sensitivity
grid exact expected cells and labels; T9-31 candidate blocked
unless a separate lock exists. Plus decomposition mode coverage
and candidate range/monotonicity checks.
"""

import pytest

from tests.n9_helpers import n9_synthetic_clusters
from utils import crossfit as xf
from utils import policy_refinement as pr
from utils import risk_diagnostics as rd

DELTA_FOLD = 0.05 / 3
POLICIES_3 = ("mrv", "simple_a_1mb", "continuous_s")


# T9-17: exact n=39,58,75,91 feasibility.
def test_t9_17_exact_feasibility_boundaries():
    assert rd.min_n_for_k(0) == 39
    assert rd.min_n_for_k(1) == 58
    assert rd.min_n_for_k(2) == 75
    assert rd.min_n_for_k(3) == 91
    table = rd.feasibility_table([38, 39, 57, 58, 74, 75, 90, 91])
    by_n = {r["n"]: r for r in table}
    assert by_n[38]["max_feasible_k"] is None
    assert by_n[38]["feasible"] is False
    assert by_n[39]["max_feasible_k"] == 0
    assert by_n[57]["max_feasible_k"] == 0
    assert by_n[58]["max_feasible_k"] == 1
    assert by_n[74]["max_feasible_k"] == 1
    assert by_n[75]["max_feasible_k"] == 2
    assert by_n[90]["max_feasible_k"] == 2
    assert by_n[91]["max_feasible_k"] == 3
    # Independent binomial CDF spot values from the protocol (§9).
    assert xf.binom_cdf_le(0, 54, 0.10) == pytest.approx(
        0.0033813919, abs=1e-9)
    assert xf.binom_cdf_le(1, 54, 0.10) == pytest.approx(
        0.0236697434, abs=1e-9)
    assert xf.binom_cdf_le(0, 40, 0.10) == pytest.approx(
        0.0147808829, abs=1e-9)
    assert xf.binom_cdf_le(0, 41, 0.10) == pytest.approx(
        0.0133027946, abs=1e-9)


# T9-18: n=54 k=1 not feasible at delta/3.
def test_t9_18_n54_k1_not_feasible_at_delta_third():
    assert xf.binom_cdf_le(1, 54, 0.10) > DELTA_FOLD
    assert xf.max_feasible_k(54, 0.10, DELTA_FOLD) == 0
    table = rd.feasibility_table([54])
    assert table[0]["max_feasible_k"] == 0
    # At the undivided delta it WOULD be feasible (contrast).
    assert xf.max_feasible_k(54, 0.10, 0.05) == 1


def _z_override_clusters(n, high_z_ids, z_high=0.9, z_low=0.1,
                         s_high=0.95):
    """Clusters whose non-S max is z_high for ids in high_z_ids,
    else z_low; S items score s_high."""
    per_cluster = []
    for i in range(n):
        z = z_high if i in high_z_ids else z_low
        scores = [s_high, z, z, z, z, s_high, z, z, z, z]
        per_cluster.append(scores)
    return n9_synthetic_clusters(
        n, scores_by_policy={"mrv": per_cluster,
                             "simple_a_1mb": per_cluster,
                             "continuous_s": per_cluster})


# T9-25: tied max removal preserves max if tie remains.
def test_t9_25_tied_max_removal_preserves_max():
    clusters = _z_override_clusters(81, set(range(0, 81, 8)))
    folds = xf.make_folds(sorted(clusters), 20261207)
    rows = rd.extreme_influence("SYNTH", {"folds": folds}, clusters,
                                "mrv", 0.10, DELTA_FOLD)
    fold_rows = [r for r in rows if r["row_kind"] == "fold"]
    assert len(fold_rows) == 3
    for fr in fold_rows:
        assert fr["top3_z"][0] == pytest.approx(0.9)
        assert fr["n_tied_at_max"] >= 2
        assert fr["gap_to_second_distinct"] == pytest.approx(0.8)
    loo = [r for r in rows if r["row_kind"] == "loo"]
    assert len(loo) == 3 * 54
    # Removing one max cluster leaves another max behind, so the
    # threshold does not move for at least one such removal.
    max_ids = {f"C{i:03d}" for i in range(0, 81, 8)}
    removed_max = [r for r in loo
                   if r["removed_cluster_id"] in max_ids]
    assert removed_max
    assert any(r["threshold_change"] == pytest.approx(0.0)
               for r in removed_max)


# T9-26: influence recalculates reduced n and k.
def test_t9_26_influence_recalculates_reduced_n_and_k():
    # (a) cal n=40 -> removal leaves n=39, k=0 still feasible.
    clusters_a = _z_override_clusters(60, set())
    folds_a = [sorted(clusters_a)[:20], sorted(clusters_a)[20:40],
               sorted(clusters_a)[40:]]
    rows_a = rd.extreme_influence(
        "SYNTH", {"folds": folds_a}, clusters_a, "mrv", 0.10,
        DELTA_FOLD)
    loo_a = [r for r in rows_a if r["row_kind"] == "loo"]
    assert loo_a
    assert all(r["n_cal_loo"] == 39 for r in loo_a)
    assert all(r["infeasible"] is False for r in loo_a)
    assert all(r["k_loo"] == 0 for r in loo_a)
    # (b) cal n=39 -> removal leaves n=38, k=0 no longer feasible.
    clusters_b = _z_override_clusters(59, set())
    folds_b = [sorted(clusters_b)[:20], sorted(clusters_b)[20:40],
               sorted(clusters_b)[40:]]
    rows_b = rd.extreme_influence(
        "SYNTH", {"folds": folds_b}, clusters_b, "mrv", 0.10,
        DELTA_FOLD)
    fold0_loo = [r for r in rows_b
                 if r["row_kind"] == "loo" and r["fold_id"] == 0]
    assert fold0_loo
    assert all(r["n_cal_loo"] == 38 for r in fold0_loo)
    assert all(r["infeasible"] is True for r in fold0_loo)
    assert all(r["k_loo"] is None for r in fold0_loo)
    assert all(r["lam_final_loo"] == pytest.approx(1.0)
               for r in fold0_loo)


def _design_clusters(n_clusters, splits):
    return n9_synthetic_clusters(n_clusters, splits=splits)


# T9-27: sensitivity grid exact expected cells and labels.
def test_t9_27_sensitivity_grid_exact_cells_and_labels():
    splits_a81 = (["dev"] * 20 + ["cal"] * 36 + ["test"] * 25)
    clusters_a81 = _design_clusters(81, splits_a81)
    reg_a81 = xf.build_fold_registry(clusters_a81,
                                     "A81_RETROSPECTIVE")
    splits_b61 = (["cal"] * 36 + ["test"] * 25)
    clusters_b61 = _design_clusters(61, splits_b61)
    reg_b61 = xf.build_fold_registry(
        clusters_b61, "B61_DEV_DISJOINT_AMENDED")
    fold_all, pooled_all = [], []
    for design_id, reg, clusters in (
            ("A81_RETROSPECTIVE", reg_a81, clusters_a81),
            ("B61_DEV_DISJOINT_AMENDED", reg_b61, clusters_b61)):
        fold_rows, pooled_rows = rd.sensitivity_grid(
            design_id, reg, clusters, POLICIES_3)
        assert len(fold_rows) == 108  # 12 x 3 policies x 3 folds
        assert len(pooled_rows) == 36  # 12 x 3 policies
        fold_all.extend(fold_rows)
        pooled_all.extend(pooled_rows)
    assert len(fold_all) == 216
    assert len(pooled_all) == 72
    combos = {(r["alpha"], r["delta_star"]) for r in fold_all}
    expected = {(a, d) for a in (0.05, 0.10, 0.15, 0.20)
                for d in (0.025, 0.05, 0.10)}
    assert combos == expected
    for r in fold_all + pooled_all:
        assert r["label"] in ("reference", "exploratory")
        is_ref = (r["alpha"] == 0.10 and r["delta_star"] == 0.05)
        assert r["is_reference"] is is_ref
        assert r["label"] == ("reference" if is_ref
                              else "exploratory")
    # Reference cells: 3 policies x 3 folds per design (fold),
    # 3 policies per design (pooled).
    assert sum(1 for r in fold_all if r["is_reference"]) == 18
    assert sum(1 for r in pooled_all if r["is_reference"]) == 6
    # No best-cell selection: every exploratory cell is present
    # even when infeasible / zero utility.
    assert sum(1 for r in fold_all if r["label"] == "exploratory") \
        == 216 - 18


def test_threshold_decomposition_all_modes():
    clusters = n9_synthetic_clusters(12)
    folds = xf.make_folds(sorted(clusters), 20261207)
    rows = rd.threshold_decomposition(
        "SYNTH", {"folds": folds}, clusters, ("mrv",), 0.10, 0.05)
    assert len(rows) == 3 * 1 * 5  # folds x policies x modes
    modes = {r["threshold_mode"] for r in rows}
    assert modes == {"zero", "crc", "cert", "final", "reject_all"}
    for r in rows:
        if r["threshold_mode"] == "zero":
            assert r["lambda_used"] == 0.0
        if r["threshold_mode"] == "reject_all":
            assert r["lambda_used"] == 1.0
            assert r["n_accepted"] == 0
        if r["threshold_mode"] == "final":
            assert r["lambda_used"] == pytest.approx(
                max(r["lambda_crc"], r["lambda_cert"]))


# T9-31: candidate blocked unless a separate lock exists.
def test_t9_31_candidate_blocked_unless_locked():
    allowed, reason = pr.candidate_allowed({})
    assert allowed is False and reason
    allowed, _ = pr.candidate_allowed(None)
    assert allowed is False
    allowed, _ = pr.candidate_allowed({"allow_candidate": True})
    assert allowed is False  # amendment SHA missing
    allowed, _ = pr.candidate_allowed(
        {"allow_candidate": True, "candidate_amendment_sha": "  "})
    assert allowed is False  # blank SHA
    allowed, _ = pr.candidate_allowed(
        {"allow_candidate": False,
         "candidate_amendment_sha": "deadbeef"})
    assert allowed is False
    allowed, reason = pr.candidate_allowed(
        {"allow_candidate": True,
         "candidate_amendment_sha": "deadbeef"})
    assert allowed is True and reason


def test_candidate_r_values_and_gating():
    # s = 0.9*0.9 = 0.81; r = 0.81 * max(0.9-0.1, 0) = 0.648.
    assert pr.candidate_r(0.9, 0.1, 0.0, 0.0) == pytest.approx(
        0.648)
    assert pr.candidate_r(0.1, 0.9, 0.0, 0.0) == pytest.approx(0.0)
    assert pr.candidate_r(0.5, 0.5, 0.0, 0.0) == pytest.approx(0.0)
    assert pr.candidate_r_gated(0.9, 0.1, 0.0, 0.0, "S") == \
        pytest.approx(0.648)
    assert pr.candidate_r_gated(0.9, 0.1, 0.0, 0.0, "C") == \
        pytest.approx(0.0)
    with pytest.raises(ValueError):
        pr.candidate_r(1.2, 0.1, 0.0, 0.0)
    with pytest.raises(ValueError):
        pr.candidate_r(0.5, 0.1, -0.1, 0.0)


def test_candidate_range_monotonicity():
    out = pr.check_candidate_range_monotonicity(n_grid=11)
    assert out["passed"] is True
    assert out["n_points"] == 11 ** 3
    assert out["min_r"] >= 0.0
    assert out["max_r"] <= 1.0
    assert out["worst_range_violation"] == pytest.approx(0.0)
    assert out["worst_b_violation"] == pytest.approx(0.0)
    assert out["worst_D_violation"] == pytest.approx(0.0)
