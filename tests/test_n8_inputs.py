"""N8 input / lineage tests (protocol §9, T01–T15).

T01 wrong source SHA; T02 missing cache; T03 SHA mismatch; T04
duplicate item ID; T05 unmatched join ID; T06 field mismatch;
T07 bad scores; T08 join tolerance; T09 diagnostics excluded;
T10 per-polarity composition; T11 two S / eight non-S; T12
selection lineage; T13 A81 overlap flag; T14 B61 DEV-free; T15
unapproved licence/protocol blocks empirical runs. Supporting
config-validation and N7-closure tests are labelled as such.
"""

import copy
import hashlib
import json
from pathlib import Path

import pytest

from tests.n8_helpers import REPO_ROOT, load_script_module, \
    real_cache_frames
from utils import cache_validation as cacheval
from utils import crossfit as xf
from utils import n8_reporting as n8rep
from utils import provenance

SCRIPT = load_script_module()


def _load_config():
    return json.loads(
        (REPO_ROOT / "configs" / "n8_config.json").read_text())


# --- Supporting: config validation (protocol §3.3) -------------------
def test_config_valid_locked_granted():
    cfg = _load_config()
    assert SCRIPT.validate_config(cfg) == []
    assert cfg["protocol_status"] == "LOCKED"
    assert cfg["licence_status"] == "GRANTED"
    assert cfg["licence_evidence_ref"] == "DATA_LICENSING.md"
    assert cfg["stage"] == "N8" and cfg["experiment"] == "E8"
    assert cfg["seed"] == 20261207
    assert cfg["designs"] == ["A81_RETROSPECTIVE",
                              "B61_DEV_DISJOINT_AMENDED"]


def test_config_rejects_unknown_missing_mistyped():
    cfg = _load_config()
    bad = copy.deepcopy(cfg)
    bad["surprise_field"] = 1
    assert any("unknown" in p for p in SCRIPT.validate_config(bad))
    bad = copy.deepcopy(cfg)
    del bad["alpha"]
    assert any("missing" in p for p in SCRIPT.validate_config(bad))
    bad = copy.deepcopy(cfg)
    bad["alpha"] = "0.1"
    assert any("alpha" in p for p in SCRIPT.validate_config(bad))
    bad = copy.deepcopy(cfg)
    bad["gpu_budget_hours"] = True
    assert any("gpu_budget_hours" in p
               for p in SCRIPT.validate_config(bad))


def test_config_rejects_wrong_locked_values():
    cfg = _load_config()
    for field, wrong in (
            ("seed", 1), ("alpha", 0.05), ("device", "gpu"),
            ("gpu_budget_hours", 1),
            ("designs", ["A81_RETROSPECTIVE"]),
            ("fold_count", 4), ("delta_star", 0.1),
            ("policies", ["mrv"]),
            ("bootstrap_diagnostic_reps", 2000),
            ("allow_gpu", True),
            ("licence_status", "MAYBE")):
        bad = copy.deepcopy(cfg)
        bad[field] = wrong
        problems = SCRIPT.validate_config(bad)
        assert problems, f"{field}={wrong!r} was accepted"


# T01: wrong original source SHA rejected.
def test_t01_wrong_source_sha_rejected():
    with pytest.raises(provenance.ProvenanceError):
        provenance.verify_source_commit("0" * 40)
    with pytest.raises(provenance.ProvenanceError):
        provenance.verify_source_commit(
            "3cde2b6b7848a2f42b1a6dadec36bd1dcd4a2101")
    assert provenance.verify_source_commit(
        provenance.SOURCE_COMMIT) == provenance.SOURCE_COMMIT


# T02: missing core cache rejected.
def test_t02_missing_core_cache_rejected():
    with pytest.raises(cacheval.CacheError):
        cacheval.load_parquet_checked(
            Path("/nonexistent/hc_item_profiles.parquet"),
            "hc_item_profiles.parquet")


# T03: SHA-256 mismatch rejected despite matching size.
def test_t03_sha_mismatch_rejected_despite_matching_size(tmp_path):
    a = tmp_path / "a.parquet"
    b = tmp_path / "b.parquet"
    a.write_bytes(b"\x00" * 100)
    b.write_bytes(b"\x01" * 100)
    assert a.stat().st_size == b.stat().st_size
    assert cacheval.sha256_file(a) != cacheval.sha256_file(b)
    with pytest.raises(SCRIPT.N8Refusal):
        SCRIPT._verify_cache_hash(
            "hc_item_profiles.parquet", cacheval.sha256_file(b))
    SCRIPT._verify_cache_hash(
        "hc_item_profiles.parquet",
        SCRIPT.EXPECTED_CACHE_HASHES["hc_item_profiles.parquet"])


