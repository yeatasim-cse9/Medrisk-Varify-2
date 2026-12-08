"""N7 metric definitions (E6 / N7.05, E7 / N7.09).

Implements the metric functions independently of the Phase 1
aggregate CSVs: aggregates are comparison references only, used
after recomputing metrics from prediction-level evidence.

Two rules govern every function here:
1. Legacy reproduction first: the original implementation,
   including its known defects, is reproduced exactly and labelled
   ``legacy``. Corrected versions are separate results.
2. Denominators are explicit: where a denominator is zero the
   metric is None (undefined), never silently 0.0 — except the
   per-class F1 convention documented in ``f1_score``.

Reference values below are the recorded Phase 1 numbers (from
results/e1_summary.csv, results/e3_summary.csv, results/n4_summary
.json, results/n5_summary.json, results/e2_e5_final.csv). They are
comparison targets for the reproduction ledger, NOT recomputed
results.
"""

from __future__ import annotations

import math

import numpy as np

HINGE_MARGIN = 0.20

# --- Recorded Phase 1 reference values (comparison targets) --------
E1_TEST_REFERENCE = {
    # system: (binary Macro-F1, four-state Macro-F1, paired objective)
    "mrv": (0.574645, 0.503079, 0.200995),
    "deberta": (0.530516, 0.506970, 0.368500),
    "joint_prior": (0.333333, 0.363438, 0.641031),
    "joint_raw": (0.333333, 0.187848, 0.608653),
    "simple": (None, None, 0.278045),
    "hard_gate": (None, None, 0.480418),
}
E3_TEST_REFERENCE = {
    "scifact": {"mrv": 0.647915, "deberta": 0.534112,
                "minicheck": 0.454695},
    "healthfc": {"mrv": 0.605838, "deberta": 0.505685,
                 "minicheck": 0.501589},
}
E4_REFERENCE = {
    "mrv": {"auprc": 0.564583, "auroc": 0.576678, "paired_acc": 0.253},
    "qwen_joint": {"auprc": 0.571527, "auroc": 0.597853,
                   "paired_acc": 0.600},
    "minicheck": {"auprc": 0.624328, "auroc": 0.650698,
                  "paired_acc": 0.659},
    "zero_tie_fraction": 0.658,
    "zero_tie_count": 658,
    "n_pairs": 1000,
}
E5_TEST_REFERENCE = {
    "frozen": 0.200995, "no_qualifier": 0.231647,
    "no_persistence": 0.280555, "hard_gate": 0.480418,
    "continuous": 0.183251,
}
E5_DEV_REFERENCE = {
    "frozen": 0.151680, "no_qualifier": 0.170257,
    "no_persistence": 0.219903, "hard_gate": 0.373081,
    "continuous": 0.144328,
}
E2_POOLED_REFERENCE = {
    # (dataset, policy): (mean retention, empirical cluster risk)
    ("scifact", "mrv"): (0.436544, 0.083333),
    ("scifact", "deberta"): (0.382263, 0.053030),
    ("healthfc", "mrv"): (0.735294, 0.083333),
    ("healthfc", "deberta"): (0.544118, 0.128205),
    ("healthcontradict", "mrv"): (0.0, 0.0),
    ("healthcontradict", "simple"): (0.0, 0.0),
}
H2_GUIDE_REFERENCE = {"point": 0.0, "ci_low": -0.24, "ci_high": 0.24,
                      "p_value": 1.0}

FROZEN_PARAMETERS = {"beta": 0.0, "gamma": 0.25, "tau_0": 0.4,
                     "tau_x": 0.7, "eta": 0.0, "zeta": 1.0}


# --- F1 --------------------------------------------------------------
def f1_score(tp: int, fp: int, fn: int) -> float:
    """Per-class F1. Convention: 0.0 when the class has no gold and
    no predicted items (tp+fp+fn == 0), matching sklearn
    zero_division=0. This convention is recorded, not hidden: the
    class is absent, so no evidence of discrimination exists."""
    denom = 2 * tp + fp + fn
    if denom == 0:
        return 0.0
    return 2.0 * tp / denom


