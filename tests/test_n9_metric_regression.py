"""N9 metric-regression tests (protocol §15, T9-09–T9-16, T9-19–T9-24).

T9-09 coverage differs from U when expected; T9-10 fold and pooled
coverage use all items; T9-11 unequal folds weighted correctly;
T9-12 zero accepted -> unsupported fraction undefined; T9-13 zero
support/eligible denominator undefined; T9-14 strict > ties
rejected; T9-15 CRC and final exceedances separately named and can
differ; T9-16 k=0 final calibration exceedances zero; T9-19
q<=s<=simple with frozen domains; T9-20 V!=S implies s<=0.4
including boundary cases; T9-21 q/s identical acceptance above 0.4;
T9-22 same max-cal threshold q/s when max q>0.4; T9-23 D=0 for one
unique source; no-k inactive at eta=0; T9-24 no score filling on
missing items. Plus a read-only real-cache formula check (skips
when the local caches are absent).
"""

import pytest

from tests.n9_helpers import (
    build_n9_cluster_dict,
    load_n9_clusters,
    load_n9_profiles,
    n9_cluster_from_ab,
    n9_synthetic_clusters,
)
from utils import crossfit as xf
from utils import risk_diagnostics as rd

DELTA_FOLD = 0.05 / 3
POLICIES_3 = ("mrv", "simple_a_1mb", "continuous_s")


def _unequal_prevalence_clusters():
    """81 clusters with unequal S prevalence per cluster.

    40 clusters have 1 S item scoring 0.9 (accepted at lam 0.05);
    41 clusters have 3 S items scoring 0.0 (none accepted). All
    non-S items score 0.05. Pooled: mean_U = 40/81, retention =
    40/163, coverage = 40/810 — three distinct values.
    """
    clusters = {}
    for i in range(81):
        if i < 40:
            cond = ["S", "C", "X", "X", "I0", "C", "X", "X", "I0",
                    "C"]
            scores = [0.9] + [0.05] * 9
        else:
            cond = ["S", "S", "S", "C", "X", "X", "I0", "C", "X",
                    "X"]
            scores = [0.0, 0.0, 0.0] + [0.05] * 7
        clusters[f"U{i:03d}"] = build_n9_cluster_dict(
            f"U{i:03d}",
            {"mrv": list(scores), "simple_a_1mb": list(scores),
             "continuous_s": list(scores), "a_gated": list(scores)},
            condition=cond, s=list(scores),
            V=["S" if c == "S" else "C" for c in cond],
            original_split="cal")
    return clusters


def _final_rows(clusters, policies=("mrv",)):
    folds = xf.make_folds(sorted(clusters), 20261207)
    rows = rd.threshold_decomposition(
        "SYNTH", {"folds": folds}, clusters, policies, 0.10, 0.05)
    return [r for r in rows if r["threshold_mode"] == "final"]


# T9-09: coverage, mean U and retention are three distinct values
# on a synthetic unequal-prevalence case.
def test_t9_09_coverage_mean_u_retention_distinct():
    clusters = _unequal_prevalence_clusters()
    rows = _final_rows(clusters)
    assert len(rows) == 3
    n_test = sum(r["n_test_eligible"] for r in rows)
    pooled_u = sum(r["U"] * r["n_test_eligible"] for r in rows) \
        / n_test
    retention = (sum(r["n_S_accepted"] for r in rows)
                 / sum(r["n_S_total"] for r in rows))
    coverage = (sum(r["n_accepted"] for r in rows)
                / sum(r["n_total"] for r in rows))
    assert pooled_u == pytest.approx(40 / 81)
    assert retention == pytest.approx(40 / 163)
    assert coverage == pytest.approx(40 / 810)
    assert len({pooled_u, retention, coverage}) == 3


# T9-10: fold and pooled coverage use all items.
def test_t9_10_fold_and_pooled_coverage_all_items():
    clusters = _unequal_prevalence_clusters()
    rows = _final_rows(clusters)
    for r in rows:
        assert r["coverage"] == pytest.approx(
            r["n_accepted"] / r["n_total"])
    pooled_cov = (sum(r["n_accepted"] for r in rows)
                  / sum(r["n_total"] for r in rows))
    assert pooled_cov == pytest.approx(40 / 810)
    # Coverage is NOT the supported-item retention here.
    assert pooled_cov != pytest.approx(
        sum(r["n_S_accepted"] for r in rows)
        / sum(r["n_S_total"] for r in rows))