# T04: duplicate item ID rejected.
def test_t04_duplicate_item_id_rejected():
    import pandas as pd

    prof, _e1 = real_cache_frames()
    dup = prof.iloc[[0, 0]].copy()
    frame = pd.concat([prof.iloc[:5], dup], ignore_index=True)
    rep = cacheval.validate_schema(frame, "hc_item_profiles.parquet")
    assert rep["duplicate_id_count"] >= 1


# T05: outer-join unmatched ID rejected.
def test_t05_unmatched_join_id_rejected():
    prof, e1 = real_cache_frames()
    e1_short = e1.iloc[:-1].copy()  # drop one item
    with pytest.raises(SCRIPT.N8Refusal):
        SCRIPT._join_and_validate(prof, e1_short)


# T06: split/group/condition/polarity mismatch rejected.
def test_t06_field_mismatch_rejected():
    prof, e1 = real_cache_frames()
    bad = e1.copy()
    bad.loc[bad.index[0], "split"] = "dev" \
        if bad.loc[bad.index[0], "split"] != "dev" else "cal"
    with pytest.raises(SCRIPT.N8Refusal):
        SCRIPT._join_and_validate(prof, bad)
    bad = e1.copy()
    bad.loc[bad.index[0], "condition"] = "X" \
        if bad.loc[bad.index[0], "condition"] != "X" else "S"
    with pytest.raises(SCRIPT.N8Refusal):
        SCRIPT._join_and_validate(prof, bad)


# T07: missing/NaN/inf/out-of-range score rejected.
def test_t07_bad_scores_rejected():
    prof, _e1 = real_cache_frames()
    for bad_value in (float("nan"), float("inf"), 1.5, -0.1):
        bad = prof.copy()
        bad.loc[bad.index[0], "q"] = bad_value
        with pytest.raises(xf.CrossfitError):
            xf.build_canonical_clusters(bad)


# T08: score-only join tolerance documented and enforced.
def test_t08_join_tolerance_enforced():
    prof, e1 = real_cache_frames()
    out = SCRIPT._join_and_validate(prof, e1)
    assert out["max_abs_diff_score_mrv_q"] == 0.0
    assert out["max_abs_diff_score_mrv_q"] <= xf.JOIN_TOLERANCE
    assert xf.JOIN_TOLERANCE == 5e-7
    bad = e1.copy()
    bad.loc[bad.index[0], "score_mrv"] += 1e-6  # above tolerance
    with pytest.raises(SCRIPT.N8Refusal):
        SCRIPT._join_and_validate(prof, bad)


# T09: diagnostics excluded, canonical count verified.
def test_t09_diagnostics_excluded_canonical_counts():
    prof, _e1 = real_cache_frames()
    assert int((prof["condition"] == "X2").sum()) == 134
    assert int(prof["condition"].str.startswith("DUP").sum()) == 162
    clusters = xf.build_canonical_clusters(prof)
    assert len(clusters) == 81
    assert sum(c["n_items"] for c in clusters.values()) == 810
    for split, (n_cl, n_it) in (
            ("dev", (20, 200)), ("cal", (36, 360)),
            ("test", (25, 250))):
        ids = [c for c, cl in clusters.items()
               if cl["original_split"] == split]
        assert len(ids) == n_cl, split
        assert sum(clusters[c]["n_items"] for c in ids) == n_it, split


# T10: each polarity S/C/X/X/I0 exact.
def test_t10_per_polarity_composition_exact():
    prof, _e1 = real_cache_frames()
    clusters = xf.build_canonical_clusters(prof)
    for cl in clusters.values():
        for ans in ("yes", "no"):
            conds = sorted(
                c for c, p in zip(cl["condition"], cl["polarity"])
                if p == ans)
            assert conds == ["C", "I0", "S", "X", "X"], cl["cluster_id"]


# T11: two S and eight non-S per cluster.
def test_t11_two_s_eight_nons_per_cluster():
    prof, _e1 = real_cache_frames()
    clusters = xf.build_canonical_clusters(prof)
    for cl in clusters.values():
        assert cl["n_s"] == 2
        assert cl["n_nons"] == 8
        assert sum(cl["is_supported"]) == 2


# T12: selection lineage — original DEV identified.
def test_t12_selection_lineage_dev_identified():
    prof, _e1 = real_cache_frames()
    clusters = xf.build_canonical_clusters(prof)
    dev = [c for c, cl in clusters.items()
           if cl["original_split"] == "dev"]
    assert len(dev) == 20
    # Every cluster has exactly one original split; DEV clusters
    # are the selection population (excluded from B61).
    for cl in clusters.values():
        assert cl["original_split"] in ("dev", "cal", "test")
    assert len([c for c, cl in clusters.items()
                if cl["original_split"] in ("cal", "test")]) == 61


