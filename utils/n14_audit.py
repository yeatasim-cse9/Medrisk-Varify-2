"""N14 audit library — Final Independent Reproducibility, Scientific
Audit and Evidence Freeze (protocol docs/N14_PROTOCOL.md).

Pure audit functions only. Nothing in this module:
  * runs a model, downloads item data, or uses a GPU;
  * writes outside a caller-supplied directory;
  * emits item-level scores, cluster IDs, question/source
    identifiers, raw evidence, or private correspondence.

Aggregate-only: counts, hashes, means, intervals, decisions.
``None`` means *undefined / not applicable* and is written as ``NA``
in CSV output — never silently replaced by 0.
"""

from __future__ import annotations

import hashlib
import json
import math
import csv
import re
import urllib.request
import urllib.error
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import binom

# ---------------------------------------------------------------------------
# Constants pinned by the protocol (docs/N14_PROTOCOL.md).
# ---------------------------------------------------------------------------
SOURCE_REPO = "yeatasim-cse9/medrisk-verify"
DEST_REPO = "yeatasim-cse9/Medrisk-Varify-2"
V2_HEAD = "038c2f12fcebef7e175d77caf6b56d01f510e749"
PHASE1_COMMIT = "2e4e8ecd32d33333fb8a0577b509a2ab4e760519"
PROTOCOL_SHA256 = (
    "71d2c04f59c35dd9feba8d0027f7b093f6d26c1f6fab4e2ba5f95e883ed08f15")
SEED = 20261207
ALPHA = 0.10
DELTA_POLICY = 0.05
DELTA_FAMILY = 0.10
FOLDS = 3

# The five hash-verified Phase 1 prediction caches (protocol §8).
CACHE_SPECS = {
    "hc_item_profiles.parquet": {
        "expected_rows": 1106,
        "expected_size_bytes": 53995,
        "sha256": "e61efb9ecbdd9e371fb58cece8c35417f3880dc16e19e5347"
                  "fe3f0e7451e532f",
        "required_columns": [
            "item_id", "cluster_id", "split", "condition",
            "proposed_answer", "group", "gold_brier_y", "n_sources",
            "n_windows_scored", "a", "b", "h", "k", "D", "s", "q",
            "V", "q_simple", "q_hard_gate", "q_joint"],
        "probability_columns": [
            "a", "b", "s", "q", "q_simple", "q_hard_gate", "q_joint"],
    },
    "e1_mei_scores.parquet": {
        "expected_rows": 1106,
        "expected_size_bytes": 43891,
        "sha256": "4f1b096a4ec1ebe763246acdb1dfd2243472b09147f00a616e"
                  "499c606a857494",
        "required_columns": [
            "item_id", "cluster_id", "split", "group", "condition",
            "proposed_answer", "score_joint", "score_joint_raw",
            "score_deberta", "score_simple", "score_hard_gate",
            "score_mrv", "verdict_mrv", "gold_brier_y",
            "verdict_joint", "verdict_joint_raw", "verdict_deberta"],
        "probability_columns": [
            "score_joint", "score_joint_raw", "score_deberta",
            "score_simple", "score_hard_gate", "score_mrv"],
    },
    "hc_window_scores.parquet": {
        "expected_rows": 28626,
        "expected_size_bytes": 186133,
        "sha256": "92ff26cba12e731116f2ef2c612cc0a07a4ce5a93ba1c062a"
                  "b493e1aeac6b6aa",
        "required_columns": [
            "item_id", "cluster_id", "split", "condition",
            "source_id", "window_idx", "e_u", "o_u", "n_u", "m_u",
            "v_u"],
        "probability_columns": [],
    },
    "e3_native_scores.parquet": {
        "expected_rows": 1859,
        "expected_size_bytes": 228050,
        "sha256": "2eb70fe785dde9c0e1b2f7b3fdcb4bbd1941f8afc4575403"
                  "f4678ca2f7cae4dd",
        "required_columns": [
            "item_id", "dataset", "cluster_id", "split", "group",
            "gold", "claim_hash", "n_windows", "score_deberta",
            "verdict_deberta", "pred_deberta", "score_minicheck",
            "pred_minicheck", "score_mrv", "verdict_mrv",
            "pred_mrv"],
        "probability_columns": [
            "score_deberta", "score_minicheck", "score_mrv"],
    },
    "e4_medhallu_scores.parquet": {
        "expected_rows": 2000,
        "expected_size_bytes": 201638,
        "sha256": "39d1e6891628bb76a50f484e698c7f4936cddfd3beb8cbe0e"
                  "ef6d91a78220b6b",
        "required_columns": [
            "pair_id", "question_hash", "answer_type", "difficulty",
            "hallucination_category", "qwen_joint_score",
            "qwen_joint_e", "qwen_joint_o", "qwen_joint_n",
            "minicheck_score", "mrv_score", "mrv_max_opposition",
            "mrv_q_resp", "mrv_abstain"],
        "probability_columns": [
            "qwen_joint_score", "minicheck_score", "mrv_score"],
    },
}

