"""Shared helpers for the N9 test suite (protocol §15, T9-01–T9-35).

Not collected as tests (no test_ prefix). Real-data helpers skip
when the local Phase 1 caches are absent; synthetic helpers build
N9-format cluster dicts (the :func:`utils.risk_diagnostics.
build_n9_clusters` output shape) directly.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
LOCAL_CACHE_DIR = Path.home() / "workspace" / ".n7-work" / "phase1_cache"

sys.path.insert(0, str(REPO_ROOT))

CONDITIONS = ["S", "C", "X", "X", "I0",
              "S", "C", "X", "X", "I0"]
POLARITIES = ["yes"] * 5 + ["no"] * 5


def build_n9_cluster_dict(cid, policy_scores, is_supported=None,
                          condition=None, polarity=None, a=None,
                          b=None, D=None, s=None, V=None,
                          n_unique_sources=None, k=None,
                          original_split="cal", group="General"):
    """Build one N9-format cluster dict from explicit arrays.

    ``policy_scores`` maps policy name -> list of 10 floats.
    Arrays default to formula-neutral values when omitted
    (``a``/``b``/``D``/``s`` zeros, ``V`` ``"I"``,
    ``n_unique_sources`` ones). Crossfit-compatible keys
    (``q_mrv``, ``q_simple``, ``z``, ``s_scores``) are derived
    from the ``mrv`` / ``simple_a_1mb`` policy scores so the
    cluster also works with :mod:`utils.crossfit`.
    """
    n = len(next(iter(policy_scores.values())))
    is_supported = (list(is_supported) if is_supported is not None
                    else [c == "S" for c in
                          (condition or CONDITIONS[:n])])
    condition = list(condition) if condition is not None \
        else CONDITIONS[:n]
    polarity = list(polarity) if polarity is not None \
        else POLARITIES[:n]
    a = list(a) if a is not None else [0.0] * n
    b = list(b) if b is not None else [0.0] * n
    D = list(D) if D is not None else [0.0] * n
    s = list(s) if s is not None else [0.0] * n
    V = list(V) if V is not None else ["I"] * n
    n_unique = (list(n_unique_sources)
                if n_unique_sources is not None else [1] * n)
    scores = {p: [float(v) for v in vals]
              for p, vals in policy_scores.items()}
    q_mrv = scores.get("mrv", [0.0] * n)
    q_simple = scores.get("simple_a_1mb", [0.0] * n)
    cluster = {
        "cluster_id": str(cid),
        "original_split": original_split,
        "group": group,
        "item_ids": [f"{cid}_i{i}" for i in range(n)],
        "condition": condition,
        "polarity": polarity,
        "q_mrv": list(q_mrv),
        "q_simple": list(q_simple),
        "is_supported": is_supported,
        "z": {
            "mrv": max(v for v, sup in zip(q_mrv, is_supported)
                       if not sup),
            "simple_a_1mb": max(
                v for v, sup in zip(q_simple, is_supported)
                if not sup),
        },
        "s_scores": {
            "mrv": [v for v, sup in zip(q_mrv, is_supported) if sup],
            "simple_a_1mb": [v for v, sup in
                             zip(q_simple, is_supported) if sup],
        },
        "n_items": n,
        "n_s": sum(1 for sup in is_supported if sup),
        "n_nons": sum(1 for sup in is_supported if not sup),
        "eligible": True,
        "a": [float(v) for v in a],
        "b": [float(v) for v in b],
        "D": [float(v) for v in D],
        "s": [float(v) for v in s],
        "V": [str(x) for x in V],
        "n_unique_sources": [int(v) for v in n_unique],
        "policy_scores": scores,
        "z_by_policy": {
            p: max(v for v, sup in zip(vals, is_supported)
                   if not sup)
            for p, vals in scores.items()
        },
        "s_items_by_policy": {
            p: [v for v, sup in zip(vals, is_supported) if sup]
            for p, vals in scores.items()
        },
    }
    if k is not None:
        cluster["k"] = [float(v) for v in k]
    return cluster


def _frozen_verdict(a: float, b: float, tau0: float = 0.4,
                    tau_x: float = 0.7) -> str:
    """Frozen verdict rule (protocol §7.1)."""
    h = max(a, b)
    if h < tau0:
        return "I"
    if min(a, b) >= tau_x:
        return "X"
    if a > b:
        return "S"
    if b > a:
        return "C"
    return "I"


def n9_cluster_from_ab(cid, a, b, D=None, n_unique_sources=None,
                       condition=None, polarity=None,
                       original_split="cal", group="General"):
    """Build one formula-consistent N9 cluster from a/b arrays.

    ``V``, ``s``, ``q``, ``q_simple`` and ``a_gated`` are computed
    from the frozen rule (``eta=0``, ``zeta=1``, ``tau0=0.4``,
    ``tau_x=0.7``): ``s = a*(1-b)*(1-D)``, ``q = s`` if ``V=="S"``
    else ``0``, ``q_simple = a*(1-b)``, ``a_gated = a`` if
    ``V=="S"`` else ``0``. ``D`` defaults to ``0.0``;
    ``n_unique_sources`` defaults to 1 when ``D == 0`` else 2.
    """
    a = [float(v) for v in a]
    b = [float(v) for v in b]
    n = len(a)
    D = [0.0] * n if D is None else [float(v) for v in D]
    if n_unique_sources is None:
        n_unique_sources = [1 if d == 0.0 else 2 for d in D]
    V = [_frozen_verdict(av, bv) for av, bv in zip(a, b)]
    s = [av * (1.0 - bv) * (1.0 - dv)
         for av, bv, dv in zip(a, b, D)]
    q = [sv if vv == "S" else 0.0 for sv, vv in zip(s, V)]
    q_simple = [av * (1.0 - bv) for av, bv in zip(a, b)]
    a_gated = [av if vv == "S" else 0.0 for av, vv in zip(a, V)]
    return build_n9_cluster_dict(
        cid,
        {"mrv": q, "simple_a_1mb": q_simple, "continuous_s": s,
         "a_gated": a_gated},
        condition=condition, polarity=polarity, a=a, b=b, D=D,
        s=s, V=V, n_unique_sources=n_unique_sources,
        original_split=original_split, group=group)


def n9_synthetic_clusters(n_clusters: int = 12, seed: int = 20261207,
                          splits=None, scores_by_policy=None):
    """Build N9-format cluster dicts with deterministic synthetic
    scores.

    ``splits`` is a list of split labels (one per cluster, default
    all ``'cal'``). By default clusters are formula-consistent:
    ``a``/``b`` are sampled, ``D`` is 0 for single-source items,
    and ``V``/``s``/``q``/``q_simple``/``a_gated`` follow the
    frozen rule via :func:`n9_cluster_from_ab`. ``scores_by_policy``
    optionally overrides per-policy scores: a dict
    ``{policy: [per-cluster lists of 10 floats]}``; the ``a``/``b``/
    ``D``/``s``/``V`` arrays stay formula-generated in that case.
    S items sit at indices 0 and 5 (one per polarity half).
    """
    import numpy as np

    rng = np.random.default_rng(seed)
    splits = splits or ["cal"] * n_clusters
    clusters = {}
    for i in range(n_clusters):
        a = rng.random(10).tolist()
        b = rng.random(10).tolist()
        n_unique = rng.integers(1, 3, size=10).tolist()
        D = [0.0 if u == 1 else float(rng.random() * 0.5)
             for u in n_unique]
        cl = n9_cluster_from_ab(
            f"C{i:03d}", a, b, D=D, n_unique_sources=n_unique,
            original_split=splits[i])
        if scores_by_policy is not None:
            override = {}
            for policy, per_cluster in scores_by_policy.items():
                override[policy] = [float(v)
                                    for v in per_cluster[i]]
            merged = dict(cl["policy_scores"])
            merged.update(override)
            cl["policy_scores"] = merged
            if "mrv" in override:
                cl["q_mrv"] = list(override["mrv"])
                cl["s_scores"]["mrv"] = [
                    v for v, sup in zip(override["mrv"],
                                        cl["is_supported"]) if sup]
                cl["z"]["mrv"] = max(
                    v for v, sup in zip(override["mrv"],
                                        cl["is_supported"])
                    if not sup)
            if "simple_a_1mb" in override:
                cl["q_simple"] = list(override["simple_a_1mb"])
                cl["s_scores"]["simple_a_1mb"] = [
                    v for v, sup in
                    zip(override["simple_a_1mb"],
                        cl["is_supported"]) if sup]
                cl["z"]["simple_a_1mb"] = max(
                    v for v, sup in zip(override["simple_a_1mb"],
                                        cl["is_supported"])
                    if not sup)
            cl["z_by_policy"] = {
                p: max(v for v, sup in zip(vals, cl["is_supported"])
                       if not sup)
                for p, vals in merged.items()
            }
            cl["s_items_by_policy"] = {
                p: [v for v, sup in zip(vals, cl["is_supported"])
                    if sup]
                for p, vals in merged.items()
            }
        clusters[f"C{i:03d}"] = cl
    return clusters


def load_n9_profiles():
    """Load the local Phase 1 profile cache (read-only).

    Skips when absent — the test suite must not download anything.
    Split labels are lowercased at the load boundary, like the N8
    helpers.
    """
    profiles = LOCAL_CACHE_DIR / "hc_item_profiles.parquet"
    if not profiles.is_file():
        pytest.skip("local Phase 1 caches absent "
                    f"({LOCAL_CACHE_DIR})")
    import pandas as pd

    prof = pd.read_parquet(profiles)
    prof["split"] = prof["split"].astype(str).str.lower()
    return prof


def load_n9_clusters():
    """Load the local caches read-only and build N9 clusters.

    Skips when the caches are absent (mirror
    ``tests.n8_helpers.real_cache_frames``). Returns the dict
    from :func:`utils.risk_diagnostics.build_n9_clusters`.
    """
    from utils import risk_diagnostics as rd

    prof = load_n9_profiles()
    return rd.build_n9_clusters(prof)