# T13: A81 known overlap flags no confirmatory claim.
def test_t13_a81_overlap_flagged_retrospective():
    assert xf.DESIGNS["A81_RETROSPECTIVE"]["interpretation"] == \
        "retrospective"
    prof, _e1 = real_cache_frames()
    clusters = xf.build_canonical_clusters(prof)
    reg = xf.build_fold_registry(clusters, "A81_RETROSPECTIVE",
                                 20261207)
    assert reg["total_original_dev"] == 20
    assert xf.DESIGNS["A81_RETROSPECTIVE"]["n_clusters"] == 81


# T14: B61 contains no original DEV in either role.
def test_t14_b61_no_dev_either_role():
    prof, _e1 = real_cache_frames()
    clusters = xf.build_canonical_clusters(prof)
    reg = xf.build_fold_registry(clusters,
                                 "B61_DEV_DISJOINT_AMENDED", 20261207)
    assert reg["total_original_dev"] == 0
    for fold in reg["folds"]:
        for cid in fold:
            assert clusters[cid]["original_split"] != "dev"
        cal = [c for f in reg["folds"] if f is not fold for c in f]
        for cid in cal:
            assert clusters[cid]["original_split"] != "dev"


# T15: unapproved licensing/protocol blocks empirical runs.
def test_t15_unapproved_blocks_empirical():
    cfg = _load_config()
    # DRAFT protocol blocks even with a granted licence. Build the
    # DRAFT case from a copy: the shipped config is LOCKED after the
    # 2026-12-09 lock, so the live config no longer exercises it.
    draft = copy.deepcopy(cfg)
    draft["protocol_status"] = "DRAFT_PENDING_APPROVAL"
    with pytest.raises(SCRIPT.N8Refusal):
        SCRIPT.require_empirical_allowed(draft, "full")
    # LOCKED protocol with an unresolved licence also blocks.
    locked_unresolved = copy.deepcopy(cfg)
    locked_unresolved["protocol_status"] = "LOCKED"
    locked_unresolved["licence_status"] = "UNRESOLVED"
    with pytest.raises(SCRIPT.N8Refusal):
        SCRIPT.require_empirical_allowed(locked_unresolved, "full")
    # LOCKED + GRANTED is the only combination that passes.
    locked_granted = copy.deepcopy(cfg)
    locked_granted["protocol_status"] = "LOCKED"
    locked_granted["licence_status"] = "GRANTED"
    assert SCRIPT.require_empirical_allowed(
        locked_granted, "full") is None


# --- Supporting: N7 closure manifest (§1.2) ---------------------------
def test_closure_preserves_original_gates(tmp_path):
    gates_path = REPO_ROOT / "manifests" / "n7_quality_gates.json"
    before = gates_path.read_bytes()
    before_sha = hashlib.sha256(before).hexdigest()
    closure = n8rep.write_n7_closure_manifest(
        REPO_ROOT, "test-t11", tmp_path / "n7_closure_test-t11.json",
        rerun_test_counts={"passed": 80, "failed": 0, "skipped": 0})
    assert gates_path.read_bytes() == before
    assert closure["original_n7_quality_gates"]["sha256"] == before_sha
    assert closure["original_n7_quality_gates"][
        "preserved_byte_for_byte"] is True
    assert closure["qg01_n00b_verification"]["status"] == "VERIFIED"
    # Verified 2026-12-09: the N7 CSV on GitHub records 80 rows (all
    # passed), matching the 80 pytest tests. An earlier stale local
    # copy had 79 rows; it was refreshed from the verified GitHub
    # copy, so there is no recording gap.
    assert closure["qg22_unit_test_rerun"]["n_rows"] == 80
    assert closure["qg22_unit_test_rerun"]["n_passed"] == 80
    assert closure["qg22_unit_test_rerun"]["status"] == "VERIFIED"
    assert "80" in closure["qg22_unit_test_rerun"]["note"]
    assert closure["qg22_unit_test_rerun"][
        "rerun_at_n8_source_commit"] == {"passed": 80, "failed": 0,
                                         "skipped": 0}
    assert closure["qg24_backup_readback_checkpoint"][
        "checkpoint_contains_n7_done"] is True
    assert closure["n7_final_report_lines"] == 156


def test_closure_provenance_correction(tmp_path):
    closure = n8rep.write_n7_closure_manifest(
        REPO_ROOT, "test-t12", tmp_path / "n7_closure_test-t12.json")
    assert closure["v2_commit_sha_at_n7"] == (
        "3cde2b6b7848a2f42b1a6dadec36bd1dcd4a2101")
    assert closure["v2_tree_sha_at_n7"] == (
        "2f0caab749ce5a6f6bef7ef14b610ef89f8ad5dd")
    assert closure["v2_commit_sha_at_n7"] != closure["v2_tree_sha_at_n7"]
    assert "mislabel" in closure["provenance_correction"]