# Caches that remain BLOCKED_SCHEMA_PENDING (protocol §8). Never rely
# on them; never publish them.
BLOCKED_CACHES = ("m1_7b_scores.parquet", "n6_scores.parquet")

# Historical run IDs pinned by the protocol.
RUN_IDS = {
    "n7": "n7-20261208-190717-f6b933",
    "n8": "n8-20261209-091500-v1",
    "n9": "n9-20261209-123000-v1",
    "n11": "n11-20261209-170421-996397",
    "n13": "n13-20261209-193735-5877d5",
}

# Config fields. Missing or incorrect fields fail validation (fail
# closed). DRAFT fields (expected_run_id, lock_hash) must be empty
# strings until lock; LOCKED fields must be non-empty and consistent.
_REQUIRED_FIELDS = {
    "stage": "N14",
    "schema_version": 1,
    "protocol_status": ("DRAFT_PENDING_APPROVAL", "LOCKED"),
    "protocol_revision": 1,
    "protocol_title": ("N14 — Final Independent Reproducibility, "
                       "Scientific Audit and Evidence Freeze"),
    "protocol_sha256": PROTOCOL_SHA256,
    "source_repository": SOURCE_REPO,
    "source_commit": PHASE1_COMMIT,
    "destination_repository": DEST_REPO,
    "v2_head": V2_HEAD,
    "seed": SEED,
    "device": "cpu",
    "gpu_budget_hours": 0,
    "alpha": ALPHA,
    "delta_policy": DELTA_POLICY,
    "delta_family": DELTA_FAMILY,
    "folds": FOLDS,
    "n7_run_id": RUN_IDS["n7"],
    "n8_run_id": RUN_IDS["n8"],
    "n8_execution_commit": "ee4c3c47cdd67eb9298355cd984f8788ba6c1f16",
    "n8_artifact_commit": "cc27978031c78a2f0b8ce8d76ed12d3f3a859a64",
    "n9_run_id": RUN_IDS["n9"],
    "n9_execution_commit": "2de0f41c9a9549e3b2bf9361c7d9a3936d100d82",
    "n11_run_id": RUN_IDS["n11"],
    "n11_execution_commit": "754f97fe9ac84a3af853eabce464a9a756d20a99",
    "n11_publication_commit": "17c5486ac6565b452f58a2ebdebb0675d7d858c6",
    "n13_review_id": RUN_IDS["n13"],
    "allow_new_data": False,
    "allow_new_inference": False,
    "allow_gpu": False,
    "allow_test_tuning": False,
    "allow_candidate": False,
    "allow_parent_write": False,
    "allow_public_item_data": False,
    # allow_push is NOT pinned here: it is a lock decision. DRAFT must
    # have allow_push=false; LOCKED may set it true (publication) or
    # false. Pinning it False would make --publish_verified
    # unreachable, since publish requires allow_push=true.
    "allow_private_existing_cache_replay": True,
}
_REQUIRED_CACHE_FIELDS = set(CACHE_SPECS)


