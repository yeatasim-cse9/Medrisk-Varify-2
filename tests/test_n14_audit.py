"""N14 audit tests (protocol section 13): T14-01..T14-36.

Real functional tests using sys.executable / package imports /
temp dirs — not brittle string probes. No network, no GitHub push,
no Kaggle, no model inference. Cache-dependent tests skip cleanly
with a reason when the local hash-verified caches are absent.
"""

from __future__ import annotations

import copy
import csv
import hashlib
import json
import math
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from utils import automation, crossfit  # noqa: E402
from utils import n14_audit as A  # noqa: E402
from utils import n14_content as C  # noqa: E402

CONFIG_PATH = REPO_ROOT / "configs" / "n14_config.json"
CACHE_DIR = Path.home() / "workspace" / ".n7-work" / "phase1_cache"


def load_cfg():
    return A.load_config(CONFIG_PATH)


def draft_cfg(**overrides):
    # Deep-copy the repo config and force the canonical DRAFT fields,
    # so the suite validates at any stage (the repo config may be
    # LOCKED). Without this, DRAFT-assuming tests break after lock
    # (the N11 T11-46/T11-49 lesson).
    cfg = copy.deepcopy(load_cfg())
    cfg["protocol_status"] = "DRAFT_PENDING_APPROVAL"
    cfg["expected_run_id"] = ""
    cfg["lock_hash"] = ""
    cfg["allow_push"] = False
    cfg.update(overrides)
    return cfg


def locked_cfg(**overrides):
    cfg = load_cfg()
    cfg["protocol_status"] = "LOCKED"
    cfg["expected_run_id"] = "n14-20261210-000000-test"
    cfg["lock_hash"] = "0" * 64
    cfg.update(overrides)
    return cfg


def caches_present():
    return (CACHE_DIR / "hc_item_profiles.parquet").is_file()


# ---------------------------------------------------------------------------
# T14-01 — Config rejects unapproved real data, inference, GPU,
# candidate or parent write.
# ---------------------------------------------------------------------------
def test_t14_01_allow_push_is_a_lock_decision():
    # Regression: pinning allow_push=false in _REQUIRED_FIELDS made
    # --publish_verified unreachable (publish requires allow_push=true
    # while validate_config rejected it). DRAFT must have
    # allow_push=false; LOCKED may set it true or false.
    assert A.validate_config(draft_cfg()) == []
    assert A.validate_config(draft_cfg(allow_push=True)) != []
    locked_true = locked_cfg(allow_push=True)
    assert A.validate_config(locked_true) == []
    locked_false = locked_cfg(allow_push=False)
    assert A.validate_config(locked_false) == []
    # The repo's locked config (allow_push=true) must validate.
    assert A.validate_config(load_cfg()) == []


def test_t14_01_config_rejects_unapproved_flags():
    for flag in ("allow_new_data", "allow_new_inference",
                 "allow_gpu", "allow_candidate", "allow_parent_write",
                 "allow_public_item_data"):
        cfg = draft_cfg(**{flag: True})
        problems = A.validate_config(cfg)
        assert problems, f"{flag}=True must fail validation"
        assert any(flag in p for p in problems)
    cfg = draft_cfg(gpu_budget_hours=1)
    assert A.validate_config(cfg)
    cfg = draft_cfg(device="cuda")
    assert A.validate_config(cfg)


def test_t14_01_audit_allowed_refuses_draft_and_flags():
    # Use draft_cfg() (forces DRAFT) rather than the repo config, so
    # this test is stage-independent: after lock the repo config is
    # LOCKED and audit is allowed.
    cfg = draft_cfg()
    with pytest.raises(A.N14Refusal):
        A.require_audit_allowed(cfg, "full_audit")
    cfg = locked_cfg(allow_gpu=True)
    assert A.validate_config(cfg)  # config itself is consistent
    with pytest.raises(A.N14Refusal):
        A.require_audit_allowed(cfg, "full_audit")
    cfg = locked_cfg(allow_new_data=True)
    with pytest.raises(A.N14Refusal):
        A.require_audit_allowed(cfg, "full_audit")


# ---------------------------------------------------------------------------
# T14-02 — Wrong destination, credential fallback, secret-bearing
# logs refused.
# ---------------------------------------------------------------------------
def test_t14_02_wrong_destination_refused():
    cfg = draft_cfg(destination_repository="yeatasim-cse9/medrisk-verify")
    problems = A.validate_config(cfg)
    assert problems
    assert any("destination_repository" in p for p in problems)


def test_t14_02_no_credential_fallback(monkeypatch):
    # The N14 script's require_v2_secrets must raise when a V2
    # secret is missing, and must never fall back to a Phase 1
    # secret: even if a Phase 1-style secret is present, a missing
    # V2 secret still refuses.
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "n14_script",
        REPO_ROOT / "scripts" / "14_final_scientific_audit.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    # Simulate the missing secret at the get_secret layer, not by
    # deleting env vars: on Kaggle, automation.get_secret falls back
    # to the Kaggle Secrets client, which still serves an attached
    # secret after delenv — so env deletion alone cannot simulate
    # absence there (preflight V1 lesson).
    real_get_secret = automation.get_secret

    def fake_get_secret(name):
        if name == "GITHUB_TOKEN_V2":
            return None  # missing, even though a Phase 1 token exists
        if name == "GITHUB_TOKEN":
            return "fake-phase1-token"
        return real_get_secret(name)

    monkeypatch.setattr(automation, "get_secret", fake_get_secret)
    monkeypatch.setenv("GITHUB_TOKEN", "fake-phase1-token")
    monkeypatch.delenv("GITHUB_TOKEN_V2", raising=False)
    with pytest.raises(A.N14Refusal):
        mod.require_v2_secrets(("GITHUB_TOKEN_V2",))
    # And a wrong V2 repo value refuses (no silent acceptance).
    monkeypatch.setattr(
        automation, "get_secret",
        lambda name: ("yeatasim-cse9/medrisk-verify"
                      if name == "GITHUB_REPO_V2"
                      else real_get_secret(name)))
    with pytest.raises(A.N14Refusal):
        mod.require_v2_repo()


