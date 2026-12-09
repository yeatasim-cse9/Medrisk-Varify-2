"""N9 scope tests (protocol §15, T9-29, T9-30).

T9-29 X2 extension counts exclude I0/DUP and the scope is locked
by an explicit population parameter; T9-30 paired release /
rejection requires both X orders, uses strict > for S and <= for
X, has exact denominators, and is undefined when no S is released.
"""

import pandas as pd
import pytest

from tests.n8_helpers import real_cache_frames
from tests.n9_helpers import build_n9_cluster_dict
from utils import risk_diagnostics as rd


def _x2_frame():
    """X2 rows in C1 (yes x2, no x1) and C2 (no x1); I0 and DUP
    rows that must never contribute to the counts."""
    rows = [
        ("C1", "X2", "yes", "test"),
        ("C1", "X2", "yes", "test"),
        ("C1", "X2", "no", "test"),
        ("C2", "X2", "no", "test"),
        ("C1", "I0", "yes", "test"),
        ("C1", "I0", "no", "test"),
        ("C1", "DUP_NEG", "yes", "test"),
        ("C2", "DUP_POS", "no", "test"),
        ("C1", "X", "yes", "test"),
        ("C2", "C", "no", "test"),
    ]
    return pd.DataFrame(rows, columns=[
        "cluster_id", "condition", "proposed_answer", "split"])


# T9-29: X2 extension excludes I0/DUP; scope locked by explicit
# population parameter.
def test_t9_29_x2_counts_exclude_i0_dup_and_scope_locked():
    frame = _x2_frame()
    out = rd.count_x2_by_cluster(frame,
                                 population="original TEST only")
    assert out["n_x2_total"] == 4
    assert out["n_clusters_with_x2"] == 2
    assert out["by_cluster"] == {"C1": {"yes": 2, "no": 1},
                                 "C2": {"yes": 0, "no": 1}}
    assert out["by_polarity"] == {"yes": 2, "no": 2}
    # Split-label population filters rows before counting.
    out_test = rd.count_x2_by_cluster(frame, population=["test"])
    assert out_test["n_x2_total"] == 4
    out_dev = rd.count_x2_by_cluster(frame, population=["dev"])
    assert out_dev["n_x2_total"] == 0
    assert out_dev["n_clusters_with_x2"] == 0
    # Undefined scope is refused.
    with pytest.raises(ValueError):
        rd.count_x2_by_cluster(frame)
    with pytest.raises(ValueError):
        rd.count_x2_by_cluster(frame, population=None)
    with pytest.raises(ValueError):
        rd.count_x2_by_cluster(frame, population="")
    with pytest.raises(ValueError):
        rd.count_x2_by_cluster(frame, population="   ")
    with pytest.raises(ValueError):
        rd.count_x2_by_cluster(frame, population=[])


def test_t9_29_real_cache_x2_total():
    prof, _e1 = real_cache_frames()
    out = rd.count_x2_by_cluster(prof,
                                 population="original TEST only")
    assert out["n_x2_total"] == 134


def _paired_clusters():
    """C1: yes S 0.9 released, both yes X rejected; no S 0.6
    released, one no X above threshold. C2: both S exactly at the
    threshold (tie, not released). C3: both S released, all X
    exactly at the threshold (rejected, <=)."""
    c1 = build_n9_cluster_dict(
        "C1",
        {"mrv": [0.9, 0.1, 0.4, 0.3, 0.1, 0.6, 0.1, 0.7, 0.2,
                 0.1]})
    c2 = build_n9_cluster_dict(
        "C2",
        {"mrv": [0.5, 0.1, 0.1, 0.1, 0.1, 0.5, 0.1, 0.1, 0.1,
                 0.1]})
    c3 = build_n9_cluster_dict(
        "C3",
        {"mrv": [0.9, 0.1, 0.5, 0.5, 0.1, 0.9, 0.1, 0.5, 0.5,
                 0.1]})
    return {"C1": c1, "C2": c2, "C3": c3}


# T9-30: both X orders required; strict > for S, <= for X; exact
# denominators; undefined when no S released.
def test_t9_30_paired_release_rejection():
    clusters = _paired_clusters()
    thresholds = {"C1": 0.5, "C2": 0.5, "C3": 0.5}
    out = rd.paired_release_rejection(clusters, thresholds, "mrv")
    # C1: 4 pairs, 2 succeed (yes polarity only — the no X 0.7
    # breaks both no-polarity pairs). C2: 4 pairs, 0 succeed
    # (S ties at 0.5 are not released). C3: 4 pairs, 4 succeed
    # (X ties at 0.5 are rejected).
    assert out["n_pairs"] == 12
    assert out["n_success"] == 6
    assert out["success_rate"] == pytest.approx(6 / 12)
    assert out["n_s_released"] == 4  # C1 both S + C3 both S
    assert out["denominator_s_released"] == 8
    assert out["success_given_s_released"] == pytest.approx(6 / 8)
    assert out["undefined"] is False


def test_t9_30_undefined_when_no_s_released():
    clusters = _paired_clusters()
    out = rd.paired_release_rejection(
        {"C2": clusters["C2"]}, {"C2": 0.5}, "mrv")
    assert out["n_pairs"] == 4
    assert out["n_success"] == 0
    assert out["success_rate"] == pytest.approx(0.0)
    assert out["n_s_released"] == 0
    assert out["denominator_s_released"] == 0
    assert out["success_given_s_released"] is None
    assert out["undefined"] is True


def test_t9_30_boundary_ties():
    # X exactly at the threshold counts as rejected (<=);
    # S exactly at the threshold counts as not released (>).
    clusters = _paired_clusters()
    out = rd.paired_release_rejection(
        {"C3": clusters["C3"]}, {"C3": 0.5}, "mrv")
    assert out["n_pairs"] == 4
    assert out["n_success"] == 4
    assert out["success_rate"] == pytest.approx(1.0)
    with pytest.raises(ValueError):
        rd.paired_release_rejection(
            {"C3": clusters["C3"]}, {}, "mrv")  # missing threshold
