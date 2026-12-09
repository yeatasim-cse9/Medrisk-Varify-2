"""N8 bootstrap tests (protocol §9, T39–T47, plus §6.3 synthetics).

T39 identical policies; T40 one draw per fold shared by both
policies; T41 same occurrence reused in both calibration roles;
T42 duplicate occurrence weight preserved; T43 each fold
recalibrated for both policies; T44 fold sizes unchanged; T45
deterministic per named seed; T46 undefined reps counted; T47
degenerate interval not labelled equivalence proof.
"""

import numpy as np
import pytest

from tests.n8_helpers import synthetic_clusters
from utils import bootstrap as boot
from utils import crossfit as xf
from utils import crossfit_bootstrap as xboot
from utils.crossfit_bootstrap import _synth_cluster

DELTA_FOLD = 0.05 / 3


def _boot(clusters, folds, n_boot=100, seed=20261207,
          stream="n8_test", rng=None):
    registry = {"folds": folds}
    rng = rng or boot.make_rng(seed, stream)
    return xboot.joint_fold_bootstrap(
        "SYNTH", registry, clusters, 0.1, DELTA_FOLD, n_boot, rng)


class RecordingRng:
    """Wraps a real generator and records every integers() call
    (low/high/size) so the draw pattern is observable."""

    def __init__(self, seed=20261207, stream="n8_rec"):
        self._rng = boot.make_rng(seed, stream)
        self.calls = []

    def integers(self, low, high=None, size=None, dtype=None, **kw):
        self.calls.append({"low": low, "high": high, "size": size})
        return self._rng.integers(low, high=high, size=size,
                                  dtype=dtype or np.int64, **kw)


# T39: identical policies yield exact zero difference every draw.
def test_t39_identical_policies_zero_diff():
    clusters, folds = xboot._synth_design()
    for c in clusters.values():
        c["z"]["simple_a_1mb"] = c["z"]["mrv"]
        c["s_scores"]["simple_a_1mb"] = list(c["s_scores"]["mrv"])
        c["q_simple"] = list(c["q_mrv"])
    res = _boot(clusters, folds, n_boot=50)
    assert res["point_estimate"] == 0.0
    assert all(d == 0.0 for d in res["diffs"])
    assert res["zero_difference_fraction"] == 1.0


# T40: draw once per fold, shared by both policies — exactly 3
# integers() calls per replicate (one per fold, not per policy).
def test_t40_one_draw_per_fold_shared():
    clusters = synthetic_clusters(27)
    folds = xf.make_folds(sorted(clusters), 20261207)
    rng = RecordingRng()
    _boot(clusters, folds, n_boot=10, rng=rng)
    assert len(rng.calls) == 30  # 10 reps x 3 folds
    for call in rng.calls:
        assert call["low"] == 0
        assert call["size"] in (9, 9, 9)


# T41/T42: same sampled occurrence reused in both calibration
# roles, with duplicate weight preserved. Fixed-draw fixture
# (every draw returns index 0): each sampled fold is its first
# cluster repeated to full size. 81 clusters so the calibration
# is non-trivial (n_cal=54, k=0 feasible, lam_final=0.5).
# Hand computation under the shared-draws model:
#  - test fold 0 = [c00 x27]: U_mrv=1.0 each (special cluster),
#    U_simple=0.0 each;
#  - test folds 1,2 = [c27 x27, c54 x27]: U=0 both policies;
#  - per-rep diff = (27*1.0 + 0 + 0) / 81 = 1/3.
# If draws were per-policy or occurrences were not shared across
# roles, the diffs would not all equal exactly 1/3.
def test_t41_t42_shared_draws_and_duplicate_weight():
    class FixedRng:
        def integers(self, low, high=None, size=None, **kw):
            return np.zeros(size, dtype=np.int64)

    clusters = {}
    for i in range(81):
        special = (i == 0)
        clusters[f"c{i:02d}"] = _synth_cluster(
            f"c{i:02d}", 0.5, 0.5,
            [1.0, 1.0] if special else [0.0, 0.0],
            [0.0, 0.0])
    folds = [[f"c{i:02d}" for i in range(27)],
             [f"c{i:02d}" for i in range(27, 54)],
             [f"c{i:02d}" for i in range(54, 81)]]
    res = _boot(clusters, folds, n_boot=5, rng=FixedRng())
    assert res["n_valid_bootstrap"] == 5
    assert res["n_undefined_bootstrap"] == 0
    assert all(abs(d - 1.0 / 3.0) < 1e-12 for d in res["diffs"])
    assert res["lam_final_median"]["mrv"] == 0.5
    assert res["lam_final_median"]["simple_a_1mb"] == 0.5


