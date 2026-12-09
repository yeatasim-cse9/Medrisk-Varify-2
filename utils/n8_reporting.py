"""N8 reporting helpers (E8 / N8.01, N8.10–N8.12).

Quality gates N8-G01..G34 (protocol §13), the N7 closure
manifest writer (§1.2), hypothesis/Holm status (§7), the evidence
ledger, LaTeX table and figures (§11). All outputs contain
aggregate counts, hashes and numbers only — never item-level
scores, cluster IDs, raw dataset text, or credential values.

Gate semantics (protocol §13): PASS describes validated
procedure/evidence, not positive hypotheses. A negative H2 result
is scientifically acceptable. Hard gates (G04/G05/G06/G07/G12/
G13/G15/G16/G17/G18/G20/G27/G30 + repository isolation) stop
real-data execution/publication on failure. Statuses: PASS, FAIL,
BLOCKED, PARTIAL, NOT_RUN, NOT_APPLICABLE (same vocabulary as
utils/reporting.py).
"""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

from utils import reporting

# --- Gate registry (protocol §13) ------------------------------------
# (gate_id, criterion, hard_gate)
N8_GATES = [
    ("N8-G01", "N00-B evidence and N7 closure reviewed", False),
    ("N8-G02", "Actual V2-only credential/identity isolation verified",
     False),
    ("N8-G03", "Parent source pinned and no authorized write path",
     False),
    ("N8-G04", "Dataset/cache use permission/authority documented",
     True),
    ("N8-G05", "N8 protocol, design scope and SAP locked", True),
    ("N8-G06", "Input hashes match N7, source provenance recorded",
     True),
    ("N8-G07", "Cache schema, required score domains, joins pass",
     True),
    ("N8-G08", "Canonical 81/810 and DEV/CAL/TEST counts verified",
     False),
    ("N8-G09", "Diagnostics excluded from primary risk/utility",
     False),
    ("N8-G10", "Original policy/comparator selection lineage "
               "documented", False),
    ("N8-G11", "A81 overlap explicitly flagged, no false claim",
     False),
    ("N8-G12", "B61 DEV exclusion verified in both roles", True),
    ("N8-G13", "Fold registry deterministic and pre-evaluation hash "
               "locked", True),
    ("N8-G14", "Within-fold roles disjoint, test-once/cal-twice",
     False),
    ("N8-G15", "Correct exact delta allocation and k=0 feasibility",
     True),
    ("N8-G16", "Thresholds calibrated solely from respective "
               "calibration folds", True),
    ("N8-G17", "Strict release, tie handling and valid denominators",
     True),
    ("N8-G18", "Shared roles/policy pairing and full counts "
               "reconciled", True),
    ("N8-G19", "Correct weighted pooled U/risk/coverage", False),
    ("N8-G20", "Bootstrap shared across all fold roles and policies",
     True),
    ("N8-G21", "Multiplicity/undefined/degenerate bootstrap checks",
     False),
    ("N8-G22", "Scope of statistical interval/p-values justified "
               "or limitation recorded", False),
    ("N8-G23", "DEV-only power diagnostic reproduced or blocker "
               "declared", False),
    ("N8-G24", "H1/H3a provenance and joint endpoint status correct",
     False),
    ("N8-G25", "Holm family never filled with invalid or substitute "
              "p-values", False),
    ("N8-G26", "No post-hoc parameter/fold/risk-budget selection",
     False),
    ("N8-G27", "Existing and new required software tests pass", True),
    ("N8-G28", "Synthetic checks completed, limitations disclosed",
     False),
    ("N8-G29", "Figures/LaTeX/evidence ledger consistent with "
              "results", False),
    ("N8-G30", "Reviewed aggregate-only public artifacts; no "
              "secret/data leakage", True),
    ("N8-G31", "Versioned backup and remote readback verified",
     False),
    ("N8-G32", "Checkpoint synchronization verified; Telegram "
              "status recorded", False),
    ("N8-G33", "CPU-only and actual zero GPU usage", False),
    ("N8-G34", "N8 final status distinguishes empirical completion "
              "from confirmation", False),
]

