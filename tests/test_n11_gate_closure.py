"""N11 gate-closure tests (protocol §11): T11-39–T11-45.

N8 residual-gate closure, G12/G19/G20 checks, fold-registry
public view, gate-status validation. All inputs synthetic;
no real data, no network.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from utils import n11_reporting as n11rep  # noqa: E402
from utils import n11_theory as th  # noqa: E402
from utils import reporting  # noqa: E402


def load_n11_script():
    path = REPO_ROOT / "scripts" / "11_mathematical_design_refinement.py"
    spec = importlib.util.spec_from_file_location("n11_script", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def n11script():
    return load_n11_script()


# --- T11-39/40: residual-gate classification ----------------------------------
def test_t11_39_residual_gates_classified_never_forced_pass():
    gates = n11rep.N8_RESIDUAL_GATES
    assert set(gates) == {"N8-G12", "N8-G19", "N8-G20", "N8-G23",
                          "N9-G09"}
    assert gates["N8-G12"]["n9_closure_status"] == "NOT_RUN"
    assert gates["N8-G19"]["n9_closure_status"] == "BLOCKED"
    assert gates["N8-G20"]["n9_closure_status"] == "NOT_RUN"
    assert gates["N8-G23"]["n9_closure_status"] == "BLOCKED"
    assert gates["N9-G09"]["n9_closure_status"] == "FAIL"
    assert gates["N9-G09"]["n11_classification"] == "HISTORICAL_FAIL"


def test_t11_40_gate_closure_csv_written(tmp_path):
    out = n11rep.write_gate_closure(tmp_path)
    assert out.is_file()
    rows = out.read_text(encoding="utf-8").strip().splitlines()
    assert len(rows) == 6  # header + 5 gates
    assert "HISTORICAL_FAIL" in out.read_text(encoding="utf-8")
    assert "N9-G09" in out.read_text(encoding="utf-8")


# --- T11-41: G12 check defined -------------------------------------------------
def test_t11_41_g12_check_defined_on_synthetic_manifest(n11script):
    manifest = {
        "counts": {"PASS": 30, "BLOCKED": 2, "NOT_RUN": 2},
        "gates": [
            {"gate_id": "N8-G12", "status": "NOT_RUN"},
            {"gate_id": "N8-G19", "status": "BLOCKED"},
            {"gate_id": "N8-G20", "status": "NOT_RUN"},
            {"gate_id": "N8-G23", "status": "BLOCKED"},
        ],
    }
    res = n11script._g12_check_defined(manifest)
    assert res["check_defined"] is True
    assert res["counts_match_n9_report"] is True
    assert res["gate_statuses"]["N8-G19"] == "BLOCKED"
    bad = {"counts": {"PASS": 29, "BLOCKED": 2, "NOT_RUN": 2},
           "gates": []}
    assert n11script._g12_check_defined(bad)[
        "counts_match_n9_report"] is False


# --- T11-42: G19 corrected coverage --------------------------------------------
def test_t11_42_g19_corrected_coverage_check(n11script):
    csv_text = (
        "design_id,policy,mean_U,risk,coverage\n"
        "A81_RETROSPECTIVE,mrv,0.037037,0.012346,0.014814814814814815\n"
        "B61_DEV_DISJOINT_AMENDED,mrv,0.032787,0.016393,0.01639344262295082\n")
    res = n11script._g19_check_corrected_coverage(csv_text)
    assert res["corrected_coverage_present"] is True
    assert res["match"] is True
    bad = csv_text.replace("0.014814814814814815", "0.037037037037037035")
    assert n11script._g19_check_corrected_coverage(bad)[
        "match"] is False


# --- T11-43: G20 shared-draws trace ----------------------------------------------
def test_t11_43_g20_shared_draws_trace(n11script):
    res = n11script._g20_shared_draws_trace(n_boot=10)
    assert res["shared_draws_proven"] is True
    assert res["integers_calls"] == 30  # 3 folds x 10 replicates
    assert res["expected_integers_calls"] == 30
    assert res["identical_policies_zero_diff"] is True
    assert res["n_valid_bootstrap"] == 10


# --- T11-44: fold-registry public view --------------------------------------------
def test_t11_44_fold_registry_public_view_strips_id_lists():
    registry = {
        "design_id": "B61",
        "folds": [[21, 20, 20]],
        "fold_hash": "abc123",
        "cluster_ids": ["c1", "c2", "c3"],
        "n_clusters": 61,
    }
    view = th.fold_registry_public_view(registry)
    assert "cluster_ids" not in view
    assert view["cluster_ids_withheld"] == "ID_LIST_WITHHELD"
    assert view["fold_hash"] == "abc123"
    assert view["n_clusters"] == 61
    assert view["folds"] == [[21, 20, 20]]
    # A registry whose nested view still carries an ID list
    # fails closed.
    bad = {"outer": {"members": ["x", "y"]}}
    view2 = th.fold_registry_public_view(bad)
    assert view2["outer"]["members_withheld"] == "ID_LIST_WITHHELD"


# --- T11-45: gate statuses ---------------------------------------------------------
def test_t11_45_invalid_gate_status_raises():
    with pytest.raises(ValueError):
        reporting.gate_record("N11-G01", "criterion", "BOGUS")
    with pytest.raises(ValueError):
        n11rep.n11_gate_record("N11-G01", "BOGUS")
    # Gates without evidence are NOT_RUN, never PASS by default.
    records = n11rep.evaluate_gates({})
    assert len(records) == 29
    assert all(r["status"] == "NOT_RUN" for r in records)
    summary = n11rep.gates_summary(records)
    assert summary["n_pass"] == 0
    assert summary["hard_gates_clear"] is True  # no FAIL/BLOCKED
    assert summary["critical_complete"] is False


# --- T11-64: checkpoint row insertion for N11 (extends T69) -----------------------
def test_t11_64_checkpoint_inserts_n11_row(tmp_path):
    """Same class as T69 (N7 V6 / N8 V7): update_checkpoint must
    insert a table row for the known step N11 when none exists,
    and the DONE stage must be the N11 stage string."""
    from utils import automation

    ckpt = tmp_path / "CHECKPOINT.md"
    ckpt.write_text(automation._CHECKPOINT_TEMPLATE.format(
        date="2026-12-09"), encoding="utf-8")
    assert "| N11 |" not in ckpt.read_text()
    assert "N11" in automation._STEP_ROWS
    assert automation._STEP_ROWS["N11"] == \
        "11_mathematical_design_refinement.py"
    automation.update_checkpoint(
        "N11", "PENDING", 0.0, "configs/n11_config.json",
        "N11 prep", "prep log", checkpoint_path=ckpt)
    text = ckpt.read_text()
    row = next(l for l in text.splitlines()
               if l.startswith("| N11 |"))
    assert "[ ] PENDING" in row
    assert "configs/n11_config.json" in row
    # Idempotence: a second update replaces, never duplicates.
    automation.update_checkpoint(
        "N11", "DONE", 0.0, "manifests/n11/test.json",
        "N11 synthetic complete", "done log",
        checkpoint_path=ckpt)
    text = ckpt.read_text()
    rows = [l for l in text.splitlines()
            if l.startswith("| N11 |")]
    assert len(rows) == 1
    assert "[x] DONE" in rows[0]
    assert "N11 SYNTHETIC COMPLETE — REVIEW REQUIRED" in text
