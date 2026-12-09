"""N11 CLI tests (protocol §11): T11-46–T11-63.

Config validation, refusal gates (DRAFT / publish / real-data),
negative tests (fold overlap, wrong delta, wrong denominator,
data-dependent threshold, parent destination, invalid gate
status, corrupted manifest), and the end-to-end synthetic
smoke run. No real data, no network (the closure test passes
synthetic manifests), no GitHub push, no Kaggle.
"""

from __future__ import annotations

import importlib.util
import json
import shutil
import sys
from pathlib import Path

import numpy as np
import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from utils import n11_reporting as n11rep  # noqa: E402
from utils import n11_simulation as sim  # noqa: E402
from utils import n11_theory as th  # noqa: E402

CONFIG_PATH = REPO_ROOT / "configs" / "n11_config.json"


def load_n11_script():
    path = REPO_ROOT / "scripts" / "11_mathematical_design_refinement.py"
    spec = importlib.util.spec_from_file_location("n11_script", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def n11script():
    return load_n11_script()


@pytest.fixture
def draft_cfg(n11script):
    """A DRAFT config built from the repo config (deep copy, lock
    fields reset). The DRAFT-behaviour tests (T11-46/48/49/50)
    must not depend on the repo config still being DRAFT: after
    the lock the repo config is LOCKED, and these tests failed
    on the first Kaggle preflight (V1) for exactly that reason.
    Deriving from the real config keeps the locked values (seed,
    deltas, grids) under test while the status is forced DRAFT.
    """
    cfg = json.loads(json.dumps(n11script.load_config(CONFIG_PATH)))
    cfg["protocol_status"] = "DRAFT_PENDING_APPROVAL"
    cfg["expected_run_id"] = ""
    cfg["lock_hash"] = ""
    # The canonical DRAFT config (protocol §11) has allow_push=false
    # "until explicit authorized output". The repo config may carry
    # allow_push=true after a publication re-lock; the DRAFT-behaviour
    # tests must not inherit that flag.
    cfg["allow_push"] = False
    return cfg


def _write_draft_config_file(draft_cfg, tmp_path):
    """Write the draft config to a temp file for main() calls."""
    path = tmp_path / "n11_config_draft.json"
    path.write_text(json.dumps(draft_cfg, indent=2), encoding="utf-8")
    return path


def _locked_cfg(n11script, tmp_path):
    """A LOCKED config copy for smoke tests (test-only run id
    and lock hash; never the real lock)."""
    cfg = dict(n11script.load_config(CONFIG_PATH))
    cfg["protocol_status"] = "LOCKED"
    cfg["expected_run_id"] = "n11-test-smoke"
    cfg["lock_hash"] = "testlock0000000000000000000000000000"
    path = tmp_path / "n11_config_locked.json"
    path.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    return n11script.load_config(path)


# --- T11-46/47: config ---------------------------------------------------------
def test_t11_46_draft_config_valid(n11script, draft_cfg):
    assert n11script.validate_config(draft_cfg) == []
    assert draft_cfg["protocol_status"] == "DRAFT_PENDING_APPROVAL"
    assert draft_cfg["allow_real_data"] is False
    assert draft_cfg["allow_push"] is False
    assert draft_cfg["recommended_method_approved"] is False


def test_t11_47_validate_config_rejects_bad_values(n11script,
                                                   draft_cfg):
    bad = dict(draft_cfg)
    bad["unknown_field"] = 1
    assert n11script.validate_config(bad)
    bad = dict(draft_cfg)
    bad["alpha"] = 0.05
    assert n11script.validate_config(bad)
    bad = dict(draft_cfg)
    bad["allow_real_data"] = True
    assert n11script.validate_config(bad)
    bad = dict(draft_cfg)
    bad["seed"] = 1
    assert n11script.validate_config(bad)
    bad = dict(draft_cfg)
    del bad["alpha"]
    assert n11script.validate_config(bad)


# --- T11-48/49/50/51: refusal gates -------------------------------------------
def test_t11_48_dry_run_exit_0_while_draft(n11script, draft_cfg):
    assert n11script.run_dry_run(draft_cfg) == 0


def test_t11_49_full_synthetic_refuses_while_draft(n11script,
                                                   draft_cfg,
                                                   tmp_path):
    with pytest.raises(n11script.N11Refusal):
        n11script.require_synthetic_allowed(draft_cfg,
                                            "full_synthetic")
    # main() must be given the draft config explicitly: with no
    # --config it loads the repo config, which is LOCKED after
    # the lock and would start the real run instead of refusing.
    draft_path = _write_draft_config_file(draft_cfg, tmp_path)
    rc = n11script.main(["--full_synthetic",
                         "--config", str(draft_path)])
    assert rc == 2


def test_t11_50_publish_verified_refuses_while_not_authorized(
        n11script, draft_cfg):
    with pytest.raises(n11script.N11Refusal):
        n11script.run_publish_verified(
            draft_cfg, "n11-test-smoke", Path("/tmp"))
    rc = n11script.main(["--publish_verified",
                         "--run_id", "n11-test-smoke"])
    assert rc == 2


def test_t11_51_real_data_mode_refuses_unconditionally(n11script):
    with pytest.raises(n11script.N11Refusal):
        n11script.refuse_real_data()
    with pytest.raises(n11script.N11Refusal):
        n11script.refuse_real_data("--full", run_id="x")


# --- T11-52: selftest synthetic checks ----------------------------------------
def test_t11_52_synthetic_checks_all_pass(n11script):
    for fn in n11script.SYNTHETIC_CHECKS:
        name, ok, detail = fn()
        assert ok is True, f"{name}: {detail}"


# --- T11-53: lock-only fields ---------------------------------------------------
def test_t11_53_lock_only_fields_required_when_locked(n11script,
                                                      draft_cfg):
    locked = dict(draft_cfg)
    locked["protocol_status"] = "LOCKED"
    locked["expected_run_id"] = ""
    locked["lock_hash"] = ""
    problems = n11script.validate_config(locked)
    assert any("expected_run_id" in p for p in problems)
    assert any("lock_hash" in p for p in problems)
    locked["expected_run_id"] = "n11-test"
    locked["lock_hash"] = "abc123"
    assert n11script.validate_config(locked) == []


# --- T11-65: repo config validates at any lock stage ---------------------------
def test_t11_65_repo_config_validates_at_any_stage(n11script):
    """Regression guard for the Kaggle V1 preflight failure: the
    full suite must pass against the LOCKED repo config, not only
    while it is DRAFT. The repo config validates as-is, and its
    status is one of the two schema values."""
    cfg = n11script.load_config(CONFIG_PATH)
    assert n11script.validate_config(cfg) == []
    assert cfg["protocol_status"] in (
        "DRAFT_PENDING_APPROVAL", "LOCKED")


# --- T11-54: fold overlap injection (negative) ----------------------------------
def test_t11_54_fold_overlap_injection_rejected():
    rng = sim.named_stream(20261207, "n11_t54")
    overlapping = [[0, 1, 2], [2, 3, 4], [5, 6, 7]]
    with pytest.raises(ValueError):
        sim.simulate_d0(rng, "identical", 8, overlapping, 0.10,
                        0.05 / 3.0, trials=2)
    gapped = [[0, 1], [2, 3], [4, 5]]  # missing 6, 7 for N=8
    with pytest.raises(ValueError):
        sim.simulate_d0(rng, "identical", 8, gapped, 0.10,
                        0.05 / 3.0, trials=2)


# --- T11-55: wrong delta (negative) ----------------------------------------------
def test_t11_55_wrong_delta_rejected(n11script, draft_cfg):
    bad = dict(draft_cfg)
    bad["delta_policy"] = 0.10
    assert n11script.validate_config(bad)
    bad = dict(draft_cfg)
    bad["feasibility_deltas"] = [0.05, 0.05, 0.05]
    assert n11script.validate_config(bad)
    # A wrong delta changes the feasibility table.
    assert th.max_feasible_k(54, 0.10, 0.10) != \
        th.max_feasible_k(54, 0.10, 0.05 / 3.0)


# --- T11-56: wrong denominator (negative) -----------------------------------------
def test_t11_56_coverage_uses_all_items_not_supported_only():
    rng = sim.named_stream(20261207, "n11_t56")
    clusters = sim.generate_clusters(rng, 5, "identical")
    # Coverage must be accepted / ALL items (2 S + 8 non-S per
    # cluster = 50 items), NOT accepted-S / supported-total
    # (the N8 defect). Verify by direct count at a partial
    # threshold.
    lam = 0.3
    ev = sim.evaluate_clusters(clusters, lam=lam, policy="mrv")
    acc_s = sum(1 for cl in clusters
                for q in cl["s_scores"]["mrv"] if q > lam)
    acc_nons = sum(1 for cl in clusters
                   for q in cl["nons_scores"]["mrv"] if q > lam)
    assert ev["n_items"] == 50
    assert ev["accepted_s"] == acc_s
    assert ev["accepted_nons"] == acc_nons
    assert ev["coverage"] == (acc_s + acc_nons) / 50
    assert ev["accepted_set_unsupported_fraction"] == (
        acc_nons / (acc_s + acc_nons))
    # The N8 defect (coverage = acc_s / sup_tot) would give
    # acc_s / 10 here; the correct value differs whenever any
    # non-S item is accepted.
    if acc_nons > 0:
        assert ev["coverage"] != acc_s / 10
    # Reject-all: U = 0, coverage = 0 — a result, not a failure.
    ev2 = sim.evaluate_clusters(clusters, lam=1.0, policy="mrv")
    assert ev2["U_mean"] == 0.0
    assert ev2["coverage"] == 0.0


# --- T11-57: data-dependent threshold (negative) ------------------------------------
def test_t11_57_threshold_uses_calibration_only_not_test():
    # The threshold function takes calibration Z only; swapping
    # the test batch cannot change it.
    z_cal = [0.1, 0.2, 0.3, 0.4, 0.5] * 8
    lam1 = th.calibrate_n11(z_cal, 0.10, 0.05 / 3.0)["lam_final"]
    lam2 = th.calibrate_n11(z_cal, 0.10, 0.05 / 3.0)["lam_final"]
    assert lam1 == lam2
    # Out-of-domain scores are rejected, never clipped silently.
    with pytest.raises(ValueError):
        th.cert_threshold([0.5, 1.5], 0.10, 0.05)
    with pytest.raises(ValueError):
        th.crc_threshold([-0.1, 0.5], 0.10)


# --- T11-58: parent destination (negative) -------------------------------------------
def test_t11_58_parent_destination_rejected(n11script, draft_cfg,
                                            monkeypatch):
    bad = dict(draft_cfg)
    bad["destination_repo"] = "yeatasim-cse9/medrisk-verify"
    assert n11script.validate_config(bad)
    bad = dict(draft_cfg)
    bad["source_commit"] = "0" * 40
    assert n11script.validate_config(bad)
    monkeypatch.setattr(
        n11script.automation, "get_secret",
        lambda name: ("yeatasim-cse9/medrisk-verify"
                      if name == "GITHUB_REPO_V2" else None))
    with pytest.raises(n11script.N11Refusal):
        n11script.require_v2_repo()


# --- T11-59: corrupted manifest (negative) ----------------------------------------------
def test_t11_59_corrupted_manifest_detected(n11script, tmp_path,
                                            monkeypatch):
    run_id = "n11-test-corrupt"
    dirs = n11script.run_dirs(run_id)
    for d in dirs.values():
        d.mkdir(parents=True, exist_ok=True)
    try:
        # Missing manifest -> problems.
        assert n11script._verify_run_artifacts(run_id)
        # A manifest whose hash does not match the file -> problems.
        f = dirs["results"] / "n11_feasibility.csv"
        f.write_text("k,design\n0,three_fold_separate\n",
                     encoding="utf-8")
        manifest = {
            "stage": "N11", "run_id": run_id, "files": [{
                "path": str(f.relative_to(n11script.REPO_ROOT)),
                "sha256": "0" * 64, "bytes": 10}]}
        (dirs["manifests"] / "n11_artifact_manifest.json").write_text(
            json.dumps(manifest), encoding="utf-8")
        problems = n11script._verify_run_artifacts(run_id)
        assert problems and "hash mismatch" in problems[0]
    finally:
        for d in dirs.values():
            shutil.rmtree(d, ignore_errors=True)


# --- T11-60: invalid gate status (negative) ----------------------------------------------
def test_t11_60_invalid_gate_status_rejected():
    with pytest.raises(ValueError):
        n11rep.evaluate_gates({
            "N11-G01": ("BOGUS", "evidence", "")})


# --- T11-61: end-to-end synthetic smoke (small) --------------------------------------------
def _write_smoke_unit_tests_csv(n11script):
    """Run the non-CLI N11 test files in a subprocess (the CLI
    file itself is excluded: running it would recurse into this
    smoke test) and write the unit-test + synthetic-check CSVs to a
    TEMP directory, exactly as run_selftest does. This is real
    pytest evidence, not a fabricated record. The files must NOT go
    to the repo-root results/ directory: that file holds the FULL
    suite (283 rows, written by run_selftest), and this helper only
    runs the 46 non-CLI N11 tests — writing here used to clobber
    the full evidence file with a 46-row subset (seen twice: the
    first GitHub upload and again after a plain pytest run)."""
    import subprocess
    import sys
    import tempfile
    import xml.etree.ElementTree as ET

    from utils import reporting

    out_dir = Path(tempfile.mkdtemp(prefix="n11_smoke_"))
    junit_path = Path(tempfile.gettempdir()) / "n11_smoke_junit.xml"
    rc = subprocess.run(
        [sys.executable, "-m", "pytest",
         str(REPO_ROOT / "tests" / "test_n11_theory.py"),
         str(REPO_ROOT / "tests" / "test_n11_simulation.py"),
         str(REPO_ROOT / "tests" / "test_n11_gate_closure.py"),
         "-q", f"--junitxml={junit_path}"]).returncode
    assert rc == 0, "smoke prerequisite: N11 unit tests must pass"
    rows = []
    tree = ET.parse(junit_path)
    for case in tree.getroot().iter("testcase"):
        status = "passed"
        if case.find("failure") is not None:
            status = "failed"
        elif case.find("error") is not None:
            status = "error"
        elif case.find("skipped") is not None:
            status = "skipped"
        rows.append({
            "test_id": f"{case.get('classname')}::"
                       f"{case.get('name')}",
            "status": status,
            "duration_s": case.get("time", ""),
        })
    reporting.write_csv_rows(
        rows, ["test_id", "status", "duration_s"],
        out_dir / "n11_unit_tests.csv")
    sim_rows = []
    for fn in n11script.SYNTHETIC_CHECKS:
        name, ok, detail = fn()
        sim_rows.append({"check_id": name,
                         "status": "PASS" if ok else "FAIL",
                         "detail": detail})
    reporting.write_csv_rows(
        sim_rows, ["check_id", "status", "detail"],
        out_dir / "n11_synthetic_checks.csv")
    assert all(r["status"] == "passed" for r in rows)
    assert all(r["status"] == "PASS" for r in sim_rows)


def test_t11_61_end_to_end_synthetic_smoke(n11script, tmp_path):
    cfg = _locked_cfg(n11script, tmp_path)
    run_id = "n11-test-smoke"
    work_dir = tmp_path / "work"
    work_dir.mkdir()
    dirs = n11script.run_dirs(run_id)
    manifest = {
        "counts": {"PASS": 30, "BLOCKED": 2, "NOT_RUN": 2},
        "gates": [
            {"gate_id": "N8-G12", "status": "NOT_RUN"},
            {"gate_id": "N8-G19", "status": "BLOCKED"},
            {"gate_id": "N8-G20", "status": "NOT_RUN"},
            {"gate_id": "N8-G23", "status": "BLOCKED"},
        ],
    }
    csv_text = (
        "design_id,policy,mean_U,risk,coverage\n"
        "A81_RETROSPECTIVE,mrv,0.037037,0.012346,0.014814814814814815\n"
        "B61_DEV_DISJOINT_AMENDED,mrv,0.032787,0.016393,0.01639344262295082\n")
    try:
        _write_smoke_unit_tests_csv(n11script)
        n11script.run_review_closure(
            cfg, run_id, work_dir, manifest_override=manifest,
            csv_override=csv_text)
        n11script.run_theory_checks(cfg, run_id, work_dir)
        n11script.run_mc_checks(
            cfg, run_id, work_dir, n_grid=[39, 54],
            deltas=[0.05 / 3.0, 0.05], reps_uniform=200,
            reps_nonuniform=100)
        n11script.run_utility_simulation(
            cfg, run_id, work_dir,
            scenarios=["identical", "improved_ordering"],
            trials=5, n_test=50)
        n11script.run_bootstrap_max(cfg, run_id, work_dir, reps=100)
        n11script.run_counterexamples(cfg, run_id, work_dir)
        n11script.run_prospective_power(cfg, run_id, work_dir,
                                        trials=100)
        made = n11script.run_figures(cfg, run_id, work_dir)
        assert len(made) == 5
        gates = n11script.run_gates(cfg, run_id, work_dir)
        assert gates["summary"]["hard_gate_failures"] == []
        decision_path = n11script.run_decision(
            cfg, run_id, work_dir, gates)
        decision = json.loads(decision_path.read_text(
            encoding="utf-8"))
        assert decision["decision"] in n11rep.DECISIONS
        assert decision["human_review_required"] is True
        assert decision["candidate_approved"] is False
        assert decision["real_data_authorized"] is False
    finally:
        for d in dirs.values():
            shutil.rmtree(d, ignore_errors=True)


# --- T11-62: hard invariant violation fails the run -----------------------------------------
def test_t11_62_hard_invariant_violation_fails_run(n11script,
                                                   tmp_path,
                                                   monkeypatch):
    cfg = _locked_cfg(n11script, tmp_path)
    run_id = "n11-test-invariant"
    work_dir = tmp_path / "work"
    work_dir.mkdir()
    monkeypatch.setattr(
        th, "feasibility_table",
        lambda k_max=5, alpha=0.10: [
            {"k": k, "three_fold_separate": 1,
             "single_fixed_pair": 1, "joint_envelope_fold": 1}
            for k in range(6)])
    try:
        with pytest.raises(n11script.N11Refusal):
            n11script.run_theory_checks(cfg, run_id, work_dir)
    finally:
        for d in n11script.run_dirs(run_id).values():
            shutil.rmtree(d, ignore_errors=True)


# --- T11-63: null / negative utility does NOT fail the run -------------------------------------
def test_t11_63_null_utility_is_a_valid_result():
    # Reject-all threshold: U = 0 is a result, not a failure.
    rng = sim.named_stream(20261207, "n11_t63")
    clusters = sim.generate_clusters(rng, 10, "identical")
    ev = sim.evaluate_clusters(clusters, lam=1.0, policy="mrv")
    assert ev["U_mean"] == 0.0
    assert ev["coverage"] == 0.0
    # Zero true gap: power is ~0.05, the cell still completes.
    res = sim.power_cell(0.0, 0.25, 100, 500,
                         sim.named_stream(20261207, "n11_t63b"))
    assert 0.0 <= res["power_joint_point_and_lower"] <= 0.2
    assert 0.0 <= res["power_hoeffding_p"] <= 0.2
