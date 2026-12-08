"""N7 multiplicity and non-inferiority inference (E7 / N7.10).

Holm step-down adjustment (verbatim algorithm from Phase 1) and
the H3a non-inferiority calculation.

Rules enforced here:
- The primary Holm family is H1, H2, H3a. The final family-wide
  conclusion is PENDING until N8 runs the cross-fitted primary
  H2; substituting the fixed-split H2 result is prohibited.
- For H3a the null boundary is the margin (-0.02), NOT zero. A
  zero-margin superiority p-value is never substituted for the
  non-inferiority p-value.
- A Holm-adjusted p-value does not convert an ordinary 95% CI into
  a multiplicity-adjusted interval; the two are reported
  separately.
- Never report a finite Monte Carlo p-value as literally zero: the
  smallest reportable value is 1/n_replicates.
"""

from __future__ import annotations

HOLM_FAMILY = ["H1", "H2", "H3a"]
H3A_NONINFERIORITY_MARGIN = -0.02


def holm_adjust(p_values) -> list:
    """Holm step-down adjusted p-values, in the input order.

    Sort ascending; multiply by m, m-1, ..., 1; enforce cumulative
    monotonicity; cap at 1.0. Verbatim algorithm from Phase 1.
    Raises ValueError on out-of-range or non-finite inputs."""
    p_values = [float(p) for p in p_values]
    for p in p_values:
        if not (0.0 <= p <= 1.0):
            raise ValueError(f"holm_adjust: p-value {p} outside [0, 1]")
    m = len(p_values)
    if m == 0:
        return []
    order = sorted(range(m), key=lambda i: p_values[i])
    adj = [0.0] * m
    running_max = 0.0
    for rank, idx in enumerate(order):
        candidate = p_values[idx] * (m - rank)
        running_max = max(running_max, candidate)
        adj[idx] = min(1.0, running_max)
    return adj


def holm_family_status(p_values_by_hypothesis: dict,
                       family=HOLM_FAMILY) -> dict:
    """Assess whether the primary Holm family can be declared.

    Returns {"status", "adjusted", "missing"}. If any family member
    is missing (in particular the cross-fitted primary H2, which
    is NOT_RUN until N8), the status is PENDING_N8 and no
    family-wide conclusion is produced — the adjusted values are
    returned only for the available subset, labelled as partial.
    """
    missing = [h for h in family if h not in p_values_by_hypothesis
               or p_values_by_hypothesis[h] is None]
    present = {h: p_values_by_hypothesis[h] for h in family
               if h in p_values_by_hypothesis
               and p_values_by_hypothesis[h] is not None}
    if missing:
        return {
            "status": "PENDING_N8",
            "missing": missing,
            "adjusted": None,
            "note": ("final primary Holm family cannot be declared: "
                     f"missing {missing}; fixed-split H2 must not be "
                     "substituted for the cross-fitted primary H2"),
        }
    ordered = [present[h] for h in family]
    adjusted = holm_adjust(ordered)
    return {
        "status": "DECLARED",
        "missing": [],
        "adjusted": dict(zip(family, adjusted)),
        "note": "primary Holm family complete (H1, H2, H3a)",
    }


def noninferiority_p_bootstrap(boot_diffs, margin: float = -0.02):
    """Bootstrap non-inferiority p-value for H0: delta <= margin.

    p = fraction of bootstrap replicates at or below the null
    boundary (margin). The boundary is the margin, not zero.
    Returns None when there are no valid replicates. The smallest
    reportable value is 1/n (never literally 0.0).

    Status: LOCKED (SAP 2026-12-08, decision c — the H3a
    hypothesis-level p-value is this non-inferiority p at the
    margin). The margin itself (-0.02) IS locked from the proposal.
    """
    diffs = [d for d in boot_diffs if d is not None]
    if not diffs:
        return None
    n_le = sum(1 for d in diffs if d <= margin)
    if n_le == 0:
        return 1.0 / len(diffs)
    return n_le / len(diffs)


def noninferiority_decision(point_estimate: float, ci_low: float,
                            margin: float = -0.02) -> dict:
    """Non-inferiority decision from the point estimate and the
    lower confidence limit: non-inferiority holds iff the lower
    limit exceeds the margin. This is the CI-based criterion; the
    p-value criterion (above) must agree before H3a is declared
    supported, and the retention leg must also hold (SAP decision
    (a), LOCKED 2026-12-08: retention CI lower limit >= 0)."""
    if point_estimate is None or ci_low is None:
        return {"decision": "UNDEFINED",
                "reason": "missing point estimate or CI"}
    supported = ci_low > margin
    return {
        "decision": "NON_INFERIOR" if supported else "NOT_NON_INFERIOR",
        "margin": margin,
        "ci_low": ci_low,
        "point_estimate": point_estimate,
        "reason": (f"CI lower limit {ci_low} "
                   f"{'>' if supported else '<='} margin {margin}"),
    }
