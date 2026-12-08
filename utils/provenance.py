"""N7 provenance helpers (E6 / N7.01).

Records *which* Phase 1 snapshot was used, fingerprints every
reference file, and refuses to proceed when the pinned commit does
not match. Nothing here touches the network or any secret; the
reference clone is read-only by construction (see
scripts/07_reproducibility_and_stats.py, which disables pushes on
the reference remote).

Frozen reference (protocol Part C, N7.01):
    repo:   yeatasim-cse9/medrisk-verify
    commit: 2e4e8ecd32d33333fb8a0577b509a2ab4e760519
    seed:   20261207
"""

from __future__ import annotations

import datetime
import hashlib
import json
from pathlib import Path

SOURCE_REPOSITORY = "yeatasim-cse9/medrisk-verify"
SOURCE_COMMIT = "2e4e8ecd32d33333fb8a0577b509a2ab4e760519"
SOURCE_COMMIT_SHORT = SOURCE_COMMIT[:12]
MASTER_SEED = 20261207

# Reference files inventoried in N7.01 (protocol Part C). Paths are
# relative to the Phase 1 repository root at the pinned commit.
REFERENCE_FILES = [
    "CHECKPOINT.md",
    "proposal/MedRisk_Verify_Final_Proposal.tex",
    "proposal/CHANGELOG.md",
    "manifests/n0_manifest.json",
    "manifests/n1_pilot.json",
    "manifests/n2_dev_frozen_config.json",
    "manifests/n2_summary.json",
    "manifests/n2a_dev_scorer_ablation.json",
    "manifests/split_ids_dev.json",
    "manifests/split_ids_cal.json",
    "manifests/split_ids_test.json",
    "manifests/n6_retrieval_manifest.json",
    "results/e1_summary.csv",
    "results/e2_e5_final.csv",
    "results/e3_summary.csv",
    "results/e4_medhallu.csv",
    "results/e4_tie_diagnostic.csv",
    "results/n3_summary.json",
    "results/n4_summary.json",
    "results/n5_summary.json",
    "results/n6_summary.json",
    "results/n6_stress.csv",
]


class ProvenanceError(ValueError):
    """Raised when the pinned source cannot be verified."""


def sha256_file(path) -> str:
    """SHA-256 hex digest of a file's bytes."""
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def utcnow_iso() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ")


def verify_source_commit(actual_sha: str) -> str:
    """Return the normalised SHA if it matches the pinned commit.

    Raises ProvenanceError otherwise. ``actual_sha`` may be a full
    or abbreviated SHA; a short prefix is accepted only if it is an
    unambiguous prefix of the pinned commit.
    """
    actual = (actual_sha or "").strip().lower()
    if not actual:
        raise ProvenanceError("empty source commit SHA")
    if actual == SOURCE_COMMIT:
        return SOURCE_COMMIT
    if len(actual) >= 7 and SOURCE_COMMIT.startswith(actual):
        return SOURCE_COMMIT
    raise ProvenanceError(
        f"source commit {actual_sha!r} does not match pinned commit "
        f"{SOURCE_COMMIT} (T01)")


def config_fingerprint(config: dict) -> str:
    """Deterministic fingerprint of a config dict (canonical JSON)."""
    canonical = json.dumps(config, sort_keys=True, separators=(",", ":"))
    return sha256_text(canonical)


def make_run_id(prefix: str = "n7") -> str:
    """Immutable run ID: ``<prefix>-<UTC YYYYMMDD-HHMMSS>-<6 hex>``.

    The hex suffix is derived from the timestamp, not from random
    state, so the ID is reproducible from the start time alone.
    """
    ts = datetime.datetime.now(datetime.timezone.utc)
    suffix = hashlib.sha256(
        ts.strftime("%Y-%m-%dT%H:%M:%S.%f").encode()).hexdigest()[:6]
    return f"{prefix}-{ts.strftime('%Y%m%d-%H%M%S')}-{suffix}"


def inventory_reference_files(repo_dir, files=None) -> list:
    """Hash every reference file under ``repo_dir``.

    Returns a list of dicts with ``path``, ``size_bytes``,
    ``sha256`` and ``status`` (``verified`` / ``missing``). Missing
    files are recorded, never silently skipped (T02).
    """
    repo_dir = Path(repo_dir)
    out = []
    for rel in (files if files is not None else REFERENCE_FILES):
        p = repo_dir / rel
        if p.is_file():
            out.append({
                "path": rel,
                "size_bytes": p.stat().st_size,
                "sha256": sha256_file(p),
                "status": "verified",
            })
        else:
            out.append({
                "path": rel,
                "size_bytes": None,
                "sha256": None,
                "status": "missing",
            })
    return out


def write_source_manifest(repo_dir, actual_sha: str, out_path,
                          acquired_at: str | None = None) -> dict:
    """Verify the commit, inventory the reference files, and write
    ``manifests/n7_source_manifest.json``. Returns the manifest dict.
    """
    verified_sha = verify_source_commit(actual_sha)
    files = inventory_reference_files(repo_dir)
    manifest = {
        "stage": "N7",
        "work_package": "N7.01",
        "source_repository": SOURCE_REPOSITORY,
        "source_commit": verified_sha,
        "source_commit_short": verified_sha[:12],
        "seed": MASTER_SEED,
        "acquired_at_utc": acquired_at or utcnow_iso(),
        "files": files,
        "n_files": len(files),
        "n_verified": sum(1 for f in files if f["status"] == "verified"),
        "n_missing": sum(1 for f in files if f["status"] == "missing"),
    }
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def verify_manifest(manifest: dict, repo_dir) -> list:
    """Re-hash every file listed in a source manifest.

    Returns a list of discrepancy strings (empty = all match).
    A file that has changed or vanished since the manifest was
    written is reported, never silently accepted (T09).
    """
    problems = []
    repo_dir = Path(repo_dir)
    for entry in manifest.get("files", []):
        p = repo_dir / entry["path"]
        if entry["status"] == "missing":
            if p.exists():
                problems.append(f"{entry['path']}: was missing, now present")
            continue
        if not p.is_file():
            problems.append(f"{entry['path']}: missing at re-check")
            continue
        if sha256_file(p) != entry["sha256"]:
            problems.append(f"{entry['path']}: sha256 mismatch")
        if p.stat().st_size != entry["size_bytes"]:
            problems.append(f"{entry['path']}: size changed")
    return problems
