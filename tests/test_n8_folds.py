"""N8 fold / calibration tests (protocol §9, T16–T32).

T16 row-order independence; T17 same seed same hash; T18/T19
fold sizes; T20 held-out-once/cal-twice; T21 role disjointness;
T22 identical role IDs for both policies; T23 test scores never
fit thresholds; T24 CRC reject-all; T25 k=0 needs n>=39; T26 k=1
boundary; T27 k=0 feasible, final = calibration max; T28 ties;
T29 Z excludes S and X2/DUP; T30 final = max(CRC, cert); T31
six-event budget; T32 no single 12-event family.
"""

import numpy as np
import pytest

from tests.n8_helpers import real_cache_frames, synthetic_clusters
from utils import crossfit as xf

DELTA_FOLD = 0.05 / 3


# T16: fold assignment independent of row order.
def test_t16_fold_assignment_row_order_independent():
    ids = [f"C{i:03d}" for i in range(81)]
    rng = np.random.default_rng(0)
    shuffled = list(ids)
    rng.shuffle(shuffled)
    a = xf.make_folds(ids, 20261207)
    b = xf.make_folds(shuffled, 20261207)
    assert [sorted(f) for f in a] == [sorted(f) for f in b]


# T17: same seed produces the same registry hash.
def test_t17_same_seed_same_registry_hash():
    ids = [f"C{i:03d}" for i in range(81)]
    assert xf.fold_registry_hash(xf.make_folds(ids, 20261207),
                                 20261207) == xf.fold_registry_hash(
        xf.make_folds(ids, 20261207), 20261207)
    assert xf.fold_registry_hash(xf.make_folds(ids, 20261207),
                                 20261207) != xf.fold_registry_hash(
        xf.make_folds(ids, 20261207), 20261208)


# T18: A81 sizes exactly 27/27/27.
def test_t18_a81_sizes():
    prof, _e1 = real_cache_frames()
    clusters = xf.build_canonical_clusters(prof)
    reg = xf.build_fold_registry(clusters, "A81_RETROSPECTIVE",
                                 20261207)
    assert reg["fold_sizes"] == [27, 27, 27]


# T19: B61 sizes exactly 21/20/20.
def test_t19_b61_sizes():
    prof, _e1 = real_cache_frames()
    clusters = xf.build_canonical_clusters(prof)
    reg = xf.build_fold_registry(clusters,
                                 "B61_DEV_DISJOINT_AMENDED", 20261207)
    assert reg["fold_sizes"] == [21, 20, 20]


# T20: each cluster held out once, calibrated twice.
def test_t20_held_out_once_calibrated_twice():
    prof, _e1 = real_cache_frames()
    clusters = xf.build_canonical_clusters(prof)
    for design_id in ("A81_RETROSPECTIVE",
                      "B61_DEV_DISJOINT_AMENDED"):
        reg = xf.build_fold_registry(clusters, design_id, 20261207)
        test_count, cal_count = {}, {}
        for f, fold in enumerate(reg["folds"]):
            for cid in fold:
                test_count[cid] = test_count.get(cid, 0) + 1
            cal = [c for j, ff in enumerate(reg["folds"])
                   if j != f for c in ff]
            for cid in cal:
                cal_count[cid] = cal_count.get(cid, 0) + 1
        assert all(v == 1 for v in test_count.values())
        assert all(v == 2 for v in cal_count.values())
        assert len(test_count) == reg["n_clusters"]


# T21: per-fold test/calibration disjoint.
def test_t21_fold_roles_disjoint():
    clusters = synthetic_clusters(81)
    reg = xf.build_fold_registry(clusters, "A81_RETROSPECTIVE",
                                 20261207)
    for f, fold in enumerate(reg["folds"]):
        cal = [c for j, ff in enumerate(reg["folds"])
               if j != f for c in ff]
        assert not set(fold) & set(cal)
        assert xf.assert_role_integrity(
            "A81_RETROSPECTIVE", cal, fold, clusters) is None


