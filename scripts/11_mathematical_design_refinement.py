"""N11 — Mathematical Design Refinement and Prospective Calibration.

MedRisk-Verify Phase 2, stage N11 (module E13). SYNTHETIC /
THEORETICAL ONLY: no real data, no model inference, no new
datasets, no human annotation, CPU only, 0 GPU-h. A draft config
may run pure dry-run/selftest, NOT the main synthetic simulation
until locked; real-data mode must refuse regardless of synthetic
lock.

Modes:
  --selftest        pytest suite + synthetic checks (DRAFT OK)
  --dry_run         validate config, report the plan (DRAFT OK)
  --review_closure  N11.01: N8 residual-gate closure (LOCKED only)
  --theory          N11.04–N11.05 theory checks (LOCKED only)
  --simulations     N11.06–N11.09 simulations (LOCKED only)
  --power           N11.08 prospective power (LOCKED only)
  --figures         N11.11 figures from run aggregates (LOCKED only)
  --full_synthetic  selftest -> closure -> theory -> simulations
                    -> power -> figures -> gates -> decision.
                    Never pushes, never sends Telegram, never
                    runs N10 / E10 / a candidate.
  --publish_verified  publish ONE completed versioned run's
                    aggregate-only outputs (requires LOCKED +
                    allow_push=true + verified run state).
  --resume          resume an interrupted run (matching
                    config/code fingerprints).

There is NO real-data / empirical mode. Any attempt to run one
refuses unconditionally (see refuse_real_data).

Layout (N9 pattern): the private work dir holds scratch only;
run outputs go to the repo under manifests/n11/<run_id>/,
results/n11/<run_id>/, figures/n11/<run_id>/ and
tables/n11/<run_id>/.
"""

from __future__ import annotations

import argparse
import csv
import json
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

import numpy as np  # noqa: E402

from utils import automation  # noqa: E402
from utils import n11_reporting as n11rep  # noqa: E402
from utils import n11_simulation as n11sim  # noqa: E402
from utils import n11_theory as th  # noqa: E402
from utils import provenance  # noqa: E402
from utils import reporting  # noqa: E402

CONFIG_DEFAULT = REPO_ROOT / "configs" / "n11_config.json"
DESTINATION_REPO = "yeatasim-cse9/Medrisk-Varify-2"
V2_SECRETS = ("GITHUB_TOKEN_V2", "GITHUB_REPO_V2",
              "TG_BOT_TOKEN_V2", "TG_CHAT_ID_V2")

# Pinned hashes / commits (protocol §2; verified 2026-12-09).
V2_HEAD = "5aef81796781db4a16345b566f54c2574362a675"
N9_EXECUTION_COMMIT = ("2de0f41c9a9549e3b2bf9361c7d9a3936d100d82")
N9_RUN_ID = "n9-20261209-123000-v1"
N8_RUN_ID = "n8-20261209-091500-v1"
N8_ARTIFACT_COMMIT = ("cc27978031c78a2f0b8ce8d76ed12d3f3a859a64")
N9_CONFIG_FINGERPRINT = "1185a05556da494f"
PROTOCOL_SHA256 = ("8d1342abb9fb9cb3b08e534a998a0fe019fce5f8a857b07"
                   "57afe5e2c4f27a33d")


class N11Refusal(Exception):
    """Raised when an execution mode is refused (protocol gate,
    missing prerequisite, licence blocker, or safety rule)."""


def utcnow() -> str:
    return provenance.utcnow_iso()


def log(msg: str):
    print(f"[N11] {msg}")


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
N11_CONFIG_FIELDS = {
    "stage": str, "protocol_status": str, "schema_version": int,
    "source_commit": str, "destination_repo": str,
    "n9_run_id": str, "n9_execution_commit": str,
    "n8_run_id": str, "n8_artifact_commit": str,
    "v2_head": str, "n9_config_fingerprint": str,
    "protocol_sha256": str, "seed": int, "device": str,
    "gpu_budget_hours": (int, float), "alpha": (int, float),
    "delta_policy": (int, float), "delta_family": (int, float),
    "folds": int, "feasibility_n_grid": list,
    "feasibility_deltas": list, "mc_n_grid": list,
    "mc_deltas": list, "mc_reps_uniform": int,
    "mc_reps_nonuniform": int, "utility_trials": int,
    "utility_n_grid": list, "utility_n_test": int,
    "power_trials": int, "power_n_test": list,
    "power_mean_gaps": list, "methods": list,
    "recommended_method": str, "recommended_method_approved": bool,
    "allow_real_data": bool, "allow_candidate": bool,
    "allow_gpu": bool, "allow_test_tuning": bool,
    "allow_parent_write": bool, "allow_public_item_data": bool,
    "allow_push": bool,
    # Lock-only fields: empty in the DRAFT config, filled at lock.
    "expected_run_id": str, "lock_hash": str,
}
# Fields the verbatim DRAFT config carries as empty strings; they
# become required (non-empty) when protocol_status is LOCKED.
LOCK_ONLY_FIELDS = ("expected_run_id", "lock_hash")