HARD_GATES = {g for g, _c, h in N8_GATES if h}


def n8_gate_record(gate_id: str, status: str, evidence: str = "",
                   detail: str = "") -> dict:
    """One N8 gate record. Reuses the reporting.gate_record status
    vocabulary; raises on an invalid status (fail closed)."""
    criterion = dict((g, c) for g, c, _h in N8_GATES).get(gate_id, "")
    return reporting.gate_record(gate_id, criterion, status,
                                 evidence, detail)


def evaluate_gates(evidence: dict) -> list:
    """Evaluate all 34 gates from an evidence dict.

    ``evidence`` maps gate_id -> (status, evidence_text, detail).
    Gates without evidence are NOT_RUN (never PASS by default).
    A failed HARD gate is recorded as FAIL with a blocker note;
    the caller must stop real-data execution/publication.
    Returns the list of gate records in N8-G01..G34 order.
    """
    records = []
    for gate_id, _criterion, hard in N8_GATES:
        if gate_id in evidence:
            status, ev, detail = evidence[gate_id]
            if hard and status == "FAIL":
                detail = (detail + " [HARD GATE — stops real-data "
                          "execution/publication]").strip()
            records.append(n8_gate_record(gate_id, status, ev, detail))
        else:
            records.append(n8_gate_record(
                gate_id, "NOT_RUN",
                "no evidence recorded in this run"))
    return records


def gates_summary(records: list) -> dict:
    """Count gate statuses; True only when no FAIL and no hard-gate
    BLOCKED (a failed gate never yields scientific PASS)."""
    counts = {}
    for r in records:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    hard_failed = [r["gate_id"] for r in records
                   if r["gate_id"] in HARD_GATES
                   and r["status"] in ("FAIL", "BLOCKED")]
    return {
        "n_gates": len(records),
        "counts": counts,
        "n_pass": counts.get("PASS", 0),
        "n_fail": counts.get("FAIL", 0),
        "n_blocked": counts.get("BLOCKED", 0),
        "n_partial": counts.get("PARTIAL", 0),
        "n_not_run": counts.get("NOT_RUN", 0),
        "hard_gate_failures": hard_failed,
        "hard_gates_clear": not hard_failed,
    }


# --- N7 closure manifest (protocol §1.2) ------------------------------
# Provenance correction (verified via GitHub API 2026-12-09): the
# protocol §1.1 value 3cde2b6b7848a2f42b1a6dadec36bd1dcd4a2101 IS
# the commit SHA of 3cde2b6 ("N7 done: changelog + checkpoint
# N7 DONE"); the true tree SHA is below. Never repeat the mislabel.
N7_CLOSURE_V2_COMMIT_SHA = (
    "3cde2b6b7848a2f42b1a6dadec36bd1dcd4a2101")
N7_CLOSURE_V2_TREE_SHA = (
    "2f0caab749ce5a6f6bef7ef14b610ef89f8ad5dd")


