"""N9 candidate policy machinery (protocol N9 §12).

The candidate is discussion-only and NOT preapproved: it may be
evaluated only after a separate registered amendment lock. The
gate in :func:`candidate_allowed` enforces that separation —
``allow_candidate`` must be ``True`` AND a non-empty
``candidate_amendment_sha`` must be present, otherwise the
candidate is refused with an explicit reason.

Candidate (single parameter-free proposal from the protocol):
``r = s * max(a-b, 0)`` with
``s = a*(1-b)*(1-eta*k)*(1-zeta*D)``. It retains boundedness and
is monotone nonincreasing as ``b`` and ``D`` increase for fixed
``a``. It penalizes weak net support but may also reduce S scores
and could fail when an incorrect non-S item has high ``a`` and
low ``b``; it is not known to improve rank separation.
"""

from __future__ import annotations

import math


def candidate_r(a: float, b: float, D: float, k: float,
                eta: float = 0.0, zeta: float = 1.0) -> float:
    """Margin-discounted continuous conflict profile.

    ``r = s * max(a-b, 0)`` with
    ``s = a*(1-b)*(1-eta*k)*(1-zeta*D)``. Inputs must satisfy
    ``a, b, D`` in ``[0, 1]`` and ``k >= 0``; anything else raises
    ``ValueError``.
    """
    for name, val in (("a", a), ("b", b), ("D", D)):
        if not math.isfinite(float(val)) or not (0.0 <= val <= 1.0):
            raise ValueError(
                f"candidate_r: {name}={val!r} must be in [0, 1]")
    if not math.isfinite(float(k)) or k < 0:
        raise ValueError(f"candidate_r: k={k!r} must be >= 0")
    s = (float(a) * (1.0 - float(b)) * (1.0 - float(eta) * float(k))
         * (1.0 - float(zeta) * float(D)))
    return float(s * max(float(a) - float(b), 0.0))


def candidate_r_gated(a: float, b: float, D: float, k: float,
                      verdict: str, eta: float = 0.0,
                      zeta: float = 1.0) -> float:
    """Candidate ``r`` with the original verdict veto retained:
    ``r`` if ``verdict == "S"`` else ``0.0``."""
    if verdict != "S":
        return 0.0
    return candidate_r(a, b, D, k, eta=eta, zeta=zeta)


def candidate_allowed(config) -> tuple:
    """Gate: is the candidate replay allowed under ``config``?

    Returns ``(allowed, reason)``. Allowed only when
    ``config.get("allow_candidate") is True`` AND
    ``config.get("candidate_amendment_sha")`` is a non-empty
    string (the registered amendment lock). Everything else is
    refused with an explicit reason.
    """
    if config is None:
        return (False, "no config supplied; candidate not allowed")
    if not isinstance(config, dict):
        return (False, "config is not a mapping; candidate not "
                "allowed")
    if config.get("allow_candidate") is not True:
        return (False, "allow_candidate is not True; candidate "
                "replay requires an explicit amendment lock")
    sha = config.get("candidate_amendment_sha")
    if not isinstance(sha, str) or not sha.strip():
        return (False, "candidate_amendment_sha is missing or "
                "empty; candidate replay requires a registered "
                "amendment SHA")
    return (True, "candidate allowed by registered amendment "
            f"{sha.strip()}")


def check_candidate_range_monotonicity(n_grid: int = 11) -> dict:
    """Range and monotonicity of ``r`` on a grid over a, b, D.

    Grid points are ``n_grid`` evenly spaced values in ``[0, 1]``
    per axis (``eta=0`` so ``k`` drops out, matching the frozen
    no-k setting). Checks ``r`` in ``[0, 1]`` everywhere,
    nonincreasing in ``b`` for fixed ``(a, D)``, and nonincreasing
    in ``D`` for fixed ``(a, b)``. Returns ``passed`` plus the
    worst violations (0.0 when none) and the observed range.
    """
    if n_grid < 2:
        raise ValueError("n_grid must be >= 2")
    grid = [i / (n_grid - 1) for i in range(n_grid)]
    worst_range = 0.0
    worst_b = 0.0
    worst_d = 0.0
    min_r, max_r = 1.0, 0.0
    values = {}
    for a in grid:
        for b in grid:
            for d in grid:
                r = candidate_r(a, b, d, 0.0)
                values[(a, b, d)] = r
                min_r, max_r = min(min_r, r), max(max_r, r)
                worst_range = max(worst_range, -min(0.0, r),
                                  max(0.0, r - 1.0))
    tol = 1e-12
    for a in grid:
        for d in grid:
            prev = None
            for b in grid:
                r = values[(a, b, d)]
                if prev is not None and r > prev + tol:
                    worst_b = max(worst_b, r - prev)
                prev = r
        for b in grid:
            prev = None
            for d in grid:
                r = values[(a, b, d)]
                if prev is not None and r > prev + tol:
                    worst_d = max(worst_d, r - prev)
                prev = r
    passed = (worst_range <= tol and worst_b <= tol
              and worst_d <= tol)
    return {"passed": passed,
            "n_grid": n_grid,
            "n_points": n_grid ** 3,
            "min_r": min_r,
            "max_r": max_r,
            "worst_range_violation": worst_range,
            "worst_b_violation": worst_b,
            "worst_D_violation": worst_d}
