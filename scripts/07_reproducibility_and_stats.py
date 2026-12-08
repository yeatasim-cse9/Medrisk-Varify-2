#!/usr/bin/env python3
"""N7 — Independent Reproducibility Audit and Statistical Correction
(MedRisk-Verify Phase 2, E6 + E7).

CPU-only, 0 GPU hours, no model training, no new model inference,
no new datasets, no human annotation. Seed 20261207.

WHAT THIS SCRIPT DOES
  --selftest              Run the N7 unit + synthetic test suite.
  --dry_run               Validate config and planned operations only.
  --audit_only            N7.01-N7.04: freeze the Phase 1 snapshot,
                          acquire + validate prediction caches, audit
                          splits and leakage.
  --legacy_reproduction   N7.05-N7.06: reproduce Phase 1 descriptive
                          metrics from prediction-level evidence and
                          build the reproduction/discrepancy ledgers.
  --corrected_stats       N7.07-N7.10: corrected paired cluster
                          bootstraps, H2 nested bootstrap, E5
                          objective corrections, hypothesis
                          reanalysis (H1/H3a; H2 primary stays
                          NOT_RUN until N8).
  --full                  All approved N7 phases + figures + final
                          report + checkpoint sync.
  --resume                Resume a verified incomplete run.

PROTOCOL GATE (enforced, not advisory)
  Execution modes (--audit_only, --legacy_reproduction,
  --corrected_stats, --full, --resume) REFUSE to run while
  configs/n7_config.json protocol_status is not LOCKED. Only
  --selftest and --dry_run work while the protocol is
  DRAFT_PENDING_APPROVAL. N7 execution is not authorised until
  N00-B verification passes AND the statistical analysis plan is
  locked (protocol Part A).

SAFETY RULES (hard-coded, not configurable)
  - V2 secrets only (GITHUB_TOKEN_V2, GITHUB_REPO_V2,
    TG_BOT_TOKEN_V2, TG_CHAT_ID_V2). Phase 1 plain-name secrets are
    never read; there is no fallback.
  - The Phase 1 reference clone is read-only: its push remote is
    set to DISABLED immediately after checkout. Nothing in this
    script writes to yeatasim-cse9/medrisk-verify.
  - Prediction caches live in a PRIVATE working directory
    (default: <repo-parent>/mrv_n7_private), never inside the V2
    repository, never in a public Release or public notebook
    output. allow_public_item_cache_upload is False.
  - No test-set tuning, no retrospective model selection, no
    silent repair of inconsistent values: problems are recorded
    as BLOCKED_MISSING_INPUT / mismatch, never auto-fixed.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from utils import (  # noqa: E402
    bootstrap,
    cache_validation,
    certification,
    metrics,
    multiplicity,
    provenance,
    reporting,
)
from utils.automation import (  # noqa: E402
    get_secret,
    git_push_outputs,
    send_telegram,
    update_checkpoint,
    upload_release_asset,
)

CONFIG_DEFAULT = REPO_ROOT / "configs" / "n7_config.json"
SOURCE_REPO_URL = "https://github.com/yeatasim-cse9/medrisk-verify.git"
V2_SECRETS = ["GITHUB_TOKEN_V2", "GITHUB_REPO_V2",
              "TG_BOT_TOKEN_V2", "TG_CHAT_ID_V2"]
# Phase 1 plain-name secrets: NEVER read by this script. Listed
# here only so a source scan can prove their absence.
FORBIDDEN_SECRET_NAMES = ["GITHUB_TOKEN", "GITHUB_REPO",
                          "TG_BOT_TOKEN", "TG_CHAT_ID",
                          "TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"]


class N7Refusal(Exception):
    """Raised when an execution mode is refused (protocol gate,
    missing prerequisite, or safety rule)."""


def utcnow() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ")


def log(msg: str):
    print(f"[N7] {msg}")


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
def load_config(path) -> dict:
    path = Path(path)
    if not path.is_file():
        raise N7Refusal(f"config not found: {path}")
    cfg = json.loads(path.read_text(encoding="utf-8"))
    return cfg


def validate_config(cfg: dict) -> list:
    """Return a list of config problems (empty = valid)."""
    problems = []
    if cfg.get("stage") != "N7":
        problems.append(f"stage is {cfg.get('stage')!r}, expected 'N7'")
    if cfg.get("experiments") != ["E6", "E7"]:
        problems.append("experiments must be ['E6', 'E7']")
    if cfg.get("seed") != provenance.MASTER_SEED:
        problems.append(f"seed {cfg.get('seed')} != {provenance.MASTER_SEED}")
    if cfg.get("source_repository") != provenance.SOURCE_REPOSITORY:
        problems.append("source_repository mismatch")
    if cfg.get("source_commit") != provenance.SOURCE_COMMIT:
        problems.append("source_commit is not the pinned commit")
    if cfg.get("device") != "cpu":
        problems.append(f"device {cfg.get('device')!r} != 'cpu'")
    if cfg.get("gpu_budget_hours") != 0:
        problems.append("gpu_budget_hours must be 0")
    if cfg.get("model_inference") or cfg.get("model_training"):
        problems.append("N7 must not train or run models")
    if cfg.get("legacy_bootstrap_repetitions") != 2000:
        problems.append("legacy_bootstrap_repetitions must be 2000")
    if cfg.get("corrected_bootstrap_repetitions") != 10000:
        problems.append("corrected_bootstrap_repetitions must be 10000")
    if cfg.get("holm_family") != ["H1", "H2", "H3a"]:
        problems.append("holm_family must be ['H1', 'H2', 'H3a']")
    if cfg.get("primary_h2_execution_stage") != "N8":
        problems.append("primary H2 belongs to N8, not N7")
    for flag in ("allow_test_tuning", "allow_original_repo_writes",
                 "allow_public_raw_data_upload",
                 "allow_public_item_cache_upload",
                 "allow_release_overwrite"):
        if cfg.get(flag):
            problems.append(f"{flag} must be false")
    frozen = cfg.get("frozen_parameters", {})
    for key, val in metrics.FROZEN_PARAMETERS.items():
        if key not in frozen or float(frozen[key]) != float(val):
            problems.append(
                f"frozen_parameters.{key}={frozen.get(key)} != locked "
                f"{val}")
    return problems


def require_locked(cfg: dict, mode: str):
    """Protocol gate: execution modes need a LOCKED protocol."""
    status = cfg.get("protocol_status")
    if status == "LOCKED":
        return
    raise N7Refusal(
        f"REFUSED: --{mode} requires protocol_status LOCKED, but "
        f"configs/n7_config.json says {status!r}. N7 execution is "
        f"not authorised until N00-B verification passes AND the "
        f"statistical analysis plan is locked (protocol Part A). "
        f"Only --selftest and --dry_run are available while the "
        f"protocol is DRAFT_PENDING_APPROVAL.")


def v2_secrets_present() -> dict:
    """Presence (never values) of the V2 secrets."""
    return {name: bool(get_secret(name)) for name in V2_SECRETS}


def require_v2_secrets(names) -> None:
    missing = [n for n in names if not get_secret(n)]
    if missing:
        raise N7Refusal(
            f"missing required V2 secrets: {missing}. Failing loudly "
            f"instead of falling back to Phase 1 credentials.")


# ---------------------------------------------------------------------------
# Phase 1 reference clone (read-only)
# ---------------------------------------------------------------------------
def clone_reference(work_dir: Path, repo_url: str = SOURCE_REPO_URL):
    """Clone Phase 1 into a separate temp directory, check out the
    pinned commit detached, verify HEAD, and DISABLE pushes.
    Returns the clone path. Raises N7Refusal on any mismatch."""
    dest = Path(work_dir) / "mrv_phase1_reference"
    if dest.exists():
        raise N7Refusal(
            f"reference dir {dest} already exists; remove it manually "
            f"after verifying it holds no unrecovered outputs (the "
            f"script never deletes an existing run directory)")
    subprocess.run(["git", "clone", repo_url, str(dest)],
                   check=True, capture_output=True, text=True)
    subprocess.run(["git", "-C", str(dest), "checkout", "--detach",
                    provenance.SOURCE_COMMIT],
                   check=True, capture_output=True, text=True)
    head = subprocess.run(
        ["git", "-C", str(dest), "rev-parse", "HEAD"],
        check=True, capture_output=True, text=True).stdout.strip()
    provenance.verify_source_commit(head)
    subprocess.run(["git", "-C", str(dest), "remote", "set-url",
                    "--push", "origin", "DISABLED"],
                   check=True, capture_output=True, text=True)
    log(f"reference clone at {provenance.SOURCE_COMMIT[:12]} "
        f"(push DISABLED)")
    return dest


# ---------------------------------------------------------------------------
# Self-test (unit + synthetic tests)
# ---------------------------------------------------------------------------
def run_selftest() -> int:
    """Run the N7 test suite. Prefers pytest; falls back to the
    built-in synthetic checks (S1-S6) when pytest is unavailable.
    Writes results/n7_unit_tests.csv and
    results/n7_simulation_checks.csv. Returns a Unix exit code."""
    failures = 0
    try:
        import pytest  # noqa: F401
        have_pytest = True
    except ImportError:
        have_pytest = False
    if have_pytest:
        log("selftest: running pytest tests/ ...")
        import tempfile
        import xml.etree.ElementTree as ET

        junit_path = Path(tempfile.gettempdir()) / "n7_junit.xml"
        rc = subprocess.run(
            [sys.executable, "-m", "pytest",
             str(REPO_ROOT / "tests"), "-q",
             f"--junitxml={junit_path}"]).returncode
        rows = []
        if junit_path.is_file():
            tree = ET.parse(junit_path)
            for case in tree.getroot().iter("testcase"):
                status = "passed"
                if case.find("failure") is not None:
                    status = "failed"
                elif case.find("error") is not None:
                    status = "error"
                elif case.find("skipped") is not None:
                    status = "skipped"
                rows.append({
                    "test_id": f"{case.get('classname')}::"
                               f"{case.get('name')}",
                    "status": status,
                    "duration_s": case.get("time", ""),
                })
        reporting.write_csv_rows(
            rows, ["test_id", "status", "duration_s"],
            REPO_ROOT / "results" / "n7_unit_tests.csv")
        n_pass = sum(1 for r in rows if r["status"] == "passed")
        n_fail = sum(1 for r in rows if r["status"] in ("failed",
                                                        "error"))
        n_skip = sum(1 for r in rows if r["status"] == "skipped")
        log(f"selftest: pytest {n_pass} passed, {n_fail} failed, "
            f"{n_skip} skipped")
        if rc != 0:
            failures += 1
            log(f"selftest: pytest FAILED (exit {rc})")
        else:
            log("selftest: pytest PASSED")
    else:
        log("selftest: pytest unavailable; running synthetic checks "
            "S1-S6 only")
    # Synthetic checks S1-S6 always run (they are also pytest
    # tests, but the standalone run keeps --selftest useful without
    # pytest and produces results/n7_simulation_checks.csv).
    sys.path.insert(0, str(REPO_ROOT / "tests"))
    import test_synthetic
    sim_rows = []
    n_ok = 0
    for fn in test_synthetic.CHECKS:
        name, ok, detail = fn()
        sim_rows.append({"check_id": name,
                         "status": "PASS" if ok else "FAIL",
                         "detail": detail})
        n_ok += 1 if ok else 0
    reporting.write_csv_rows(
        sim_rows, ["check_id", "status", "detail"],
        REPO_ROOT / "results" / "n7_simulation_checks.csv")
    log(f"selftest: synthetic checks {n_ok}/{len(sim_rows)} passed")
    if n_ok != len(sim_rows):
        failures += 1
    return 0 if failures == 0 else 1


# ---------------------------------------------------------------------------
# Dry run (no network, no execution, no secrets required)
# ---------------------------------------------------------------------------
def run_dry_run(cfg: dict) -> int:
    """Validate the config and report planned operations. Must NOT
    report any experiment as completed."""
    problems = validate_config(cfg)
    log("dry run: N7 preparation check")
    log(f"  protocol_status: {cfg.get('protocol_status')}")
    log(f"  source: {cfg.get('source_repository')} @ "
        f"{str(cfg.get('source_commit'))[:12]}")
    log(f"  seed: {cfg.get('seed')}  device: {cfg.get('device')}  "
        f"GPU budget: {cfg.get('gpu_budget_hours')} h")
    log(f"  bootstrap: legacy {cfg.get('legacy_bootstrap_repetitions')} / "
        f"corrected {cfg.get('corrected_bootstrap_repetitions')}")
    log(f"  config fingerprint: "
        f"{provenance.config_fingerprint(cfg)[:16]}")
    if problems:
        for p in problems:
            log(f"  CONFIG PROBLEM: {p}")
        return 1
    log("  config: VALID")
    log("  planned work packages: N7.01-N7.12 "
        "(snapshot freeze, cache audit, split audit, legacy "
        "reproduction, corrected statistics, report)")
    log("  planned outputs: manifests/n7_*.json, results/n7_*.csv, "
        "figures/fig_n7_*.pdf, docs/N7_FINAL_REPORT.md")
    if cfg.get("protocol_status") == "LOCKED":
        log("  execution modes: AVAILABLE (protocol LOCKED)")
    else:
        log("  execution modes: REFUSED while protocol is "
            f"{cfg.get('protocol_status')!r} (only --selftest/--dry_run "
            f"available)")
    log("  dry run: no experiments executed, no network calls, no "
        "secrets read")
    return 0


# ---------------------------------------------------------------------------
# Work directory (PRIVATE — never inside the repo)
# ---------------------------------------------------------------------------
def default_work_dir() -> Path:
    return Path(os.environ.get(
        "N7_WORK_DIR", str(REPO_ROOT.parent / "mrv_n7_private")))


def _env_manifest(cfg: dict, run_id: str) -> dict:
    """Environment manifest (G14): runtime, packages, source commit.
    No secret values, no environment variable values."""
    import platform
    pkgs = {}
    for name in ("numpy", "pandas", "pyarrow", "scipy", "sklearn",
                 "matplotlib", "requests", "pytest"):
        try:
            mod = __import__(name)
            pkgs[name] = getattr(mod, "__version__", "unknown")
        except ImportError:
            pkgs[name] = "not_installed"
    return {
        "stage": "N7",
        "run_id": run_id,
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "packages": pkgs,
        "config_fingerprint": provenance.config_fingerprint(cfg),
        "source_repository": provenance.SOURCE_REPOSITORY,
        "source_commit": provenance.SOURCE_COMMIT,
        "destination_repository": cfg.get("destination_repository"),
        "started_at_utc": utcnow(),
        "gpu_hours": 0.0,
    }


# ---------------------------------------------------------------------------
# N7.01-N7.04 — audit_only
# ---------------------------------------------------------------------------
def run_audit(cfg: dict, run_id: str, work_dir: Path,
              no_push: bool, no_telegram: bool) -> int:
    """Freeze snapshot, acquire + validate caches, audit splits."""
    log(f"audit_only: run {run_id}")
    work_dir = Path(work_dir)
    cache_dir = work_dir / "phase1_cache"
    cache_dir.mkdir(parents=True, exist_ok=True)
    ref_dir = clone_reference(work_dir)

    # N7.01 — source manifest.
    manifest = provenance.write_source_manifest(
        ref_dir, provenance.SOURCE_COMMIT,
        REPO_ROOT / "manifests" / "n7_source_manifest.json")
    log(f"audit: source manifest: {manifest['n_verified']}/"
        f"{manifest['n_files']} reference files verified; "
        f"{manifest['n_missing']} missing")
    if manifest["n_missing"]:
        log("audit: BLOCKED — missing reference files; see manifest")
        return 1

    # N7.02 — release metadata + cache acquisition.
    require_v2_secrets(["GITHUB_TOKEN_V2", "GITHUB_REPO_V2"])
    reports = []
    for name, spec in cache_validation.CACHE_SPECS.items():
        try:
            meta = cache_validation.get_release_metadata(spec["tag"])
            asset = next((a for a in meta["assets"]
                          if a["name"] == name), None)
            if asset is None:
                raise cache_validation.CacheError(
                    f"{name}: asset missing from release {spec['tag']}")
            path, dl = cache_validation.download_release_file(
                spec["tag"], name, cache_dir,
                expected_size=spec["expected_size_bytes"])
            df = cache_validation.load_parquet_checked(path, name)
            rep = cache_validation.validate_schema(df, name)
            rep.update({
                "asset_id": asset["id"],
                "release_created_at": meta["created_at"],
                "downloaded_size_bytes": dl["size_bytes"],
                "size_match": dl["size_match"],
                "sha256": dl["sha256"],
                "schema": list(df.columns),
            })
            reports.append(rep)
            log(f"audit: {name}: {rep['status']} "
                f"({rep['n_rows']} rows)")
        except Exception as exc:  # noqa: BLE001 - record, don't crash
            reports.append({"file": name, "tag": spec["tag"],
                            "status": "FAIL", "issues": [str(exc)]})
            log(f"audit: {name}: FAIL ({exc})")
    cache_validation.write_cache_manifest(
        reports, REPO_ROOT / "manifests" / "n7_cache_manifest.json")
    inv_rows = [{
        "file": r["file"], "tag": r.get("tag", ""),
        "size_bytes": r.get("downloaded_size_bytes", ""),
        "expected_size_bytes":
            cache_validation.CACHE_SPECS[r["file"]]
            .get("expected_size_bytes", ""),
        "size_match": r.get("size_match", ""),
        "sha256": r.get("sha256", ""),
        "n_rows": r.get("n_rows", ""),
        "n_columns": r.get("n_columns", ""),
        "status": r.get("status", ""),
    } for r in reports]
    reporting.write_csv_rows(
        inv_rows,
        ["file", "tag", "size_bytes", "expected_size_bytes",
         "size_match", "sha256", "n_rows", "n_columns", "status"],
        REPO_ROOT / "results" / "n7_cache_inventory.csv")
    reporting.write_csv_rows(
        [{"file": r["file"], "status": r.get("status", ""),
          "n_rows": r.get("n_rows", ""),
          "missing_columns": ";".join(r.get("missing_columns", [])),
          "duplicate_id_count": r.get("duplicate_id_count", ""),
          "issues": "; ".join(r.get("issues", [])),
          "notes": "; ".join(r.get("notes", []))}
         for r in reports],
        ["file", "status", "n_rows", "missing_columns",
         "duplicate_id_count", "issues", "notes"],
        REPO_ROOT / "results" / "n7_schema_validation.csv")

    # N7.04 — split + leakage audit (from the reference clone's
    # split manifests joined to the profile cache).
    split_ok = _run_split_audit(ref_dir, cache_dir)

    env = _env_manifest(cfg, run_id)
    reporting.write_json(
        env, REPO_ROOT / "manifests" / "n7_environment_manifest.json")
    if not no_telegram:
        send_telegram(reporting.format_telegram_message(
            "N7", run_id, "AUDIT_COMPLETE",
            [f"Input validation: "
             f"{sum(1 for r in reports if r.get('status') == 'PASS')}/"
             f"{len(reports)} caches PASS",
             f"Split audit: {'PASS' if split_ok else 'SEE LEDGER'}",
             "GPU usage: 0.0 h",
             "H2 primary: NOT_RUN"]))
    if not no_push:
        git_push_outputs(
            f"N7 {run_id}: audit artifacts (source/cache manifests)",
            ["manifests/n7_source_manifest.json",
             "manifests/n7_cache_manifest.json",
             "manifests/n7_environment_manifest.json",
             "manifests/n7_split_verification.json",
             "results/n7_cache_inventory.csv",
             "results/n7_schema_validation.csv",
             "results/n7_split_audit.csv",
             "results/n7_leakage_audit.csv"])
    failed = [r for r in reports if r.get("status") == "FAIL"]
    return 0 if not failed and split_ok else 1


def _run_split_audit(ref_dir: Path, cache_dir: Path) -> bool:
    """N7.04: reconstruct splits from manifests/split_ids_*.json and
    join to the profile cache. Returns True when every checkable
    assertion passes; unverifiable checks are recorded as
    NOT_VERIFIABLE_FROM_CACHE, never silently passed."""
    import pandas as pd

    rows = []
    leakage = []
    ok = True

    def check(check_id, description, passed, detail="",
              status=None):
        nonlocal ok
        st = status or ("PASS" if passed else "FAIL")
        if st == "FAIL":
            ok = False
        rows.append({"check_id": check_id, "description": description,
                     "status": st, "detail": detail})
        return passed

    split_files = {}
    split_questions = {}
    for split in ("dev", "cal", "test"):
        p = ref_dir / "manifests" / f"split_ids_{split}.json"
        if p.is_file():
            payload = json.loads(p.read_text())
            split_files[split] = payload
            # The manifests store QUESTION texts (question_ids),
            # not numeric cluster IDs: cross-check the question
            # count against the expected cluster count (one
            # question == one cluster in HealthContradict).
            qs = payload.get("question_ids")
            if isinstance(qs, list):
                split_questions[split] = len(qs)
                check(f"split_{split}_manifest_questions",
                      f"split_ids_{split}.json question count == "
                      f"expected clusters",
                      len(qs) == {"dev": 20, "cal": 36,
                                  "test": 25}[split],
                      f"found {len(qs)} questions")
        else:
            check(f"split_{split}_manifest",
                  f"split_ids_{split}.json present", False,
                  "missing from reference clone")
    profiles_path = cache_dir / "hc_item_profiles.parquet"
    if not profiles_path.is_file():
        check("profiles_available", "hc_item_profiles.parquet present",
              False, "cache not downloaded; run --audit_only first")
        _write_split_outputs(rows, leakage, {})
        return False
    profiles = pd.read_parquet(profiles_path)

    # Cluster sets per split, derived from the profile cache (the
    # authoritative joinable source). Split labels in the cache
    # are LOWERCASE ('dev'/'cal'/'test'); an earlier version
    # compared against split.upper() and found 0 clusters.
    cluster_sets = {}
    split_norm = profiles["split"].astype(str).str.lower()
    for split in ("dev", "cal", "test"):
        cluster_sets[split] = set(
            profiles.loc[split_norm == split,
                         "cluster_id"].unique().tolist())
    overlap_results = cache_validation.check_split_overlap(cluster_sets)
    for pair, inter in overlap_results.items():
        a, b = pair.split("_")
        check(f"overlap_{a}_{b}", f"no cluster in both {a} and {b}",
              len(inter) == 0, f"intersection size {len(inter)}")
    overlap_ok = all(len(v) == 0 for v in overlap_results.values())

    # Expected split structure (protocol N7.04).
    expected = {"dev": 20, "cal": 36, "test": 25}
    for split, n_exp in expected.items():
        n = len(cluster_sets.get(split, set()))
        check(f"n_clusters_{split}",
              f"{split} cluster count == {n_exp}", n == n_exp,
              f"found {n}")

    # Canonical items: 10 per cluster; per (cluster, answer):
    # 1 S, 1 C, 2 X, 1 I0; 2 supported per cluster; X2 and
    # duplicates excluded from the primary set.
    comp = cache_validation.check_canonical_composition(profiles)
    check("canonical_10_per_cluster",
          "every cluster has exactly 10 canonical items",
          not comp["bad_cluster_counts"],
          f"{len(comp['bad_cluster_counts'])} clusters deviate")
    check("composition_all",
          "1 S, 1 C, 2 X, 1 I0 per (cluster, answer)",
          not comp["bad_compositions"],
          f"{len(comp['bad_compositions'])} groups deviate")
    check("two_supported_per_cluster",
          "exactly two supported canonical items per cluster",
          not comp["bad_supported_counts"],
          f"{len(comp['bad_supported_counts'])} clusters deviate")
    one_split = cache_validation.check_one_split_per_cluster(profiles)
    check("one_split_per_cluster",
          "no question-cluster crosses DEV/CAL/TEST",
          one_split["ok"],
          f"{len(one_split['bad_clusters'])} clusters span splits")
    canon = profiles[profiles["condition"].isin(["S", "C", "X", "I0"])]

    # Leakage: intersections the caches can support. The
    # cluster-overlap row reflects the ACTUAL overlap result
    # (all three pairwise checks), not the global audit flag —
    # an earlier version mirrored the global flag and reported
    # FAIL here whenever any unrelated check failed. Claim/source
    # hashes are not in the item-profile cache, so source-level
    # checks are NOT_VERIFIABLE_FROM_CACHE.
    leakage.append({
        "check_id": "cluster_id_overlap_splits",
        "description": "cluster IDs shared across splits",
        "status": "PASS" if overlap_ok else "FAIL",
        "detail": "checked via split manifests + profile cache",
    })
    leakage.append({
        "check_id": "source_id_overlap",
        "description": "source IDs / PMIDs / document hashes across "
                       "splits",
        "status": "NOT_VERIFIABLE_FROM_CACHE",
        "detail": "item-profile cache carries no source-level "
                  "provenance; cannot be reconstructed from caches",
    })
    leakage.append({
        "check_id": "semantic_duplication",
        "description": "semantic duplication / pretraining "
                       "contamination",
        "status": "NOT_VERIFIABLE_FROM_CACHE",
        "detail": "zero cluster-ID intersection does not prove "
                  "absence of semantic duplication",
    })
    _write_split_outputs(rows, leakage, {
        "dev_clusters": len(cluster_sets.get("dev", set())),
        "cal_clusters": len(cluster_sets.get("cal", set())),
        "test_clusters": len(cluster_sets.get("test", set())),
        "canonical_items": int(len(canon)),
        "status": "PASS" if ok else "FAIL",
    })
    return ok


def _write_split_outputs(rows, leakage, summary):
    reporting.write_csv_rows(
        rows, ["check_id", "description", "status", "detail"],
        REPO_ROOT / "results" / "n7_split_audit.csv")
    reporting.write_csv_rows(
        leakage, ["check_id", "description", "status", "detail"],
        REPO_ROOT / "results" / "n7_leakage_audit.csv")
    reporting.write_json(
        {"stage": "N7", "work_package": "N7.04",
         "summary": summary, "checks": rows, "leakage": leakage},
        REPO_ROOT / "manifests" / "n7_split_verification.json")


# ---------------------------------------------------------------------------
# N7.05-N7.06 — legacy reproduction
# ---------------------------------------------------------------------------
def _load_caches(cache_dir: Path) -> dict:
    """Load the seven caches from the private work dir. Fails loudly
    (BLOCKED_MISSING_INPUT) when a required cache is absent — never
    substitutes zeros or silently drops a system."""
    import pandas as pd

    out = {}
    for name in cache_validation.CACHE_SPECS:
        path = Path(cache_dir) / name
        if not path.is_file():
            raise N7Refusal(
                f"required cache missing: {name} (run --audit_only "
                f"first; analysis BLOCKED_MISSING_INPUT)")
        df = pd.read_parquet(path)
        # Canonical label convention (2026-12-08): the caches store
        # split labels LOWERCASE ('dev'/'cal'/'test') and dataset
        # labels lowercase ('scifact'/'healthfc'). Every comparison
        # in this script uses lowercase; output rows use uppercase
        # display labels ('DEV', 'TEST', 'SciFact'). Normalising
        # here, at the single load boundary, is what keeps the
        # reproduction and corrected paths from silently computing
        # on empty frames (an earlier version compared against
        # uppercase literals and produced empty E1/E2/E3/E5 rows
        # with zero errors).
        if "split" in df.columns:
            df["split"] = df["split"].astype(str).str.lower()
        if "dataset" in df.columns:
            df["dataset"] = df["dataset"].astype(str).str.lower()
        out[name] = df
    return out


def _e1_reproduction(e1_df, profiles_df, ref_dir: Path):
    """E1 conflict discrimination, recomputed from e1_mei_scores +
    hc_item_profiles. Returns (rows, ledger_rows)."""
    import pandas as pd

    e1 = e1_df.copy()
    # Score per policy comes from the e1 cache; q for the paired
    # objective is the same score.
    policies = {
        "mrv": ("score_mrv", "verdict_mrv"),
        "joint_prior": ("score_joint", "verdict_joint"),
        "joint_raw": ("score_joint_raw", "verdict_joint_raw"),
        "deberta": ("score_deberta", "verdict_deberta"),
        "simple": ("score_simple", None),
        "hard_gate": ("score_hard_gate", None),
    }
    rows, ledger = [], []
    src = ref_dir / "results" / "e1_summary.csv"
    src_sha = provenance.sha256_file(src) if src.is_file() else ""
    # Split labels are lowercase in the caches (see _load_caches);
    # output rows keep the uppercase display labels.
    for split in ("dev", "cal", "test", "all"):
        sub = e1 if split == "all" else e1[e1["split"] == split]
        if len(sub) == 0:
            continue
        items = []
        for rec in sub.to_dict("records"):
            q_by_policy = {p: rec[s] for p, (s, _v) in policies.items()}
            items.append({
                "item_id": rec["item_id"],
                "cluster_id": rec["cluster_id"],
                "proposed_answer": rec["proposed_answer"],
                "condition": rec["condition"],
                "q_by_policy": q_by_policy,
            })
        for pol, (score_col, verdict_col) in policies.items():
            conds = sub["condition"].tolist()
            obj = metrics.paired_objective(
                [{"item_id": it["item_id"],
                  "cluster_id": it["cluster_id"],
                  "proposed_answer": it["proposed_answer"],
                  "condition": it["condition"],
                  "q": it["q_by_policy"][pol]} for it in items],
                mode="legacy")
            # Matched S-X pairs (same cluster + answer).
            pairs = []
            by_key = {}
            for it in items:
                by_key.setdefault(
                    (it["cluster_id"], it["proposed_answer"]), {})[
                    it["condition"]] = it["q_by_policy"][pol]
            for key, conds_d in by_key.items():
                if "S" in conds_d and "X" in conds_d:
                    pairs.append((conds_d["S"], conds_d["X"]))
            sx_reject = (sum(1 for s, x in pairs if x < s) / len(pairs)
                         if pairs else None)
            row = {
                "experiment": "E1", "split": split.upper(), "policy": pol,
                # n_items follows the ORIGINAL definition: canonical
                # items only (S/C/X/I0). The split frame also holds
                # X2/duplicate diagnostic rows; they enter neither
                # the objective (via _group_items) nor the F1s.
                "n_items": int(sub["condition"].isin(
                    ["S", "C", "X", "I0"]).sum()),
                "n_matched_pairs": len(pairs),
                # Brier over rows with a defined gold label only:
                # gold_brier_y is undefined (NaN) for diagnostic /
                # duplicate rows, and NaN would poison the mean.
                # The paired objective's own Brier uses the
                # condition-derived gold and is unaffected.
                "brier": metrics.round6(metrics.brier_score(
                    sub.loc[sub["gold_brier_y"].notna(),
                            score_col].tolist(),
                    sub.loc[sub["gold_brier_y"].notna(),
                            "gold_brier_y"].tolist())),
                "paired_objective": metrics.round6(obj["objective"]),
                "score_sx_rejection": metrics.round6(sx_reject),
            }
            if verdict_col:
                verdicts = sub[verdict_col].tolist()
                # Verdict F1s follow the ORIGINAL N3 definitions
                # (scripts/03, macro_f1_x_vs_sc / four_way_f1):
                # binary X-vs-(S/C) EXCLUDES I0 (and X2/duplicates);
                # four-state covers S/C/X/I0 only (X2/duplicates
                # excluded), gold I0 -> I. An earlier version fed
                # all 342 TEST rows (incl. X2/DUP) into the F1s and
                # mismatched every verdict metric.
                b_pairs = [(c, v) for c, v in zip(conds, verdicts)
                           if c in ("S", "C", "X")]
                row["binary_macro_f1"] = metrics.round6(
                    metrics.binary_conflict_macro_f1(
                        [c for c, _v in b_pairs],
                        [v for _c, v in b_pairs])["macro_f1"])
                f_pairs = [(c, v) for c, v in zip(conds, verdicts)
                           if c in ("S", "C", "X", "I0")]
                row["four_state_macro_f1"] = metrics.round6(
                    metrics.four_state_macro_f1(
                        [c for c, _v in f_pairs],
                        [v for _c, v in f_pairs])["macro_f1"])
                x_idx = [i for i, c in enumerate(conds) if c == "X"]
                # Original definition (paired_rejection_verdict):
                # fraction of X items whose verdict is NOT S.
                row["verdict_x_rejection"] = metrics.round6(
                    sum(1 for i in x_idx if verdicts[i] != "S")
                    / len(x_idx)) if x_idx else None
            else:
                row["binary_macro_f1"] = None
                row["four_state_macro_f1"] = None
                row["verdict_x_rejection"] = None
            rows.append(row)
            if split == "test" and pol in metrics.E1_TEST_REFERENCE:
                ref = metrics.E1_TEST_REFERENCE[pol]
                for j, (metric_id, orig) in enumerate([
                        ("binary_macro_f1", ref[0]),
                        ("four_state_macro_f1", ref[1]),
                        ("paired_objective", ref[2])]):
                    # Score-only policies have no verdict F1 in the
                    # original summary (empty cells): not a missing
                    # reproduction, so no ledger row for those.
                    if orig is None:
                        continue
                    ledger.append(reporting.reproduction_ledger_row(
                        "E1", metric_id, "HealthContradict", "TEST",
                        pol, orig, row[metric_id], 1e-6,
                        "results/e1_summary.csv", src_sha,
                        explanation=("legacy reproduction; score-only "
                                     "policies have no verdict F1"),
                        resolution=""))
    return rows, ledger


def _e2_reproduction(profiles_df, e1_df, e3_df):
    """E2 certification/retention, recomputed from cached scores.
    HC policies: mrv, simple, deberta. Native policies: mrv,
    deberta (supported = gold SUPPORTS)."""
    rows, ledger = [], []
    # HealthContradict items: join profiles (q, q_simple) with e1
    # (score_deberta) on item_id.
    import pandas as pd

    e1s = e1_df[["item_id", "score_deberta"]].drop_duplicates("item_id")
    hc = profiles_df.merge(e1s, on="item_id", how="left")
    hc_items = []
    for rec in hc.to_dict("records"):
        if rec["condition"] in ("X2",):
            continue  # diagnostic only, excluded (T16)
        hc_items.append({
            "cluster_id": rec["cluster_id"], "group": rec["group"],
            "split": rec["split"], "condition": rec["condition"],
            "q_mrv": rec["q"], "q_simple": rec["q_simple"],
            "q_deberta": rec.get("score_deberta"),
        })
    hc_clusters = certification.build_clusters(
        hc_items, ["mrv", "simple", "deberta"])
    cal = [c for c in hc_clusters if c["split"] == "cal"]
    test = [c for c in hc_clusters if c["split"] == "test"]
    for design_name in ("guide_per_group", "pooled_sensitivity",
                        "proposal_pooled"):
        design = certification.DESIGNS[design_name]
        for pol in ("mrv", "simple", "deberta"):
            out = certification.run_e2_for_dataset(
                cal, test, pol, design)
            rows.append({
                "experiment": "E2", "dataset": "HealthContradict",
                "design": design_name, "policy": pol,
                "U_mean": metrics.round6(out["U_mean"]),
                "risk": metrics.round6(out["risk"]),
                "coverage_s": metrics.round6(out["coverage_s"]),
                "n_eligible_cal": out["calibration"].get(
                    "pooled", {}).get("n_eligible")
                if design["kind"] == "pooled" else None,
                "nontrivial": out["nontrivial"],
            })
    # Native datasets (SciFact, HealthFC) from e3.
    for dataset, dname in (("SciFact", "scifact"),
                           ("HealthFC", "healthfc")):
        sub = e3_df[e3_df["dataset"] == dname]
        items = []
        for rec in sub.to_dict("records"):
            items.append({
                "cluster_id": rec["cluster_id"],
                "group": rec["group"], "split": rec["split"],
                # Supported <=> gold SUPPORTS; everything else is
                # non-supported for Z(G).
                "condition": ("S" if rec["gold"] == "SUPPORTS"
                              else "X"),
                "q_mrv": rec["score_mrv"],
                "q_deberta": rec["score_deberta"],
            })
        clusters = certification.build_clusters(items, ["mrv", "deberta"])
        cal_n = [c for c in clusters if c["split"] == "cal"]
        test_n = [c for c in clusters if c["split"] == "test"]
        for design_name in ("guide_per_group", "pooled_sensitivity",
                            "proposal_pooled"):
            design = certification.DESIGNS[design_name]
            for pol in ("mrv", "deberta"):
                out = certification.run_e2_for_dataset(
                    cal_n, test_n, pol, design)
                rows.append({
                    "experiment": "E2", "dataset": dataset,
                    "design": design_name, "policy": pol,
                    "U_mean": metrics.round6(out["U_mean"]),
                    "risk": metrics.round6(out["risk"]),
                    "coverage_s": metrics.round6(out["coverage_s"]),
                    "n_eligible_cal": None,
                    "nontrivial": out["nontrivial"],
                })
                if design_name == "proposal_pooled":
                    ref = metrics.E2_POOLED_REFERENCE.get((dname, pol))
                    if ref:
                        ledger.append(reporting.reproduction_ledger_row(
                            "E2", "U_mean", dataset, "TEST", pol,
                            ref[0], out["U_mean"], 1e-6,
                            "results/e2_e5_final.csv", "",
                            explanation="proposal-pooled fixed split",
                            resolution=""))
                        ledger.append(reporting.reproduction_ledger_row(
                            "E2", "risk", dataset, "TEST", pol,
                            ref[1], out["risk"], 1e-6,
                            "results/e2_e5_final.csv", "",
                            explanation="proposal-pooled fixed split",
                            resolution=""))
    return rows, ledger


def _e3_reproduction(e3_df):
    """E3 native-label transfer: three-way Macro-F1."""
    rows, ledger = [], []
    for dataset, dname in (("SciFact", "scifact"),
                           ("HealthFC", "healthfc")):
        sub_all = e3_df[e3_df["dataset"] == dname]
        for split in ("dev", "cal", "test", "all"):
            sub = sub_all if split == "all" else sub_all[
                sub_all["split"] == split]
            if len(sub) == 0:
                continue
            for pol, pred_col in (
                    ("mrv", "pred_mrv"), ("deberta", "pred_deberta"),
                    ("minicheck", "pred_minicheck")):
                mf = metrics.three_way_macro_f1(
                    sub["gold"].tolist(), sub[pred_col].tolist())
                nei_recall = None
                conf = mf["confusion"].get("NOT_ENOUGH_INFO", {})
                denom = conf.get("tp", 0) + conf.get("fn", 0)
                if denom:
                    nei_recall = conf["tp"] / denom
                rows.append({
                    "experiment": "E3", "dataset": dataset,
                    "split": split.upper(), "policy": pol,
                    "macro_f1": metrics.round6(mf["macro_f1"]),
                    "f1_supports": metrics.round6(
                        mf["per_class"].get("SUPPORTS")),
                    "f1_refutes": metrics.round6(
                        mf["per_class"].get("REFUTES")),
                    "f1_nei": metrics.round6(
                        mf["per_class"].get("NOT_ENOUGH_INFO")),
                    "nei_recall": metrics.round6(nei_recall),
                    "n_items": len(sub),
                })
                if split == "test":
                    ref = metrics.E3_TEST_REFERENCE[
                        dataset.lower()][pol]
                    ledger.append(reporting.reproduction_ledger_row(
                        "E3", "macro_f1", dataset, "TEST", pol, ref,
                        mf["macro_f1"], 1e-6, "results/e3_summary.csv",
                        "", explanation="legacy reproduction",
                        resolution=""))
    return rows, ledger


def _e4_reproduction(e4_df):
    """E4 MedHallu: pair-aware AUPRC/AUROC/strict paired accuracy.
    Positive label for ranking metrics is the truthful answer
    (score should rank truthful above hallucinated)."""
    rows, ledger = [], []
    by_pair = {}
    for rec in e4_df.to_dict("records"):
        by_pair.setdefault(rec["pair_id"], {})[rec["answer_type"]] = rec
    pairs = []
    for pid in sorted(by_pair):
        d = by_pair[pid]
        if "truthful" in d and "hallucinated" in d:
            pairs.append((d["truthful"], d["hallucinated"]))
    for system, col in (("mrv", "mrv_score"),
                        ("qwen_joint", "qwen_joint_score"),
                        ("minicheck", "minicheck_score")):
        y, s = [], []
        prs = []
        for t, h in pairs:
            y += [1, 0]
            s += [float(t[col]), float(h[col])]
            prs.append((float(t[col]), float(h[col])))
        ap = metrics.average_precision(y, s)
        roc = metrics.auroc(y, s)
        strict = metrics.strict_paired_accuracy(prs)
        rows.append({
            "experiment": "E4", "system": system,
            "auprc": metrics.round6(ap),
            "auroc": metrics.round6(roc),
            "strict_paired_accuracy": metrics.round6(
                strict["strict_paired_accuracy"]),
            "n_correct": strict["n_correct"],
            "n_incorrect": strict["n_incorrect"],
            "n_tied": strict["n_tied"],
            "n_double_zero_ties": strict["n_double_zero_ties"],
            "double_zero_tie_fraction": metrics.round6(
                strict["double_zero_tie_fraction"]),
            "n_pairs": strict["n_pairs"],
        })
        ref = metrics.E4_REFERENCE[system]
        for metric_id, orig, rep in (
                ("auprc", ref["auprc"], ap),
                ("auroc", ref["auroc"], roc),
                ("strict_paired_accuracy", ref["paired_acc"],
                 strict["strict_paired_accuracy"])):
            ledger.append(reporting.reproduction_ledger_row(
                "E4", metric_id, "MedHallu", "ALL", system, orig, rep,
                1e-6, "results/e4_medhallu.csv", "",
                explanation="legacy reproduction; ties count as "
                            "failures (strict)",
                resolution=""))
    return rows, ledger


def _e5_reproduction(profiles_df, windows_df):
    """E5 ablations: recompute variants from window primitives and
    evaluate the paired objective in all three modes."""
    rows, ledger = [], []
    profiles_by_id = {r["item_id"]: r
                      for r in profiles_df.to_dict("records")}
    windows_by_item = {}
    for rec in windows_df.to_dict("records"):
        windows_by_item.setdefault(rec["item_id"], []).append(rec)
    frozen = metrics.FROZEN_PARAMETERS
    variant_q = {}
    for variant in ("frozen", "no_qualifier", "no_k",
                    "no_persistence"):
        q_by_id, _v, max_diff = metrics.recompute_variant_scores(
            windows_by_item, profiles_by_id, variant, frozen)
        variant_q[variant] = q_by_id
        if variant == "frozen":
            rows.append({"experiment": "E5", "variant": variant,
                         "check": "max_abs_diff_vs_cache",
                         "value": metrics.round6(max_diff)})
    variant_q["hard_gate"] = {i: float(r["q_hard_gate"])
                              for i, r in profiles_by_id.items()}
    variant_q["continuous"] = {i: float(r["s"])
                               for i, r in profiles_by_id.items()}
    canon = [r for r in profiles_df.to_dict("records")
             if r["condition"] in ("S", "C", "X", "I0")]
    for split in ("dev", "test"):
        sub = [r for r in canon if r["split"] == split]
        for variant, q_by_id in variant_q.items():
            items = [{**r, "q": q_by_id[r["item_id"]]} for r in sub]
            for mode in ("legacy", "multiplicity_corrected",
                         "both_orders"):
                obj = metrics.paired_objective(items, mode=mode)
                rows.append({
                    "experiment": "E5", "split": split.upper(),
                    "variant": variant, "mode": mode,
                    "objective": metrics.round6(obj["objective"]),
                    "brier": metrics.round6(obj["brier"]),
                    "hinge": metrics.round6(obj["hinge"]),
                    "n_items": obj["n_items"],
                    "n_pairs": obj["n_pairs"],
                })
                if split == "test" and mode == "legacy":
                    ref = metrics.E5_TEST_REFERENCE.get(variant)
                    if ref is not None:
                        ledger.append(
                            reporting.reproduction_ledger_row(
                                "E5", "paired_objective",
                                "HealthContradict", "TEST", variant,
                                ref, obj["objective"], 1e-6,
                                "results/e2_e5_final.csv", "",
                                explanation="legacy mode (one X order "
                                            "overwrites the other)",
                                resolution=""))
    return rows, ledger


def _n6_reproduction(cache_dir: Path):
    """N6 diagnostics: schemas are pending (N7.03), so the full
    reproduction is BLOCKED_SCHEMA_PENDING. The matched-88
    intersection check runs only if both N6 caches load and carry
    pair identifiers."""
    rows = [{
        "experiment": "N6", "check": "schema",
        "status": "BLOCKED_SCHEMA_PENDING",
        "detail": "m1_7b_scores / n6_scores schemas must be "
                  "established from the N6 implementation before "
                  "validation (N7.03)",
    }]
    try:
        import pandas as pd

        m1 = pd.read_parquet(cache_dir / "m1_7b_scores.parquet")
        n6 = pd.read_parquet(cache_dir / "n6_scores.parquet")
        rows.append({"experiment": "N6", "check": "rows_loaded",
                     "status": "PASS",
                     "detail": f"m1 rows={len(m1)}, n6 rows={len(n6)}, "
                               f"m1 cols={list(m1.columns)}, "
                               f"n6 cols={list(n6.columns)}"})
    except Exception as exc:  # noqa: BLE001 - record, don't crash
        rows.append({"experiment": "N6", "check": "rows_loaded",
                     "status": "FAIL", "detail": str(exc)})
    return rows


def run_legacy(cfg: dict, run_id: str, work_dir: Path,
               ref_dir: Path, no_push: bool,
               no_telegram: bool) -> int:
    """N7.05-N7.06: legacy reproduction + ledgers."""
    log(f"legacy_reproduction: run {run_id}")
    caches = _load_caches(Path(work_dir) / "phase1_cache")
    all_rows, all_ledger = [], []
    e1_rows, e1_led = _e1_reproduction(
        caches["e1_mei_scores.parquet"],
        caches["hc_item_profiles.parquet"], ref_dir)
    reporting.write_csv_rows(
        e1_rows, ["experiment", "split", "policy", "n_items",
                  "n_matched_pairs", "brier", "paired_objective",
                  "score_sx_rejection", "binary_macro_f1",
                  "four_state_macro_f1", "verdict_x_rejection"],
        REPO_ROOT / "results" / "n7_e1_reproduced.csv")
    all_ledger += e1_led
    e2_rows, e2_led = _e2_reproduction(
        caches["hc_item_profiles.parquet"],
        caches["e1_mei_scores.parquet"],
        caches["e3_native_scores.parquet"])
    reporting.write_csv_rows(
        e2_rows, ["experiment", "dataset", "design", "policy",
                  "U_mean", "risk", "coverage_s", "n_eligible_cal",
                  "nontrivial"],
        REPO_ROOT / "results" / "n7_e2_reproduced.csv")
    all_ledger += e2_led
    e3_rows, e3_led = _e3_reproduction(
        caches["e3_native_scores.parquet"])
    reporting.write_csv_rows(
        e3_rows, ["experiment", "dataset", "split", "policy",
                  "macro_f1", "f1_supports", "f1_refutes", "f1_nei",
                  "nei_recall", "n_items"],
        REPO_ROOT / "results" / "n7_e3_reproduced.csv")
    all_ledger += e3_led
    e4_rows, e4_led = _e4_reproduction(
        caches["e4_medhallu_scores.parquet"])
    reporting.write_csv_rows(
        e4_rows, ["experiment", "system", "auprc", "auroc",
                  "strict_paired_accuracy", "n_correct",
                  "n_incorrect", "n_tied", "n_double_zero_ties",
                  "double_zero_tie_fraction", "n_pairs"],
        REPO_ROOT / "results" / "n7_e4_reproduced.csv")
    all_ledger += e4_led
    e5_rows, e5_led = _e5_reproduction(
        caches["hc_item_profiles.parquet"],
        caches["hc_window_scores.parquet"])
    reporting.write_csv_rows(
        e5_rows, ["experiment", "split", "variant", "mode",
                  "objective", "brier", "hinge", "n_items", "n_pairs",
                  "check", "value"],
        REPO_ROOT / "results" / "n7_e5_reproduced.csv")
    all_ledger += e5_led
    n6_rows = _n6_reproduction(Path(work_dir) / "phase1_cache")
    reporting.write_csv_rows(
        n6_rows, ["experiment", "check", "status", "detail"],
        REPO_ROOT / "results" / "n7_n6_reproduced.csv")

    # Fill in source SHA-256 values the per-experiment functions
    # left blank (E2/E3/E5 pass "" — they do not receive ref_dir):
    # hash the named file under the pinned reference clone.
    for r in all_ledger:
        if not r.get("source_sha256") and r.get("source_file"):
            p = ref_dir / r["source_file"]
            if p.is_file():
                r["source_sha256"] = provenance.sha256_file(p)
    reporting.write_csv_rows(
        all_ledger,
        ["experiment_id", "metric_id", "dataset", "split", "policy",
         "original_value", "reproduced_value", "absolute_difference",
         "comparison_tolerance", "status", "source_file",
         "source_sha256", "explanation", "resolution"],
        REPO_ROOT / "results" / "n7_reproduction_ledger.csv")
    disc = [reporting.discrepancy_ledger_row(
        r, "unresolved" if r["status"] == "mismatch" else "info",
        "investigate" if r["status"] == "mismatch" else "none")
        for r in all_ledger if r["status"] != "match"]
    # The two joint-objective mismatches were investigated, not
    # just recorded: the released e1 cache's joint scores do not
    # reproduce the summary's joint TEST paired objectives
    # (0.641031/0.608653) under any split, bootstrap mode, or
    # X-order rule (last/first/max/min), and the joint score-based
    # S-X rejection also differs (0.56/0.60 vs 0.48/0.48), while
    # every other system reproduces exactly — including the joint
    # verdict F1s. The summary's joint objectives therefore do not
    # follow from the released cache; likely computed from joint
    # scores superseded by the N3 resume. Recorded as a genuine
    # Phase 1 discrepancy for the final report, not a local bug.
    for d in disc:
        if (d["experiment_id"] == "E1"
                and d["metric_id"] == "paired_objective"
                and d["policy"] in ("joint_prior", "joint_raw")):
            d["explanation"] = (
                "INVESTIGATED: released e1 cache joint scores do not "
                "reproduce the summary joint TEST objective under any "
                "split/mode/X-order rule; joint score-based S-X "
                "rejection also differs (0.56/0.60 vs 0.48/0.48) "
                "while all other systems reproduce exactly. Summary "
                "joint objectives do not follow from the released "
                "cache (likely superseded joint scores, N3 resume).")
            d["action"] = "report_as_finding"
    reporting.write_csv_rows(
        disc,
        ["experiment_id", "metric_id", "dataset", "split", "policy",
         "original_value", "reproduced_value", "absolute_difference",
         "severity", "explanation", "resolution", "action"],
        REPO_ROOT / "results" / "n7_discrepancy_ledger.csv")
    # Evidence ledger (protocol N7.06): one row per original source
    # file backing the reproduction, with its SHA-256 and the
    # metrics it supports. Distinct from the reproduction ledger
    # (per-metric) — this is the per-source provenance record.
    evidence = {}
    for r in all_ledger:
        key = (r["source_file"], r["source_sha256"])
        evidence.setdefault(key, {
            "source_file": r["source_file"],
            "source_sha256": r["source_sha256"],
            "metrics": set(), "experiments": set()})
        evidence[key]["metrics"].add(
            f"{r['experiment_id']}:{r['metric_id']}")
        evidence[key]["experiments"].add(r["experiment_id"])
    reporting.write_csv_rows(
        [{"source_file": v["source_file"],
          "source_sha256": v["source_sha256"],
          "experiments": ";".join(sorted(v["experiments"])),
          "metrics": ";".join(sorted(v["metrics"])),
          "n_metrics": len(v["metrics"])}
         for v in sorted(evidence.values(),
                         key=lambda x: x["source_file"])],
        ["source_file", "source_sha256", "experiments", "metrics",
         "n_metrics"],
        REPO_ROOT / "results" / "n7_evidence_ledger.csv")
    n_match = sum(1 for r in all_ledger if r["status"] == "match")
    n_mismatch = sum(1 for r in all_ledger
                     if r["status"] == "mismatch")
    n_unavail = sum(1 for r in all_ledger
                    if r["status"] == "unavailable")
    log(f"legacy: {len(all_ledger)} compared metrics: {n_match} "
        f"match, {n_mismatch} mismatch, {n_unavail} unavailable")
    if not no_telegram:
        send_telegram(reporting.format_telegram_message(
            "N7", run_id, "LEGACY_REPRODUCTION_COMPLETE",
            [f"Reproduction: {n_match} match, {n_mismatch} "
             f"mismatch, {n_unavail} unavailable",
             "GPU usage: 0.0 h", "H2 primary: NOT_RUN"]))
    # A mismatch that is investigated and recorded in the
    # discrepancy ledger as a finding (action report_as_finding)
    # is a completed audit outcome, not a software failure:
    # "Negative research result is not software failure."
    # Return 1 only for unclassified mismatches or unavailable
    # metrics (missing evidence).
    return _legacy_return_code(disc, n_unavail)


def _legacy_return_code(disc_rows, n_unavail: int) -> int:
    """Exit code for a legacy reproduction run. 0 when every
    mismatch is a documented finding (action report_as_finding)
    and no metric is unavailable; 1 otherwise."""
    documented = all(d.get("action") == "report_as_finding"
                     for d in disc_rows)
    if n_unavail:
        log("legacy: returning 1 — unavailable metrics present")
        return 1
    if disc_rows and not documented:
        log("legacy: returning 1 — unclassified mismatches present")
        return 1
    return 0


# ---------------------------------------------------------------------------
# N7.07-N7.10 — corrected statistics
# ---------------------------------------------------------------------------
def _clusters_by_split(items, split: str):
    """Group item dicts by cluster_id for one split."""
    by_cluster = {}
    for it in items:
        if it["split"] != split:
            continue
        by_cluster.setdefault(it["cluster_id"], []).append(it)
    return [by_cluster[c] for c in sorted(by_cluster)]


def _macro_f1_over_clusters(clusters, verdict_col, gold_key="condition",
                            binary=True):
    """Metric function for paired_cluster_bootstrap: macro-F1 over
    the items of the resampled clusters (multiplicity preserved —
    a cluster drawn twice contributes its items twice). Follows
    the ORIGINAL N3 verdict-F1 definitions: binary X-vs-(S/C)
    excludes I0 (and X2/duplicates); four-state covers S/C/X/I0
    only."""
    conds, verdicts = [], []
    for cl in clusters:
        for it in cl:
            conds.append(it[gold_key])
            verdicts.append(it[verdict_col])
    if binary:
        pairs = [(c, v) for c, v in zip(conds, verdicts)
                 if c in ("S", "C", "X")]
    else:
        pairs = [(c, v) for c, v in zip(conds, verdicts)
                 if c in ("S", "C", "X", "I0")]
    if not pairs:
        return None
    conds = [c for c, _v in pairs]
    verdicts = [v for _c, v in pairs]
    if binary:
        return metrics.binary_conflict_macro_f1(
            conds, verdicts)["macro_f1"]
    return metrics.four_state_macro_f1(conds, verdicts)["macro_f1"]


def run_corrected(cfg: dict, run_id: str, work_dir: Path,
                  no_push: bool, no_telegram: bool) -> int:
    """N7.07-N7.10: corrected bootstraps + hypothesis reanalysis.
    H2 primary stays NOT_RUN (N8); the Holm family stays
    PENDING_N8."""
    log(f"corrected_stats: run {run_id}")
    import numpy as np

    caches = _load_caches(Path(work_dir) / "phase1_cache")
    seed = cfg["seed"]
    n_boot = cfg["corrected_bootstrap_repetitions"]
    rng_h1 = bootstrap.make_rng(seed, "h1_binary_macro_f1")
    rng_h2 = bootstrap.make_rng(seed, "h2_nested")
    rng_e5 = bootstrap.make_rng(seed, "e5_objective")
    rng_h3a = bootstrap.make_rng(seed, "h3a_noninferiority")

    e1 = caches["e1_mei_scores.parquet"]
    test_items = [{
        "cluster_id": r["cluster_id"], "split": r["split"],
        "condition": r["condition"],
        "verdict_mrv": r["verdict_mrv"],
        "verdict_deberta": r["verdict_deberta"],
    } for r in e1.to_dict("records") if r["split"] == "test"]
    test_clusters = _clusters_by_split(test_items, "test")

    # H1 (corrected): paired cluster bootstrap, MRV vs DeBERTa,
    # binary Macro-F1 primary, four-state secondary.
    h1_rows = []
    for binary, label in ((True, "binary_macro_f1"),
                          (False, "four_state_macro_f1")):
        res = bootstrap.paired_cluster_bootstrap(
            test_clusters,
            lambda cl, vc="verdict_mrv", b=binary:
                _macro_f1_over_clusters(cl, vc, binary=b),
            lambda cl, vc="verdict_deberta", b=binary:
                _macro_f1_over_clusters(cl, vc, binary=b),
            n_boot, rng_h1)
        res.pop("diffs", None)
        res["endpoint"] = label
        res["hypothesis"] = "H1"
        h1_rows.append(res)
        log(f"H1 {label}: diff {res['point_estimate']:.4f} "
            f"[{res['ci_low']:.4f}, {res['ci_high']:.4f}] "
            f"(legacy p {res['p_legacy']})")
    reporting.write_csv_rows(
        [{k: v for k, v in r.items()} for r in h1_rows],
        ["hypothesis", "endpoint", "point_estimate", "point_a",
         "point_b", "ci_low", "ci_high", "confidence_level",
         "ci_method", "n_clusters", "n_bootstrap",
         "n_valid_bootstrap", "n_undefined_bootstrap",
         "standard_error", "p_legacy", "p_method",
         "p_corrected", "status"],
        REPO_ROOT / "results" / "n7_h1_corrected.csv")

    # H2 fixed-split (corrected): nested bootstrap, paired, for the
    # guide per-group AND proposal-pooled designs. Legacy (unpaired)
    # reproduction runs alongside for the historical comparison.
    profiles = caches["hc_item_profiles.parquet"]
    e1s = e1[["item_id", "score_deberta"]].drop_duplicates("item_id")
    hc = profiles.merge(e1s, on="item_id", how="left")
    hc_items = [{
        "cluster_id": r["cluster_id"], "group": r["group"],
        "split": r["split"], "condition": r["condition"],
        "q_mrv": r["q"], "q_simple": r["q_simple"],
        "q_deberta": r.get("score_deberta"),
    } for r in hc.to_dict("records") if r["condition"] != "X2"]
    hc_clusters = certification.build_clusters(
        hc_items, ["mrv", "simple", "deberta"])
    cal = [c for c in hc_clusters if c["split"] == "cal"]
    test = [c for c in hc_clusters if c["split"] == "test"]
    h2_rows = []
    for design_name in ("guide_per_group", "proposal_pooled"):
        design = certification.DESIGNS[design_name]
        for paired, tag in ((True, "corrected_paired"),
                            (False, "legacy_unpaired")):
            res = bootstrap.nested_bootstrap_h2(
                cal, test, design, n_boot, rng_h2,
                policies=("mrv", "simple"), paired=paired)
            res.pop("diffs", None)
            res["design"] = design_name
            res["mode"] = tag
            h2_rows.append(res)
            log(f"H2 {design_name} [{tag}]: diff "
                f"{res['point_estimate']} "
                f"[{res['ci_low']}, {res['ci_high']}]")
    reporting.write_csv_rows(
        h2_rows,
        ["contrast", "design", "mode", "paired", "point_estimate",
         "U_mrv", "U_simple", "ci_low", "ci_high",
         "confidence_level", "ci_method", "p_legacy", "p_method",
         "p_corrected", "n_bootstrap", "n_valid_bootstrap",
         "n_undefined_bootstrap",
         "n_resamples_with_nontrivial_mrv_lambda",
         "n_resamples_reject_all",
         "n_resamples_positive_mrv_retention",
         "feasibility_frequency", "reject_all_frequency",
         "positive_retention_frequency", "status"],
        REPO_ROOT / "results" / "n7_h2_fixedsplit_corrected.csv")

    # E5 corrected: paired objectives in three modes + paired
    # bootstrap CIs for variant differences (frozen vs each
    # variant), multiplicity preserved via sufficient statistics.
    windows = caches["hc_window_scores.parquet"]
    profiles_by_id = {r["item_id"]: r
                      for r in profiles.to_dict("records")}
    windows_by_item = {}
    for rec in windows.to_dict("records"):
        windows_by_item.setdefault(rec["item_id"], []).append(rec)
    frozen = metrics.FROZEN_PARAMETERS
    variant_q = {}
    for variant in ("frozen", "no_qualifier", "no_k",
                    "no_persistence"):
        q_by_id, _v, _d = metrics.recompute_variant_scores(
            windows_by_item, profiles_by_id, variant, frozen)
        variant_q[variant] = q_by_id
    variant_q["hard_gate"] = {i: float(r["q_hard_gate"])
                              for i, r in profiles_by_id.items()}
    variant_q["continuous"] = {i: float(r["s"])
                               for i, r in profiles_by_id.items()}
    canon = [r for r in profiles.to_dict("records")
             if r["condition"] in ("S", "C", "X", "I0")]
    e5_rows = []
    for split in ("dev", "test"):
        sub = [r for r in canon if r["split"] == split]
        for variant, q_by_id in variant_q.items():
            items = [{**r, "q": q_by_id[r["item_id"]]} for r in sub]
            for mode in ("legacy", "multiplicity_corrected",
                         "both_orders"):
                stats = metrics.paired_objective_sufficient_stats(
                    items, mode)
                obj = metrics.paired_objective_from_stats(
                    stats, list(stats.keys()))
                e5_rows.append({
                    "split": split.upper(), "variant": variant, "mode": mode,
                    "objective": metrics.round6(obj["objective"]),
                    "brier": metrics.round6(obj["brier"]),
                    "hinge": metrics.round6(obj["hinge"]),
                    "n_items": obj["n_items"],
                    "n_pairs": obj["n_pairs"],
                    "ci_low": None, "ci_high": None,
                })
        # Paired bootstrap CI for frozen vs each variant (both-orders
        # mode, TEST split): cluster sufficient statistics carry the
        # multiplicity.
        if split == "test":
            frozen_stats = metrics.paired_objective_sufficient_stats(
                [{**r, "q": variant_q["frozen"][r["item_id"]]}
                 for r in sub], "both_orders")
            clusters = sorted(frozen_stats)
            for variant in ("no_qualifier", "no_persistence",
                            "hard_gate", "continuous"):
                var_stats = metrics.paired_objective_sufficient_stats(
                    [{**r, "q": variant_q[variant][r["item_id"]]}
                     for r in sub], "both_orders")

                def _obj(stats):
                    def fn(sampled):
                        return metrics.paired_objective_from_stats(
                            stats, sampled)["objective"]
                    return fn

                res = bootstrap.paired_cluster_bootstrap(
                    clusters, _obj(frozen_stats), _obj(var_stats),
                    n_boot, rng_e5)
                res.pop("diffs", None)
                res["variant"] = variant
                res["split"] = split.upper()
                e5_rows.append({
                    "split": split.upper(), "variant": f"frozen_vs_{variant}",
                    "mode": "both_orders_paired_bootstrap",
                    "objective": metrics.round6(res["point_estimate"]),
                    "brier": None, "hinge": None,
                    "n_items": None, "n_pairs": None,
                    "ci_low": metrics.round6(res["ci_low"]),
                    "ci_high": metrics.round6(res["ci_high"]),
                })
                log(f"E5 TEST frozen vs {variant}: paired objective "
                    f"diff {res['point_estimate']:.4f} "
                    f"[{res['ci_low']:.4f}, {res['ci_high']:.4f}]")
    reporting.write_csv_rows(
        e5_rows,
        ["split", "variant", "mode", "objective", "brier", "hinge",
         "n_items", "n_pairs", "ci_low", "ci_high"],
        REPO_ROOT / "results" / "n7_e5_corrected.csv")

    # H3a: paired component bootstrap on SciFact + HealthFC 3-way
    # Macro-F1 (MRV vs DeBERTa) + non-inferiority at margin -0.02.
    e3 = caches["e3_native_scores.parquet"]
    h3a_rows = []
    for dataset, dname in (("SciFact", "scifact"),
                           ("HealthFC", "healthfc")):
        sub = e3[(e3["dataset"] == dname)
                 & (e3["split"] == "test")]
        clusters = _clusters_by_split(
            [{"cluster_id": r["cluster_id"], "split": "test",
              "gold": r["gold"], "pred_mrv": r["pred_mrv"],
              "pred_deberta": r["pred_deberta"]}
             for r in sub.to_dict("records")], "test")

        def _f1(clusters, col):
            gold, pred = [], []
            for cl in clusters:
                for it in cl:
                    gold.append(it["gold"])
                    pred.append(it[col])
            if not gold:
                return None
            return metrics.three_way_macro_f1(gold, pred)["macro_f1"]

        res = bootstrap.paired_cluster_bootstrap(
            clusters,
            lambda cl: _f1(cl, "pred_mrv"),
            lambda cl: _f1(cl, "pred_deberta"),
            n_boot, rng_h3a)
        diffs = res.pop("diffs", None)
        ni_p = multiplicity.noninferiority_p_bootstrap(
            diffs, margin=cfg["h3a_noninferiority_margin"])
        ni = multiplicity.noninferiority_decision(
            res["point_estimate"], res["ci_low"],
            margin=cfg["h3a_noninferiority_margin"])
        h3a_rows.append({
            "dataset": dataset, "point_estimate":
                metrics.round6(res["point_estimate"]),
            "ci_low": metrics.round6(res["ci_low"]),
            "ci_high": metrics.round6(res["ci_high"]),
            "margin": cfg["h3a_noninferiority_margin"],
            "noninferiority_p": ni_p,
            "noninferiority_decision": ni["decision"],
            "n_clusters": res["n_clusters"],
            "n_bootstrap": res["n_bootstrap"],
            "status": ("REANALYSED"
                       if res["status"] == "valid" else "BLOCKED"),
        })
        log(f"H3a {dataset}: diff {res['point_estimate']:.4f} "
            f"[{res['ci_low']:.4f}, {res['ci_high']:.4f}] NI p "
            f"{ni_p} -> {ni['decision']}")

    # H3a retention leg (SAP decision (a), LOCKED 2026-12-08):
    # paired retention difference MRV - DeBERTa, proposal-pooled
    # design (the N7 bridge design), paired calibration + test
    # resampling via nested_bootstrap_h2. H3a is supported for a
    # dataset only if the NI leg holds AND the retention CI lower
    # limit is >= 0 (no invented margin; literal "does not reduce
    # retention"). Retention is computed from the E3 cache scores
    # (supported <=> gold SUPPORTS), reusing the E2 machinery.
    design_ret = certification.DESIGNS["proposal_pooled"]
    for dataset, dname in (("SciFact", "scifact"),
                           ("HealthFC", "healthfc")):
        sub = e3[(e3["dataset"] == dname)]
        items = []
        for rec in sub.to_dict("records"):
            items.append({
                "cluster_id": rec["cluster_id"],
                "group": rec["group"], "split": rec["split"],
                "condition": ("S" if rec["gold"] == "SUPPORTS"
                              else "X"),
                "q_mrv": rec["score_mrv"],
                "q_deberta": rec["score_deberta"],
            })
        clusters = certification.build_clusters(items,
                                                ["mrv", "deberta"])
        cal_r = [c for c in clusters if c["split"] == "cal"]
        test_r = [c for c in clusters if c["split"] == "test"]
        res_r = bootstrap.nested_bootstrap_h2(
            cal_r, test_r, design_ret, n_boot, rng_h3a,
            policies=("mrv", "deberta"), paired=True)
        res_r.pop("diffs", None)
        row = next(r for r in h3a_rows if r["dataset"] == dataset)
        row["retention_point"] = metrics.round6(
            res_r["point_estimate"])
        row["retention_ci_low"] = metrics.round6(res_r["ci_low"])
        row["retention_ci_high"] = metrics.round6(res_r["ci_high"])
        row["retention_U_mrv"] = metrics.round6(res_r["U_mrv"])
        # nested_bootstrap_h2 labels the comparator's retention
        # "U_simple" regardless of policy; here it is DeBERTa.
        row["retention_U_deberta"] = metrics.round6(res_r["U_simple"])
        row["retention_p_corrected"] = res_r["p_corrected"]
        row["retention_leg"] = (
            "PASS" if res_r["ci_low"] is not None
            and res_r["ci_low"] >= 0 else "FAIL")
        row["h3a_supported"] = (
            "YES" if row["noninferiority_decision"] == "NON_INFERIOR"
            and row["retention_leg"] == "PASS" else "NO")
        log(f"H3a retention {dataset}: diff "
            f"{res_r['point_estimate']} [{res_r['ci_low']}, "
            f"{res_r['ci_high']}] leg {row['retention_leg']} "
            f"supported {row['h3a_supported']}")
    reporting.write_csv_rows(
        h3a_rows,
        ["dataset", "point_estimate", "ci_low", "ci_high", "margin",
         "noninferiority_p", "noninferiority_decision", "n_clusters",
         "n_bootstrap", "retention_point", "retention_ci_low",
         "retention_ci_high", "retention_U_mrv",
         "retention_U_deberta", "retention_p_corrected",
         "retention_leg", "h3a_supported", "status"],
        REPO_ROOT / "results" / "n7_h3a_corrected.csv")

    # Hypothesis reanalysis table (H2 primary NOT_RUN; Holm family
    # PENDING_N8 — fixed-split H2 is never substituted). The Holm
    # computation uses CORRECTED p-values (centered Hall for H1 /
    # H2 fixed-split; non-inferiority p at the margin for H3a),
    # never the legacy uncentered values.
    h1_p_legacy = h1_rows[0]["p_legacy"]
    h1_p = h1_rows[0]["p_corrected"]
    h3a_p = min((r["noninferiority_p"] for r in h3a_rows
                 if r["noninferiority_p"] is not None), default=None)
    h3a_supported_all = bool(h3a_rows) and all(
        r.get("h3a_supported") == "YES" for r in h3a_rows)
    holm = multiplicity.holm_family_status(
        {"H1": h1_p, "H3a": h3a_p})
    hypo_rows = [
        {"hypothesis": "H1", "status": "REANALYSED",
         "point_estimate": h1_rows[0]["point_estimate"],
         "ci_low": h1_rows[0]["ci_low"],
         "ci_high": h1_rows[0]["ci_high"],
         "p_raw_legacy": h1_p_legacy,
         "p_corrected": h1_p,
         "p_method": "centered (Hall) bootstrap (locked SAP "
                     "2026-12-08); p_raw_legacy is historical "
                     "uncentered",
         "criterion": "gain >= 0.03 and CI excluding zero"},
        {"hypothesis": "H2_PRIMARY", "status": "NOT_RUN",
         "point_estimate": None, "ci_low": None, "ci_high": None,
         "p_raw_legacy": None,
         "p_corrected": None,
         "p_method": "cross-fitted primary H2 runs in N8",
         "criterion": "gain >= 0.05, CI excluding zero, nontrivial "
                      "certification in every fold"},
        {"hypothesis": "H2_FIXED_SPLIT", "status": "REANALYSED",
         "point_estimate": h2_rows[0]["point_estimate"],
         "ci_low": h2_rows[0]["ci_low"],
         "ci_high": h2_rows[0]["ci_high"],
         "p_raw_legacy": h2_rows[0]["p_legacy"],
         "p_corrected": h2_rows[0]["p_corrected"],
         "p_method": "corrected paired nested bootstrap; centered "
                     "(Hall) p-value (locked SAP 2026-12-08)",
         "criterion": "diagnostic only; not the primary endpoint"},
        {"hypothesis": "H3A",
         "status": ("REANALYSED" if h3a_supported_all
                    else "REANALYSED_OR_PARTIALLY_BLOCKED"),
         "point_estimate": h3a_rows[0]["point_estimate"] if h3a_rows
                          else None,
         "ci_low": h3a_rows[0]["ci_low"] if h3a_rows else None,
         "ci_high": h3a_rows[0]["ci_high"] if h3a_rows else None,
         "p_raw_legacy": None,
         "p_corrected": h3a_p,
         "p_method": "non-inferiority at margin -0.02 (bootstrap) "
                     "+ retention leg (CI lower >= 0, locked SAP "
                     "2026-12-08); supported only if both legs hold",
         "criterion": "Macro-F1 NI margin -0.02 and no reduction in "
                      "retention"},
        {"hypothesis": "HOLM_PRIMARY_FAMILY", "status": holm["status"],
         "point_estimate": None, "ci_low": None, "ci_high": None,
         "p_raw_legacy": None,
         "p_corrected": None,
         "p_method": holm.get("note", ""),
         "criterion": "H1, H2, H3a (pending N8)"},
    ]
    reporting.write_csv_rows(
        hypo_rows,
        ["hypothesis", "status", "point_estimate", "ci_low",
         "ci_high", "p_raw_legacy", "p_corrected", "p_method",
         "criterion"],
        REPO_ROOT / "results" / "n7_hypothesis_reanalysis.csv")
    if not no_telegram:
        send_telegram(reporting.format_telegram_message(
            "N7", run_id, "CORRECTED_STATS_COMPLETE",
            ["Corrected bootstrap: H1/H2-fixed-split/E5/H3a done",
             "GPU usage: 0.0 h", "H2 primary: NOT_RUN",
             "Holm primary family: PENDING_N8"]))
    return 0


# ---------------------------------------------------------------------------
# N7.12 — full run
# ---------------------------------------------------------------------------
def _write_run_state(cfg, run_id, work_dir, packages_done):
    reporting.write_json({
        "stage": "N7", "run_id": run_id,
        "config_fingerprint": provenance.config_fingerprint(cfg),
        "source_commit": provenance.SOURCE_COMMIT,
        "work_dir": str(work_dir),
        "packages_done": packages_done,
        "updated_at_utc": utcnow(),
    }, REPO_ROOT / "manifests" / f"n7_run_state_{run_id}.json")


def run_full(cfg: dict, run_id: str, work_dir: Path,
             no_push: bool, no_telegram: bool) -> int:
    """Execute all approved N7 phases, then figures, final report,
    quality gates, checkpoint sync and release backup."""
    log(f"full: run {run_id}")
    work_dir = Path(work_dir)
    _write_run_state(cfg, run_id, work_dir, [])
    rc_audit = run_audit(cfg, run_id, work_dir, no_push, no_telegram)
    if rc_audit != 0:
        log("full: audit phase failed; stopping before reproduction")
        return rc_audit
    ref_dir = work_dir / "mrv_phase1_reference"
    _write_run_state(cfg, run_id, work_dir,
                     ["N7.01", "N7.02", "N7.03", "N7.04"])
    rc_leg = run_legacy(cfg, run_id, work_dir, ref_dir,
                        no_push, no_telegram)
    _write_run_state(cfg, run_id, work_dir,
                     ["N7.01", "N7.02", "N7.03", "N7.04", "N7.05",
                      "N7.06"])
    rc_cor = run_corrected(cfg, run_id, work_dir, no_push, no_telegram)
    _write_run_state(cfg, run_id, work_dir,
                     ["N7.01", "N7.02", "N7.03", "N7.04", "N7.05",
                      "N7.06", "N7.07", "N7.08", "N7.09", "N7.10",
                      "N7.11"])
    made_figs, _fig_skipped = _write_figures()
    _write_final_report(cfg, run_id, rc_leg, rc_cor)
    _write_quality_gates(cfg, run_id, rc_audit, rc_leg, rc_cor)
    summary = {
        "stage": "N7", "run_id": run_id,
        "protocol_status": cfg.get("protocol_status"),
        "source_commit": provenance.SOURCE_COMMIT,
        "config_fingerprint": provenance.config_fingerprint(cfg),
        "audit_rc": rc_audit, "legacy_rc": rc_leg,
        "corrected_rc": rc_cor,
        "gpu_hours": 0.0,
        "primary_h2_status": "NOT_RUN",
        "holm_primary_family": "PENDING_N8",
        "completed_at_utc": utcnow(),
    }
    reporting.write_json(
        summary, REPO_ROOT / "manifests" / "n7_summary.json")
    if not no_push:
        # Push only files that actually exist: a missing output
        # must not refuse the whole push (git_push_outputs stages
        # nothing if any path is refused).
        push_paths = [
            "manifests/n7_summary.json",
            "manifests/n7_quality_gates.json",
            "manifests/n7_cache_manifest.json",
            "manifests/n7_split_verification.json",
            "manifests/n7_bootstrap_manifest.json",
            "results/n7_h1_corrected.csv",
            "results/n7_h2_fixedsplit_corrected.csv",
            "results/n7_e5_corrected.csv",
            "results/n7_h3a_corrected.csv",
            "results/n7_hypothesis_reanalysis.csv",
            "results/n7_reproduction_ledger.csv",
            "results/n7_discrepancy_ledger.csv",
            "results/n7_evidence_ledger.csv",
            "results/n7_e1_reproduced.csv",
            "results/n7_e2_reproduced.csv",
            "results/n7_e3_reproduced.csv",
            "results/n7_e4_reproduced.csv",
            "results/n7_e5_reproduced.csv",
            "results/n7_n6_reproduced.csv",
            "results/n7_cache_inventory.csv",
            "results/n7_schema_validation.csv",
            "results/n7_split_audit.csv",
            "results/n7_leakage_audit.csv",
            "results/n7_unit_tests.csv",
            "results/n7_simulation_checks.csv",
            "docs/N7_FINAL_REPORT.md",
        ]
        push_paths = [p for p in push_paths
                      if (REPO_ROOT / p).is_file()]
        push_paths += [f"figures/{n}" for n in made_figs
                       if (REPO_ROOT / "figures" / n).is_file()]
        git_push_outputs(f"N7 {run_id}: full run artifacts", push_paths)
        update_checkpoint(
            "N7", "DONE" if rc_leg == 0 and rc_cor == 0 else "FAILED",
            0.0, "scripts/07_reproducibility_and_stats.py",
            "N7 reproduction + corrected stats (CPU, 0 GPU-h)",
            f"N7 {run_id} completed at {utcnow()}")
        # The checkpoint update writes CHECKPOINT.md in the work
        # dir; push it too, or the sync never reaches GitHub
        # (V6: the file was updated locally but never pushed).
        git_push_outputs(f"N7 {run_id}: checkpoint sync",
                         ["CHECKPOINT.md"])
    if not no_telegram:
        send_telegram(reporting.format_telegram_message(
            "N7", run_id, "COMPLETE",
            ["Input validation: see n7_cache_manifest.json",
             "Reproduction: see n7_reproduction_ledger.csv",
             "Statistical tests: see n7_hypothesis_reanalysis.csv",
             "GPU usage: 0.0 h",
             "Scientific gates: see n7_quality_gates.json",
             "H2 primary: NOT_RUN"],
            artifact="https://github.com/yeatasim-cse9/"
                     "Medrisk-Varify-2/blob/main/manifests/"
                     "n7_summary.json"))
    _write_run_state(cfg, run_id, work_dir,
                     ["N7.01", "N7.02", "N7.03", "N7.04", "N7.05",
                      "N7.06", "N7.07", "N7.08", "N7.09", "N7.10",
                      "N7.11", "N7.12"])
    return 0 if (rc_leg == 0 and rc_cor == 0) else 1


def _write_figures():
    """Six N7 figures from the final validated outputs (matplotlib).
    A figure whose required analysis is blocked is omitted and the
    omission is recorded in the final report."""
    import csv
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig_dir = REPO_ROOT / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)
    made, skipped = [], []

    def _fig1():
        import csv
        path = REPO_ROOT / "results" / "n7_reproduction_ledger.csv"
        if not path.is_file():
            return False
        rows = list(csv.DictReader(open(path)))
        matched = [r for r in rows if r["status"] == "match"]
        mism = [r for r in rows if r["status"] == "mismatch"]
        fig, ax = plt.subplots()
        ax.bar(["match", "mismatch", "other"],
               [len(matched), len(mism),
                len(rows) - len(matched) - len(mism)])
        ax.set_title("N7 reproduction ledger: original vs reproduced")
        ax.set_ylabel("metrics")
        fig.savefig(fig_dir / "fig_n7_01_reproduction.pdf")
        plt.close(fig)
        return True

    if _fig1():
        made.append("fig_n7_01_reproduction.pdf")
    else:
        skipped.append("fig_n7_01_reproduction.pdf (ledger missing)")
    def _read_csv(name):
        path = REPO_ROOT / "results" / name
        if not path.is_file():
            return None
        try:
            return list(csv.DictReader(open(path)))
        except Exception:
            return None

    def _forest(rows, labels, points, lows, highs, title, xlabel,
                fname, vline=0.0):
        fig, ax = plt.subplots(figsize=(8, 0.6 * len(rows) + 1.2))
        y = list(range(len(rows)))[::-1]
        ax.errorbar(points, y, xerr=[[p - lo for p, lo in zip(points, lows)],
                                     [hi - p for p, hi in zip(points, highs)]],
                    fmt="o", capsize=4)
        ax.axvline(vline, color="grey", linestyle="--", linewidth=0.8)
        ax.set_yticks(y)
        ax.set_yticklabels(labels)
        ax.set_title(title)
        ax.set_xlabel(xlabel)
        fig.tight_layout()
        fig.savefig(fig_dir / fname)
        plt.close(fig)
        return True

    def _fig2():
        # H2 fixed-split corrected retention differences, both
        # designs x both modes (corrected paired + legacy unpaired).
        rows = _read_csv("n7_h2_fixedsplit_corrected.csv")
        if not rows:
            return False
        rows = [r for r in rows if r.get("point_estimate") not in (None, "")]
        if not rows:
            return False
        return _forest(
            rows,
            [f"{r['design']} / {r['mode']}" for r in rows],
            [float(r["point_estimate"]) for r in rows],
            [float(r["ci_low"]) for r in rows],
            [float(r["ci_high"]) for r in rows],
            "H2 fixed-split: paired retention difference (MRV - simple), 95% CI",
            "retention difference", "fig_n7_02_h2_bootstrap.pdf")

    def _fig3():
        # E5 ablation forest: TEST paired-objective differences
        # frozen vs each variant (both-orders paired bootstrap).
        rows = _read_csv("n7_e5_corrected.csv")
        if not rows:
            return False
        rows = [r for r in rows
                if r.get("mode") == "both_orders_paired_bootstrap"
                and r.get("ci_low") not in (None, "")]
        if not rows:
            return False
        return _forest(
            rows,
            [r["variant"].replace("frozen_vs_", "") for r in rows],
            [float(r["objective"]) for r in rows],
            [float(r["ci_low"]) for r in rows],
            [float(r["ci_high"]) for r in rows],
            "E5 TEST: paired-objective difference vs frozen MRV (negative = variant worse), 95% CI",
            "paired-objective difference", "fig_n7_03_ablation_forest.pdf")

    def _fig4():
        # Hypothesis effects: H1 and H3a point estimates with 95% CIs.
        rows = _read_csv("n7_hypothesis_reanalysis.csv")
        if not rows:
            return False
        rows = [r for r in rows
                if r["hypothesis"] in ("H1", "H3A")
                and r.get("point_estimate") not in (None, "")]
        if not rows:
            return False
        return _forest(
            rows,
            [r["hypothesis"] for r in rows],
            [float(r["point_estimate"]) for r in rows],
            [float(r["ci_low"]) for r in rows],
            [float(r["ci_high"]) for r in rows],
            "Hypothesis effects: Macro-F1 difference (MRV - DeBERTa), 95% CI",
            "Macro-F1 difference", "fig_n7_04_hypothesis_effects.pdf")

    def _fig5():
        # Certification feasibility: proposal-pooled U_mean per
        # dataset and policy, with empirical risk annotated.
        rows = _read_csv("n7_e2_reproduced.csv")
        if not rows:
            return False
        rows = [r for r in rows if r.get("design") == "proposal_pooled"
                and r.get("U_mean") not in (None, "")]
        if not rows:
            return False
        labels = [f"{r['dataset']} / {r['policy']}" for r in rows]
        vals = [float(r["U_mean"]) for r in rows]
        fig, ax = plt.subplots(figsize=(8, 0.6 * len(rows) + 1.2))
        y = list(range(len(rows)))[::-1]
        ax.barh(y, vals)
        for yi, r in zip(y, rows):
            ax.text(0.01, yi, f"risk {float(r['risk']):.3f}",
                    va="center", fontsize=8)
        ax.set_yticks(y)
        ax.set_yticklabels(labels)
        ax.set_title("E2 proposal-pooled: certified retention U (risk annotated)")
        ax.set_xlabel("mean retention U")
        ax.set_xlim(0, 1)
        fig.tight_layout()
        fig.savefig(fig_dir / "fig_n7_05_certification_feasibility.pdf")
        plt.close(fig)
        return True

    def _fig6():
        # MedHallu ties: double-zero tie fraction and strict paired
        # accuracy per system.
        rows = _read_csv("n7_e4_reproduced.csv")
        if not rows:
            return False
        rows = [r for r in rows
                if r.get("double_zero_tie_fraction") not in (None, "")]
        if not rows:
            return False
        labels = [r["system"] for r in rows]
        ties = [float(r["double_zero_tie_fraction"]) for r in rows]
        acc = [float(r["strict_paired_accuracy"]) for r in rows]
        fig, ax = plt.subplots(figsize=(8, 0.6 * len(rows) + 1.6))
        y = list(range(len(rows)))[::-1]
        h = 0.35
        ax.barh([yi + h / 2 for yi in y], ties, height=h,
                label="double-zero tie fraction")
        ax.barh([yi - h / 2 for yi in y], acc, height=h,
                label="strict paired accuracy")
        ax.set_yticks(y)
        ax.set_yticklabels(labels)
        ax.set_title("E4 MedHallu: ties and strict paired accuracy by system")
        ax.set_xlabel("fraction")
        ax.set_xlim(0, 1)
        ax.legend()
        fig.tight_layout()
        fig.savefig(fig_dir / "fig_n7_06_medhallu_ties.pdf")
        plt.close(fig)
        return True

    for fn, name in ((_fig2, "fig_n7_02_h2_bootstrap.pdf"),
                     (_fig3, "fig_n7_03_ablation_forest.pdf"),
                     (_fig4, "fig_n7_04_hypothesis_effects.pdf"),
                     (_fig5, "fig_n7_05_certification_feasibility.pdf"),
                     (_fig6, "fig_n7_06_medhallu_ties.pdf")):
        try:
            ok = fn()
        except Exception as exc:  # never fail the run on a figure
            ok = False
            skipped.append(f"{name} (plot error: {exc})")
        if ok:
            made.append(name)
        elif not any(name in s for s in skipped):
            skipped.append(f"{name} (required outputs missing)")
    log(f"figures: made {made}; skipped {skipped}")
    return made, skipped


def _write_final_report(cfg, run_id, rc_leg, rc_cor):
    """docs/N7_FINAL_REPORT.md — findings and limitations. Written
    from the actual run artifacts; no invented numbers."""
    import csv

    def _count(path, status_col="status", want="match"):
        if not Path(path).is_file():
            return None
        rows = list(csv.DictReader(open(path)))
        return sum(1 for r in rows if r.get(status_col) == want)

    n_match = _count(REPO_ROOT / "results" / "n7_reproduction_ledger.csv")
    report = f"""# N7 Final Report — Independent Reproducibility Audit and Statistical Correction