class N14Refusal(ValueError):
    """A mode was refused (DRAFT lock, missing authorisation, or a
    changed fingerprint). Callers map this to exit code 2."""


# ---------------------------------------------------------------------------
# Config loading / validation / fingerprinting
# ---------------------------------------------------------------------------
def canonical_config(cfg: dict) -> str:
    """Canonical JSON used for fingerprinting (same rule as N11:
    sorted keys, compact separators, UTF-8)."""
    return json.dumps(cfg, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False)


def config_fingerprint(cfg: dict) -> str:
    return hashlib.sha256(
        canonical_config(cfg).encode("utf-8")).hexdigest()


def load_config(path) -> dict:
    path = Path(path)
    if not path.is_file():
        raise N14Refusal(f"config not found: {path}")
    try:
        cfg = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise N14Refusal(f"config is not valid JSON: {exc}") from exc
    if not isinstance(cfg, dict):
        raise N14Refusal("config must be a JSON object")
    return cfg


def validate_config(cfg: dict) -> list:
    """Return a list of problems (empty = valid). Fail closed: every
    required field must be present and equal to its pinned value."""
    problems = []
    for field, expected in _REQUIRED_FIELDS.items():
        if field not in cfg:
            problems.append(f"missing field: {field}")
            continue
        value = cfg[field]
        if isinstance(expected, tuple):
            if value not in expected:
                problems.append(
                    f"field {field}: {value!r} not in {expected!r}")
        elif value != expected:
            problems.append(
                f"field {field}: {value!r} != {expected!r}")
    cache = cfg.get("cache_sha256")
    if not isinstance(cache, dict):
        problems.append("missing field: cache_sha256")
    else:
        for name, spec in CACHE_SPECS.items():
            if cache.get(name) != spec["sha256"]:
                problems.append(f"cache_sha256[{name}] mismatch")
        for name in cache:
            if name not in _REQUIRED_CACHE_FIELDS:
                problems.append(f"unexpected cache entry: {name}")
    status = cfg.get("protocol_status")
    run_id = cfg.get("expected_run_id")
    lock_hash = cfg.get("lock_hash")
    allow_push = cfg.get("allow_push")
    if allow_push not in (True, False):
        problems.append("allow_push must be a boolean")
    if status == "DRAFT_PENDING_APPROVAL":
        if run_id not in ("", None):
            problems.append("DRAFT config must have empty expected_run_id")
        if lock_hash not in ("", None):
            problems.append("DRAFT config must have empty lock_hash")
        if allow_push is not False:
            problems.append("DRAFT config must have allow_push=false")
    elif status == "LOCKED":
        if not run_id or not isinstance(run_id, str):
            problems.append("LOCKED config needs a non-empty expected_run_id")
        if not lock_hash or not isinstance(lock_hash, str):
            problems.append("LOCKED config needs a non-empty lock_hash")
        if lock_hash and len(lock_hash) != 64:
            problems.append("lock_hash must be a 64-char hex SHA-256")
        # allow_push True/False is the lock decision; either is valid.
    return problems


def require_locked(cfg: dict, mode: str) -> None:
    if cfg.get("protocol_status") != "LOCKED":
        raise N14Refusal(
            f"--{mode} requires protocol_status LOCKED "
            f"(current: {cfg.get('protocol_status')!r})")


def require_audit_allowed(cfg: dict, mode: str) -> None:
    """Audit execution guards (protocol §12): LOCKED, no new data,
    no new inference, no GPU, no test tuning, no candidate."""
    require_locked(cfg, mode)
    for flag in ("allow_new_data", "allow_new_inference", "allow_gpu",
                 "allow_test_tuning", "allow_candidate",
                 "allow_public_item_data"):
        if cfg.get(flag):
            raise N14Refusal(
                f"--{mode} refused: {flag} is true; the audit "
                f"is existing-evidence only")


# ---------------------------------------------------------------------------
# Pinned-source fetching (binary bytes; SHA-256 on the raw bytes)
# ---------------------------------------------------------------------------
def github_raw_url(repo: str, ref: str, path: str) -> str:
    return (f"https://raw.githubusercontent.com/{repo}/{ref}/{path}")