# T22: both policies use identical role IDs.
def test_t22_both_policies_identical_role_ids():
    clusters = synthetic_clusters(12)
    ids = sorted(clusters)
    res = xf.execute_fold("A81_RETROSPECTIVE", 0, ids[:8], ids[8:],
                          clusters, 0.1, DELTA_FOLD)
    assert res["policies"]["mrv"]["n_cal"] == 8
    assert res["policies"]["simple_a_1mb"]["n_cal"] == 8
    assert res["policies"]["mrv"]["n_test"] == 4
    assert res["policies"]["simple_a_1mb"]["n_test"] == 4
    # Thresholds recompute from the SAME cal IDs per policy.
    for policy in ("mrv", "simple_a_1mb"):
        z_cal = [clusters[c]["z"][policy] for c in ids[:8]]
        expect = xf.calibrate_and_validate(z_cal, 0.1, DELTA_FOLD)
        assert res["thresholds"][policy]["lam_final"] == \
            expect["lam_final"]


# T23: no test scores used to fit thresholds — altering test
# scores leaves calibration thresholds unchanged (81 clusters so
# the calibration is non-trivial: n_cal=54, k=0 feasible).
def test_t23_test_scores_do_not_fit_thresholds():
    clusters = synthetic_clusters(81)
    folds = xf.make_folds(sorted(clusters), 20261207)
    cal, test = folds[1] + folds[2], folds[0]
    before = xf.execute_fold("A81_RETROSPECTIVE", 0, cal, test,
                             clusters, 0.1, DELTA_FOLD)
    perturbed = {}
    for cid, cl in clusters.items():
        cl = dict(cl)
        if cid in test:
            cl = dict(cl)
            cl["q_mrv"] = [1.0] * 10
            cl["q_simple"] = [1.0] * 10
            cl["z"] = {"mrv": 1.0, "simple_a_1mb": 1.0}
            cl["s_scores"] = {"mrv": [1.0, 1.0],
                              "simple_a_1mb": [1.0, 1.0]}
        perturbed[cid] = cl
    after = xf.execute_fold("A81_RETROSPECTIVE", 0, cal, test,
                            perturbed, 0.1, DELTA_FOLD)
    for policy in ("mrv", "simple_a_1mb"):
        assert after["thresholds"][policy]["lam_final"] == \
            before["thresholds"][policy]["lam_final"]
        # ... while the test evaluations DO change.
        assert after["policies"][policy]["mean_U"] == 1.0
        assert before["policies"][policy]["mean_U"] < 1.0


# T24: CRC n=0 / insufficient n returns reject-all.
def test_t24_crc_reject_all_small_n():
    lam0 = xf.calibrate_and_validate([], alpha=0.1,
                                     delta_fold=DELTA_FOLD)
    assert lam0["lam_final"] == 1.0
    assert lam0["threshold_feasible"] is False
    lam3 = xf.calibrate_and_validate([0.1, 0.2, 0.3], alpha=0.1,
                                     delta_fold=DELTA_FOLD)
    assert lam3["lam_final"] == 1.0
    assert lam3["k"] is None


# T25: k=0 requires n>=39 at alpha=.1, delta=.05/3.
def test_t25_k0_needs_n39():
    for n in (36, 38):
        assert xf.max_feasible_k(n, 0.1, DELTA_FOLD) is None, n
    for n in (39, 40, 41, 54):
        assert xf.max_feasible_k(n, 0.1, DELTA_FOLD) == 0, n
    assert xf.cert_min_n(0.1, DELTA_FOLD) == 39


# T26: n=54 k=1 rejected at fold delta, accepted at .05.
def test_t26_k1_boundary_n54():
    assert 1 not in xf.feasible_ks(54, 0.1, DELTA_FOLD)
    assert 1 in xf.feasible_ks(54, 0.1, 0.05)
    assert abs(xf.binom_cdf_le(1, 54, 0.1) - 0.02366974) < 5e-9


# T27: n=40/41/54 k=0 feasible, final equals calibration max.
def test_t27_k0_feasible_final_is_cal_max():
    rng = np.random.default_rng(2)
    for n in (40, 41, 54):
        z = rng.random(n)
        lam = xf.calibrate_and_validate(z, alpha=0.1,
                                        delta_fold=DELTA_FOLD)
        assert lam["k"] == 0
        assert lam["lam_cert"] == float(max(z))
        assert lam["lam_final"] == float(max(z))


