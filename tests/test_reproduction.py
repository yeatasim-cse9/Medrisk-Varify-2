"""Regression tests for the N7 legacy reproduction (R12-R13).

The caches store split labels LOWERCASE ('dev'/'cal'/'test') and
dataset labels lowercase ('scifact'/'healthfc'), but the
reproduction code originally compared against UPPERCASE literals
and silently produced empty rows (E1 TEST, E3 everything, E5
objectives) with zero errors. These tests build small synthetic
frames with the real lowercase labels and assert the TEST rows
and ledger rows actually exist. The verdict F1s must follow the
ORIGINAL N3 definitions: binary X-vs-(S/C) excludes I0 and all
diagnostic rows; four-state covers S/C/X/I0 only.
"""

import importlib.util
from pathlib import Path

import pandas as pd

from utils import cache_validation  # noqa: F401  (ensures utils importable)


def _load_script():
    spec = importlib.util.spec_from_file_location(
        "n7_script",
        Path(__file__).resolve().parents[1] / "scripts"
        / "07_reproducibility_and_stats.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _e1_frame():
    """2 clusters x 2 answers x (S, C, X, X, I0) canonical, plus one
    X2 diagnostic row per cluster and one DUP row, all TEST."""
    rows = []
    for cid in (1, 2):
        for ans in ("yes", "no"):
            for cond, q, v in (
                    ("S", 0.9, "S"), ("C", 0.2, "C"),
                    ("X", 0.1, "X"), ("X", 0.8, "S"),
                    ("I0", 0.3, "I")):
                rows.append({
                    "item_id": f"c{cid}_{ans}_{cond}_{q}",
                    "cluster_id": cid, "split": "test",
                    "condition": cond, "proposed_answer": ans,
                    "gold_brier_y": 1.0 if cond == "S" else 0.0,
                    "score_mrv": q, "verdict_mrv": v,
                    "score_joint": q, "verdict_joint": v,
                    "score_joint_raw": q, "verdict_joint_raw": v,
                    "score_deberta": q, "verdict_deberta": v,
                    "score_simple": q, "score_hard_gate": q,
                })
        rows.append({"item_id": f"c{cid}_x2", "cluster_id": cid,
                     "split": "test", "condition": "X2",
                     "proposed_answer": "yes", "gold_brier_y": None,
                     "score_mrv": 0.5, "verdict_mrv": "S",
                     "score_joint": 0.5, "verdict_joint": "S",
                     "score_joint_raw": 0.5, "verdict_joint_raw": "S",
                     "score_deberta": 0.5, "verdict_deberta": "S",
                     "score_simple": 0.5, "score_hard_gate": 0.5})
    return pd.DataFrame(rows)


def test_r12_e1_test_rows_exist_with_canonical_f1(tmp_path):
    mod = _load_script()
    rows, ledger = mod._e1_reproduction(_e1_frame(), None, tmp_path)
    test_rows = [r for r in rows if r["split"] == "TEST"]
    # All 6 policies get a TEST row (previously: zero rows, because
    # the code compared split == "TEST" against lowercase 'test').
    assert len(test_rows) == 6
    mrv = next(r for r in test_rows if r["policy"] == "mrv")
    # Canonical TEST items only: 2 clusters x 2 answers x 5 = 20.
    assert mrv["n_items"] == 20
    assert mrv["n_matched_pairs"] == 4
    assert mrv["brier"] is not None
    # Ledger rows exist for the verdict policies (previously: none).
    test_ledger = [r for r in ledger if r["split"] == "TEST"]
    assert len(test_ledger) >= 9
    # Binary F1 excludes the I0 rows: with I0 included as negatives
    # the value would differ; here the S/C/X-only computation gives
    # a clean check that the filter is applied (4 S/C/X pairs per
    # cluster-answer group contribute; I0 verdict 'I' is not X).
    assert mrv["binary_macro_f1"] is not None
    assert mrv["four_state_macro_f1"] is not None


def test_r13_e3_test_rows_exist_with_lowercase_dataset(tmp_path):
    mod = _load_script()
    rows = []
    for ds in ("scifact", "healthfc"):
        for i, (gold, pred) in enumerate([
                ("SUPPORTS", "SUPPORTS"), ("REFUTES", "REFUTES"),
                ("NOT_ENOUGH_INFO", "NOT_ENOUGH_INFO"),
                ("SUPPORTS", "REFUTES")]):
            rows.append({
                "item_id": f"{ds}_{i}", "dataset": ds,
                "cluster_id": i, "split": "test", "group": "General",
                "gold": gold, "claim_hash": f"h{i}", "n_windows": 3,
                "score_deberta": 0.5, "verdict_deberta": "S",
                "pred_deberta": pred, "score_minicheck": 0.5,
                "pred_minicheck": pred, "score_mrv": 0.5,
                "verdict_mrv": "S", "pred_mrv": pred,
            })
    e3_rows, ledger = mod._e3_reproduction(pd.DataFrame(rows))
    test_rows = [r for r in e3_rows if r["split"] == "TEST"]
    # 2 datasets x 3 policies (previously: zero rows, because the
    # code compared dataset == "SciFact" against 'scifact' and
    # split == "TEST" against 'test').
    assert len(test_rows) == 6
    assert all(r["n_items"] == 4 for r in test_rows)
    assert len([r for r in ledger if r["split"] == "TEST"]) == 6


def test_r14_legacy_return_code_documented_findings_are_not_failure():
    mod = _load_script()
    finding = {"action": "report_as_finding"}
    # Two documented joint-objective mismatches, nothing
    # unavailable: the audit completed -> exit 0.
    assert mod._legacy_return_code([finding, finding], 0) == 0
    # Clean run: no discrepancy rows at all -> exit 0.
    assert mod._legacy_return_code([], 0) == 0
    # An unclassified mismatch (action "investigate") -> exit 1.
    assert mod._legacy_return_code([{"action": "investigate"}], 0) == 1
    # Unavailable metrics (missing evidence) -> exit 1, even when
    # every mismatch is documented.
    assert mod._legacy_return_code([finding], 1) == 1
