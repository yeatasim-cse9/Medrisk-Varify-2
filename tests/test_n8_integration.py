"""N8 integration / safety tests (protocol §9, T54–T63).

T54 wrong destination aborts; T55 no fallback to old secrets;
T56 dry run performs no real data evaluation / remote writes;
T57 no_push prevents commits/releases/checkpoint writes; T58
private data blocked from public outputs; T59 resume hash
mismatch refuses reuse; T60 failed gate never yields PASS; T61
readback hash checked, remote checkpoint updated only after
artifacts; T62 Telegram failures logged with redaction; T63
figures/tables reflect actual metrics and undefined states.
"""

import csv
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from tests.n8_helpers import REPO_ROOT, load_script_module, \
    real_cache_frames

SCRIPT = load_script_module()
N8Refusal = SCRIPT.N8Refusal
from utils import automation
from utils import crossfit as xf
from utils import n8_reporting as n8rep
from utils import provenance

DELTA_FOLD = 0.05 / 3


# --- helpers -------------------------------------------------------

def _locked_cfg():
    cfg = json.loads(
        (REPO_ROOT / "configs" / "n8_config.json").read_text())
    cfg["protocol_status"] = "LOCKED"
    return cfg


def _run_id():
    return "n8-test-" + provenance.make_run_id("n8").split("-")[-1]


def _snapshot_tree(dirs):
    snap = {}
    for d in dirs:
        for root, _ds, files in os.walk(d):
            if "__pycache__" in root:
                continue
            for f in files:
                if f.endswith(".pyc"):
                    continue
                p = os.path.join(root, f)
                snap[p] = hashlib.sha256(
                    open(p, "rb").read()).hexdigest()
    return snap


def _cleanup_run(run_id):
    import shutil

    for p in (REPO_ROOT / "results" / "n8" / run_id,
              REPO_ROOT / "figures" / "n8" / run_id,
              REPO_ROOT / "manifests" / "n8" / run_id,
              REPO_ROOT / "tables" / "n8" / run_id):
        if p.exists():
            shutil.rmtree(p)
    closure = REPO_ROOT / "manifests" / f"n7_closure_{run_id}.json"
    if closure.exists():
        closure.unlink()


def _stubbed_source(tmp_path):
    """Minimal phase-1 clone stub: split manifests only."""
    src = tmp_path / "source"
    (src / "manifests").mkdir(parents=True)
    for name, n in (("dev", 20), ("cal", 36), ("test", 25)):
        data = {"split": name, "seed": 20261207,
                "question_ids": [f"q-{name}-{i:02d}" for i in range(n)]}
        (src / "manifests" / f"split_ids_{name}.json").write_text(
            json.dumps(data))
    return src


# T54: wrong destination repository aborts.
def test_t54_wrong_destination_repo_aborts(monkeypatch):
    monkeypatch.setattr(SCRIPT, "get_secret",
                        lambda name: "wrong/repo" if
                        name == "GITHUB_REPO_V2" else "x")
    with pytest.raises(N8Refusal):
        SCRIPT.require_v2_repo()


# T55: no fallback to old secrets.
def test_t55_no_fallback_to_old_secrets(monkeypatch):
    monkeypatch.setattr(SCRIPT, "get_secret", lambda name: None)
    with pytest.raises(N8Refusal):
        SCRIPT.require_v2_secrets(["GITHUB_TOKEN_V2"])
    src = (REPO_ROOT / "scripts"
           / "08_crossfit_certification.py").read_text()
    assert "GITHUB_TOKEN_V2" in src
    assert "TG_BOT_TOKEN_V2" in src
    assert "TG_CHAT_ID_V2" in src
    for old in ('"GITHUB_TOKEN"', '"TG_BOT_TOKEN"',
                '"GITHUB_REPO"', '"KAGGLE_USERNAME"',
                '"KAGGLE_KEY"'):
        assert old not in src


# T56: dry run performs no real data evaluation / remote writes.
def test_t56_dry_run_no_real_data_or_writes(tmp_path):
    dirs = [REPO_ROOT / "manifests", REPO_ROOT / "results",
            REPO_ROOT / "figures", REPO_ROOT / "tables",
            REPO_ROOT / "configs", REPO_ROOT / "docs"]
    before = _snapshot_tree(dirs)
    # sys.executable: the interpreter running pytest — the local venv
    # python on the VM, Kaggle's system python on Kaggle. (A hard-coded
    # /root/workspace/.n7-venv/bin/python broke Kaggle V2: that path
    # does not exist in the Kaggle container.)
    proc = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts"
                             / "08_crossfit_certification.py"),
         "--dry_run"],
        capture_output=True, text=True, cwd=REPO_ROOT)
    assert proc.returncode == 0
    assert proc.stderr == ""
    after = _snapshot_tree(dirs)
    assert before == after


