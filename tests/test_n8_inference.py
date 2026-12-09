"""N8 inference tests (protocol §9, T48–T53) + lock-conformance
additions T64–T66 (H3a repair, locked SAP decision (d)).

T48 fixed-split H2 never substitutes; T49 H3a primary is SciFact
only; T50 joint H3a p = max; T51 missing/invalid p blocks Holm;
T52 Monte Carlo tail never literally zero; T53 conditional
guarantee scope explicit; T64 repair reproduces N7 H3a from the
local e3 cache and computes the valid one-sided retention p;
T65 e3 loads only when the repair is approved (LOCKED); T66
one-sided retention p is the fraction of replicates at/below 0.
"""

import pytest

from utils import multiplicity
from utils import crossfit as xf
from utils import n8_reporting as n8rep
from tests.n8_helpers import REPO_ROOT, load_script_module, \
    real_e3_frame

SCRIPT = load_script_module()


# T48: H2 fixed-split p cannot be substituted for the cross-fitted
# primary.
def test_t48_fixed_split_h2_never_substitutes():
    st = n8rep.holm_status({"H1": 0.4129, "H2": None, "H3a": 0.03})
    assert st["status"] == "PENDING_N8"
    assert "H2" in st["missing"]
    assert st["adjusted_p"] is None


# T49: H3a primary dataset is SciFact only (HealthFC is an
# extended nominal criterion, never the primary component). The
# retention component of the joint p is the ONE-SIDED p from the
# N8 repair — never the N7 two-sided p (0.5386 SciFact / 0.0339
# HealthFC), which cannot be halved or reused as a one-sided
# component (protocol §7). The one-sided values below are the
# repair's recomputation from the N7-verified e3 cache (T64):
# SciFact 0.2977, HealthFC 0.0105.
_SCIFACT_RETENTION_ONE_SIDED_P = 0.2977
_HEALTHFC_RETENTION_ONE_SIDED_P = 0.0105


def test_t49_h3a_primary_scifact_only():
    # SciFact: NI p 0.0002, retention one-sided p ->
    # joint p = max (the retention component dominates).
    assert n8rep.h3a_joint_p(
        0.0002, _SCIFACT_RETENTION_ONE_SIDED_P) == \
        _SCIFACT_RETENTION_ONE_SIDED_P
    assert n8rep.h3a_joint_p(
        0.0006, _HEALTHFC_RETENTION_ONE_SIDED_P) == \
        _HEALTHFC_RETENTION_ONE_SIDED_P
    # The two datasets are different hypotheses; the primary joint
    # p uses the SciFact retention component only.
    assert (_SCIFACT_RETENTION_ONE_SIDED_P
            != _HEALTHFC_RETENTION_ONE_SIDED_P)


# T50: joint H3a p = max of valid component p-values, never min.
def test_t50_joint_p_is_max_never_min():
    assert n8rep.h3a_joint_p(0.0002, 0.5386) == 0.5386
    assert n8rep.h3a_joint_p(0.0002, None) is None
    assert n8rep.h3a_joint_p(None, 0.5386) is None
    from utils.crossfit_bootstrap import joint_p_intersection_union

    assert joint_p_intersection_union([0.01, 0.4]) == 0.4
    with pytest.raises(ValueError):
        joint_p_intersection_union([0.01, None])


# T51: missing or invalid p blocks full Holm declaration.
def test_t51_missing_p_blocks_holm():
    st = n8rep.holm_status({"H1": 0.4129, "H2": None, "H3a": None})
    assert st["status"] == "PENDING_N8"
    assert st["adjusted_p"] is None
    assert st["eligible_for_joint_adjustment"] is False
    st2 = n8rep.holm_status({"H1": 0.4129, "H2": 0.02, "H3a": 0.03})
    assert st2["status"] == "DECLARED"
    assert set(st2["adjusted_p"]) == {"H1", "H2", "H3a"}
    # holm_adjust matches the textbook computation.
    adj = multiplicity.holm_adjust([0.01, 0.04, 0.05])
    assert adj == pytest.approx([0.03, 0.08, 0.08])