# T43: each bootstrap fold recalibrated for both policies —
# lam_final distributions exist per policy and differ when Z
# differs per policy.
def test_t43_each_fold_recalibrated_both_policies():
    clusters = synthetic_clusters(81)
    folds = xf.make_folds(sorted(clusters), 20261207)
    res = _boot(clusters, folds, n_boot=50)
    for policy in ("mrv", "simple_a_1mb"):
        assert res["lam_final_median"][policy] is not None
        assert res["lam_final_min"][policy] is not None
        assert res["lam_final_max"][policy] is not None
        assert 0.0 <= res["lam_final_median"][policy] <= 1.0
    assert res["nontrivial_frequency"]["mrv"] is not None


# T44: fold sizes unchanged in stratified bootstrap.
def test_t44_fold_sizes_unchanged():
    clusters = synthetic_clusters(81)
    folds = xf.make_folds(sorted(clusters), 20261207)
    rng = RecordingRng()
    _boot(clusters, folds, n_boot=5, rng=rng)
    sizes = [c["size"] for c in rng.calls]
    assert sizes == [27, 27, 27] * 5


# T45: bootstrap deterministic per named seed.
def test_t45_bootstrap_deterministic_per_seed():
    clusters = synthetic_clusters(81)
    folds = xf.make_folds(sorted(clusters), 20261207)
    r1 = _boot(clusters, folds, n_boot=50, stream="n8_test")
    r2 = _boot(clusters, folds, n_boot=50, stream="n8_test")
    r3 = _boot(clusters, folds, n_boot=50, stream="n8_other")
    assert r1["diffs"] == r2["diffs"]
    assert r1["diffs"] != r3["diffs"]


# T46: undefined replicate counted and gate flagged.
def test_t46_undefined_reps_counted():
    clusters = {}
    for i in range(9):
        cl = _synth_cluster(f"d{i}", 0.3, 0.2, [0.8, 0.7],
                            [0.6, 0.5])
        cl["s_scores"] = {"mrv": [], "simple_a_1mb": []}
        clusters[f"d{i}"] = cl
    folds = xf.make_folds(sorted(clusters), 20261207)
    res = _boot(clusters, folds, n_boot=20)
    assert res["n_undefined_bootstrap"] == 20
    assert res["n_valid_bootstrap"] == 0
    assert res["ci_low"] is None and res["ci_high"] is None
    assert res["status"] == "undefined"


# T47: degenerate diagnostic interval not labelled equivalence proof.
def test_t47_degenerate_interval_not_equivalence():
    clusters, folds = xboot._synth_design()
    for c in clusters.values():
        c["z"]["simple_a_1mb"] = c["z"]["mrv"]
        c["s_scores"]["simple_a_1mb"] = list(c["s_scores"]["mrv"])
        c["q_simple"] = list(c["q_mrv"])
    res = _boot(clusters, folds, n_boot=50)
    assert res["degenerate"] is True
    assert "diagnostic" in res["ci_method"]
    assert "equivalence" not in res["ci_method"].lower()
    assert "NOT a validated" in res["ci_method"]


# §6.3 synthetic suite (reduced-size coverage check here; the
# full-size version runs under --selftest / --synthetic).
def test_synthetic_checks_pass():
    results = {}
    for fn in xboot.SYNTHETIC_CHECKS:
        if fn is xboot.check_nonregular_bootstrap_coverage:
            name, ok, detail = fn(n_datasets=5, n_boot=50)
        else:
            name, ok, detail = fn()
        results[name] = ok
        assert ok, f"{name}: {detail}"
    assert set(results) == {
        "SYN-IDENTICAL-POLICIES", "SYN-KNOWN-TOY",
        "SYN-TIED-SCORES", "SYN-UNEQUAL-WEIGHTING",
        "SYN-HIGH-NONS-MAXIMA", "SYN-CALIBRATION-BOUND",
        "SYN-BOOTSTRAP-COVERAGE"}
