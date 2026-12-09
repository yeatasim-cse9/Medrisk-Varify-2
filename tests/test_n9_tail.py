"""N9 tail / separation tests (protocol §15, T9-28).

T9-28 paired item overlap distinct from equal counts; plus
cluster-margin, score-distribution and AP/AUROC sanity tests on
synthetic clusters (protocol §8).
"""

import pytest
from sklearn.metrics import average_precision_score, roc_auc_score

from tests.n9_helpers import build_n9_cluster_dict, n9_synthetic_clusters
from utils import risk_diagnostics as rd


def _overlap_clusters():
    """4 clusters; mrv accepts items {0, 5} per cluster, simple
    accepts items {1, 6} per cluster — equal counts, disjoint IDs.
    """
    clusters = {}
    for i in range(4):
        mrv = [0.9, 0.1, 0.1, 0.1, 0.1, 0.9, 0.1, 0.1, 0.1, 0.1]
        simple = [0.1, 0.9, 0.1, 0.1, 0.1, 0.1, 0.9, 0.1, 0.1, 0.1]
        clusters[f"O{i:03d}"] = build_n9_cluster_dict(
            f"O{i:03d}",
            {"mrv": list(mrv), "simple_a_1mb": list(simple),
             "continuous_s": list(mrv), "a_gated": list(mrv)})
    return clusters


# T9-28: paired item overlap is distinct from equal counts.
def test_t9_28_paired_overlap_distinct_from_equal_counts():
    clusters = _overlap_clusters()
    folds = [sorted(clusters)[:2], sorted(clusters)[2:3],
             sorted(clusters)[3:]]
    registry = {"folds": folds}
    thresholds = {"mrv": 0.5, "simple_a_1mb": 0.5}
    out = rd.policy_overlap("SYNTH", registry, clusters, "mrv",
                            "simple_a_1mb", thresholds)
    assert out["n_accepted_a"] == 8
    assert out["n_accepted_b"] == 8
    assert out["n_accepted_a"] == out["n_accepted_b"]
    assert out["symmetric_difference_size"] == 16
    assert out["n_overlap"] == 0
    assert out["overlap_S"] == 0
    assert out["overlap_nonS"] == 0
    assert out["jaccard"] == pytest.approx(0.0)


def test_t9_28_overlap_jaccard_none_when_union_empty():
    clusters = _overlap_clusters()
    folds = [sorted(clusters)[:2], sorted(clusters)[2:3],
             sorted(clusters)[3:]]
    out = rd.policy_overlap("SYNTH", {"folds": folds}, clusters,
                            "mrv", "simple_a_1mb",
                            {"mrv": 1.0, "simple_a_1mb": 1.0})
    assert out["n_accepted_a"] == 0
    assert out["n_accepted_b"] == 0
    assert out["symmetric_difference_size"] == 0
    assert out["jaccard"] is None


def test_t9_28_overlap_identical_policies_full():
    clusters = _overlap_clusters()
    folds = [sorted(clusters)[:2], sorted(clusters)[2:3],
             sorted(clusters)[3:]]
    out = rd.policy_overlap("SYNTH", {"folds": folds}, clusters,
                            "mrv", "mrv", {"mrv": 0.5})
    assert out["symmetric_difference_size"] == 0
    assert out["jaccard"] == pytest.approx(1.0)
    assert out["n_overlap"] == out["n_accepted_a"] == 8


def test_score_distribution_known_values():
    dist = rd.score_distribution([0.0, 0.5, 1.0, 1.0, 0.25])
    assert dist["n"] == 5
    assert dist["n_zero"] == 1
    assert dist["n_unique"] == 4
    assert dist["mean"] == pytest.approx(0.55)
    assert dist["median"] == pytest.approx(0.5)
    assert dist["q05"] == pytest.approx(0.05)
    assert dist["q25"] == pytest.approx(0.25)
    assert dist["q75"] == pytest.approx(1.0)
    assert dist["q90"] == pytest.approx(1.0)
    assert dist["q95"] == pytest.approx(1.0)
    assert dist["q99"] == pytest.approx(1.0)
    assert dist["min"] == pytest.approx(0.0)
    assert dist["max"] == pytest.approx(1.0)


def test_score_distribution_empty():
    dist = rd.score_distribution([])
    assert dist["n"] == 0
    assert dist["mean"] is None
    assert dist["min"] is None