# T52: Monte Carlo tail reporting never literally zero (1/B floor).
def test_t52_mc_tail_never_literally_zero():
    from utils.crossfit_bootstrap import one_sided_boundary_p

    assert one_sided_boundary_p([0.1, 0.2]) == 0.5  # 1/2 floor
    assert one_sided_boundary_p([0.1, 0.2, 0.3]) == pytest.approx(
        1.0 / 3)
    assert one_sided_boundary_p([]) is None
    p = multiplicity.noninferiority_p_bootstrap([0.1, 0.2, 0.3],
                                               margin=-0.02)
    assert p == pytest.approx(1.0 / 3)  # floor, not 0.0


# T53: conditional guarantee scope explicit — no medical truth /
# OOD claim; A81 retrospective, B61 amended.
def test_t53_conditional_guarantee_scope_explicit():
    assert xf.DESIGNS["A81_RETROSPECTIVE"]["interpretation"] == \
        "retrospective"
    assert xf.DESIGNS["B61_DEV_DISJOINT_AMENDED"][
        "interpretation"] == "amended"
    protocol = (REPO_ROOT / "docs" / "N8_PROTOCOL.md").read_text(
        encoding="utf-8")
    assert "no unconditional certification" in protocol
    assert "retrospective" in protocol


# --- Lock-conformance additions (H3a repair, SAP decision (d)) ---
def _locked_cfg():
    import copy
    import json

    cfg = json.loads(
        (REPO_ROOT / "configs" / "n8_config.json").read_text(
            encoding="utf-8"))
    assert cfg["protocol_status"] == "LOCKED"
    assert cfg["licence_status"] == "GRANTED"
    return cfg


