"""T11-T18 — Split and leakage validation (N7.11A Category 2).

Synthetic fixtures only; no real caches.
"""

import pandas as pd

from utils import cache_validation


def _profiles(rows):
    """Build a minimal profile frame from (cluster, split, answer,
    condition) tuples."""
    return pd.DataFrame([{
        "item_id": f"{c}_{a}_{cond}",
        "cluster_id": c, "split": s, "proposed_answer": a,
        "condition": cond,
    } for c, s, a, cond in rows])


def _canonical_cluster_rows(cluster, split, answers=("yes", "no")):
    rows = []
    for ans in answers:
        for cond in ("S", "C", "X", "X", "I0"):
            rows.append((cluster, split, ans, cond))
    return rows


# T11 — Overlapping DEV and CAL clusters detected.
def test_t11_dev_cal_overlap_detected():
    sets = {"dev": {"c1", "c2"}, "cal": {"c2", "c3"}, "test": {"c4"}}
    inter = cache_validation.check_split_overlap(sets)
    assert inter["cal_dev"] == {"c2"}
    assert inter["dev_test"] == set()


# T12 — Overlapping DEV and TEST clusters detected.
def test_t12_dev_test_overlap_detected():
    sets = {"dev": {"c1"}, "cal": {"c2"}, "test": {"c1", "c3"}}
    assert cache_validation.check_split_overlap(sets)["dev_test"] == {"c1"}


# T13 — Overlapping CAL and TEST clusters detected.
def test_t13_cal_test_overlap_detected():
    sets = {"dev": {"c1"}, "cal": {"c2"}, "test": {"c2"}}
    assert cache_validation.check_split_overlap(sets)["cal_test"] == {"c2"}


# T14 — Cluster with conflicting split labels rejected.
def test_t14_conflicting_split_labels_rejected():
    df = _profiles([("c1", "DEV", "yes", "S"),
                     ("c1", "TEST", "yes", "X")])
    rep = cache_validation.check_one_split_per_cluster(df)
    assert not rep["ok"]
    assert rep["bad_clusters"] == {"c1": 2}


# T15 — Invalid canonical item count rejected.
def test_t15_invalid_canonical_count_rejected():
    rows = _canonical_cluster_rows("c1", "TEST")[:-1]  # 9 items
    rep = cache_validation.check_canonical_composition(_profiles(rows))
    assert not rep["ok"]
    assert rep["bad_cluster_counts"] == {"c1": 9}


# T16 — X2 excluded from certification item set.
def test_t16_x2_excluded_from_certification():
    rows = _canonical_cluster_rows("c1", "TEST")
    rows.append(("c1", "TEST", "yes", "X2"))
    rows.append(("c1", "TEST", "no", "X2"))
    rep = cache_validation.check_canonical_composition(_profiles(rows))
    # X2 rows are ignored by the composition check (not canonical).
    assert rep["ok"]
    # But a frame that *includes* X2 as if canonical must not be
    # silently treated as part of the primary set: the caller must
    # filter first. Verify the filter is what keeps it out.
    df = _profiles(rows)
    canon = df[df["condition"].isin(["S", "C", "X", "I0"])]
    assert "X2" not in set(canon["condition"])


# T17 — Duplicate controls excluded from certification.
def test_t17_duplicate_controls_excluded():
    rows = _canonical_cluster_rows("c1", "TEST")
    df = _profiles(rows)
    # Duplicate-control rows carry a distinct condition label in
    # the Phase 1 cache; they are not S/C/X/I0.
    dup = pd.DataFrame([{"item_id": "c1_dup_1", "cluster_id": "c1",
                         "split": "TEST", "proposed_answer": "yes",
                         "condition": "DUP"}])
    df2 = pd.concat([df, dup], ignore_index=True)
    canon = df2[df2["condition"].isin(["S", "C", "X", "I0"])]
    assert len(canon) == 10
    assert cache_validation.check_canonical_composition(df2)["ok"]


# T18 — Inconsistent cross-cache split assignment detected.
def test_t18_inconsistent_cross_cache_split_detected():
    left = pd.DataFrame({"item_id": ["i1", "i2"],
                         "split": ["TEST", "TEST"]})
    right = pd.DataFrame({"item_id": ["i1", "i2"],
                          "split": ["TEST", "CAL"]})
    merged = left.merge(right, on="item_id", suffixes=("_a", "_b"))
    bad = merged[merged["split_a"] != merged["split_b"]]
    assert len(bad) == 1
    assert bad.iloc[0]["item_id"] == "i2"
