"""T01-T10 — Data and provenance (N7.11A Category 1).

All tests use synthetic fixtures; no network, no real caches, no
secrets.
"""

import hashlib
import json
from pathlib import Path

import pandas as pd
import pytest

from utils import cache_validation, provenance


def _write(path, content: bytes):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    return path


# T01 — Incorrect source commit is rejected.
def test_t01_wrong_commit_rejected():
    with pytest.raises(provenance.ProvenanceError):
        provenance.verify_source_commit("0" * 40)
    with pytest.raises(provenance.ProvenanceError):
        provenance.verify_source_commit("")
    # An unambiguous prefix of the pinned commit is accepted.
    assert (provenance.verify_source_commit(
        provenance.SOURCE_COMMIT[:12])
        == provenance.SOURCE_COMMIT)


# T02 — Missing required cache is detected.
def test_t02_missing_reference_file_detected(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    _write(repo / "CHECKPOINT.md", b"checkpoint")
    inv = provenance.inventory_reference_files(repo)
    missing = [f for f in inv if f["status"] == "missing"]
    assert len(missing) == len(provenance.REFERENCE_FILES) - 1
    assert all(f["path"] != "CHECKPOINT.md" for f in missing)


# T03 — Interrupted download is detected.
def test_t03_interrupted_download_detected(monkeypatch):
    import requests

    class FakeResp:
        def __init__(self, content):
            self.content = content

        def raise_for_status(self):
            pass

    monkeypatch.setattr(
        requests, "get",
        lambda url, timeout: FakeResp(b"short"))
    with pytest.raises(cache_validation.CacheError):
        cache_validation.download_release_file(
            "n2-profile-cache", "hc_item_profiles.parquet",
            "/tmp/n7_t03", expected_size=53995)


# T04 — Invalid Parquet file is rejected.
def test_t04_invalid_parquet_rejected(tmp_path):
    bad = _write(tmp_path / "bad.parquet", b"not a parquet file")
    with pytest.raises(cache_validation.CacheError):
        cache_validation.load_parquet_checked(bad, "hc_item_profiles.parquet")


# T05 — Missing required column is detected.
def test_t05_missing_required_column_detected():
    df = pd.DataFrame({"item_id": ["i1"], "cluster_id": ["c1"]})
    rep = cache_validation.validate_schema(
        df, "hc_item_profiles.parquet")
    assert rep["status"] == "FAIL"
    assert "split" in rep["missing_columns"]
    assert len(rep["missing_columns"]) > 10


# T06 — Unexpected duplicate item ID is detected.
def _profiles_frame():
    return pd.DataFrame({
        "item_id": ["i1", "i1", "i2"],
        "cluster_id": ["c1", "c1", "c1"],
        "split": ["TEST", "TEST", "TEST"],
        "condition": ["S", "X", "C"],
        "proposed_answer": ["yes", "yes", "yes"],
        "group": ["General", "General", "General"],
        "gold_brier_y": [1, 0, 0],
        "n_sources": [4, 4, 4],
        "n_windows_scored": [10, 10, 10],
        "a": [0.8, 0.2, 0.3], "b": [0.1, 0.7, 0.2],
        "h": [0.8, 0.7, 0.3], "k": [0.7, 0.5, 0.2],
        "D": [0.0, 0.1, 0.0], "s": [0.7, 0.0, 0.0],
        "q": [0.7, 0.0, 0.0], "V": ["S", "X", "C"],
        "q_simple": [0.6, 0.1, 0.0],
        "q_hard_gate": [0.7, 0.0, 0.0],
        "q_joint": [0.5, 0.2, 0.1],
    })


def test_t06_duplicate_item_id_detected():
    rep = cache_validation.validate_schema(
        _profiles_frame(), "hc_item_profiles.parquet")
    assert rep["duplicate_id_count"] == 1
    assert rep["status"] == "FAIL"


# T07 — Invalid probability is rejected.
def test_t07_invalid_probability_rejected():
    df = _profiles_frame().drop_duplicates("item_id")
    df.loc[0, "q"] = 1.5  # outside [0, 1]
    rep = cache_validation.validate_schema(
        df, "hc_item_profiles.parquet")
    assert rep["probability_out_of_range"].get("q") == 1
    assert rep["status"] == "FAIL"


# T08 — NaN and infinite required scores are rejected.
def test_t08_nan_inf_scores_rejected():
    import numpy as np

    df = _profiles_frame().drop_duplicates("item_id").reset_index(
        drop=True)
    df.loc[0, "a"] = float("nan")
    df.loc[1, "b"] = float("inf")
    rep = cache_validation.validate_schema(
        df, "hc_item_profiles.parquet")
    assert rep["nonfinite_score_cells"].get("a") == 1
    assert rep["nonfinite_score_cells"].get("b") == 1
    assert rep["status"] == "FAIL"


# T09 — Cache hash is deterministic.
def test_t09_hash_deterministic(tmp_path):
    p = _write(tmp_path / "f.bin", b"abc123" * 100)
    h1 = cache_validation.sha256_file(p)
    h2 = provenance.sha256_file(p)
    assert h1 == h2 == hashlib.sha256(b"abc123" * 100).hexdigest()
    # Changing one byte changes the hash.
    p.write_bytes(b"abc123" * 99 + b"abc124")
    assert cache_validation.sha256_file(p) != h1


# T10 — Incomplete cache join is detected.
def test_t10_incomplete_join_detected():
    left = pd.DataFrame({"item_id": ["i1", "i2", "i3"],
                         "q": [0.5, 0.6, 0.7]})
    right = pd.DataFrame({"item_id": ["i1", "i2"],
                          "score_deberta": [0.4, 0.5]})
    rep = cache_validation.validate_join(left, right, "item_id")
    assert rep["status"] == "FAIL"
    assert rep["left_only"] == 1
    assert rep["right_only"] == 0
    rep2 = cache_validation.validate_join(
        left.iloc[:2], right, "item_id")
    assert rep2["status"] == "PASS"
