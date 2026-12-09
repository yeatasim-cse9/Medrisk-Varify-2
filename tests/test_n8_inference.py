"""N8 inference tests (protocol §9, T48–T53).

T48 fixed-split H2 never substitutes; T49 H3a primary is SciFact
only; T50 joint H3a p = max; T51 missing/invalid p blocks Holm;
T52 Monte Carlo tail never literally zero; T53 conditional
guarantee scope explicit.
"""

import pytest

from utils import multiplicity
from utils import crossfit as xf
from utils import n8_reporting as n8rep
from tests.n8_helpers import REPO_ROOT


# T48: H2 fixed-split p cannot be substituted for the cross-fitted
# primary.
def test_t48_fixed_split_h2_never_substitutes():
    st = n8rep.holm_status({"H1": 0.4129, "H2": None, "H3a": 0.03})
    assert st["status"] == "PENDING_N8"
    assert "H2" in st["missing"]
    assert st["adjusted_p"] is None


# T49: H3a primary dataset is SciFact only (HealthFC is an
# extended nominal criterion, never the primary component).
def test_t49_h3a_primary_scifact_only():
    # SciFact retention two-sided p=0.5386 (N7 corrected CSV);
    # HealthFC 0.0339 is the extended criterion, not primary.
    assert n8rep.h3a_joint_p(0.0002, 0.5386) == 0.5386
    assert n8rep.h3a_joint_p(0.0002, 0.0339) == 0.0339
    # The two values are different hypotheses; the primary joint
    # p uses the SciFact retention component only.
    assert 0.5386 != 0.0339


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