def confusion_counts(y_true, y_pred, labels) -> dict:
    """Per-label (tp, fp, fn) counts."""
    y_true = list(y_true)
    y_pred = list(y_pred)
    out = {}
    for lab in labels:
        tp = sum(1 for t, p in zip(y_true, y_pred) if t == lab and p == lab)
        fp = sum(1 for t, p in zip(y_true, y_pred) if t != lab and p == lab)
        fn = sum(1 for t, p in zip(y_true, y_pred) if t == lab and p != lab)
        out[lab] = {"tp": tp, "fp": fp, "fn": fn}
    return out


def macro_f1(y_true, y_pred, labels) -> dict:
    """Macro-F1 over ``labels``. Returns {"macro_f1", "per_class",
    "confusion"}. Labels absent from both gold and prediction get
    F1 0.0 (see f1_score); the ledger records which labels those
    were via ``per_class``."""
    conf = confusion_counts(y_true, y_pred, labels)
    per = {lab: f1_score(c["tp"], c["fp"], c["fn"])
           for lab, c in conf.items()}
    macro = float(np.mean([per[lab] for lab in labels])) if labels else None
    return {"macro_f1": macro, "per_class": per, "confusion": conf}


def _norm_four_state(label: str) -> str:
    """Gold 'I0' and verdict 'I' both denote the indeterminate
    state; normalise to 'I'."""
    return "I" if label in ("I", "I0") else label


def binary_conflict_macro_f1(conditions, verdicts) -> dict:
    """Binary conflict-vs-single-stance Macro-F1 (E1).

    Positive class = conflict (X). Gold condition X is conflict;
    S/C/I0 are single-stance. Verdict X is conflict; anything else
    is single-stance. Returns the macro_f1 dict over labels
    (1, 0)."""
    y_true = [1 if _norm_four_state(c) == "X" else 0
              for c in conditions]
    y_pred = [1 if _norm_four_state(v) == "X" else 0
              for v in verdicts]
    return macro_f1(y_true, y_pred, [0, 1])


def four_state_macro_f1(conditions, verdicts) -> dict:
    """Four-state Macro-F1 over {S, C, X, I} (E1)."""
    y_true = [_norm_four_state(c) for c in conditions]
    y_pred = [_norm_four_state(v) for v in verdicts]
    return macro_f1(y_true, y_pred, ["S", "C", "X", "I"])


def three_way_macro_f1(gold, pred,
                       labels=("SUPPORTS", "REFUTES",
                               "NOT_ENOUGH_INFO")) -> dict:
    """Three-way native-label Macro-F1 (E3)."""
    return macro_f1(list(gold), list(pred), list(labels))


# --- Brier / hinge ---------------------------------------------------
def brier_score(scores, gold_binary) -> float:
    """Mean squared error between scores q and binary gold y."""
    scores = np.asarray(scores, dtype=float)
    gold = np.asarray(gold_binary, dtype=float)
    if len(scores) == 0:
        return None
    return float(np.mean((scores - gold) ** 2))


def hinge_loss(q_s: float, q_x: float, margin: float = HINGE_MARGIN) -> float:
    return float(max(0.0, margin - q_s + q_x))


# --- Paired objective (N7.09) ----------------------------------------
# Item record: dict with item_id, cluster_id, proposed_answer,
# condition (S/C/X/I0; X2 and duplicates excluded from the primary
# set), and q (score). The legacy defect (Phase 1, 02 lines
# 702-730): by_key[(cluster_id, proposed_answer)][condition] = q
# overwrites one X order with the other, and dict-keying collapses
# bootstrap multiplicity in the hinge term.

def _group_items(items):
    """Group items by (cluster_id, proposed_answer)."""
    groups = {}
    for it in items:
        if it["condition"] not in ("S", "C", "X", "I0"):
            continue
        groups.setdefault((it["cluster_id"], it["proposed_answer"]),
                          []).append(it)
    return groups