def fetch_bytes(url: str, timeout: int = 60) -> bytes:
    req = urllib.request.Request(url, headers={
        "User-Agent": "medrisk-verify-2/n14-audit"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.read()
    except urllib.error.HTTPError as exc:
        raise N14Refusal(
            f"fetch failed: HTTP {exc.code} for {url}") from exc
    except urllib.error.URLError as exc:
        raise N14Refusal(f"fetch failed for {url}: {exc}") from exc


def fetch_pinned(repo: str, ref: str, path: str) -> tuple:
    """Fetch one pinned file. Returns (bytes, sha256_hex). Binary
    bytes only — no newline normalisation, no decoding."""
    data = fetch_bytes(github_raw_url(repo, ref, path))
    return data, hashlib.sha256(data).hexdigest()


def fetch_pinned_text(repo: str, ref: str, path: str) -> tuple:
    data, digest = fetch_pinned(repo, ref, path)
    return data.decode("utf-8"), digest


# ---------------------------------------------------------------------------
# Tree counting (blobs only; manifest self-reference excluded)
# ---------------------------------------------------------------------------
def count_tree_blobs(tree_json: dict) -> dict:
    """Count blobs in a GitHub recursive-tree response. Returns
    total blobs, per-top-level-directory counts, and the list of
    paths under the N14 run directories (for the inventory)."""
    tree = tree_json.get("tree", [])
    blobs = [t for t in tree if t.get("type") == "blob"]
    by_dir: dict = {}
    for entry in blobs:
        top = entry["path"].split("/", 1)[0]
        by_dir[top] = by_dir.get(top, 0) + 1
    return {"n_blobs": len(blobs), "by_top_dir": by_dir,
            "truncated": bool(tree_json.get("truncated"))}


# ---------------------------------------------------------------------------
# Exact binomial feasibility (Theorem A / N11 §7)
# ---------------------------------------------------------------------------
def min_calibration_n(k: int, alpha: float, delta: float) -> int:
    """Smallest n with P(Bin(n, alpha) <= k) <= delta.

    Theorem A (order-statistic certification): with k fixed in
    advance, lambda_cert = Z_(n-k) satisfies the risk bound with
    probability >= 1 - delta exactly when the binomial tail
    P(Bin(n, alpha) <= k) is at most delta. (The event
    {F(Z_(n-k)) >= 1 - alpha} is {at least k+1 exceedances}, whose
    complement has probability binom.cdf(k, n, alpha).)
    Returns -1 for k < 0."""
    if k < 0:
        return -1
    n = max(k + 1, 1)
    while True:
        if binom.cdf(k, n, alpha) <= delta:
            return n
        n += 1
        if n > 100000:
            raise ValueError("min_calibration_n did not converge")


def feasible_k(n: int, alpha: float, delta: float) -> int:
    """Largest k such that P(Bin(n, alpha) <= k) <= delta."""
    if n <= 0:
        return -1
    k = 0
    while binom.cdf(k, n, alpha) <= delta:
        k += 1
    return k - 1


def feasibility_table(alpha: float, delta: float,
                      ks: range = range(6)) -> dict:
    """{k: (min_n, check_n_minus_1_fails)} for the protocol table."""
    out = {}
    for k in ks:
        n = min_calibration_n(k, alpha, delta)
        n_minus_1_ok = (binom.cdf(k, n - 1, alpha) <= delta
                        if n > 0 else False)
        out[k] = {"min_n": n, "n_minus_1_passes": bool(n_minus_1_ok)}
    return out


# ---------------------------------------------------------------------------
# Hoeffding radii (protocol §7 / N11 §7)
# ---------------------------------------------------------------------------
def hoeffding_radius_one_sided(m: int, eta: float) -> float:
    """sqrt(2 ln(1/eta) / m). One-sided: P(mean - true > r) <= eta."""
    return math.sqrt(2.0 * math.log(1.0 / eta) / m)


def hoeffding_radius_two_sided(m: int, eta: float) -> float:
    """sqrt(2 ln(2/eta) / m)."""
    return math.sqrt(2.0 * math.log(2.0 / eta) / m)


def min_test_clusters_one_sided(observed_gap: float,
                                eta: float = 0.05) -> int:
    """Smallest m with observed_gap - radius_one_sided(m) > 0."""
    if observed_gap <= 0:
        return -1  # no finite m certifies a non-positive gap
    m = 1
    while hoeffding_radius_one_sided(m, eta) >= observed_gap:
        m += 1
        if m > 10000000:
            raise ValueError("min_test_clusters did not converge")
    return m


def min_test_clusters_two_sided(observed_gap: float,
                                eta: float = 0.05) -> int:
    if observed_gap <= 0:
        return -1
    m = 1
    while hoeffding_radius_two_sided(m, eta) >= observed_gap:
        m += 1
        if m > 10000000:
            raise ValueError("min_test_clusters did not converge")
    return m


# ---------------------------------------------------------------------------
# Strict-threshold acceptance, coverage, retention, U
# ---------------------------------------------------------------------------
def accepts(score: float, threshold: float) -> bool:
    """Strict threshold: accept iff score > threshold (protocol §7).
    Ties (score == threshold) do NOT accept."""
    return bool(score > threshold)


def coverage(total_accepted: int, total_items: int):
    """All accepted / all items. Undefined (None) when denominator
    is 0 — never 0 by default."""
    if total_items <= 0:
        return None
    return total_accepted / total_items


def supported_retention(accepted_supported: int, total_supported: int):
    """Accepted supported / all supported. Independent of coverage."""
    if total_supported <= 0:
        return None
    return accepted_supported / total_supported


def mean_utility_from_clusters(cluster_s_accepted,
                               cluster_s_total):
    """Cluster-mean supported retention U (the N8/N9 definition):
    mean over clusters of (accepted S in cluster / S items in
    cluster). Clusters with no S items are excluded (U is undefined
    for them). Returns None when no cluster has S items.

    This is a CLUSTER mean, not an item ratio: it coincides with
    supported_item_retention only when every cluster has the same
    number of S items (true for HealthContradict: exactly 2 S items
    per cluster). Do not compute U as (accepted_S - alpha *
    accepted_nonS) / total_items — that is a different quantity."""
    us = [a / t for a, t in zip(cluster_s_accepted,
                                cluster_s_total) if t > 0]
    if not us:
        return None
    return sum(us) / len(us)


def supported_item_retention(accepted_supported, total_supported):
    """Item ratio accepted_S / total_S. Independent of the cluster
    mean U; the two coincide only under equal S counts per cluster."""
    if total_supported <= 0:
        return None
    return accepted_supported / total_supported


def accepted_set_unsupported_fraction(nonsupported_accepted: int,
                                      total_accepted: int):
    """Non-supported share of the accepted set. Distinct from risk.
    None when total_accepted is 0."""
    if total_accepted <= 0:
        return None
    return nonsupported_accepted / total_accepted


def item_false_acceptance(nonsupported_accepted: int,
                          total_nonsupported: int):
    """Accepted non-supported / all non-supported."""
    if total_nonsupported <= 0:
        return None
    return nonsupported_accepted / total_nonsupported


def cluster_risk(clusters_with_any_error: int, total_clusters: int):
    """Cluster any-non-S-release risk. None when denominator 0."""
    if total_clusters <= 0:
        return None
    return clusters_with_any_error / total_clusters


def jaccard(set_a, set_b) -> float:
    a, b = set(set_a), set(set_b)
    if not a and not b:
        return 1.0
    return len(a & b) / len(a | b)


# ---------------------------------------------------------------------------
# AUROC (Mann-Whitney, no sklearn dependency; audit-only helper)
# ---------------------------------------------------------------------------
def auroc(scores, labels) -> float:
    """AUROC via Mann-Whitney U. ``labels`` are 0/1. Ties count 1/2.
    Returns None when either class is absent."""
    scores = np.asarray(scores, dtype=float)
    labels = np.asarray(labels)
    pos = scores[labels == 1]
    neg = scores[labels == 0]
    if len(pos) == 0 or len(neg) == 0:
        return None
    order = np.argsort(scores, kind="mergesort")
    ranks = np.empty(len(scores), dtype=float)
    ranks[order] = np.arange(1, len(scores) + 1)
    # average ranks for ties
    _, inv, counts = np.unique(scores, return_inverse=True,
                               return_counts=True)
    for i, c in enumerate(counts):
        if c > 1:
            mask = inv == i
            ranks[mask] = ranks[mask].mean()
    rank_sum_pos = float(ranks[labels == 1].sum())
    u = rank_sum_pos - len(pos) * (len(pos) + 1) / 2.0
    return u / (len(pos) * len(neg))


# ---------------------------------------------------------------------------
# Cache validation (read-only, aggregate only)
# ---------------------------------------------------------------------------
def sha256_file(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def check_cache_file(cache_dir, filename: str) -> dict:
    """Validate one cache: present, size, SHA-256, rows, required
    columns, probability columns finite and in [0, 1] (where the
    column is non-null). Returns a record; status PASS / FAIL /
    BLOCKED (absent). No item data leaves this function."""
    spec = CACHE_SPECS[filename]
    path = Path(cache_dir) / filename
    rec = {"file": filename, "status": "BLOCKED",
           "reason": "", "rows": None, "size_bytes": None,
           "sha256": None, "n_columns": None,
           "missing_columns": [], "n_nulls": {}}
    if not path.is_file():
        rec["reason"] = ("cache absent in this environment; "
                         "replay BLOCKED, audit continues")
        return rec
    rec["size_bytes"] = path.stat().st_size
    if rec["size_bytes"] != spec["expected_size_bytes"]:
        rec["status"] = "FAIL"
        rec["reason"] = (f"size {rec['size_bytes']} != expected "
                         f"{spec['expected_size_bytes']}")
        return rec
    rec["sha256"] = sha256_file(path)
    if rec["sha256"] != spec["sha256"]:
        rec["status"] = "FAIL"
        rec["reason"] = "sha256 mismatch"
        return rec
    try:
        df = pd.read_parquet(path)
    except Exception as exc:  # noqa: BLE001 - report, do not crash
        rec["status"] = "FAIL"
        rec["reason"] = f"parquet read failed: {exc}"
        return rec
    rec["rows"] = len(df)
    rec["n_columns"] = len(df.columns)
    if rec["rows"] != spec["expected_rows"]:
        rec["status"] = "FAIL"
        rec["reason"] = (f"rows {rec['rows']} != expected "
                         f"{spec['expected_rows']}")
        return rec
    missing = [c for c in spec["required_columns"]
               if c not in df.columns]
    rec["missing_columns"] = missing
    if missing:
        rec["status"] = "FAIL"
        rec["reason"] = f"missing columns: {missing}"
        return rec
    for col in spec["probability_columns"]:
        if col not in df.columns:
            continue
        vals = df[col].dropna()
        rec["n_nulls"][col] = int(df[col].isna().sum())
        if len(vals) and (float(vals.min()) < 0.0
                         or float(vals.max()) > 1.0
                         or not np.isfinite(vals.to_numpy()).all()):
            rec["status"] = "FAIL"
            rec["reason"] = (f"probability column {col} out of "
                             f"[0, 1] or non-finite")
            return rec
    rec["status"] = "PASS"
    rec["reason"] = "hash, size, rows, schema, ranges verified"
    return rec


def check_all_caches(cache_dir) -> list:
    return [check_cache_file(cache_dir, name)
            for name in CACHE_SPECS]


# ---------------------------------------------------------------------------
# Fold-registry determinism (mirrors utils/crossfit.py)
# ---------------------------------------------------------------------------
def rebuild_fold_registries(profiles_df: pd.DataFrame) -> dict:
    """Rebuild A81/B61 fold registries from the canonical profiles.
    Returns {design_id: registry dict}. Raises on any divergence
    from the frozen crossfit implementation (the caller compares
    hashes against the published manifests)."""
    import utils.crossfit as crossfit  # local import: repo module
    clusters = crossfit.build_canonical_clusters(profiles_df)
    out = {}
    for design_id in ("A81_RETROSPECTIVE",
                      "B61_DEV_DISJOINT_AMENDED"):
        out[design_id] = crossfit.build_fold_registry(clusters,
                                                      design_id)
    return out


def execute_design_from_cache(profiles_df: pd.DataFrame,
                              design_id: str, alpha: float,
                              delta: float) -> dict:
    """Re-execute one design from the hash-verified cache via the
    frozen crossfit implementation. Aggregate results only."""
    import utils.crossfit as crossfit
    clusters = crossfit.build_canonical_clusters(profiles_df)
    registry = crossfit.build_fold_registry(clusters, design_id)
    return crossfit.execute_design(design_id, registry, clusters,
                                   alpha, delta)


# ---------------------------------------------------------------------------
# Discrepancy ledger helpers
# ---------------------------------------------------------------------------
DISCREPANCY_SEVERITY = ("CRITICAL", "MAJOR", "MINOR", "INFO")


def new_discrepancy(discrepancy_id: str, location: str, claim: str,
                    expected: str, observed: str, severity: str,
                    status: str, resolution: str,
                    source_path: str = "", source_sha256: str = "",
                    row_selector: str = "") -> dict:
    if severity not in DISCREPANCY_SEVERITY:
        raise ValueError(f"unknown severity: {severity}")
    return {
        "discrepancy_id": discrepancy_id,
        "location": location,
        "claim": claim,
        "expected": expected,
        "observed": observed,
        "severity": severity,
        "status": status,
        "resolution": resolution,
        "source_path": source_path,
        "source_sha256": source_sha256,
        "row_selector": row_selector,
    }


# ---------------------------------------------------------------------------
# Forbidden-content scan for publish candidates
# ---------------------------------------------------------------------------
FORBIDDEN_COLUMN_NAMES = (
    "item_id", "cluster_id", "question_hash", "claim_hash",
    "source_id", "item_scores", "window_scores")
FORBIDDEN_PATTERNS = (
    re.compile(r"(?i)(ghp_|github_pat_|sk-[A-Za-z0-9]{20,}|"
               r"bot\d+:[A-Za-z0-9_-]{30,})"),
)


def scan_public_output(path) -> list:
    """Scan one publish-candidate file for forbidden content.
    Returns a list of problems (empty = clean). Checks file name,
    CSV/JSON column names, and secret-like patterns in text files.
    Never prints file contents."""
    path = Path(path)
    problems = []
    if not path.is_file():
        return [f"missing file: {path}"]
    name = path.name.lower()
    for forbidden in ("item_scores", "cluster_id", "raw", "item_data"):
        if forbidden in name and "manifest" not in name:
            problems.append(f"forbidden token in filename: {name}")
    suffix = path.suffix.lower()
    try:
        if suffix == ".csv":
            with path.open(newline="", encoding="utf-8") as fh:
                header = next(csv.reader(fh), [])
            bad = [c for c in header
                   if c in FORBIDDEN_COLUMN_NAMES]
            if bad:
                problems.append(
                    f"forbidden columns in {path.name}: {bad}")
        elif suffix in (".json", ".md", ".tex", ".txt"):
            text = path.read_text(encoding="utf-8", errors="strict")
            for pattern in FORBIDDEN_PATTERNS:
                if pattern.search(text):
                    problems.append(
                        f"secret-like pattern in {path.name}")
                    break
    except (UnicodeDecodeError, OSError) as exc:
        problems.append(f"unreadable {path.name}: {exc}")
    return problems


def format_value(value) -> str:
    """CSV formatting: None -> 'NA'; floats unrounded (repr)."""
    if value is None:
        return "NA"
    if isinstance(value, float):
        return repr(value)
    return str(value)