def test_cluster_margins_known_values():
    scores = [0.9, 0.4, 0.8, 0.7, 0.6, 0.5, 0.3, 0.2, 0.1, 0.0]
    cl = build_n9_cluster_dict(
        "M000",
        {"mrv": list(scores), "simple_a_1mb": list(scores),
         "continuous_s": list(scores), "a_gated": list(scores)})
    margins = rd.cluster_margins(cl, "mrv")
    assert margins["Z"] == pytest.approx(0.8)
    assert margins["Smin"] == pytest.approx(0.5)
    assert margins["Smax"] == pytest.approx(0.9)
    assert margins["Smean"] == pytest.approx(0.7)
    assert margins["margins"] == pytest.approx([0.1, -0.3])
    assert margins["n_positive_margins"] == 1
    assert margins["any_positive"] is True
    assert margins["both_positive"] is False
    assert margins["none_positive"] is False
    assert margins["n_s_gt_z"] == 1


def test_cluster_margins_both_positive_and_none():
    both = build_n9_cluster_dict(
        "M001",
        {"mrv": [0.9, 0.1, 0.1, 0.1, 0.1, 0.85, 0.1, 0.1, 0.1,
                 0.1]})
    m = rd.cluster_margins(both, "mrv")
    assert m["both_positive"] is True
    assert m["any_positive"] is True
    assert m["none_positive"] is False
    none = build_n9_cluster_dict(
        "M002",
        {"mrv": [0.1, 0.05, 0.9, 0.9, 0.9, 0.05, 0.9, 0.9, 0.9,
                 0.9]})
    m2 = rd.cluster_margins(none, "mrv")
    assert m2["none_positive"] is True
    assert m2["any_positive"] is False
    assert m2["n_s_gt_z"] == 0


def test_ap_auroc_perfect_and_tied_match_sklearn():
    scores = [0.9, 0.8, 0.1, 0.2]
    labels = [1, 1, 0, 0]
    out = rd.ap_auroc(scores, labels)
    assert out["AP"] == pytest.approx(1.0)
    assert out["AUROC"] == pytest.approx(1.0)
    assert out["AP"] == pytest.approx(
        average_precision_score(labels, scores))
    assert out["AUROC"] == pytest.approx(
        roc_auc_score(labels, scores))
    # All-tied scores: AP = positive rate, AUROC = 0.5.
    tied = rd.ap_auroc([0.5, 0.5, 0.5, 0.5], [1, 0, 1, 0])
    assert tied["AP"] == pytest.approx(0.5)
    assert tied["AUROC"] == pytest.approx(0.5)
    assert tied["AP"] == pytest.approx(
        average_precision_score([1, 0, 1, 0], [0.5] * 4))
    # String condition labels: "S" is the positive class.
    str_out = rd.ap_auroc(
        [0.9, 0.8, 0.1, 0.2], ["S", "S", "C", "X"])
    assert str_out["AP"] == pytest.approx(1.0)
    assert str_out["n_pos"] == 2
    assert str_out["n_neg"] == 2


def test_ap_auroc_undefined_without_both_classes():
    out = rd.ap_auroc([0.9, 0.8], [1, 1])
    assert out["AP"] is not None  # AP defined with positives only
    assert out["AUROC"] is None
    out2 = rd.ap_auroc([0.9, 0.8], [0, 0])
    assert out2["AP"] is None
    assert out2["AUROC"] is None


def test_risk_utility_curve_descriptive_oracle():
    clusters = n9_synthetic_clusters(12)
    folds = [sorted(clusters)[:4], sorted(clusters)[4:8],
             sorted(clusters)[8:]]
    rows = rd.risk_utility_curve("SYNTH", {"folds": folds},
                                 clusters, "mrv")
    assert rows[0]["threshold"] == pytest.approx(0.0)
    assert rows[-1]["threshold"] == pytest.approx(1.0)
    grid = {round(i * 0.05, 10) for i in range(21)}
    assert grid <= {r["threshold"] for r in rows}
    for r in rows:
        assert r["curve_kind"] == "descriptive_oracle"
        assert r["U"] is not None
        assert 0.0 <= r["risk"] <= 1.0
        assert r["coverage"] is not None
    # Risk is nonincreasing as the threshold rises.
    risks = [r["risk"] for r in rows]
    assert all(b <= a + 1e-12
               for a, b in zip(risks, risks[1:]))