def paired_objective_sufficient_stats(items, mode: str) -> dict:
    """Per-cluster sufficient statistics for the paired objective.

    mode:
      "legacy" — one hinge pair per (cluster, answer) group that has
        both S and X; if two X orders exist, the LAST X in input
        order overwrites the first (the original defect, reproduced
        faithfully for legacy comparison).
      "multiplicity_corrected" — same pair set as legacy, but the
        statistics are per-cluster sums/counts, so bootstrap
        aggregation multiplies each cluster's contribution by its
        sampled multiplicity instead of collapsing it.
      "both_orders" — every (S, X) combination inside a group is a
        separate hinge pair; both X document orders are preserved.

    Returns {cluster_id: {"brier_sum", "brier_count", "hinge_sum",
    "hinge_pair_count"}}. Brier always counts every item once.
    """
    if mode not in ("legacy", "multiplicity_corrected", "both_orders"):
        raise ValueError(f"unknown paired-objective mode {mode!r}")
    stats = {}
    groups = _group_items(items)
    for (cluster_id, _answer), group in groups.items():
        st = stats.setdefault(cluster_id, {
            "brier_sum": 0.0, "brier_count": 0,
            "hinge_sum": 0.0, "hinge_pair_count": 0})
        s_items = [it for it in group if it["condition"] == "S"]
        x_items = [it for it in group if it["condition"] == "X"]
        for it in group:
            y = 1 if it["condition"] == "S" else 0
            st["brier_sum"] += (it["q"] - y) ** 2
            st["brier_count"] += 1
        if mode in ("legacy", "multiplicity_corrected"):
            if s_items and x_items:
                # Legacy overwrite: the last X in input order wins.
                st["hinge_sum"] += hinge_loss(s_items[0]["q"],
                                              x_items[-1]["q"])
                st["hinge_pair_count"] += 1
        else:  # both_orders
            for s_it in s_items:
                for x_it in x_items:
                    st["hinge_sum"] += hinge_loss(s_it["q"], x_it["q"])
                    st["hinge_pair_count"] += 1
    return stats


def paired_objective_from_stats(stats: dict,
                                cluster_ids_with_multiplicity) -> dict:
    """Aggregate sufficient statistics over a (possibly resampled)
    cluster list. Each occurrence of a cluster id contributes its
    full statistics once — this is what preserves bootstrap
    multiplicity (S2)."""
    brier_sum = brier_n = hinge_sum = hinge_n = 0.0
    for cid in cluster_ids_with_multiplicity:
        st = stats.get(cid)
        if st is None:
            continue
        brier_sum += st["brier_sum"]
        brier_n += st["brier_count"]
        hinge_sum += st["hinge_sum"]
        hinge_n += st["hinge_pair_count"]
    brier = brier_sum / brier_n if brier_n else None
    hinge = hinge_sum / hinge_n if hinge_n else 0.0
    return {
        "objective": (brier + hinge) if brier is not None else None,
        "brier": brier,
        "hinge": hinge,
        "n_items": int(brier_n),
        "n_pairs": int(hinge_n),
    }


def paired_objective(items, mode: str = "both_orders") -> dict:
    """Paired objective over ``items`` (each cluster once)."""
    stats = paired_objective_sufficient_stats(items, mode)
    return paired_objective_from_stats(stats, list(stats.keys()))


def legacy_paired_objective_from_resample(items, sampled_items) -> dict:
    """Reproduce the ORIGINAL bootstrap hinge defect: rebuild the
    (cluster, answer) -> condition dict from the resampled item
    list, so repeated bootstrap draws of the same cluster collapse
    to a single hinge contribution while Brier counts every drawn
    item. Used ONLY for legacy reproduction (N7.05/N7.09)."""
    return paired_objective(list(sampled_items), mode="legacy")


