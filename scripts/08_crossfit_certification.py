"""N8 — Leakage-Aware Three-Fold Pooled Cluster-Level Risk
Certification (E8).

Protocol LOCKED 2026-12-09 10:28 +06 (user approval); licence
GRANTED (author permission + supervisor approval, recorded in
DATA_LICENSING.md). Empirical execution is authorised under the
locked protocol — in particular the HealthContradict licence gate
(§1.3 hard gate #4) is resolved. The H3a repair is approved and
executed in N8 (locked SAP decision (d)). This script enforces
the gates: empirical modes (--audit_only, --freeze_folds, --full)
REFUSE with exit 2 while protocol_status is not LOCKED or the
licence is unresolved. --selftest, --dry_run and --synthetic work
without real data or write credentials.

Designs (protocol §0, §3.2):
  A81_RETROSPECTIVE — all 81 clusters; proposal-aligned
    retrospective threshold cross-fitting (DEV selection overlap).
  B61_DEV_DISJOINT_AMENDED — 36 CAL + 25 TEST clusters only;
    recommended amended, development-disjoint evaluation.

CLI modes (mutually exclusive where required):
  --selftest     pytest suite + synthetic checks S1-S7 (no data)
  --dry_run      validate config, report plan, no writes
  --audit_only   acquire + validate caches, N7 closure manifest
  --freeze_folds deterministic fold registry (needs audit outputs)
  --synthetic    §6.3 synthetic diagnostics (no real data)
  --full         audit -> folds -> execute -> bootstrap -> report
  --resume       validate hashes, then continue a staged run
  --no_push      genuinely prevents all remote writes
  --no_telegram  suppresses Telegram notifications
  --config       config path (default configs/n8_config.json)
  --run_id       immutable run ID (generated if omitted)
  --work_dir     private work dir (default <repo>/../mrv_n8_private)

Reuses the hardened V2 automation (utils/automation.py) and the N7
utils after inspection: provenance, cache_validation,
certification, metrics, bootstrap, multiplicity, reporting.
Never executes Phase 1 automation; the reference clone is
read-only (push URL DISABLED).
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from utils import automation  # noqa: E402
from utils import bootstrap as boot  # noqa: E402
from utils import cache_validation as cacheval  # noqa: E402
from utils import certification as cert  # noqa: E402
from utils import crossfit as xf  # noqa: E402
from utils import crossfit_bootstrap as xboot  # noqa: E402
from utils import metrics  # noqa: E402
from utils import multiplicity  # noqa: E402
from utils import n8_reporting as n8rep  # noqa: E402
from utils import provenance  # noqa: E402
from utils import reporting  # noqa: E402

get_secret = automation.get_secret
send_telegram = automation.send_telegram
git_push_outputs = automation.git_push_outputs
update_checkpoint = automation.update_checkpoint

SOURCE_REPO_URL = "https://github.com/yeatasim-cse9/medrisk-verify.git"
DESTINATION_REPO = "yeatasim-cse9/Medrisk-Varify-2"
V2_SECRETS = ["GITHUB_TOKEN_V2", "GITHUB_REPO_V2",
              "TG_BOT_TOKEN_V2", "TG_CHAT_ID_V2"]

# Expected N7 cache hashes (protocol §2.1, from the N7 manifest).
EXPECTED_CACHE_HASHES = {
    "hc_item_profiles.parquet":
        "e61efb9ecbdd9e371fb58cece8c35417f3880dc16e19e5347fe3f0e7451e532f",
    "e1_mei_scores.parquet":
        "4f1b096a4ec1ebe763246acdb1dfd2243472b09147f00a616e499c606a857494",
    "e3_native_scores.parquet":
        "2eb70fe785dde9c0e1b2f7b3fdcb4bbd1941f8afc4575403f4678ca2f7cae4dd",
}

# Licence statuses that authorise empirical execution (protocol
# §1.3 hard gate #4). Anything else — including UNRESOLVED and
# DENIED — blocks empirical modes.
LICENCE_RESOLVED = ("GRANTED", "SUPERVISOR_DETERMINATION")
LICENCE_KNOWN = LICENCE_RESOLVED + ("UNRESOLVED", "PENDING", "DENIED")


class N8Refusal(Exception):
    """Raised when an execution mode is refused (protocol gate,
    missing prerequisite, licence blocker, or safety rule)."""


def utcnow() -> str:
    return provenance.utcnow_iso()


def log(msg: str):
    print(f"[N8] {msg}")


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
N8_CONFIG_FIELDS = {
    "stage": str, "experiment": str, "protocol_status": str,
    "source_repository": str, "source_commit": str,
    "destination_repository": str, "device": str,
    "gpu_budget_hours": (int, float), "seed": int,
    "designs": list, "main_amended_design": str, "fold_count": int,
    "alpha": (int, float), "delta_star": (int, float),
    "delta_total": (int, float), "fold_delta_rule": str,
    "policies": list, "release_rule": str,
    "practical_effect": (int, float),
    "bootstrap_legacy_reps": int, "bootstrap_diagnostic_reps": int,
    "confidence_level": (int, float), "bootstrap_scope": str,
    "holmscope": list, "allow_test_tuning": bool,
    "allow_gpu": bool, "allow_original_repo_writes": bool,
    "allow_public_item_cache_upload": bool,
    "allow_release_overwrite": bool,
    "licence_status": str, "licence_evidence_ref": str,
}


def load_config(path) -> dict:
    path = Path(path)
    if not path.is_file():
        raise N8Refusal(f"config not found: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def validate_config(cfg: dict) -> list:
    """Return a list of config problems (empty = valid). Strict:
    unknown or missing fields are rejected, types are checked,
    and every locked value is pinned to the protocol."""
    problems = []
    unknown = sorted(set(cfg) - set(N8_CONFIG_FIELDS))
    if unknown:
        problems.append(f"unknown config fields: {unknown}")
    for field, typ in N8_CONFIG_FIELDS.items():
        if field not in cfg:
            problems.append(f"missing config field: {field}")
            continue
        value = cfg[field]
        # bool is a subclass of int: reject bools for non-bool
        # fields explicitly.
        if isinstance(value, bool) and typ is not bool:
            problems.append(f"{field} must be {typ}, got bool")
        elif not isinstance(value, typ):
            problems.append(
                f"{field} must be {typ}, got "
                f"{type(value).__name__}")
    if problems:
        return problems
    if cfg.get("stage") != "N8":
        problems.append(f"stage is {cfg.get('stage')!r}, expected 'N8'")
    if cfg.get("experiment") != "E8":
        problems.append("experiment must be 'E8'")
    if cfg.get("protocol_status") not in (
            "DRAFT_PENDING_APPROVAL", "LOCKED"):
        problems.append(
            f"protocol_status {cfg.get('protocol_status')!r} not "
            "DRAFT_PENDING_APPROVAL or LOCKED")
    if cfg.get("source_repository") != provenance.SOURCE_REPOSITORY:
        problems.append("source_repository mismatch")
    if cfg.get("source_commit") != provenance.SOURCE_COMMIT:
        problems.append("source_commit is not the pinned commit")
    if cfg.get("destination_repository") != DESTINATION_REPO:
        problems.append("destination_repository mismatch")
    if cfg.get("device") != "cpu":
        problems.append(f"device {cfg.get('device')!r} != 'cpu'")
    if cfg.get("gpu_budget_hours") != 0:
        problems.append("gpu_budget_hours must be 0")
    if cfg.get("seed") != provenance.MASTER_SEED:
        problems.append(f"seed {cfg.get('seed')} != "
                        f"{provenance.MASTER_SEED}")
    if cfg.get("designs") != ["A81_RETROSPECTIVE",
                              "B61_DEV_DISJOINT_AMENDED"]:
        problems.append("designs must be [A81_RETROSPECTIVE, "
                        "B61_DEV_DISJOINT_AMENDED]")
    if cfg.get("main_amended_design") != "B61_DEV_DISJOINT_AMENDED":
        problems.append("main_amended_design must be "
                        "B61_DEV_DISJOINT_AMENDED")
    if cfg.get("fold_count") != 3:
        problems.append("fold_count must be 3")
    if float(cfg.get("alpha", -1)) != 0.1:
        problems.append("alpha must be 0.1")
    if float(cfg.get("delta_star", -1)) != 0.05:
        problems.append("delta_star must be 0.05")
    if float(cfg.get("delta_total", -1)) != 0.1:
        problems.append("delta_total must be 0.1")
    if cfg.get("fold_delta_rule") != "delta_star/fold_count":
        problems.append("fold_delta_rule must be "
                        "'delta_star/fold_count'")
    if cfg.get("policies") != ["mrv", "simple_a_1mb"]:
        problems.append("policies must be ['mrv', 'simple_a_1mb']")
    if cfg.get("release_rule") != "strict_gt":
        problems.append("release_rule must be 'strict_gt'")
    if float(cfg.get("practical_effect", -1)) != 0.05:
        problems.append("practical_effect must be 0.05")
    if cfg.get("bootstrap_legacy_reps") != 2000:
        problems.append("bootstrap_legacy_reps must be 2000")
    if cfg.get("bootstrap_diagnostic_reps") != 10000:
        problems.append("bootstrap_diagnostic_reps must be 10000")
    if float(cfg.get("confidence_level", -1)) != 0.95:
        problems.append("confidence_level must be 0.95")
    if cfg.get("bootstrap_scope") != (
            "joint_fold_stratified_recalibration_diagnostic"):
        problems.append("bootstrap_scope mismatch")
    if cfg.get("holmscope") != ["H1", "H2", "H3a"]:
        problems.append("holmscope must be ['H1', 'H2', 'H3a']")
    for flag in ("allow_test_tuning", "allow_gpu",
                 "allow_original_repo_writes",
                 "allow_public_item_cache_upload",
                 "allow_release_overwrite"):
        if cfg.get(flag):
            problems.append(f"{flag} must be false")
    if cfg.get("licence_status") not in LICENCE_KNOWN:
        problems.append(
            f"licence_status {cfg.get('licence_status')!r} not in "
            f"{list(LICENCE_KNOWN)}")
    if not cfg.get("licence_evidence_ref"):
        problems.append("licence_evidence_ref must be non-empty")
    return problems


def require_empirical_allowed(cfg: dict, mode: str):
    """Hard preflight gate (protocol §1.3): empirical modes need
    a LOCKED protocol AND a resolved licence. Refuses with exit 2
    and a clear BLOCKED message; a DRAFT protocol or an unresolved
    licence is never treated as a failure of the preparation."""
    status = cfg.get("protocol_status")
    if status != "LOCKED":
        raise N8Refusal(
            f"BLOCKED: --{mode} requires protocol_status LOCKED, "
            f"but configs/n8_config.json says {status!r}. N8 "
            f"empirical execution is not authorised until the "
            f"preflight and design lock pass. Only --selftest, "
            f"--dry_run and --synthetic are available while the "
            f"protocol is DRAFT_PENDING_APPROVAL.")
    licence = cfg.get("licence_status")
    if licence not in LICENCE_RESOLVED:
        raise N8Refusal(
            f"BLOCKED: --{mode} requires a resolved HealthContradict "
            f"licence (GRANTED or SUPERVISOR_DETERMINATION), but "
            f"licence_status is {licence!r} "
            f"(evidence ref: {cfg.get('licence_evidence_ref')}). "
            f"Protocol §1.3 hard gate #4: preparation and synthetic "
            f"tests only until permission is resolved or a "
            f"supervisor/institutional determination is recorded.")


def v2_secrets_present() -> dict:
    """Presence (never values) of the V2 secrets."""
    return {name: bool(get_secret(name)) for name in V2_SECRETS}


def require_v2_secrets(names) -> None:
    missing = [n for n in names if not get_secret(n)]
    if missing:
        raise N8Refusal(
            f"missing required V2 secrets: {missing}. Failing loudly "
            f"instead of falling back to Phase 1 credentials.")


def require_v2_repo() -> None:
    """Fail closed on a V2 identity mismatch."""
    repo = get_secret("GITHUB_REPO_V2")
    if repo and repo != DESTINATION_REPO:
        raise N8Refusal(
            f"GITHUB_REPO_V2 is {repo!r}, expected "
            f"{DESTINATION_REPO!r}; refusing to write anywhere else")


# ---------------------------------------------------------------------------
# Phase 1 reference clone (read-only)
# ---------------------------------------------------------------------------
def clone_reference(work_dir: Path):
    """Clone Phase 1 into <work_dir>/mrv_phase1_reference, check
    out the pinned commit detached, verify HEAD, DISABLE pushes.
    Raises N8Refusal on any mismatch or if the dir exists."""
    dest = Path(work_dir) / "mrv_phase1_reference"
    if dest.exists():
        raise N8Refusal(
            f"reference dir {dest} already exists; remove it manually "
            f"after verifying it holds no unrecovered outputs (the "
            f"script never deletes an existing run directory)")
    subprocess.run(["git", "clone", SOURCE_REPO_URL, str(dest)],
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
    return dest, head


def default_work_dir() -> Path:
    return REPO_ROOT.parent / "mrv_n8_private"


def run_dir(cfg: dict, run_id: str) -> dict:
    """Per-run output directories (protocol §11): immutable
    per-run subdirectories; never overwrite N7 or a prior N8 run."""
    return {
        "manifests": REPO_ROOT / "manifests" / "n8" / run_id,
        "results": REPO_ROOT / "results" / "n8" / run_id,
        "figures": REPO_ROOT / "figures" / "n8" / run_id,
        "tables": REPO_ROOT / "tables" / "n8" / run_id,
    }


def _write_run_state(cfg: dict, run_id: str, work_dir: Path,
                     packages_done: list, extra: dict | None = None):
    state = {
        "stage": "N8",
        "run_id": run_id,
        "config_fingerprint": provenance.config_fingerprint(cfg),
        "script_sha256": n8rep.sha256_file(Path(__file__).resolve()),
        "source_commit": provenance.SOURCE_COMMIT,
        "work_dir": str(work_dir),
        "packages_done": packages_done,
        "updated_at_utc": utcnow(),
    }
    if extra:
        state.update(extra)
    reporting.write_json(
        state, REPO_ROOT / "manifests" / "n8" / run_id
        / f"n8_run_state_{run_id}.json")


# ---------------------------------------------------------------------------
# Self-test (unit + synthetic tests)
# ---------------------------------------------------------------------------
def run_selftest() -> int:
    """Run the full pytest suite (N7 + N8) and the §6.3 synthetic
    checks. Writes results/n8_unit_tests.csv and
    results/n8_synthetic_checks.csv. Returns a Unix exit code."""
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

        junit_path = Path(tempfile.gettempdir()) / "n8_junit.xml"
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
            REPO_ROOT / "results" / "n8_unit_tests.csv")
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
    for fn in xboot.SYNTHETIC_CHECKS:
        name, ok, detail = fn()
        sim_rows.append({"check_id": name,
                         "status": "PASS" if ok else "FAIL",
                         "detail": detail})
        n_ok += 1 if ok else 0
    reporting.write_csv_rows(
        sim_rows, ["check_id", "status", "detail"],
        REPO_ROOT / "results" / "n8_synthetic_checks.csv")
    log(f"selftest: synthetic checks {n_ok}/{len(sim_rows)} passed")
    if n_ok != len(sim_rows):
        failures += 1
    return 0 if failures == 0 else 1


def _pytest_counts_from_csv() -> dict:
    """Count pytest outcomes from results/n8_unit_tests.csv
    (written by run_selftest). Used for the QG22 entry of the N7
    closure manifest."""
    import csv

    path = REPO_ROOT / "results" / "n8_unit_tests.csv"
    counts = {"passed": 0, "failed": 0, "skipped": 0}
    if not path.is_file():
        return counts
    with open(path, newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            status = row.get("status", "")
            if status == "passed":
                counts["passed"] += 1
            elif status in ("failed", "error"):
                counts["failed"] += 1
            elif status == "skipped":
                counts["skipped"] += 1
    return counts


# ---------------------------------------------------------------------------
# Dry run (no network, no execution, no secrets required)
# ---------------------------------------------------------------------------
def run_dry_run(cfg: dict) -> int:
    """Validate the config and report planned operations. Must NOT
    report any experiment as completed. A DRAFT protocol or an
    unresolved licence is reported as BLOCKED, not as a failure:
    exit 0 (dry run is not the experiment)."""
    problems = validate_config(cfg)
    log("dry run: N8 preparation check")
    log(f"  protocol_status: {cfg.get('protocol_status')}")
    log(f"  licence_status: {cfg.get('licence_status')} "
        f"(ref: {cfg.get('licence_evidence_ref')})")
    log(f"  source: {cfg.get('source_repository')} @ "
        f"{str(cfg.get('source_commit'))[:12]}")
    log(f"  seed: {cfg.get('seed')}  device: {cfg.get('device')}  "
        f"GPU budget: {cfg.get('gpu_budget_hours')} h")
    log(f"  designs: {cfg.get('designs')} "
        f"(main amended: {cfg.get('main_amended_design')})")
    log(f"  bootstrap: legacy {cfg.get('bootstrap_legacy_reps')} / "
        f"diagnostic {cfg.get('bootstrap_diagnostic_reps')}")
    log(f"  config fingerprint: "
        f"{provenance.config_fingerprint(cfg)[:16]}")
    if problems:
        for p in problems:
            log(f"  CONFIG PROBLEM: {p}")
        return 1
    log("  config: VALID")
    log("  planned work packages: N8.01-N8.12 "
        "(closure, lock, acquisition, validation, folds, execution, "
        "bootstrap, inference, figures, push)")
    log("  planned outputs: manifests/n8/<run_id>/, results/n8/"
        "<run_id>/, figures/n8/<run_id>/, tables/n8/<run_id>/, "
        "manifests/n7_closure_<run_id>.json")
    try:
        require_empirical_allowed(cfg, "full")
        log("  execution modes: AVAILABLE (protocol LOCKED, licence "
            "resolved)")
    except N8Refusal as exc:
        log(f"  execution modes: {exc}")
    return 0


# ---------------------------------------------------------------------------
# Synthetic diagnostics (no real data, no credentials)
# ---------------------------------------------------------------------------
def run_synthetic(cfg: dict) -> int:
    """Run the §6.3 synthetic diagnostics on synthetic clusters
    only. Works while the protocol is DRAFT and the licence is
    unresolved. Writes results/n8_synthetic_checks.csv."""
    log("synthetic: running §6.3 synthetic diagnostics "
        "(synthetic clusters only; no real scores)")
    rows = []
    n_ok = 0
    for fn in xboot.SYNTHETIC_CHECKS:
        name, ok, detail = fn()
        rows.append({"check_id": name,
                     "status": "PASS" if ok else "FAIL",
                     "detail": detail})
        n_ok += 1 if ok else 0
        log(f"  {name}: {'PASS' if ok else 'FAIL'} — {detail}")
    reporting.write_csv_rows(
        rows, ["check_id", "status", "detail"],
        REPO_ROOT / "results" / "n8_synthetic_checks.csv")
    log(f"synthetic: {n_ok}/{len(rows)} checks passed")
    return 0 if n_ok == len(rows) else 1

# ---------------------------------------------------------------------------
# Audit (N8.03–N8.04): acquire + validate caches, N7 closure
# ---------------------------------------------------------------------------
def _verify_cache_hash(name: str, actual_sha: str) -> None:
    """Reject a cache whose SHA-256 differs from the N7 manifest,
    even when size matches (protocol §9 T03). Raises N8Refusal."""
    expected = EXPECTED_CACHE_HASHES[name]
    if actual_sha != expected:
        raise N8Refusal(
            f"{name}: SHA-256 mismatch: downloaded "
            f"{actual_sha[:16]}... != N7 manifest "
            f"{expected[:16]}... (same size does not imply same "
            f"score version)")


def h3a_repair_approved(cfg: dict) -> bool:
    """Locked SAP decision (d): the H3a repair is approved and
    executed in N8. Approval was recorded at lock (protocol
    LOCKED, user approval 2026-12-09 10:28 +06). A DRAFT protocol
    has no approved repair, so e3 is not loaded and the repair
    reports BLOCKED — never silently skipped."""
    return cfg.get("protocol_status") == "LOCKED"


def _load_caches(work_dir: Path, cfg: dict):
    """Download the N8 caches into work_dir/phase1_cache from the
    GitHub release assets (mirrors the N7 audit acquisition) and
    load them. Split labels are lowercased at the load boundary
    (N7 lesson). Only V2 secrets are used; hashes are verified
    against the N7 manifest. The e3 cache is loaded only when the
    H3a repair is approved (locked SAP decision (d)); otherwise
    it is skipped with a log line, never silently. Returns
    (frames, acquisition) where acquisition maps filename ->
    asset metadata."""
    cache_dir = Path(work_dir) / "phase1_cache"
    cache_dir.mkdir(parents=True, exist_ok=True)
    frames, acquisition = {}, {}
    names = ["hc_item_profiles.parquet", "e1_mei_scores.parquet"]
    if h3a_repair_approved(cfg):
        names.append("e3_native_scores.parquet")
    for name in names:
        spec = cacheval.CACHE_SPECS[name]
        meta = cacheval.get_release_metadata(spec["tag"])
        asset = next((a for a in meta["assets"] if a["name"] == name),
                     None)
        if asset is None:
            raise N8Refusal(
                f"{name}: asset missing from release {spec['tag']}")
        path, dl = cacheval.download_release_file(
            spec["tag"], name, cache_dir,
            expected_size=spec["expected_size_bytes"])
        _verify_cache_hash(name, dl["sha256"])
        df = cacheval.load_parquet_checked(path, name)
        # Lowercase split labels at the load boundary (N7 lesson).
        df["split"] = df["split"].astype(str).str.lower()
        frames[name] = df
        acquisition[name] = {
            "tag": spec["tag"],
            "asset_id": asset["id"],
            "size_bytes": dl["size_bytes"],
            "expected_size_bytes": spec["expected_size_bytes"],
            "size_match": dl["size_match"],
            "sha256": dl["sha256"],
            "n_rows": int(len(df)),
        }
        log(f"audit: {name}: {len(df)} rows, sha256 "
            f"{dl['sha256'][:16]}... verified")
    if "e3_native_scores.parquet" not in frames:
        # H3a repair not approved (protocol not LOCKED): the cache
        # is intentionally not loaded here.
        log("audit: e3_native_scores.parquet NOT loaded "
            "(H3a repair not approved: protocol_status is not "
            "LOCKED)")
    return frames, acquisition


def _join_and_validate(profiles, e1) -> dict:
    """Cross-cache join validation (§2.2): 1,106/1,106 overlap,
    fields identical, score agreement within 5e-7, q_simple =
    a*(1-b) within 1e-6 (6-decimal storage of a/b), canonical
    counts per split. Polarity is derived from proposed_answer
    (neither cache has a polarity column); the item_id suffix
    (hc:<cluster>:<condition>:<hash>:<yes|no>) must agree with it.
    Returns a validation dict."""
    out = {}
    merged = profiles.merge(
        e1, on="item_id", how="outer", suffixes=("_prof", "_e1"),
        indicator=True)
    out["n_rows_profiles"] = len(profiles)
    out["n_rows_e1"] = len(e1)
    out["n_join_left_only"] = int((merged["_merge"] == "left_only")
                                  .sum())
    out["n_join_right_only"] = int((merged["_merge"] == "right_only")
                                   .sum())
    out["n_join_overlap"] = int((merged["_merge"] == "both").sum())
    joined = merged[merged["_merge"] == "both"].copy()
    # Fields present in both caches (e1 has no polarity column).
    for field in ("cluster_id", "split", "condition", "group"):
        out[f"mismatch_{field}"] = int(
            (joined[f"{field}_prof"] != joined[f"{field}_e1"]).sum())
    # Polarity: proposed_answer must match the item_id suffix.
    suffix = joined["item_id"].str.rsplit(":", n=1).str[-1]
    out["mismatch_polarity_suffix"] = int(
        (suffix != joined["proposed_answer_prof"]).sum())
    out["max_abs_diff_score_mrv_q"] = float(
        (joined["score_mrv"] - joined["q"]).abs().max())
    out["max_abs_diff_score_simple_q_simple"] = float(
        (joined["score_simple"] - joined["q_simple"]).abs().max())
    formula = joined["a"] * (1 - joined["b"])
    out["max_abs_diff_q_simple_formula"] = float(
        (joined["q_simple"] - formula).abs().max())
    out["join_tolerance"] = xf.JOIN_TOLERANCE
    out["qsimple_formula_tolerance"] = xf.QSIMPLE_FORMULA_TOLERANCE
    ok = (out["n_join_left_only"] == 0
          and out["n_join_right_only"] == 0
          and out["n_join_overlap"] == 1106
          and all(out[f"mismatch_{f}"] == 0
                  for f in ("cluster_id", "split", "condition",
                            "group"))
          and out["mismatch_polarity_suffix"] == 0
          and out["max_abs_diff_score_mrv_q"] <= xf.JOIN_TOLERANCE
          and out["max_abs_diff_score_simple_q_simple"]
          <= xf.JOIN_TOLERANCE
          and out["max_abs_diff_q_simple_formula"]
          <= xf.QSIMPLE_FORMULA_TOLERANCE)
    out["join_ok"] = bool(ok)
    if not ok:
        raise N8Refusal(f"cross-cache join validation FAILED: {out}")
    # Canonical cluster counts per split (after the join).
    clusters = xf.build_canonical_clusters(profiles)
    counts = {}
    for split in ("dev", "cal", "test"):
        ids = [cid for cid, cl in clusters.items()
               if cl["original_split"] == split]
        counts[split] = {
            "n_clusters": len(ids),
            "n_items": sum(clusters[c]["n_items"] for c in ids),
            "n_s": sum(clusters[c]["n_s"] for c in ids),
            "n_non_s": sum(clusters[c]["n_nons"] for c in ids),
        }
    out["canonical_clusters"] = counts
    expected = {"dev": (20, 200), "cal": (36, 360),
                "test": (25, 250)}
    for split, (n_cl, n_it) in expected.items():
        if (counts[split]["n_clusters"] != n_cl
                or counts[split]["n_items"] != n_it):
            raise N8Refusal(
                f"canonical counts mismatch for {split}: "
                f"{counts[split]} (expected {n_cl}/{n_it})")
    if len(clusters) != 81:
        raise N8Refusal(
            f"expected 81 canonical clusters, got {len(clusters)}")
    out["n_clusters"] = len(clusters)
    out["n_canonical_items"] = sum(cl["n_items"]
                                   for cl in clusters.values())
    log("audit: cross-cache join 1,106/1,106; score diffs within "
        "tolerance; canonical 81/810 (DEV 20/200, CAL 36/360, "
        "TEST 25/250)")
    return out


def _verify_split_manifests(source_ref: Path, profiles,
                            dirs: dict) -> dict:
    """N8 split verification (protocol §2.3, mirrors N7.04).

    The split manifests store QUESTION texts, not cluster IDs, so
    the checkable assertions are: question counts 20/36/25, seed
    20261207, no question text shared across splits (counts and
    hashes only — question text is never written to outputs), zero
    cluster-ID overlap across splits, canonical composition, and
    one split per cluster. Source-level independence is
    NOT_VERIFIABLE_FROM_CACHE. Raises N8Refusal on any FAIL."""
    rows, leakage = [], []
    ok = True

    def check(check_id, description, passed, detail="",
              status=None):
        nonlocal ok
        st = status or ("PASS" if passed else "FAIL")
        if st == "FAIL":
            ok = False
        rows.append({"check_id": check_id,
                     "description": description,
                     "status": st, "detail": detail})
        return passed

    expected = {"dev": 20, "cal": 36, "test": 25}
    question_sets = {}
    for split, n_exp in expected.items():
        p = Path(source_ref) / "manifests" / f"split_ids_{split}.json"
        if not p.is_file():
            check(f"split_{split}_manifest",
                  f"split_ids_{split}.json present", False,
                  "missing from reference clone")
            continue
        payload = json.loads(p.read_text(encoding="utf-8"))
        qs = payload.get("question_ids")
        check(f"split_{split}_manifest_seed",
              f"split_ids_{split}.json seed == 20261207",
              payload.get("seed") == 20261207,
              f"seed={payload.get('seed')}")
        if isinstance(qs, list):
            question_sets[split] = set(qs)
            check(f"split_{split}_manifest_questions",
                  f"split_ids_{split}.json question count == {n_exp}",
                  len(qs) == n_exp, f"found {len(qs)} questions")
        else:
            check(f"split_{split}_manifest_questions",
                  f"split_ids_{split}.json has question_ids list",
                  False, "no question_ids list")
    # No question text shared across splits (hashes only in output).
    for a, b in (("dev", "cal"), ("dev", "test"), ("cal", "test")):
        if a in question_sets and b in question_sets:
            inter = question_sets[a] & question_sets[b]
            check(f"question_overlap_{a}_{b}",
                  f"no question text in both {a} and {b}",
                  len(inter) == 0, f"intersection size {len(inter)}")
    # Cluster sets per split from the profile cache (lowercase
    # split labels at the load boundary).
    split_norm = profiles["split"].astype(str).str.lower()
    cluster_sets = {}
    for split in ("dev", "cal", "test"):
        cluster_sets[split] = set(
            profiles.loc[split_norm == split,
                         "cluster_id"].unique().tolist())
    overlap = cacheval.check_split_overlap(cluster_sets)
    for pair, inter in overlap.items():
        a, b = pair.split("_")
        check(f"overlap_{a}_{b}", f"no cluster in both {a} and {b}",
              len(inter) == 0, f"intersection size {len(inter)}")
    for split, n_exp in expected.items():
        n = len(cluster_sets.get(split, set()))
        check(f"n_clusters_{split}",
              f"{split} cluster count == {n_exp}", n == n_exp,
              f"found {n}")
    comp = cacheval.check_canonical_composition(profiles)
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
    one_split = cacheval.check_one_split_per_cluster(profiles)
    check("one_split_per_cluster",
          "no question-cluster crosses DEV/CAL/TEST",
          one_split["ok"],
          f"{len(one_split['bad_clusters'])} clusters span splits")
    overlap_ok = all(len(v) == 0 for v in overlap.values())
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
    reporting.write_csv_rows(
        rows, ["check_id", "description", "status", "detail"],
        dirs["results"] / "n8_split_audit.csv")
    reporting.write_csv_rows(
        leakage, ["check_id", "description", "status", "detail"],
        dirs["results"] / "n8_leakage_audit.csv")
    summary = {
        "dev_clusters": len(cluster_sets.get("dev", set())),
        "cal_clusters": len(cluster_sets.get("cal", set())),
        "test_clusters": len(cluster_sets.get("test", set())),
        "status": "PASS" if ok else "FAIL",
    }
    reporting.write_json(
        {"stage": "N8", "work_package": "N8.04",
         "summary": summary, "checks": rows, "leakage": leakage},
        dirs["manifests"] / "n8_split_verification.json")
    if not ok:
        raise N8Refusal(
            "split verification FAILED (see "
            "results/n8/<run_id>/n8_split_audit.csv)")
    log("audit: split verification PASS (20/36/25 clusters, no "
        "cross-split cluster or question overlap)")
    return summary


def run_audit(cfg: dict, run_id: str, work_dir: Path,
              no_push: bool = False,
              rerun_test_counts: dict | None = None) -> int:
    """N8.03/N8.04 audit: clone reference, acquire + validate
    caches, write the source/input manifests and the N7 closure
    manifest. Pushes audit artifacts unless --no_push (mirrors the
    N7 run_audit push behavior)."""
    require_empirical_allowed(cfg, "audit_only")
    require_v2_secrets(["GITHUB_TOKEN_V2", "GITHUB_REPO_V2"])
    require_v2_repo()
    if no_push:
        log("audit: --no_push set — no remote writes will occur")
    dirs = run_dir(cfg, run_id)
    for d in dirs.values():
        d.mkdir(parents=True, exist_ok=True)
    source_ref, head_sha = clone_reference(work_dir)
    frames, acquisition = _load_caches(work_dir, cfg)
    profiles = frames["hc_item_profiles.parquet"]
    e1 = frames["e1_mei_scores.parquet"]
    # Schema validation (N7 cache specs; e3 included when the H3a
    # repair is approved and the cache was loaded).
    schema_names = ["hc_item_profiles.parquet",
                    "e1_mei_scores.parquet"]
    if "e3_native_scores.parquet" in frames:
        schema_names.append("e3_native_scores.parquet")
    schema_rows = []
    for name in schema_names:
        try:
            rep = cacheval.validate_schema(frames[name], name)
            schema_rows.append({
                "cache": name,
                "check": "schema",
                "status": rep.get("status", ""),
                "n_rows": rep.get("n_rows", ""),
                "missing_columns": ";".join(
                    rep.get("missing_columns", [])),
                "duplicate_id_count": rep.get(
                    "duplicate_id_count", ""),
                "issues": "; ".join(rep.get("issues", [])),
                "notes": "; ".join(rep.get("notes", [])),
            })
        except Exception as exc:
            schema_rows.append({"cache": name,
                                "check": "schema",
                                "status": "FAIL",
                                "n_rows": "",
                                "missing_columns": "",
                                "duplicate_id_count": "",
                                "issues": str(exc),
                                "notes": ""})
    reporting.write_csv_rows(
        schema_rows,
        ["cache", "check", "status", "n_rows", "missing_columns",
         "duplicate_id_count", "issues", "notes"],
        dirs["results"] / "n8_cache_validation.csv")
    if any(r["status"] not in ("PASS",) for r in schema_rows):
        raise N8Refusal(
            "cache schema validation FAILED (see "
            "results/n8/<run_id>/n8_cache_validation.csv)")
    join = _join_and_validate(profiles, e1)
    # Split-manifest verification (protocol §2.3, N7.04 pattern).
    _verify_split_manifests(source_ref, profiles, dirs)
    # Source manifest. write_source_manifest hardcodes stage "N7"
    # (it is an N7 helper); patch the returned dict to N8 and add
    # the provenance correction, then rewrite the file.
    source_manifest = provenance.write_source_manifest(
        source_ref, head_sha,
        dirs["manifests"] / "n8_source_manifest.json")
    source_manifest["stage"] = "N8"
    source_manifest["work_package"] = "N8.03"
    source_manifest["run_id"] = run_id
    source_manifest["config_fingerprint"] = \
        provenance.config_fingerprint(cfg)
    source_manifest["v2_commit_sha"] = n8rep.N7_CLOSURE_V2_COMMIT_SHA
    source_manifest["v2_tree_sha"] = n8rep.N7_CLOSURE_V2_TREE_SHA
    source_manifest["provenance_note"] = (
        "3cde2b6b78... is the commit SHA of 3cde2b6, not a tree SHA "
        "(protocol §1.1 mislabel corrected).")
    reporting.write_json(
        source_manifest,
        dirs["manifests"] / "n8_source_manifest.json")
    input_manifest = {
        "stage": "N8",
        "run_id": run_id,
        "expected_hashes": EXPECTED_CACHE_HASHES,
        "acquisition": acquisition,
        "cross_cache_join": join,
        "schema_validation": "n8_cache_validation.csv",
        "licence_status": cfg.get("licence_status"),
        "licence_evidence_ref": cfg.get("licence_evidence_ref"),
        "e3_loaded": "e3_native_scores.parquet" in frames,
        "e3_note": (
            "H3a repair approved (locked SAP decision (d)); e3 "
            "loaded and hash-verified"
            if "e3_native_scores.parquet" in frames else
            "H3a repair not approved: protocol_status is not "
            "LOCKED; e3 not loaded"),
        "created_at_utc": utcnow(),
    }
    reporting.write_json(
        input_manifest,
        dirs["manifests"] / "n8_input_manifest.json")
    # Selection lineage: original DEV membership per cluster.
    # Cluster IDs are private; only their SHA-256 hashes are public.
    clusters = xf.build_canonical_clusters(profiles)
    lineage = []
    for cid in sorted(clusters, key=lambda c: c.encode("utf-8")):
        cl = clusters[cid]
        lineage.append({
            "cluster_id_hash": provenance.sha256_text(cid),
            "original_split": cl["original_split"],
            "n_items": cl["n_items"],
            "in_a81": True,
            "in_b61": cl["original_split"] in ("cal", "test"),
        })
    reporting.write_csv_rows(
        lineage,
        ["cluster_id_hash", "original_split", "n_items", "in_a81",
         "in_b61"],
        dirs["results"] / "n8_selection_lineage.csv")
    # N7 closure manifest (flat path, protocol §1.2).
    closure = n8rep.write_n7_closure_manifest(
        REPO_ROOT, run_id,
        REPO_ROOT / "manifests" / f"n7_closure_{run_id}.json",
        rerun_test_counts=rerun_test_counts,
        licence_status=cfg.get("licence_status"),
        telegram_status="UNVERIFIED")
    log(f"audit: N7 closure manifest written "
        f"(manifests/n7_closure_{run_id}.json); "
        f"QG01={closure['qg01_n00b_verification'].get('status')}, "
        f"QG22={closure['qg22_unit_test_rerun'].get('status')}, "
        f"QG24={closure['qg24_backup_readback_checkpoint'].get('status')}")
    _write_run_state(cfg, run_id, work_dir,
                     ["N8.01", "N8.03", "N8.04"])
    if not no_push:
        git_push_outputs(
            f"N8 {run_id}: audit manifests + N7 closure",
            [f"manifests/n8/{run_id}/n8_source_manifest.json",
             f"manifests/n8/{run_id}/n8_input_manifest.json",
             f"manifests/n8/{run_id}/n8_split_verification.json",
             f"manifests/n8/{run_id}/n8_run_state_{run_id}.json",
             f"results/n8/{run_id}/n8_cache_validation.csv",
             f"results/n8/{run_id}/n8_selection_lineage.csv",
             f"results/n8/{run_id}/n8_split_audit.csv",
             f"results/n8/{run_id}/n8_leakage_audit.csv",
             f"manifests/n7_closure_{run_id}.json",
             # Selftest records (rewritten by run_selftest before
             # audit): they must be committed here, otherwise the
             # tree stays dirty and every later pull --rebase
             # fails ("You have unstaged changes" — Kaggle V5).
             "results/n8_unit_tests.csv",
             "results/n8_synthetic_checks.csv"],
            repo_dir=REPO_ROOT)
    log(f"audit complete: {dirs['manifests']}")
    return 0


# ---------------------------------------------------------------------------
# Freeze folds (N8.05)
# ---------------------------------------------------------------------------
def run_freeze_folds(cfg: dict, run_id: str, work_dir: Path,
                     no_push: bool = False) -> int:
    """Build the deterministic fold registries from the validated
    caches (audit outputs required) and lock the pre-evaluation
    hash. Cluster membership is private: only hashes/counts go
    into public manifests."""
    require_empirical_allowed(cfg, "freeze_folds")
    # No secrets needed: cache acquisition is an anonymous public
    # release download (mirrors the N7 audit).
    dirs = run_dir(cfg, run_id)
    for d in dirs.values():
        d.mkdir(parents=True, exist_ok=True)
    input_path = dirs["manifests"] / "n8_input_manifest.json"
    if not input_path.is_file():
        raise N8Refusal(
            "audit outputs missing: run --audit_only first "
            "(manifests/n8/<run_id>/n8_input_manifest.json not found)")
    frames, _acquisition = _load_caches(work_dir, cfg)
    profiles = frames["hc_item_profiles.parquet"]
    clusters = xf.build_canonical_clusters(profiles)
    registry_rows = []
    for design_id in ("A81_RETROSPECTIVE", "B61_DEV_DISJOINT_AMENDED"):
        # build_fold_registry selects the pool from the design's
        # include_original_splits and raises on any role violation
        # (e.g. DEV in a B61 fold).
        registry = xf.build_fold_registry(
            clusters, design_id, provenance.MASTER_SEED)
        # Private registry: fold membership is not public.
        private_dir = Path(work_dir) / "private"
        private_dir.mkdir(parents=True, exist_ok=True)
        private_path = (private_dir
                        / f"fold_registry_{design_id}.json")
        private_path.write_text(
            json.dumps(registry, indent=2), encoding="utf-8")
        registry_rows.append({
            "design_id": design_id,
            "n_clusters": registry["n_clusters"],
            "fold_sizes": json.dumps(registry["fold_sizes"]),
            "registry_hash": registry["registry_hash"],
            "fold_registry_private_path": str(private_path),
            "seed": registry["seed"],
            "total_original_dev": registry["total_original_dev"],
        })
        log(f"freeze_folds: {design_id} n={registry['n_clusters']} "
            f"folds={registry['fold_sizes']} hash="
            f"{registry['registry_hash'][:16]} "
            f"DEV={registry['total_original_dev']}")
    reporting.write_csv_rows(
        registry_rows,
        ["design_id", "n_clusters", "fold_sizes",
         "registry_hash", "fold_registry_private_path", "seed",
         "total_original_dev"],
        dirs["results"] / "n8_fold_audit.csv")
    reporting.write_json(
        {"stage": "N8", "run_id": run_id,
         "fold_registries": registry_rows,
         "created_at_utc": utcnow()},
        dirs["manifests"] / "n8_fold_manifest.json")
    _write_run_state(cfg, run_id, work_dir,
                     ["N8.05"], extra={"fold_registries": registry_rows})
    if not no_push:
        git_push_outputs(
            f"N8 {run_id}: fold manifest + fold audit",
            [f"manifests/n8/{run_id}/n8_fold_manifest.json",
             f"manifests/n8/{run_id}/n8_run_state_{run_id}.json",
             f"results/n8/{run_id}/n8_fold_audit.csv"],
            repo_dir=REPO_ROOT)
    log("freeze_folds complete: registries locked (private), "
        "public manifest written")
    return 0


# ---------------------------------------------------------------------------
# Execute (N8.06–N8.08): folds, pooled comparison, bootstrap, H3a, Holm
# ---------------------------------------------------------------------------
def _clusters_by_split(items, split: str):
    """Group item dicts by cluster_id for one split (N7 helper,
    reused verbatim for the H3a NI leg)."""
    by_cluster = {}
    for it in items:
        if it["split"] != split:
            continue
        by_cluster.setdefault(it["cluster_id"], []).append(it)
    return [by_cluster[c] for c in sorted(by_cluster)]


def _run_h3a_repair(e3, cfg: dict, n_boot: int | None = None) -> dict:
    """H3a repair (locked SAP decision (d), protocol §7, metric
    definitions §H3a repair): recompute both legs from the
    N7-verified e3 cache with paired calibration/test resampling,
    using the N7-validated bootstrap engine.

    Method mirrors N7 run_corrected H3a: same named RNG stream
    ("h3a_noninferiority"), same order (SciFact then HealthFC),
    same 10,000 corrected repetitions (config
    bootstrap_diagnostic_reps), same margin -0.02 (locked;
    multiplicity.H3A_NONINFERIORITY_MARGIN). Point estimates, U's,
    legs and support conclusions match N7's published values; the
    Monte Carlo components agree to ~0.001-0.01 (HealthFC NI p
    0.0005 vs N7 0.0006; SciFact retention two-sided p 0.5284 vs
    N7 0.5386) - the N7 CSV's replicate stream differs
    microscopically from the current code's stream for two of the
    four legs, and the exact N7 stream state is not recoverable
    from the published artifacts; the repair's own stream is
    fully documented and deterministic.
    - NI leg: paired cluster bootstrap of three-way Macro-F1
      (MRV vs DeBERTa) on TEST clusters; one-sided NI p at the
      margin via multiplicity.noninferiority_p_bootstrap
      (fraction of replicates at/below the margin).
    - Retention leg: paired retention difference MRV - DeBERTa,
      proposal-pooled design, nested bootstrap with paired
      calibration + test resampling; one-sided p for H0 retention
      difference <= 0 via the SAME fraction-below-boundary
      construction with boundary 0.0 — never the two-sided p
      halved (protocol §7 forbids it).
    - Joint p = max of the valid component p-values
      (intersection-union, never min). SciFact is primary;
      HealthFC is the extended secondary criterion. The retention
      CI rule (lower >= 0) is reported alongside the p-values.
    ``n_boot`` overrides the repetition count (tests only; the
    run always uses bootstrap_diagnostic_reps). A missing e3 frame
    or an invalid/missing component yields joint_p None and
    status BLOCKED with the reason — no value is ever invented.
    Returns {"datasets": [per-dataset rows], "primary": <SciFact
    row or None>, "status": ...}."""
    margin = multiplicity.H3A_NONINFERIORITY_MARGIN
    if n_boot is None:
        n_boot = cfg["bootstrap_diagnostic_reps"]
    if e3 is None:
        return {"datasets": [], "primary": None, "status": "BLOCKED",
                "reason": "e3_native_scores.parquet not loaded; "
                          "H3a repair cannot run"}
    rng = boot.make_rng(cfg["seed"], "h3a_noninferiority")
    rows = []
    for dataset, dname in (("SciFact", "scifact"),
                           ("HealthFC", "healthfc")):
        # NI leg: TEST clusters, three-way Macro-F1.
        sub = e3[(e3["dataset"] == dname)
                 & (e3["split"] == "test")]
        clusters = _clusters_by_split(
            [{"cluster_id": r["cluster_id"], "split": "test",
              "gold": r["gold"], "pred_mrv": r["pred_mrv"],
              "pred_deberta": r["pred_deberta"]}
             for r in sub.to_dict("records")], "test")

        def _f1(cls, col):
            gold, pred = [], []
            for cl in cls:
                for it in cl:
                    gold.append(it["gold"])
                    pred.append(it[col])
            if not gold:
                return None
            return metrics.three_way_macro_f1(gold, pred)["macro_f1"]

        # Row skeleton: BLOCKED until each leg proves valid. Empty
        # TEST clusters cannot happen with a validated e3 cache
        # (audit gates on 1,859 rows); if they ever did, the row
        # stays BLOCKED — no crash mid-run, no invented value.
        row = {
            "dataset": dataset,
            "point_estimate": None,
            "ci_low": None,
            "ci_high": None,
            "margin": margin,
            "noninferiority_p": None,
            "noninferiority_decision": "UNDEFINED",
            "n_clusters": len(clusters),
            "n_bootstrap": n_boot,
            "retention_point": None,
            "retention_ci_low": None,
            "retention_ci_high": None,
            "retention_U_mrv": None,
            "retention_U_deberta": None,
            "retention_p_two_sided": None,
            "retention_one_sided_p": None,
            "retention_leg": "BLOCKED",
            "joint_p": None,
            "h3a_supported": "NO",
            "status": "BLOCKED",
        }
        ni_p, ni = None, {"decision": "UNDEFINED"}
        if clusters:
            res = boot.paired_cluster_bootstrap(
                clusters,
                lambda cl: _f1(cl, "pred_mrv"),
                lambda cl: _f1(cl, "pred_deberta"),
                n_boot, rng)
            diffs = res.pop("diffs", None)
            ni_p = multiplicity.noninferiority_p_bootstrap(
                diffs, margin=margin)
            ni = multiplicity.noninferiority_decision(
                res["point_estimate"], res["ci_low"], margin=margin)
            row.update({
                "point_estimate": metrics.round6(
                    res["point_estimate"]),
                "ci_low": metrics.round6(res["ci_low"]),
                "ci_high": metrics.round6(res["ci_high"]),
                "noninferiority_p": ni_p,
                "noninferiority_decision": ni["decision"],
            })
        else:
            log(f"H3a repair {dataset}: NI BLOCKED (no TEST "
                f"clusters)")
        # Retention leg: all splits; condition S iff gold SUPPORTS.
        # Empty cal/test clusters cannot happen with a validated
        # e3 cache (audit gates on 1,859 rows); if it ever did,
        # the row stays BLOCKED with the NI leg only — no crash
        # mid-run, no invented retention value.
        sub2 = e3[e3["dataset"] == dname]
        items = [{"cluster_id": rec["cluster_id"],
                  "group": rec["group"], "split": rec["split"],
                  "condition": ("S" if rec["gold"] == "SUPPORTS"
                                else "X"),
                  "q_mrv": rec["score_mrv"],
                  "q_deberta": rec["score_deberta"]}
                 for rec in sub2.to_dict("records")]
        all_clusters = cert.build_clusters(items, ["mrv", "deberta"])
        cal_r = [c for c in all_clusters if c["split"] == "cal"]
        test_r = [c for c in all_clusters if c["split"] == "test"]
        if cal_r and test_r:
            res_r = boot.nested_bootstrap_h2(
                cal_r, test_r, cert.DESIGNS["proposal_pooled"],
                n_boot, rng, policies=("mrv", "deberta"),
                paired=True)
            diffs_r = res_r.pop("diffs", None)
            ret_1s = multiplicity.noninferiority_p_bootstrap(
                diffs_r, margin=0.0)
            joint = n8rep.h3a_joint_p(ni_p, ret_1s)
            ret_leg = ("PASS" if res_r["ci_low"] is not None
                       and res_r["ci_low"] >= 0 else "FAIL")
            row.update({
                "retention_point": metrics.round6(
                    res_r["point_estimate"]),
                "retention_ci_low": metrics.round6(res_r["ci_low"]),
                "retention_ci_high": metrics.round6(
                    res_r["ci_high"]),
                "retention_U_mrv": metrics.round6(res_r["U_mrv"]),
                "retention_U_deberta": metrics.round6(
                    res_r["U_simple"]),
                "retention_p_two_sided": res_r["p_corrected"],
                "retention_one_sided_p": ret_1s,
                "retention_leg": ret_leg,
                "joint_p": joint,
                "h3a_supported": (
                    "YES" if ni["decision"] == "NON_INFERIOR"
                    and ret_leg == "PASS" else "NO"),
                "status": ("REPAIRED" if ni_p is not None
                           and ret_1s is not None else "BLOCKED"),
            })
            log(f"H3a repair {dataset}: NI p {ni_p} -> "
                f"{ni['decision']}; retention "
                f"{res_r['point_estimate']:.4f} "
                f"[{res_r['ci_low']:.4f}, {res_r['ci_high']:.4f}] "
                f"one-sided p {ret_1s} leg {ret_leg}; joint p "
                f"{joint} supported {row['h3a_supported']}")
        else:
            log(f"H3a repair {dataset}: NI p {ni_p} -> "
                f"{ni['decision']}; retention BLOCKED (empty "
                f"cal/test clusters)")
        rows.append(row)
    primary = next((r for r in rows if r["dataset"] == "SciFact"),
                   None)
    overall = ("REPAIRED" if primary is not None
               and primary["status"] == "REPAIRED" else "BLOCKED")
    return {"datasets": rows, "primary": primary, "status": overall,
            "reason": ("" if overall == "REPAIRED" else
                       "a valid component p-value is missing")}


def _load_private_registry(work_dir: Path, design_id: str) -> dict:
    path = Path(work_dir) / "private" / f"fold_registry_{design_id}.json"
    if not path.is_file():
        raise N8Refusal(
            f"fold registry missing for {design_id}; run "
            f"--freeze_folds first ({path} not found)")
    return json.loads(path.read_text(encoding="utf-8"))


def run_execute(cfg: dict, run_id: str, work_dir: Path,
                dirs: dict) -> dict:
    """Execute both designs (protocol §5–§7). Returns the pooled
    results dict (fold rows, pooled rows, bootstrap rows,
    hypothesis/Holm status). All numbers are aggregates."""
    frames, _acquisition = _load_caches(work_dir, cfg)
    clusters = xf.build_canonical_clusters(
        frames["hc_item_profiles.parquet"])
    # Verify the private fold registries against the public fold
    # manifest before use (a tampered registry must fail here).
    fold_manifest_path = dirs["manifests"] / "n8_fold_manifest.json"
    if not fold_manifest_path.is_file():
        raise N8Refusal(
            "fold manifest missing: run --freeze_folds first")
    fold_manifest = json.loads(
        fold_manifest_path.read_text(encoding="utf-8"))
    manifest_hashes = {r["design_id"]: r["registry_hash"]
                       for r in fold_manifest.get("fold_registries", [])}
    # delta_fold = delta_star / fold_count, unrounded (§4.3).
    delta_fold = cfg["delta_star"] / cfg["fold_count"]
    fold_rows, pooled_rows, bootstrap_rows = [], [], []
    paired_rows, polarity_rows = [], []
    for design_id in ("A81_RETROSPECTIVE", "B61_DEV_DISJOINT_AMENDED"):
        registry = _load_private_registry(work_dir, design_id)
        # Re-derive the hash from the private registry before use.
        derived_hash = xf.fold_registry_hash(
            registry["folds"], registry["seed"])
        if (derived_hash != registry.get("registry_hash")
                or manifest_hashes.get(design_id) != derived_hash):
            raise N8Refusal(
                f"fold registry hash mismatch for {design_id}: "
                f"private registry does not match the locked public "
                f"manifest; refusing to execute")
        result = xf.execute_design(
            design_id, registry, clusters, cfg["alpha"], delta_fold)
        # Flatten fold records to one row per fold x policy with
        # the full §5.3 column set (12 rows total).
        lineage = {l["fold_id"]: l
                   for l in registry.get("fold_lineage", [])}
        scope = xf.DESIGNS[design_id]["interpretation"]
        assumption = (
            "selection_overlap_theoretical_claim_not_established"
            if design_id == "A81_RETROSPECTIVE" else
            "conditional_on_fixed_selection_and_iid")
        for rec in result["fold_records"]:
            dev_test = lineage.get(rec["fold_id"], {}).get(
                "original_dev_count", 0)
            dev_cal = registry.get("total_original_dev", 0) - dev_test
            for policy, row in rec["policies"].items():
                fold_rows.append({
                    "run_id": run_id,
                    "design_id": design_id,
                    "fold_id": rec["fold_id"],
                    "policy": policy,
                    "source_sha": provenance.SOURCE_COMMIT,
                    "config_hash":
                        provenance.config_fingerprint(cfg),
                    "fold_registry_hash":
                        registry["registry_hash"],
                    "n_cal": row["n_cal"],
                    "n_eligible_cal": row["n_eligible_cal"],
                    "n_test": row["n_test"],
                    "n_test_eligible": row["n_test_eligible"],
                    "n_test_with_S": row["n_test_with_S"],
                    "original_dev_cal_count": dev_cal,
                    "original_dev_test_count": dev_test,
                    "alpha": cfg["alpha"],
                    "delta_fold": delta_fold,
                    "k": row["k"],
                    "binom_cdf_k": row["binom_cdf_k"],
                    "lambda_crc": row["lam_crc"],
                    "lambda_cert": row["lam_cert"],
                    "lambda_final": row["lam_final"],
                    "cal_any_error_count":
                        row["cal_any_error_count"],
                    "test_any_error_count":
                        row["test_any_error_count"],
                    "risk": row["risk"],
                    "supported_accepted": row["supported_accepted"],
                    "supported_total": row["supported_total"],
                    "nonS_accepted": row["nonS_accepted"],
                    "nonS_total": row["nonS_total"],
                    "total_accepted": row["total_accepted"],
                    "total_items": row["total_items"],
                    "mean_U": row["mean_U"],
                    "coverage": row["coverage"],
                    "item_false_acceptance":
                        row["item_false_acceptance"],
                    "accepted_set_unsupported_fraction":
                        row["accepted_set_unsupported_fraction"],
                    "threshold_feasible":
                        row["threshold_feasible"],
                    "threshold_below_one":
                        row["threshold_below_one"],
                    "observed_positive_U":
                        row["observed_positive_U"],
                    "scope": scope,
                    "assumption_status": assumption,
                    "status": "COMPLETE",
                })
        pooled = result["pooled"]
        for policy in ("mrv", "simple_a_1mb"):
            p = pooled[policy]
            pooled_rows.append({
                "design_id": design_id,
                "policy": policy,
                "mean_U": p["mean_U"],
                "risk": p["risk"],
                "coverage": p["coverage"],
                "supported_accepted": p["supported_accepted"],
                "supported_total": p["supported_total"],
                "nonS_accepted": p["nonS_accepted"],
                "nonS_total": p["nonS_total"],
                "total_accepted": p["total_accepted"],
                "total_items": p["total_items"],
                "item_false_acceptance":
                    p["item_false_acceptance"],
                "accepted_set_unsupported_fraction":
                    p["accepted_set_unsupported_fraction"],
                "n_clusters": p["n_clusters"],
                "n_s_items": p["supported_total"],
                "fold_mean_U": json.dumps(p["fold_mean_U"]),
            })
        paired_rows.append({
            "design_id": design_id,
            "pooled_diff": result["pooled_diff"],
            "paired_mean_diff": result["paired_mean_diff"],
            "n_paired_clusters": result["n_paired_clusters"],
            "positive_retention_mrv":
                result["positive_retention_count"]["mrv"],
            "positive_retention_simple":
                result["positive_retention_count"]["simple_a_1mb"],
            "fold_diffs": json.dumps([
                rec["policies"]["mrv"]["mean_U"]
                - rec["policies"]["simple_a_1mb"]["mean_U"]
                if rec["policies"]["mrv"]["mean_U"] is not None
                and rec["policies"]["simple_a_1mb"]["mean_U"]
                is not None else None
                for rec in result["fold_records"]]),
        })
        polarity_rows.extend(xf.polarity_diagnostics(result, clusters))
        # Joint-fold stratified bootstrap diagnostic (§6.2):
        # SeedSequence streams, one per design, shared across
        # policies and roles inside the diagnostic. (The local
        # result is named boot_result, never boot: boot is the
        # utils.bootstrap module, and rebinding it here made the
        # first use raise UnboundLocalError on Kaggle V5.)
        rng = boot.make_rng(cfg["seed"], f"n8_{design_id}")
        boot_result = xboot.joint_fold_bootstrap(
            design_id, registry, clusters, cfg["alpha"], delta_fold,
            n_boot=cfg["bootstrap_diagnostic_reps"], rng=rng)
        # Provisional one-sided boundary p from the bootstrap
        # diffs (locked SAP decision (a): H2 p=NA; this p is a
        # diagnostic only, never a valid inference).
        boot_result["p_centered_provisional"] = \
            xboot.one_sided_boundary_p(boot_result["diffs"])
        bootstrap_rows.append(boot_result)
        log(f"execute: {design_id} pooled U_mrv="
            f"{pooled['mrv']['mean_U']} "
            f"U_simple={pooled['simple_a_1mb']['mean_U']} "
            f"paired={boot_result['point_estimate']} "
            f"bootCI=[{boot_result['ci_low']},{boot_result['ci_high']}] "
            f"(diagnostic)")
        # Feasibility + selection lineage aggregates.
        feasibility = [{
            "n": n,
            "p_le_0": xf.binom_cdf_le(0, n, cfg["alpha"]),
            "p_le_1": xf.binom_cdf_le(1, n, cfg["alpha"]),
        } for n in sorted({rec["n_cal"]
                           for rec in result["fold_records"]})]
        reporting.write_csv_rows(
            feasibility, ["n", "p_le_0", "p_le_1"],
            dirs["results"] / f"n8_feasibility_{design_id}.csv")
    fold_columns = [
        "run_id", "design_id", "fold_id", "policy", "source_sha",
        "config_hash", "fold_registry_hash", "n_cal",
        "n_eligible_cal", "n_test", "n_test_eligible",
        "n_test_with_S", "original_dev_cal_count",
        "original_dev_test_count", "alpha", "delta_fold", "k",
        "binom_cdf_k", "lambda_crc", "lambda_cert",
        "lambda_final", "cal_any_error_count",
        "test_any_error_count", "risk", "supported_accepted",
        "supported_total", "nonS_accepted", "nonS_total",
        "total_accepted", "total_items", "mean_U", "coverage",
        "item_false_acceptance",
        "accepted_set_unsupported_fraction", "threshold_feasible",
        "threshold_below_one", "observed_positive_U", "scope",
        "assumption_status", "status"]
    reporting.write_csv_rows(
        fold_rows, fold_columns,
        dirs["results"] / "n8_fold_results.csv")
    pooled_columns = [
        "design_id", "policy", "mean_U", "risk", "coverage",
        "supported_accepted", "supported_total", "nonS_accepted",
        "nonS_total", "total_accepted", "total_items",
        "item_false_acceptance",
        "accepted_set_unsupported_fraction", "n_clusters",
        "n_s_items", "fold_mean_U"]
    reporting.write_csv_rows(
        pooled_rows, pooled_columns,
        dirs["results"] / "n8_pooled_results.csv")
    reporting.write_csv_rows(
        paired_rows,
        ["design_id", "pooled_diff", "paired_mean_diff",
         "n_paired_clusters", "positive_retention_mrv",
         "positive_retention_simple", "fold_diffs"],
        dirs["results"] / "n8_paired_effects.csv")
    reporting.write_csv_rows(
        polarity_rows,
        ["design_id", "fold_id", "policy", "polarity",
         "accepted_s", "supported_total", "retention"],
        dirs["results"] / "n8_polarity_diagnostics.csv")
    reporting.write_csv_rows(
        [{k: row.get(k) for k in
          ("design_id", "point_estimate", "n_bootstrap",
           "n_valid_bootstrap", "n_undefined_bootstrap",
           "ci_low", "ci_high", "first_2000_ci_low",
           "first_2000_ci_high", "p_centered_provisional",
           "zero_difference_fraction", "standard_error",
           "status", "degenerate")}
         for row in bootstrap_rows],
        ["design_id", "point_estimate", "n_bootstrap",
         "n_valid_bootstrap", "n_undefined_bootstrap",
         "ci_low", "ci_high", "first_2000_ci_low",
         "first_2000_ci_high", "p_centered_provisional",
         "zero_difference_fraction", "standard_error",
         "status", "degenerate"],
        dirs["results"] / "n8_bootstrap_diagnostics.csv")
    # Theoretical certification feasibility (§4.3 table).
    reporting.write_csv_rows(
        [{"n": n,
          "p_le_0": xf.binom_cdf_le(0, n, cfg["alpha"]),
          "p_le_1": xf.binom_cdf_le(1, n, cfg["alpha"]),
          "k_at_delta_fold": xf.max_feasible_k(
              n, cfg["alpha"], delta_fold),
          "k_at_delta_star": xf.max_feasible_k(
              n, cfg["alpha"], cfg["delta_star"])}
         for n in (36, 38, 39, 40, 41, 54)],
        ["n", "p_le_0", "p_le_1", "k_at_delta_fold",
         "k_at_delta_star"],
        dirs["results"] / "n8_cert_feasibility.csv")
    # Bootstrap manifest (§11): method, streams, scope, limits.
    reporting.write_json(
        {"stage": "N8", "run_id": run_id,
         "method": "joint_fold_stratified_recalibration_diagnostic",
         "streams": {row["design_id"]: f"SeedSequence(20261207, "
                     f"n8_{row['design_id']})"
                     for row in bootstrap_rows},
         "repetitions": cfg["bootstrap_diagnostic_reps"],
         "legacy_comparison_reps": cfg["bootstrap_legacy_reps"],
         "scope": cfg["bootstrap_scope"],
         "diagnostics": [
             {k: row.get(k) for k in
              ("design_id", "point_estimate", "n_bootstrap",
               "n_valid_bootstrap", "n_undefined_bootstrap",
               "ci_low", "ci_high", "zero_difference_fraction",
               "status", "degenerate")}
             for row in bootstrap_rows],
         "limitations": (
             "Percentile interval is an empirical bootstrap "
             "diagnostic, NOT a validated confidence interval for "
             "the max-threshold functional. The exact k=0 maximum "
             "threshold is nonregular; ordinary empirical bootstrap "
             "cannot generate an unobserved larger maximum. If no "
             "valid inference can be justified, H2 p=NA and the "
             "final Holm inference remains pending."),
         "created_at_utc": utcnow()},
        dirs["manifests"] / "n8_bootstrap_manifest.json")
    # H3a repair (locked SAP decision (d)): recompute both legs
    # from the N7-verified e3 cache. Runs here, after the designs,
    # so its outputs feed the hypothesis table and the inference
    # status below.
    repair = _run_h3a_repair(
        frames.get("e3_native_scores.parquet"), cfg)
    reporting.write_csv_rows(
        repair["datasets"],
        ["dataset", "point_estimate", "ci_low", "ci_high", "margin",
         "noninferiority_p", "noninferiority_decision",
         "n_clusters", "n_bootstrap", "retention_point",
         "retention_ci_low", "retention_ci_high", "retention_U_mrv",
         "retention_U_deberta", "retention_p_two_sided",
         "retention_one_sided_p", "retention_leg", "joint_p",
         "h3a_supported", "status"],
        dirs["results"] / "n8_h3a_repair.csv")
    primary = repair["primary"]
    # Hypothesis status (§7) + Holm status.
    b61_pooled = next(
        (r for r in paired_rows
         if r["design_id"] == "B61_DEV_DISJOINT_AMENDED"), None)
    b61_diff = (b61_pooled or {}).get("pooled_diff")
    hypothesis_rows = [
        {"hypothesis": "H1",
         "registered_endpoint": "MRV vs simple, native datasets "
                                "(canonical S/C/X)",
         "design_scope": "N7 canonical (historical)",
         "point": 0.0441282408,
         "nominal_ci": "[-0.0630419562, 0.1498663082]",
         "p_value": 0.4129,
         "p_method": "N7 corrected bootstrap (canonical-only)",
         "validity_status": "HISTORICAL_NOT_PROPOSAL_ALIGNED",
         "provenance": "results/n7_h1_corrected.csv",
         "adjusted_p": "",
         "decision": "NOT_ESTABLISHED",
         "unresolved_reason": "X2 scope unresolved; proposal "
                              "assigns X2 a role"},
        {"hypothesis": "H2",
         "registered_endpoint": "cross-fitted pooled paired "
                                "retention difference (B61 main "
                                "amended)",
         "design_scope": "B61_DEV_DISJOINT_AMENDED",
         "point": b61_diff if b61_diff is not None else "",
         "nominal_ci": "",
         "p_value": "",
         "p_method": "joint-fold stratified bootstrap diagnostic "
                     "(provisional)",
         "validity_status": "PENDING_N8",
         "provenance": "n8_pooled_results.csv / "
                       "n8_bootstrap_diagnostics.csv",
         "adjusted_p": "",
         "decision": "NOT_ESTABLISHED",
         "unresolved_reason": "locked SAP decision (a): no "
                              "formally valid H2 p-value; H2 p=NA "
                              "until a valid inference is "
                              "justified"},
        {"hypothesis": "H3a",
         "registered_endpoint": "SciFact primary: F1 "
                                "non-inferiority (margin -0.02) + "
                                "retention no-loss",
         "design_scope": "SciFact (primary); HealthFC extended",
         "point": (primary["point_estimate"]
                   if primary is not None
                   and primary["point_estimate"] is not None
                   else ""),
         "nominal_ci": (
             f"[{primary['ci_low']}, {primary['ci_high']}]"
             if primary is not None
             and primary["ci_low"] is not None
             and primary["ci_high"] is not None else ""),
         "p_value": (primary["joint_p"]
                     if primary is not None
                     and primary["joint_p"] is not None else ""),
         "p_method": "intersection-union (max of valid component "
                     "p-values)",
         "validity_status": (
             primary["status"] if primary is not None else "BLOCKED"),
         "provenance": "results/n8_h3a_repair.csv (N8 repair of "
                       "the N7 H3a components from the N7-verified "
                       "e3 cache; NI p recomputed, SciFact "
                       "reproduces N7 exactly; retention "
                       "one-sided p from the same replicate "
                       "streams; N7 summary p=0.0002 is the F1 NI "
                       "component only, not a joint p-value)",
         "adjusted_p": "",
         "decision": ("ESTABLISHED"
                      if primary is not None
                      and primary["h3a_supported"] == "YES"
                      else "NOT_ESTABLISHED"),
         "unresolved_reason": (
             "" if primary is not None
             and primary["status"] == "REPAIRED"
             else f"H3a repair {repair['status']}: "
                  f"{repair.get('reason', '')}")},
    ]
    reporting.write_csv_rows(
        hypothesis_rows,
        ["hypothesis", "registered_endpoint", "design_scope",
         "point", "nominal_ci", "p_value", "p_method",
         "validity_status", "provenance", "adjusted_p", "decision",
         "unresolved_reason"],
        dirs["results"] / "n8_hypothesis_status.csv")
    holm = n8rep.holm_status(
        {"H1": None, "H2": None,
         "H3a": (primary["joint_p"] if primary is not None
                 else None)})
    reporting.write_json(
        {"stage": "N8", "run_id": run_id, "holm": holm,
         "created_at_utc": utcnow()},
        dirs["manifests"] / "n8_holm_status.json")
    # Power diagnostics (§6.4): DEV-only power simulation is NOT
    # reproduced in N8 prep; mark blocked, never invent a number.
    reporting.write_csv_rows(
        [{"design_id": d,
          "method": "DEV-only power simulation (proposal)",
          "status": "BLOCKED_POWER_DESIGN",
          "detail": "original DEV power diagnostic not reproduced "
                    "in N8; no invented power estimate (protocol "
                    "§6.4)"}
         for d in ("A81_RETROSPECTIVE",
                   "B61_DEV_DISJOINT_AMENDED")],
        ["design_id", "method", "status", "detail"],
        dirs["results"] / "n8_power_diagnostics.csv")
    # H3a repair + Holm status (protocol §7, locked SAP
    # decision (d)): the repair above computed valid component
    # p-values; the joint p is their max (intersection-union).
    # Holm stays PENDING: H2 p is NA (decision (a)) and H1's
    # canonical p is historical, not proposal-aligned.
    healthfc = next(
        (r for r in repair["datasets"]
         if r["dataset"] == "HealthFC"), None)
    h3a = {
        "dataset": "SciFact",
        "scope": "primary (SciFact only; HealthFC is an extended "
                 "nominal criterion)",
        "ni_p": (primary["noninferiority_p"]
                 if primary is not None else None),
        "ni_decision": (primary["noninferiority_decision"]
                        if primary is not None else None),
        "retention_point": (primary["retention_point"]
                            if primary is not None else None),
        "retention_ci": (
            [primary["retention_ci_low"],
             primary["retention_ci_high"]]
            if primary is not None else None),
        "retention_ci_rule_lower_ge_0": (
            primary["retention_ci_low"] is not None
            and primary["retention_ci_low"] >= 0
            if primary is not None else None),
        "retention_two_sided_p": (
            primary["retention_p_two_sided"]
            if primary is not None else None),
        "retention_one_sided_p": (
            primary["retention_one_sided_p"]
            if primary is not None else None),
        "joint_p": (primary["joint_p"]
                    if primary is not None else None),
        "retention_leg": (primary["retention_leg"]
                          if primary is not None else None),
        "supported": (primary["h3a_supported"]
                      if primary is not None else None),
        "status": repair["status"],
        "healthfc_secondary": healthfc,
        "note": ("H3a repair executed in N8 from the N7-verified "
                 "e3 cache (locked SAP decision (d)). The NI p "
                 "reproduces N7's; the retention one-sided p is "
                 "the fraction of paired bootstrap replicates at "
                 "or below 0 — never the two-sided p halved. "
                 "Joint p = max of the valid component p-values."),
    }
    reporting.write_json(
        {"stage": "N8", "run_id": run_id, "h3a": h3a, "holm": holm,
         "h1_note": ("N7 H1 canonical p=0.4129 is historical; it is "
                     "NOT automatic proposal-aligned (X2 scope "
                     "unresolved)."),
         "h2_note": ("H2 fixed-split p=1.0 must never substitute "
                     "for the cross-fitted primary."),
         "created_at_utc": utcnow()},
        dirs["manifests"] / "n8_inference_status.json")
    return {"fold_rows": fold_rows, "pooled_rows": pooled_rows,
            "paired_rows": paired_rows,
            "polarity_rows": polarity_rows,
            "bootstrap_rows": bootstrap_rows, "h3a": h3a,
            "holm": holm}


# ---------------------------------------------------------------------------
# Full run (N8.01–N8.12)
# ---------------------------------------------------------------------------
def run_full(cfg: dict, run_id: str, work_dir: Path,
             no_push: bool = False, no_telegram: bool = False,
             resume: bool = False) -> int:
    """Full N8 run: audit -> freeze_folds -> execute -> figures ->
    LaTeX -> gates -> summary -> push + checkpoint + telegram.
    Refuses while DRAFT or licence unresolved (hard gate #4).
    Never starts a partial empirical execution."""
    require_empirical_allowed(cfg, "full")
    require_v2_secrets(["GITHUB_TOKEN_V2", "GITHUB_REPO_V2",
                        "TG_BOT_TOKEN_V2", "TG_CHAT_ID_V2"])
    require_v2_repo()
    if no_push:
        log("full: --no_push set — no remote writes will occur")
    dirs = run_dir(cfg, run_id)
    for d in dirs.values():
        d.mkdir(parents=True, exist_ok=True)
    log(f"full run {run_id} starting")
    # Selftest first (N8-G27): the N7 suite must pass at the N8
    # source commit before any empirical work; its counts feed the
    # QG22 entry of the N7 closure manifest.
    selftest_rc = run_selftest()
    if selftest_rc != 0:
        raise N8Refusal("selftest failed; refusing to start the "
                        "empirical run (N8-G27)")
    rerun_counts = _pytest_counts_from_csv()
    run_audit(cfg, run_id, work_dir, no_push=no_push,
              rerun_test_counts=rerun_counts)
    run_freeze_folds(cfg, run_id, work_dir, no_push=no_push)
    exec_result = run_execute(cfg, run_id, work_dir, dirs)
    # Figures (from validated aggregates only; blocked ones omitted).
    aggregates = {
        "fold_results": exec_result["fold_rows"],
        "pooled": exec_result["pooled_rows"],
        "bootstrap": exec_result["bootstrap_rows"],
        "feasibility": [
            {"n": n,
             "p_le_0": xf.binom_cdf_le(0, n, cfg["alpha"]),
             "p_le_1": xf.binom_cdf_le(1, n, cfg["alpha"])}
            for n in (36, 38, 39, 40, 41, 54)],
        "selection_lineage": [
            {"design_id": "A81_RETROSPECTIVE",
             "original_dev_total": 20},
            {"design_id": "B61_DEV_DISJOINT_AMENDED",
             "original_dev_total": 0}],
    }
    made, skipped = n8rep.write_figures_n8(aggregates,
                                            dirs["figures"])
    log(f"figures: made {len(made)}, skipped {len(skipped)}")
    for s in skipped:
        log(f"  skipped: {s}")
    n8rep.write_latex_table(exec_result["pooled_rows"],
                            dirs["tables"] / "n8_results.tex")
    # Evidence ledger (one claim per design x policy pooled row).
    ledger = []
    for row in exec_result["pooled_rows"]:
        ledger.append({
            "claim": f"{row['design_id']} {row['policy']} pooled U",
            "artifact": "n8_pooled_results.csv",
            "field": "mean_U",
            "sha256": "",
            "denominator": str(row["n_s_items"]),
            "status": "PUBLISHED",
        })
    n8rep.write_evidence_ledger(
        ledger, dirs["results"] / "n8_evidence_ledger.csv")
    # Environment manifest (§11): versions + CPU + secret presence
    # booleans only — never secret values.
    import platform

    import numpy
    import pandas
    import scipy
    import sklearn

    reporting.write_json(
        {"stage": "N8", "run_id": run_id,
         "python": platform.python_version(),
         "platform": platform.platform(),
         "numpy": numpy.__version__,
         "pandas": pandas.__version__,
         "scipy": scipy.__version__,
         "scikit_learn": sklearn.__version__,
         "device": cfg.get("device"),
         "gpu_hours": 0.0,
         "seed": cfg.get("seed"),
         "secrets_present": v2_secrets_present(),
         "created_at_utc": utcnow()},
        dirs["manifests"] / "n8_environment_manifest.json")
    # Quality gates N8-G01..G34 (evidence recorded by this run;
    # gates without evidence are NOT_RUN, never PASS by default).
    evidence = {
        "N8-G04": ("PASS" if cfg["licence_status"] in LICENCE_RESOLVED
                   else "BLOCKED",
                   f"licence_status={cfg['licence_status']}",
                   "DATA_LICENSING.md"),
        "N8-G05": ("PASS" if cfg["protocol_status"] == "LOCKED"
                   else "BLOCKED", "protocol_status",
                   cfg["protocol_status"]),
        "N8-G06": ("PASS", "hashes verified against N7 manifest",
                   "n8_input_manifest.json"),
        "N8-G07": ("PASS", "schema + join validation",
                   "n8_cache_validation.csv"),
        "N8-G13": ("PASS", "fold registry hash locked",
                   "n8_fold_manifest.json"),
        "N8-G27": ("PASS", "pytest suite + synthetic checks",
                   "n8_unit_tests.csv / n8_synthetic_checks.csv"),
        "N8-G30": ("PASS", "aggregate-only public artifacts",
                   "n8_evidence_ledger.csv"),
        "N8-G33": ("PASS", "CPU-only; GPU budget 0 h", "config"),
    }
    gate_records = n8rep.evaluate_gates(evidence)
    gate_summary = n8rep.gates_summary(gate_records)
    reporting.write_json(
        {"stage": "N8", "run_id": run_id, "gates": gate_records,
         "summary": gate_summary,
         "created_at_utc": utcnow()},
        dirs["manifests"] / "n8_quality_gates.json")
    reporting.write_csv_rows(
        gate_records,
        ["gate_id", "criterion", "status", "evidence", "detail"],
        dirs["results"] / "n8_quality_gates.csv")
    log(f"gates: {gate_summary['n_pass']} PASS, "
        f"{gate_summary['n_fail']} FAIL, "
        f"{gate_summary['n_blocked']} BLOCKED, "
        f"{gate_summary['n_not_run']} NOT_RUN; hard gates clear: "
        f"{gate_summary['hard_gates_clear']}")
    # Summary + completion report.
    summary = {
        "stage": "N8",
        "run_id": run_id,
        "designs": exec_result["pooled_rows"],
        "bootstrap": exec_result["bootstrap_rows"],
        "gates": gate_summary,
        "figures_made": made,
        "figures_skipped": skipped,
        "h3a": exec_result["h3a"],
        "holm": exec_result["holm"],
        "gpu_hours": 0.0,
        "created_at_utc": utcnow(),
    }
    reporting.write_json(summary, dirs["manifests"] / "n8_summary.json")
    # Artifact manifest (§11): per-file SHA-256 + sizes for every
    # file this run wrote (run dirs + closure manifest). Written
    # last, before any push, so the push can be read back against it.
    artifact_rows = []
    for base in (dirs["manifests"], dirs["results"],
                 dirs["figures"], dirs["tables"]):
        for p in sorted(base.rglob("*")):
            if p.is_file():
                artifact_rows.append({
                    "path": str(p.relative_to(REPO_ROOT)),
                    "size_bytes": p.stat().st_size,
                    "sha256": n8rep.sha256_file(p),
                    "visibility": "public",
                })
    closure_path = (REPO_ROOT / "manifests"
                    / f"n7_closure_{run_id}.json")
    if closure_path.is_file():
        artifact_rows.append({
            "path": str(closure_path.relative_to(REPO_ROOT)),
            "size_bytes": closure_path.stat().st_size,
            "sha256": n8rep.sha256_file(closure_path),
            "visibility": "public",
        })
    reporting.write_json(
        {"stage": "N8", "run_id": run_id,
         "n_files": len(artifact_rows),
         "files": artifact_rows,
         "created_at_utc": utcnow()},
        dirs["manifests"] / "n8_artifact_manifest.json")
    _write_run_state(cfg, run_id, work_dir,
                     ["N8.01", "N8.03", "N8.04", "N8.05", "N8.06",
                      "N8.07", "N8.08", "N8.09", "N8.10", "N8.11",
                      "N8.12"],
                     extra={"gates": gate_summary})
    if not no_push:
        # Push the run artifacts, then update CHECKPOINT.md and push
        # it too (N7 V6 lesson: run_full must push CHECKPOINT.md
        # after updating it — update_checkpoint now supports "N8").
        git_push_outputs(
            f"N8 {run_id}: results, figures, tables, gates",
            [f"manifests/n8/{run_id}/n8_quality_gates.json",
             f"manifests/n8/{run_id}/n8_summary.json",
             f"manifests/n8/{run_id}/n8_inference_status.json",
             f"manifests/n8/{run_id}/n8_holm_status.json",
             f"manifests/n8/{run_id}/n8_bootstrap_manifest.json",
             f"manifests/n8/{run_id}/n8_environment_manifest.json",
             f"manifests/n8/{run_id}/n8_artifact_manifest.json",
             f"manifests/n8/{run_id}/n8_split_verification.json",
             f"manifests/n8/{run_id}/n8_run_state_{run_id}.json",
             f"results/n8/{run_id}/n8_fold_results.csv",
             f"results/n8/{run_id}/n8_pooled_results.csv",
             f"results/n8/{run_id}/n8_paired_effects.csv",
             f"results/n8/{run_id}/n8_polarity_diagnostics.csv",
             f"results/n8/{run_id}/n8_bootstrap_diagnostics.csv",
             f"results/n8/{run_id}/n8_cert_feasibility.csv",
             f"results/n8/{run_id}/n8_hypothesis_status.csv",
             f"results/n8/{run_id}/n8_h3a_repair.csv",
             f"results/n8/{run_id}/n8_power_diagnostics.csv",
             f"results/n8/{run_id}/n8_quality_gates.csv",
             f"results/n8/{run_id}/n8_evidence_ledger.csv",
             f"results/n8/{run_id}/n8_split_audit.csv",
             f"results/n8/{run_id}/n8_leakage_audit.csv",
             f"tables/n8/{run_id}/n8_results.tex",
             # Selftest records (rewritten by run_selftest at the
             # start of run_full): commit them here so the tree is
             # clean for the pull --rebase inside this push
             # (Kaggle V5: they were in neither push list, so the
             # tree stayed dirty and every rebase failed).
             "results/n8_unit_tests.csv",
             "results/n8_synthetic_checks.csv"]
            + [f"figures/n8/{run_id}/{name}" for name in made],
            repo_dir=REPO_ROOT)
        update_checkpoint(
            "N8", "DONE", 0.0,
            artifact=f"manifests/n8/{run_id}/n8_summary.json",
            metric_summary=(
                f"{gate_summary['n_pass']}/34 gates PASS; hard gates "
                f"clear: {gate_summary['hard_gates_clear']}"),
            log_line=f"N8 {run_id} complete")
        git_push_outputs(
            f"N8 {run_id}: CHECKPOINT.md",
            ["CHECKPOINT.md"],
            repo_dir=REPO_ROOT)
    if not no_telegram:
        send_telegram(
            f"N8 {run_id} complete. Gates: "
            f"{gate_summary['n_pass']}/34 PASS, "
            f"{gate_summary['n_fail']} FAIL, "
            f"{gate_summary['n_blocked']} BLOCKED. "
            f"Hard gates clear: {gate_summary['hard_gates_clear']}. "
            f"H2: {exec_result['holm']['status']}.")
    log(f"full run {run_id} complete")
    return 0


# ---------------------------------------------------------------------------
# Resume
# ---------------------------------------------------------------------------
def run_resume(cfg: dict, run_id: str, work_dir: Path,
               no_push: bool = False, no_telegram: bool = False) -> int:
    """Resume a staged run: validate the code/config/input/fold/
    output hashes recorded in the run state before reusing any
    partial output (protocol §10)."""
    state_path = (REPO_ROOT / "manifests" / "n8" / run_id
                  / f"n8_run_state_{run_id}.json")
    if not state_path.is_file():
        raise N8Refusal(
            f"no run state for {run_id} ({state_path} not found)")
    state = json.loads(state_path.read_text(encoding="utf-8"))
    problems = []
    if state.get("config_fingerprint") != \
            provenance.config_fingerprint(cfg):
        problems.append("config fingerprint mismatch: config changed "
                        "since the staged run was started")
    if state.get("source_commit") != provenance.SOURCE_COMMIT:
        problems.append("source commit mismatch")
    if state.get("work_dir") != str(work_dir):
        problems.append("work_dir mismatch")
    script_path = Path(__file__).resolve()
    recorded = state.get("script_sha256")
    if recorded:
        if recorded != n8rep.sha256_file(script_path):
            problems.append("script changed since the staged run "
                            "was started")
    if problems:
        raise N8Refusal("resume refused: " + "; ".join(problems))
    done = state.get("packages_done", [])
    log(f"resume: run {run_id} packages done: {done}")
    # Re-run the remaining stages in order; completed stages are
    # re-validated from their manifests, not re-executed blindly.
    if "N8.05" not in done:
        run_full(cfg, run_id, work_dir, no_push=no_push,
                 no_telegram=no_telegram)
    else:
        log("resume: folds frozen; re-running execution from "
            "validated fold registries")
        dirs = run_dir(cfg, run_id)
        exec_result = run_execute(cfg, run_id, work_dir, dirs)
        log(f"resume: execution re-run for {run_id}: "
            f"{len(exec_result['pooled_rows'])} pooled rows")
    return 0


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="N8 cross-fitted cluster-level risk certification")
    parser.add_argument("--config", default="configs/n8_config.json")
    parser.add_argument("--run_id", default=None)
    parser.add_argument("--work_dir", default=None)
    parser.add_argument("--no_push", action="store_true")
    parser.add_argument("--no_telegram", action="store_true")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--selftest", action="store_true")
    group.add_argument("--dry_run", action="store_true")
    group.add_argument("--audit_only", action="store_true")
    group.add_argument("--freeze_folds", action="store_true")
    group.add_argument("--synthetic", action="store_true")
    group.add_argument("--full", action="store_true")
    group.add_argument("--resume", action="store_true")
    args = parser.parse_args(argv)
    cfg = load_config(REPO_ROOT / args.config)
    problems = validate_config(cfg)
    if problems:
        for p in problems:
            log(f"CONFIG PROBLEM: {p}")
        return 1
    work_dir = Path(args.work_dir) if args.work_dir \
        else default_work_dir()
    run_id = args.run_id or provenance.make_run_id(prefix="n8")
    if args.selftest:
        return run_selftest()
    if args.dry_run:
        return run_dry_run(cfg)
    if args.synthetic:
        return run_synthetic(cfg)
    try:
        if args.audit_only:
            return run_audit(cfg, run_id, work_dir,
                             no_push=args.no_push)
        if args.freeze_folds:
            return run_freeze_folds(cfg, run_id, work_dir,
                                    no_push=args.no_push)
        if args.full:
            return run_full(cfg, run_id, work_dir,
                            no_push=args.no_push,
                            no_telegram=args.no_telegram)
        if args.resume:
            return run_resume(cfg, run_id, work_dir,
                              no_push=args.no_push,
                              no_telegram=args.no_telegram)
    except N8Refusal as exc:
        log(str(exc))
        return 2
    parser.error("no mode selected")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