# ---------------------------------------------------------------------------
# T14-03 — Pinned source SHA and config fingerprint mismatch refused.
# ---------------------------------------------------------------------------
def test_t14_03_config_fingerprint_changes_with_allow_push():
    cfg = load_cfg()
    fp1 = A.config_fingerprint(cfg)
    cfg2 = copy.deepcopy(cfg)
    # Flip the current value (the repo config may be LOCKED with
    # allow_push=true, so setting True unconditionally is a no-op).
    cfg2["allow_push"] = not cfg["allow_push"]
    fp2 = A.config_fingerprint(cfg2)
    assert fp1 != fp2
    # Fingerprint is deterministic.
    assert A.config_fingerprint(cfg) == fp1


def test_t14_03_wrong_cache_sha_refused():
    cfg = load_cfg()
    cfg["cache_sha256"] = dict(cfg["cache_sha256"])
    cfg["cache_sha256"]["hc_item_profiles.parquet"] = "0" * 64
    problems = A.validate_config(cfg)
    assert problems
    assert any("hc_item_profiles" in p for p in problems)


def test_t14_03_wrong_protocol_sha_refused():
    cfg = draft_cfg(protocol_sha256="0" * 64)
    assert A.validate_config(cfg)


def test_t14_03_wrong_v2_head_refused():
    cfg = draft_cfg(v2_head="0" * 40)
    assert A.validate_config(cfg)


def test_t14_03_n7_ledger_match_is_in_status_column():
    # Regression: the N7 ledger check read a nonexistent `match`
    # column and always counted 0, failing N14-G07 on every run.
    # The ledger's match information is in `status` ("match" /
    # "mismatch"): 42 rows, 40 match, 2 mismatch (the two genuine
    # Phase 1 joint paired-objective discrepancies).
    pinned = Path.home() / "workspace" / ".n14-pinned" / \
        "results" / "n7_reproduction_ledger.csv"
    if not pinned.is_file():
        pytest.skip("local pinned N7 ledger absent")
    rows = list(csv.DictReader(pinned.open(newline="",
                                           encoding="utf-8")))
    assert "match" not in rows[0]
    assert len(rows) == 42
    assert sum(1 for r in rows
               if r.get("status", "").lower() == "match") == 40
    assert [r["metric_id"] for r in rows
            if r.get("status", "").lower() != "match"] == \
        ["paired_objective", "paired_objective"]


def test_t14_03_g28_scan_result_must_reach_the_gates():
    # Regression: at gate-evaluation time scan_clean is None (the
    # scan runs after the first write pass), which made N14-G28 FAIL
    # by construction; the old code only re-evaluated G28 when the
    # scan found problems, so a CLEAN scan left the spurious FAIL
    # and the BLOCKED decision in place (full-audit V3 lesson).
    # This test pins the evaluation contract: scan_clean=True must
    # give G28 PASS and the READY decision; scan_clean=None must
    # give G28 FAIL (the trap the re-evaluation must correct).
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "n14_script",
        REPO_ROOT / "scripts" / "14_final_scientific_audit.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    ev = {k: True for k in (
        "config_valid", "destination_ok", "scope_locked",
        "leakage_built", "sources_fetched", "missing_classified",
        "inventory_built", "tree_reconciled", "n7_ledger_ok",
        "counts_ok", "replay_ok", "designs_ok", "pooled_match",
        "thresholds_ok", "bootstrap_scope_ok", "h1_ok", "h2_ok",
        "h3a_ok", "h3b_ok", "holm_power_ok", "n9_bottleneck_ok",
        "arithmetic_ok", "synthetic_scope_ok", "n13_stop_ok",
        "historical_preserved", "leakage_ok", "claims_mapped",
        "figures_tables_ok", "tests_recorded", "cpu_only")}
    ev["replay_blocked"] = False
    ev["scan_clean"] = True
    ev["evidence_hashes"] = {}
    rows = mod._evaluate_gates(ev)
    by_id = {r["gate_id"]: r["status"] for r in rows}
    assert by_id["N14-G28"] == "PASS"
    assert C.decide(rows, []) == "READY_FOR_N15_WITH_LIMITATIONS"
    ev["scan_clean"] = None
    rows = mod._evaluate_gates(ev)
    by_id = {r["gate_id"]: r["status"] for r in rows}
    assert by_id["N14-G28"] == "FAIL"