# --- Ranking metrics (E4) --------------------------------------------
def average_precision(y_true_binary, scores) -> float:
    """Average precision (sklearn-compatible definition): scores are
    grouped by distinct thresholds in descending order; at each
    threshold AP += (R_n - R_{n-1}) * P_n. Tied scores therefore
    contribute as a single threshold (all-tied scores give AP equal
    to the positive rate). Positive label = 1."""
    order = np.argsort(-np.asarray(scores, dtype=float), kind="stable")
    y = np.asarray(y_true_binary, dtype=int)[order]
    s = np.asarray(scores, dtype=float)[order]
    n_pos = int(y.sum())
    if n_pos == 0:
        return None
    tp = fp = 0
    prev_recall = 0.0
    ap = 0.0
    i = 0
    while i < len(y):
        j = i
        while j + 1 < len(y) and s[j + 1] == s[i]:
            j += 1
        group = y[i:j + 1]
        tp += int(group.sum())
        fp += int(len(group) - group.sum())
        precision = tp / (tp + fp)
        recall = tp / n_pos
        ap += (recall - prev_recall) * precision
        prev_recall = recall
        i = j + 1
    return float(ap)


def auroc(y_true_binary, scores) -> float:
    """AUROC via the Mann-Whitney U statistic (ties count 0.5)."""
    y = np.asarray(y_true_binary, dtype=int)
    s = np.asarray(scores, dtype=float)
    pos = s[y == 1]
    neg = s[y == 0]
    if len(pos) == 0 or len(neg) == 0:
        return None
    # Rank-based computation (average ranks for ties).
    order = np.argsort(s, kind="stable")
    ranks = np.empty(len(s), dtype=float)
    sorted_s = s[order]
    i = 0
    while i < len(s):
        j = i
        while j + 1 < len(s) and sorted_s[j + 1] == sorted_s[i]:
            j += 1
        ranks[order[i:j + 1]] = (i + j) / 2.0 + 1.0
        i = j + 1
    u = float(ranks[y == 1].sum() - len(pos) * (len(pos) + 1) / 2.0)
    return u / (len(pos) * len(neg))


def strict_paired_accuracy(pairs) -> dict:
    """Strict paired ranking accuracy (E4).

    ``pairs``: iterable of (score_truthful, score_hallucinated).
    Correct iff truthful > hallucinated; a tie (including 0.0 ==
    0.0) counts as a FAILURE, never as a success. Double-zero ties
    are reported separately (the N4 finding: 658/1000)."""
    n = len(pairs)
    correct = incorrect = tied = double_zero = 0
    for s_t, s_h in pairs:
        if s_t == 0.0 and s_h == 0.0:
            double_zero += 1
        if s_t > s_h:
            correct += 1
        elif s_t < s_h:
            incorrect += 1
        else:
            tied += 1
    return {
        "n_pairs": n,
        "n_correct": correct,
        "n_incorrect": incorrect,
        "n_tied": tied,
        "n_double_zero_ties": double_zero,
        "strict_paired_accuracy": (correct / n) if n else None,
        "tie_fraction": (tied / n) if n else None,
        "double_zero_tie_fraction": (double_zero / n) if n else None,
        "tie_excluded_paired_accuracy":
            (correct / (correct + incorrect))
            if (correct + incorrect) else None,
    }


def paired_score_differences(pairs) -> list:
    """s_truthful - s_hallucinated per pair (diagnostic)."""
    return [float(s_t - s_h) for s_t, s_h in pairs]


def round6(x):
    """Round to 6 decimals like the Phase 1 aggregates; None and
    non-finite values pass through as None."""
    if x is None:
        return None
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return round(v, 6) if math.isfinite(v) else None


# --- Profile primitives (E5 variant recomputation, N7.09) -----------
# Ported from Phase 1 scripts/02_stance_and_profile_cache.py
# (item_aggregates, profile_q) so E5 variants can be recomputed
# from cached window primitives without model inference.

def qualifier_weight(m: float, v: float, beta: float,
                     gamma: float) -> float:
    """w(u) = clip(1 - beta*v(u) - gamma*(1 - m(u)), 0, 1)."""
    return float(min(1.0, max(0.0, 1.0 - beta * v - gamma * (1.0 - m))))


