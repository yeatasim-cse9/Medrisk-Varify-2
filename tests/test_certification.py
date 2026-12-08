"""T29-T38 — Certification (N7.11A Category 4).

Uses utils/certification.py, the verbatim Phase 1 calibration
contract.
"""

import math

import pytest
from scipy.stats import binom as binom_dist

from utils import certification as cert


def _cluster(cid, group, z, s_scores, eligible=True):
    return {"cluster_id": cid, "group": group, "split": "TEST",
            "eligible": eligible, "z": {"mrv": z},
            "s_scores": {"mrv": list(s_scores)},
            "n_items": len(s_scores) + (1 if eligible else 0),
            "n_s": len(s_scores),
            "n_nons": 1 if eligible else 0}


# T29 — Cluster maximum ignores supported items.
def test_t29_cluster_max_ignores_supported():
    items = [
        {"cluster_id": "c1", "group": "General", "split": "CAL",
         "condition": "S", "q_mrv": 0.99},
        {"cluster_id": "c1", "group": "General", "split": "CAL",
         "condition": "X", "q_mrv": 0.4},
        {"cluster_id": "c1", "group": "General", "split": "CAL",
         "condition": "C", "q_mrv": 0.3},
    ]
    clusters = cert.build_clusters(items, ["mrv"])
    assert clusters[0]["z"]["mrv"] == pytest.approx(0.4)
    assert clusters[0]["s_scores"]["mrv"] == [0.99]


# T30 — Strict threshold inequality enforced.
def test_t30_strict_threshold_inequality():
    cl = _cluster("c1", "General", 0.7, [0.69, 0.70, 0.71])
    assert cert.cluster_retention(cl, "mrv", 0.70) == pytest.approx(1 / 3)
    # A score exactly equal to the threshold is rejected (S4).
    assert cert.cluster_risk(
        _cluster("c1", "General", 0.70, [0.9]), "mrv", 0.70) == 0.0
    assert cert.cluster_risk(
        _cluster("c1", "General", 0.71, [0.9]), "mrv", 0.70) == 1.0


# T31 — Zero eligible calibration clusters handled.
def test_t31_zero_eligible_calibration_clusters():
    assert cert.calibrate([], 0.10, 0.05) == (1.0, 1.0, 1.0)
    out = cert.calibrate_design([], "mrv",
                                cert.DESIGNS["proposal_pooled"])
    assert out["pooled"]["lam_final"] == 1.0
    assert out["pooled"]["n_eligible"] == 0


# T32 — Insufficient calibration sample rejects all.
def test_t32_insufficient_calibration_rejects_all():
    # 5 clusters at alpha=0.10: CRC needs n >= 9 for k=0; the
    # calibration must fall back to reject-all (lam_final 1.0).
    lam_crc, lam_cert, lam_final = cert.calibrate(
        [0.1, 0.2, 0.3, 0.4, 0.5], 0.10, 0.05)
    assert lam_final == 1.0
    assert cert.crc_min_n(0.10) == 9
    assert cert.cert_min_n(0.10, 0.05) == 29


# T33 — CRC finite-sample correction implemented.
def test_t33_crc_finite_sample_correction():
    # (k+1)/(n+1) <= alpha with k = #{z > t}: with n=19, alpha=0.10,
    # the smallest candidate t needs #{z>t} <= 1, i.e. the
    # second-largest Z (1.8): (1+1)/20 = 0.10 <= 0.10.
    Z = [0.1 * i for i in range(1, 20)]
    lam_crc, _, _ = cert.calibrate(Z, 0.10, 0.05)
    assert lam_crc == pytest.approx(1.8)
    # With n=9 the correction (0+1)/10 = 0.10 <= 0.10 also passes.
    lam_crc9, _, _ = cert.calibrate(Z[:9], 0.10, 0.05)
    assert lam_crc9 == pytest.approx(max(Z[:9]))


# T34 — Binomial CDF matches independent calculation.
def test_t34_binom_cdf_matches_scipy():
    for j, n, a in ((0, 54, 0.10), (1, 54, 0.10), (2, 36, 0.05),
                    (0, 10, 0.15)):
        assert cert.binom_cdf(j, n, a) == pytest.approx(
            float(binom_dist.cdf(j, n, a)))


# T35 — Order-statistic index is correct.
def test_t35_order_statistic_index_correct():
    # n=29, alpha=0.10, delta*=0.05: feasible k = {0} only
    # (binom_cdf(0,29,0.10)=0.047 <= 0.05, binom_cdf(1,29,0.10)
    # =0.199 > 0.05), so lam_cert is the largest Z (index n-0-1).
    Z = sorted(0.05 * i for i in range(1, 30))
    _, lam_cert, _ = cert.calibrate(Z, 0.10, 0.05)
    assert lam_cert == pytest.approx(Z[-1])
    # n=54, alpha=0.10, delta*=0.05: feasible k includes 1, so
    # lam_cert is the second-largest Z (index n-1-1 = 52).
    Z54 = sorted(0.01 * i for i in range(1, 55))
    _, lam_cert54, _ = cert.calibrate(Z54, 0.10, 0.05)
    assert lam_cert54 == pytest.approx(Z54[-2])


# T36 — Final threshold equals maximum of CRC and certification
# thresholds.
def test_t36_final_threshold_is_max():
    Z = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95]
    lam_crc, lam_cert, lam_final = cert.calibrate(Z, 0.10, 0.05)
    assert lam_final == max(lam_crc, lam_cert)


# T37 — Reject-all distinguished from positive retention.
def test_t37_reject_all_vs_positive_retention():
    ev = cert.evaluate_policy_on_clusters(
        [_cluster("c1", "General", 0.9, [0.95, 0.96])],
        {"General": 1.0}, "mrv")
    assert ev["U_mean"] == pytest.approx(0.0)
    assert ev["nontrivial"] is False
    ev2 = cert.evaluate_policy_on_clusters(
        [_cluster("c1", "General", 0.2, [0.95, 0.96])],
        {"General": 0.5}, "mrv")
    assert ev2["U_mean"] == pytest.approx(1.0)
    assert ev2["nontrivial"] is True


# T38 — At n=54, k=1 is feasible for delta=0.05 but not
# delta=0.05/3 at alpha=0.10 (regression test for the N8
# cross-fitting budget distinction).
def test_t38_k1_feasibility_split_budget():
    assert cert.cert_order_feasible(54, 0.10, 0.05, 1) is True
    assert cert.cert_order_feasible(54, 0.10, 0.05 / 3, 1) is False
    assert cert.cert_order_feasible(54, 0.10, 0.05 / 3, 0) is True
    # The numeric reason: P(Bin(54, .10) <= 1) = 0.0237 > 0.016667.
    assert cert.binom_cdf(1, 54, 0.10) == pytest.approx(
        0.0237, abs=1e-3)
    assert cert.binom_cdf(1, 54, 0.10) > 0.05 / 3
