"""T49-T54 — Paired-objective corrections (N7.11A Category 6)."""

import pytest

from utils import metrics


def _items():
    """One (cluster, answer) group with S + two X orders, plus a
    second group with S + one X."""
    return [
        {"item_id": "c1-yes-S", "cluster_id": "c1",
         "proposed_answer": "yes", "condition": "S", "q": 0.70},
        {"item_id": "c1-yes-X1", "cluster_id": "c1",
         "proposed_answer": "yes", "condition": "X", "q": 0.30},
        {"item_id": "c1-yes-X2", "cluster_id": "c1",
         "proposed_answer": "yes", "condition": "X", "q": 0.60},
        {"item_id": "c1-no-S", "cluster_id": "c1",
         "proposed_answer": "no", "condition": "S", "q": 0.80},
        {"item_id": "c1-no-X", "cluster_id": "c1",
         "proposed_answer": "no", "condition": "X", "q": 0.50},
    ]


# T49 — Both X orders included in corrected objective.
def test_t49_both_x_orders_included():
    obj = metrics.paired_objective(_items(), mode="both_orders")
    # Pairs: (S .70, X .30) -> hinge 0; (S .70, X .60) -> 0.10;
    # (S .80, X .50) -> 0. Hinge mean = 0.10/3.
    assert obj["n_pairs"] == 3
    assert obj["hinge"] == pytest.approx(0.10 / 3)
    legacy = metrics.paired_objective(_items(), mode="legacy")
    assert legacy["n_pairs"] == 2  # one X order overwritten


# T50 — X-order permutation does not alter corrected objective.
def test_t50_x_order_permutation_invariant():
    items = _items()
    forward = metrics.paired_objective(items, mode="both_orders")
    reversed_items = list(reversed(items))
    backward = metrics.paired_objective(reversed_items,
                                        mode="both_orders")
    assert forward["objective"] == pytest.approx(backward["objective"])
    assert forward["hinge"] == pytest.approx(backward["hinge"])
    # Legacy mode is NOT permutation-invariant (the overwrite picks
    # the last X in input order) — that is the defect, recorded.
    legacy_fwd = metrics.paired_objective(items, mode="legacy")
    legacy_bwd = metrics.paired_objective(reversed_items, mode="legacy")
    assert legacy_fwd["hinge"] != pytest.approx(legacy_bwd["hinge"])


# T51 — Duplicated bootstrap clusters retain hinge multiplicity.
def test_t51_duplicated_clusters_retain_hinge_multiplicity():
    stats = metrics.paired_objective_sufficient_stats(
        _items(), mode="both_orders")
    once = metrics.paired_objective_from_stats(stats, ["c1"])
    twice = metrics.paired_objective_from_stats(stats, ["c1", "c1"])
    # Same mean (duplication scales numerator and denominator
    # together), but the pair count doubles — multiplicity is
    # preserved in the aggregation, not collapsed.
    assert twice["n_pairs"] == 2 * once["n_pairs"]
    assert twice["n_items"] == 2 * once["n_items"]
    assert twice["objective"] == pytest.approx(once["objective"])
    # The legacy defect path collapses the duplicate instead.
    resampled = _items() + _items()
    legacy = metrics.legacy_paired_objective_from_resample(
        _items(), resampled)
    assert legacy["n_pairs"] == 2  # collapsed, not 4
    assert legacy["n_items"] == 10  # Brier counts every item


# T52 — Direct and sufficient-statistic objectives agree.
def test_t52_direct_and_sufficient_statistics_agree():
    items = _items()
    for mode in ("legacy", "multiplicity_corrected", "both_orders"):
        direct = metrics.paired_objective(items, mode=mode)
        stats = metrics.paired_objective_sufficient_stats(items, mode)
        via_stats = metrics.paired_objective_from_stats(
            stats, list(stats.keys()))
        assert direct["objective"] == pytest.approx(
            via_stats["objective"])
        assert direct["brier"] == pytest.approx(via_stats["brier"])
        assert direct["hinge"] == pytest.approx(via_stats["hinge"])
        assert direct["n_pairs"] == via_stats["n_pairs"]


# T53 — Brier and hinge denominators separately verified.
def test_t53_brier_hinge_denominators_separate():
    items = _items()
    obj = metrics.paired_objective(items, mode="both_orders")
    assert obj["n_items"] == 5  # all canonical items
    assert obj["n_pairs"] == 3  # matched S-X comparisons
    # Brier: S items y=1, others y=0.
    expected_brier = ((0.70 - 1) ** 2 + (0.30) ** 2 + (0.60) ** 2
                      + (0.80 - 1) ** 2 + (0.50) ** 2) / 5
    assert obj["brier"] == pytest.approx(expected_brier)


# T54 — Missing required item score raises an error.
def test_t54_missing_item_score_raises():
    items = [{"item_id": "x", "cluster_id": "c1",
              "proposed_answer": "yes", "condition": "S"}]  # no "q"
    with pytest.raises(KeyError):
        metrics.paired_objective(items, mode="both_orders")