# T9-11: unequal folds weighted correctly (cluster-weighted pooled
# U, not a fold average).
def test_t9_11_unequal_folds_weighted_correctly():
    # Fold sizes 21/20/19; S scores give fold U of 1.0, 0.0, 0.5.
    per_cluster = []
    for i in range(60):
        if i < 21:
            svals = [0.9, 0.9]
        elif i < 41:
            svals = [0.0, 0.0]
        else:
            svals = [0.9, 0.0]
        scores = [svals[0], 0.05, 0.05, 0.05, 0.05, svals[1],
                  0.05, 0.05, 0.05, 0.05]
        per_cluster.append(scores)
    clusters = n9_synthetic_clusters(
        60, scores_by_policy={"mrv": per_cluster,
                              "simple_a_1mb": per_cluster,
                              "continuous_s": per_cluster})
    folds = [sorted(clusters)[:21], sorted(clusters)[21:41],
             sorted(clusters)[41:]]
    fold_rows, pooled_rows = rd.sensitivity_grid(
        "SYNTH", {"folds": folds}, clusters, ("mrv",),
        alphas=(0.10,), delta_stars=(0.05,))
    assert len(fold_rows) == 3
    assert len(pooled_rows) == 1
    fold_us = [r["U"] for r in fold_rows]
    assert fold_us == pytest.approx([1.0, 0.0, 0.5])
    weighted = sum(r["U"] * r["n_test_eligible"] for r in fold_rows) \
        / sum(r["n_test_eligible"] for r in fold_rows)
    pooled = pooled_rows[0]
    assert pooled["U"] == pytest.approx(weighted)
    assert pooled["U"] == pytest.approx(30.5 / 60)
    unweighted = sum(fold_us) / len(fold_us)
    assert pooled["U"] != pytest.approx(unweighted)


# T9-12: zero accepted -> unsupported fraction undefined (None).
def test_t9_12_zero_accepted_unsupported_fraction_undefined():
    clusters = n9_synthetic_clusters(12)
    folds = xf.make_folds(sorted(clusters), 20261207)
    rows = rd.threshold_decomposition(
        "SYNTH", {"folds": folds}, clusters, ("mrv",), 0.10, 0.05)
    reject = [r for r in rows
              if r["threshold_mode"] == "reject_all"]
    assert len(reject) == 3
    for r in reject:
        assert r["lambda_used"] == 1.0
        assert r["n_accepted"] == 0
        assert r["unsupported_fraction"] is None
    # Same identity at cluster level.
    cl = next(iter(clusters.values()))
    ev = rd.evaluate_cluster_scores(
        cl, rd.policy_scores(cl, "mrv"), 1.0)
    assert ev["total_accepted"] == 0


# T9-13: zero support / zero eligible denominators undefined.
def test_t9_13_zero_denominators_undefined():
    cl = build_n9_cluster_dict(
        "NS000",
        {"mrv": [0.9] * 10, "simple_a_1mb": [0.9] * 10,
         "continuous_s": [0.9] * 10, "a_gated": [0.9] * 10},
        condition=["C"] * 10, is_supported=[False] * 10)
    ev = rd.evaluate_cluster_scores(cl, rd.policy_scores(cl, "mrv"),
                                    0.5)
    assert ev["U"] is None
    assert ev["supported_total"] == 0
    cal = xf.calibrate_and_validate([], 0.10, DELTA_FOLD)
    assert cal["n_eligible"] == 0
    assert cal["k"] is None
    assert cal["cal_any_error_count"] is None
    assert cal["cal_any_error_count_final"] is None


# T9-14: strict > ties rejected (S score == lambda, Z == lambda).
def test_t9_14_strict_greater_ties_rejected():
    scores = [0.5, 0.4, 0.5, 0.3, 0.2, 0.4, 0.1, 0.0, 0.0, 0.0]
    cl = build_n9_cluster_dict(
        "TIE000",
        {"mrv": list(scores), "simple_a_1mb": list(scores),
         "continuous_s": list(scores), "a_gated": list(scores)})
    ev = rd.evaluate_cluster_scores(cl, scores, 0.5)
    assert ev["U"] == 0.0  # S 0.5 == lam is NOT released
    assert ev["risk"] == 0.0  # Z 0.5 == lam is NOT an error
    assert ev["accepted_s"] == 0
    assert ev["accepted_nons"] == 0