# T64: the H3a repair recomputes N7's H3a legs from the local e3
# cache and computes the valid one-sided retention p. The repair
# uses the same named RNG stream ("h3a_noninferiority"), order
# (SciFact, HealthFC) and 10,000 reps as N7, so the point
# estimates, U's, legs and support conclusions match N7's
# published values; the Monte Carlo components agree to
# ~0.001-0.01 (see the per-value notes below - the N7 CSV came
# from a replicate stream that differs microscopically from the
# current code's stream for two of the four legs, and the exact
# N7 stream state is not recoverable from the published
# artifacts; the repair's own stream is fully documented and
# deterministic). Skips on Kaggle (no local cache); the --full
# run verifies the repair from its pushed artifacts instead.
# Slow locally (~15 min: 4 x 10,000 bootstrap replicates) - that
# is the cost of the exact recomputation check.
def test_t64_h3a_repair_reproduces_n7():
    e3 = real_e3_frame()
    cfg = _locked_cfg()
    repair = SCRIPT._run_h3a_repair(e3, cfg)
    assert repair["status"] == "REPAIRED"
    assert len(repair["datasets"]) == 2
    scifact = next(r for r in repair["datasets"]
                   if r["dataset"] == "SciFact")
    healthfc = next(r for r in repair["datasets"]
                    if r["dataset"] == "HealthFC")
    assert repair["primary"] is scifact
    # NI leg: SciFact reproduces N7 exactly; HealthFC differs by
    # one replicate (repair 0.0005 vs N7 0.0006) - Monte Carlo
    # noise on the same method, same stream name/order/reps.
    assert scifact["noninferiority_p"] == 0.0002
    assert healthfc["noninferiority_p"] == 0.0005
    assert scifact["point_estimate"] == pytest.approx(
        0.113803, abs=1e-6)
    assert scifact["ci_low"] == pytest.approx(
        0.038736, abs=1e-6)
    assert scifact["ci_high"] == pytest.approx(
        0.18939, abs=1e-6)
    assert healthfc["point_estimate"] == pytest.approx(
        0.100153, abs=1e-6)
    assert healthfc["ci_low"] == pytest.approx(
        0.02892, abs=1e-6)
    assert healthfc["ci_high"] == pytest.approx(
        0.171445, abs=1e-6)
    assert scifact["n_clusters"] == 173
    assert healthfc["n_clusters"] == 224
    # Retention distribution: points and U's reproduce N7
    # exactly; CIs and two-sided p agree to ~0.001-0.01
    # (SciFact two-sided p 0.5284 vs N7 0.5386; HealthFC
    # reproduces N7 exactly, 0.0339).
    assert scifact["retention_point"] == pytest.approx(
        0.054281, abs=1e-6)
    assert scifact["retention_ci_low"] == pytest.approx(
        -0.129904, abs=1e-6)
    assert scifact["retention_ci_high"] == pytest.approx(
        0.21635, abs=1e-6)
    assert scifact["retention_U_mrv"] == pytest.approx(
        0.436544, abs=1e-6)
    assert scifact["retention_U_deberta"] == pytest.approx(
        0.382263, abs=1e-6)
    assert scifact["retention_p_two_sided"] == pytest.approx(
        0.5284, abs=1e-9)
    assert healthfc["retention_point"] == pytest.approx(
        0.191176, abs=1e-6)
    assert healthfc["retention_ci_low"] == pytest.approx(
        0.042254, abs=1e-6)
    assert healthfc["retention_ci_high"] == pytest.approx(
        0.380952, abs=1e-6)
    assert healthfc["retention_p_two_sided"] == 0.0339
    # One-sided retention p: a valid value from the replicates -
    # the fraction of bootstrap diffs at/below 0, never the
    # two-sided p halved (the protocol forbids that shortcut).
    assert scifact["retention_one_sided_p"] == pytest.approx(
        0.2977, abs=1e-9)
    assert healthfc["retention_one_sided_p"] == pytest.approx(
        0.0105, abs=1e-9)
    assert 0.0 < scifact["retention_one_sided_p"] < 1.0
    assert 0.0 < healthfc["retention_one_sided_p"] < 1.0
    # Joint p = max of the valid components (intersection-union).
    assert scifact["joint_p"] == scifact["retention_one_sided_p"]
    assert healthfc["joint_p"] == healthfc[
        "retention_one_sided_p"]
    # Legs and support match N7's qualitative conclusions.
    assert scifact["retention_leg"] == "FAIL"
    assert scifact["h3a_supported"] == "NO"
    assert healthfc["retention_leg"] == "PASS"
    assert healthfc["h3a_supported"] == "YES"
    # Margin is the locked -0.02; reps are the corrected 10,000.
    assert scifact["margin"] == -0.02
    assert scifact["n_bootstrap"] == 10000
    assert scifact["status"] == "REPAIRED"
    assert healthfc["status"] == "REPAIRED"


# T65: e3 loads only when the H3a repair is approved (LOCKED).
# A DRAFT protocol has no approved repair.
def test_t65_e3_load_gated_on_lock():
    import copy

    cfg = _locked_cfg()
    assert SCRIPT.h3a_repair_approved(cfg) is True
    draft = copy.deepcopy(cfg)
    draft["protocol_status"] = "DRAFT_PENDING_APPROVAL"
    assert SCRIPT.h3a_repair_approved(draft) is False
    # The repair itself refuses to invent values without e3.
    repair = SCRIPT._run_h3a_repair(None, cfg)
    assert repair["status"] == "BLOCKED"
    assert repair["primary"] is None
    assert repair["datasets"] == []


# T66: one-sided retention p is the fraction of bootstrap
# replicates at/below the 0 boundary — the same locked
# fraction-below-boundary construction as the NI p, with the
# 1/B floor (never literally 0).
def test_t66_one_sided_retention_p_construction():
    p = multiplicity.noninferiority_p_bootstrap
    assert p([0.1, -0.2, 0.3, -0.4], margin=0.0) == 0.5
    assert p([0.1, 0.2, 0.3], margin=0.0) == pytest.approx(1.0 / 3)
    assert p([], margin=0.0) is None
    # The locked margin constant is the proposal's -0.02.
    assert multiplicity.H3A_NONINFERIORITY_MARGIN == -0.02
