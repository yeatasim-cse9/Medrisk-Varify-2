"""N11 theory tests (protocol §11): T11-01–T11-20.

Theorems A–D, exact feasibility, CRC/cert regression against the
historical implementations, Hoeffding inference. All inputs are
synthetic or aggregate; no real data, no network.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from utils import n11_theory as th  # noqa: E402


# --- T11-01: binomial CDF, two independent implementations ------------
def test_t11_01_binom_cdf_two_implementations_agree():
    for n in (20, 29, 39, 40, 46, 54, 76, 103, 120):
        for k in range(0, 6):
            a = th.binom_cdf(k, n, 0.10)
            b = th.binom_cdf_recurrence(k, n, 0.10)
            assert abs(a - b) < 1e-12, (n, k, a, b)
            assert th.binom_cdf_checked(k, n, 0.10) == a


def test_t11_06_binom_cdf_checked_raises_on_disagreement(monkeypatch):
    monkeypatch.setattr(
        th, "binom_cdf_recurrence", lambda k, n, a: 0.999)
    with pytest.raises(ArithmeticError):
        th.binom_cdf_checked(0, 39, 0.10)


# --- T11-02/03/04/05: exact feasibility -------------------------------
def test_t11_02_feasibility_table_matches_verified_values():
    table = th.feasibility_table()
    got = {r["k"]: (r["three_fold_separate"],
                    r["single_fixed_pair"],
                    r["joint_envelope_fold"]) for r in table}
    assert got == th.VERIFIED_FEASIBILITY


def test_t11_03_min_n_k0_formula_and_boundary():
    assert th.min_n_k0_formula(0.10, 0.05 / 3.0) == 39
    assert th.min_n_for_k(0, 0.10, 0.05 / 3.0) == 39
    # Previous n fails (the boundary is exact, not approximate).
    assert th.binom_cdf_checked(0, 38, 0.10) > 0.05 / 3.0
    assert th.binom_cdf_checked(0, 39, 0.10) <= 0.05 / 3.0
    assert th.balanced_total_for_cal(58) == 87
    assert th.balanced_total_for_cal(75) == 113


def test_t11_04_n54_k1_rejected_at_fold_delta_accepted_at_05():
    b1 = th.binom_cdf_checked(1, 54, 0.10)
    assert b1 > 0.05 / 3.0  # 0.02367 > 0.01667
    assert th.max_feasible_k(54, 0.10, 0.05 / 3.0) == 0
    assert th.max_feasible_k(54, 0.10, 0.05) == 1


def test_t11_05_n46_k1_boundary():
    assert th.binom_cdf_checked(1, 46, 0.10) <= 0.05  # 0.04800
    assert th.binom_cdf_checked(1, 45, 0.10) > 0.05   # 0.05237
    assert th.max_feasible_k(46, 0.10, 0.05) == 1
    assert th.max_feasible_k(45, 0.10, 0.05) == 0


# --- T11-07/08/09/10: certification thresholds -------------------------
def test_t11_07_cert_threshold_k0_at_n39():
    rng = np.random.default_rng(20261207)
    z = sorted(rng.uniform(0, 1, size=39).tolist())
    cert = th.cert_threshold(z, 0.10, 0.05 / 3.0)
    assert cert["k"] == 0
    assert cert["lam_cert"] == max(z)
    assert cert["failure_bound"] <= 0.05 / 3.0


def test_t11_08_cert_threshold_reject_all_when_infeasible():
    cert = th.cert_threshold([0.5] * 20, 0.10, 0.05 / 3.0)
    assert cert["k"] is None
    assert cert["lam_cert"] == 1.0
    assert cert["reject_all"] is True
    assert th.cert_threshold([], 0.10, 0.05)["lam_cert"] == 1.0


def test_t11_09_crc_threshold_smallest_candidate():
    z = [0.1, 0.2, 0.3, 0.9]
    crc = th.crc_threshold(z, 0.10)
    # Candidates 0, 0.1, 0.2, 0.3, 0.9, 1: at t=0.9, (1+1)/5=0.4
    # > 0.1; at t=1.0, (0+1)/5=0.2 > 0.1 -> reject all.
    assert crc["lam_crc"] == 1.0
    z2 = [0.01] * 40
    crc2 = th.crc_threshold(z2, 0.10)
    assert crc2["lam_crc"] == 0.01  # (0+1)/41 <= 0.1
    assert th.crc_threshold([], 0.10)["lam_crc"] == 1.0


def test_t11_10_calibrate_final_is_max():
    rng = np.random.default_rng(7)
    for _ in range(20):
        z = sorted(rng.uniform(0, 1, size=50).tolist())
        cal = th.calibrate_n11(z, 0.10, 0.05 / 3.0)
        assert cal["lam_final"] == max(cal["lam_crc"],
                                       cal["lam_cert"])


# --- T11-11/12: regression against historical implementations -----------
def test_t11_11_n11_calibration_matches_historical_certification():
    from utils import certification as cert

    rng = np.random.default_rng(20261207)
    for _ in range(30):
        n = int(rng.integers(20, 121))
        z = sorted(rng.uniform(0, 1, size=n).tolist())
        res = th.check_calibrate_matches_certification(
            z, 0.10, 0.05 / 3.0)
        assert res["match"] is True
        hist = cert.calibrate(z, 0.10, 0.05 / 3.0)
        assert res["historical"] == hist


def test_t11_12_n11_calibration_matches_crossfit():
    from utils import crossfit as xf

    rng = np.random.default_rng(99)
    for _ in range(30):
        n = int(rng.integers(20, 121))
        z = sorted(rng.uniform(0, 1, size=n).tolist())
        n11 = th.calibrate_n11(z, 0.10, 0.05 / 3.0)
        xf_res = xf.calibrate_and_validate(z, 0.10, 0.05 / 3.0)
        assert n11["lam_final"] == xf_res["lam_final"]
        assert n11["lam_crc"] == xf_res["lam_crc"]
        assert n11["lam_cert"] == xf_res["lam_cert"]


# --- T11-13: CRC vs cert dominance in the tested regime -----------------
def test_t11_13_cert_dominates_crc_in_tested_regime():
    # High calibration Z: the order-statistic threshold sits
    # above the CRC threshold.
    z = [0.7, 0.75, 0.8, 0.85, 0.9, 0.92, 0.95, 0.97] * 7
    res = th.crc_dominated_by_cert(z, 0.10, 0.05 / 3.0)
    assert res["cert_dominates"] is True
    assert res["lam_final"] == res["lam_cert"]


# --- T11-14/15: Theorem C rank invariance + fast threshold --------------
def test_t11_14_rank_invariance_theorem_c():
    z = [0.1, 0.3, 0.5, 0.7, 0.9]
    res = th.rank_invariance_check(
        z, [0.4, 0.6],
        lambda x: 1.0 / (1.0 + np.exp(-4.0 * (x - 0.5))))
    assert res["order_statistics_map"] is True
    assert res["acceptance_identical"] is True
    with pytest.raises(ValueError):
        th.rank_invariance_check(z, [0.4], lambda x: 0.5)


def test_t11_15_fast_final_threshold_matches_reference():
    rng = np.random.default_rng(20261207)
    for _ in range(50):
        n = int(rng.integers(20, 121))
        z = sorted(rng.uniform(0, 1, size=n).tolist())
        ref = th.calibrate_n11(z, 0.10, 0.05 / 3.0)
        k = th.max_feasible_k(n, 0.10, 0.05 / 3.0)
        fast = th.fast_final_threshold(z, 0.10, 0.05 / 3.0, k)
        assert fast == ref["lam_final"]
        fast_slow = th.fast_final_threshold(z, 0.10, 0.05 / 3.0)
        assert fast_slow == ref["lam_final"]


# --- T11-16/17/18: Theorem D gate bound + D=0 ---------------------------
def test_t11_16_gate_bound_by_cases():
    cases = [(0.4, 0.4), (0.9, 0.1), (0.1, 0.9), (0.7, 0.7),
             (0.39, 0.2), (0.0, 0.0), (1.0, 0.0), (0.0, 1.0),
             (0.5, 0.5), (0.35, 0.85)]
    for a, b in cases:
        r = th.gate_bound_by_cases(a, b, 0.0)
        if r["V"] != "S":
            assert r["bound_holds"] is True
            assert r["s"] <= 0.4 + 1e-12
    # Boundary ties: a == b -> verdict I (not S).
    assert th.verdict_branch(0.4, 0.4) == "I"
    assert th.verdict_branch(0.7, 0.7) == "X"
    assert th.verdict_branch(0.5, 0.5) == "I"


def test_t11_17_gate_acceptance_above_and_below_bound():
    # Above 0.4, q and s release identically.
    for a, b in [(0.9, 0.1), (0.1, 0.9), (0.4, 0.4), (0.7, 0.7)]:
        r = th.gate_acceptance_above_bound(a, b, 0.0, 0.4)
        assert r["identical"] is True
    # Below 0.4 they can differ: a=0.3, b=0.1 -> V=I, s=0.27,
    # q=0; at t=0.2, s releases and q does not.
    r = th.gate_acceptance_above_bound(0.3, 0.1, 0.0, 0.2)
    assert r["identical"] is False
    assert r["s_release"] is True and r["q_release"] is False


def test_t11_18_d_zero_one_way_not_iff():
    r = th.d_zero_one_way(1, 0.0)
    assert r["implication_holds"] is True
    ce = r["converse_counterexample"]
    assert ce["n_unique_sources"] == 2 and ce["D"] == 0.0
    # With >= 2 sources the implication is not asserted.
    assert th.d_zero_one_way(2, 0.0)["implication_holds"] is None


# --- T11-19: family budgets ----------------------------------------------
def test_t11_19_family_budgets_valid():
    res = th.check_family_budgets()
    assert res["all_valid"] is True
    b = th.family_budgets()
    # D2 joint envelope at delta=.10/3 bounds each policy only
    # at .10, NOT .05.
    assert b["D2"]["per_policy_bound_at_joint_010_over_3"] == 0.10
    # D3 allocation sums to .05 and allows k=1 at n=54 first fold.
    assert abs(b["D3"]["allocation_sum"] - 0.05) < 1e-15
    assert th.binom_cdf_checked(1, 54, 0.10) <= 0.025
    assert th.binom_cdf_checked(1, 54, 0.10) > 0.05 / 3.0
    # B61 n=40/41 cannot do k=1 even at delta=.05.
    assert th.binom_cdf_checked(1, 40, 0.10) > 0.05
    assert th.binom_cdf_checked(1, 41, 0.10) > 0.05


# --- T11-20: Hoeffding conditional inference ------------------------------
def test_t11_20_hoeffding_bounds_and_criteria():
    m1 = th.hoeffding_min_m_one_sided(0.05, 0.05)
    m2 = th.hoeffding_min_m_two_sided(0.05, 0.05)
    assert abs(m1 - 2397.0) < 5.0
    assert abs(m2 - 2952.0) < 5.0
    # At the boundary gap the lower bound is ~0, not > 0.
    # m > 2 ln(20)/.05^2 = 2396.6..., so m=2396 fails and
    # m=3000 passes.
    assert th.hoeffding_lower_bound(0.05, 2396) <= 0.0
    assert th.hoeffding_lower_bound(0.05, 3000) > 0.0
    # p-value: mean 0 -> 1.0; large positive mean -> small.
    # exp(-m*mean^2/2): (0.15, 400) -> exp(-4.5) = 0.011.
    assert th.hoeffding_p_value(0.0, 100) == 1.0
    assert th.hoeffding_p_value(0.15, 400) < 0.05
    crit = th.hoeffding_gain_criteria(0.15, 400)
    assert crit["success"] is True
    assert th.hoeffding_gain_criteria(0.03, 400)["success"] is False
    # Bootstrap-max probability -> 1 - 1/e.
    assert abs(th.bootstrap_max_prob(40)
               - (1.0 - (39.0 / 40.0) ** 40)) < 1e-12
    assert 0.63 < th.bootstrap_max_prob(1000) < 0.633