# T9-15: CRC and final exceedances separately named and can differ.
def test_t9_15_crc_final_exceedances_separately_named():
    z = [0.9, 0.9] + [0.5] * 10 + [0.1] * 48  # n = 60
    cal = xf.calibrate_and_validate(z, 0.10, DELTA_FOLD)
    assert cal["k"] == 1
    assert cal["lam_crc"] == pytest.approx(0.5)
    assert cal["lam_cert"] == pytest.approx(0.9)
    assert cal["lam_final"] == pytest.approx(0.9)
    assert cal["cal_any_error_count_crc"] == 2
    assert cal["cal_any_error_count_final"] == 0
    assert cal["cal_any_error_count_cert"] == 0
    assert (cal["cal_any_error_count_crc"]
            != cal["cal_any_error_count_final"])
    # Backward-compatible alias is the CRC count.
    assert cal["cal_any_error_count"] == \
        cal["cal_any_error_count_crc"]
    # The decomposition rows carry the same three named columns.
    clusters = n9_synthetic_clusters(12)
    folds = xf.make_folds(sorted(clusters), 20261207)
    rows = rd.threshold_decomposition(
        "SYNTH", {"folds": folds}, clusters, ("mrv",), 0.10, 0.05)
    for r in rows:
        assert "cal_exceedances_crc" in r
        assert "cal_exceedances_final" in r
        assert "cal_exceedances_cert" in r


# T9-16: k=0 final calibration exceedances zero.
def test_t9_16_k0_final_calibration_exceedances_zero():
    z = [0.05 + 0.01 * i for i in range(54)]
    cal = xf.calibrate_and_validate(z, 0.10, DELTA_FOLD)
    assert cal["k"] == 0
    assert cal["lam_final"] == pytest.approx(max(z))
    assert cal["cal_any_error_count_final"] == 0
    assert cal["cal_any_error_count_cert"] == 0
    # CRC exceedances may be nonzero at the same time.
    assert cal["cal_any_error_count_crc"] >= 0


# T9-19: q<=s<=simple with frozen domains.
def test_t9_19_q_le_s_le_simple():
    clusters = n9_synthetic_clusters(12)
    checks = rd.score_formula_checks(clusters)
    by_id = {c["id"]: c for c in checks}
    assert by_id["a"]["passed"] is True
    assert by_id["a"]["n_failed"] == 0
    assert by_id["a"]["n_checked"] == 120
    # Full-precision synthetic values: error at float64 level.
    assert by_id["a"]["max_abs_error"] <= 1e-12
    assert by_id["f"]["passed"] is True


# T9-20: V!=S implies s<=0.4, including boundary cases.
def test_t9_20_nons_verdict_implies_s_le_0_4_boundary():
    a = [0.39, 0.8, 0.5, 0.3, 0.4, 0.9, 0.2, 0.6, 0.45, 0.1]
    b = [0.10, 0.7, 0.5, 0.9, 0.4, 0.1, 0.1, 0.65, 0.45, 0.05]
    # Items: h<tau0 (0), min>=tau_x (1), a<=b tie (2, 4, 8),
    # a<=b C (3, 7), V==S control (5, s=0.81 > 0.4, excluded).
    cl = n9_cluster_from_ab("BND000", a, b)
    assert cl["V"][5] == "S"
    assert cl["V"][0] == "I" and cl["V"][1] == "X"
    assert cl["V"][2] == "I" and cl["V"][3] == "C"
    checks = rd.score_formula_checks({"BND000": cl})
    by_id = {c["id"]: c for c in checks}
    assert by_id["b"]["passed"] is True
    assert by_id["b"]["n_checked"] == 9  # all but the V==S item
    assert by_id["b"]["n_failed"] == 0


# T9-21: q/s identical acceptance above 0.4.
def test_t9_21_q_s_identical_acceptance_above_0_4():
    a = [0.39, 0.8, 0.5, 0.3, 0.4, 0.9, 0.2, 0.6, 0.45, 0.1]
    b = [0.10, 0.7, 0.5, 0.9, 0.4, 0.1, 0.1, 0.65, 0.45, 0.05]
    cl = n9_cluster_from_ab("BND000", a, b)
    q = rd.policy_scores(cl, "mrv")
    s = rd.policy_scores(cl, "continuous_s")
    for lam in (0.4, 0.5, 0.9):
        acc_q = {cl["item_ids"][i] for i, v in enumerate(q)
                 if v > lam}
        acc_s = {cl["item_ids"][i] for i, v in enumerate(s)
                 if v > lam}
        assert acc_q == acc_s


# T9-22: same max-cal threshold for q/s when max q > 0.4.
def test_t9_22_same_max_cal_threshold_q_s():
    clusters = {}
    for i in range(81):
        # Gold non-S item at index 2 has V==S with s=q=0.81;
        # all other non-S items score <= 0.27.
        a = [0.3, 0.2, 0.9, 0.2, 0.2, 0.3, 0.2, 0.2, 0.2, 0.2]
        b = [0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1]
        clusters[f"Q{i:03d}"] = n9_cluster_from_ab(f"Q{i:03d}", a, b)
    folds = xf.make_folds(sorted(clusters), 20261207)
    rows = rd.threshold_decomposition(
        "SYNTH", {"folds": folds}, clusters,
        ("mrv", "continuous_s"), 0.10, 0.05)
    final = [r for r in rows if r["threshold_mode"] == "final"]
    for fold_id in range(3):
        lam_q = [r["lambda_used"] for r in final
                 if r["fold_id"] == fold_id
                 and r["policy"] == "mrv"][0]
        lam_s = [r["lambda_used"] for r in final
                 if r["fold_id"] == fold_id
                 and r["policy"] == "continuous_s"][0]
        assert lam_q == pytest.approx(0.81)
        assert lam_s == pytest.approx(0.81)
        assert lam_q == lam_s