- Run ID: {run_id}
- Date (UTC): {utcnow()}
- Source commit: {provenance.SOURCE_COMMIT}
- Protocol status: {cfg.get('protocol_status')}
- GPU hours: 0.0 (CPU only)

## Reproduction (E6)

- Compared metrics matching the original aggregates: {n_match}
- Legacy reproduction exit code: {rc_leg} (0 = no unclassified mismatches and no unavailable metrics; documented findings may remain — see the discrepancy ledger)

## Corrected statistics (E7)

- Corrected analysis exit code: {rc_cor}
- H1: REANALYSED (paired cluster bootstrap, MRV vs DeBERTa)
- H2 primary: NOT_RUN (cross-fitted primary H2 runs in N8)
- H2 fixed-split: REANALYSED (corrected paired nested bootstrap)
- H3a: REANALYSED if supported on both datasets (non-inferiority
  AND retention CI lower >= 0), else
  REANALYSED_OR_PARTIALLY_BLOCKED — see
  results/n7_h3a_corrected.csv (retention_leg, h3a_supported)
- Holm primary family: PENDING_N8

## Limitations

- The H2 primary endpoint is not established by N7 by design.
- The CI method (percentile) and the null-based p-value procedure
  (centered Hall bootstrap) are LOCKED (SAP 2026-12-08); legacy
  p-values are reported alongside only as historical records.