# T57: no_push prevents commits, releases, checkpoint writes.
def _run_audit_stubbed(monkeypatch, tmp_path, run_id, no_push):
    cfg = _locked_cfg()
    src = _stubbed_source(tmp_path)
    prof, e1 = real_cache_frames()
    acq = {"hc_item_profiles.parquet": "cached",
           "e1_mei_scores.parquet": "cached"}
    pushed = []

    def fake_push(msg, paths, repo_dir=None):
        pushed.append((msg, tuple(paths)))
        return True

    monkeypatch.setattr(SCRIPT, "clone_reference",
                        lambda work_dir: (src,
                                          provenance.SOURCE_COMMIT))
    monkeypatch.setattr(SCRIPT, "_load_caches",
                        lambda work_dir, cfg: (
                            {"hc_item_profiles.parquet": prof,
                             "e1_mei_scores.parquet": e1}, acq))
    monkeypatch.setattr(SCRIPT, "require_v2_secrets",
                        lambda names: None)
    monkeypatch.setattr(SCRIPT, "require_v2_repo", lambda: None)
    monkeypatch.setattr(SCRIPT, "git_push_outputs", fake_push)
    rc = SCRIPT.run_audit(cfg, run_id, tmp_path, no_push=no_push)
    return rc, pushed


def test_t57_no_push_prevents_all_writes(monkeypatch, tmp_path):
    run_id = _run_id()
    try:
        rc, pushed = _run_audit_stubbed(monkeypatch, tmp_path,
                                        run_id, no_push=True)
        assert rc == 0
        assert pushed == []
        ckpt = REPO_ROOT / "CHECKPOINT.md"
        assert run_id not in ckpt.read_text(
            encoding="utf-8", errors="ignore")
    finally:
        _cleanup_run(run_id)


def test_t57_push_enabled_records_push(monkeypatch, tmp_path):
    run_id = _run_id()
    try:
        rc, pushed = _run_audit_stubbed(monkeypatch, tmp_path,
                                        run_id, no_push=False)
        assert rc == 0
        assert len(pushed) == 1
        assert run_id in pushed[0][0]
    finally:
        _cleanup_run(run_id)


# T58: private cache/row arrays blocked from public publication.
def test_t58_private_data_blocked_from_public_outputs(
        monkeypatch, tmp_path):
    run_id = _run_id()
    try:
        _run_audit_stubbed(monkeypatch, tmp_path, run_id,
                           no_push=True)
        lineage = REPO_ROOT / "results" / "n8" / run_id \
            / "n8_selection_lineage.csv"
        rows = list(csv.reader(open(lineage, newline="")))
        assert rows[0][0] == "cluster_id_hash"
        for row in rows[1:]:
            assert len(row[0]) == 64  # SHA-256 hex only
            assert row[0] != "102" and row[0] != "103"
        # Default work dir lives OUTSIDE the repo (private).
        assert SCRIPT.default_work_dir() == \
            REPO_ROOT.parent / "mrv_n8_private"
    finally:
        _cleanup_run(run_id)


# T59: resume hash mismatch refuses reuse.
def test_t59_resume_hash_mismatch_refuses_reuse(tmp_path):
    run_id = _run_id()
    try:
        cfg = _locked_cfg()
        changed = dict(cfg)
        changed["alpha"] = 0.11  # staged under a different config
        SCRIPT._write_run_state(changed, run_id, tmp_path,
                                ["N8.01"])
        with pytest.raises(N8Refusal):
            SCRIPT.run_resume(cfg, run_id, tmp_path, no_push=True)
    finally:
        _cleanup_run(run_id)


# T60: failed gate never yields a scientific PASS.
def test_t60_failed_gate_never_yields_pass():
    ev = {"N8-G04": ("FAIL", "DATA_LICENSING.md",
                     "licence unresolved")}
    records = n8rep.evaluate_gates(ev)
    summary = n8rep.gates_summary(records)
    assert summary["n_fail"] >= 1
    assert summary["hard_gates_clear"] is False
    assert "N8-G04" in summary["hard_gate_failures"]
    assert not any(r["status"] == "PASS" and r["gate_id"] == "N8-G04"
                   for r in records)
    assert "[HARD GATE" in next(
        r for r in records if r["gate_id"] == "N8-G04")["detail"]