# T9-23: D=0 for one unique source; no-k inactive at eta=0.
def test_t9_23_d_zero_single_source_no_k_inactive():
    cl = n9_cluster_from_ab(
        "D000", [0.9, 0.5, 0.3, 0.2, 0.1, 0.8, 0.4, 0.6, 0.7, 0.2],
        [0.1, 0.2, 0.1, 0.05, 0.0, 0.2, 0.1, 0.3, 0.2, 0.1],
        D=[0.0] * 10, n_unique_sources=[1] * 10)
    assert all(d == 0.0 for d in cl["D"])
    checks = rd.score_formula_checks({"D000": cl})
    by_id = {c["id"]: c for c in checks}
    assert by_id["d"]["passed"] is True
    assert by_id["d"]["n_checked"] == 10
    assert by_id["e"]["passed"] is True
    # Direct no-k recomputation at eta=0.
    for av, bv, dv, sv in zip(cl["a"], cl["b"], cl["D"], cl["s"]):
        assert sv == pytest.approx(av * (1.0 - bv) * (1.0 - dv),
                                   abs=1e-12)
    # Mixed single/multi-source synthetic clusters also pass (d).
    clusters = n9_synthetic_clusters(12)
    checks2 = rd.score_formula_checks(clusters)
    by_id2 = {c["id"]: c for c in checks2}
    assert by_id2["d"]["passed"] is True
    assert by_id2["e"]["passed"] is True


# T9-24: no score filling on missing items.
def test_t9_24_no_score_filling_on_missing():
    # Length mismatch refuses instead of filling.
    cl = next(iter(n9_synthetic_clusters(2).values()))
    with pytest.raises(ValueError):
        rd.evaluate_cluster_scores(cl, [0.5] * 9, 0.5)
    # Non-finite score refuses.
    with pytest.raises(ValueError):
        rd.evaluate_cluster_scores(
            cl, [float("nan")] + [0.5] * 9, 0.5)
    # Unknown policy refuses.
    with pytest.raises(ValueError):
        rd.policy_scores(cl, "not_a_policy")
    # Cluster without scores for a policy refuses (no 0 default).
    bare = build_n9_cluster_dict(
        "BARE000", {"mrv": [0.5] * 10})
    with pytest.raises(ValueError):
        rd.policy_scores(bare, "continuous_s")
    # Missing required profile column refuses in the builder.
    import pandas as pd

    frame = pd.DataFrame({
        "cluster_id": ["X"] * 10,
        "split": ["cal"] * 10,
        "condition": ["S", "C", "X", "X", "I0"] * 2,
        "proposed_answer": ["yes"] * 5 + ["no"] * 5,
        "group": ["General"] * 10,
        "item_id": [f"X{i}" for i in range(10)],
        "a": [0.5] * 10, "b": [0.1] * 10, "D": [0.0] * 10,
        "s": [0.45] * 10, "q": [0.0] * 10,
        "q_simple": [0.45] * 10,
    })
    with pytest.raises(ValueError):
        rd.build_n9_clusters(frame)  # 'V' column missing


# Read-only real-cache test: formula checks pass on cached items.
def test_real_cache_formula_checks_pass():
    clusters = load_n9_clusters()
    assert len(clusters) == 81
    for cl in clusters.values():
        assert set(cl["policy_scores"]) == set(rd.POLICIES_N9)
        assert len(cl["policy_scores"]["mrv"]) == 10
        assert len(cl["z_by_policy"]) == 4
        assert len(cl["s_items_by_policy"]["mrv"]) == 2
    checks = rd.score_formula_checks(clusters)
    assert len(checks) == 6
    for check in checks:
        assert check["passed"] is True, check
        assert check["n_failed"] == 0
    by_id = {c["id"]: c for c in checks}
    assert by_id["a"]["n_checked"] == 810
    assert by_id["f"]["max_abs_error"] <= 1e-6
    assert by_id["e"]["max_abs_error"] <= 1e-6


# Read-only real-cache test: NaN scores are refused, never filled.
def test_real_cache_nan_score_refused():
    prof = load_n9_profiles()
    bad = prof.copy()
    bad.loc[bad.index[0], "q"] = float("nan")
    with pytest.raises(ValueError):
        rd.build_n9_clusters(bad)
