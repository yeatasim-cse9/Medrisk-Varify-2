"""N9 workflow tests (protocol §15): T9-01–T9-08, T9-31–T9-35.

T9-01 wrong repo rejected; T9-02 missing V2 secret fails with no
fallback; T9-03 input SHA mismatch stops; T9-04 incomplete joins
stop; T9-05 missing score / invalid domain rejected; T9-06 exact
canonical counts + diagnostic exclusion; T9-07 deterministic fold
hashes match N8; T9-08 B61 excludes DEV. T9-31 candidate blocked
unless separately locked; T9-32 formal H2 p NA, no invalid Holm;
T9-33 NOT_RUN hard gate prevents full scientific PASS; T9-34
checkpoint insert/update/readback, no duplicate row, idempotence;
T9-35 synthetic integrated execution incl. figures/push allowlist.

Real-data tests skip when the local Phase 1 caches are absent
(the suite must not download anything). All tests are fast on
Kaggle; none touches the network, GitHub, or Telegram.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from tests import n9_helpers as h  # noqa: E402
from utils import automation  # noqa: E402
from utils import crossfit as xf  # noqa: E402
from utils import n9_reporting as n9rep  # noqa: E402
from utils import policy_refinement as pref  # noqa: E402
from utils import risk_diagnostics as rd  # noqa: E402

CONFIG_PATH = REPO_ROOT / "configs" / "n9_config.json"


def load_n9_script():
    """Load scripts/09_root_cause_and_refinement.py as a module
    (same pattern as the N8 script loader)."""
    path = REPO_ROOT / "scripts" / "09_root_cause_and_refinement.py"
    spec = importlib.util.spec_from_file_location("n9_script", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def n9script():
    return load_n9_script()


@pytest.fixture(scope="module")
def draft_cfg(n9script):
    return n9script.load_config(CONFIG_PATH)


def _real_frames():
    """Load the three local caches read-only (skip if absent)."""
    import pandas as pd

    cache_dir = h.LOCAL_CACHE_DIR
    names = ("hc_item_profiles.parquet", "e1_mei_scores.parquet",
             "hc_window_scores.parquet")
    if not all((cache_dir / n).is_file() for n in names):
        pytest.skip(f"local Phase 1 caches absent ({cache_dir})")
    frames = {}
    for n in names:
        df = pd.read_parquet(cache_dir / n)
        df["split"] = df["split"].astype(str).str.lower()
        frames[n] = df
    return frames


# --- T9-01: wrong repo rejected --------------------------------------------
def test_t9_01_wrong_repo_rejected(n9script, monkeypatch):
    monkeypatch.setattr(
        n9script.automation, "get_secret",
        lambda name: ("yeatasim-cse9/medrisk-verify"
                      if name == "GITHUB_REPO_V2" else None))
    with pytest.raises(n9script.N9Refusal, match="expected"):
        n9script.require_v2_repo()
    # The correct V2 repo passes.
    monkeypatch.setattr(
        n9script.automation, "get_secret",
        lambda name: ("yeatasim-cse9/Medrisk-Varify-2"
                      if name == "GITHUB_REPO_V2" else None))
    n9script.require_v2_repo()
    # No repo secret at all also passes (Kaggle attaches it).
    monkeypatch.setattr(n9script.automation, "get_secret",
                        lambda name: None)
    n9script.require_v2_repo()


# --- T9-02: missing V2 secret fails, no Phase 1 fallback -------------------
def test_t9_02_missing_v2_secret_no_fallback(n9script, monkeypatch):
    monkeypatch.setattr(n9script.automation, "get_secret",
                        lambda name: None)
    with pytest.raises(n9script.N9Refusal) as exc:
        n9script.require_v2_secrets(n9script.V2_SECRETS)
    assert "no Phase 1 fallback" in str(exc.value)
    # A Phase 1 secret must never satisfy the V2 gate.
    monkeypatch.setattr(
        n9script.automation, "get_secret",
        lambda name: ("x" if name == "GITHUB_TOKEN" else None))
    with pytest.raises(n9script.N9Refusal):
        n9script.require_v2_secrets(n9script.V2_SECRETS)


# --- T9-03: input SHA mismatch stops ---------------------------------------
def test_t9_03_input_sha_mismatch_stops(n9script):
    expected = n9script.EXPECTED_CACHE_HASHES[
        "hc_item_profiles.parquet"]
    n9script._verify_cache_hash("hc_item_profiles.parquet",
                                expected)
    with pytest.raises(n9script.N9Refusal, match="SHA-256 mismatch"):
        n9script._verify_cache_hash("hc_item_profiles.parquet",
                                    "0" * 64)
    # Same size does not imply same score version: a different
    # hash of the right length is still refused.
    with pytest.raises(n9script.N9Refusal):
        n9script._verify_cache_hash("e1_mei_scores.parquet",
                                    "f" * 64)


# --- T9-04: incomplete joins stop ------------------------------------------
def test_t9_04_incomplete_joins_stop(n9script):
    frames = _real_frames()
    # Positive path: the real caches join cleanly.
    out = n9script._join_and_validate(
        frames["hc_item_profiles.parquet"],
        frames["e1_mei_scores.parquet"],
        frames["hc_window_scores.parquet"])
    assert out["join_ok"] is True
    assert out["n_join_overlap"] == 1106
    # One dropped e1 row breaks the join (left_only = 1).
    e1_short = frames["e1_mei_scores.parquet"].iloc[:-1].copy()
    with pytest.raises(n9script.N9Refusal, match="join validation"):
        n9script._join_and_validate(
            frames["hc_item_profiles.parquet"], e1_short,
            frames["hc_window_scores.parquet"])
    # One dropped profile row breaks it the other way.
    prof_short = frames["hc_item_profiles.parquet"].iloc[:-1].copy()
    with pytest.raises(n9script.N9Refusal):
        n9script._join_and_validate(
            prof_short, frames["e1_mei_scores.parquet"],
            frames["hc_window_scores.parquet"])


# --- T9-05: missing score / invalid domain rejected ------------------------
def test_t9_05_missing_score_invalid_domain_rejected():
    prof = h.load_n9_profiles()
    # Missing required score column.
    with pytest.raises(xf.CrossfitError):
        rd.build_n9_clusters(prof.drop(columns=["s"]))
    # Out-of-range frozen score.
    bad = prof.copy()
    bad.loc[bad.index[0], "q"] = 1.5
    with pytest.raises(xf.CrossfitError):
        rd.build_n9_clusters(bad)
    # Non-finite score.
    bad2 = prof.copy()
    bad2.loc[bad2.index[0], "q_simple"] = float("nan")
    with pytest.raises(xf.CrossfitError):
        rd.build_n9_clusters(bad2)
    # Unknown policy is never defaulted to zeros.
    clusters = h.load_n9_clusters()
    cl = next(iter(clusters.values()))
    with pytest.raises(ValueError, match="unknown N9 policy"):
        rd.policy_scores(cl, "not_a_policy")


# --- T9-06: exact canonical counts + diagnostic exclusion ------------------
def test_t9_06_canonical_counts_and_diagnostic_exclusion():
    prof = h.load_n9_profiles()
    assert len(prof) == 1106
    canon = prof[prof["condition"].isin(
        xf.CANONICAL_CONDITIONS)]
    assert len(canon) == 810
    assert sorted(canon["condition"].value_counts().to_dict()
                   .items()) == [("C", 162), ("I0", 162),
                                 ("S", 162), ("X", 324)]
    # Diagnostic rows: X2 = 134, DUP = 162 (both polarities).
    assert (prof["condition"] == "X2").sum() == 134
    assert prof["condition"].isin(
        ("DUP_NEG", "DUP_POS")).sum() == 162
    clusters = h.load_n9_clusters()
    assert len(clusters) == 81
    assert sum(c["n_items"] for c in clusters.values()) == 810
    for cl in clusters.values():
        assert set(cl["condition"]) <= {"S", "C", "X", "I0"}
        assert cl["n_s"] == 2 and cl["n_nons"] == 8


# --- T9-07: deterministic fold hashes match N8 -----------------------------
def test_t9_07_fold_hashes_match_n8(n9script):
    clusters = h.load_n9_clusters()
    for design_id, expected in (
            n9script.N8_EXPECTED_FOLD_HASHES.items()):
        reg = xf.build_fold_registry(clusters, design_id,
                                     n9script.load_config(
                                         CONFIG_PATH)["seed"])
        assert reg["registry_hash"] == expected, design_id
        # Deterministic: rebuilding gives the same hash.
        reg2 = xf.build_fold_registry(clusters, design_id, 20261207)
        assert reg2["registry_hash"] == expected
    # A81 folds are [27, 27, 27]; B61 folds are [21, 20, 20].
    reg_a = xf.build_fold_registry(
        clusters, "A81_RETROSPECTIVE", 20261207)
    reg_b = xf.build_fold_registry(
        clusters, "B61_DEV_DISJOINT_AMENDED", 20261207)
    assert reg_a["fold_sizes"] == [27, 27, 27]
    assert reg_b["fold_sizes"] == [21, 20, 20]


# --- T9-08: B61 excludes DEV; roles disjoint --------------------------------
def test_t9_08_b61_excludes_dev_and_roles_disjoint():
    clusters = h.load_n9_clusters()
    reg_b = xf.build_fold_registry(
        clusters, "B61_DEV_DISJOINT_AMENDED", 20261207)
    b61_ids = [c for fold in reg_b["folds"] for c in fold]
    assert len(b61_ids) == 61
    assert all(clusters[c]["original_split"] in ("cal", "test")
               for c in b61_ids)
    assert not any(clusters[c]["original_split"] == "dev"
                   for c in b61_ids)
    # DEV clusters are exactly the 20 not in B61.
    dev_ids = {c for c, cl in clusters.items()
               if cl["original_split"] == "dev"}
    assert len(dev_ids) == 20
    assert set(b61_ids).isdisjoint(dev_ids)
    # Folds partition the design: no cluster in two folds.
    seen = set()
    for fold in reg_b["folds"]:
        assert not seen.intersection(fold)
        seen.update(fold)
    reg_a = xf.build_fold_registry(
        clusters, "A81_RETROSPECTIVE", 20261207)
    a81_ids = [c for fold in reg_a["folds"] for c in fold]
    assert len(a81_ids) == 81 and len(set(a81_ids)) == 81


# --- T9-31: candidate blocked unless separately locked ---------------------
def test_t9_31_candidate_blocked_unless_locked(n9script, draft_cfg,
                                               tmp_path):
    allowed, reason = pref.candidate_allowed(draft_cfg)
    assert allowed is False
    assert "amendment" in reason
    # A LOCKED config without the amendment lock is still blocked.
    locked = dict(draft_cfg)
    locked["protocol_status"] = "LOCKED"
    locked["licence_status"] = "GRANTED"
    locked["licence_evidence_ref"] = "DATA_LICENSING.md"
    allowed2, _ = pref.candidate_allowed(locked)
    assert allowed2 is False
    # The CLI refuses --candidate while DRAFT (exit 2).
    rc = n9script.main([
        "--candidate", "--amendment", str(tmp_path / "amend.json"),
        "--config", str(CONFIG_PATH),
        "--run_id", "n9-test-t931", "--work_dir", str(tmp_path)])
    assert rc == 2
    # candidate_allowed is True only with both lock fields.
    unlocked = dict(locked)
    unlocked["allow_candidate"] = True
    unlocked["candidate_amendment_sha"] = "a" * 64
    allowed3, _ = pref.candidate_allowed(unlocked)
    assert allowed3 is True


# --- T9-32: formal H2 p NA, no invalid Holm --------------------------------
def test_t9_32_h2_na_no_invalid_holm(n9script):
    status = n9script.n9_holm_status()
    assert status["status"] == "PENDING_N8"
    assert status["adjusted_p"] is None
    assert status["eligible_for_joint_adjustment"] is False
    assert status["components"]["H1"]["status"] == "MISSING"
    assert status["components"]["H1"]["p_value"] is None
    assert status["components"]["H2"]["status"] == "MISSING"
    assert status["components"]["H2"]["p_value"] is None
    # H3a is a nominal input only, never a calibrated null p.
    assert status["components"]["H3a"]["status"] == "VALID_NOMINAL"
    assert status["components"]["H3a"]["p_value"] == 0.2977
    assert status["explanation"] == \
        "PRIMARY_HOLM_PENDING_VALID_INPUTS"
    # The draft config itself carries no formal H2 p-value.
    cfg = n9script.load_config(CONFIG_PATH)
    assert cfg["h2_formal_p"] is None
    assert cfg["allow_holm_final"] is False


# --- T9-33: NOT_RUN hard gate prevents full scientific PASS -----------------
def test_t9_33_not_run_blocks_scientific_pass():
    # No evidence at all: nothing passes, critical incomplete.
    records = n9rep.evaluate_gates({})
    summary = n9rep.gates_summary(records)
    assert summary["n_pass"] == 0
    assert summary["n_not_run"] == 29
    assert summary["critical_complete"] is False
    assert len(summary["critical_gates_without_pass"]) == len(
        n9rep.CRITICAL_GATES)
    # One critical gate passing does not close the run.
    records = n9rep.evaluate_gates(
        {"N9-G01": ("PASS", "V2-only secrets", "")})
    summary = n9rep.gates_summary(records)
    assert summary["critical_complete"] is False
    assert "N9-G07" in summary["critical_gates_without_pass"]
    # A hard gate FAIL is recorded and blocks completion.
    records = n9rep.evaluate_gates(
        {"N9-G07": ("FAIL", "coverage mismatch", "")})
    assert records[6]["status"] == "FAIL"
    assert "HARD GATE" in records[6]["detail"]
    summary = n9rep.gates_summary(records)
    assert summary["hard_gates_clear"] is False
    # All-PASS evidence closes the run (positive result is not
    # required; PASS describes validated procedure/evidence).
    full = {g: ("PASS", "verified", "")
            for g, _c, _h in n9rep.N9_GATES}
    records = n9rep.evaluate_gates(full)
    summary = n9rep.gates_summary(records)
    assert summary["critical_complete"] is True
    assert summary["hard_gates_clear"] is True
    assert summary["n_pass"] == 29


# --- T9-34: checkpoint insert/update/readback, no duplicate, idempotent ----
def test_t9_34_checkpoint_insert_update_no_duplicate(tmp_path):
    ckpt = tmp_path / "CHECKPOINT.md"
    # Insert: no file yet -> created from template, N9 row added.
    assert automation.update_checkpoint(
        "N9", "PENDING", 0.0, artifact="configs/n9_config.json",
        metric_summary="N9 prep only, DRAFT",
        log_line="N9 prep", checkpoint_path=ckpt) is True
    text = ckpt.read_text(encoding="utf-8")
    rows = [ln for ln in text.splitlines()
            if ln.startswith("| N9 |")]
    assert len(rows) == 1
    assert "PENDING" in rows[0]
    assert "09_root_cause_and_refinement.py" in rows[0]
    # Idempotence: inserting PENDING again does not duplicate.
    assert automation.update_checkpoint(
        "N9", "PENDING", 0.0, artifact="configs/n9_config.json",
        metric_summary="N9 prep only, DRAFT",
        log_line="N9 prep", checkpoint_path=ckpt) is True
    text = ckpt.read_text(encoding="utf-8")
    assert len([ln for ln in text.splitlines()
                if ln.startswith("| N9 |")]) == 1
    # Update: the same row is updated in place, still one row.
    assert automation.update_checkpoint(
        "N9", "DONE", 0.0, artifact="results/n9/test/",
        metric_summary="29/29 gates PASS; decision STOP_AND_REPORT",
        log_line="N9 test complete",
        checkpoint_path=ckpt) is True
    text = ckpt.read_text(encoding="utf-8")
    rows = [ln for ln in text.splitlines()
            if ln.startswith("| N9 |")]
    assert len(rows) == 1
    assert "DONE" in rows[0]
    assert "results/n9/test/" in rows[0]
    # Readback: the row survives a fresh read.
    again = ckpt.read_text(encoding="utf-8")
    assert "| N9 |" in again and "DONE" in again


# --- T9-35: synthetic integrated execution incl. figures/push allowlist ----
def test_t9_35_synthetic_integrated_execution(n9script, tmp_path,
                                              monkeypatch):
    # (a) The script's synthetic checks all pass (no data, no
    # network, no secrets).
    for fn in n9script.SYNTHETIC_CHECKS:
        name, ok, detail = fn()
        assert ok, f"{name} failed: {detail}"
    # (b) The four figures render from synthetic aggregates.
    aggregates = {
        "score_tails": [
            {"policy": p, "group": g, "quantile": q, "value": v}
            for p in ("mrv", "simple_a_1mb", "continuous_s")
            for g in ("S", "nonS")
            for q, v in ((0.05, 0.1), (0.5, 0.4), (0.95, 0.8))],
        "decomposition": [
            {"design_id": "A81_RETROSPECTIVE", "policy": "mrv",
             "threshold_mode": m, "fold_id": 0, "U": u,
             "risk": 0.0, "coverage": 0.01, "n_total": 270}
            for m, u in (("crc", 0.05), ("final", 0.04))],
        "feasibility": [
            {"n": n, "max_feasible_k": k, "binom_cdf_k": 0.01,
             "feasible": True}
            for n, k in ((39, 0), (58, 1), (75, 2), (91, 3))],
        "influence": [
            {"row_kind": "loo", "design_id": "A81_RETROSPECTIVE",
             "fold_id": 0, "policy": "mrv",
             "threshold_change": 0.02},
            {"row_kind": "loo", "design_id": "A81_RETROSPECTIVE",
             "fold_id": 1, "policy": "mrv",
             "threshold_change": -0.01},
            {"row_kind": "fold", "design_id": "A81_RETROSPECTIVE",
             "fold_id": 0, "policy": "mrv", "top3_z": [0.9, 0.8, 0.7],
             "n_tied_at_max": 1, "gap_to_second_distinct": 0.1,
             "lam_final": 0.7, "U": 0.04, "k": 0}],
    }
    made, skipped = n9rep.write_figures_n9(
        aggregates, tmp_path / "figures")
    assert len(made) == 4, f"skipped: {skipped}"
    assert not skipped
    # (c) Push allowlist: every N9 output path used by the script
    # is allowlisted; data/raw, configs and missing files are not.
    monkeypatch.chdir(tmp_path)
    (tmp_path / "results" / "n9" / "test_run").mkdir(parents=True)
    gate_file = (tmp_path / "results" / "n9" / "test_run"
                 / "n9_quality_gates.csv")
    gate_file.write_text("gate_id,status\n", encoding="utf-8")
    assert automation._is_push_allowed(
        Path("results/n9/test_run/n9_quality_gates.csv"))[0] is True
    assert automation._is_push_allowed(
        Path("manifests/n9/test_run/n9_summary.json"))[0] is False
    (tmp_path / "manifests" / "n9" / "test_run").mkdir(parents=True)
    (tmp_path / "manifests" / "n9" / "test_run"
     / "n9_summary.json").write_text("{}", encoding="utf-8")
    assert automation._is_push_allowed(
        Path("manifests/n9/test_run/n9_summary.json"))[0] is True
    assert automation._is_push_allowed(
        Path("data/raw/x.csv"))[0] is False
    assert automation._is_push_allowed(
        Path("configs/n9_config.json"))[0] is False
    assert automation._is_push_allowed(
        Path("results/n9/test_run/missing.csv"))[0] is False
    # git_push_outputs refuses a bad path without crashing or
    # staging anything.
    assert automation.git_push_outputs(
        "test", ["data/raw/x.csv"], repo_dir=tmp_path) is False


# --- T9-36: T69 audit check is functional, not a string probe ------------
def test_t9_36_t69_audit_check_is_functional(n9script):
    """Kaggle V1 false refusal (2026-12-09): run_audit probed for
    the literal string "inserted new table row" in automation.py,
    but that phrase never appears contiguously in the source (the
    log message is split across two f-string literals), so the
    audit refused even though the T69 fix was present and T69
    passed. The audit must verify the behaviour instead."""
    # (a) The functional check passes with the real module.
    n9script.verify_t69_insertion_fix(automation)
    # (b) A module whose update_checkpoint never inserts a row is
    # refused — the check actually detects the missing fix.
    class _NoInsert:
        _CHECKPOINT_TEMPLATE = automation._CHECKPOINT_TEMPLATE

        @staticmethod
        def update_checkpoint(step_id, status, gpu_hrs, artifact,
                              metric_summary, log_line,
                              checkpoint_path=None):
            Path(checkpoint_path).write_text(
                automation._CHECKPOINT_TEMPLATE.format(
                    date="2026-12-09"),
                encoding="utf-8")

    with pytest.raises(n9script.N9Refusal, match="T69 row-insertion"):
        n9script.verify_t69_insertion_fix(_NoInsert)
    # (c) Pin the root cause: the literal probe string is absent
    # from the source, so a string probe can never pass here.
    auto_src = (REPO_ROOT / "utils" / "automation.py").read_text(
        encoding="utf-8")
    assert "inserted new table row" not in auto_src