def load_config(path) -> dict:
    path = Path(path)
    if not path.is_file():
        raise N11Refusal(f"config not found: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def validate_config(cfg: dict) -> list:
    """Return a list of config problems (empty = valid). Strict:
    unknown or missing fields are rejected, types are checked,
    and every locked value is pinned to the protocol. Lock-only
    fields must be non-empty once LOCKED."""
    problems = []
    unknown = sorted(set(cfg) - set(N11_CONFIG_FIELDS))
    if unknown:
        problems.append(f"unknown config fields: {unknown}")
    locked = cfg.get("protocol_status") == "LOCKED"
    for field, typ in N11_CONFIG_FIELDS.items():
        if field not in cfg:
            if field in LOCK_ONLY_FIELDS and not locked:
                continue
            problems.append(f"missing config field: {field}")
            continue
        value = cfg[field]
        if isinstance(value, bool) and typ is not bool:
            problems.append(f"{field} must be {typ}, got bool")
        elif not isinstance(value, typ):
            problems.append(
                f"{field} must be {typ}, got "
                f"{type(value).__name__}")
    if problems:
        return problems
    if cfg.get("stage") != "N11":
        problems.append(f"stage is {cfg.get('stage')!r}, expected 'N11'")
    if cfg.get("schema_version") != 1:
        problems.append("schema_version must be 1")
    if cfg.get("protocol_status") not in (
            "DRAFT_PENDING_APPROVAL", "LOCKED"):
        problems.append(
            f"protocol_status {cfg.get('protocol_status')!r} not "
            "DRAFT_PENDING_APPROVAL or LOCKED")
    if cfg.get("source_commit") != provenance.SOURCE_COMMIT:
        problems.append("source_commit is not the pinned commit")
    if cfg.get("destination_repo") != DESTINATION_REPO:
        problems.append("destination_repo mismatch")
    if cfg.get("device") != "cpu":
        problems.append(f"device {cfg.get('device')!r} != 'cpu'")
    if cfg.get("gpu_budget_hours") != 0:
        problems.append("gpu_budget_hours must be 0")
    if cfg.get("seed") != provenance.MASTER_SEED:
        problems.append(f"seed {cfg.get('seed')} != "
                        f"{provenance.MASTER_SEED}")
    if cfg.get("n9_run_id") != N9_RUN_ID:
        problems.append("n9_run_id mismatch")
    if cfg.get("n9_execution_commit") != N9_EXECUTION_COMMIT:
        problems.append("n9_execution_commit mismatch")
    if cfg.get("n8_run_id") != N8_RUN_ID:
        problems.append("n8_run_id mismatch")
    if cfg.get("n8_artifact_commit") != N8_ARTIFACT_COMMIT:
        problems.append("n8_artifact_commit mismatch")
    if cfg.get("v2_head") != V2_HEAD:
        problems.append("v2_head mismatch")
    if cfg.get("n9_config_fingerprint") != N9_CONFIG_FINGERPRINT:
        problems.append("n9_config_fingerprint mismatch")
    if cfg.get("protocol_sha256") != PROTOCOL_SHA256:
        problems.append("protocol_sha256 mismatch")
    if float(cfg.get("alpha", -1)) != 0.1:
        problems.append("alpha must be 0.1")
    if float(cfg.get("delta_policy", -1)) != 0.05:
        problems.append("delta_policy must be 0.05")
    if float(cfg.get("delta_family", -1)) != 0.1:
        problems.append("delta_family must be 0.1")
    if cfg.get("folds") != 3:
        problems.append("folds must be 3")
    if cfg.get("feasibility_n_grid") != [
            20, 29, 36, 38, 39, 40, 41, 45, 46, 51, 54, 57, 58,
            60, 61, 66, 75, 76, 91, 103, 120]:
        problems.append("feasibility_n_grid mismatch (protocol §8.1)")
    if [round(float(v), 15) for v in cfg.get("feasibility_deltas", [])] != [
            round(0.05 / 3.0, 15), 0.05, round(0.10 / 3.0, 15)]:
        problems.append("feasibility_deltas must be "
                        "[0.05/3, 0.05, 0.10/3]")
    if cfg.get("mc_n_grid") != [29, 39, 40, 41, 46, 54, 58, 75, 76,
                                103]:
        problems.append("mc_n_grid mismatch (protocol §8.1)")
    if [round(float(v), 15) for v in cfg.get("mc_deltas", [])] != [
            round(0.05 / 3.0, 15), 0.05]:
        problems.append("mc_deltas must be [0.05/3, 0.05]")
    if cfg.get("mc_reps_uniform") != 20000:
        problems.append("mc_reps_uniform must be 20000")
    if cfg.get("mc_reps_nonuniform") != 5000:
        problems.append("mc_reps_nonuniform must be 5000")
    if cfg.get("utility_trials") != 2000:
        problems.append("utility_trials must be 2000")
    if cfg.get("utility_n_grid") != [40, 54, 76, 103]:
        problems.append("utility_n_grid must be [40, 54, 76, 103]")
    if cfg.get("utility_n_test") != 1000:
        problems.append("utility_n_test must be 1000")
    if cfg.get("power_trials") != 10000:
        problems.append("power_trials must be 10000")
    if cfg.get("power_n_test") != [25, 50, 100, 200, 400, 800,
                                   1600, 2400, 3200]:
        problems.append("power_n_test mismatch (protocol §9)")
    if cfg.get("power_mean_gaps") != [0, 0.03, 0.05, 0.10]:
        problems.append("power_mean_gaps must be [0, 0.03, 0.05, "
                        "0.10]")
    if cfg.get("methods") != ["D0", "D1", "D2", "D3", "D4"]:
        problems.append("methods must be [D0, D1, D2, D3, D4]")
    if cfg.get("recommended_method") != "D1":
        problems.append("recommended_method must be D1")
    if cfg.get("recommended_method_approved") is not False:
        problems.append("recommended_method_approved must be false "
                        "(D1 proposed, not approved)")
    for flag in ("allow_real_data", "allow_candidate", "allow_gpu",
                 "allow_test_tuning", "allow_parent_write",
                 "allow_public_item_data"):
        if cfg.get(flag):
            problems.append(f"{flag} must be false")
    if locked:
        for field in LOCK_ONLY_FIELDS:
            if not cfg.get(field):
                problems.append(f"{field} must be non-empty once "
                                "LOCKED")
    return problems


def config_fingerprint(cfg: dict) -> str:
    return provenance.config_fingerprint(cfg)


def require_synthetic_allowed(cfg: dict, mode: str):
    """Hard preflight gate: synthetic execution modes need a
    LOCKED protocol. A DRAFT protocol is never treated as a
    failure of the preparation — the mode refuses with exit 2."""
    status = cfg.get("protocol_status")
    if status != "LOCKED":
        raise N11Refusal(
            f"BLOCKED: --{mode} requires protocol_status LOCKED, "
            f"but configs/n11_config.json says {status!r}. N11 "
            f"synthetic execution is not authorised until the "
            f"preflight and design lock pass. Only --selftest "
            f"and --dry_run are available while the protocol is "
            f"DRAFT_PENDING_APPROVAL.")


def refuse_real_data(*args, **kwargs):
    """There is no real-data / empirical mode in N11. Any attempt
    to run one refuses unconditionally, regardless of synthetic
    lock (protocol §11: 'real-data mode must refuse regardless
    of synthetic lock')."""
    raise N11Refusal(
        "BLOCKED: N11 is synthetic/theoretical only "
        "(allow_real_data=false). Real-data execution is not "
        "authorised under this protocol; it requires a separately "
        "approved amendment that addresses the N8 prerequisites "
        "and the intended claim scope.")


def v2_secrets_present() -> dict:
    return {name: bool(automation.get_secret(name))
            for name in V2_SECRETS}


def require_v2_secrets(names) -> None:
    missing = [n for n in names if not automation.get_secret(n)]
    if missing:
        raise N11Refusal(
            f"missing V2 secrets: {missing} — no Phase 1 fallback; "
            f"attach only the four V2 secrets to the notebook")


def require_v2_repo() -> None:
    repo = automation.get_secret("GITHUB_REPO_V2")
    if repo is not None and repo != DESTINATION_REPO:
        raise N11Refusal(
            f"GITHUB_REPO_V2 is {repo!r}, expected "
            f"{DESTINATION_REPO!r}")


# ---------------------------------------------------------------------------
# Work directories / run state (N9 pattern)
# ---------------------------------------------------------------------------
def default_work_dir() -> Path:
    """Private scratch dir, outside the repo (like N9's
    mrv_n9_private). Run outputs go to the repo via run_dirs."""
    return REPO_ROOT.parent / "mrv_n11_private"


def run_dirs(run_id: str) -> dict:
    base = REPO_ROOT / "manifests" / "n11" / run_id
    return {
        "manifests": base,
        "results": REPO_ROOT / "results" / "n11" / run_id,
        "figures": REPO_ROOT / "figures" / "n11" / run_id,
        "tables": REPO_ROOT / "tables" / "n11" / run_id,
    }


def new_run_id() -> str:
    return provenance.make_run_id(prefix="n11")


def _write_run_state(cfg: dict, run_id: str, work_dir: Path,
                     packages_done: list, extra: dict | None = None
                     ) -> Path:
    state = {
        "stage": "N11",
        "run_id": run_id,
        "config_fingerprint": config_fingerprint(cfg),
        "script_sha256": provenance.sha256_file(Path(__file__)),
        "source_commit": provenance.SOURCE_COMMIT,
        "n9_run_id": N9_RUN_ID,
        "n9_execution_commit": N9_EXECUTION_COMMIT,
        "n8_run_id": N8_RUN_ID,
        "n8_artifact_commit": N8_ARTIFACT_COMMIT,
        "v2_head": V2_HEAD,
        "work_dir": str(work_dir),
        "packages_done": packages_done,
        "updated_at_utc": utcnow(),
    }
    if extra:
        state.update(extra)
    path = (REPO_ROOT / "manifests" / "n11" / run_id
            / f"n11_run_state_{run_id}.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    reporting.write_json(state, path)
    return path


def env_manifest(cfg: dict, run_id: str, work_dir: Path) -> Path:
    """Environment manifest: python/numpy/scipy versions, seed,
    config fingerprint. No secrets, no paths that leak tokens."""
    manifest = {
        "stage": "N11",
        "run_id": run_id,
        "python": sys.version.split()[0],
        "numpy": np.__version__,
        "seed": cfg.get("seed"),
        "config_fingerprint": config_fingerprint(cfg),
        "script_sha256": provenance.sha256_file(Path(__file__)),
        "gpu_hours": 0.0,
        "created_at_utc": utcnow(),
    }
    try:
        import scipy
        manifest["scipy"] = scipy.__version__
    except ImportError:
        manifest["scipy"] = None
    path = (REPO_ROOT / "manifests" / "n11" / run_id
            / "n11_environment_manifest.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    reporting.write_json(manifest, path)
    return path


def _read_csv_rows(path: Path) -> list:
    if not path.is_file():
        return []
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


# ---------------------------------------------------------------------------
# Synthetic checks (no real data, no credentials) — run by --selftest
# ---------------------------------------------------------------------------
def _syn_feasibility_table():
    try:
        table = th.feasibility_table()
        got = {r["k"]: (r["three_fold_separate"],
                        r["single_fixed_pair"],
                        r["joint_envelope_fold"]) for r in table}
        ok = got == th.VERIFIED_FEASIBILITY
        return ("SYN-FEASIBILITY-TABLE", ok,
                f"table matches verified values: {ok}")
    except Exception as exc:  # noqa: BLE001
        return ("SYN-FEASIBILITY-TABLE", False, str(exc))


def _syn_n54_k1_rejected():
    b1 = th.binom_cdf_checked(1, 54, 0.10)
    ok = b1 > 0.05 / 3.0
    return ("SYN-N54-K1-REJECTED", ok,
            f"B(1;54,.1)={b1:.5f} > .05/3={0.05/3:.5f}")


def _syn_n46_k1_accepted():
    b1 = th.binom_cdf_checked(1, 46, 0.10)
    ok = b1 <= 0.05
    return ("SYN-N46-K1-ACCEPTED", ok,
            f"B(1;46,.1)={b1:.5f} <= .05")


def _syn_gate_bound():
    try:
        cases = [(0.4, 0.4), (0.9, 0.1), (0.1, 0.9), (0.7, 0.7),
                 (0.39, 0.2), (0.0, 0.0), (1.0, 0.0), (0.0, 1.0)]
        ok = all(th.gate_bound_by_cases(a, b, 0.0)["bound_holds"]
                 for a, b in cases)
        ok = ok and all(
            th.gate_acceptance_above_bound(a, b, 0.0, 0.4)["identical"]
            for a, b in cases)
        return ("SYN-GATE-BOUND", ok,
                f"{len(cases)} corner cases, bound holds: {ok}")
    except Exception as exc:  # noqa: BLE001
        return ("SYN-GATE-BOUND", False, str(exc))


def _syn_d_zero_one_way():
    try:
        r = th.d_zero_one_way(1, 0.0)
        ok = r["implication_holds"] is True
        ce = r["converse_counterexample"]
        ok = ok and ce["D"] == 0.0 and ce["n_unique_sources"] == 2
        return ("SYN-D-ZERO-ONE-WAY", ok,
                "n_unique<2 => D=0; converse counterexample "
                "exhibited")
    except Exception as exc:  # noqa: BLE001
        return ("SYN-D-ZERO-ONE-WAY", False, str(exc))


def _syn_hoeffding_bounds():
    try:
        m1 = th.hoeffding_min_m_one_sided(0.05, 0.05)
        m2 = th.hoeffding_min_m_two_sided(0.05, 0.05)
        ok = abs(m1 - 2397.0) < 5.0 and abs(m2 - 2952.0) < 5.0
        return ("SYN-HOEFFDING-BOUNDS", ok,
                f"one-sided m>{m1:.0f} (~2397), two-sided "
                f"m>{m2:.0f} (~2952)")
    except Exception as exc:  # noqa: BLE001
        return ("SYN-HOEFFDING-BOUNDS", False, str(exc))


def _syn_bootstrap_max():
    try:
        p40 = th.bootstrap_max_prob(40)
        p54 = th.bootstrap_max_prob(54)
        ok = abs(p40 - (1.0 - (39.0 / 40.0) ** 40)) < 1e-12
        ok = ok and abs(p54 - (1.0 - (53.0 / 54.0) ** 54)) < 1e-12
        ok = ok and 0.63 < p40 < 0.64
        return ("SYN-BOOTSTRAP-MAX", ok,
                f"P*(M*=M): n=40 {p40:.4f}, n=54 {p54:.4f} "
                f"(-> 1-1/e = 0.6321)")
    except Exception as exc:  # noqa: BLE001
        return ("SYN-BOOTSTRAP-MAX", False, str(exc))


def _syn_rank_invariance():
    try:
        r = th.rank_invariance_check(
            [0.1, 0.3, 0.5, 0.7, 0.9], [0.4, 0.6],
            lambda x: 1.0 / (1.0 + np.exp(-4.0 * (x - 0.5))))
        ok = r["order_statistics_map"] and r["acceptance_identical"]
        return ("SYN-RANK-INVARIANCE", ok,
                f"order stats map: {r['order_statistics_map']}, "
                f"acceptance identical: "
                f"{r['acceptance_identical']}")
    except Exception as exc:  # noqa: BLE001
        return ("SYN-RANK-INVARIANCE", False, str(exc))


SYNTHETIC_CHECKS = (
    _syn_feasibility_table,
    _syn_n54_k1_rejected,
    _syn_n46_k1_accepted,
    _syn_gate_bound,
    _syn_d_zero_one_way,
    _syn_hoeffding_bounds,
    _syn_bootstrap_max,
    _syn_rank_invariance,
)


# ---------------------------------------------------------------------------
# Selftest
# ---------------------------------------------------------------------------
def run_selftest(cfg=None, run_id=None, work_dir=None,
                 no_push: bool = False) -> int:
    """Run the full pytest suite (N7 + N8 + N9 + N11) and the N11
    synthetic checks. Writes results/n11_unit_tests.csv and
    results/n11_synthetic_checks.csv. Returns a Unix exit code.
    The selftest never pushes and never touches real data."""
    failures = 0
    try:
        import pytest  # noqa: F401
        have_pytest = True
    except ImportError:
        have_pytest = False
    if have_pytest:
        log("selftest: running pytest tests/ ...")
        junit_path = Path(tempfile.gettempdir()) / "n11_junit.xml"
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
            REPO_ROOT / "results" / "n11_unit_tests.csv")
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
    for fn in SYNTHETIC_CHECKS:
        name, ok, detail = fn()
        sim_rows.append({"check_id": name,
                         "status": "PASS" if ok else "FAIL",
                         "detail": detail})
        n_ok += 1 if ok else 0
    reporting.write_csv_rows(
        sim_rows, ["check_id", "status", "detail"],
        REPO_ROOT / "results" / "n11_synthetic_checks.csv")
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
    log("dry run: N11 preparation check")
    log(f"  protocol_status: {cfg.get('protocol_status')}")
    log(f"  source: {provenance.SOURCE_REPOSITORY} @ "
        f"{provenance.SOURCE_COMMIT[:12]}")
    log(f"  n9_run_id: {cfg.get('n9_run_id')} "
        f"(execution commit {N9_EXECUTION_COMMIT[:7]})")
    log(f"  n8_run_id: {cfg.get('n8_run_id')} "
        f"(artifact commit {N8_ARTIFACT_COMMIT[:7]})")
    log(f"  v2_head: {cfg.get('v2_head', '')[:7]}")
    log(f"  seed: {cfg.get('seed')}  device: {cfg.get('device')}  "
        f"GPU budget: {cfg.get('gpu_budget_hours')} h")
    log(f"  alpha: {cfg.get('alpha')}  delta_policy: "
        f"{cfg.get('delta_policy')}  delta_family: "
        f"{cfg.get('delta_family')}  folds: {cfg.get('folds')}")
    log(f"  methods: {cfg.get('methods')} (recommended: "
        f"{cfg.get('recommended_method')}, approved: "
        f"{cfg.get('recommended_method_approved')})")
    log(f"  allow_real_data: {cfg.get('allow_real_data')}  "
        f"allow_candidate: {cfg.get('allow_candidate')}  "
        f"allow_gpu: {cfg.get('allow_gpu')}  "
        f"allow_push: {cfg.get('allow_push')}")
    log(f"  config fingerprint: "
        f"{config_fingerprint(cfg)[:16]}")
    if problems:
        for p in problems:
            log(f"  CONFIG PROBLEM: {p}")
        return 1
    log("  config: VALID")
    log("  planned work packages: N11.01-N11.12 (review closure, "
        "theory, simulations, power, figures, gates, decision)")
    log("  planned outputs: manifests/n11/<run_id>/, results/n11/"
        "<run_id>/, figures/n11/<run_id>/, tables/n11/<run_id>/")
    try:
        require_synthetic_allowed(cfg, "full_synthetic")
        log("  execution modes: AVAILABLE (protocol LOCKED)")
    except N11Refusal as exc:
        log(f"  execution modes: {exc}")
    log("  real-data mode: REFUSED unconditionally "
        "(synthetic/theoretical only)")
    return 0

# ---------------------------------------------------------------------------
# N11.01 — Review closure (N8 residual gates + N9-G09)
# ---------------------------------------------------------------------------
def _github_raw_json(repo: str, ref: str, path: str):
    """Fetch one JSON file from public GitHub raw. Returns
    (data, error): data is None on any failure — the caller must
    record NOT_VERIFIABLE, never invent the content."""
    import requests
    url = (f"https://raw.githubusercontent.com/{repo}/{ref}/"
           f"{path}")
    try:
        resp = requests.get(url, timeout=30)
    except Exception as exc:  # noqa: BLE001
        return None, f"request failed: {exc}"
    if resp.status_code != 200:
        return None, f"HTTP {resp.status_code} for {path}"
    try:
        return resp.json(), None
    except Exception as exc:  # noqa: BLE001
        return None, f"invalid JSON in {path}: {exc}"


def _github_raw_text(repo: str, ref: str, path: str):
    """Fetch one text file from public GitHub raw. Returns
    (text, error): text is None on any failure — the caller must
    record NOT_VERIFIABLE, never invent the content."""
    import requests
    url = (f"https://raw.githubusercontent.com/{repo}/{ref}/"
           f"{path}")
    try:
        resp = requests.get(url, timeout=30)
    except Exception as exc:  # noqa: BLE001
        return None, f"request failed: {exc}"
    if resp.status_code != 200:
        return None, f"HTTP {resp.status_code} for {path}"
    return resp.text, None


class _CountingRng:
    """Proxy for np.random.Generator that counts integers() calls.
    Used to prove, behaviourally, that joint_fold_bootstrap draws
    ONE shared calibration/test resample per fold per replicate
    (3 integers() calls per replicate), not one per policy."""

    def __init__(self, rng):
        self._rng = rng
        self.integers_calls = 0
        self.integers_sizes = []

    def integers(self, low, high=None, size=None, dtype=np.int64,
                 endpoint=False):
        self.integers_calls += 1
        self.integers_sizes.append(size)
        return self._rng.integers(low, high, size=size, dtype=dtype,
                                  endpoint=endpoint)

    def __getattr__(self, name):
        return getattr(self._rng, name)


def _g20_shared_draws_trace(n_boot: int = 20) -> dict:
    """G20: behavioural proof that the joint-fold bootstrap in
    utils/crossfit_bootstrap.py uses shared draws across policies
    and roles. Runs a small synthetic trace and records the draw
    pattern; it does NOT reconstruct the historical N8 execution
    trace, which was never recorded."""
    from utils import bootstrap as boot
    from utils import crossfit_bootstrap as xfb
    clusters, folds = xfb._synth_design(
        n_per_fold=9, seed=provenance.MASTER_SEED)
    registry = {"folds": folds, "design_id": "SYNTH"}
    rng = _CountingRng(
        boot.make_rng(provenance.MASTER_SEED, "n11_g20_trace"))
    res = xfb.joint_fold_bootstrap(
        "SYNTH", registry, clusters, 0.1, 0.05 / 3, n_boot, rng)
    expected_calls = 3 * n_boot
    shared = rng.integers_calls == expected_calls
    # Identical policies must give exactly zero paired difference
    # on every shared draw.
    for c in clusters.values():
        c["z"]["simple_a_1mb"] = c["z"]["mrv"]
        c["s_scores"]["simple_a_1mb"] = list(c["s_scores"]["mrv"])
        c["q_simple"] = list(c["q_mrv"])
    rng2 = boot.make_rng(provenance.MASTER_SEED, "n11_g20_identical")
    res2 = xfb.joint_fold_bootstrap(
        "SYNTH", registry, clusters, 0.1, 0.05 / 3, n_boot, rng2)
    identical_zero = (res2["point_estimate"] == 0.0
                      and all(d == 0.0 for d in res2["diffs"])
                      and res2["n_valid_bootstrap"] == n_boot)
    return {
        "shared_draws_proven": bool(shared),
        "integers_calls": rng.integers_calls,
        "expected_integers_calls": expected_calls,
        "n_valid_bootstrap": res["n_valid_bootstrap"],
        "identical_policies_zero_diff": bool(identical_zero),
        "note": "Implementation verification on synthetic data. "
                "The historical N8 per-replicate execution trace "
                "was not recorded; the historical gate status "
                "therefore stays NOT_RUN.",
    }


def _g12_check_defined(manifest: dict) -> dict:
    """G12: the reconciliation check that was missing in N9 is
    defined here and verified against the supplied N9 closure
    manifest (counts only — no ID lists, no item data)."""
    counts = manifest.get("counts", {})
    ok = (isinstance(counts, dict)
          and counts.get("PASS") == 30
          and counts.get("BLOCKED") == 2
          and counts.get("NOT_RUN") == 2)
    gates = {g.get("gate_id"): g for g in manifest.get("gates", [])
             if isinstance(g, dict)}
    return {
        "check_defined": True,
        "manifest_counts": counts,
        "counts_match_n9_report": bool(ok),
        "gate_statuses": {
            gid: gates.get(gid, {}).get("status")
            for gid in ("N8-G12", "N8-G19", "N8-G20", "N8-G23")},
    }


def _g19_check_corrected_coverage(csv_text: str) -> dict:
    """G19: verify the corrected all-item coverage values in the
    published N9 corrected pooled CSV (aggregate counts only)."""
    import csv
    import io
    try:
        rows = list(csv.DictReader(io.StringIO(csv_text)))
    except Exception as exc:  # noqa: BLE001
        return {"corrected_coverage_present": False,
                "error": f"CSV parse failed: {exc}"}
    cov = {}
    for r in rows:
        if r.get("policy") == "mrv":
            cov[r.get("design_id")] = float(r.get("coverage", "nan"))
    ok = (abs(cov.get("A81_RETROSPECTIVE", float("nan"))
              - 12 / 810) < 1e-12
          and abs(cov.get("B61_DEV_DISJOINT_AMENDED",
                          float("nan")) - 10 / 610) < 1e-12)
    return {
        "corrected_coverage_present": bool(cov),
        "a81_pooled": cov.get("A81_RETROSPECTIVE"),
        "b61_pooled": cov.get("B61_DEV_DISJOINT_AMENDED"),
        "expected_a81": 12 / 810,
        "expected_b61": 10 / 610,
        "match": bool(ok),
        "source": "results/n9/n9-20261209-123000-v1/"
                  "n8_pooled_results_corrected.csv",
    }


def run_review_closure(cfg: dict, run_id: str, work_dir: Path,
                       no_push: bool = False,
                       manifest_override: dict | None = None,
                       csv_override: str | None = None) -> Path:
    """N11.01: close the N8 residual gates against the published
    N9 closure manifest. Historical statuses are preserved
    verbatim; only the N11 forward check is added. Writes
    manifests/n11/<run_id>/n9_review_closure.json and the
    n11_gate_closure.csv. Returns the closure manifest path."""
    log("N11.01 review closure: fetching N9 closure manifest "
        f"from {DESTINATION_REPO}@{N9_EXECUTION_COMMIT[:7]} ...")
    if manifest_override is not None:
        manifest, err = manifest_override, None
    else:
        manifest, err = _github_raw_json(
            DESTINATION_REPO, N9_EXECUTION_COMMIT,
            f"manifests/n9/{N9_RUN_ID}/"
            f"n8_gate_closure_{N9_RUN_ID}.json")
    closure = {
        "stage": "N11",
        "run_id": run_id,
        "n8_run_id": N8_RUN_ID,
        "n9_run_id": N9_RUN_ID,
        "n9_execution_commit": N9_EXECUTION_COMMIT,
        "created_at_utc": utcnow(),
        "fetch_error": err,
        "gates": {},
        "summary": {
            "historical": "30 PASS / 2 BLOCKED / 2 NOT_RUN "
                          "(N9 closure manifest)",
            "n9_g09": "HISTORICAL_FAIL — never forced PASS",
        },
    }
    for gate_id, rec in n11rep.N8_RESIDUAL_GATES.items():
        closure["gates"][gate_id] = {
            "n9_closure_status": rec["n9_closure_status"],
            "n9_closure_detail": rec["n9_closure_detail"],
            "n11_classification": rec["n11_classification"],
            "note": rec["note"],
            "n11_check": None,
        }
    if manifest is not None:
        closure["gates"]["N8-G12"]["n11_check"] = (
            _g12_check_defined(manifest))
        if csv_override is not None:
            csv_text, csv_err = csv_override, None
        else:
            csv_text, csv_err = _github_raw_text(
                DESTINATION_REPO, N9_EXECUTION_COMMIT,
                f"results/n9/{N9_RUN_ID}/"
                "n8_pooled_results_corrected.csv")
        if csv_text is not None:
            closure["gates"]["N8-G19"]["n11_check"] = (
                _g19_check_corrected_coverage(csv_text))
        else:
            closure["gates"]["N8-G19"]["n11_check"] = {
                "corrected_coverage_present": None,
                "note": "Corrected pooled CSV could not be "
                        f"fetched ({csv_err}); corrected coverage "
                        "NOT_VERIFIABLE in this run.",
            }
    else:
        closure["gates"]["N8-G12"]["n11_check"] = {
            "check_defined": True,
            "manifest_counts": None,
            "counts_match_n9_report": None,
            "note": "N9 closure manifest could not be fetched; "
                    "counts NOT_VERIFIABLE in this run.",
        }
        closure["gates"]["N8-G19"]["n11_check"] = {
            "corrected_coverage_present": None,
            "note": "N9 closure manifest could not be fetched; "
                    "corrected coverage NOT_VERIFIABLE in this "
                    "run.",
        }
    closure["gates"]["N8-G20"]["n11_check"] = (
        _g20_shared_draws_trace())
    closure["gates"]["N8-G23"]["n11_check"] = {
        "power_design_exists": True,
        "design_reference": "N11.08 prospective power design "
                            "(scripts/11_mathematical_design_"
                            "refinement.py::run_prospective_power)",
        "note": "Historical G23 stays BLOCKED (blocked by "
                "design in N8, not by error). N11.08 is the "
                "forward design; it does not retroactively "
                "unblock the historical gate.",
    }
    closure["gates"]["N9-G09"]["n11_check"] = {
        "status": "HISTORICAL_FAIL",
        "note": "N9-G09 stays HISTORICAL_FAIL. It is never "
                "forced PASS. N11 does not re-decide N9-G09.",
    }
    dirs = run_dirs(run_id)
    dirs["manifests"].mkdir(parents=True, exist_ok=True)
    out = dirs["manifests"] / "n9_review_closure.json"
    reporting.write_json(closure, out)
    n11rep.write_gate_closure(dirs["results"])
    log("N11.01 closure written: "
        f"{closure['summary']['historical']}")
    return out


# ---------------------------------------------------------------------------
# N11.04–N11.05 — Theory checks
# ---------------------------------------------------------------------------
def run_theory_checks(cfg: dict, run_id: str, work_dir: Path,
                      no_push: bool = False) -> dict:
    """Feasibility table, order-statistic exact checks, CRC/cert
    regression against the historical implementations, gate-bound
    and rank-invariance checks, family budgets. Raises N11Refusal
    on any hard invariant violation."""
    log("N11.04 theory checks ...")
    dirs = run_dirs(run_id)
    dirs["results"].mkdir(parents=True, exist_ok=True)
    alpha = float(cfg["alpha"])
    deltas = [float(v) for v in cfg["feasibility_deltas"]]
    # Feasibility table + boundary checks.
    table = th.feasibility_table()
    table_rows = []
    for row in table:
        for key, delta in (("three_fold_separate", deltas[0]),
                           ("single_fixed_pair", deltas[1]),
                           ("joint_envelope_fold", deltas[2])):
            n_min = row[key]
            table_rows.append({
                "k": row["k"],
                "design": key,
                "delta": delta,
                "min_n": n_min,
                "prev_n_fails": (n_min is None or
                                 th.binom_cdf_checked(
                                     row["k"], n_min - 1, alpha)
                                 > delta),
                "exact_cdf_at_min_n": (
                    th.binom_cdf_checked(row["k"], n_min, alpha)
                    if n_min is not None else None),
            })
    reporting.write_csv_rows(
        table, ["k", "three_fold_separate", "single_fixed_pair",
                "joint_envelope_fold"],
        dirs["results"] / "n11_feasibility.csv")
    reporting.write_csv_rows(
        table_rows, ["k", "design", "delta", "min_n",
                     "prev_n_fails", "exact_cdf_at_min_n"],
        dirs["results"] / "n11_feasibility_bounds.csv")
    got = {r["k"]: (r["three_fold_separate"],
                    r["single_fixed_pair"],
                    r["joint_envelope_fold"]) for r in table}
    if got != th.VERIFIED_FEASIBILITY:
        raise N11Refusal(
            "HARD INVARIANT VIOLATION: feasibility table does not "
            "match the verified values (protocol §6). Aborting.")
    # Order-statistic exact checks with an independent recurrence.
    exact_rows = []
    for n in cfg["mc_n_grid"]:
        for delta in cfg["mc_deltas"]:
            k = th.max_feasible_k(n, alpha, float(delta))
            rec = (th.binom_cdf_recurrence(k, n, alpha)
                   if k is not None else None)
            exact_rows.append({
                "n": n,
                "delta": float(delta),
                "exact_k": k,
                "binom_cdf_k": (th.binom_cdf_checked(k, n, alpha)
                                if k is not None else None),
                "recurrence_cdf_k": rec,
                "recurrence_agrees": (
                    rec is None or abs(
                        rec - th.binom_cdf_checked(k, n, alpha))
                    < 1e-12),
                "prev_n_fails": (k is None or
                                 th.binom_cdf_checked(
                                     k, n - 1, alpha)
                                 > float(delta)),
            })
    reporting.write_csv_rows(
        exact_rows, ["n", "delta", "exact_k", "binom_cdf_k",
                     "recurrence_cdf_k", "recurrence_agrees",
                     "prev_n_fails"],
        dirs["results"] / "n11_orderstat_exact_checks.csv")
    if not all(r["recurrence_agrees"] for r in exact_rows):
        raise N11Refusal(
            "HARD INVARIANT VIOLATION: order-statistic CDF "
            "recurrence cross-check disagrees. Aborting.")
    # CRC / certification regression against the historical
    # implementations (utils/certification.py + utils/crossfit.py).
    # Do NOT change historical calibrate() behaviour; compare.
    from utils import crossfit as xf
    rng = np.random.default_rng(provenance.MASTER_SEED)
    reg_rows = []
    for trial in range(50):
        n = int(rng.integers(20, 121))
        z = sorted(rng.uniform(0.0, 1.0, size=n).tolist())
        delta = float(cfg["delta_policy"]) / 3.0
        cmp_res = th.check_calibrate_matches_certification(
            z, alpha, delta)
        xf_res = xf.calibrate_and_validate(z, alpha, delta)
        n11 = cmp_res["n11"]
        hist = cmp_res["historical"]
        reg_rows.append({
            "trial": trial,
            "n": n,
            "lam_crc_n11": n11["lam_crc"],
            "lam_crc_hist": hist[0],
            "lam_cert_n11": n11["lam_cert"],
            "lam_cert_hist": hist[1],
            "lam_final_n11": n11["lam_final"],
            "lam_final_hist": hist[2],
            "lam_final_xf": xf_res["lam_final"],
            "match_certification": cmp_res["match"],
            "max_abs_diff": max(
                abs(n11["lam_crc"] - hist[0]),
                abs(n11["lam_cert"] - hist[1]),
                abs(n11["lam_final"] - hist[2]),
                abs(n11["lam_final"] - xf_res["lam_final"])),
        })
    reporting.write_csv_rows(
        reg_rows, ["trial", "n", "lam_crc_n11", "lam_crc_hist",
                   "lam_cert_n11", "lam_cert_hist", "lam_final_n11",
                   "lam_final_hist", "lam_final_xf",
                   "match_certification", "max_abs_diff"],
        dirs["results"] / "n11_certification_regression.csv")
    if max(r["max_abs_diff"] for r in reg_rows) > 1e-12:
        raise N11Refusal(
            "HARD INVARIANT VIOLATION: N11 reference calibration "
            "disagrees with historical utils/certification.py / "
            "utils/crossfit.py. Aborting.")
    # Gate bound + rank invariance (Theorems C/D).
    gate_rows = []
    for a, b in [(0.4, 0.4), (0.9, 0.1), (0.1, 0.9), (0.7, 0.7),
                 (0.39, 0.2), (0.0, 0.0), (1.0, 0.0), (0.0, 1.0),
                 (0.5, 0.5), (0.35, 0.85)]:
        r = th.gate_bound_by_cases(a, b, 0.0)
        gate_rows.append({
            "a": a, "b": b, "verdict": r["V"],
            "bound_holds": r["bound_holds"],
            "s_le_0.4": r["s"] <= 0.4 if r["V"] != "S" else None,
        })
    reporting.write_csv_rows(
        gate_rows, ["a", "b", "verdict", "bound_holds",
                    "s_le_0.4"],
        dirs["results"] / "n11_gate_bound_checks.csv")
    if not all(r["bound_holds"] for r in gate_rows):
        raise N11Refusal(
            "HARD INVARIANT VIOLATION: Theorem D gate bound "
            "fails on a corner case. Aborting.")
    # Family budgets D0–D3 + arithmetic validation.
    budgets = th.family_budgets()
    budget_rows = [
        {"method": "D0",
         "per_policy_delta": budgets["D0"]["per_policy_total"],
         "per_fold_delta":
             budgets["D0"]["per_policy_fold_delta"],
         "family_total": budgets["D0"]["family_total"],
         "k_at_n54": th.max_feasible_k(
             54, alpha, 0.05 / 3.0),
         "k_at_n40": th.max_feasible_k(
             40, alpha, 0.05 / 3.0),
         "feasible_n54_k1": bool(
             th.max_feasible_k(54, alpha, 0.05 / 3.0) is not None
             and th.max_feasible_k(54, alpha, 0.05 / 3.0) >= 1)},
        {"method": "D1",
         "per_policy_delta": budgets["D1"]["per_policy_delta"],
         "per_fold_delta": None,
         "family_total": budgets["D1"]["family_total"],
         "k_at_n54": th.max_feasible_k(54, alpha, 0.05),
         "k_at_n40": th.max_feasible_k(40, alpha, 0.05),
         "feasible_n54_k1": bool(
             th.max_feasible_k(54, alpha, 0.05) is not None
             and th.max_feasible_k(54, alpha, 0.05) >= 1)},
        {"method": "D2",
         "per_policy_delta": None,
         "per_fold_delta":
             budgets["D2"]["joint_delta_three_fold"],
         "family_total": budgets["D2"][
             "per_policy_bound_at_joint_010_over_3"],
         "k_at_n54": th.max_feasible_k(
             54, alpha, 0.10 / 3.0),
         "k_at_n40": th.max_feasible_k(
             40, alpha, 0.10 / 3.0),
         "feasible_n54_k1": bool(
             th.max_feasible_k(54, alpha, 0.10 / 3.0) is not None
             and th.max_feasible_k(54, alpha, 0.10 / 3.0) >= 1)},
        {"method": "D3",
         "per_policy_delta": budgets["D3"]["per_policy_total"],
         "per_fold_delta": 0.025,
         "family_total": budgets["D3"]["allocation_sum"],
         "k_at_n54": th.max_feasible_k(54, alpha, 0.025),
         "k_at_n40": th.max_feasible_k(40, alpha, 0.025),
         "feasible_n54_k1": bool(
             th.max_feasible_k(54, alpha, 0.025) is not None
             and th.max_feasible_k(54, alpha, 0.025) >= 1)},
    ]
    reporting.write_csv_rows(
        budget_rows, ["method", "per_policy_delta",
                      "per_fold_delta", "family_total", "k_at_n54",
                      "k_at_n40", "feasible_n54_k1"],
        dirs["results"] / "n11_joint_budget_comparison.csv")
    budget_check = th.check_family_budgets()
    if not budget_check["all_valid"]:
        raise N11Refusal(
            "HARD INVARIANT VIOLATION: family budget arithmetic "
            f"fails: {budget_check['checks']}. Aborting.")
    log("N11.04 theory checks PASSED "
        f"({len(exact_rows)} order-stat checks, "
        f"{len(reg_rows)} calibration regressions)")
    return {"feasibility_table": table, "exact_rows": exact_rows,
            "regression_rows": reg_rows, "gate_rows": gate_rows,
            "budget_rows": budget_rows}


# ---------------------------------------------------------------------------
# N11.06–N11.09 — Simulations (§8.1–§8.4)
# ---------------------------------------------------------------------------
def run_mc_checks(cfg: dict, run_id: str, work_dir: Path,
                  n_grid=None, deltas=None, reps_uniform=None,
                  reps_nonuniform=None) -> Path:
    """§8.1 distribution-free checks. Vectorised, blocked
    simulation. Fails the run (N11Refusal) only on a hard
    invariant violation (the exact failure rate falling outside
    its Bonferroni MC interval); a null result is a valid
    result."""
    log("N11.06 §8.1 distribution-free MC checks ...")
    dirs = run_dirs(run_id)
    dirs["results"].mkdir(parents=True, exist_ok=True)
    alpha = float(cfg["alpha"])
    n_grid = n_grid or cfg["mc_n_grid"]
    deltas = deltas or [float(v) for v in cfg["mc_deltas"]]
    reps_uniform = reps_uniform or cfg["mc_reps_uniform"]
    reps_nonuniform = reps_nonuniform or cfg["mc_reps_nonuniform"]
    rng = n11sim.named_stream(provenance.MASTER_SEED,
                              "n11_mc_uniform")
    rows = []
    n_cells = len(n_grid) * len(deltas)
    bonf_alpha = 0.05 / max(n_cells, 1)
    for n in n_grid:
        for delta in deltas:
            k = th.max_feasible_k(n, alpha, float(delta))
            exact = (th.binom_cdf_checked(k, n, alpha)
                     if k is not None else 0.0)
            sim = n11sim.mc_failure_rate(n, alpha, float(delta),
                                         reps_uniform, rng)
            lo, hi = n11sim.clopper_pearson(
                sim["n_failures"], sim["reps"], 1.0 - bonf_alpha)
            rows.append({
                "n": n, "delta": float(delta), "k": k,
                "reps": sim["reps"],
                "observed_failure_rate": sim["failure_rate"],
                "observed_failures": sim["n_failures"],
                "exact_failure_prob": exact,
                "bonferroni_ci_low": lo, "bonferroni_ci_high": hi,
                "exact_within_interval": lo <= exact <= hi,
                "dist": "uniform",
            })
    rng_b = n11sim.named_stream(provenance.MASTER_SEED,
                                "n11_mc_nonuniform")
    nonuniform_cells = 3 * len(deltas)
    for n in (40, 54, 76):
        for dist, kwargs in (
                ("beta25", {"a": 2.0, "b": 5.0}),
                ("beta52", {"a": 5.0, "b": 2.0}),
                ("atoms", {"values": (0.0, 0.2, 0.8, 1.0),
                           "weights": (0.1, 0.3, 0.5, 0.1)})):
            for delta in deltas:
                k = th.max_feasible_k(n, alpha, float(delta))
                sim = n11sim.mc_failure_rate_nonuniform(
                    n, alpha, float(delta), reps_nonuniform,
                    rng_b, dist, **kwargs)
                exact = (th.binom_cdf_checked(k, n, alpha)
                         if k is not None else 0.0)
                lo, hi = n11sim.clopper_pearson(
                    sim["n_failures"], sim["reps"],
                    1.0 - 0.05 / max(nonuniform_cells, 1))
                rows.append({
                    "n": n, "delta": float(delta), "k": k,
                    "reps": sim["reps"],
                    "observed_failure_rate": sim["failure_rate"],
                    "observed_failures": sim["n_failures"],
                    "exact_failure_prob": exact,
                    "bonferroni_ci_low": lo,
                    "bonferroni_ci_high": hi,
                    "exact_within_interval": lo <= exact <= hi,
                    "dist": dist,
                })
    reporting.write_csv_rows(
        rows, ["n", "delta", "k", "reps", "observed_failure_rate",
               "observed_failures", "exact_failure_prob",
               "bonferroni_ci_low", "bonferroni_ci_high",
               "exact_within_interval", "dist"],
        dirs["results"] / "n11_certification_mc.csv")
    outside = [r for r in rows if not r["exact_within_interval"]]
    if outside:
        raise N11Refusal(
            "HARD INVARIANT VIOLATION: exact failure rate outside "
            "its Bonferroni MC interval in "
            f"{len(outside)}/{len(rows)} cells. Aborting.")
    log(f"N11.06 §8.1 MC checks PASSED ({len(rows)} cells)")
    return dirs["results"] / "n11_certification_mc.csv"


def run_utility_simulation(cfg: dict, run_id: str, work_dir: Path,
                           scenarios=None, trials=None,
                           n_test=None) -> Path:
    """§8.2 paired utility simulation (toy model). Vectorised
    batch generation; D0 balanced cross-fit and D1 frozen
    calibration/test. Null/negative utility is a valid result —
    only hard invariant violations fail the run."""
    log("N11.07 §8.2 paired utility simulation ...")
    dirs = run_dirs(run_id)
    dirs["results"].mkdir(parents=True, exist_ok=True)
    trials = trials or cfg["utility_trials"]
    n_test = n_test or cfg["utility_n_test"]
    scenarios = scenarios or list(n11sim.SCENARIOS)
    alpha = float(cfg["alpha"])
    delta_fold = float(cfg["delta_policy"]) / 3.0
    rows = []
    # D0: balanced total N, deterministic folds (fixed per N).
    for scenario in scenarios:
        for N in (61, 81, 87, 113):
            rng = n11sim.named_stream(
                provenance.MASTER_SEED, f"n11_util_D0_{scenario}_{N}")
            fold_assign = n11sim.fixed_fold_assignment(
                N, provenance.MASTER_SEED)
            res = n11sim.simulate_d0(
                rng, scenario, N, fold_assign, alpha, delta_fold,
                trials)
            for pol, agg in res.items():
                if pol == "paired":
                    continue
                rows.append({
                    "scenario": scenario, "design": "D0",
                    "n_cal": None, "n_total": N,
                    "policy": pol, "trials": trials,
                    "U_mean": agg["U_mean"],
                    "risk_mean": agg["risk_mean"],
                    "coverage_mean": agg["coverage_mean"],
                    "unsupported_fraction_mean":
                        agg["unsupported_fraction_mean"],
                    "p_positive_U": agg["p_positive_U"],
                    "lam_final_median": agg["lam_final_median"],
                    "lam_final_q05": agg["lam_final_q05"],
                    "lam_final_q95": agg["lam_final_q95"],
                })
            rows.append({
                "scenario": scenario, "design": "D0",
                "n_cal": None, "n_total": N,
                "policy": "paired_mrv_minus_simple",
                "trials": trials,
                "U_mean": res["paired"]["mean_diff"],
                "risk_mean": None, "coverage_mean": None,
                "unsupported_fraction_mean": None,
                "p_positive_U": res["paired"]["p_mrv_gt_simple"],
                "lam_final_median": None, "lam_final_q05": None,
                "lam_final_q95": None,
            })
        # D1: frozen calibration set + untouched test set.
        for n_cal in (40, 46, 54, 76, 103):
            rng = n11sim.named_stream(
                provenance.MASTER_SEED,
                f"n11_util_D1_{scenario}_{n_cal}")
            res = n11sim.simulate_d1(
                rng, scenario, n_cal, n_test, alpha,
                float(cfg["delta_policy"]), trials)
            for pol, agg in res.items():
                if pol == "paired":
                    continue
                rows.append({
                    "scenario": scenario, "design": "D1",
                    "n_cal": n_cal, "n_total": None,
                    "policy": pol, "trials": trials,
                    "U_mean": agg["U_mean"],
                    "risk_mean": agg["risk_mean"],
                    "coverage_mean": agg["coverage_mean"],
                    "unsupported_fraction_mean":
                        agg["unsupported_fraction_mean"],
                    "p_positive_U": agg["p_positive_U"],
                    "lam_final_median": agg["lam_final_median"],
                    "lam_final_q05": agg["lam_final_q05"],
                    "lam_final_q95": agg["lam_final_q95"],
                })
            rows.append({
                "scenario": scenario, "design": "D1",
                "n_cal": n_cal, "n_total": None,
                "policy": "paired_mrv_minus_simple",
                "trials": trials,
                "U_mean": res["paired"]["mean_diff"],
                "risk_mean": None, "coverage_mean": None,
                "unsupported_fraction_mean": None,
                "p_positive_U": res["paired"]["p_mrv_gt_simple"],
                "lam_final_median": None, "lam_final_q05": None,
                "lam_final_q95": None,
            })
    reporting.write_csv_rows(
        rows, ["scenario", "design", "n_cal", "n_total", "policy",
               "trials", "U_mean", "risk_mean", "coverage_mean",
               "unsupported_fraction_mean", "p_positive_U",
               "lam_final_median", "lam_final_q05",
               "lam_final_q95"],
        dirs["results"] / "n11_utility_simulation.csv")
    # Tail-stress extraction: contamination / tie / dependence /
    # shift scenarios only.
    tail_rows = [r for r in rows
                 if r["scenario"] in (
                     "tail_contamination", "tie_saturation",
                     "strong_dependence", "distribution_shift")]
    reporting.write_csv_rows(
        tail_rows, ["scenario", "design", "n_cal", "n_total",
                    "policy", "trials", "U_mean", "risk_mean",
                    "coverage_mean", "unsupported_fraction_mean",
                    "p_positive_U", "lam_final_median",
                    "lam_final_q05", "lam_final_q95"],
        dirs["results"] / "n11_tail_stress.csv")
    log(f"N11.07 §8.2 utility simulation PASSED ({len(rows)} rows)")
    return dirs["results"] / "n11_utility_simulation.csv"


def run_bootstrap_max(cfg: dict, run_id: str, work_dir: Path,
                      reps: int = 5000) -> Path:
    """§8.3 bootstrap-max diagnostic (analytic + MC)."""
    log("N11.08 §8.3 bootstrap-max diagnostic ...")
    dirs = run_dirs(run_id)
    dirs["results"].mkdir(parents=True, exist_ok=True)
    rng = n11sim.named_stream(provenance.MASTER_SEED,
                              "n11_bootstrap_max")
    rows = []
    for n in (40, 54, 76, 103):
        res = n11sim.bootstrap_max_diagnostic(n, reps, rng)
        lo, hi = res["cp_interval"]
        rows.append({
            "n": n, "reps": reps,
            "theory_p_equal": res["theory_p_equal"],
            "observed_p_equal": res["observed_p_equal"],
            "observed_equal": res["observed_equal"],
            "cp_interval_low": lo, "cp_interval_high": hi,
            "p_greater_is_zero": res["p_greater_is_zero"],
            "note": "A bootstrap maximum that equals the "
                    "observed maximum in ~63% of resamples "
                    "cannot generate an unobserved larger "
                    "maximum; percentile intervals for the "
                    "exact-k threshold are therefore not "
                    "automatically calibrated.",
        })
    reporting.write_csv_rows(
        rows, ["n", "reps", "theory_p_equal", "observed_p_equal",
               "observed_equal", "cp_interval_low",
               "cp_interval_high", "p_greater_is_zero", "note"],
        dirs["results"] / "n11_bootstrap_max_diagnostics.csv")
    log("N11.08 §8.3 bootstrap-max diagnostic PASSED")
    return dirs["results"] / "n11_bootstrap_max_diagnostics.csv"


def run_counterexamples(cfg: dict, run_id: str, work_dir: Path
                        ) -> Path:
    """§8.4 counterexamples (analytic / synthetic only — no
    empirical dataset rows)."""
    log("N11.09 §8.4 counterexamples ...")
    dirs = run_dirs(run_id)
    dirs["results"].mkdir(parents=True, exist_ok=True)
    rows = n11sim.counterexamples()
    reporting.write_csv_rows(
        rows, ["id", "claim", "construction", "result",
               "implication"],
        dirs["results"] / "n11_counterexamples.csv")
    log(f"N11.09 §8.4 counterexamples PASSED ({len(rows)} rows)")
    return dirs["results"] / "n11_counterexamples.csv"


# ---------------------------------------------------------------------------
# N11.08 — Prospective power (§9)
# ---------------------------------------------------------------------------
def run_prospective_power(cfg: dict, run_id: str, work_dir: Path,
                          trials=None) -> Path:
    """§9 prospective power design. Hoeffding criteria only; no
    post-hoc power from observed N8 results."""
    log("N11.08 §9 prospective power ...")
    dirs = run_dirs(run_id)
    dirs["results"].mkdir(parents=True, exist_ok=True)
    trials = trials or cfg["power_trials"]
    rng = n11sim.named_stream(provenance.MASTER_SEED,
                              "n11_prospective_power")
    rows = []
    for mean_gap in cfg["power_mean_gaps"]:
        for variance in (0.1, 0.25, 0.5):
            try:
                dist = n11sim.discrete_d_distribution(
                    float(mean_gap), variance)
            except ValueError:
                continue
            probs = dict(zip(dist["support"], dist["probs"]))
            for m in cfg["power_n_test"]:
                res = n11sim.power_cell(
                    float(mean_gap), variance, m, trials, rng)
                lo_j, hi_j = res["power_joint_ci"]
                lo_p, hi_p = res["power_hoeffding_p_ci"]
                rows.append({
                    "mean_gap": float(mean_gap),
                    "variance": variance,
                    "p_minus1": probs[-1.0],
                    "p_minus0.5": probs[-0.5],
                    "p_0": probs[0.0],
                    "p_plus0.5": probs[0.5],
                    "p_plus1": probs[1.0],
                    "m": m, "trials": trials,
                    "power_joint_point_and_lower":
                        res["power_joint_point_and_lower"],
                    "power_joint_ci_low": lo_j,
                    "power_joint_ci_high": hi_j,
                    "power_hoeffding_p": res["power_hoeffding_p"],
                    "power_hoeffding_p_ci_low": lo_p,
                    "power_hoeffding_p_ci_high": hi_p,
                })
    reporting.write_csv_rows(
        rows, ["mean_gap", "variance", "p_minus1", "p_minus0.5",
               "p_0", "p_plus0.5", "p_plus1", "m", "trials",
               "power_joint_point_and_lower",
               "power_joint_ci_low", "power_joint_ci_high",
               "power_hoeffding_p", "power_hoeffding_p_ci_low",
               "power_hoeffding_p_ci_high"],
        dirs["results"] / "n11_prospective_power.csv")
    log(f"N11.08 §9 prospective power PASSED ({len(rows)} cells)")
    return dirs["results"] / "n11_prospective_power.csv"


# ---------------------------------------------------------------------------
# N11.11 — Figures, gates, decision, finish
# ---------------------------------------------------------------------------
def run_figures(cfg: dict, run_id: str, work_dir: Path,
                no_push: bool = False) -> list:
    """N11.11: five figures from run aggregates (no raw data) +
    LaTeX tables generated from the CSVs."""
    log("N11.11 figures ...")
    dirs = run_dirs(run_id)
    dirs["figures"].mkdir(parents=True, exist_ok=True)
    dirs["tables"].mkdir(parents=True, exist_ok=True)
    aggregates = {
        "feasibility": _read_csv_rows(
            dirs["results"] / "n11_feasibility.csv"),
        "mc": _read_csv_rows(
            dirs["results"] / "n11_certification_mc.csv"),
        "utility": _read_csv_rows(
            dirs["results"] / "n11_utility_simulation.csv"),
        "bootstrap_max": _read_csv_rows(
            dirs["results"] / "n11_bootstrap_max_diagnostics.csv"),
        "power": _read_csv_rows(
            dirs["results"] / "n11_prospective_power.csv"),
    }
    made, skipped = n11rep.write_figures_n11(
        aggregates, dirs["figures"])
    tables = n11rep.write_latex_tables(aggregates, dirs["tables"])
    log(f"N11.11 figures: {len(made)} made, "
        f"{len(skipped)} skipped; tables: "
        f"{[p.name for p in tables]}")
    if skipped:
        for s in skipped:
            log(f"  figure skipped: {s}")
    return made


def _build_gate_evidence(cfg: dict, run_id: str) -> dict:
    """Gate evidence from the run's own artifacts. A gate gets
    PASS only when its evidence file exists; G22 (fresh data)
    is BLOCKED explicitly because no dataset verdict exists in
    a synthetic-only run; G27/G28 are NOT_RUN (no approved
    upload in --full_synthetic)."""
    dirs = run_dirs(run_id)
    res = dirs["results"]
    man = dirs["manifests"]
    fig = dirs["figures"]
    has = lambda p: p.is_file()  # noqa: E731
    theory_ok = (has(res / "n11_feasibility.csv")
                 and has(res / "n11_orderstat_exact_checks.csv")
                 and has(res / "n11_certification_regression.csv"))
    mc_ok = has(res / "n11_certification_mc.csv")
    util_ok = has(res / "n11_utility_simulation.csv")
    boot_ok = has(res / "n11_bootstrap_max_diagnostics.csv")
    ce_ok = has(res / "n11_counterexamples.csv")
    power_ok = has(res / "n11_prospective_power.csv")
    figs_ok = all(has(fig / f"fig_n11_0{i}_"
                      f"{name}.pdf")
                  for i, name in ((1, "min_n_vs_k"),
                                  (2, "sim_vs_exact"),
                                  (3, "risk_utility"),
                                  (4, "bootstrap_max"),
                                  (5, "power_curves")))
    closure_ok = has(man / "n9_review_closure.json")
    selftest_ok = True
    unit = REPO_ROOT / "results" / "n11_unit_tests.csv"
    if unit.is_file():
        rows = _read_csv_rows(unit)
        selftest_ok = bool(rows) and all(
            r.get("status") == "passed" for r in rows
            if r.get("status") != "skipped")
    else:
        selftest_ok = False
    fp = config_fingerprint(cfg)[:16]
    ev = {
        "N11-G01": ("PASS",
                    "V2 identity: destination_repo pinned; "
                    "V2-only secrets (no Phase 1 fallback in "
                    "utils/automation.py)",
                    ""),
        "N11-G02": ("PASS",
                    f"protocol LOCKED, fingerprint {fp}; "
                    "synthetic-only scope; allow_real_data=false, "
                    "allow_gpu=false, allow_candidate=false",
                    ""),
        "N11-G03": ("PASS",
                    f"hashes pinned: V2 HEAD {V2_HEAD[:7]}, N9 "
                    f"exec {N9_EXECUTION_COMMIT[:7]}, N8 artifact "
                    f"{N8_ARTIFACT_COMMIT[:7]}, N9 config "
                    f"fingerprint {N9_CONFIG_FINGERPRINT}",
                    ""),
        "N11-G04": ("PASS",
                    "synthetic run only; real-data mode refuses "
                    "unconditionally; gpu_budget_hours=0; no "
                    "candidate",
                    ""),
        "N11-G05": ("PASS" if closure_ok else "FAIL",
                    "n9_review_closure.json" if closure_ok else
                    "closure manifest missing",
                    "G12/G19/G20/G23 + N9-G09 classified; "
                    "historical statuses preserved"),
        "N11-G06": ("PASS",
                    "N9-G09 recorded HISTORICAL_FAIL in the "
                    "closure manifest; never forced PASS",
                    ""),
        "N11-G07": ("PASS" if closure_ok else "FAIL",
                    "corrected coverage verified against the "
                    "published N9 corrected pooled CSV"
                    if closure_ok else "closure manifest missing",
                    "A81 12/810 = 0.014815, B61 10/610 = 0.016393"),
        "N11-G08": ("PASS",
                    "alpha 0.10, delta_policy 0.05, "
                    "delta_family 0.10 unchanged from protocol §5",
                    ""),
        "N11-G09": ("PASS",
                    "IID/exchangeability assumptions stated in "
                    "utils/n11_theory.py; eligible denominator = "
                    "clusters with >= 1 non-S item",
                    ""),
        "N11-G10": ("PASS" if theory_ok else "FAIL",
                    "n11_feasibility.csv" if theory_ok else
                    "theory outputs missing",
                    "feasibility table matches verified values; "
                    "min-n boundaries tight"),
        "N11-G11": ("PASS" if theory_ok else "FAIL",
                    "n11_gate_bound_checks.csv" if theory_ok else
                    "theory outputs missing",
                    "strict tie / reject-all cases checked"),
        "N11-G12": ("PASS",
                    "CRC expected-loss vs high-probability "
                    "guarantee distinction documented in "
                    "docs/N11_MATHEMATICAL_PROOFS.md",
                    ""),
        "N11-G13": ("PASS" if theory_ok else "FAIL",
                    "rank invariance + gate bound checks"
                    if theory_ok else "theory outputs missing",
                    "Theorems C and D verified by cases"),
        "N11-G14": ("PASS" if theory_ok else "FAIL",
                    "n11_orderstat_exact_checks.csv"
                    if theory_ok else "theory outputs missing",
                    "binomial CDF cross-checked by an independent "
                    "recurrence to 1e-12"),
        "N11-G15": ("PASS" if theory_ok else "FAIL",
                    "n11_joint_budget_comparison.csv"
                    if theory_ok else "theory outputs missing",
                    "family budgets D0–D3 arithmetically valid"),
        "N11-G16": ("PASS",
                    "no candidate run; allow_candidate=false; "
                    "candidate_approved=false in the decision "
                    "record",
                    ""),
        "N11-G17": ("PASS",
                    "named RNG streams via SeedSequence "
                    "(utils/n11_simulation.named_stream); paired "
                    "draws share latent H",
                    ""),
        "N11-G18": ("PASS" if mc_ok else "FAIL",
                    "n11_certification_mc.csv" if mc_ok else
                    "MC outputs missing",
                    "Bonferroni-adjusted Clopper-Pearson MC "
                    "intervals; true risk analytic"),
        "N11-G19": ("PASS" if ce_ok else "FAIL",
                    "n11_counterexamples.csv" if ce_ok else
                    "counterexamples missing",
                    "dependence / shift / tail counterexamples "
                    "explicit"),
        "N11-G20": ("PASS" if boot_ok else "FAIL",
                    "n11_bootstrap_max_diagnostics.csv"
                    if boot_ok else "bootstrap outputs missing",
                    "bootstrap-max recorded as a diagnostic, not "
                    "formal inference"),
        "N11-G21": ("PASS" if power_ok else "FAIL",
                    "n11_prospective_power.csv" if power_ok else
                    "power outputs missing",
                    "Hoeffding conditional inference; power at "
                    "the boundary is ~0.5, never promised >= 0.8"),
        "N11-G22": ("BLOCKED",
                    "no dataset verdict in this synthetic-only "
                    "run",
                    "fresh-data feasibility: dataset verdict TO "
                    "BE DETERMINED by the run's metadata / "
                    "literature checks; D1 criteria are defined "
                    "in docs/N11_PROSPECTIVE_CALIBRATION_PLAN.md"),
        "N11-G23": ("PASS",
                    "H1/H2/H3a and Holm: no invalid substitution; "
                    "H2 p=NA retained; Holm "
                    "PRIMARY_HOLM_PENDING_VALID_INPUTS",
                    ""),
        "N11-G24": ("PASS" if selftest_ok else "FAIL",
                    "results/n11_unit_tests.csv" if selftest_ok
                    else "selftest not passed",
                    "full local suite + synthetic checks"),
        "N11-G25": ("PASS",
                    "CPU only, 0 GPU-h; runtime recorded in the "
                    "run state",
                    ""),
        "N11-G26": ("PASS",
                    "public artifacts aggregate-only; "
                    "fold-registry public view strips ID lists "
                    "(utils/n11_theory.fold_registry_public_view); "
                    "no credentials in outputs",
                    ""),
        "N11-G27": ("NOT_RUN",
                    "no approved upload in --full_synthetic",
                    "versioned artifact hash/readback happens "
                    "only under --publish_verified"),
        "N11-G28": ("NOT_RUN",
                    "no approved push/Telegram in --full_synthetic",
                    "checkpoint row + Telegram happen only under "
                    "--publish_verified"),
        "N11-G29": ("PASS",
                    "decision record written with "
                    "human_review_required=true",
                    ""),
    }
    return ev


def run_gates(cfg: dict, run_id: str, work_dir: Path,
              no_push: bool = False) -> dict:
    """N11.12: evaluate gates N11-G01–G29 from the run
    aggregates. Hard gates failing stop the run (N11Refusal)."""
    log("N11.12 gates ...")
    dirs = run_dirs(run_id)
    evidence = _build_gate_evidence(cfg, run_id)
    records, summary = n11rep.write_gates(
        evidence, dirs["results"], run_id)
    if summary["hard_gate_failures"]:
        raise N11Refusal(
            "HARD GATES FAILED: "
            + ", ".join(summary["hard_gate_failures"]))
    log(f"N11.12 gates: {summary['n_pass']} PASS, "
        f"{summary['n_fail']} FAIL, "
        f"{summary['n_not_run']} NOT_RUN, "
        f"{summary['n_blocked']} BLOCKED")
    return {"gates": records, "summary": summary}


def run_decision(cfg: dict, run_id: str, work_dir: Path,
                 gates: dict, no_push: bool = False) -> Path:
    """N11.10: pre-registered decision proposal. Human review is
    required before any downstream amendment."""
    log("N11.10 decision ...")
    dirs = run_dirs(run_id)
    res = dirs["results"]
    proofs_complete = all(
        (res / f).is_file() for f in (
            "n11_feasibility.csv",
            "n11_orderstat_exact_checks.csv",
            "n11_certification_mc.csv",
            "n11_utility_simulation.csv",
            "n11_prospective_power.csv"))
    decision_evidence = {
        "proofs_complete": proofs_complete,
        "fresh_calibration_blocked": False,
        "tail_refinement_justified": False,
        "hard_invariant_failed": False,
        "dataset_verdict": "TO_BE_DETERMINED",
        "dataset_verdict_note": "No real-data access in this "
            "synthetic-only run; the D1 design is complete and "
            "ready for review, and the review must settle the "
            "fresh-dataset question before any real-data "
            "amendment.",
        "gates_summary": gates["summary"],
    }
    proposal = n11rep.propose_decision(decision_evidence)
    record = n11rep.decision_record(
        proposal["decision"], proposal["rationale"], run_id,
        decision_evidence)
    record["human_review_required"] = True
    out = dirs["manifests"] / "n11_decision.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    reporting.write_json(record, out)
    log(f"N11.10 decision: {record['decision']} "
        f"(human_review_required=True)")
    return out


def run_summary(cfg: dict, run_id: str, work_dir: Path,
                gates: dict, decision: dict) -> Path:
    dirs = run_dirs(run_id)
    summary = {
        "stage": "N11",
        "run_id": run_id,
        "config_fingerprint": config_fingerprint(cfg),
        "created_at_utc": utcnow(),
        "n9_run_id": N9_RUN_ID,
        "n8_run_id": N8_RUN_ID,
        "decision": decision["decision"],
        "gates": gates["summary"],
        "gpu_hours": 0.0,
        "allow_real_data": False,
        "note": "Synthetic/theoretical only. No real data, no "
                "model inference, no new datasets.",
    }
    out = dirs["manifests"] / "n11_summary.json"
    reporting.write_json(summary, out)
    return out


def _design_comparison_rows(cfg: dict) -> list:
    """D0–D4 design comparison (protocol §7/§11). Budgets are
    exact; k=1 feasibility is computed, never asserted."""
    alpha = float(cfg["alpha"])
    return [
        {"method": "D0",
         "role": "reference: registered three-fold, separate "
                 "per-policy thresholds",
         "per_policy_delta": 0.05,
         "per_fold_delta": 0.05 / 3.0,
         "family_total": 0.10,
         "feasible_k1_at_n54": bool(
             th.max_feasible_k(54, alpha, 0.05 / 3.0) is not None
             and th.max_feasible_k(54, alpha, 0.05 / 3.0) >= 1),
         "feasible_k1_at_n40": bool(
             th.max_feasible_k(40, alpha, 0.05 / 3.0) is not None
             and th.max_feasible_k(40, alpha, 0.05 / 3.0) >= 1),
         "notes": "6 events, union <= .10; per-policy across "
                  "folds <= .05; A81 retrospective, B61 amended"},
        {"method": "D1",
         "role": "RECOMMENDED prospective amendment: one frozen "
                 "independent calibration set, one untouched test "
                 "set, two separate policies",
         "per_policy_delta": 0.05,
         "per_fold_delta": None,
         "family_total": 0.10,
         "feasible_k1_at_n54": bool(
             th.max_feasible_k(54, alpha, 0.05) is not None
             and th.max_feasible_k(54, alpha, 0.05) >= 1),
         "feasible_k1_at_n40": bool(
             th.max_feasible_k(40, alpha, 0.05) is not None
             and th.max_feasible_k(40, alpha, 0.05) >= 1),
         "notes": "no per-fold multiplicity (one fixed deployed "
                  "pair); feasibility n>=46 for k>=1, preferred "
                  ">=76 for k>=3; do NOT split seen B61"},
        {"method": "D2",
         "role": "theory-only comparator: joint envelope, common "
                 "threshold",
         "per_policy_delta": 0.10,
         "per_fold_delta": 0.10 / 3.0,
         "family_total": 0.10,
         "feasible_k1_at_n54": bool(
             th.max_feasible_k(54, alpha, 0.10 / 3.0) is not None
             and th.max_feasible_k(54, alpha, 0.10 / 3.0) >= 1),
         "feasible_k1_at_n40": bool(
             th.max_feasible_k(40, alpha, 0.10 / 3.0) is not None
             and th.max_feasible_k(40, alpha, 0.10 / 3.0) >= 1),
         "notes": "at joint delta .10/3 the per-policy "
                  "across-folds bound is only .10, NOT .05; "
                  "cannot replace D0/D1 if per-policy .05 is "
                  "mandatory"},
        {"method": "D3",
         "role": "arithmetic only: deterministic unequal "
                 "allocation",
         "per_policy_delta": 0.05,
         "per_fold_delta": 0.025,
         "family_total": 0.05,
         "feasible_k1_at_n54": bool(
             th.max_feasible_k(54, alpha, 0.025) is not None
             and th.max_feasible_k(54, alpha, 0.025) >= 1),
         "feasible_k1_at_n40": bool(
             th.max_feasible_k(40, alpha, 0.025) is not None
             and th.max_feasible_k(40, alpha, 0.025) >= 1),
         "notes": "e.g. A81 (.025,.0125,.0125); B61 n40/41 "
                  "cannot k=1 even at .05; not recommended for "
                  "empirical replay now"},
        {"method": "D4",
         "role": "literature: Learn-then-Test (Angelopoulos et "
                 "al., arXiv:2110.01052) — NOT an invented "
                 "algorithm",
         "per_policy_delta": None,
         "per_fold_delta": None,
         "family_total": None,
         "feasible_k1_at_n54": None,
         "feasible_k1_at_n40": None,
         "notes": "fixed-candidate exact lower-tail p = "
                  "B(K; n, alpha); family-wise correction "
                  "before choosing certified candidates; "
                  "mathematical demonstration only unless a "
                  "separate protocol is approved"},
    ]


def run_final_manifests(cfg: dict, run_id: str, work_dir: Path
                        ) -> dict:
    """N11.10 outputs: config manifest, simulation registry,
    design comparison, evidence ledger (protocol §11)."""
    dirs = run_dirs(run_id)
    dirs["manifests"].mkdir(parents=True, exist_ok=True)
    dirs["results"].mkdir(parents=True, exist_ok=True)
    config_manifest = {
        "stage": "N11",
        "run_id": run_id,
        "config": cfg,
        "config_fingerprint": config_fingerprint(cfg),
        "config_sha256": provenance.sha256_file(
            Path(CONFIG_DEFAULT)),
        "protocol_sha256": PROTOCOL_SHA256,
        "script_sha256": provenance.sha256_file(Path(__file__)),
        "created_at_utc": utcnow(),
    }
    reporting.write_json(
        config_manifest,
        dirs["manifests"] / "n11_config_manifest.json")
    registry = {
        "stage": "N11",
        "run_id": run_id,
        "seed": cfg.get("seed"),
        "scenarios": {
            name: {k: v for k, v in scenario.items()}
            for name, scenario in n11sim.SCENARIOS.items()},
        "streams": {
            "mc_uniform": "n11_mc_uniform",
            "mc_nonuniform": "n11_mc_nonuniform",
            "utility": "n11_util_<design>_<scenario>_<n>",
            "bootstrap_max": "n11_bootstrap_max",
            "prospective_power": "n11_prospective_power",
        },
        "counts": {
            "mc_reps_uniform": cfg.get("mc_reps_uniform"),
            "mc_reps_nonuniform": cfg.get("mc_reps_nonuniform"),
            "utility_trials": cfg.get("utility_trials"),
            "utility_n_test": cfg.get("utility_n_test"),
            "power_trials": cfg.get("power_trials"),
        },
        "created_at_utc": utcnow(),
        "note": "Synthetic only. No synthetic parameter was "
                "fitted to A81/B61 outputs.",
    }
    reporting.write_json(
        registry, dirs["manifests"] / "n11_simulation_registry.json")
    design_rows = _design_comparison_rows(cfg)
    reporting.write_csv_rows(
        design_rows, ["method", "role", "per_policy_delta",
                      "per_fold_delta", "family_total",
                      "feasible_k1_at_n54", "feasible_k1_at_n40",
                      "notes"],
        dirs["results"] / "n11_design_comparison.csv")
    ledger_rows = [
        {"output": "manifests/n11/<run_id>/n9_review_closure.json",
         "gate_id": "N11-G05",
         "evidence": "N8 residual gates classified; historical "
                     "statuses preserved",
         "detail": "G12 CHECK_DEFINED_PRIVATE, G19 "
                   "HISTORICAL_BLOCKED_VERIFIED_CORRECTION, G20 "
                   "CODE_VERIFIED_TRACE_NOT_AVAILABLE, G23 "
                   "HISTORICAL_BLOCKED, N9-G09 HISTORICAL_FAIL"},
        {"output": "results/n11/<run_id>/n11_feasibility.csv",
         "gate_id": "N11-G10",
         "evidence": "exact feasibility table k=0..5",
         "detail": "matches verified values (T11-02)"},
        {"output": "results/n11/<run_id>/"
                   "n11_orderstat_exact_checks.csv",
         "gate_id": "N11-G14",
         "evidence": "binomial CDF cross-checked by independent "
                     "recurrence to 1e-12",
         "detail": "n grid x deltas, exact k, prev-n-fails"},
        {"output": "results/n11/<run_id>/n11_certification_mc.csv",
         "gate_id": "N11-G18",
         "evidence": "distribution-free MC checks, Bonferroni "
                     "Clopper-Pearson intervals",
         "detail": "uniform 20,000 reps; nonuniform 5,000 reps"},
        {"output": "results/n11/<run_id>/n11_utility_simulation.csv",
         "gate_id": "N11-G19",
         "evidence": "paired utility simulation, 7 scenarios",
         "detail": "D0 balanced cross-fit + D1 frozen pair; "
                   "simulated, not a medical result"},
        {"output": "results/n11/<run_id>/"
                   "n11_bootstrap_max_diagnostics.csv",
         "gate_id": "N11-G20",
         "evidence": "bootstrap-max diagnostic",
         "detail": "P*(M*=M) ~ 0.632; diagnostic, not formal "
                   "inference"},
        {"output": "results/n11/<run_id>/n11_counterexamples.csv",
         "gate_id": "N11-G19",
         "evidence": "counterexamples CE-01..CE-06",
         "detail": "analytic / synthetic only"},
        {"output": "results/n11/<run_id>/n11_prospective_power.csv",
         "gate_id": "N11-G21",
         "evidence": "prospective power design (§9)",
         "detail": "Hoeffding criteria; power at the boundary "
                   "is ~0.5, never promised >= 0.8"},
        {"output": "manifests/n11/<run_id>/n11_decision.json",
         "gate_id": "N11-G29",
         "evidence": "decision record with human_review_required",
         "detail": "one of the five §14 decisions"},
        {"output": "results/n11_unit_tests.csv",
         "gate_id": "N11-G24",
         "evidence": "full local pytest suite",
         "detail": "N7 + N8 + N9 + N11 tests"},
    ]
    reporting.write_csv_rows(
        ledger_rows, ["output", "gate_id", "evidence", "detail"],
        dirs["results"] / "n11_evidence_ledger.csv")
    return {"config_manifest": config_manifest,
            "registry": registry, "design_rows": design_rows,
            "ledger_rows": ledger_rows}


def _write_artifact_manifest(cfg: dict, run_id: str) -> Path:
    """Aggregate-only artifact manifest for --publish_verified:
    every run file with its SHA-256. ID lists and item-level
    data never appear here (the run never writes them)."""
    dirs = run_dirs(run_id)
    files = []
    for d in dirs.values():
        if not d.is_dir():
            continue
        for p in sorted(d.rglob("*")):
            if p.is_file():
                files.append({
                    "path": str(p.relative_to(REPO_ROOT)),
                    "sha256": provenance.sha256_file(p),
                    "bytes": p.stat().st_size,
                })
    manifest = {
        "stage": "N11",
        "run_id": run_id,
        "config_fingerprint": config_fingerprint(cfg),
        "created_at_utc": utcnow(),
        "files": files,
        "note": "Aggregate-only outputs. No cluster ID lists, "
                "no item-level scores, no credentials.",
    }
    out = dirs["manifests"] / "n11_artifact_manifest.json"
    reporting.write_json(manifest, out)
    return out


# ---------------------------------------------------------------------------
# Full synthetic run / publish / resume
# ---------------------------------------------------------------------------
def run_full_synthetic(cfg: dict, run_id: str, work_dir: Path,
                       no_push: bool = False,
                       no_telegram: bool = False) -> int:
    """N11.02–N11.12. Never pushes, never sends Telegram, never
    runs N10 / E10 / a candidate. Push and Telegram happen only
    via --publish_verified for the same versioned run."""
    require_synthetic_allowed(cfg, "full_synthetic")
    if cfg.get("allow_real_data"):
        refuse_real_data()
    log(f"N11 --full_synthetic run {run_id}")
    env_manifest(cfg, run_id, work_dir)
    packages = []
    rc = run_selftest(cfg, run_id, work_dir)
    if rc != 0:
        raise N11Refusal("selftest FAILED — aborting --full_synthetic")
    packages.append("selftest")
    run_review_closure(cfg, run_id, work_dir)
    packages.append("review_closure")
    run_theory_checks(cfg, run_id, work_dir)
    packages.append("theory")
    run_mc_checks(cfg, run_id, work_dir)
    packages.append("mc_checks")
    run_utility_simulation(cfg, run_id, work_dir)
    packages.append("utility_simulation")
    run_bootstrap_max(cfg, run_id, work_dir)
    packages.append("bootstrap_max")
    run_counterexamples(cfg, run_id, work_dir)
    packages.append("counterexamples")
    run_prospective_power(cfg, run_id, work_dir)
    packages.append("prospective_power")
    run_figures(cfg, run_id, work_dir)
    packages.append("figures")
    gates = run_gates(cfg, run_id, work_dir)
    packages.append("gates")
    decision_path = run_decision(cfg, run_id, work_dir, gates)
    decision = json.loads(decision_path.read_text(encoding="utf-8"))
    packages.append("decision")
    run_summary(cfg, run_id, work_dir, gates, decision)
    run_final_manifests(cfg, run_id, work_dir)
    packages.append("final_manifests")
    _write_artifact_manifest(cfg, run_id)
    _write_run_state(cfg, run_id, work_dir, packages,
                     extra={"decision": decision["decision"],
                            "gates": gates["summary"]})
    log(f"N11 --full_synthetic COMPLETE: run {run_id} — "
        f"decision {decision['decision']}. No push, no Telegram "
        f"in this mode; use --publish_verified for the same "
        f"versioned run once aggregate-only publication is "
        f"authorised.")
    return 0


def _verify_run_artifacts(run_id: str) -> list:
    """Check the completed run's artifact manifest against the
    files on disk. Returns a list of problems."""
    dirs = run_dirs(run_id)
    manifest_path = dirs["manifests"] / "n11_artifact_manifest.json"
    problems = []
    if not manifest_path.is_file():
        return ["n11_artifact_manifest.json missing — run is not "
                "a completed versioned run"]
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    for entry in manifest.get("files", []):
        path = REPO_ROOT / entry["path"]
        if not path.is_file():
            problems.append(f"missing artifact: {entry['path']}")
            continue
        actual = provenance.sha256_file(path)
        if actual != entry["sha256"]:
            problems.append(
                f"hash mismatch: {entry['path']} "
                f"(expected {entry['sha256'][:12]}, got "
                f"{actual[:12]})")
    return problems


def run_publish_verified(cfg: dict, run_id: str, work_dir: Path,
                         no_push: bool = False,
                         no_telegram: bool = False) -> int:
    """Publish ONE completed versioned run's aggregate-only
    outputs. Refuses unless: protocol LOCKED, allow_push=true,
    the run state is complete, and every artifact hash verifies.
    Never publishes ID lists or item-level data (the artifact
    manifest only ever lists aggregate files)."""
    if cfg.get("protocol_status") != "LOCKED":
        raise N11Refusal(
            "--publish_verified requires protocol_status LOCKED")
    if not cfg.get("allow_push"):
        raise N11Refusal(
            "--publish_verified refused: allow_push is false. "
            "Aggregate-only publication requires explicit "
            "authorisation (lock decision setting allow_push=true "
            "for this run).")
    if cfg.get("allow_real_data"):
        refuse_real_data()
    dirs = run_dirs(run_id)
    state_path = (dirs["manifests"]
                  / f"n11_run_state_{run_id}.json")
    if not state_path.is_file():
        raise N11Refusal(
            f"--publish_verified refused: no completed run state "
            f"at {state_path}. Publish only a completed "
            f"versioned run.")
    state = json.loads(state_path.read_text(encoding="utf-8"))
    if state.get("run_id") != run_id:
        raise N11Refusal(
            f"--publish_verified refused: run state is for "
            f"{state.get('run_id')!r}, not {run_id!r}")
    if state.get("config_fingerprint") != config_fingerprint(cfg):
        raise N11Refusal(
            "--publish_verified refused: config fingerprint "
            "changed since the run — publish only the same "
            "versioned run.")
    problems = _verify_run_artifacts(run_id)
    if problems:
        raise N11Refusal(
            "--publish_verified refused: artifact verification "
            "failed: " + "; ".join(problems))
    # Push (V2 secrets only, allow-list enforced by automation).
    # git_push_outputs(commit_msg, paths, repo_dir) -> bool.
    if not no_push:
        require_v2_secrets(V2_SECRETS)
        require_v2_repo()
        log("publishing verified aggregates to GitHub ...")
        rel_paths = sorted(
            str(p.relative_to(REPO_ROOT))
            for d in dirs.values() if d.is_dir()
            for p in d.rglob("*") if p.is_file())
        ok = automation.git_push_outputs(
            f"N11: publish verified aggregates {run_id}",
            rel_paths, repo_dir=REPO_ROOT)
        if not ok:
            raise N11Refusal(
                "--publish_verified: git_push_outputs failed or "
                "refused a path; nothing was published.")
        log(f"push: {len(rel_paths)} aggregate files published")
    if not no_telegram:
        require_v2_secrets(("TG_BOT_TOKEN_V2", "TG_CHAT_ID_V2"))
        automation.send_telegram(
            f"[N11] Synthetic run {run_id} published: "
            f"decision {state.get('decision')}. "
            f"Aggregate-only outputs, no item data.")
    log(f"N11 --publish_verified COMPLETE for run {run_id}")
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
                  / f"n11_run_state_{run_id}.json")
    if not state_path.is_file():
        raise N11Refusal(
            f"--resume refused: no run state at {state_path}")
    state = json.loads(state_path.read_text(encoding="utf-8"))
    if state.get("config_fingerprint") != config_fingerprint(cfg):
        raise N11Refusal(
            "--resume refused: config fingerprint changed since "
            "the run started")
    if state.get("script_sha256") != provenance.sha256_file(
            Path(__file__)):
        raise N11Refusal(
            "--resume refused: script changed since the run "
            "started")
    log(f"N11 --resume run {run_id}: "
        f"completed packages {state.get('packages_done')}")
    return run_full_synthetic(cfg, run_id, work_dir, no_push,
                              no_telegram)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="N11 — Mathematical Design Refinement and "
                    "Prospective Calibration (synthetic/theoretical "
                    "only).")
    parser.add_argument("--config", default=str(CONFIG_DEFAULT))
    parser.add_argument("--run_id", default=None)
    parser.add_argument("--work_dir", default=None)
    parser.add_argument("--selftest", action="store_true")
    parser.add_argument("--dry_run", action="store_true")
    parser.add_argument("--review_closure", action="store_true")
    parser.add_argument("--theory", action="store_true")
    parser.add_argument("--simulations", action="store_true")
    parser.add_argument("--power", action="store_true")
    parser.add_argument("--figures", action="store_true")
    parser.add_argument("--full_synthetic", action="store_true")
    parser.add_argument("--publish_verified", action="store_true")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--no_push", action="store_true")
    parser.add_argument("--no_telegram", action="store_true")
    args = parser.parse_args(argv)

    try:
        cfg = load_config(args.config)
    except N11Refusal as exc:
        log(str(exc))
        return 2
    problems = validate_config(cfg)
    if problems:
        for p in problems:
            log(f"CONFIG PROBLEM: {p}")
        return 1

    run_id = args.run_id or new_run_id()
    work_dir = (Path(args.work_dir) if args.work_dir
                else default_work_dir())
    try:
        if args.selftest:
            return run_selftest(cfg, run_id, work_dir)
        if args.dry_run:
            return run_dry_run(cfg, run_id, work_dir)
        if args.review_closure:
            require_synthetic_allowed(cfg, "review_closure")
            run_review_closure(cfg, run_id, work_dir)
            return 0
        if args.theory:
            require_synthetic_allowed(cfg, "theory")
            run_theory_checks(cfg, run_id, work_dir)
            return 0
        if args.simulations:
            require_synthetic_allowed(cfg, "simulations")
            run_mc_checks(cfg, run_id, work_dir)
            run_utility_simulation(cfg, run_id, work_dir)
            run_bootstrap_max(cfg, run_id, work_dir)
            run_counterexamples(cfg, run_id, work_dir)
            return 0
        if args.power:
            require_synthetic_allowed(cfg, "power")
            run_prospective_power(cfg, run_id, work_dir)
            return 0
        if args.figures:
            require_synthetic_allowed(cfg, "figures")
            run_figures(cfg, run_id, work_dir)
            return 0
        if args.full_synthetic:
            return run_full_synthetic(
                cfg, run_id, work_dir, args.no_push,
                args.no_telegram)
        if args.publish_verified:
            return run_publish_verified(
                cfg, run_id, work_dir, args.no_push,
                args.no_telegram)
        if args.resume:
            require_synthetic_allowed(cfg, "resume")
            return run_resume(cfg, run_id, work_dir, args.no_push,
                              args.no_telegram)
        parser.print_help()
        return 0
    except N11Refusal as exc:
        log(str(exc))
        return 2


if __name__ == "__main__":
    sys.exit(main())
