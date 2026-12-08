"""S1-S6 — Small synthetic statistical experiments (N7.11B).

Before using real data, the corrected functions are verified
against manually constructed examples with known answers. Each
check returns (name, passed, detail) and is also a pytest test.
"""

import numpy as np
import pytest

from utils import bootstrap, certification as cert, metrics


def check_s1_paired_bootstrap_identity():
    """S1: four synthetic clusters, identical predictions for both
    policies. Every paired bootstrap difference must be exactly 0."""
    clusters = [{
        "cluster_id": f"c{i}", "s": [0.9, 0.8],
    } for i in range(4)]

    def metric(cl):
        vals = [v for c in cl for v in c["s"]]
        return float(np.mean(vals))

    rng = bootstrap.make_rng(20261207, "s1")
    res = bootstrap.paired_cluster_bootstrap(
        clusters, metric, metric, 500, rng)
    passed = (res["point_estimate"] == 0.0
              and all(d == 0.0 for d in res["diffs"]))
    return ("S1", passed,
            f"point={res['point_estimate']}, "
            f"max|diff|={max(abs(d) for d in res['diffs'])}")


def check_s2_cluster_multiplicity():
    """S2: two clusters, forced draw [A, A, B]. Expected mean hinge
    (0.20+0.20+0.80)/3 = 0.40. An implementation returning 0.50 has
    collapsed the duplicate cluster."""
    stats = {"A": {"brier_sum": 0.0, "brier_count": 0,
                   "hinge_sum": 0.20, "hinge_pair_count": 1},
             "B": {"brier_sum": 0.0, "brier_count": 0,
                   "hinge_sum": 0.80, "hinge_pair_count": 1}}
    out = metrics.paired_objective_from_stats(stats, ["A", "A", "B"])
    passed = out["hinge"] == pytest.approx(0.40)
    return ("S2", bool(passed), f"hinge={out['hinge']}")


def check_s3_both_x_orders():
    """S3: S=0.70, X1=0.30, X2=0.60, margin 0.20. H1=0, H2=0.10,
    equally weighted mean H=0.05. Order reversal must not change it."""
    items = [
        {"item_id": "s", "cluster_id": "c1", "proposed_answer": "yes",
         "condition": "S", "q": 0.70},
        {"item_id": "x1", "cluster_id": "c1", "proposed_answer": "yes",
         "condition": "X", "q": 0.30},
        {"item_id": "x2", "cluster_id": "c1", "proposed_answer": "yes",
         "condition": "X", "q": 0.60},
    ]
    fwd = metrics.paired_objective(items, mode="both_orders")
    bwd = metrics.paired_objective(list(reversed(items)),
                                   mode="both_orders")
    passed = (fwd["hinge"] == pytest.approx(0.05)
              and bwd["hinge"] == pytest.approx(0.05))
    return ("S3", bool(passed),
            f"hinge fwd={fwd['hinge']}, bwd={bwd['hinge']}")


def check_s4_strict_certification_threshold():
    """S4: at lambda=0.70, scores 0.69/0.70 reject, 0.71 releases."""
    def cluster(z, s):
        return {"cluster_id": "c", "group": "General", "split": "T",
                "eligible": True, "z": {"mrv": z},
                "s_scores": {"mrv": [s]}, "n_items": 2, "n_s": 1,
                "n_nons": 1}

    r69 = cert.cluster_retention(cluster(0.1, 0.69), "mrv", 0.70)
    r70 = cert.cluster_retention(cluster(0.1, 0.70), "mrv", 0.70)
    r71 = cert.cluster_retention(cluster(0.1, 0.71), "mrv", 0.70)
    passed = (r69 == 0.0 and r70 == 0.0 and r71 == 1.0)
    return ("S4", bool(passed),
            f"U(0.69)={r69}, U(0.70)={r70}, U(0.71)={r71}")


def check_s5_certification_feasibility():
    """S5: exact binomial feasibility for (alpha, delta) pairs.
    At n=36 (original CAL split) and n=54 (cross-fitting size)."""
    cases = [
        # (n, alpha, delta_star, k, expected)
        (36, 0.10, 0.05, 0, True),    # 0.9**36 = 0.0225 <= 0.05
        (36, 0.10, 0.05, 1, False),   # P(Bin(36,.1)<=1) = 0.106 > 0.05
        (54, 0.10, 0.05, 1, True),
        (54, 0.10, 0.05 / 3, 1, False),
        (54, 0.10, 0.05 / 3, 0, True),
    ]
    results = []
    for n, a, d, k, expected in cases:
        got = cert.cert_order_feasible(n, a, d, k)
        results.append(got == expected)
    passed = all(results)
    return ("S5", bool(passed), f"cases={results}")


def check_s6_null_inference_diagnostics():
    """S6: paired synthetic populations under a known null effect.
    For each of 100 null datasets (25 clusters, per-cluster paired
    differences ~ N(0, 1)), the centered-bootstrap p-value is
    computed through the real bootstrap machinery (resample the
    clusters, recompute the mean difference). Under the null the
    p-values must be approximately uniform, so their median must
    lie in [0.2, 0.8]."""
    rng = np.random.default_rng(20261207)
    pvals = []
    for _ in range(100):
        d = rng.normal(0.0, 1.0, size=25)
        point = float(np.mean(d))
        boot_means = []
        for _ in range(500):
            idx = rng.integers(0, 25, size=25)
            boot_means.append(float(np.mean(d[idx])))
        p = bootstrap.centered_bootstrap_p(boot_means, point)
        pvals.append(p)
    med = float(np.median(pvals))
    passed = 0.2 <= med <= 0.8
    return ("S6", bool(passed), f"median null p={med:.3f}")


CHECKS = [check_s1_paired_bootstrap_identity,
          check_s2_cluster_multiplicity,
          check_s3_both_x_orders,
          check_s4_strict_certification_threshold,
          check_s5_certification_feasibility,
          check_s6_null_inference_diagnostics]


def run_all_synthetic_checks():
    """Run S1-S6; returns (n_passed, n_total). Used by
    --selftest when pytest is unavailable."""
    passed = 0
    for fn in CHECKS:
        name, ok, detail = fn()
        print(f"[N7 synthetic] {name}: {'PASS' if ok else 'FAIL'} "
              f"({detail})")
        passed += 1 if ok else 0
    return passed, len(CHECKS)


# Pytest entry points (one test per synthetic experiment).
def test_s1():
    _name, ok, detail = check_s1_paired_bootstrap_identity()
    assert ok, detail


def test_s2():
    _name, ok, detail = check_s2_cluster_multiplicity()
    assert ok, detail


def test_s3():
    _name, ok, detail = check_s3_both_x_orders()
    assert ok, detail


def test_s4():
    _name, ok, detail = check_s4_strict_certification_threshold()
    assert ok, detail


def test_s5():
    _name, ok, detail = check_s5_certification_feasibility()
    assert ok, detail


def test_s6():
    _name, ok, detail = check_s6_null_inference_diagnostics()
    assert ok, detail