# T28: ties at threshold rejected exactly (strict >).
def test_t28_ties_at_threshold_rejected():
    from utils.crossfit_bootstrap import _synth_cluster

    cl = _synth_cluster("C000", 0.4, 0.4, [0.5, 0.6], [0.5, 0.6])
    ev = xf.evaluate_cluster(cl, "mrv", 0.5)
    assert ev["accepted_s"] == 1  # only 0.6 > 0.5
    assert ev["U"] == 0.5


# T29: Z excludes S and X2/DUP.
def test_t29_z_excludes_s_and_diagnostics():
    # Hand-built cluster: S scores 0.99 exceed the non-S max 0.3;
    # Z (max over non-S only) must be 0.3, and risk at lam=0.2
    # must be 1 (Z > lam) while U counts only the S scores.
    q_mrv = [0.99, 0.99, 0.3, 0.2, 0.1, 0.0, 0.0, 0.0, 0.0, 0.0]
    is_supported = [True, True] + [False] * 8
    z_mrv = max(q for q, s in zip(q_mrv, is_supported) if not s)
    assert z_mrv == 0.3
    cl = {
        "cluster_id": "C000", "original_split": "cal",
        "group": "General",
        "item_ids": [f"C000_i{i}" for i in range(10)],
        "condition": ["S", "S", "C", "C", "X", "X", "X", "X",
                      "I0", "I0"],
        "polarity": ["yes"] * 5 + ["no"] * 5,
        "q_mrv": q_mrv, "q_simple": list(q_mrv),
        "is_supported": is_supported,
        "z": {"mrv": z_mrv, "simple_a_1mb": z_mrv},
        "s_scores": {"mrv": [0.99, 0.99],
                     "simple_a_1mb": [0.99, 0.99]},
        "n_items": 10, "n_s": 2, "n_nons": 8, "eligible": True,
    }
    ev = xf.evaluate_cluster(cl, "mrv", 0.2)
    assert ev["risk"] == 1.0  # Z 0.3 > 0.2
    assert ev["accepted_s"] == 2
    ev = xf.evaluate_cluster(cl, "mrv", 0.3)
    assert ev["risk"] == 0.0  # strict: 0.3 > 0.3 is False
    # On real data: Z recomputed from canonical non-S rows only.
    prof, _e1 = real_cache_frames()
    clusters = xf.build_canonical_clusters(prof)
    canon = prof[prof["condition"].isin(["S", "C", "X", "I0"])]
    for cid, cl in list(clusters.items())[:5]:
        rows = canon[canon["cluster_id"] == cid]
        nons = rows[rows["condition"] != "S"]
        assert abs(nons["q"].max() - cl["z"]["mrv"]) < 1e-12
        assert abs(nons["q_simple"].max()
                   - cl["z"]["simple_a_1mb"]) < 1e-12


# T30: final threshold = max(CRC, cert).
def test_t30_final_is_max_crc_cert():
    rng = np.random.default_rng(3)
    for n in (9, 20, 40, 54, 100):
        z = rng.random(n)
        lam = xf.calibrate_and_validate(z, alpha=0.1,
                                        delta_fold=DELTA_FOLD)
        assert lam["lam_final"] == max(lam["lam_crc"],
                                       lam["lam_cert"])


# T31: six times delta_fold equals .10 to numeric tolerance.
def test_t31_six_event_budget():
    assert abs(xf.six_event_total(DELTA_FOLD) - 0.10) < 1e-12
    assert abs(DELTA_FOLD - 0.05 / 3) < 1e-15
    assert DELTA_FOLD != 0.0167


# T32: A81 and B61 are NOT one simultaneous six-event family.
def test_t32_no_single_twelve_event_family():
    assert abs(6 * DELTA_FOLD - 0.10) < 1e-12
    assert abs(12 * DELTA_FOLD - 0.10) > 1e-9  # 12 events = 0.20
    assert xf.DESIGNS["A81_RETROSPECTIVE"]["interpretation"] == \
        "retrospective"
    assert xf.DESIGNS["B61_DEV_DISJOINT_AMENDED"][
        "interpretation"] == "amended"
