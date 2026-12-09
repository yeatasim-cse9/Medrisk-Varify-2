"""N11 simulation tests (protocol §11): T11-21–T11-38.

Synthetic clusters, named RNG streams, distribution-free MC,
bootstrap-max, counterexamples. All inputs synthetic; no real
data, no network. Statistical assertions use fixed seeds and
loose tolerances so they are stable, not flaky.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from utils import n11_simulation as sim  # noqa: E402
from utils import n11_theory as th  # noqa: E402


def _stream(name):
    return sim.named_stream(20261207, name)


# --- T11-21: named streams -------------------------------------------------
def test_t11_21_named_streams_deterministic_and_independent():
    a1 = _stream("n11_test_a")
    a2 = _stream("n11_test_a")
    b = _stream("n11_test_b")
    x1 = a1.normal(0, 1, size=10)
    x2 = a2.normal(0, 1, size=10)
    y = b.normal(0, 1, size=10)
    assert np.array_equal(x1, x2)  # same name -> same draws
    assert not np.array_equal(x1, y)  # different name -> different
    assert sim.stream_seed(20261207, "n11_test_a") == \
        sim.stream_seed(20261207, "n11_test_a")


# --- T11-22/23/24/25/26/27/28: synthetic clusters --------------------------
def test_t11_22_generate_clusters_shape_and_domain():
    rng = _stream("n11_t22")
    clusters = sim.generate_clusters(rng, 50, "identical")
    assert len(clusters) == 50
    for cl in clusters:
        assert cl["n_s"] == 2 and cl["n_nons"] == 8
        for pol in sim.POLICIES:
            assert len(cl["s_scores"][pol]) == 2
            assert len(cl["nons_scores"][pol]) == 8
            assert 0.0 <= cl["z"][pol] <= 1.0
            assert all(0.0 <= q <= 1.0
                       for q in cl["s_scores"][pol])


def test_t11_23_identical_scenario_policies_exactly_equal():
    rng = _stream("n11_t23")
    clusters = sim.generate_clusters(rng, 200, "identical")
    for cl in clusters:
        # mrv and simple are both verdict-gated and identical
        # when gamma=epsilon=0.
        assert cl["s_scores"]["mrv"] == cl["s_scores"]["simple_a_1mb"]
        assert cl["z"]["mrv"] == cl["z"]["simple_a_1mb"]
        # continuous_s is UNGATED, so it is >= the gated mrv
        # elementwise (strictly greater when an S item has
        # V != S).
        for q_m, q_c in zip(cl["s_scores"]["mrv"],
                            cl["s_scores"]["continuous_s"]):
            assert q_c >= q_m


def test_t11_24_improved_ordering_reduces_nons_scores():
    rng = _stream("n11_t24")
    clusters = sim.generate_clusters(rng, 2000, "improved_ordering")
    z_mrv = np.mean([c["z"]["mrv"] for c in clusters])
    z_simple = np.mean([c["z"]["simple_a_1mb"] for c in clusters])
    s_mrv = np.mean([np.mean(c["s_scores"]["mrv"])
                     for c in clusters])
    s_simple = np.mean([np.mean(c["s_scores"]["simple_a_1mb"])
                        for c in clusters])
    assert z_mrv < z_simple - 0.02  # gamma=0.4 helps non-S
    assert s_mrv < s_simple  # epsilon=0.05 costs S slightly
    assert s_simple - s_mrv < 0.05


def test_t11_25_tie_saturation_rounds_scores():
    rng = _stream("n11_t25")
    clusters = sim.generate_clusters(rng, 200, "tie_saturation")
    vals = set()
    for cl in clusters:
        for pol in sim.POLICIES:
            vals.update(cl["s_scores"][pol])
            vals.update(cl["nons_scores"][pol])
    assert len(vals) <= 11  # 0.0, 0.1, ..., 1.0
    assert all(abs(v * 10 - round(v * 10)) < 1e-9 for v in vals)


def test_t11_26_tail_contamination_rate():
    rng = _stream("n11_t26")
    clusters = sim.generate_clusters(rng, 2000, "tail_contamination")
    frac = np.mean([c["z"]["mrv"] == 0.98 for c in clusters])
    assert 0.005 < frac < 0.05  # Bernoulli .02


def test_t11_27_distribution_shift_moves_nons_only():
    rng_cal = _stream("n11_t27_cal")
    rng_test = _stream("n11_t27_test")
    cal = sim.generate_clusters(rng_cal, 2000, "distribution_shift",
                                apply_shift=False)
    test = sim.generate_clusters(rng_test, 2000, "distribution_shift",
                                 apply_shift=True)
    z_cal = np.mean([c["z"]["simple_a_1mb"] for c in cal])
    z_test = np.mean([c["z"]["simple_a_1mb"] for c in test])
    assert z_test > z_cal + 0.05  # mu_N + 1 shifts non-S up
    # S scores are unshifted in both.
    s_cal = np.mean([np.mean(c["s_scores"]["simple_a_1mb"])
                     for c in cal])
    s_test = np.mean([np.mean(c["s_scores"]["simple_a_1mb"])
                      for c in test])
    assert abs(s_cal - s_test) < 0.03


def test_t11_28_strong_dependence_raises_within_cluster_correlation():
    rng_base = _stream("n11_t28_base")
    rng_strong = _stream("n11_t28_strong")
    base = sim.generate_clusters(rng_base, 2000, "improved_ordering")
    strong = sim.generate_clusters(rng_strong, 2000,
                                   "strong_dependence")

    def _corr(clusters):
        a = np.array([c["s_scores"]["simple_a_1mb"][0]
                      for c in clusters])
        b = np.array([c["s_scores"]["simple_a_1mb"][1]
                      for c in clusters])
        return float(np.corrcoef(a, b)[0, 1])

    assert _corr(strong) > _corr(base) + 0.05


# --- T11-29: batch vs loop distributional agreement -------------------------
def test_t11_29_batch_matches_loop_distribution():
    rng_loop = _stream("n11_t29_loop")
    rng_batch = _stream("n11_t29_batch")
    loop = sim.generate_clusters(rng_loop, 3000, "improved_ordering")
    s_b, _n_b, z_b = sim._batch_scores(
        rng_batch, 3000, "improved_ordering")
    z_loop = np.mean([c["z"]["mrv"] for c in loop])
    z_batch = float(z_b[:, 0].mean())
    u_loop = np.mean([np.mean(c["s_scores"]["mrv"]) for c in loop])
    u_batch = float(s_b[:, :, 0].mean())
    assert abs(z_loop - z_batch) < 0.03
    assert abs(u_loop - u_batch) < 0.03


# --- T11-30/31/32/33/34: D0 / D1 simulators ----------------------------------
def test_t11_30_fixed_fold_assignment_partitions():
    folds = sim.fixed_fold_assignment(61, 20261207)
    assert [len(f) for f in folds] == [21, 20, 20]
    flat = sorted(i for f in folds for i in f)
    assert flat == list(range(61))
    assert sim.fixed_fold_assignment(61, 20261207) == folds


def test_t11_31_simulate_d0_identical_paired_diff_zero():
    rng = _stream("n11_t31")
    folds = sim.fixed_fold_assignment(61, 20261207)
    res = sim.simulate_d0(rng, "identical", 61, folds, 0.10,
                          0.05 / 3.0, trials=20)
    assert res["paired"]["mean_diff"] == 0.0
    assert res["paired"]["p_mrv_eq_simple"] == 1.0


def test_t11_32_simulate_d1_identical_paired_diff_zero():
    rng = _stream("n11_t32")
    res = sim.simulate_d1(rng, "identical", 54, 200, 0.10, 0.05,
                          trials=20)
    assert res["paired"]["mean_diff"] == 0.0
    assert res["paired"]["p_mrv_eq_simple"] == 1.0


def test_t11_33_simulate_d1_improved_ordering_mrv_ahead():
    rng = _stream("n11_t33")
    res = sim.simulate_d1(rng, "improved_ordering", 54, 1000, 0.10,
                          0.05, trials=300)
    assert res["paired"]["mean_diff"] > 0.0
    assert res["paired"]["p_mrv_gt_simple"] >= \
        res["paired"]["p_mrv_lt_simple"]
    assert res["mrv"]["U_mean"] > 0.0


def test_t11_34_simulate_d1_adverse_cost_mrv_not_ahead():
    rng = _stream("n11_t34")
    res = sim.simulate_d1(rng, "adverse_cost", 54, 1000, 0.10,
                          0.05, trials=300)
    assert res["paired"]["mean_diff"] < 0.05
    assert res["paired"]["p_mrv_gt_simple"] < 0.5


# --- T11-35/36: distribution-free MC -----------------------------------------
def test_t11_35_mc_failure_rate_matches_exact_uniform():
    rng = _stream("n11_t35")
    res = sim.mc_failure_rate(39, 0.10, 0.05 / 3.0, 20000, rng)
    exact = th.binom_cdf_checked(0, 39, 0.10)
    assert res["k"] == 0
    assert abs(res["failure_rate"] - exact) < 0.01
    assert abs(exact - 0.9 ** 39) < 1e-12


def test_t11_36_mc_failure_rate_nonuniform():
    rng = _stream("n11_t36")
    for dist, kwargs in (("beta25", {"a": 2.0, "b": 5.0}),
                         ("beta52", {"a": 5.0, "b": 2.0})):
        res = sim.mc_failure_rate_nonuniform(
            54, 0.10, 0.05 / 3.0, 5000, rng, dist, **kwargs)
        exact = th.binom_cdf_checked(res["k"], 54, 0.10)
        assert abs(res["failure_rate"] - exact) < 0.02
    # Atoms have ties: the simulated rate is bounded by the
    # exact rate, not equal to it.
    rng2 = _stream("n11_t36_atoms")
    res = sim.mc_failure_rate_nonuniform(
        54, 0.10, 0.05 / 3.0, 5000, rng2, "atoms",
        values=(0.0, 0.2, 0.8, 1.0),
        weights=(0.1, 0.3, 0.5, 0.1))
    exact = th.binom_cdf_checked(res["k"], 54, 0.10)
    assert res["failure_rate"] <= exact + 0.02


# --- T11-37: bootstrap-max ---------------------------------------------------
def test_t11_37_bootstrap_max_diagnostic():
    rng = _stream("n11_t37")
    res = sim.bootstrap_max_diagnostic(40, 2000, rng)
    assert abs(res["theory_p_equal"]
               - (1.0 - (39.0 / 40.0) ** 40)) < 1e-12
    assert abs(res["observed_p_equal"] - res["theory_p_equal"]) < 0.05
    assert res["p_greater_is_zero"] is True
    lo, hi = res["cp_interval"]
    assert lo <= res["theory_p_equal"] <= hi


# --- T11-38: counterexamples --------------------------------------------------
def test_t11_38_counterexamples_uniform_rows():
    rows = sim.counterexamples()
    assert len(rows) == 6
    assert [r["id"] for r in rows] == [
        "CE-01", "CE-02", "CE-03", "CE-04", "CE-05", "CE-06"]
    for r in rows:
        assert set(r) == {"id", "claim", "construction", "result",
                          "implication"}
        assert all(r[k] for k in r)
    # CE-05 is the gate-redundancy correction (N9 line 87).
    ce05 = rows[4]
    assert "NON-binding" in ce05["implication"]