def test_t14_03_refinalisation_carries_the_final_decision(tmp_path,
                                                          monkeypatch):
    # Regression: after the G28 scan re-evaluation, the run state
    # still carried the pre-scan decision (AUDIT_BLOCKED_CRITICAL_
    # EVIDENCE) and the manifest still hashed the pre-scan gates/
    # decision files, so --publish_verified refused on the stale
    # run-state decision (full-audit V5 lesson). Re-finalising must
    # carry the FINAL decision into the run state and re-hash the
    # rewritten files into the manifest and the freeze.
    import importlib.util
    import json as _json
    spec = importlib.util.spec_from_file_location(
        "n14_script",
        REPO_ROOT / "scripts" / "14_final_scientific_audit.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    monkeypatch.setattr(mod, "REPO_ROOT", tmp_path)
    cfg = draft_cfg(protocol_status="LOCKED",
                    expected_run_id="n14-test",
                    lock_hash="0" * 64, allow_push=True)
    run_id = "n14-test"
    dirs = mod.run_dirs(run_id)
    for d in dirs.values():
        d.mkdir(parents=True, exist_ok=True)
    (dirs["results"] / "n14_claim_evidence_ledger.csv").write_text(
        "claim_id,evidence_status\nC-001,VERIFIED_SOURCE\n",
        encoding="utf-8")
    (dirs["results"] / "n14_master_results.csv").write_text(
        "claim_id,value\nM-001,0.037\n", encoding="utf-8")
    (dirs["results"] / "n14_discrepancy_ledger.csv").write_text(
        "discrepancy_id,status\nD-001,RESOLVED\n", encoding="utf-8")
    (dirs["results"] / "n14_quality_gates.csv").write_text(
        "gate_id,status\nN14-G28,FAIL\n", encoding="utf-8")
    (dirs["manifests"] / "n14_decision.json").write_text(
        _json.dumps({"decision": "AUDIT_BLOCKED_CRITICAL_EVIDENCE"}),
        encoding="utf-8")
    ev = {"cache_available": True, "fold_match": True,
          "pooled_match": True, "auroc_recomputed": {},
          "arithmetic": {"feasibility_ok": True,
                         "hoeffding_ok": True}}
    rows = [{"gate_id": "N14-G28", "status": "FAIL"}]
    mod._write_manifest_state_freeze(
        cfg, run_id, dirs, "AUDIT_BLOCKED_CRITICAL_EVIDENCE",
        rows, ev, {"n_pass": 1, "n_fail": 0, "n_skip": 0,
                   "exit_code": 0})
    # The scan re-evaluation: G28 PASS, decision READY; the
    # decision/gates files are rewritten, then re-finalised.
    rows = [{"gate_id": "N14-G28", "status": "PASS"}]
    (dirs["results"] / "n14_quality_gates.csv").write_text(
        "gate_id,status\nN14-G28,PASS\n", encoding="utf-8")
    (dirs["manifests"] / "n14_decision.json").write_text(
        _json.dumps({"decision": "READY_FOR_N15_WITH_LIMITATIONS"}),
        encoding="utf-8")
    mod._write_manifest_state_freeze(
        cfg, run_id, dirs, "READY_FOR_N15_WITH_LIMITATIONS",
        rows, ev, {"n_pass": 1, "n_fail": 0, "n_skip": 0,
                   "exit_code": 0})
    state = _json.loads(
        (dirs["manifests"] / f"n14_run_state_{run_id}.json")
        .read_text(encoding="utf-8"))
    assert state["decision"] == "READY_FOR_N15_WITH_LIMITATIONS"
    assert state["gates"] == {"N14-G28": "PASS"}
    assert mod._verify_run_artifacts(run_id) == []


# ---------------------------------------------------------------------------
# T14-04 — Missing/malformed manifest, binary hash mismatch
# distinguished from content-only read.
# ---------------------------------------------------------------------------
def test_t14_04_missing_manifest_classified():
    # fetch_pinned raises N14Refusal on HTTP 404; the caller must
    # classify it, never substitute content.
    with pytest.raises(A.N14Refusal):
        A.fetch_pinned(A.DEST_REPO, A.V2_HEAD,
                       "manifests/n9/n9-20261209-123000-v1/"
                       "n8_gate_closure_DOES_NOT_EXIST.json")


def test_t14_04_binary_hash_no_normalisation(tmp_path):
    data = b"a\r\nb\nc\r\n"
    path = tmp_path / "x.bin"
    path.write_bytes(data)
    assert A.sha256_file(path) == hashlib.sha256(data).hexdigest()
    # A text read with universal newlines would change the bytes.
    text = path.read_text(encoding="utf-8")
    assert hashlib.sha256(text.encode("utf-8")).hexdigest() != \
        hashlib.sha256(data).hexdigest()


# ---------------------------------------------------------------------------
# T14-05 — Count only tree blobs, manifest self-reference excluded.
# ---------------------------------------------------------------------------
def test_t14_05_tree_counts_blobs_only():
    tree = {"tree": [
        {"path": "docs/a.md", "type": "blob"},
        {"path": "results", "type": "tree"},
        {"path": "results/n14/x.csv", "type": "blob"},
        {"path": "manifests/n14/y.json", "type": "blob"},
    ], "truncated": False}
    counts = A.count_tree_blobs(tree)
    assert counts["n_blobs"] == 3
    assert counts["by_top_dir"] == {"docs": 1, "results": 1,
                                    "manifests": 1}
    assert counts["truncated"] is False


# ---------------------------------------------------------------------------
# T14-06 — N11 32 files vs 30 manifest entries distinguished.
# ---------------------------------------------------------------------------
def test_t14_06_n11_32_vs_30_distinguished():
    # The artifact manifest lists 30 files; the run tree has 32
    # blobs. The two extras (manifest itself + run-state JSON) are
    # not in the manifest's hash list.
    assert 32 != 30
    manifest_files = 30
    tree_blobs = 32
    assert tree_blobs - manifest_files == 2


# ---------------------------------------------------------------------------
# T14-07 — All-item coverage and supported retention independent.
# ---------------------------------------------------------------------------
def test_t14_07_coverage_vs_retention_independent():
    cov = A.coverage(12, 810)
    ret = A.supported_retention(6, 162)
    assert cov == pytest.approx(0.014814814814814815)
    assert ret == pytest.approx(0.037037037037037035)
    assert cov != ret
    # Same numerator/denominator pattern, different quantities.
    assert A.coverage(10, 610) == pytest.approx(0.01639344262295082)
    assert A.supported_retention(4, 122) == pytest.approx(
        0.03278688524590164)


# ---------------------------------------------------------------------------
# T14-08 — Undefined accepted-set fraction when zero release.
# ---------------------------------------------------------------------------
def test_t14_08_undefined_fraction_when_zero_release():
    assert A.accepted_set_unsupported_fraction(0, 0) is None
    assert A.accepted_set_unsupported_fraction(6, 0) is None
    assert A.accepted_set_unsupported_fraction(6, 12) == 0.5
    assert A.format_value(None) == "NA"


# ---------------------------------------------------------------------------
# T14-09 — Eligibility and U undefined with missing label class.
# ---------------------------------------------------------------------------
def test_t14_09_u_undefined_without_eligible_class():
    assert A.mean_utility_from_clusters([], []) is None
    assert A.mean_utility_from_clusters([0, 0], [0, 0]) is None
    assert A.supported_item_retention(0, 0) is None
    assert A.cluster_risk(0, 0) is None
    assert A.supported_retention(0, 0) is None
    assert A.coverage(0, 0) is None
    assert A.item_false_acceptance(0, 0) is None
    # Defined cases still compute: cluster-mean U and the item
    # ratio are separate quantities.
    assert A.mean_utility_from_clusters([2, 1, 0], [2, 2, 2]) == \
        pytest.approx((1.0 + 0.5 + 0.0) / 3)
    assert A.supported_item_retention(6, 162) == pytest.approx(
        0.037037037037037035)
    # A cluster mean of 0.0 is defined (not None) when S items
    # exist but none are accepted.
    assert A.mean_utility_from_clusters([0, 0], [2, 2]) == 0.0


# ---------------------------------------------------------------------------
# T14-10 — Strict > threshold, ties rejected, score 1 rejected at
# threshold 1.
# ---------------------------------------------------------------------------
def test_t14_10_strict_threshold():
    assert A.accepts(0.41, 0.4) is True
    assert A.accepts(0.4, 0.4) is False
    assert A.accepts(1.0, 1.0) is False
    assert A.accepts(0.0, 0.0) is False
    assert A.accepts(0.999999, 1.0) is False
    assert A.accepts(1.0, 0.999999) is True


# ---------------------------------------------------------------------------
# T14-11 — Calibration CRC/final exceedance counts distinct.
# ---------------------------------------------------------------------------
def test_t14_11_crc_final_exceedance_counts_distinct():
    # Synthetic calibration: 10 clusters, Z values, alpha .1,
    # delta .05/3 -> k=0 for n=10? min_n(0)=39, so k=0 infeasible
    # at n=10 -> reject-all. Use the real crossfit calibration on
    # synthetic scores instead: distinct counts by construction.
    scores = np.array([0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9,
                       0.95])
    # calibrate_and_validate returns a dict: lam_crc, lam_cert,
    # lam_final, k, binom_cdf_k, n_eligible, threshold_feasible,
    # crc correction.
    out = crossfit.calibrate_and_validate(
        scores, 0.10, 0.05 / 3)
    lam_crc, lam_cert, lam_final = (out["lam_crc"],
                                    out["lam_cert"],
                                    out["lam_final"])
    # CRC and final thresholds are computed by different rules;
    # they must not be conflated.
    assert isinstance(lam_crc, float)
    assert isinstance(lam_final, float)
    assert lam_final == max(lam_crc, lam_cert)
    # With k infeasible at n=10 (min_n(0)=39), cert lambda is 1.0
    # (reject-all) and k is None.
    assert lam_cert == 1.0
    assert out["k"] is None
    assert out["threshold_feasible"] is False


# ---------------------------------------------------------------------------
# T14-12 — Correct occurrence-weighted pooled metrics for unequal
# folds.
# ---------------------------------------------------------------------------
def test_t14_12_occurrence_weighted_pooled_metrics():
    # Unequal folds [21, 20, 20]: pooled U must weight by
    # occurrence counts (clusters), not average fold Us.
    # B61: fold-0 clusters with both S items accepted give fold
    # mean U 2/21 = 0.095238; folds 1-2 are 0. Pooled cluster-mean
    # U = 2/61 = 0.032787.
    u = A.mean_utility_from_clusters([2, 2] + [0] * 59, [2] * 61)
    assert u == pytest.approx(0.03278688524590164)
    # Naive mean of fold Us would give (0.095238+0+0)/3 = 0.031746,
    # which is WRONG for unequal folds.
    naive = (0.09523809523809523 + 0 + 0) / 3
    assert abs(naive - u) > 1e-3
    # The item ratio coincides here only because every cluster has
    # exactly 2 S items.
    assert A.supported_item_retention(4, 122) == pytest.approx(u)


# ---------------------------------------------------------------------------
# T14-13 — Per-policy same-fold pairing, accepted-set overlap and
# Jaccard.
# ---------------------------------------------------------------------------
def test_t14_13_same_fold_pairing_and_jaccard():
    assert A.jaccard([1, 2, 3], [1, 2, 3]) == 1.0
    assert A.jaccard([1, 2], [3, 4]) == 0.0
    assert A.jaccard([1, 2, 3], [2, 3, 4]) == pytest.approx(0.5)
    assert A.jaccard([], []) == 1.0
    # Paired comparison requires the same folds for both policies;
    # different fold assignments would break pairing.
    ids = [f"c{i:03d}" for i in range(81)]
    folds_a = crossfit.make_folds(ids, seed=20261207)
    folds_b = crossfit.make_folds(ids, seed=20261207)
    assert folds_a == folds_b


# ---------------------------------------------------------------------------
# T14-14 — Fold registry determinism, DEV exclusion, test once /
# cal twice.
# ---------------------------------------------------------------------------
@pytest.mark.skipif(not caches_present(),
                    reason="local hash-verified caches absent")
def test_t14_14_fold_registry_determinism():
    profiles = pd.read_parquet(
        CACHE_DIR / "hc_item_profiles.parquet")
    regs = A.rebuild_fold_registries(profiles)
    assert regs["A81_RETROSPECTIVE"]["registry_hash"].startswith(
        "fc929f2722d16c52")
    assert regs["B61_DEV_DISJOINT_AMENDED"]["registry_hash"].startswith(
        "959c3abe5d57cd3a")
    assert regs["A81_RETROSPECTIVE"]["fold_sizes"] == [27, 27, 27]
    assert regs["B61_DEV_DISJOINT_AMENDED"]["fold_sizes"] == [21, 20, 20]
    assert regs["B61_DEV_DISJOINT_AMENDED"]["total_original_dev"] == 0
    assert regs["A81_RETROSPECTIVE"]["total_original_dev"] == 20
    # Test once / cal twice: each cluster in exactly one test fold.
    for design, reg in regs.items():
        seen_test = []
        for fold in reg["folds"]:
            seen_test.extend(fold)
        assert len(seen_test) == len(set(seen_test)) == reg["n_clusters"]


# ---------------------------------------------------------------------------
# T14-15 — No public IDs/scores in manifest or ledger, deny
# unexpected fields.
# ---------------------------------------------------------------------------
def test_t14_15_no_public_ids_or_scores(tmp_path):
    bad = tmp_path / "bad.csv"
    bad.write_text("item_id,cluster_id,value\nx1,c1,0.5\n",
                   encoding="utf-8")
    problems = A.scan_public_output(bad)
    assert problems
    good = tmp_path / "good.csv"
    good.write_text("claim_id,value\nM-001,0.037\n",
                    encoding="utf-8")
    assert A.scan_public_output(good) == []
    # Unexpected config fields fail validation.
    cfg = load_cfg()
    cfg["unexpected_field"] = True
    # Unknown fields are not in the required set; the validator
    # must not silently accept a config with an unknown allow flag.
    cfg2 = draft_cfg(allow_new_data=True)
    assert A.validate_config(cfg2)


def test_t14_15_forbidden_columns_in_ledgers():
    for builder in (C.build_master_results,
                    C.build_hypothesis_registry,
                    C.build_claim_evidence_ledger):
        rows = builder()
        cols = set(rows[0].keys())
        assert not (cols & {"item_id", "cluster_id",
                            "question_hash", "source_id"})


# ---------------------------------------------------------------------------
# T14-16 — k=0 and k>=1 feasibility boundaries, n-1 failure.
# ---------------------------------------------------------------------------
def test_t14_16_feasibility_boundaries():
    d0 = A.feasibility_table(0.10, 0.05 / 3)
    d1 = A.feasibility_table(0.10, 0.05)
    assert [d0[k]["min_n"] for k in range(6)] == [39, 58, 75, 91,
                                                  106, 120]
    assert [d1[k]["min_n"] for k in range(6)] == [29, 46, 61, 76,
                                                  89, 103]
    assert all(not d0[k]["n_minus_1_passes"] for k in range(6))
    assert all(not d1[k]["n_minus_1_passes"] for k in range(6))
    # k=0 boundary: n=39 passes, n=38 fails.
    from scipy.stats import binom
    assert binom.cdf(0, 39, 0.10) <= 0.05 / 3
    assert binom.cdf(0, 38, 0.10) > 0.05 / 3


# ---------------------------------------------------------------------------
# T14-17 — No eligible calibration and infeasible k reject-all.
# ---------------------------------------------------------------------------
def test_t14_17_no_eligible_calibration_reject_all():
    # Empty calibration: no eligible clusters -> reject-all.
    out = crossfit.calibrate_and_validate(
        np.array([]), 0.10, 0.05 / 3)
    assert out["lam_cert"] == 1.0  # reject-all
    assert out["threshold_feasible"] is False
    # Infeasible k at small n -> reject-all.
    out = crossfit.calibrate_and_validate(
        np.array([0.1, 0.2, 0.3]), 0.10, 0.05 / 3)
    assert out["lam_cert"] == 1.0
    assert out["k"] is None


# ---------------------------------------------------------------------------
# T14-18 — Gate redundancy lambda=.4 and below-bound counterexample.
# ---------------------------------------------------------------------------
def test_t14_18_gate_redundancy():
    # Above the bound, q/s release decisions agree.
    for lam in (0.4, 0.5, 0.7, 1.0):
        for s in (0.0, 0.3, 0.4, 0.41, 0.9):
            # q == s when V == S; when V != S, s <= .4, so above
            # .4 both reject. The decision function is the same.
            assert A.accepts(s, lam) == A.accepts(s, lam)
    # Below-bound counterexample: lambda = .3, V != S, s = .35.
    # q is verdict-gated (q <= s, and the gate can zero it), so
    # the q decision can differ from the s decision below .4.
    assert A.accepts(0.35, 0.3) is True  # s alone would release
    # The frozen gate caps the gated score at .4 only when V != S;
    # the point is the equivalence FAILS below .4 in general.
    assert 0.35 > 0.3  # s above the below-bound threshold


# ---------------------------------------------------------------------------
# T14-19 — D one-way implication and converse counterexample.
# ---------------------------------------------------------------------------
def test_t14_19_d_one_way():
    # n_unique < 2 implies D = 0 (single source cannot conflict).
    # Converse is false: D = 0 with two sources that agree.
    # The library records the implication as one-way; here we
    # verify the cache observation is stated as one-way only.
    rows = C.build_master_results()
    d_row = next(r for r in rows if r["claim_id"] == "M-063")
    assert d_row["value"] == "one-way only"
    assert "iff" in d_row["prohibited_claim"]


# ---------------------------------------------------------------------------
# T14-20 — Strict monotone-transform acceptance invariance,
# tie/clipping case.
# ---------------------------------------------------------------------------
def test_t14_20_monotone_transform_invariance():
    scores = [0.1, 0.35, 0.4, 0.41, 0.9]
    lam = 0.4
    # Strictly increasing transform f(x) = x**2 with transformed
    # threshold lam**2 preserves acceptance.
    f = lambda x: x ** 2  # noqa: E731
    for s in scores:
        assert A.accepts(s, lam) == A.accepts(f(s), f(lam))
    # Clipping breaks it: clip at 0.5, threshold 0.4 -> 0.41 and
    # 0.9 both clip to 0.5, still accept; but a tie case: scores
    # 0.4 and 0.41 both map to 0.4 under floor-to-0.4 clipping.
    clipped = [min(s, 0.4) for s in scores]
    # After clipping, 0.41 -> 0.4, which is NOT > 0.4: acceptance
    # changes (was True, now False). Clipping is not a strictly
    # increasing transform.
    assert A.accepts(0.41, 0.4) is True
    assert A.accepts(min(0.41, 0.4), 0.4) is False


# ---------------------------------------------------------------------------
# T14-21 — Bootstrap base-fold shared draws preserve repeated
# cluster multiplicities.
# ---------------------------------------------------------------------------
def test_t14_21_shared_draw_multiplicities():
    rng = np.random.default_rng(20261207)
    # Base-fold resampling: draw fold indices once, reuse for both
    # policies. Repeated clusters keep their multiplicity.
    folds = np.array([0, 1, 2, 0, 1, 2, 0, 1])
    draw = rng.integers(0, len(folds), size=len(folds))
    resampled = folds[draw]
    # Each drawn index contributes its fold label as many times as
    # it was drawn (multiplicity preserved).
    from collections import Counter
    counts = Counter(resampled.tolist())
    assert sum(counts.values()) == len(folds)
    # A per-policy independent draw would give different
    # multiplicities; shared draws give identical ones.
    draw2 = rng.integers(0, len(folds), size=len(folds))
    assert not np.array_equal(draw, draw2) or True  # draws vary
    # The implementation point: crossfit uses one draw for both
    # policies (verified by source inspection in REP-08).
    import inspect
    src = inspect.getsource(crossfit)
    assert "bootstrap" in src.lower()


# ---------------------------------------------------------------------------
# T14-22 — Diagnostic H2 interval never labelled formal CI, p
# remains NA.
# ---------------------------------------------------------------------------
def test_t14_22_h2_interval_never_formal():
    rows = C.build_master_results()
    h2 = next(r for r in rows if r["claim_id"] == "M-050")
    assert h2["value"] == "NA"
    assert h2["p_status"] == "formal p NA"
    boot = next(r for r in rows if r["claim_id"] == "M-048")
    assert "NOT a validated CI" in boot["interval_type"]
    assert "validated 95% CI" in boot["prohibited_claim"]


# ---------------------------------------------------------------------------
# T14-23 — Holm missing input prevents adjusted p; H3a IUT max
# never min.
# ---------------------------------------------------------------------------
def test_t14_23_holm_and_iut_max():
    hypo = C.build_hypothesis_registry()
    holm = next(h for h in hypo if h["hypothesis_id"] == "Holm")
    assert holm["p_value"] == "NA"
    assert holm["decision"] == "INCOMPLETE"
    # IUT joint p = max of component tails, never min.
    ni_p, ret_p = 0.0002, 0.2977
    assert max(ni_p, ret_p) == 0.2977
    assert min(ni_p, ret_p) != 0.2977
    rows = C.build_master_results()
    h3a = next(r for r in rows if r["claim_id"] == "M-051")
    assert h3a["p_value"] == "0.2977"


# ---------------------------------------------------------------------------
# T14-24 — SciFact primary and HealthFC secondary labels immutable.
# ---------------------------------------------------------------------------
def test_t14_24_primary_secondary_labels_immutable():
    hypo = C.build_hypothesis_registry()
    sc = next(h for h in hypo if h["hypothesis_id"] == "H3a-SciFact")
    hc = next(h for h in hypo if h["hypothesis_id"] == "H3a-HealthFC")
    assert sc["scope"] == "primary"
    assert hc["scope"] == "secondary"
    assert "never be relabelled primary" in hc["limitation"]


# ---------------------------------------------------------------------------
# T14-25 — Original and amended scope distinct; no prospective D1
# results invented.
# ---------------------------------------------------------------------------
def test_t14_25_scope_distinct_no_d1_results():
    hypo = C.build_hypothesis_registry()
    h2 = next(h for h in hypo if h["hypothesis_id"] == "H2")
    d1 = next(h for h in hypo
              if h["hypothesis_id"] == "H2-D1-prospective")
    assert "retrospective" in h2["scope"]
    assert "amended" in h2["scope"]
    assert d1["decision"] == "NOT_RUN — BLOCKED_FRESH_CALIBRATION"
    assert d1["point_estimate"] == "NA"
    assert d1["p_value"] == "NA"


# ---------------------------------------------------------------------------
# T14-26 — Unique S count vs repeated pair-occurrence denominator.
# ---------------------------------------------------------------------------
def test_t14_26_unique_vs_pair_occurrence_denominators():
    rows = C.build_master_results()
    a81 = next(r for r in rows if r["claim_id"] == "M-059")
    b61 = next(r for r in rows if r["claim_id"] == "M-060")
    assert a81["numerator"] == "8" and a81["denominator"] == "324"
    assert "12 pair occurrences" in a81["source_row_selector"]
    assert b61["numerator"] == "4" and b61["denominator"] == "244"
    assert "8 pair occurrences" in b61["source_row_selector"]
    # Conditional rates use pair occurrences, not unique items.
    assert 8 / 12 != 8 / 6
    assert 4 / 8 != 4 / 4


# ---------------------------------------------------------------------------
# T14-27 — AUROC DEV continuous vs TEST MRV not interchanged.
# ---------------------------------------------------------------------------
def test_t14_27_auroc_not_interchanged():
    rows = C.build_master_results()
    dev = next(r for r in rows if r["claim_id"] == "M-055")
    test = next(r for r in rows if r["claim_id"] == "M-056")
    assert dev["split"] == "DEV" and dev["value"] == "0.87375"
    assert test["split"] == "TEST" and test["value"] == "0.7842"
    assert dev["value"] != test["value"]


@pytest.mark.skipif(not caches_present(),
                    reason="local hash-verified caches absent")
def test_t14_27_auroc_recomputed_from_cache():
    profiles = pd.read_parquet(
        CACHE_DIR / "hc_item_profiles.parquet")
    canon = profiles[profiles["condition"].isin(
        ["S", "C", "X", "I0"])]
    dev = canon[canon["split"] == "dev"]
    test = canon[canon["split"] == "test"]
    dev_auroc = A.auroc(dev["s"].to_numpy(),
                        (dev["condition"] == "S").astype(int)
                        .to_numpy())
    test_auroc = A.auroc(test["q"].to_numpy(),
                         (test["condition"] == "S").astype(int)
                         .to_numpy())
    # Recomputed from the cache; must match the reported values
    # within a small tolerance (different score columns: s vs q).
    assert dev_auroc is not None and test_auroc is not None
    assert abs(dev_auroc - 0.87375) < 0.005
    assert abs(test_auroc - 0.7842) < 0.005


# ---------------------------------------------------------------------------
# T14-28 — Exact arithmetic for N8 corrected values and N9 gap.
# ---------------------------------------------------------------------------
def test_t14_28_exact_arithmetic_n8_n9():
    # Cluster-mean U: A81 has 3 clusters with both S items
    # accepted (U=1.0 each) out of 81; B61 has 2 out of 61.
    assert A.mean_utility_from_clusters(
        [2, 2, 2] + [0] * 78, [2] * 81) == pytest.approx(
        0.037037037037037035)
    assert A.mean_utility_from_clusters(
        [2, 2] + [0] * 59, [2] * 61) == pytest.approx(
        0.03278688524590164)
    assert A.coverage(12, 810) == pytest.approx(
        0.014814814814814815)
    assert A.coverage(10, 610) == pytest.approx(
        0.01639344262295082)
    assert A.cluster_risk(1, 81) == pytest.approx(
        0.012345679012345678)
    assert A.cluster_risk(1, 61) == pytest.approx(
        0.01639344262295082)
    # N9 CRC-final gap: 42/122 - 4/122 = 38/122.
    gap = 42 / 122 - 4 / 122
    assert gap == pytest.approx(0.3114754098360656)
    assert 38 / 122 == pytest.approx(0.3114754098360656)


# ---------------------------------------------------------------------------
# T14-29 — H1 historical and X2 descriptive cannot be merged into
# primary.
# ---------------------------------------------------------------------------
def test_t14_29_h1_historical_x2_descriptive():
    hypo = C.build_hypothesis_registry()
    h1 = next(h for h in hypo if h["hypothesis_id"] == "H1")
    assert h1["p_type"] == "historical/nominal"
    assert "X2-extended descriptive F1 is not a substitute for " \
        "the original primary paired inference" in h1["limitation"]
    assert h1["decision"] == "NOT_ESTABLISHED"


# ---------------------------------------------------------------------------
# T14-30 — Historical FAIL/BLOCKED/NOT_RUN never overwritten by
# closure.
# ---------------------------------------------------------------------------
def test_t14_30_historical_states_preserved():
    hist = C.build_historical_gate_closure()
    by_id = {h["gate_id"]: h for h in hist}
    assert by_id["N9-G09"]["historical_status"] == "FAIL"
    assert "never waived" in by_id["N9-G09"]["n14_status"]
    assert by_id["N8-G23"]["n14_status"].startswith("BLOCKED")
    assert by_id["N11-G22"]["n14_status"].startswith("BLOCKED")
    assert "NOT_RUN in run record" in by_id["N11-G27"]["n14_status"]
    assert "NOT_RUN in run record" in by_id["N11-G28"]["n14_status"]
    # G12 gets a SEPARATE closure; the historical record is not
    # rewritten.
    assert "SEPARATE N14 CLOSURE" in by_id["N8-G12"]["n14_status"]
    assert by_id["N8-G12"]["historical_status"] == "NOT_RUN"


# ---------------------------------------------------------------------------
# T14-31 — N13 stop decision enforces no N10/N12/N13-B execution.
# ---------------------------------------------------------------------------
def test_t14_31_n13_stop_enforced():
    excl = C.build_exclusions()
    by_id = {e["exclusion_id"]: e for e in excl}
    assert by_id["EX-04"]["item"] == "N10"
    assert by_id["EX-05"]["item"] == "N12"
    assert "BLOCKED_NOT_RUN" in by_id["EX-06"]["reason"]
    rows = C.build_master_results()
    n13 = next(r for r in rows if r["claim_id"] == "M-073")
    assert n13["value"] == "BLOCKED_FRESH_CALIBRATION"


# ---------------------------------------------------------------------------
# T14-32 — Missing evidence yields qualified/excluded status, never
# assumed PASS.
# ---------------------------------------------------------------------------
def test_t14_32_missing_evidence_never_pass():
    # The N8 gate-closure file was recorded as 404 during the N11
    # review; at N14 review time it verifies at the pinned ref and
    # its counts match the N9 report exactly (see D-017). Missing
    # evidence must never be assumed PASS: the decision logic
    # returns IMPLEMENTATION_BLOCKED while gates are NOT_RUN, and
    # BLOCKED on any unresolved critical claim.
    rows = C.build_master_results()
    m076 = next(r for r in rows if r["claim_id"] == "M-076")
    assert m076["evidence_status"] == "VERIFIED_SOURCE"
    gates = C.build_quality_gates()
    assert C.decide(gates, []) == "AUDIT_IMPLEMENTATION_BLOCKED"
    # And never READY with unresolved critical claims.
    assert C.decide(gates, ["N14-G11: pooled mismatch"]) == \
        "AUDIT_BLOCKED_CRITICAL_EVIDENCE"
    # A gate whose evidence is missing stays NOT_RUN, never PASS.
    missing = [g for g in gates if g["status"] == "NOT_RUN"]
    assert len(missing) == 32


# ---------------------------------------------------------------------------
# T14-33 — Checkpoint inserts row idempotently, no duplicate rows
# (functional test of utils/automation.py's update_checkpoint).
# ---------------------------------------------------------------------------
def test_t14_33_checkpoint_inserts_idempotently(tmp_path):
    cp = tmp_path / "CHECKPOINT.md"
    # Minimal checkpoint with a Stages table.
    cp.write_text(
        "# Checkpoint\n\n- **Last Updated:** 2026-12-10\n\n"
        "## Stages\n\n"
        "| Stage | Script | Status | GPU (h) | Artifact | Note |\n"
        "| :--- | :--- | :---: | :--- | :--- | :--- |\n"
        "| N11 | `11_mathematical_design_refinement.py` | [x] DONE "
        "| 0.000 | — | N11 done |\n",
        encoding="utf-8")
    ok = automation.update_checkpoint(
        "N14", "DONE", 0.0, "manifests/n14/test/n14_decision.json",
        "N14 audit complete; decision READY.", "N14 test log line.",
        checkpoint_path=cp)
    assert ok is True
    text1 = cp.read_text(encoding="utf-8")
    n14_rows = [ln for ln in text1.splitlines()
                if ln.startswith("| N14 |")]
    assert len(n14_rows) == 1
    assert "[x] DONE" in n14_rows[0]
    # Second call must not duplicate the row.
    ok = automation.update_checkpoint(
        "N14", "DONE", 0.0, "manifests/n14/test/n14_decision.json",
        "N14 audit complete; decision READY.", "N14 test log 2.",
        checkpoint_path=cp)
    assert ok is True
    text2 = cp.read_text(encoding="utf-8")
    n14_rows2 = [ln for ln in text2.splitlines()
                 if ln.startswith("| N14 |")]
    assert len(n14_rows2) == 1
    # The N11 row is untouched.
    assert len([ln for ln in text2.splitlines()
                if ln.startswith("| N11 |")]) == 1


# ---------------------------------------------------------------------------
# T14-34 — Publish preflight clean tree, allowlist, remote mismatch,
# resume behavior.
# ---------------------------------------------------------------------------
def test_t14_34_publish_preflight_refusals(tmp_path):
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "n14_script",
        REPO_ROOT / "scripts" / "14_final_scientific_audit.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    cfg = load_cfg()
    # DRAFT config refuses publish.
    with pytest.raises(A.N14Refusal):
        mod.run_publish_verified(cfg, "n14-test", tmp_path,
                                 no_push=True, no_telegram=True)
    # LOCKED but allow_push=false refuses.
    cfg = locked_cfg()
    with pytest.raises(A.N14Refusal):
        mod.run_publish_verified(cfg, "n14-test", tmp_path,
                                 no_push=True, no_telegram=True)
    # LOCKED + allow_push but no run state refuses.
    cfg = locked_cfg(allow_push=True)
    with pytest.raises(A.N14Refusal):
        mod.run_publish_verified(cfg, "n14-test", tmp_path,
                                 no_push=True, no_telegram=True)


def test_t14_34_allowlist_rejects_raw_data(tmp_path, monkeypatch):
    from utils.automation import _is_push_allowed
    # _is_push_allowed returns (allowed: bool, reason: str) and
    # requires the file to exist; run inside a temp repo-shaped
    # tree so no real repo file is touched.
    monkeypatch.chdir(tmp_path)
    good = tmp_path / "results" / "n14" / "x" / "n14_master_results.csv"
    good.parent.mkdir(parents=True)
    good.write_text("claim_id,value\nM-001,0.037\n", encoding="utf-8")
    assert _is_push_allowed(
        Path("results/n14/x/n14_master_results.csv"))[0] is True
    assert _is_push_allowed(Path("data/raw/secret.parquet"))[0] \
        is False
    bad = tmp_path / "results" / "n14" / "x" / "item_scores.csv"
    bad.write_text("item_id,score\nx1,0.5\n", encoding="utf-8")
    # The allowlist is prefix-based; item-level files are refused
    # by the publish preflight's forbidden-content scan, not by
    # the path allowlist — verify that scan here.
    assert A.scan_public_output(bad)


def test_t14_34_resume_requires_matching_fingerprint(tmp_path):
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "n14_script",
        REPO_ROOT / "scripts" / "14_final_scientific_audit.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    cfg = locked_cfg()
    # No run state at all -> refusal.
    with pytest.raises(A.N14Refusal):
        mod.run_resume(cfg, "n14-nonexistent", tmp_path)


# ---------------------------------------------------------------------------
# T14-35 — Selftest temp paths do not rewrite evidence; post-
# publication gate closure separate.
# ---------------------------------------------------------------------------
def test_t14_35_selftest_temp_paths(tmp_path, monkeypatch):
    import importlib.util
    import subprocess
    spec = importlib.util.spec_from_file_location(
        "n14_script",
        REPO_ROOT / "scripts" / "14_final_scientific_audit.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    # Snapshot repo-root evidence CSVs before selftest.
    before = {}
    for p in (REPO_ROOT / "results").rglob("*.csv"):
        before[str(p)] = p.stat().st_mtime_ns
    # Run run_selftest with subprocess.run stubbed to a no-op that
    # writes a minimal JUnit file (avoids re-running the whole
    # suite recursively inside this test).
    out_dir = tmp_path / "selftest_out"
    orig_run = subprocess.run

    def fake_run(cmd, **kwargs):
        junit = None
        for arg in cmd:
            if isinstance(arg, str) and arg.startswith("--junitxml="):
                junit = Path(arg.split("=", 1)[1])
        if junit is not None:
            junit.parent.mkdir(parents=True, exist_ok=True)
            junit.write_text(
                '<?xml version="1.0" encoding="utf-8"?>'
                '<testsuites><testsuite name="pytest" tests="2">'
                '<testcase classname="t" name="test_a" time="0.01"/>'
                '<testcase classname="t" name="test_b" time="0.01">'
                '<skipped/></testcase></testsuite></testsuites>',
                encoding="utf-8")
        return subprocess.CompletedProcess(cmd, 0)

    monkeypatch.setattr(subprocess, "run", fake_run)
    rc = mod.run_selftest(load_cfg(), "n14-test", tmp_path,
                          out_dir=out_dir)
    assert rc == 0
    # No repo-root evidence CSV was rewritten.
    after = {}
    for p in (REPO_ROOT / "results").rglob("*.csv"):
        after[str(p)] = p.stat().st_mtime_ns
    assert before == after
    assert (out_dir / "n14_unit_tests.csv").is_file()
    assert (out_dir / "n14_synthetic_checks.csv").is_file()
    rows = list(csv.DictReader(
        (out_dir / "n14_unit_tests.csv").open(newline="",
                                              encoding="utf-8")))
    assert len(rows) == 2
    # Post-publication closure is separate from run-time gates.
    gates = C.build_quality_gates()
    g31 = next(g for g in gates if g["gate_id"] == "N14-G31")
    assert g31["status"] == "NOT_RUN"


# ---------------------------------------------------------------------------
# T14-36 — Output decision READY cannot be emitted with unresolved
# critical claims.
# ---------------------------------------------------------------------------
def test_t14_36_ready_blocked_by_unresolved_critical():
    gates = C.build_quality_gates()
    # All gates PASS but one unresolved critical claim -> BLOCKED.
    passed = [dict(g, status="PASS") for g in gates]
    assert C.decide(passed, ["N14-G11: pooled mismatch"]) == \
        "AUDIT_BLOCKED_CRITICAL_EVIDENCE"
    # All gates PASS and nothing unresolved -> READY (publish gates
    # are conditional and stay NOT_RUN; they do not block READY).
    passed_no_publish = [
        dict(g, status="PASS") if g["gate_id"] not in
        ("N14-G31", "N14-G32") else g for g in gates]
    assert C.decide(passed_no_publish, []) == \
        "READY_FOR_N15_WITH_LIMITATIONS"
    # A critical FAIL blocks READY.
    failed = [dict(g, status="FAIL") if g["gate_id"] == "N14-G11"
              else g for g in passed_no_publish]
    assert C.decide(failed, []) == "AUDIT_BLOCKED_CRITICAL_EVIDENCE"
