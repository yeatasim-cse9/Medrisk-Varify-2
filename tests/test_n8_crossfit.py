"""N8 crossfit integration tests (supporting protocol §9:
T13/T14 design lineage, T17 determinism, T18/T19 fold sizes,
T22/T23 thresholds, T36 paired difference, T33 identities).

T34–T35 design registries on real caches; T36 determinism;
T37–T39 pooled identities; T40–T41 DEV lineage; T42 module safety
(no network / no secrets in the crossfit module).
"""

import pytest

from tests.n8_helpers import real_cache_frames, synthetic_clusters
from utils import crossfit as xf

DELTA_FOLD = 0.05 / 3


# T34: design registry — A81 pool 81, B61 pool 61, B61 excludes DEV.
def test_design_registry_pools():
    prof, _e1 = real_cache_frames()
    clusters = xf.build_canonical_clusters(prof)
    a81 = xf.build_fold_registry(clusters, "A81_RETROSPECTIVE",
                                 20261207)
    b61 = xf.build_fold_registry(clusters,
                                 "B61_DEV_DISJOINT_AMENDED", 20261207)
    assert a81["n_clusters"] == 81
    assert a81["fold_sizes"] == [27, 27, 27]
    assert a81["total_original_dev"] == 20
    assert b61["n_clusters"] == 61
    assert b61["fold_sizes"] == [21, 20, 20]
    assert b61["total_original_dev"] == 0


# T35: execute both designs on the real caches — pooled numbers
# are finite, thresholds frozen per fold, paired diff consistent.
def test_execute_both_designs_real_caches():
    prof, _e1 = real_cache_frames()
    clusters = xf.build_canonical_clusters(prof)
    for design_id in ("A81_RETROSPECTIVE",
                      "B61_DEV_DISJOINT_AMENDED"):
        reg = xf.build_fold_registry(clusters, design_id, 20261207)
        res = xf.execute_design(design_id, reg, clusters, 0.1,
                                DELTA_FOLD)
        assert len(res["fold_records"]) == 3
        for policy in ("mrv", "simple_a_1mb"):
            u = res["pooled"][policy]["mean_U"]
            assert u is None or 0.0 <= u <= 1.0
            r = res["pooled"][policy]["risk"]
            assert r is None or 0.0 <= r <= 1.0
        assert res["pooled_diff"] is not None
        assert abs(res["pooled_diff"]
                   - res["paired_mean_diff"]) < 1e-12


# T36: determinism — same seed/config gives identical results.
def test_execution_deterministic():
    clusters = synthetic_clusters(81, splits=["cal"] * 40
                                  + ["test"] * 41)
    reg = xf.build_fold_registry(clusters, "A81_RETROSPECTIVE",
                                 20261207)
    r1 = xf.execute_design("A81_RETROSPECTIVE", reg, clusters, 0.1,
                           DELTA_FOLD)
    r2 = xf.execute_design("A81_RETROSPECTIVE", reg, clusters, 0.1,
                           DELTA_FOLD)
    assert r1["pooled_diff"] == r2["pooled_diff"]
    assert r1["paired_diffs"] == r2["paired_diffs"]


# T37: paired difference equals the difference of pooled means.
def test_paired_diff_equals_mean_difference():
    clusters = synthetic_clusters(12)
    reg = {"folds": xf.make_folds(sorted(clusters), 20261207)}
    res = xf.execute_design("SYNTH", reg, clusters, 0.1, DELTA_FOLD)
    diff = (res["pooled"]["mrv"]["mean_U"]
            - res["pooled"]["simple_a_1mb"]["mean_U"])
    assert abs(res["pooled_diff"] - diff) < 1e-12


# T38: coverage = 1 - risk is FALSE in general (risk is any-error
# clusters, coverage is accepted S / total S) — pin the actual
# identities instead: coverage = accepted/total, risk = any-error
# clusters / clusters.
def test_coverage_risk_identities():
    clusters = synthetic_clusters(12)
    reg = {"folds": xf.make_folds(sorted(clusters), 20261207)}
    res = xf.execute_design("SYNTH", reg, clusters, 0.1, DELTA_FOLD)
    for policy in ("mrv", "simple_a_1mb"):
        p = res["pooled"][policy]
        assert p["coverage"] == p["supported_accepted"] / \
            p["supported_total"]
        assert p["risk"] == sum(
            rec["policies"][policy]["test_any_error_count"]
            for rec in res["fold_records"]) / p["n_clusters"]


# T39: thresholds are frozen per fold (same lam_final for every
# test cluster in the fold) and differ across folds in general.
def test_thresholds_frozen_per_fold():
    clusters = synthetic_clusters(81, splits=["cal"] * 40
                                  + ["test"] * 41)
    reg = xf.build_fold_registry(clusters, "A81_RETROSPECTIVE",
                                 20261207)
    res = xf.execute_design("A81_RETROSPECTIVE", reg, clusters,
                            0.1, DELTA_FOLD)
    for rec in res["fold_records"]:
        for policy in ("mrv", "simple_a_1mb"):
            lams = {e["lam"] for e in
                    rec["policies"][policy]["evaluations"]}
            assert lams == {rec["policies"][policy]["lam_final"]}


# T40: B61 test folds contain no DEV clusters (real caches).
def test_b61_no_dev_anywhere():
    prof, _e1 = real_cache_frames()
    clusters = xf.build_canonical_clusters(prof)
    reg = xf.build_fold_registry(clusters,
                                 "B61_DEV_DISJOINT_AMENDED", 20261207)
    for fold in reg["folds"]:
        for cid in fold:
            assert clusters[cid]["original_split"] != "dev"


# T41: A81 retrospective — DEV clusters ARE present in both roles
# across folds (documented overlap, not hidden).
def test_a81_dev_overlap_documented():
    prof, _e1 = real_cache_frames()
    clusters = xf.build_canonical_clusters(prof)
    reg = xf.build_fold_registry(clusters, "A81_RETROSPECTIVE",
                                 20261207)
    dev_in_test = sum(1 for fold in reg["folds"] for cid in fold
                      if clusters[cid]["original_split"] == "dev")
    assert dev_in_test == 20
    # Every DEV cluster is test exactly once (and cal twice).
    dev_test_counts = {}
    for fold in reg["folds"]:
        for cid in fold:
            if clusters[cid]["original_split"] == "dev":
                dev_test_counts[cid] = \
                    dev_test_counts.get(cid, 0) + 1
    assert len(dev_test_counts) == 20
    assert all(v == 1 for v in dev_test_counts.values())


# T42: the crossfit module uses no network and no secrets.
def test_crossfit_module_has_no_network_or_secrets():
    import pathlib

    text = pathlib.Path(xf.__file__).read_text(encoding="utf-8")
    for marker in ("requests", "urllib", "get_secret", "KAGGLE_",
                   "TG_BOT", "GITHUB_TOKEN", "socket"):
        assert marker not in text, marker