def sha256_file(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def write_n7_closure_manifest(repo_root, run_id: str, out_path,
                              rerun_test_counts: dict | None = None,
                              licence_status: str = "UNRESOLVED",
                              telegram_status: str = "UNVERIFIED") -> dict:
    """Write manifests/n7_closure_<run_id>.json (protocol §1.2).

    The original manifests/n7_quality_gates.json is preserved
    byte-for-byte: this function reads it (recording its SHA-256)
    and never writes to it. Each original status is recorded
    alongside new evidence; clarifications live in the closure
    narrative only.

    ``rerun_test_counts``: {"passed": n, "failed": n, "skipped": n}
    from the N8-source-commit rerun of the N7 regression suite
    (QG22). ``licence_status`` / ``telegram_status`` are recorded
    as reported by the caller, never invented.
    """
    repo_root = Path(repo_root)
    gates_path = repo_root / "manifests" / "n7_quality_gates.json"
    if not gates_path.is_file():
        raise FileNotFoundError(
            f"N7 closure requires {gates_path} (original gates file)")
    gates_bytes = gates_path.read_bytes()
    gates_sha = hashlib.sha256(gates_bytes).hexdigest()
    gates = json.loads(gates_bytes)
    original_status = {g["gate_id"]: g["status"]
                       for g in gates.get("gates", [])}

    # QG01: N00-B verification manifest.
    n00b_path = (repo_root / "manifests"
                 / "n00b_verification_20261208-164900.json")
    qg01 = {"status": "NOT_VERIFIED", "evidence": ""}
    if n00b_path.is_file():
        n00b = json.loads(n00b_path.read_text(encoding="utf-8"))
        phases = n00b.get("phases", {})
        qg01 = {
            "status": ("VERIFIED" if n00b.get("overall") == "PASS"
                       and all(phases.get(k) for k in ("E", "A", "B",
                                                       "C", "D"))
                       else "MISMATCH"),
            "overall": n00b.get("overall"),
            "phases": phases,
            "sha256": sha256_file(n00b_path),
            "evidence": "manifests/n00b_verification_"
                        "20261208-164900.json",
        }
    # QG22: independent count of the N7 unit-test rows.
    unit_path = repo_root / "results" / "n7_unit_tests.csv"
    qg22 = {"status": "NOT_VERIFIED", "evidence": ""}
    if unit_path.is_file():
        with open(unit_path, newline="", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        qg22 = {
            "status": ("VERIFIED" if len(rows) == 80 and all(
                r.get("status") == "passed" for r in rows)
                else "MISMATCH"),
            "n_rows": len(rows),
            "n_passed": sum(1 for r in rows
                            if r.get("status") == "passed"),
            "n_failed": sum(1 for r in rows
                            if r.get("status") in ("failed", "error")),
            "n_skipped": sum(1 for r in rows
                             if r.get("status") == "skipped"),
            "sha256": sha256_file(unit_path),
            "rerun_at_n8_source_commit": rerun_test_counts,
            "note": ("A rerun verifies the current code, not "
                     "retroactively the exact historical execution. "
                     "Observed 2026-12-09: the N7 CSV on GitHub records "
                     "80 rows (all passed), matching the 80 pytest tests "
                     "at the N8 source commit. An earlier stale local copy "
                     "had 79 rows (pre-R14 stage); it was refreshed from "
                     "the verified GitHub copy. No recording gap remains. "
                     "The rerun counts above are the authoritative QG22 "
                     "check."),
        }
    # QG24: N7 result files + remote checkpoint; V6 sync failure.
    checkpoint_path = repo_root / "CHECKPOINT.md"
    checkpoint_text = (checkpoint_path.read_text(encoding="utf-8")
                       if checkpoint_path.is_file() else "")
    qg24 = {
        "status": ("VERIFIED" if "N7 DONE" in checkpoint_text
                   else "NOT_VERIFIED"),
        "checkpoint_contains_n7_done": "N7 DONE" in checkpoint_text,
        "checkpoint_sha256": (sha256_file(checkpoint_path)
                              if checkpoint_path.is_file() else None),
        "v6_checkpoint_sync_failure": (
            "V6 run_full update_checkpoint had no table row for "
            "step 'N7' and run_full never pushed CHECKPOINT.md; "
            "repaired afterwards by adding N7 row support to "
            "update_checkpoint, pushing CHECKPOINT.md from run_full, "
            "and reconciling/uploading the remote checkpoint "
            "(N7 [x] DONE)."),
        "release_backup": (
            "NO immutable N7 release backup exists; do not invent "
            "one. This sub-gate is UNRESOLVED — use an approved "
            "aggregate-only backup or mark it unresolved."),
        "release_backup_status": "UNRESOLVED",
    }
    # H2 interval discrepancy (protocol §1.2).
    h2_note = (
        "Original N5 nominal H2 interval [-0.24, 0.24] at 2,000 reps "
        "vs N7 legacy-mode [-0.08, 0.08] at 10,000 reps vs N7 "
        "corrected paired [0, 0] (degenerate bootstrap diagnostic, "
        "not an equivalence interval). N7 CSVs report positive MRV "
        "retention in about 9% of resamples (0.0896-0.0914 across "
        "the four fixed-split rows) even though paired differences "
        "are zero; do not claim every bootstrap policy rejected "
        "every item.")
    # H3a interpretation correction (protocol §1.2).
    h3a_note = (
        "H3a SciFact PRIMARY criterion NOT established (retention "
        "leg FAIL); HealthFC extended nominal criterion met. The "
        "summary p=0.0002 is the F1 non-inferiority component only, "
        "NOT a valid combined p-value; do not reuse it as a joint "
        "p-value. Joint p = max(valid component p-values) "
        "(intersection-union), never min.")
    # N7 final report line count (protocol §16 says 157; the file
    # has 156 lines — a trailing-newline counting difference, same
    # file; recorded, not silently "corrected").
    report_path = repo_root / "docs" / "N7_FINAL_REPORT.md"
    report_lines = None
    if report_path.is_file():
        report_lines = len(report_path.read_text(
            encoding="utf-8").splitlines())
    closure = {
        "stage": "N8",
        "work_package": "N8.01",
        "run_id": run_id,
        "n7_run_id": "n7-20261208-190717-f6b933",
        "n7_final_report_lines": report_lines,
        "n7_final_report_lines_note": (
            "Protocol §16 says 157 lines; the file has 156 lines "
            "(trailing-newline counting difference, same file)."
            if report_lines == 156 else
            "line count recorded as found"),
        "v2_commit_sha_at_n7": N7_CLOSURE_V2_COMMIT_SHA,
        "v2_tree_sha_at_n7": N7_CLOSURE_V2_TREE_SHA,
        "provenance_correction": (
            "Protocol §1.1 mislabelled 3cde2b6b78... as a tree SHA; "
            "it is the commit SHA of 3cde2b6. The true tree SHA is "
            "2f0caab749ce5a6f6bef7ef14b610ef89f8ad5dd. Both are "
            "recorded correctly here."),
        "original_n7_quality_gates": {
            "path": "manifests/n7_quality_gates.json",
            "sha256": gates_sha,
            "n_pass": gates.get("n_pass"),
            "n_fail": gates.get("n_fail"),
            "n_not_run": gates.get("n_not_run"),
            "preserved_byte_for_byte": True,
            "original_statuses": original_status,
        },
        "qg01_n00b_verification": qg01,
        "qg22_unit_test_rerun": qg22,
        "qg24_backup_readback_checkpoint": qg24,
        "qg13_clarification": (
            "PARTIAL_REPRODUCTION: 40 matches / 2 disclosed "
            "mismatches (joint paired objectives). The original "
            "gate record is immutable; this clarification lives in "
            "the closure narrative only."),
        "qg04_clarification": (
            "No public redistribution and permission for use are "
            "different issues. Permission/authority status: "
            f"{licence_status}. Public availability is not "
            "authorization to use or redistribute."),
        "h2_interval_discrepancy": h2_note,
        "h3a_interpretation_correction": h3a_note,
        "h1_scope_note": (
            "N7 H1 primary analysis is canonical-only (S/C/X); "
            "the proposal assigns X2 a role. No post hoc pooling "
            "or new primary test selection."),
        "telegram_status": telegram_status,
        "telegram_note": (
            "N7 completion Telegram delivery: V6 log had no "
            "confirmation line; user confirmed receipt 2026-12-09 "
            "10:28 +06. Recorded here as reported, not assumed."),
        "n6_blocked_caches_carried_forward": (
            "m1_7b_scores.parquet and n6_scores.parquet remain "
            "BLOCKED_SCHEMA_PENDING; not an E8 dependency."),
        "licence_status": licence_status,
    }
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(closure, indent=2),
                        encoding="utf-8")
    return closure


# --- Hypothesis / Holm status (protocol §7) ---------------------------
def h3a_joint_p(ni_p, retention_one_sided_p):
    """Joint H3a p-value (intersection-union): max of the valid
    component p-values. Returns None when either component is
    missing/invalid — never min, never a fabricated value."""
    from utils.crossfit_bootstrap import joint_p_intersection_union

    if ni_p is None or retention_one_sided_p is None:
        return None
    return joint_p_intersection_union([ni_p, retention_one_sided_p])


def holm_status(p_values_by_hypothesis: dict) -> dict:
    """Primary Holm family status (protocol §7).

    Returns the family, each component's status, whether the
    family is eligible for joint adjustment, and the explanation.
    PENDING unless all three valid p-values exist. A conservative
    placeholder p=1 is NEVER inserted here (it may only be shown
    as a separately labelled sensitivity procedure if approved).
    """
    from utils.multiplicity import holm_family_status

    family = ["H1", "H2", "H3a"]
    result = holm_family_status(p_values_by_hypothesis, family)
    components = {}
    for h in family:
        p = p_values_by_hypothesis.get(h)
        components[h] = {
            "p_value": p,
            "status": ("VALID" if p is not None else "MISSING"),
        }
    return {
        "family": family,
        "components": components,
        "eligible_for_joint_adjustment":
            result["status"] == "DECLARED",
        "status": result["status"],
        "adjusted_p": result.get("adjusted"),
        "missing": result.get("missing", []),
        "note": result.get("note", ""),
        "explanation": (
            "PRIMARY_HOLM_PENDING_VALID_INPUTS"
            if result["status"] != "DECLARED"
            else "primary Holm family complete"),
    }


# --- Evidence ledger / LaTeX / figures --------------------------------
def write_evidence_ledger(rows: list, path) -> Path:
    """results/n8_evidence_ledger.csv: claim -> artifact/field,
    hash, denominator, status. ``rows`` are dicts with keys
    claim, artifact, field, sha256, denominator, status."""
    return reporting.write_csv_rows(
        rows,
        ["claim", "artifact", "field", "sha256", "denominator",
         "status"],
        path)


def write_latex_table(pooled_rows: list, path) -> Path:
    """tables/n8_results.tex: pooled design/policy results with
    denominators, thresholds, utility, risk, coverage, interval
    interpretation and explicit NA. Full precision in the tables;
    one/two-decimal percentages in the text are the caller's job.
    One row per design x policy (4 rows: 2 designs x 2 policies,
    protocol §11)."""
    lines = [
        r"% N8 pooled results (generated from validated aggregates).",
        r"% Thresholds are frozen per-fold maxima; intervals are",
        r"% empirical bootstrap diagnostics, not validated CIs.",
        r"\begin{tabular}{llrrrr}",
        r"\toprule",
        r"Design & Policy & $U$ & Risk & Coverage & $n$ \\",
        r"\midrule",
    ]
    for r in pooled_rows:
        def fmt(v, dec=4):
            return "NA" if v is None else f"{float(v):.{dec}f}"
        lines.append(
            f"{r['design_id']} & {r['policy']} & "
            f"{fmt(r.get('mean_U'))} & "
            f"{fmt(r.get('risk'))} & "
            f"{fmt(r.get('coverage'))} & "
            f"{r.get('n_clusters', 'NA')} \\\\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def write_figures_n8(aggregates: dict, fig_dir) -> tuple:
    """Six N8 figures from validated aggregate tables only
    (protocol §11). A figure whose required analysis is blocked
    is omitted and the omission is recorded. Returns
    (made, skipped). ``aggregates`` keys: fold_results (list of
    dicts), pooled (list), bootstrap (list), feasibility (list),
    selection_lineage (list)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig_dir = Path(fig_dir)
    fig_dir.mkdir(parents=True, exist_ok=True)
    made, skipped = [], []

    def _guard(key):
        return bool(aggregates.get(key))

    def _fig1():
        rows = aggregates.get("fold_results") or []
        if not rows:
            return False
        groups = {}
        for r in rows:
            groups.setdefault((r["design_id"], r["fold_id"]),
                              {})[r["policy"]] = r
        keys = sorted(groups)
        labels = [f"{d[:3]}-f{f}" for d, f in keys]
        mrv_u = [groups[k].get("mrv", {}).get("mean_U") or 0.0
                 for k in keys]
        smp_u = [groups[k].get("simple_a_1mb", {}).get("mean_U")
                 or 0.0 for k in keys]
        mrv_r = [groups[k].get("mrv", {}).get("risk") or 0.0
                 for k in keys]
        smp_r = [groups[k].get("simple_a_1mb", {}).get("risk")
                 or 0.0 for k in keys]
        fig, axes = plt.subplots(1, 2, figsize=(10, 4))
        for ax, mrv_v, smp_v, title in (
                (axes[0], mrv_u, smp_u, "Retention U by design/fold"),
                (axes[1], mrv_r, smp_r, "Empirical risk by design/fold")):
            x = list(range(len(labels)))
            ax.bar([i - 0.2 for i in x], mrv_v, width=0.4, label="MRV")
            ax.bar([i + 0.2 for i in x], smp_v, width=0.4,
                   label="simple")
            ax.set_xticks(x)
            ax.set_xticklabels(labels, rotation=45, fontsize=7)
            ax.set_title(title)
            ax.legend(fontsize=7)
        axes[1].axhline(0.10, color="grey", linestyle="--",
                        linewidth=0.8)
        fig.tight_layout()
        fig.savefig(fig_dir / "fig_n8_01_fold_retention_risk.pdf")
        plt.close(fig)
        return True

    def _fig2():
        rows = aggregates.get("fold_results") or []
        if not rows:
            return False
        fig, ax = plt.subplots(figsize=(8, 4))
        xs, crc, cert, fin = [], [], [], []
        for r in rows:
            xs.append(f"{r['design_id'][:3]}-f{r['fold_id']}-"
                      f"{r['policy'][:3]}")
            # Fold rows are written with lambda_* keys (§5.3);
            # accept the lam_* spelling too (regression: T63).
            crc.append(r.get("lam_crc", r.get("lambda_crc")))
            cert.append(r.get("lam_cert", r.get("lambda_cert")))
            fin.append(r.get("lam_final", r.get("lambda_final")))
        x = range(len(xs))
        ax.plot(x, crc, "o-", label="lambda_crc")
        ax.plot(x, cert, "s-", label="lambda_cert")
        ax.plot(x, fin, "^-", label="lambda_final")
        ax.set_xticks(list(x))
        ax.set_xticklabels(xs, rotation=45, fontsize=7)
        ax.set_title("CRC / certification / final thresholds")
        ax.legend(fontsize=7)
        fig.tight_layout()
        fig.savefig(fig_dir / "fig_n8_02_thresholds.pdf")
        plt.close(fig)
        return True

    def _fig3():
        rows = aggregates.get("pooled") or []
        boot = aggregates.get("bootstrap") or []
        if not rows:
            return False
        fig, ax = plt.subplots(figsize=(7, 4))
        labels, pts, los, his = [], [], [], []
        for b in boot:
            labels.append(b["design_id"])
            pts.append(b["point_estimate"])
            los.append(b["ci_low"])
            his.append(b["ci_high"])
        if labels:
            y = list(range(len(labels)))[::-1]
            # Error bars only where a diagnostic interval exists;
            # an undefined bootstrap still plots its point estimate
            # (regression: T63).
            has_ci = [lo is not None and hi is not None
                      for lo, hi in zip(los, his)]
            if any(has_ci):
                ax.errorbar(
                    [p for p, ok in zip(pts, has_ci) if ok],
                    [yy for yy, ok in zip(y, has_ci) if ok],
                    xerr=[[p - lo for p, lo, ok in
                           zip(pts, los, has_ci) if ok],
                          [hi - p for p, hi, ok in
                           zip(pts, his, has_ci) if ok]],
                    fmt="o", capsize=4)
            ax.plot(pts, y, "o", color="tab:blue")
            ax.axvline(0.0, color="grey", linestyle="--",
                       linewidth=0.8)
            ax.axvline(0.05, color="grey", linestyle=":",
                       linewidth=0.8)
            ax.set_yticks(y)
            ax.set_yticklabels(labels)
        ax.set_title("Pooled paired difference (diagnostic interval)")
        ax.set_xlabel("U_mrv - U_simple")
        fig.tight_layout()
        fig.savefig(fig_dir / "fig_n8_03_pooled_effects.pdf")
        plt.close(fig)
        return True

    def _fig4():
        rows = aggregates.get("feasibility") or []
        if not rows:
            return False
        fig, ax = plt.subplots(figsize=(7, 4))
        ns = [r["n"] for r in rows]
        ax.plot(ns, [r["p_le_0"] for r in rows], "o-",
                label="P(Bin<=0)")
        ax.plot(ns, [r["p_le_1"] for r in rows], "s-",
                label="P(Bin<=1)")
        ax.axhline(0.05 / 3, color="grey", linestyle="--",
                   linewidth=0.8, label="delta_fold = 0.05/3")
        for n in (36, 39, 40, 41, 54):
            ax.axvline(n, color="lightgrey", linewidth=0.6)
        ax.set_title("Binomial certification feasibility "
                     "(mathematical, not empirical)")
        ax.set_xlabel("n (calibration clusters)")
        ax.legend(fontsize=7)
        fig.tight_layout()
        fig.savefig(fig_dir / "fig_n8_04_calibration_feasibility.pdf")
        plt.close(fig)
        return True

    def _fig5():
        boot = aggregates.get("bootstrap") or []
        if not boot:
            return False
        fig, ax = plt.subplots(figsize=(7, 4))
        labels = [b["design_id"] for b in boot]
        zero = [b.get("zero_difference_fraction") or 0.0
                for b in boot]
        ax.bar(labels, zero)
        ax.set_title("Bootstrap zero-difference fraction "
                     "(degeneracy shown explicitly)")
        ax.set_ylabel("fraction of replicates with diff == 0")
        ax.set_ylim(0, 1)
        fig.tight_layout()
        fig.savefig(fig_dir / "fig_n8_05_bootstrap_degeneracy.pdf")
        plt.close(fig)
        return True

    def _fig6():
        rows = aggregates.get("selection_lineage") or []
        if not rows:
            return False
        fig, ax = plt.subplots(figsize=(7, 4))
        labels = [r["design_id"] for r in rows]
        dev = [r.get("original_dev_total", 0) for r in rows]
        ax.bar(labels, dev)
        ax.set_title("Original DEV clusters in evaluation population")
        ax.set_ylabel("DEV clusters (A81: 20, B61: 0)")
        fig.tight_layout()
        fig.savefig(fig_dir / "fig_n8_06_selection_lineage.pdf")
        plt.close(fig)
        return True

    for fn, name in (
            (_fig1, "fig_n8_01_fold_retention_risk.pdf"),
            (_fig2, "fig_n8_02_thresholds.pdf"),
            (_fig3, "fig_n8_03_pooled_effects.pdf"),
            (_fig4, "fig_n8_04_calibration_feasibility.pdf"),
            (_fig5, "fig_n8_05_bootstrap_degeneracy.pdf"),
            (_fig6, "fig_n8_06_selection_lineage.pdf")):
        try:
            ok = fn()
        except Exception as exc:  # never fail the run on a figure
            ok = False
            skipped.append(f"{name} (plot error: {exc})")
        if ok:
            made.append(name)
        elif not any(name in s for s in skipped):
            skipped.append(f"{name} (required aggregates missing)")
    return made, skipped
