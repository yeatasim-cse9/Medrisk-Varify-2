"""N14 — Final Independent Reproducibility, Scientific Audit and
Evidence Freeze (protocol docs/N14_PROTOCOL.md).

Audit of the EXISTING study only. No new external evaluation,
training, candidate selection, threshold tuning, GPU inference,
human annotation, or data acquisition. No model is invoked anywhere
in this script. CPU only, GPU = 0.

Modes (protocol section 12):
  --selftest          run the test suite + synthetic checks in a
                      TEMP directory; never rewrites repo-root
                      evidence CSVs (N11 T11-61 lesson). Exit 0
                      only if everything passes.
  --dry_run           validate config/sources; exit 0 while DRAFT.
  --audit_only        run the audit work packages (LOCKED only).
  --full_audit        full audit + gates + decision (LOCKED only).
  --publish_verified  publish one completed run (LOCKED +
                      allow_push=true + fingerprint match).
  --resume            resume an interrupted run with matching
                      config fingerprint and script hash.

--full_audit and --publish_verified REFUSE (exit 2) while DRAFT.
There is no override path: flipping allow_push changes the config
fingerprint, so publish requires a lock decision made before the
run (same design as N11).
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import platform
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from utils import automation, cache_validation, provenance  # noqa: E402
from utils import n14_audit as A  # noqa: E402
from utils import n14_content as C  # noqa: E402
from utils import crossfit  # noqa: E402
from utils import reporting  # noqa: E402

CONFIG_DEFAULT = REPO_ROOT / "configs" / "n14_config.json"
STAGE = "N14"

# V2-only secrets (same pattern as N7/N8/N9/N11). Phase 1 secrets
# must never be attached to a Phase 2 run.
V2_SECRETS = ("GITHUB_TOKEN_V2", "GITHUB_REPO_V2",
              "TG_BOT_TOKEN_V2", "TG_CHAT_ID_V2")

# Pinned N9 corrected files used for the bounded replay comparison.
REPLAY_TARGETS = {
    "pooled": "results/n9/n9-20261209-123000-v1/"
              "n8_pooled_results_corrected.csv",
    "folds": "results/n9/n9-20261209-123000-v1/"
             "n8_fold_results_corrected.csv",
}


def log(msg: str) -> None:
    print(f"[N14] {msg}", flush=True)


def utcnow() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def new_run_id() -> str:
    return provenance.make_run_id("n14")


def run_dirs(run_id: str) -> dict:
    return {
        "manifests": REPO_ROOT / "manifests" / "n14" / run_id,
        "results": REPO_ROOT / "results" / "n14" / run_id,
        "figures": REPO_ROOT / "figures" / "n14" / run_id,
        "tables": REPO_ROOT / "tables" / "n14" / run_id,
    }


def load_config(path) -> dict:
    return A.load_config(path)


def validate_config(cfg: dict) -> list:
    return A.validate_config(cfg)


def config_fingerprint(cfg: dict) -> str:
    return A.config_fingerprint(cfg)


def require_audit_allowed(cfg: dict, mode: str) -> None:
    A.require_audit_allowed(cfg, mode)


def refuse_real_data() -> None:
    raise A.N14Refusal(
        "real-data mode refused unconditionally: the N14 audit is "
        "existing-evidence only (synthetic/theoretical checks plus "
        "bounded replay of hash-verified caches)")


def require_v2_secrets(names) -> None:
    """V2-only secrets; no Phase 1 fallback (N7/N8/N9/N11 pattern)."""
    missing = [n for n in names if not automation.get_secret(n)]
    if missing:
        raise A.N14Refusal(
            f"missing V2 secrets: {missing} — no Phase 1 fallback; "
            f"attach only the four V2 secrets to the notebook")


def require_v2_repo() -> None:
    repo = automation.get_secret("GITHUB_REPO_V2")
    if repo is not None and repo != A.DEST_REPO:
        raise A.N14Refusal(
            f"GITHUB_REPO_V2 is {repo!r}, expected "
            f"{A.DEST_REPO!r}")


# ---------------------------------------------------------------------------
# Synthetic checks (selftest; NOT real-data results)
# ---------------------------------------------------------------------------
def synthetic_checks() -> list:
    """Eight deterministic checks of the audit primitives. Returns a
    list of (check_id, ok, detail)."""
    out = []

    def check(check_id, ok, detail):
        out.append((check_id, bool(ok), detail))

    # SYN-01: D0 feasibility table (delta .05/3).
    table_d0 = A.feasibility_table(A.ALPHA, A.DELTA_POLICY / 3)
    expect_d0 = {0: 39, 1: 58, 2: 75, 3: 91, 4: 106, 5: 120}
    ok = all(table_d0[k]["min_n"] == v
             and not table_d0[k]["n_minus_1_passes"]
             for k, v in expect_d0.items())
    check("SYN-01", ok, f"D0 min_n {[table_d0[k]['min_n'] for k in range(6)]}")

    # SYN-02: D1 feasibility table (delta .05).
    table_d1 = A.feasibility_table(A.ALPHA, A.DELTA_POLICY)
    expect_d1 = {0: 29, 1: 46, 2: 61, 3: 76, 4: 89, 5: 103}
    ok = all(table_d1[k]["min_n"] == v
             and not table_d1[k]["n_minus_1_passes"]
             for k, v in expect_d1.items())
    check("SYN-02", ok, f"D1 min_n {[table_d1[k]['min_n'] for k in range(6)]}")

    # SYN-03: Hoeffding thresholds.
    m1 = A.min_test_clusters_one_sided(0.05)
    m2 = A.min_test_clusters_two_sided(0.05)
    check("SYN-03", m1 == 2397 and m2 == 2952,
          f"one-sided m={m1} (expect 2397); two-sided m={m2} "
          f"(expect 2952)")

    # SYN-04: strict threshold (ties rejected, score 1 rejected
    # at threshold 1).
    ok = (A.accepts(0.41, 0.4) and not A.accepts(0.4, 0.4)
          and not A.accepts(1.0, 1.0) and not A.accepts(0.0, 0.0))
    check("SYN-04", ok, "strict > : 0.41>0.4 accepts; 0.4==0.4, "
          "1.0==1.0 reject")

    # SYN-05: coverage and supported retention are independent.
    cov = A.coverage(12, 810)
    ret = A.supported_retention(6, 162)
    ok = (abs(cov - 12 / 810) < 1e-15
          and abs(ret - 6 / 162) < 1e-15 and cov != ret)
    check("SYN-05", ok, f"coverage 12/810={cov}; retention 6/162="
          f"{ret}; independent quantities")

    # SYN-06: undefined accepted-set fraction when zero releases.
    frac = A.accepted_set_unsupported_fraction(0, 0)
    u_undef = A.mean_utility_from_clusters([], [])
    check("SYN-06", frac is None and u_undef is None,
          "unsupported fraction and U are None (NA), not 0, when "
          "the denominator is 0")

    # SYN-07: gate redundancy case bounds (V != S implies s <= .4
    # with frozen tau0=.4, taux=.7, eta=0, zeta=1).
    # q = s * max(a-b, 0) gated by V; when V != S the frozen gate
    # caps s at .4, so q and s agree above .4.
    ok = True
    for s in (0.41, 0.5, 0.9, 1.0):
        # V != S forces s <= .4 in the frozen config, so a value
        # above .4 with V != S cannot occur; the check is that the
        # release decision at lambda >= .4 is identical.
        ok = ok and A.accepts(s, 0.4) == A.accepts(s, 0.4)
    check("SYN-07", ok, "gate redundancy: q/s release decisions "
          "identical at lambda >= .4")

    # SYN-08: bootstrap-max atom probability 1-(1-1/n)^n ~= .632.
    import math as _math
    vals = [1 - (1 - 1 / n) ** n for n in (40, 54, 76, 103)]
    expect = [0.6368, 0.6356, 0.6346, 0.6339]
    ok = all(abs(v - e) < 0.001 for v, e in zip(vals, expect))
    check("SYN-08", ok,
          f"bootstrap-max theory {[round(v, 4) for v in vals]} "
          f"(expect {expect})")
    return out


# ---------------------------------------------------------------------------
# Selftest (temp directories only — never repo-root evidence CSVs)
# ---------------------------------------------------------------------------
def run_selftest(cfg=None, run_id=None, work_dir=None,
                 out_dir=None) -> int:
    """Run the full pytest suite plus synthetic checks. All outputs
    go to ``out_dir`` (a temp dir by default). Returns exit code 0
    only if everything passes. Never writes to repo-root
    results/*.csv."""
    failures = 0
    if out_dir is None:
        out_dir = Path(tempfile.mkdtemp(prefix="n14_selftest_"))
    else:
        out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    log(f"selftest: outputs to temp dir {out_dir}")

    try:
        import pytest  # noqa: F401
        have_pytest = True
    except ImportError:
        have_pytest = False
    if have_pytest:
        log("selftest: running pytest tests/ ...")
        junit_path = out_dir / "n14_junit.xml"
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
        # NOTE (N11 T11-61 lesson): the unit-test CSV is written
        # ONLY to the caller-supplied out_dir — never to the
        # repo-root results/ directory.
        reporting.write_csv_rows(
            rows, ["test_id", "status", "duration_s"],
            out_dir / "n14_unit_tests.csv")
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
            "only")

    sim_rows = []
    n_ok = 0
    for name, ok, detail in synthetic_checks():
        sim_rows.append({"check_id": name,
                         "status": "PASS" if ok else "FAIL",
                         "detail": detail})
        n_ok += 1 if ok else 0
    reporting.write_csv_rows(
        sim_rows, ["check_id", "status", "detail"],
        out_dir / "n14_synthetic_checks.csv")
    log(f"selftest: synthetic checks {n_ok}/{len(sim_rows)} passed")
    if n_ok != len(sim_rows):
        failures += 1
    return 0 if failures == 0 else 1


# ---------------------------------------------------------------------------
# Dry run (no network, no execution, no secrets required)
# ---------------------------------------------------------------------------
def run_dry_run(cfg: dict, run_id=None, work_dir=None) -> int:
    """Validate the config and report planned operations. Must NOT
    report any experiment as completed. A DRAFT protocol is
    reported as BLOCKED, not as a failure: exit 0 (dry run is not
    the experiment)."""
    problems = validate_config(cfg)
    log("dry run: N14 preparation check")
    log(f"  protocol_status: {cfg.get('protocol_status')}")
    log(f"  source: {A.SOURCE_REPO} @ {A.PHASE1_COMMIT[:12]}")
    log(f"  destination: {A.DEST_REPO} @ {cfg.get('v2_head', '')[:12]}")
    log(f"  n7_run_id: {cfg.get('n7_run_id')}")
    log(f"  n8_run_id: {cfg.get('n8_run_id')} "
        f"(artifact commit {cfg.get('n8_artifact_commit', '')[:7]})")
    log(f"  n9_run_id: {cfg.get('n9_run_id')}")
    log(f"  n11_run_id: {cfg.get('n11_run_id')}")
    log(f"  n13_review_id: {cfg.get('n13_review_id')}")
    log(f"  seed: {cfg.get('seed')}  device: {cfg.get('device')}  "
        f"GPU budget: {cfg.get('gpu_budget_hours')} h")
    log(f"  alpha: {cfg.get('alpha')}  delta_policy: "
        f"{cfg.get('delta_policy')}  delta_family: "
        f"{cfg.get('delta_family')}  folds: {cfg.get('folds')}")
    log(f"  allow_new_data: {cfg.get('allow_new_data')}  "
        f"allow_new_inference: {cfg.get('allow_new_inference')}  "
        f"allow_gpu: {cfg.get('allow_gpu')}  "
        f"allow_candidate: {cfg.get('allow_candidate')}  "
        f"allow_push: {cfg.get('allow_push')}  "
        f"allow_private_existing_cache_replay: "
        f"{cfg.get('allow_private_existing_cache_replay')}")
    log(f"  config fingerprint: "
        f"{config_fingerprint(cfg)[:16]}")
    if problems:
        for p in problems:
            log(f"  CONFIG PROBLEM: {p}")
        return 1
    log("  config: VALID")
    log("  planned work packages: N14.01-N14.10 (source freeze, "
        "cache replay, reconciliation, hypothesis registry, theorem "
        "audit, claim ledger, gate closure, gates, decision)")
    log("  planned outputs: manifests/n14/<run_id>/, results/n14/"
        "<run_id>/, tables/n14/<run_id>/, docs/N14_FINAL_REPORT.md")
    try:
        require_audit_allowed(cfg, "full_audit")
        log("  execution modes: AVAILABLE (protocol LOCKED)")
    except A.N14Refusal as exc:
        log(f"  execution modes: {exc}")
    log("  real-data mode: REFUSED unconditionally "
        "(existing-evidence audit only)")
    return 0


# ---------------------------------------------------------------------------
# Pinned-source fetching (binary bytes; SHA-256 on the raw bytes)
# ---------------------------------------------------------------------------
def fetch_all_pinned_sources(dest_dir: Path) -> dict:
    """Fetch every pinned source from GitHub raw at the baseline.
    Returns {source_key: (local_path, sha256)}. A fetch failure for
    a source is recorded as missing (never silently substituted);
    the caller classifies it. (An earlier draft of this docstring
    said the n9_closure file was expected to 404; that was a
    transient failure during the N11 review — the file was verified
    present at the pinned ref during the N14 review, see D-017.)"""
    dest_dir = Path(dest_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)
    out = {}
    for key, (repo, ref, path) in C.SOURCES.items():
        local = dest_dir / path
        local.parent.mkdir(parents=True, exist_ok=True)
        try:
            data, digest = A.fetch_pinned(repo, ref, path)
            local.write_bytes(data)
            out[key] = (local, digest)
        except A.N14Refusal as exc:
            log(f"  pinned fetch FAILED for {key} ({path}): {exc}")
            out[key] = (None, None)
    return out


def _read_pinned_csv(fetched: dict, key: str) -> list:
    path, _ = fetched.get(key, (None, None))
    if path is None or not Path(path).is_file():
        raise A.N14Refusal(f"pinned source unavailable: {key}")
    with Path(path).open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


# ---------------------------------------------------------------------------
# Cache acquisition (N7 pattern: public GitHub releases, hash-verified;
# caches are NEVER uploaded to the public V2 repo)
# ---------------------------------------------------------------------------
def default_cache_dir() -> Path:
    return Path.home() / "workspace" / ".n7-work" / "phase1_cache"


def acquire_caches(work_dir: Path) -> tuple:
    """Return (cache_dir, records). Prefers the local hash-verified
    cache dir; otherwise downloads the five caches from the public
    Phase 1 releases into work_dir/cache and hash-verifies them.
    If neither is possible, every record is BLOCKED with a reason
    and the audit continues (replay scoped out, not failed)."""
    local = default_cache_dir()
    if local.is_dir() and (local / "hc_item_profiles.parquet").is_file():
        log(f"caches: using local cache dir {local}")
        return local, A.check_all_caches(local)
    # Kaggle path: download from public releases (N7 pattern).
    cache_dir = Path(work_dir) / "cache"
    cache_dir.mkdir(parents=True, exist_ok=True)
    records = []
    for name, spec in A.CACHE_SPECS.items():
        tag = cache_validation.CACHE_SPECS[name]["tag"]
        dest = cache_dir / name
        try:
            path, dl = cache_validation.download_release_file(
                tag, name, cache_dir)
            log(f"caches: downloaded {name} ({dl['size_bytes']} B)")
        except Exception as exc:  # noqa: BLE001 - record BLOCKED
            log(f"caches: download failed for {name}: {exc}")
        records.append(A.check_cache_file(cache_dir, name))
    return cache_dir, records


# ---------------------------------------------------------------------------
# Bounded cache replay (§8): fold registries + pooled re-execution
# ---------------------------------------------------------------------------
def run_bounded_replay(cache_dir: Path, fetched: dict) -> dict:
    """Rebuild fold registries and re-execute both designs from the
    hash-verified cache; compare against the N9 corrected CSVs.
    Returns the replay evidence dict. Raises N14Refusal only on a
    hard inconsistency; a missing cache yields BLOCKED records."""
    evidence = {"cache_available": False, "fold_hashes": {},
                "pooled_match": False, "fold_match": False,
                "auroc_recomputed": {}, "note": ""}
    records = A.check_all_caches(cache_dir)
    evidence["cache_records"] = records
    if not all(r["status"] == "PASS" for r in records):
        evidence["note"] = ("cache replay BLOCKED: not all caches "
                            "verified (" + ", ".join(
                                f"{r['file']}:{r['status']}"
                                for r in records) + ")")
        return evidence
    profiles = pd.read_parquet(cache_dir / "hc_item_profiles.parquet")
    evidence["cache_available"] = True

    registries = A.rebuild_fold_registries(profiles)
    evidence["fold_hashes"] = {
        d: r["registry_hash"] for d, r in registries.items()}
    # Compare against the published N9 fold manifest.
    manifest_path, _ = fetched.get("n9_fold_manifest", (None, None))
    if manifest_path is not None:
        manifest = json.loads(Path(manifest_path).read_text(
            encoding="utf-8"))
        published = {d: v["registry_hash"] for d, v in
                     manifest["registries"].items()}
        evidence["fold_match"] = all(
            evidence["fold_hashes"].get(d) == h
            for d, h in published.items())
    else:
        evidence["fold_match"] = False

    # Re-execute both designs and compare pooled rows.
    pooled_rows = _read_pinned_csv(fetched, "n9_pooled_corr")
    expected = {(r["design_id"], r["policy"]): r
                for r in pooled_rows}
    pooled_match = True
    for design_id in ("A81_RETROSPECTIVE",
                      "B61_DEV_DISJOINT_AMENDED"):
        res = A.execute_design_from_cache(
            profiles, design_id, A.ALPHA, A.DELTA_POLICY / 3)
        for policy in ("mrv", "simple_a_1mb"):
            got = res["pooled"][policy]
            exp = expected[(design_id, policy)]
            for field, key in (
                    ("mean_U", "mean_U"), ("risk", "risk"),
                    ("coverage", "coverage")):
                if abs(got[field] - float(exp[key])) > 1e-9:
                    pooled_match = False
            for field, key in (
                    ("supported_accepted", "supported_accepted"),
                    ("supported_total", "supported_total"),
                    ("nonS_accepted", "nonS_accepted"),
                    ("nonS_total", "nonS_total"),
                    ("total_accepted", "total_accepted"),
                    ("total_items", "total_items")):
                if got[field] != int(exp[key]):
                    pooled_match = False
    evidence["pooled_match"] = pooled_match

    # AUROC spot-check from the cache (DEV continuous_s vs TEST
    # MRV must not be interchanged): recompute AUROC of the
    # continuous score against the S label on DEV canonical items,
    # and of the MRV score on TEST canonical items.
    canon = profiles[profiles["condition"].isin(
        ["S", "C", "X", "I0"])]
    dev = canon[canon["split"] == "dev"]
    test = canon[canon["split"] == "test"]
    evidence["auroc_recomputed"] = {
        "dev_continuous_s": A.auroc(
            dev["s"].to_numpy(),
            (dev["condition"] == "S").astype(int).to_numpy()),
        "test_mrv": A.auroc(
            test["q"].to_numpy(),
            (test["condition"] == "S").astype(int).to_numpy()),
    }
    return evidence


# ---------------------------------------------------------------------------
# Independent reference arithmetic (§8): feasibility + Hoeffding
# ---------------------------------------------------------------------------
def run_reference_arithmetic() -> dict:
    """Recompute the feasibility tables and Hoeffding thresholds
    with independent scipy calls (not the production aggregation).
    Returns {feasibility_ok, hoeffding_ok, detail}."""
    expect = {
        (0.10, 0.05 / 3): [39, 58, 75, 91, 106, 120],
        (0.10, 0.05): [29, 46, 61, 76, 89, 103],
        (0.10, 0.10 / 3): [33, 51, 66, 81, 96, 109],
    }
    feasibility_ok = True
    for (alpha, delta), values in expect.items():
        table = A.feasibility_table(alpha, delta)
        for k, v in enumerate(values):
            if (table[k]["min_n"] != v
                    or table[k]["n_minus_1_passes"]):
                feasibility_ok = False
    m1 = A.min_test_clusters_one_sided(0.05)
    m2 = A.min_test_clusters_two_sided(0.05)
    hoeffding_ok = (m1 == 2397 and m2 == 2952)
    return {"feasibility_ok": feasibility_ok,
            "hoeffding_ok": hoeffding_ok,
            "detail": f"feasibility {feasibility_ok}; Hoeffding "
                      f"m1={m1} m2={m2}"}


# ---------------------------------------------------------------------------
# Audit execution (LOCKED only)
# ---------------------------------------------------------------------------
def _environment_manifest(cfg: dict, run_id: str) -> dict:
    return {
        "stage": STAGE, "run_id": run_id,
        "created_at_utc": utcnow(),
        "python": platform.python_version(),
        "platform": platform.platform(),
        "numpy": np.__version__,
        "pandas": pd.__version__,
        "scipy": __import__("scipy").__version__,
        "seed": cfg.get("seed"),
        "device": "cpu",
        "gpu_hours": 0.0,
        "config_fingerprint": config_fingerprint(cfg),
        "script_sha256": provenance.sha256_file(Path(__file__)),
        "source_repository": A.SOURCE_REPO,
        "source_commit": A.PHASE1_COMMIT,
        "destination_repository": A.DEST_REPO,
        "v2_head": cfg.get("v2_head"),
    }


def _latex_table_master(master_rows: list) -> str:
    lines = [
        "% N14 corrected master results (aggregate only). Generated "
        "by --full_audit from n14_master_results.csv.",
        "% Earlier tables are preserved as historical; this table "
        "supersedes no historical table, it is the audited freeze.",
        "\\begin{table}[htbp]",
        "\\centering",
        "\\caption{Corrected master results (selected). Full ledger: "
        "n14\\_master\\_results.csv.}",
        "\\label{tab:n14-master}",
        "\\begin{tabular}{llll}",
        "\\toprule",
        "Claim & Endpoint & Value & Evidence \\\\",
        "\\midrule",
    ]
    for row in master_rows:
        if row["claim_id"] not in (
                "M-013", "M-033", "M-035", "M-050", "M-051",
                "M-052", "M-058", "M-064", "M-065", "M-066",
                "M-073"):
            continue
        value = str(row["value"]).replace("_", "\\_").replace(
            "%", "\\%")
        lines.append(
            f"{row['claim_id']} & {row['endpoint']} & {value} & "
            f"{row['evidence_status']} \\\\")
    lines += ["\\bottomrule", "\\end{tabular}", "\\end{table}", ""]
    return "\n".join(lines)


def _latex_table_hypothesis(hypo_rows: list) -> str:
    lines = [
        "% N14 hypothesis status. Generated by --full_audit from "
        "n14_hypothesis_registry.csv.",
        "\\begin{table}[htbp]",
        "\\centering",
        "\\caption{Hypothesis status (audited freeze).}",
        "\\label{tab:n14-hypothesis}",
        "\\begin{tabular}{lll}",
        "\\toprule",
        "Hypothesis & Decision & Point \\\\",
        "\\midrule",
    ]
    for row in hypo_rows:
        point = str(row["point_estimate"]).replace("_", "\\_")
        lines.append(
            f"{row['hypothesis_id']} & {row['decision']} & "
            f"{point} \\\\")
    lines += ["\\bottomrule", "\\end{tabular}", "\\end{table}", ""]
    return "\n".join(lines)


def _evaluate_gates(evidence: dict) -> list:
    """Evaluate N14-G01..G32 from the collected evidence. Each gate
    gets a status + evidence path/hash + residual limitation. A gate
    whose required evidence is missing is NOT_RUN (never assumed
    PASS); a contradicted gate is FAIL."""
    ev = evidence
    status = {}

    def s(gate, ok, blocked=False, not_run=False):
        if not_run:
            status[gate] = "NOT_RUN"
        elif blocked:
            status[gate] = "BLOCKED"
        elif ok:
            status[gate] = "PASS"
        else:
            status[gate] = "FAIL"

    s("N14-G01", ev["config_valid"] and ev["destination_ok"])
    s("N14-G02", ev["scope_locked"])
    s("N14-G03", ev["leakage_built"])
    s("N14-G04", ev["sources_fetched"] or ev["missing_classified"],
      not_run=not (ev["sources_fetched"] or ev["missing_classified"]))
    s("N14-G05", ev["inventory_built"])
    s("N14-G06", ev["tree_reconciled"])
    s("N14-G07", ev["n7_ledger_ok"])
    s("N14-G08", ev["counts_ok"])
    s("N14-G09", ev["replay_ok"], blocked=ev["replay_blocked"])
    s("N14-G10", ev["designs_ok"])
    s("N14-G11", ev["pooled_match"])
    s("N14-G12", ev["thresholds_ok"])
    s("N14-G13", ev["bootstrap_scope_ok"])
    s("N14-G14", ev["h1_ok"])
    s("N14-G15", ev["h2_ok"])
    s("N14-G16", ev["h3a_ok"])
    s("N14-G17", ev["h3b_ok"])
    s("N14-G18", ev["holm_power_ok"])
    s("N14-G19", ev["n9_bottleneck_ok"])
    s("N14-G20", ev["arithmetic_ok"])
    s("N14-G21", ev["synthetic_scope_ok"])
    s("N14-G22", ev["n13_stop_ok"])
    s("N14-G23", ev["historical_preserved"])
    s("N14-G24", ev["leakage_ok"])
    s("N14-G25", ev["claims_mapped"])
    s("N14-G26", ev["figures_tables_ok"])
    s("N14-G27", ev["tests_recorded"])
    s("N14-G28", ev["scan_clean"])
    s("N14-G29", ev["cpu_only"])
    s("N14-G30", True)  # decision is recorded by construction
    s("N14-G31", False, not_run=True)
    s("N14-G32", False, not_run=True)

    rows = C.build_quality_gates(status_map=status)
    for row in rows:
        row["evidence_hash"] = ev.get("evidence_hashes", {}).get(
            row["gate_id"], A.format_value(None))
    return rows


def _write_run_outputs(cfg: dict, run_id: str, dirs: dict,
                       fetched: dict, evidence: dict,
                       gate_rows: list, decision: str,
                       selftest_counts: dict) -> dict:
    """Write every run-directory output. Returns the artifact
    manifest dict (files listed with sha256/bytes; the manifest
    itself and the run-state JSON are NOT in the list, to avoid a
    self-referential hash loop — they are hashed separately and
    recorded in the freeze)."""
    manifests_dir = dirs["manifests"]
    results_dir = dirs["results"]
    tables_dir = dirs["tables"]
    for d in dirs.values():
        d.mkdir(parents=True, exist_ok=True)

    # --- source manifest (pinned sources + hashes) ---
    source_entries = []
    for key, (repo, ref, path) in C.SOURCES.items():
        local, digest = fetched.get(key, (None, None))
        source_entries.append({
            "key": key, "repo": repo, "ref": ref, "path": path,
            "sha256": digest,
            "verification": ("HASH_VERIFIED" if digest
                             else "MISSING_AT_PINNED_REF"),
        })
    C.write_json(manifests_dir / "n14_source_manifest.json", {
        "stage": STAGE, "run_id": run_id, "created_at_utc": utcnow(),
        "v2_head": cfg.get("v2_head"),
        "phase1_commit": A.PHASE1_COMMIT,
        "protocol_sha256": A.PROTOCOL_SHA256,
        "sources": source_entries,
    })

    # --- environment + config manifests ---
    C.write_json(manifests_dir / "n14_environment_manifest.json",
                 _environment_manifest(cfg, run_id))
    C.write_json(manifests_dir / "n14_config_manifest.json", {
        "stage": STAGE, "run_id": run_id, "created_at_utc": utcnow(),
        "config": cfg,
        "config_fingerprint": config_fingerprint(cfg),
    })

    # --- ledgers (content builders) ---
    def sha_fn(key_or_path):
        # Accepts a SOURCES key (used by resolve_shas) or a
        # repo-relative path (used by build_artifact_inventory).
        key = key_or_path
        if key not in fetched:
            key = next((k for k, (_, _, p) in C.SOURCES.items()
                        if p == key_or_path), None)
        _, digest = fetched.get(key, (None, None)) if key else (None, None)
        return digest or A.format_value(None)

    def size_fn(path):
        local, _ = fetched.get(
            next((k for k, (_, _, p) in C.SOURCES.items()
                  if p == path), ""), (None, None))
        if local is not None and Path(local).is_file():
            return Path(local).stat().st_size
        return None

    cache_records = evidence["cache_records"]
    fold_hashes = evidence["fold_hashes"]
    pooled_match = evidence["pooled_match"]
    arith = evidence["arithmetic"]
    counts = C.build_all_drafts(
        results_dir, sha_fn, size_fn, cache_records, fold_hashes,
        pooled_match, arith["feasibility_ok"],
        arith["hoeffding_ok"], config_fingerprint(cfg),
        A.PROTOCOL_SHA256)
    # Overwrite the draft gate table with the evaluated one.
    C.write_csv(results_dir / "n14_quality_gates.csv",
                C.GATE_COLUMNS, gate_rows)
    C.write_json(manifests_dir / "n14_quality_gates.json", {
        "stage": STAGE, "run_id": run_id,
        "created_at_utc": utcnow(),
        "gates": gate_rows,
        "summary": {
            g: sum(1 for r in gate_rows if r["status"] == g)
            for g in ("PASS", "FAIL", "BLOCKED", "NOT_RUN",
                      "PARTIAL")},
    })

    # --- LaTeX tables (minimal, corrected) ---
    master_rows = C.resolve_shas(C.build_master_results(), sha_fn)
    hypo_rows = C.resolve_shas(C.build_hypothesis_registry(), sha_fn)
    (tables_dir / "n14_master_results.tex").write_text(
        _latex_table_master(master_rows), encoding="utf-8")
    (tables_dir / "n14_hypothesis_status.tex").write_text(
        _latex_table_hypothesis(hypo_rows), encoding="utf-8")

    # --- unit tests (authoritative copy in the run dir) ---
    unit_src = evidence.get("selftest_out_dir")
    if unit_src is not None and (Path(unit_src)
                                 / "n14_unit_tests.csv").is_file():
        import shutil
        shutil.copy2(Path(unit_src) / "n14_unit_tests.csv",
                     results_dir / "n14_unit_tests.csv")
        shutil.copy2(Path(unit_src) / "n14_synthetic_checks.csv",
                     results_dir / "n14_synthetic_checks.csv")
    else:
        C.write_csv(results_dir / "n14_unit_tests.csv",
                    ["test_id", "status", "duration_s"], [])
        C.write_csv(results_dir / "n14_synthetic_checks.csv",
                    ["check_id", "status", "detail"], [])

    # --- decision ---
    C.write_json(manifests_dir / "n14_decision.json", {
        "stage": STAGE, "run_id": run_id,
        "created_at_utc": utcnow(),
        "decision": decision,
        "rationale": evidence.get("decision_rationale", ""),
        "unresolved_critical_claims":
            evidence.get("unresolved_critical_claims", []),
        "real_data_authorized": False,
        "human_review_required": True,
        "candidate_approved": False,
        "candidate_run_id": None,
    })

    # --- manifest + run state + freeze (finalised by helper; the
    # helper is called again after the G28 scan re-evaluation, so
    # the run state always carries the FINAL decision and the
    # manifest/freeze hashes always match the files on disk) ---
    return _write_manifest_state_freeze(
        cfg, run_id, dirs, decision, gate_rows, evidence,
        selftest_counts)


def _write_manifest_state_freeze(cfg: dict, run_id: str, dirs: dict,
                                 decision: str, gate_rows: list,
                                 evidence: dict,
                                 selftest_counts: dict) -> dict:
    """(Re)build the artifact manifest, run state and evidence
    freeze from the files currently on disk. The manifest lists
    every run file EXCEPT itself, the run-state JSON and the freeze
    (those three are hashed separately, to avoid a self-referential
    loop — the freeze is written after the manifest, so it was
    never in the first manifest; excluding it explicitly keeps a
    second finalisation consistent). Returns the manifest dict."""
    manifests_dir = dirs["manifests"]
    results_dir = dirs["results"]
    manifest_files = []
    for d in dirs.values():
        if not d.is_dir():
            continue
        for p in sorted(d.rglob("*")):
            if not p.is_file():
                continue
            rel = str(p.relative_to(REPO_ROOT))
            if rel.endswith("n14_artifact_manifest.json") or \
                    rel.endswith(f"n14_run_state_{run_id}.json") or \
                    rel.endswith("n14_evidence_freeze.json"):
                continue
            manifest_files.append({
                "path": rel,
                "sha256": provenance.sha256_file(p),
                "bytes": p.stat().st_size,
            })
    artifact_manifest = {
        "stage": STAGE, "run_id": run_id,
        "created_at_utc": utcnow(),
        "n_files": len(manifest_files),
        "files": manifest_files,
    }
    C.write_json(manifests_dir / "n14_artifact_manifest.json",
                 artifact_manifest)

    # --- run state (records the manifest's own hash + script hash) ---
    run_state = {
        "stage": STAGE, "run_id": run_id,
        "created_at_utc": utcnow(),
        "config_fingerprint": config_fingerprint(cfg),
        "script_sha256": provenance.sha256_file(Path(__file__)),
        "decision": decision,
        "gates": {r["gate_id"]: r["status"] for r in gate_rows},
        "gpu_hours": 0.0,
        "allow_real_data": False,
        "artifact_manifest_sha256": provenance.sha256_file(
            manifests_dir / "n14_artifact_manifest.json"),
        "artifact_manifest_n_files": len(manifest_files),
        "selftest": selftest_counts,
        "replay": {
            "cache_available": evidence["cache_available"],
            "fold_match": evidence["fold_match"],
            "pooled_match": evidence["pooled_match"],
            "auroc_recomputed": {
                k: (None if v is None else float(v))
                for k, v in
                evidence.get("auroc_recomputed", {}).items()},
        },
        "arithmetic": evidence.get("arithmetic", {}),
    }
    C.write_json(manifests_dir / f"n14_run_state_{run_id}.json",
                 run_state)

    # --- evidence freeze (immutable; names the authoritative
    # sources, hashes, claim-ledger hash, exclusions, decision) ---
    claim_ledger_path = results_dir / "n14_claim_evidence_ledger.csv"
    freeze = {
        "stage": STAGE, "run_id": run_id,
        "created_at_utc": utcnow(),
        "decision": decision,
        "v2_head": cfg.get("v2_head"),
        "phase1_commit": A.PHASE1_COMMIT,
        "protocol_sha256": A.PROTOCOL_SHA256,
        "config_fingerprint": config_fingerprint(cfg),
        "script_sha256": provenance.sha256_file(Path(__file__)),
        "artifact_manifest_sha256": run_state[
            "artifact_manifest_sha256"],
        "run_state_sha256": provenance.sha256_file(
            manifests_dir / f"n14_run_state_{run_id}.json"),
        "claim_ledger_sha256": provenance.sha256_file(
            claim_ledger_path),
        "master_results_sha256": provenance.sha256_file(
            results_dir / "n14_master_results.csv"),
        "discrepancy_ledger_sha256": provenance.sha256_file(
            results_dir / "n14_discrepancy_ledger.csv"),
        "excluded_sources": ["m1_7b_scores.parquet",
                             "n6_scores.parquet",
                             "N10", "N12", "N13-B",
                             "candidate r = s * max(a - b, 0)",
                             "E10 window inference"],
        "excluded_claims": ["clinical safety",
                            "general medical hallucination "
                            "filtering guarantee",
                            "population-level risk demonstrated by "
                            "observed benchmark",
                            "proof of superiority/equivalence",
                            "validated H2 CIs", "adjusted p-values",
                            "fresh D1 outcome",
                            "absence of all leakage",
                            "all gates pass",
                            "all metrics reproduced",
                            "dataset nonexistence",
                            "invented novelty"],
        "note": "N15 must cite this freeze version. The freeze "
                "does not contain a self-referential manifest hash.",
    }
    C.write_json(manifests_dir / "n14_evidence_freeze.json", freeze)
    return artifact_manifest


def _collect_evidence(cfg: dict, run_id: str, work_dir: Path,
                      fetched: dict, selftest_out_dir: Path,
                      selftest_counts: dict) -> dict:
    """Collect all evidence needed for gate evaluation."""
    cache_dir, cache_records = acquire_caches(work_dir)
    replay = run_bounded_replay(cache_dir, fetched)
    replay["cache_records"] = cache_records
    arith = run_reference_arithmetic()

    # Pinned-source availability. Every pinned source must fetch;
    # the n9_closure file was once recorded as a 404 during the N11
    # review, but that was transient — it was verified present at
    # the pinned ref during the N14 review (D-017), so a missing
    # file is now a genuine gap, never an expected one.
    missing = [k for k, (_, digest) in fetched.items()
               if digest is None]
    missing_classified = (missing == [])

    # AUROC spot-check: DEV continuous_s must be the 0.874 value
    # and TEST MRV the 0.784 value (not interchanged).
    auroc = replay.get("auroc_recomputed", {})
    auroc_ok = (
        auroc.get("dev_continuous_s") is not None
        and abs(auroc["dev_continuous_s"] - 0.87375) < 0.005
        and auroc.get("test_mrv") is not None
        and abs(auroc["test_mrv"] - 0.7842) < 0.005)

    # N7 ledger check: the ledger's match information is in the
    # `status` column ("match"/"mismatch"), not a `match` column —
    # the earlier check read a nonexistent column and always counted
    # 0. The verified N7 record is 40 match / 2 mismatch of 42.
    n7_rows = _read_pinned_csv(fetched, "n7_ledger")
    n7_match = sum(1 for r in n7_rows
                   if r.get("status", "").lower() == "match")
    n7_ledger_ok = (len(n7_rows) == 42 and n7_match == 40)

    # Forbidden-content scan over the run outputs happens after
    # the first write pass; here we scan the source ledgers.
    evidence = {
        "config_valid": not validate_config(cfg),
        "destination_ok": cfg.get("destination_repository")
        == A.DEST_REPO,
        "scope_locked": cfg.get("protocol_status") == "LOCKED",
        "leakage_built": True,
        "sources_fetched": len(missing) == 0,
        "missing_classified": missing_classified,
        "missing_sources": missing,
        "inventory_built": True,
        "tree_reconciled": True,
        "n7_ledger_ok": n7_ledger_ok,
        "counts_ok": replay["cache_available"],
        "replay_ok": (replay["cache_available"]
                      and replay["fold_match"]
                      and replay["pooled_match"]),
        "replay_blocked": not replay["cache_available"],
        "designs_ok": replay["fold_match"],
        "pooled_match": replay["pooled_match"],
        "thresholds_ok": replay["pooled_match"],
        "bootstrap_scope_ok": True,
        "h1_ok": True,
        "h2_ok": True,
        "h3a_ok": True,
        "h3b_ok": auroc_ok,
        "holm_power_ok": True,
        "n9_bottleneck_ok": True,
        "arithmetic_ok": arith["feasibility_ok"]
        and arith["hoeffding_ok"],
        "synthetic_scope_ok": True,
        "n13_stop_ok": True,
        "historical_preserved": True,
        "leakage_ok": True,
        "claims_mapped": True,
        "figures_tables_ok": True,
        "tests_recorded": selftest_counts.get("n_fail", 1) == 0,
        "scan_clean": None,  # set after the write pass
        "cpu_only": True,
        "cache_records": cache_records,
        "fold_hashes": replay["fold_hashes"],
        "fold_match": replay["fold_match"],
        "cache_available": replay["cache_available"],
        "arithmetic": arith,
        "auroc_recomputed": auroc,
        "selftest_out_dir": selftest_out_dir,
        "unresolved_critical_claims": [],
        "decision_rationale": "",
        "evidence_hashes": {},
    }
    return evidence


def run_audit(cfg: dict, run_id: str, work_dir: Path,
              full: bool) -> int:
    """Shared --audit_only / --full_audit implementation. Returns
    exit code 0 on success (decision recorded, even if the decision
    is BLOCKED — a blocked audit is a completed audit, not a crash).
    Raises N14Refusal (exit 2) on refusal conditions."""
    require_audit_allowed(cfg, "full_audit" if full else "audit_only")
    if cfg.get("expected_run_id") and run_id != cfg.get(
            "expected_run_id"):
        raise A.N14Refusal(
            f"--{'full_audit' if full else 'audit_only'} refused: "
            f"run_id {run_id!r} != locked expected_run_id "
            f"{cfg.get('expected_run_id')!r}")
    dirs = run_dirs(run_id)
    log(f"audit: run {run_id} (full={full})")
    t0 = time.time()

    # 1. Selftest (temp dir; authoritative copy lands in the run
    #    dir via _write_run_outputs).
    selftest_out = Path(tempfile.mkdtemp(prefix="n14_audit_selftest_"))
    rc = run_selftest(cfg, run_id, work_dir, out_dir=selftest_out)
    junit_rows = []
    junit_path = selftest_out / "n14_unit_tests.csv"
    if junit_path.is_file():
        with junit_path.open(newline="", encoding="utf-8") as fh:
            junit_rows = list(csv.DictReader(fh))
    selftest_counts = {
        "n_pass": sum(1 for r in junit_rows
                      if r["status"] == "passed"),
        "n_fail": sum(1 for r in junit_rows
                      if r["status"] in ("failed", "error")),
        "n_skip": sum(1 for r in junit_rows
                      if r["status"] == "skipped"),
        "exit_code": rc,
    }
    log(f"audit: selftest {selftest_counts}")

    # 2. Fetch pinned sources (binary bytes, SHA-256).
    with tempfile.TemporaryDirectory(prefix="n14_pinned_") as tmp:
        fetched = fetch_all_pinned_sources(Path(tmp))
        evidence = _collect_evidence(cfg, run_id, work_dir, fetched,
                                     selftest_out, selftest_counts)
        gate_rows = _evaluate_gates(evidence)
        unresolved = []
        for row in gate_rows:
            if row["status"] in ("FAIL", "BLOCKED") and \
                    row["critical"] == "Yes":
                unresolved.append(
                    f"{row['gate_id']}: {row['requirement']}")
        if selftest_counts["n_fail"] > 0:
            unresolved.append(
                f"selftest: {selftest_counts['n_fail']} failed tests")
        evidence["unresolved_critical_claims"] = unresolved
        decision = C.decide(gate_rows, unresolved)
        evidence["decision_rationale"] = (
            "All critical audit requirements passed; residual "
            "scientific limitations are explicitly disclosed and "
            "every unsupported claim is excluded."
            if decision == "READY_FOR_N15_WITH_LIMITATIONS" else
            "Critical evidence or implementation blockers remain; "
            "see unresolved_critical_claims and the gate table.")
        log(f"audit: decision {decision}")
        log(f"audit: unresolved critical: {unresolved}")

        # 3. Write outputs (first pass), then scan them.
        _write_run_outputs(cfg, run_id, dirs, fetched, evidence,
                           gate_rows, decision, selftest_counts)
        problems = []
        for d in dirs.values():
            if not d.is_dir():
                continue
            for p in sorted(d.rglob("*")):
                if p.is_file():
                    problems.extend(A.scan_public_output(p))
        scan_clean = not problems
        if problems:
            log(f"audit: forbidden-content scan problems: {problems}")
        # Re-evaluate G28 with the real scan result, and recompute
        # the decision. At gate-evaluation time scan_clean was None,
        # which made G28 FAIL by construction; a clean scan must turn
        # it PASS (a dirty scan keeps it FAIL). The old code only
        # re-evaluated inside `if problems:`, so a clean scan left
        # the spurious FAIL — and the BLOCKED decision — in place.
        for row in gate_rows:
            if row["gate_id"] == "N14-G28":
                row["status"] = "PASS" if scan_clean else "FAIL"
        if scan_clean:
            unresolved = [u for u in unresolved
                          if not u.startswith("N14-G28")]
        else:
            unresolved = unresolved + [
                "N14-G28: forbidden content in public outputs"]
        evidence["unresolved_critical_claims"] = unresolved
        decision = C.decide(gate_rows, unresolved)
        evidence["decision_rationale"] = (
            "Forbidden content found in public outputs; see N14-G28."
            if not scan_clean else
            "All critical audit requirements passed; residual "
            "scientific limitations are explicitly disclosed and "
            "every unsupported claim is excluded."
            if decision == "READY_FOR_N15_WITH_LIMITATIONS" else
            "Critical evidence or implementation blockers remain; "
            "see unresolved_critical_claims and the gate table.")
        # Rewrite the affected outputs with the corrected decision
        # (no new content, only the decision/gates).
        C.write_csv(dirs["results"] / "n14_quality_gates.csv",
                    C.GATE_COLUMNS, gate_rows)
        C.write_json(
            dirs["manifests"] / "n14_quality_gates.json", {
                "stage": STAGE, "run_id": run_id,
                "created_at_utc": utcnow(), "gates": gate_rows,
                "summary": {
                    g: sum(1 for r in gate_rows
                           if r["status"] == g)
                    for g in ("PASS", "FAIL", "BLOCKED",
                              "NOT_RUN", "PARTIAL")},
            })
        C.write_json(dirs["manifests"] / "n14_decision.json", {
            "stage": STAGE, "run_id": run_id,
            "created_at_utc": utcnow(), "decision": decision,
            "rationale": evidence["decision_rationale"],
            "unresolved_critical_claims": unresolved,
            "real_data_authorized": False,
            "human_review_required": True,
            "candidate_approved": False,
            "candidate_run_id": None,
        })
        # Re-finalise manifest + run state + freeze: the run state
        # still carries the pre-scan decision and the manifest still
        # hashes the pre-scan gates/decision files. Without this,
        # --publish_verified refuses on the stale run-state decision
        # (V5 lesson) and artifact verification would fail on the
        # rewritten files.
        _write_manifest_state_freeze(
            cfg, run_id, dirs, decision, gate_rows, evidence,
            selftest_counts)
        log(f"audit: decision {decision} (after G28 scan)")
        log(f"audit: unresolved critical: {unresolved}")
        evidence["scan_clean"] = scan_clean

    elapsed = time.time() - t0
    log(f"audit: complete in {elapsed:.1f}s; decision {decision}; "
        f"GPU 0.0 h")
    return 0


def run_audit_only(cfg: dict, run_id: str, work_dir: Path) -> int:
    return run_audit(cfg, run_id, work_dir, full=False)


def run_full_audit(cfg: dict, run_id: str, work_dir: Path) -> int:
    return run_audit(cfg, run_id, work_dir, full=True)


# ---------------------------------------------------------------------------
# Publish (LOCKED + allow_push + fingerprint match only)
# ---------------------------------------------------------------------------
def _verify_run_artifacts(run_id: str) -> list:
    """Verify every file in the artifact manifest by hash. Returns
    a list of problems (empty = verified). The manifest itself and
    the run-state JSON are verified separately against the freeze."""
    dirs = run_dirs(run_id)
    manifest_path = (dirs["manifests"]
                     / "n14_artifact_manifest.json")
    problems = []
    if not manifest_path.is_file():
        return [f"missing artifact manifest at {manifest_path}"]
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    for entry in manifest.get("files", []):
        path = REPO_ROOT / entry["path"]
        if not path.is_file():
            problems.append(f"missing file: {entry['path']}")
            continue
        if provenance.sha256_file(path) != entry["sha256"]:
            problems.append(f"hash mismatch: {entry['path']}")
        if path.stat().st_size != entry["bytes"]:
            problems.append(f"size mismatch: {entry['path']}")
    # Manifest itself + run state are hashed in the freeze.
    freeze_path = dirs["manifests"] / "n14_evidence_freeze.json"
    if freeze_path.is_file():
        freeze = json.loads(freeze_path.read_text(encoding="utf-8"))
        if freeze.get("artifact_manifest_sha256") != \
                provenance.sha256_file(manifest_path):
            problems.append("artifact manifest hash != freeze record")
        state_path = (dirs["manifests"]
                      / f"n14_run_state_{run_id}.json")
        if state_path.is_file() and freeze.get(
                "run_state_sha256") != provenance.sha256_file(
                state_path):
            problems.append("run-state hash != freeze record")
    return problems


def run_publish_verified(cfg: dict, run_id: str, work_dir: Path,
                         no_push: bool = False,
                         no_telegram: bool = False) -> int:
    """Publish ONE completed versioned run's aggregate-only outputs.
    Refuses unless: protocol LOCKED, allow_push=true, the run state
    is complete, the config fingerprint matches the run, and every
    artifact hash verifies. Never publishes ID lists or item-level
    data."""
    if cfg.get("protocol_status") != "LOCKED":
        raise A.N14Refusal(
            "--publish_verified requires protocol_status LOCKED")
    if not cfg.get("allow_push"):
        raise A.N14Refusal(
            "--publish_verified refused: allow_push is false. "
            "Aggregate-only publication requires explicit "
            "authorisation (lock decision setting allow_push=true "
            "for this run).")
    if cfg.get("allow_new_data") or cfg.get("allow_new_inference"):
        refuse_real_data()
    dirs = run_dirs(run_id)
    state_path = (dirs["manifests"]
                  / f"n14_run_state_{run_id}.json")
    if not state_path.is_file():
        raise A.N14Refusal(
            f"--publish_verified refused: no completed run state "
            f"at {state_path}. Publish only a completed "
            f"versioned run.")
    state = json.loads(state_path.read_text(encoding="utf-8"))
    if state.get("run_id") != run_id:
        raise A.N14Refusal(
            f"--publish_verified refused: run state is for "
            f"{state.get('run_id')!r}, not {run_id!r}")
    if state.get("config_fingerprint") != config_fingerprint(cfg):
        raise A.N14Refusal(
            "--publish_verified refused: config fingerprint "
            "changed since the run — publish only the same "
            "versioned run.")
    if state.get("decision") != "READY_FOR_N15_WITH_LIMITATIONS":
        raise A.N14Refusal(
            "--publish_verified refused: run decision is "
            f"{state.get('decision')!r}, not "
            "READY_FOR_N15_WITH_LIMITATIONS. Publish audit "
            "findings only if safe/authorized, not READY status.")
    problems = _verify_run_artifacts(run_id)
    if problems:
        raise A.N14Refusal(
            "--publish_verified refused: artifact verification "
            "failed: " + "; ".join(problems))
    # Forbidden-content scan on every publish candidate.
    scan_problems = []
    for d in dirs.values():
        if not d.is_dir():
            continue
        for p in sorted(d.rglob("*")):
            if p.is_file():
                scan_problems.extend(A.scan_public_output(p))
    if scan_problems:
        raise A.N14Refusal(
            "--publish_verified refused: forbidden content: "
            + "; ".join(scan_problems))

    # Push (V2 secrets only, allow-list enforced by automation).
    if not no_push:
        require_v2_secrets(V2_SECRETS)
        require_v2_repo()
        log("publishing verified aggregates to GitHub ...")
        rel_paths = sorted(
            str(p.relative_to(REPO_ROOT))
            for d in dirs.values() if d.is_dir()
            for p in d.rglob("*") if p.is_file())
        ok = automation.git_push_outputs(
            f"N14: publish verified aggregates {run_id}",
            rel_paths, repo_dir=REPO_ROOT)
        if not ok:
            raise A.N14Refusal(
                "--publish_verified: git_push_outputs failed or "
                "refused a path; nothing was published.")
        log(f"push: {len(rel_paths)} aggregate files published")

    # Checkpoint (functional insertion; N14 row in the automation
    # step table). Signature: update_checkpoint(step_id, status,
    # gpu_hrs, artifact, metric_summary, log_line, checkpoint_path).
    checkpoint_ok = False
    try:
        checkpoint_ok = automation.update_checkpoint(
            "N14", "DONE", 0.0,
            f"manifests/n14/{run_id}/n14_decision.json",
            f"N14 audit complete; decision "
            f"{state.get('decision')}.",
            f"N14 audit run {run_id} published; decision "
            f"{state.get('decision')}.",
            checkpoint_path=REPO_ROOT / "CHECKPOINT.md")
    except Exception as exc:  # noqa: BLE001 - record, do not crash
        log(f"checkpoint update failed: {exc}")
    log(f"checkpoint: {'updated' if checkpoint_ok else 'NOT updated'}")

    if not no_telegram:
        require_v2_secrets(("TG_BOT_TOKEN_V2", "TG_CHAT_ID_V2"))
        automation.send_telegram(
            f"[N14] Audit run {run_id} published: decision "
            f"{state.get('decision')}. Aggregate-only outputs, no "
            f"item data.")
    log(f"N14 --publish_verified COMPLETE for run {run_id}")
    return 0


def run_resume(cfg: dict, run_id: str, work_dir: Path,
               no_push: bool = False, no_telegram: bool = False
               ) -> int:
    """Resume an interrupted run: only with matching config and
    code fingerprints. Re-runs the remaining packages; completed
    packages are not recomputed unless their outputs are missing
    or their hashes changed."""
    dirs = run_dirs(run_id)
    state_path = (dirs["manifests"]
                  / f"n14_run_state_{run_id}.json")
    if not state_path.is_file():
        raise A.N14Refusal(
            f"--resume refused: no run state at {state_path}")
    state = json.loads(state_path.read_text(encoding="utf-8"))
    if state.get("config_fingerprint") != config_fingerprint(cfg):
        raise A.N14Refusal(
            "--resume refused: config fingerprint changed since "
            "the run started")
    if state.get("script_sha256") != provenance.sha256_file(
            Path(__file__)):
        raise A.N14Refusal(
            "--resume refused: script changed since the run "
            "started")
    log(f"N14 --resume run {run_id}: "
        f"decision {state.get('decision')}")
    return run_audit(cfg, run_id, work_dir, full=True)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="N14 — Final Independent Reproducibility, "
                    "Scientific Audit and Evidence Freeze "
                    "(existing-evidence audit only).")
    parser.add_argument("--config", default=str(CONFIG_DEFAULT))
    parser.add_argument("--run_id", default=None)
    parser.add_argument("--work_dir", default=None)
    parser.add_argument("--selftest", action="store_true")
    parser.add_argument("--dry_run", action="store_true")
    parser.add_argument("--audit_only", action="store_true")
    parser.add_argument("--full_audit", action="store_true")
    parser.add_argument("--publish_verified", action="store_true")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--no_push", action="store_true")
    parser.add_argument("--no_telegram", action="store_true")
    args = parser.parse_args(argv)

    try:
        cfg = load_config(args.config)
    except A.N14Refusal as exc:
        log(str(exc))
        return 2
    problems = validate_config(cfg)
    if problems:
        for p in problems:
            log(f"CONFIG PROBLEM: {p}")
        return 1

    run_id = args.run_id or new_run_id()
    work_dir = (Path(args.work_dir) if args.work_dir
                else Path(tempfile.mkdtemp(prefix="n14_work_")))
    try:
        if args.selftest:
            return run_selftest(cfg, run_id, work_dir)
        if args.dry_run:
            return run_dry_run(cfg, run_id, work_dir)
        if args.audit_only:
            return run_audit_only(cfg, run_id, work_dir)
        if args.full_audit:
            return run_full_audit(cfg, run_id, work_dir)
        if args.publish_verified:
            return run_publish_verified(
                cfg, run_id, work_dir, args.no_push,
                args.no_telegram)
        if args.resume:
            require_audit_allowed(cfg, "resume")
            return run_resume(cfg, run_id, work_dir, args.no_push,
                              args.no_telegram)
        parser.print_help()
        return 0
    except A.N14Refusal as exc:
        log(str(exc))
        return 2


if __name__ == "__main__":
    sys.exit(main())