def source_deletion_persistence(source_oppositions) -> float:
    """D(E): second-largest source-level opposition; 0.0 when fewer
    than two unique sources have opposition scores."""
    vals = sorted((float(x) for x in source_oppositions), reverse=True)
    return vals[1] if len(vals) >= 2 else 0.0


def item_aggregates(window_rows, beta: float, gamma: float):
    """Per-item (a, b, D) from window primitives.

    window_rows: dicts with source_id, m_u, v_u, e_u, o_u.
    a = max_u w(u)e(u); b = max_u w(u)o(u); D = second-largest
    source-level opposition (0 if fewer than two unique sources).
    """
    a = b = 0.0
    src_opp = {}
    for row in window_rows:
        w = qualifier_weight(row["m_u"], row["v_u"], beta, gamma)
        we = w * row["e_u"]
        wo = w * row["o_u"]
        a = max(a, we)
        b = max(b, wo)
        src = row["source_id"]
        src_opp[src] = max(src_opp.get(src, 0.0), wo)
    d = source_deletion_persistence(list(src_opp.values()))
    return a, b, d


def _k_penalty(a: float, b: float, eps: float = 1e-9) -> float:
    """k = |a-b| / (a+b+eps); 0 when both are ~0 (frozen eta=0 makes
    this structurally inactive in the frozen model — see N7.09)."""
    if a + b < eps:
        return 0.0
    return abs(a - b) / (a + b)


def profile_q(a: float, b: float, d: float, tau0: float, tau_x: float,
              eta: float, zeta: float):
    """(h, k, s, q, verdict) for the bounded profile (proposal
    §5.2, verbatim from Phase 1). q = s iff verdict == 'S' else 0.
    """
    h = max(a, b)
    k = _k_penalty(a, b)
    if h < tau0:
        verdict = "I"
    elif min(a, b) >= tau_x:
        verdict = "X"
    elif a > b:
        verdict = "S"
    elif b > a:
        verdict = "C"
    else:
        verdict = "I"
    s = a * (1.0 - b) * (1.0 - eta * k) * (1.0 - zeta * d)
    q = s if verdict == "S" else 0.0
    return h, k, s, q, verdict


def recompute_variant_scores(window_rows_by_item, profiles_by_id,
                             variant: str, frozen: dict):
    """Recompute per-item (q, verdict) for one E5 ablation variant
    from cached window primitives.

    Variants: frozen (must reproduce the cache), no_qualifier
    (gamma=0), no_k (eta=0; degenerate — frozen eta is already 0),
    no_persistence (zeta=0). Score-only variants hard_gate
    (q_hard_gate) and continuous (s) are read from the cached
    profiles by the caller, not recomputed here.
    Returns (q_by_id, verdict_by_id, max_abs_diff_vs_cache|None).
    """
    beta, gamma = frozen["beta"], frozen["gamma"]
    tau0, tau_x = frozen["tau_0"], frozen["tau_x"]
    eta, zeta = frozen["eta"], frozen["zeta"]
    if variant == "no_qualifier":
        gamma = 0.0
    elif variant == "no_k":
        eta = 0.0
    elif variant == "no_persistence":
        zeta = 0.0
    elif variant != "frozen":
        raise ValueError(f"unknown recompute variant {variant!r}")
    q_by_id, v_by_id = {}, {}
    max_diff = 0.0
    for item_id, prof in profiles_by_id.items():
        rows = window_rows_by_item.get(item_id, [])
        a, b, d = item_aggregates(rows, beta, gamma)
        _h, _k, _s, q, v = profile_q(a, b, d, tau0, tau_x, eta, zeta)
        q_by_id[item_id] = q
        v_by_id[item_id] = v
        if variant == "frozen":
            max_diff = max(max_diff, abs(q - float(prof["q"])))
    return q_by_id, v_by_id, (max_diff if variant == "frozen" else None)
