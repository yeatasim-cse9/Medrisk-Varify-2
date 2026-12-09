"""Shared helpers for the N8 test suite (protocol §9, T01–T63).

Not collected as tests (no test_ prefix). Real-data helpers skip
when the local Phase 1 caches are absent; synthetic helpers build
crossfit-format clusters directly.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
LOCAL_CACHE_DIR = Path.home() / "workspace" / ".n7-work" / "phase1_cache"

sys.path.insert(0, str(REPO_ROOT))


def load_script_module():
    """Load scripts/08_crossfit_certification.py as a module
    (the script name starts with a digit, so it cannot be
    imported normally)."""
    path = REPO_ROOT / "scripts" / "08_crossfit_certification.py"
    spec = importlib.util.spec_from_file_location("n8_script", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def real_cache_frames():
    """Load the local Phase 1 caches (read-only reference copies
    from the N7 work dir). Skips when they are absent — the test
    suite must not download anything."""
    profiles = LOCAL_CACHE_DIR / "hc_item_profiles.parquet"
    e1 = LOCAL_CACHE_DIR / "e1_mei_scores.parquet"
    if not profiles.is_file() or not e1.is_file():
        pytest.skip("local Phase 1 caches absent "
                    f"({LOCAL_CACHE_DIR})")
    import pandas as pd

    prof = pd.read_parquet(profiles)
    e1f = pd.read_parquet(e1)
    prof["split"] = prof["split"].astype(str).str.lower()
    e1f["split"] = e1f["split"].astype(str).str.lower()
    return prof, e1f


def real_e3_frame():
    """Load the local e3 native-scores cache (read-only reference
    copy from the N7 work dir), lowercased at the load boundary
    like the script. Skips when absent — the test suite must not
    download anything. Used by the H3a repair tests (T64)."""
    path = LOCAL_CACHE_DIR / "e3_native_scores.parquet"
    if not path.is_file():
        pytest.skip("local e3 cache absent "
                    f"({LOCAL_CACHE_DIR})")
    import pandas as pd

    e3 = pd.read_parquet(path)
    e3["split"] = e3["split"].astype(str).str.lower()
    e3["dataset"] = e3["dataset"].astype(str).str.lower()
    return e3


def synthetic_clusters(n_clusters: int = 12, seed: int = 20261207,
                       splits=None, q_mrv=None, q_simple=None):
    """Build crossfit-format cluster dicts with deterministic
    synthetic scores. ``splits`` is a list of split labels (one
    per cluster, default all 'cal'). Scores are uniform in [0,1]
    unless explicit q arrays are given (list per cluster of 10
    values, S items first in each polarity half — see
    crossfit.build_canonical_clusters ordering: rows are kept in
    frame order; this builder places the 2 S items at indices
    0 and 5)."""
    import numpy as np

    from utils import crossfit as xf

    rng = np.random.default_rng(seed)
    splits = splits or ["cal"] * n_clusters
    clusters = {}
    for i in range(n_clusters):
        if q_mrv is not None:
            qm = list(q_mrv[i])
            qs = list(q_simple[i])
        else:
            qm = rng.random(10).tolist()
            qs = rng.random(10).tolist()
        is_supported = [True, False, False, False, False,
                        True, False, False, False, False]
        clusters[f"C{i:03d}"] = {
            "cluster_id": f"C{i:03d}",
            "original_split": splits[i],
            "group": "General",
            "item_ids": [f"syn:{i}:{j}" for j in range(10)],
            "condition": ["S", "C", "X", "X", "I0",
                          "S", "C", "X", "X", "I0"],
            "polarity": ["yes"] * 5 + ["no"] * 5,
            "q_mrv": qm,
            "q_simple": qs,
            "is_supported": is_supported,
            "z": {
                "mrv": max(q for q, s in zip(qm, is_supported)
                           if not s),
                "simple_a_1mb": max(q for q, s in zip(qs, is_supported)
                                    if not s),
            },
            "s_scores": {
                "mrv": [q for q, s in zip(qm, is_supported) if s],
                "simple_a_1mb": [q for q, s in zip(qs, is_supported)
                                 if s],
            },
            "n_items": 10,
            "n_s": 2,
            "n_nons": 8,
            "eligible": True,
        }
    return clusters