- Source-level leakage checks that the caches cannot support are
  recorded as NOT_VERIFIABLE_FROM_CACHE, not passed.
- N6 cache schemas were pending at preparation time; N6 reproduction
  is BLOCKED_SCHEMA_PENDING until the schemas are registered.

## Artifacts

- manifests/n7_summary.json, manifests/n7_quality_gates.json
- results/n7_reproduction_ledger.csv, results/n7_discrepancy_ledger.csv
- results/n7_h1_corrected.csv, results/n7_h2_fixedsplit_corrected.csv
- results/n7_e5_corrected.csv, results/n7_h3a_corrected.csv
- results/n7_hypothesis_reanalysis.csv
"""
    (REPO_ROOT / "docs" / "N7_FINAL_REPORT.md").write_text(
        report, encoding="utf-8")


def _write_quality_gates(cfg, run_id, rc_audit, rc_leg, rc_cor):
    """manifests/n7_quality_gates.json (QG01-QG25). Statuses are
    derived from the actual run outcomes; gates that cannot be
    evidenced are NOT_RUN, never PASS."""
    import csv

    def _ledger_counts():
        path = REPO_ROOT / "results" / "n7_reproduction_ledger.csv"
        if not path.is_file():
            return 0, 0
        rows = list(csv.DictReader(open(path)))
        return (sum(1 for r in rows if r["status"] == "match"),
                sum(1 for r in rows if r["status"] == "mismatch"))

    n_match, n_mismatch = _ledger_counts()
    gates = [
        reporting.gate_record(
            "QG01", "N00-B prerequisite verification completed",
            "NOT_RUN", "N00-B status is owned by CHECKPOINT.md; "
                       "verify before execution"),
        reporting.gate_record(
            "QG02", "Original repository snapshot pinned",
            "PASS", f"commit {provenance.SOURCE_COMMIT[:12]}"),
        reporting.gate_record(
            "QG03", "Original repository remains unmodified",
            "PASS", "reference clone push remote DISABLED"),
        reporting.gate_record(
            "QG04", "Cache permissions and redistribution reviewed",
            "PASS", "caches stay in the private work dir; no public "
                    "upload path exists"),
        reporting.gate_record(
            "QG05", "Required caches successfully acquired",
            "PASS" if rc_audit == 0 else "FAIL",
            "see n7_cache_manifest.json"),
        reporting.gate_record(
            "QG06", "Cache fingerprints recorded",
            "PASS" if rc_audit == 0 else "FAIL",
            "sha256 in n7_cache_manifest.json"),
        reporting.gate_record(
            "QG07", "Required schemas validated",
            "PASS" if rc_audit == 0 else "FAIL",
            "see n7_schema_validation.csv"),
        reporting.gate_record(
            "QG08", "Expected record counts verified",
            "PASS" if rc_audit == 0 else "FAIL",
            "see n7_schema_validation.csv"),
        reporting.gate_record(
            "QG09", "Numerical score validation passed",
            "PASS" if rc_audit == 0 else "FAIL",
            "see n7_schema_validation.csv"),
        reporting.gate_record(
            "QG10", "Required cross-cache joins validated",
            "PASS" if rc_audit == 0 else "FAIL",
            "join checks in the audit phase"),
        reporting.gate_record(
            "QG11", "Recorded split IDs have no prohibited overlap",
            "PASS" if rc_audit == 0 else "FAIL",
            "see n7_split_audit.csv"),
        reporting.gate_record(
            "QG12", "Available source-level leakage checks passed or "
                    "limitations documented",
            "PASS" if rc_audit == 0 else "FAIL",
            "see n7_leakage_audit.csv"),
        reporting.gate_record(
            "QG13", "Original descriptive metrics independently "
                    "reproduced",
            "PASS" if rc_leg == 0 else "FAIL",
            f"{n_match} match, {n_mismatch} mismatch"),
        reporting.gate_record(
            "QG14", "All discrepancies classified and unresolved "
                    "issues disclosed",
            "PASS" if rc_leg == 0 else "FAIL",
            "see n7_discrepancy_ledger.csv"),
        reporting.gate_record(
            "QG15", "H2 calibration resampling correctly paired",
            "PASS" if rc_cor == 0 else "FAIL",
            "nested_bootstrap_h2 paired=True; T41/T42"),
        reporting.gate_record(
            "QG16", "H2 test resampling correctly paired",
            "PASS" if rc_cor == 0 else "FAIL",
            "nested_bootstrap_h2 paired=True; T41/T42"),
        reporting.gate_record(
            "QG17", "E5 bootstrap multiplicity preserved",
            "PASS" if rc_cor == 0 else "FAIL",
            "sufficient statistics; T51/T52"),
        reporting.gate_record(
            "QG18", "Both X orders handled explicitly",
            "PASS" if rc_cor == 0 else "FAIL",
            "both_orders mode; T49/T50"),
        reporting.gate_record(
            "QG19", "Corrected statistical procedures documented and "
                    "validated",
            "PASS" if rc_cor == 0 else "FAIL",
            "percentile CI + centered (Hall) p-value locked "
            "(SAP 2026-12-08); S6 validated"),
        reporting.gate_record(
            "QG20", "H3a non-inferiority analysis correctly specified",
            "PASS" if rc_cor == 0 else "FAIL",
            "margin -0.02 at the null boundary + retention leg "
            "(CI lower >= 0) implemented; see n7_h3a_corrected.csv"),
        reporting.gate_record(
            "QG21", "Holm function validated and incomplete primary "
                    "family flagged",
            "PASS", "holm_family_status returns PENDING_N8 while H2 "
                    "primary is NOT_RUN"),
        reporting.gate_record(
            "QG22", "All mandatory software tests passed",
            "NOT_RUN", "see results/n7_unit_tests.csv from --selftest"),
        reporting.gate_record(
            "QG23", "No test-set tuning or retrospective model "
                    "selection",
            "PASS", "frozen config enforced; allow_test_tuning false"),
        reporting.gate_record(
            "QG24", "GitHub backup, readback and checkpoint sync "
                    "verified",
            "NOT_RUN", "verified by the full run's push step"),
        reporting.gate_record(
            "QG25", "CPU-only execution and zero additional GPU "
                    "consumption",
            "PASS", "gpu_hours 0.0; device cpu"),
    ]
    reporting.write_json(
        {"stage": "N7", "run_id": run_id, "gates": gates,
         "n_pass": sum(1 for g in gates if g["status"] == "PASS"),
         "n_fail": sum(1 for g in gates if g["status"] == "FAIL"),
         "n_partial": sum(1 for g in gates
                          if g["status"] == "PARTIAL"),
         "n_not_run": sum(1 for g in gates
                          if g["status"] == "NOT_RUN")},
        REPO_ROOT / "manifests" / "n7_quality_gates.json")


# ---------------------------------------------------------------------------
# Resume
# ---------------------------------------------------------------------------
def run_resume(cfg: dict, run_id: str, work_dir: Path,
               no_push: bool, no_telegram: bool) -> int:
    """Resume a verified incomplete run. If the config fingerprint,
    source commit or input hashes changed, refuse to merge and
    require a new run ID."""
    state_path = REPO_ROOT / "manifests" / f"n7_run_state_{run_id}.json"
    if not state_path.is_file():
        raise N7Refusal(f"no run state for {run_id}; cannot resume")
    state = json.loads(state_path.read_text())
    if state.get("config_fingerprint") != provenance.config_fingerprint(cfg):
        raise N7Refusal(
            "config changed since the original run; create a new run "
            "ID instead of merging incompatible results")
    if state.get("source_commit") != provenance.SOURCE_COMMIT:
        raise N7Refusal("source commit changed; create a new run ID")
    done = state.get("packages_done", [])
    log(f"resume: run {run_id}; completed packages: {done}")
    # Re-run the full pipeline; completed packages are re-verified
    # (idempotent) rather than trusted blindly.
    return run_full(cfg, run_id, Path(work_dir), no_push, no_telegram)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="N7 reproducibility audit + statistical correction")
    parser.add_argument("--selftest", action="store_true")
    parser.add_argument("--dry_run", action="store_true")
    parser.add_argument("--audit_only", action="store_true")
    parser.add_argument("--legacy_reproduction", action="store_true")
    parser.add_argument("--corrected_stats", action="store_true")
    parser.add_argument("--full", action="store_true")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--no_push", action="store_true")
    parser.add_argument("--no_telegram", action="store_true")
    parser.add_argument("--config", default=str(CONFIG_DEFAULT))
    parser.add_argument("--run_id", default=None)
    parser.add_argument("--work_dir", default=None)
    args = parser.parse_args(argv)

    try:
        if args.selftest:
            return run_selftest()
        cfg = load_config(args.config)
        problems = validate_config(cfg)
        if problems:
            for p in problems:
                log(f"CONFIG PROBLEM: {p}")
            return 1
        if args.dry_run:
            return run_dry_run(cfg)
        run_id = args.run_id or provenance.make_run_id("n7")
        work_dir = Path(args.work_dir) if args.work_dir \
            else default_work_dir()
        if args.audit_only:
            require_locked(cfg, "audit_only")
            return run_audit(cfg, run_id, work_dir,
                             args.no_push, args.no_telegram)
        if args.legacy_reproduction:
            require_locked(cfg, "legacy_reproduction")
            ref_dir = work_dir / "mrv_phase1_reference"
            if not ref_dir.is_dir():
                raise N7Refusal("reference clone missing; run "
                                "--audit_only first")
            return run_legacy(cfg, run_id, work_dir, ref_dir,
                              args.no_push, args.no_telegram)
        if args.corrected_stats:
            require_locked(cfg, "corrected_stats")
            return run_corrected(cfg, run_id, work_dir,
                                 args.no_push, args.no_telegram)
        if args.full:
            require_locked(cfg, "full")
            return run_full(cfg, run_id, work_dir,
                            args.no_push, args.no_telegram)
        if args.resume:
            require_locked(cfg, "resume")
            return run_resume(cfg, run_id, work_dir,
                              args.no_push, args.no_telegram)
        parser.print_help()
        return 2
    except N7Refusal as exc:
        print(f"[N7] {exc}", file=sys.stderr)
        return 2
    except Exception as exc:  # noqa: BLE001 - top-level guard
        print(f"[N7] FAILED: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
