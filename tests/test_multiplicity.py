"""T55-T60 — Inference and reporting (N7.11A Category 7)."""

import pytest

from utils import multiplicity, reporting


# T55 — Holm adjustment agrees with independent reference.
def test_t55_holm_matches_reference():
    # Protocol example: raw (0.010, 0.030, 0.040) -> (0.030, 0.060,
    # 0.060).
    assert multiplicity.holm_adjust([0.010, 0.030, 0.040]) == pytest.approx(
        [0.030, 0.060, 0.060])
    # Independent check: single p-value is unchanged.
    assert multiplicity.holm_adjust([0.04]) == pytest.approx([0.04])
    # Monotonicity enforcement: raw (0.02, 0.021) -> (0.04, 0.04),
    # because 0.021*1 = 0.021 is raised to the running max 0.04.
    assert multiplicity.holm_adjust([0.02, 0.021]) == pytest.approx(
        [0.04, 0.04])


# T56 — Holm adjustment preserves original hypothesis order.
def test_t56_holm_preserves_input_order():
    raw = {"H3a": 0.040, "H1": 0.010, "H2": 0.030}
    adj = multiplicity.holm_adjust(
        [raw["H3a"], raw["H1"], raw["H2"]])
    assert adj == pytest.approx([0.060, 0.030, 0.060])
    # The smallest raw p gets the largest multiplier, but the
    # output order matches the input order.
    assert adj[1] < adj[0]


# T57 — Non-inferiority margin is applied at the correct null
# boundary.
def test_t57_noninferiority_margin_boundary():
    # Bootstrap diffs centred at +0.10: essentially none fall at or
    # below the -0.02 margin -> p is the minimum reportable value.
    diffs = [0.10 + 0.01 * ((i % 7) - 3) for i in range(1000)]
    p = multiplicity.noninferiority_p_bootstrap(diffs, margin=-0.02)
    assert p == pytest.approx(1 / 1000)
    # Diffs centred below the margin: p is large.
    diffs2 = [-0.10 + 0.01 * ((i % 7) - 3) for i in range(1000)]
    p2 = multiplicity.noninferiority_p_bootstrap(diffs2, margin=-0.02)
    assert p2 == pytest.approx(1.0)
    # A distribution centred just below zero (-0.005) is strong
    # evidence FOR non-inferiority (H0: delta <= -0.02): p is the
    # minimum reportable value. A zero-margin superiority test on
    # the same distribution would give p ~ 1 — which is exactly
    # why the zero-margin p-value must never be substituted for
    # the non-inferiority p-value.
    diffs3 = [-0.005 + 0.002 * ((i % 5) - 2) for i in range(1000)]
    p3 = multiplicity.noninferiority_p_bootstrap(diffs3, margin=-0.02)
    assert p3 == pytest.approx(1 / 1000)


# T58 — Missing primary H2 prevents final Holm-family declaration.
def test_t58_missing_h2_blocks_holm_family():
    status = multiplicity.holm_family_status({"H1": 0.01, "H3a": 0.04})
    assert status["status"] == "PENDING_N8"
    assert "H2" in status["missing"]
    assert status["adjusted"] is None
    full = multiplicity.holm_family_status(
        {"H1": 0.01, "H2": 0.03, "H3a": 0.04})
    assert full["status"] == "DECLARED"
    assert full["adjusted"] == pytest.approx(
        {"H1": 0.030, "H2": 0.060, "H3a": 0.060})


# T59 — Metric output includes denominator and provenance.
def test_t59_output_includes_denominator_and_provenance():
    row = reporting.reproduction_ledger_row(
        "E1", "binary_macro_f1", "HealthContradict", "TEST", "mrv",
        0.574645, 0.574645, 1e-6, "results/e1_summary.csv",
        "deadbeef" * 8)
    assert row["status"] == "match"
    assert row["source_file"] == "results/e1_summary.csv"
    assert row["source_sha256"] == "deadbeef" * 8
    assert row["comparison_tolerance"] == 1e-6
    # A mismatch is classified, not hidden.
    row2 = reporting.reproduction_ledger_row(
        "E1", "binary_macro_f1", "HealthContradict", "TEST", "mrv",
        0.574645, 0.500000, 1e-6, "results/e1_summary.csv", "x")
    assert row2["status"] == "mismatch"
    assert row2["absolute_difference"] == pytest.approx(0.074645)


# T60 — Failed tests prevent a scientific PASS status.
def test_t60_failed_gate_cannot_be_pass():
    with pytest.raises(ValueError):
        reporting.gate_record("QG01", "criterion", "MAYBE")
    gate = reporting.gate_record("QG01", "criterion", "FAIL",
                                 evidence="test failure")
    assert gate["status"] == "FAIL"
    # A gate record with an invalid status must raise, so no
    # downstream summary can silently count it as PASS.
    assert gate["status"] in reporting.GATE_STATUSES
