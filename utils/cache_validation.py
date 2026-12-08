"""N7 cache acquisition and validation (E6 / N7.02, N7.03).

Downloads the seven Phase 1 prediction caches from their GitHub
Releases, fingerprints them, and validates schemas and numerical
integrity *before* any metric is computed.

Licensing / redistribution (protocol Part C, N7.02): the caches are
acquired into a private working directory only. They are NEVER
uploaded to the public V2 repository, to a public Release, or to a
public Kaggle notebook output. ``allow_public_item_cache_upload``
is False in configs/n7_config.json and this module has no upload
path at all.

Provenance note: the recorded file sizes are historical
expectations, not proof of immutability. If no previously recorded
digest exists, the SHA-256 computed here fingerprints the retrieved
version; it does not prove the bytes are historically unchanged.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
from pathlib import Path

import pandas as pd

RELEASE_OWNER = "yeatasim-cse9"
SOURCE_REPO = "medrisk-verify"
RELEASE_DOWNLOAD_BASE = (
    f"https://github.com/{RELEASE_OWNER}/{SOURCE_REPO}/releases/download")
GITHUB_API_BASE = f"https://api.github.com/repos/{RELEASE_OWNER}/{SOURCE_REPO}"

# Protocol Part C, N7.02: exact release tags, asset names and the
# previously recorded sizes (historical expectations).
CACHE_SPECS = {
    "hc_item_profiles.parquet": {
        "tag": "n2-profile-cache",
        "expected_size_bytes": 53995,
        "expected_rows": 1106,
        "required": ["item_id", "cluster_id", "split", "condition",
                     "proposed_answer", "group", "gold_brier_y",
                     "n_sources", "n_windows_scored", "a", "b", "h",
                     "k", "D", "s", "q", "V", "q_simple", "q_hard_gate",
                     "q_joint"],
        "probability_columns": ["a", "b", "s", "q", "q_simple",
                                "q_hard_gate", "q_joint"],
        # Nullable by design (verified against the retrieved cache,
        # 2026-12-08): gold_brier_y is undefined for diagnostic /
        # duplicate-control rows (X2 134 + DUP_NEG 81 + DUP_POS 81
        # = 296 nulls; all 810 canonical S/C/X/I0 rows have it);
        # q_joint was computed only for DEV canonical items
        # (200 non-null; all other rows null). Nulls outside the
        # non-null scope below are counted and reported, never a
        # failure; nulls INSIDE the scope still fail.
        "nullable_columns": ["gold_brier_y", "q_joint"],
        "nonnull_scope": {
            "gold_brier_y": [{"column": "condition",
                              "values": ["S", "C", "X", "I0"]}],
            "q_joint": [{"column": "split", "values": ["dev"]},
                        {"column": "condition",
                         "values": ["S", "C", "X", "I0"]}],
        },
        "id_column": "item_id",
    },
    "hc_window_scores.parquet": {
        "tag": "n2-profile-cache",
        "expected_size_bytes": 186133,
        "expected_rows": 28626,
        "required": ["item_id", "cluster_id", "split", "condition",
                     "source_id", "window_idx", "e_u", "o_u", "n_u",
                     "m_u", "v_u"],
        "probability_columns": ["e_u", "o_u", "n_u", "m_u", "v_u"],
        # item_id is NOT unique here: one item has many windows
        # (28,626 rows / 944 item_ids). The natural key is the
        # (item_id, source_id, window_idx) triple — and even that
        # repeats: Phase 1 stores 2,529 exact-duplicate rows for
        # DUP_POS/DUP_NEG items (identical scores in every column),
        # a documented data quirk, not corruption. Duplicates FAIL
        # only if the same key carries differing scores.
        "id_column": None,
        "composite_key": ["item_id", "source_id", "window_idx"],
        "composite_score_columns": ["e_u", "o_u", "n_u", "m_u", "v_u"],
    },
    "e1_mei_scores.parquet": {
        "tag": "n3-baselines-cache",
        "expected_size_bytes": 43891,
        "expected_rows": 1106,
        "required": ["item_id", "cluster_id", "split", "group",
                     "condition", "proposed_answer", "score_joint",
                     "score_joint_raw", "score_deberta", "score_simple",
                     "score_hard_gate", "score_mrv", "verdict_mrv",
                     "gold_brier_y", "verdict_joint",
                     "verdict_joint_raw", "verdict_deberta"],
        "probability_columns": ["score_joint", "score_joint_raw",
                                "score_deberta", "score_simple",
                                "score_hard_gate", "score_mrv"],
        # gold_brier_y is undefined for diagnostic / duplicate
        # rows (X2 134 + DUP_NEG 81 + DUP_POS 81 = 296 nulls;
        # same pattern as hc_item_profiles).
        "nullable_columns": ["gold_brier_y"],
        "nonnull_scope": {
            "gold_brier_y": [{"column": "condition",
                              "values": ["S", "C", "X", "I0"]}],
        },
        "id_column": "item_id",
    },
    "e3_native_scores.parquet": {
        "tag": "n3-baselines-cache",
        "expected_size_bytes": 228050,
        "expected_rows": 1859,
        "required": ["item_id", "dataset", "cluster_id", "split",
                     "group", "gold", "claim_hash", "n_windows",
                     "score_deberta", "verdict_deberta", "pred_deberta",
                     "score_minicheck", "pred_minicheck", "score_mrv",
                     "verdict_mrv", "pred_mrv"],
        "probability_columns": ["score_deberta", "score_minicheck",
                                "score_mrv"],
        "id_column": "item_id",
    },
    "e4_medhallu_scores.parquet": {
        "tag": "n4-medhallu-cache",
        "expected_size_bytes": 201638,
        "expected_rows": 2000,
        "required": ["pair_id", "question_hash", "answer_type",
                     "difficulty", "hallucination_category",
                     "qwen_joint_score", "qwen_joint_e", "qwen_joint_o",
                     "qwen_joint_n", "minicheck_score", "mrv_score",
                     "mrv_max_opposition", "mrv_q_resp", "mrv_abstain"],
        "probability_columns": ["qwen_joint_score", "qwen_joint_e",
                                "qwen_joint_o", "qwen_joint_n",
                                "minicheck_score", "mrv_score",
                                "mrv_max_opposition", "mrv_q_resp"],
        "id_column": "pair_id",
    },
    # N6 cache schemas were NOT in the N5 PARQUET_SPECS. The protocol
    # (N7.03) requires them to be established from the N6
    # implementation and manifest before validation. Until then they
    # are registered with schema_pending=True and validation reports
    # BLOCKED_SCHEMA_PENDING instead of passing silently.
    "m1_7b_scores.parquet": {
        "tag": "n6-stress-cache",
        "expected_size_bytes": 14629,
        "expected_rows": None,
        "required": [],
        "probability_columns": [],
        "id_column": None,
        "schema_pending": True,
    },
    "n6_scores.parquet": {
        "tag": "n6-stress-cache",
        "expected_size_bytes": 34725,
        "expected_rows": None,
        "required": [],
        "probability_columns": [],
        "id_column": None,
        "schema_pending": True,
    },
}

# Expected record counts (protocol N7.03). N6 counts are None until
# established from the N6 implementation (see above).
EXPECTED_COUNTS = {
    "hc_clusters": 81,
    "hc_source_records": 920,
    "mei_canonical_items": 810,
    "x2_items": 134,
    "duplicate_controls": 162,
    "hc_item_profiles": 1106,
    "hc_window_scores": 28626,
    "e1_records": 1106,
    "scifact_items": 1109,
    "healthfc_items": 750,
    "native_records": 1859,
    "medhallu_pairs": 1000,
    "medhallu_answers": 2000,
    "m1_7b_records": None,
    "n6_records": None,
}


class CacheError(ValueError):
    """Raised when a cache cannot be acquired or validated."""


def sha256_file(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def download_release_file(tag: str, filename: str, dest_dir,
                          expected_size: int | None = None):
    """Download one release asset into ``dest_dir`` via a ``.part``
    file, verify size, then rename to the final name.

    Detects interrupted downloads (T03): the size check runs on the
    completed ``.part`` file before the rename, and a size mismatch
    raises CacheError instead of producing a truncated cache.
    Returns (final_path, metadata dict).
    """
    import requests

    dest_dir = Path(dest_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)
    url = f"{RELEASE_DOWNLOAD_BASE}/{tag}/{filename}"
    part_path = dest_dir / (filename + ".part")
    final_path = dest_dir / filename
    resp = requests.get(url, timeout=300)
    resp.raise_for_status()
    part_path.write_bytes(resp.content)
    size = part_path.stat().st_size
    if expected_size is not None and size != expected_size:
        part_path.unlink(missing_ok=True)
        raise CacheError(
            f"{filename}: downloaded {size} bytes, expected "
            f"{expected_size} (interrupted or changed asset, T03)")
    if size == 0:
        part_path.unlink(missing_ok=True)
        raise CacheError(f"{filename}: downloaded 0 bytes")
    os.replace(part_path, final_path)
    return final_path, {
        "tag": tag,
        "filename": filename,
        "url": url,
        "size_bytes": size,
        "expected_size_bytes": expected_size,
        "size_match": (expected_size is None or size == expected_size),
        "sha256": sha256_file(final_path),
    }


def get_release_metadata(tag: str) -> dict:
    """Fetch release metadata (asset IDs, timestamps) via the GitHub
    API. Read-only; no token required for a public repo."""
    import requests

    resp = requests.get(f"{GITHUB_API_BASE}/releases/tags/{tag}",
                        timeout=60)
    resp.raise_for_status()
    data = resp.json()
    return {
        "tag": data.get("tag_name"),
        "id": data.get("id"),
        "created_at": data.get("created_at"),
        "published_at": data.get("published_at"),
        "assets": [{
            "name": a.get("name"),
            "id": a.get("id"),
            "size": a.get("size"),
            "created_at": a.get("created_at"),
            "updated_at": a.get("updated_at"),
            "download_count": a.get("download_count"),
        } for a in data.get("assets", [])],
    }


def load_parquet_checked(path, spec_name: str) -> pd.DataFrame:
    """Read a Parquet file with PyArrow; reject invalid files (T04)
    instead of returning a partial frame."""
    try:
        df = pd.read_parquet(path)
    except Exception as exc:  # noqa: BLE001 - invalid file, report it
        raise CacheError(
            f"{spec_name}: invalid Parquet file {path}: {exc}") from exc
    if not isinstance(df, pd.DataFrame):
        raise CacheError(f"{spec_name}: not a tabular Parquet file")
    return df


def validate_schema(df: pd.DataFrame, spec_name: str) -> dict:
    """Validate one cache against its spec. Returns a report dict
    with per-test outcomes; never raises on a failed check (the
    caller decides the gate). Raises CacheError only when the spec
    itself has no registered schema (N6 caches, T05 pending)."""
    spec = CACHE_SPECS[spec_name]
    nullable = set(spec.get("nullable_columns", []))
    report = {
        "file": spec_name,
        "tag": spec["tag"],
        "n_rows": int(len(df)),
        "n_columns": int(len(df.columns)),
        "columns": list(df.columns),
        "missing_columns": [],
        "duplicate_id_count": 0,
        "exact_duplicate_window_rows": 0,
        "nonfinite_score_cells": {},
        "probability_out_of_range": {},
        "null_counts": {},
        "expected_rows": spec.get("expected_rows"),
        "row_count_match": None,
        "issues": [],
        "notes": [],
        "status": "PASS",
    }
    if spec.get("schema_pending"):
        report["status"] = "BLOCKED_SCHEMA_PENDING"
        report["issues"].append(
            "schema not yet established from N6 implementation; "
            "validation cannot pass until required columns are "
            "registered (N7.03)")
        return report
    missing = [c for c in spec["required"] if c not in df.columns]
    report["missing_columns"] = missing
    if missing:  # T05
        report["issues"].append(f"missing required columns: {missing}")
    if spec.get("expected_rows") is not None:
        report["row_count_match"] = (
            len(df) == spec["expected_rows"])
        if not report["row_count_match"]:
            report["issues"].append(
                f"row count {len(df)} != expected "
                f"{spec['expected_rows']}")
    id_col = spec.get("id_column")
    if id_col and id_col in df.columns and id_col != "pair_id":
        dup = int(df[id_col].duplicated().sum())
        report["duplicate_id_count"] = dup
        if dup:  # T06
            report["issues"].append(
                f"{dup} duplicate values in id column {id_col}")
    # Composite-key check (window scores): the natural key is
    # (item_id, source_id, window_idx). Exact-duplicate rows
    # (identical scores) are a documented Phase 1 quirk for DUP
    # items — counted and noted, not a failure. Differing scores
    # under one key would indicate corruption and FAIL.
    key_cols = spec.get("composite_key")
    if key_cols and all(c in df.columns for c in key_cols):
        n_extra = int(len(df) - len(df.drop_duplicates(subset=key_cols)))
        report["exact_duplicate_window_rows"] = n_extra
        if n_extra:
            score_cols = [c for c in
                          spec.get("composite_score_columns", [])
                          if c in df.columns]
            differing = 0
            if score_cols:
                nunique = df.groupby(key_cols)[score_cols].nunique()
                differing = int((nunique.max(axis=1) > 1).sum())
            if differing:
                report["issues"].append(
                    f"{differing} composite keys "
                    f"{key_cols} carry differing scores")
            else:
                report["notes"].append(
                    f"{n_extra} exact-duplicate rows under composite "
                    f"key {key_cols} (DUP items, identical scores; "
                    f"documented Phase 1 quirk)")
    # Nulls in required columns (T08-adjacent; unexpected nulls).
    # Nullable columns (documented in the spec) may be null
    # OUTSIDE their non-null scope — those nulls are counted and
    # reported but never fail. Nulls INSIDE the scope still fail
    # (e.g. gold_brier_y missing on a canonical item, q_joint
    # missing on a DEV canonical item).
    for col in spec["required"]:
        if col in df.columns:
            n_null = int(df[col].isna().sum())
            report["null_counts"][col] = n_null
            if n_null:
                if col in nullable:
                    scope = spec.get("nonnull_scope", {}).get(col)
                    if scope:
                        mask = pd.Series(True, index=df.index)
                        for clause in scope:
                            if clause["column"] in df.columns:
                                mask &= df[clause["column"]].isin(
                                    clause["values"])
                            else:
                                mask &= False
                        n_bad = int(df.loc[mask, col].isna().sum())
                        if n_bad:
                            report["issues"].append(
                                f"{n_bad} null values in required "
                                f"column {col} on in-scope rows")
                else:
                    report["issues"].append(
                        f"{n_null} null values in required column {col}")
    # Numeric integrity: finite wherever required (T08), and
    # probability columns inside [0, 1] (T07). The range test is
    # applied ONLY to declared probability columns — counters, raw
    # logits and other quantities have different domains. For
    # nullable columns, NaN is expected and excluded from the
    # finiteness count; only non-null non-finite values fail.
    import numpy as np

    for col in spec["required"]:
        if col not in df.columns:
            continue
        series = df[col]
        if pd.api.types.is_numeric_dtype(series):
            vals = series.to_numpy(dtype=float)
            if col in nullable:
                # NaN is expected in nullable columns; only
                # non-null non-finite values (inf) fail.
                vals = vals[~np.isnan(vals)]
            n_bad = int((~np.isfinite(vals)).sum())
            if n_bad:
                report["nonfinite_score_cells"][col] = n_bad
                report["issues"].append(
                    f"{n_bad} non-finite values in numeric column {col}")
    for col in spec.get("probability_columns", []):
        if col not in df.columns:
            continue
        vals = df[col].to_numpy(dtype=float)
        finite = vals[np.isfinite(vals)]
        n_out = int(((finite < 0.0) | (finite > 1.0)).sum())
        if n_out:
            report["probability_out_of_range"][col] = n_out
            report["issues"].append(
                f"{n_out} values outside [0,1] in probability column "
                f"{col}")
    if report["issues"]:
        report["status"] = "FAIL"
    return report


def validate_medhallu_pairs(df: pd.DataFrame) -> dict:
    """Pair-structure check (N7.03): exactly one truthful and one
    hallucinated answer per pair_id."""
    if "pair_id" not in df.columns or "answer_type" not in df.columns:
        return {"status": "FAIL",
                "issues": ["pair_id/answer_type columns missing"]}
    grouped = df.groupby("pair_id")["answer_type"].apply(set)
    # Do not assume the literal answer_type strings: require exactly
    # two rows per pair with two distinct answer_type values, and
    # report the observed value set for the ledger.
    counts = df.groupby("pair_id").size()
    bad = {pid: sorted(v) for pid, v in grouped.items() if len(v) != 2}
    bad.update({pid: ["n_rows=%d" % int(counts[pid])]
                for pid in counts.index if counts[pid] != 2
                and pid not in bad})
    observed_values = sorted(df["answer_type"].dropna().unique().tolist())
    issues = []
    if bad:
        issues.append(f"{len(bad)} pairs do not have exactly two "
                      f"rows with two distinct answer_type values")
    return {
        "status": "PASS" if not issues else "FAIL",
        "n_pairs": int(df["pair_id"].nunique()),
        "n_bad_pairs": len(bad),
        "observed_answer_type_values": observed_values,
        "issues": issues,
    }


def validate_join(left: pd.DataFrame, right: pd.DataFrame,
                  on: str, how: str = "outer") -> dict:
    """Join-completeness check (T10): report unmatched keys on both
    sides instead of silently dropping rows. The merge is OUTER by
    default — an inner join would hide exactly the unmatched rows
    this check exists to find."""
    if on not in left.columns or on not in right.columns:
        return {"status": "FAIL",
                "issues": [f"join key {on!r} missing on one side"]}
    merged = left.merge(right, on=on, how=how,
                        indicator=True, suffixes=("", "_r"))
    left_only = int((merged["_merge"] == "left_only").sum())
    right_only = int((merged["_merge"] == "right_only").sum())
    issues = []
    if left_only:
        issues.append(f"{left_only} left rows unmatched on {on}")
    if right_only:
        issues.append(f"{right_only} right rows unmatched on {on}")
    return {
        "status": "PASS" if not issues else "FAIL",
        "left_rows": int(len(left)),
        "right_rows": int(len(right)),
        "merged_rows": int(len(merged)),
        "left_only": left_only,
        "right_only": right_only,
        "issues": issues,
    }


def write_cache_manifest(reports: list, out_path) -> dict:
    """Write manifests/n7_cache_manifest.json from per-file reports."""
    manifest = {
        "stage": "N7",
        "work_package": "N7.02",
        "files": reports,
        "n_files": len(reports),
        "n_pass": sum(1 for r in reports if r.get("status") == "PASS"),
        "n_fail": sum(1 for r in reports if r.get("status") == "FAIL"),
        "n_blocked": sum(1 for r in reports
                         if r.get("status", "").startswith("BLOCKED")),
    }
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


# --- Split / leakage helpers (N7.04; pure functions, unit-tested) ---

def check_split_overlap(cluster_sets: dict) -> dict:
    """Pairwise intersections of split cluster sets (T11-T13).

    ``cluster_sets``: {split_name: set of cluster ids}. Returns
    {"<a>_<b>": set(...)} for every unordered pair. Any non-empty
    intersection is a prohibited overlap."""
    names = sorted(cluster_sets)
    out = {}
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            out[f"{a}_{b}"] = set(cluster_sets[a]) & set(cluster_sets[b])
    return out


def check_canonical_composition(profiles_df) -> dict:
    """Validate the canonical HealthContradict item structure
    (N7.04, T15-T17).

    - every cluster: exactly 10 canonical items (S/C/X/I0)
    - every (cluster, proposed_answer): 1 S, 1 C, 2 X, 1 I0
    - every cluster: exactly 2 supported (S) canonical items
    - X2 and duplicate controls are NOT in the primary set: they
      must be absent from the canonical frame passed in.
    Returns {"ok", "bad_cluster_counts", "bad_compositions",
    "bad_supported_counts", "n_clusters"}.
    """
    canon = profiles_df[
        profiles_df["condition"].isin(["S", "C", "X", "I0"])]
    per_cluster = canon.groupby("cluster_id").size()
    bad_counts = {str(k): int(v) for k, v in
                  per_cluster[per_cluster != 10].items()}
    bad_compositions = {}
    for (cid, ans), grp in canon.groupby(["cluster_id",
                                          "proposed_answer"]):
        conds = sorted(grp["condition"].tolist())
        if conds != ["C", "I0", "S", "X", "X"]:
            bad_compositions[f"{cid}|{ans}"] = conds
    n_supported = canon[canon["condition"] == "S"].groupby(
        "cluster_id").size()
    bad_supported = {str(k): int(v) for k, v in
                     n_supported[n_supported != 2].items()}
    # Clusters with zero S items never appear in n_supported.
    all_clusters = set(canon["cluster_id"].unique())
    for cid in all_clusters - set(n_supported.index):
        bad_supported[str(cid)] = 0
    return {
        "ok": not (bad_counts or bad_compositions or bad_supported),
        "bad_cluster_counts": bad_counts,
        "bad_compositions": bad_compositions,
        "bad_supported_counts": bad_supported,
        "n_clusters": len(all_clusters),
    }


def check_one_split_per_cluster(profiles_df) -> dict:
    """Every cluster belongs to exactly one split (T14)."""
    multi = profiles_df.groupby("cluster_id")["split"].nunique()
    bad = {str(k): int(v) for k, v in multi[multi != 1].items()}
    return {"ok": not bad, "bad_clusters": bad,
            "n_clusters": int(len(multi))}