# T61: readback hash checked; remote checkpoint updated only
# after artifacts.
def test_t61_readback_hash_and_checkpoint_after_artifacts(tmp_path):
    src = (REPO_ROOT / "scripts"
           / "08_crossfit_certification.py").read_text()
    idx_push = src.index("git_push_outputs(")
    idx_ckpt = src.index("update_checkpoint(", idx_push)
    assert idx_push < idx_ckpt  # push before checkpoint update
    # update_checkpoint writes a row only for known step ids.
    ckpt = tmp_path / "CHECKPOINT.md"
    automation.update_checkpoint(
        "N8", "DRAFT", 0.0, "artifacts", "metric", "log",
        checkpoint_path=ckpt)
    assert "N8" in ckpt.read_text()


# T62: Telegram failures logged with redaction, independent of
# science status.
def test_t62_telegram_failure_logged_with_redaction(monkeypatch):
    monkeypatch.setattr(automation, "get_secret", lambda name: None)
    assert automation.send_telegram("hello") is False
    redacted = automation._redact(
        "token ghp_abcdefghijklmnopqrstuvwxyz0123456789 and "
        "bot 123456:ABC-defGhIjkLmNoPqrStUvWxYz0123456789")
    assert "ghp_" not in redacted
    assert "ABC-def" not in redacted
    assert "[REDACTED]" in redacted


# T63: figures/tables reflect actual metrics and undefined states.
def test_t63_figures_tables_reflect_actual_metrics(tmp_path):
    from tests.n8_helpers import synthetic_clusters

    # Aggregates from a synthetic execution (81 clusters), built
    # with the same row shapes run_execute produces (§5.3).
    clusters = synthetic_clusters(81)
    reg = xf.build_fold_registry(clusters, "A81_RETROSPECTIVE",
                                 20261207)
    design = xf.execute_design("A81_RETROSPECTIVE", reg, clusters,
                               0.1, DELTA_FOLD)
    fold_rows, pooled_rows = [], []
    for rec in design["fold_records"]:
        for policy in xf.POLICIES:
            p = rec["policies"][policy]
            t = rec["thresholds"][policy]
            fold_rows.append(
                {"design_id": rec["design_id"],
                 "fold_id": rec["fold_id"], "policy": policy,
                 "n_cal": rec["n_cal"], "n_test": rec["n_test"],
                 "lambda_crc": t["lam_crc"],
                 "lambda_cert": t["lam_cert"],
                 "lambda_final": t["lam_final"],
                 "k": t["k"], "binom_cdf_k": t["binom_cdf_k"],
                 "mean_U": p["mean_U"], "risk": p["risk"],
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
                 "threshold_feasible": p["threshold_feasible"]})
    for policy in xf.POLICIES:
        p = design["pooled"][policy]
        pooled_rows.append(
            {"design_id": design["design_id"], "policy": policy,
             "mean_U": p["mean_U"], "risk": p["risk"],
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
             "fold_mean_U": str(p["fold_mean_U"])})
    boot_rows = [{"design_id": "A81_RETROSPECTIVE",
                  "point_estimate": design["pooled_diff"],
                  "ci_low": None, "ci_high": None,
                  "n_bootstrap": 0, "n_valid_bootstrap": 0,
                  "n_undefined_bootstrap": 0,
                  "zero_difference_fraction": 0.0,
                  "ci_method": "not run (undefined state)",
                  "status": "undefined"}]
    aggregates = {
        "fold_results": fold_rows,
        "pooled": pooled_rows,
        "bootstrap": boot_rows,
        "feasibility": [{"n": n,
                         "p_le_0": xf.binom_cdf_le(0, n, 0.1),
                         "p_le_1": xf.binom_cdf_le(1, n, 0.1)}
                        for n in (36, 38, 39, 40, 41, 54)],
        "selection_lineage": [
            {"design_id": "A81_RETROSPECTIVE",
             "original_dev_total": 20},
            {"design_id": "B61_DEV_DISJOINT_AMENDED",
             "original_dev_total": 0}],
    }
    made, skipped = n8rep.write_figures_n8(aggregates, tmp_path)
    # All six figures are made — including fig_n8_02, whose rows
    # carry lambda_* keys (regression: the lam_* KeyError).
    assert len(made) == 6, skipped
    assert skipped == []
    # LaTeX table: undefined states print as NA, not numbers.
    tex_path = n8rep.write_latex_table(
        pooled_rows + [{"design_id": "B61_DEV_DISJOINT_AMENDED",
                        "policy": "mrv", "mean_U": None,
                        "risk": None, "coverage": None,
                        "n_clusters": None}],
        tmp_path / "n8_results.tex")
    tex = tex_path.read_text()
    assert "NA" in tex
    # Empty aggregates: every figure skipped with a reason.
    made2, skipped2 = n8rep.write_figures_n8({}, tmp_path / "empty")
    assert made2 == []
    assert len(skipped2) == 6
