"""T19-T28 — Metric calculation (N7.11A Category 3)."""

import numpy as np
import pytest
from sklearn.metrics import (average_precision_score, f1_score,
                             roc_auc_score)

from utils import metrics


# T19 — Perfect binary classification produces F1 = 1.
def test_t19_perfect_binary_f1_is_one():
    out = metrics.binary_conflict_macro_f1(
        ["S", "C", "X", "I0", "X"], ["S", "C", "X", "I", "X"])
    assert out["macro_f1"] == pytest.approx(1.0)
    assert out["per_class"][1] == pytest.approx(1.0)
    assert out["per_class"][0] == pytest.approx(1.0)


# T20 — Binary confusion counts match manual calculation.
def test_t20_binary_confusion_counts_manual():
    # Gold: X, S, X, C ; Pred: X, X, S, C
    # Positive (conflict) class: tp=1 (first X), fp=1 (S->X),
    # fn=1 (X->S). Negative: tp=1 (C->C), fp=1 (X->S), fn=1 (S->X).
    out = metrics.binary_conflict_macro_f1(
        ["X", "S", "X", "C"], ["X", "X", "S", "C"])
    assert out["confusion"][1] == {"tp": 1, "fp": 1, "fn": 1}
    assert out["confusion"][0] == {"tp": 1, "fp": 1, "fn": 1}


# T21 — Four-state F1 matches manual calculation.
def test_t21_four_state_f1_manual():
    gold = ["S", "S", "C", "X", "X", "I0"]
    pred = ["S", "C", "C", "X", "S", "I"]
    out = metrics.four_state_macro_f1(gold, pred)
    # S: tp=1, fp=1, fn=1 -> 2/4 = 0.5
    assert out["per_class"]["S"] == pytest.approx(0.5)
    # C: tp=1, fp=1, fn=0 -> 2/3
    assert out["per_class"]["C"] == pytest.approx(2 / 3)
    # X: tp=1, fp=0, fn=1 -> 2/3
    assert out["per_class"]["X"] == pytest.approx(2 / 3)
    # I: tp=1, fp=0, fn=0 -> 1.0
    assert out["per_class"]["I"] == pytest.approx(1.0)
    assert out["macro_f1"] == pytest.approx(
        (0.5 + 2 / 3 + 2 / 3 + 1.0) / 4)


# T22 — Three-state F1 matches independent reference (sklearn).
def test_t22_three_way_f1_matches_sklearn():
    gold = ["SUPPORTS", "REFUTES", "NOT_ENOUGH_INFO", "SUPPORTS",
            "REFUTES", "SUPPORTS"]
    pred = ["SUPPORTS", "SUPPORTS", "NOT_ENOUGH_INFO", "REFUTES",
            "REFUTES", "SUPPORTS"]
    out = metrics.three_way_macro_f1(gold, pred)
    ref = f1_score(gold, pred, average="macro", zero_division=0)
    assert out["macro_f1"] == pytest.approx(ref)


# T23 — Missing predicted class handled consistently.
def test_t23_missing_predicted_class_consistent():
    # No item is ever predicted REFUTES (the MiniCheck limitation).
    gold = ["SUPPORTS", "REFUTES", "NOT_ENOUGH_INFO", "REFUTES"]
    pred = ["SUPPORTS", "SUPPORTS", "NOT_ENOUGH_INFO", "SUPPORTS"]
    out = metrics.three_way_macro_f1(gold, pred)
    assert out["per_class"]["REFUTES"] == pytest.approx(0.0)
    ref = f1_score(gold, pred, average="macro", zero_division=0)
    assert out["macro_f1"] == pytest.approx(ref)


# T24 — Perfect support ranking gives AP = 1.
def test_t24_perfect_ranking_ap_one():
    y = [1, 1, 0, 0]
    s = [0.9, 0.8, 0.3, 0.1]
    assert metrics.average_precision(y, s) == pytest.approx(1.0)
    assert metrics.average_precision(y, s) == pytest.approx(
        average_precision_score(y, s))


# T25 — Tied ranking handled according to registered rule.
def test_t25_tied_ranking_rule():
    # All scores tied: one threshold, AP equals the positive rate
    # (sklearn's threshold-grouped definition).
    y = [1, 0, 1, 0]
    s = [0.5, 0.5, 0.5, 0.5]
    assert metrics.average_precision(y, s) == pytest.approx(0.5)
    assert metrics.average_precision(y, s) == pytest.approx(
        average_precision_score(y, s))
    # AUROC with all ties is 0.5.
    assert metrics.auroc(y, s) == pytest.approx(0.5)


# T26 — Strict paired accuracy penalizes ties.
def test_t26_strict_paired_accuracy_penalizes_ties():
    pairs = [(0.8, 0.2), (0.0, 0.0), (0.3, 0.3), (0.1, 0.9)]
    out = metrics.strict_paired_accuracy(pairs)
    assert out["n_correct"] == 1
    assert out["n_tied"] == 2
    assert out["n_double_zero_ties"] == 1
    assert out["strict_paired_accuracy"] == pytest.approx(0.25)
    # Tie-excluded accuracy is a separate diagnostic, not the headline.
    assert out["tie_excluded_paired_accuracy"] == pytest.approx(0.5)


# T27 — Brier score matches manual calculation.
def test_t27_brier_manual():
    q = [0.9, 0.1, 0.6]
    y = [1, 0, 1]
    expected = ((0.1) ** 2 + (0.1) ** 2 + (0.4) ** 2) / 3
    assert metrics.brier_score(q, y) == pytest.approx(expected)


# T28 — Hinge loss matches manual calculation.
def test_t28_hinge_manual():
    assert metrics.hinge_loss(0.7, 0.3) == pytest.approx(0.0)
    assert metrics.hinge_loss(0.7, 0.6) == pytest.approx(0.1)
    assert metrics.hinge_loss(0.2, 0.9) == pytest.approx(0.9)
    # Margin is 0.20 by default.
    assert metrics.hinge_loss(0.5, 0.5) == pytest.approx(0.2)
