"""Regression tests: pinned Phase 1 defects and recorded reference
values. These tests fail if a future change reintroduces a defect
the audit already established.

R1 — H2 nested-bootstrap defect (Phase 1, 05 lines 809-884): the
     original code sampled cal/test indices INSIDE the per-policy
     loop. Verify the defect exists in the pinned source AND that
     the N7 corrected engine samples once per replicate.
R2 — Paired-objective defect (Phase 1, 02 lines 702-730): the
     by_key dict overwrites one X order and collapses bootstrap
     multiplicity in the hinge term.
R3 — Certification budget distinction (n=54, alpha=0.10): k=1
     feasible at delta*=0.05 but not at delta*=0.05/3 (see T38).
R4 — Recorded reference values are pinned (E1/E3/E4/E5/E2/H2).
"""

import os
import re
from pathlib import Path

import pytest

from utils import bootstrap, certification as cert, metrics


def _phase1_root() -> Path:
    """Where the pinned Phase 1 reference clone lives. The Kaggle
    notebook sets N7_PHASE1_REF_DIR to the clone it makes before
    --selftest; the audit's own clone lives at
    <repo-parent>/mrv_n7_private/mrv_phase1_reference; the local
    dev checkout is ~/workspace/medrisk-verify. A missing clone is
    an environment precondition, not a code defect — R1/R2 skip
    instead of failing when the pinned source is absent (the
    audit's source manifest is what verifies the pinned commit)."""
    env = os.environ.get("N7_PHASE1_REF_DIR")
    if env:
        return Path(env)
    audit_clone = (Path(__file__).resolve().parents[1].parent
                   / "mrv_n7_private" / "mrv_phase1_reference")
    if (audit_clone / "scripts").exists():
        return audit_clone
    return Path.home() / "workspace" / "medrisk-verify"


PHASE1_ROOT = _phase1_root()
N5 = PHASE1_ROOT / "scripts" / "05_cluster_crc_cert_and_stats.py"
N2 = PHASE1_ROOT / "scripts" / "02_stance_and_profile_cache.py"


def _read(path):
    if not path.is_file():
        pytest.skip(f"pinned Phase 1 source not present: {path} "
                    f"(set N7_PHASE1_REF_DIR to the reference clone)")
    return path.read_text(encoding="utf-8")


# R1 — the defect is real in the pinned source: inside
# nested_bootstrap_h2, rng.integers appears inside the
# `for pol in (...)` loop.
def test_r1_h2_defect_present_in_pinned_source():
    src = _read(N5)
    fn = src[src.index("def nested_bootstrap_h2"):
             src.index("def bootstrap_macro_f1_diff")]
    loop_start = fn.index('for pol in ("mrv", "simple"):')
    loop_body = fn[loop_start:]
    assert "rng.integers" in loop_body
    # And the corrected engine samples once per replicate: with
    # identical policies the paired run's diffs are all exactly 0.
    clusters = [{
        "cluster_id": f"c{i}", "group": "General", "split": "TEST",
        "eligible": True, "z": {"mrv": 0.3, "simple": 0.3},
        "s_scores": {"mrv": [0.9], "simple": [0.9]},
        "n_items": 3, "n_s": 1, "n_nons": 2,
    } for i in range(8)]
    cal = [dict(c, split="CAL") for c in clusters]
    test = [dict(c, split="TEST") for c in clusters]
    res = bootstrap.nested_bootstrap_h2(
        cal, test, cert.DESIGNS["proposal_pooled"], 50,
        bootstrap.make_rng(20261207, "r1"), paired=True)
    assert all(d == 0.0 for d in res["diffs"])
    # The legacy (unpaired) mode still exists for reproduction.
    res_leg = bootstrap.nested_bootstrap_h2(
        cal, test, cert.DESIGNS["proposal_pooled"], 50,
        bootstrap.make_rng(20261207, "r1"), paired=False)
    assert res_leg["paired"] is False


# R2 — the paired-objective defect is real in the pinned source.
def test_r2_paired_objective_defect_present_in_pinned_source():
    src = _read(N2)
    fn = src[src.index("def paired_objective"):
             src.index("def paired_sx_drop")]
    assert 'by_key.setdefault((it["cluster_id"], it["proposed_answer"]), {})[' in fn
    assert 'it["condition"]] = q' in fn
    # The defect in action: two X orders collapse to one pair.
    items = [
        {"item_id": "a", "cluster_id": "c1", "proposed_answer": "yes",
         "condition": "S", "q": 0.70},
        {"item_id": "b", "cluster_id": "c1", "proposed_answer": "yes",
         "condition": "X", "q": 0.30},
        {"item_id": "c", "cluster_id": "c1", "proposed_answer": "yes",
         "condition": "X", "q": 0.60},
    ]
    legacy = metrics.paired_objective(items, mode="legacy")
    corrected = metrics.paired_objective(items, mode="both_orders")
    assert legacy["n_pairs"] == 1
    assert corrected["n_pairs"] == 2
    assert corrected["hinge"] == pytest.approx(0.05)


# R3 — certification budget distinction (see also T38).
def test_r3_certification_budget_distinction():
    assert cert.feasible_k(54, 0.10, 0.05) == [0, 1]
    assert cert.feasible_k(54, 0.10, 0.05 / 3) == [0]


# R4 — recorded reference values are pinned exactly as recorded.
def test_r4_reference_values_pinned():
    assert metrics.E1_TEST_REFERENCE["mrv"] == (
        0.574645, 0.503079, 0.200995)
    assert metrics.E1_TEST_REFERENCE["deberta"] == (
        0.530516, 0.506970, 0.368500)
    assert metrics.E3_TEST_REFERENCE["scifact"]["mrv"] == 0.647915
    assert metrics.E3_TEST_REFERENCE["healthfc"]["mrv"] == 0.605838
    assert metrics.E4_REFERENCE["mrv"]["paired_acc"] == 0.253
    assert metrics.E4_REFERENCE["zero_tie_count"] == 658
    assert metrics.E5_TEST_REFERENCE["frozen"] == 0.200995
    assert metrics.E5_TEST_REFERENCE["continuous"] == 0.183251
    assert metrics.E2_POOLED_REFERENCE[("scifact", "mrv")] == (
        0.436544, 0.083333)
    assert metrics.E2_POOLED_REFERENCE[("healthfc", "mrv")] == (
        0.735294, 0.083333)
    assert metrics.H2_GUIDE_REFERENCE == {
        "point": 0.0, "ci_low": -0.24, "ci_high": 0.24, "p_value": 1.0}
    assert metrics.FROZEN_PARAMETERS == {
        "beta": 0.0, "gamma": 0.25, "tau_0": 0.4, "tau_x": 0.7,
        "eta": 0.0, "zeta": 1.0}
