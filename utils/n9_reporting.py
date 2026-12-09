"""N9 reporting helpers (E9 / N9.11–N9.12).

Quality gates N9-G01..G29 (protocol §16), the N8 gate-closure
reconciliation writer (§5.3), the decision record (§12), the
evidence ledger, LaTeX table and figures (§16). All outputs
contain aggregate counts, hashes and numbers only — never
item-level scores, cluster IDs, raw dataset text, or credential
values.

Gate semantics (protocol §16): PASS describes validated
procedure/evidence, not positive hypotheses. A negative result
(H2 not established, no candidate advantage) is scientifically
acceptable. Critical gates G01–08, G10–12, G15–17, G21–27 must
have actual pass evidence for mandatory scientific completion;
G09 (N8 gate reconciliation) blocks execution while its
underlying prerequisites are unresolved. Statuses: PASS, FAIL,
BLOCKED, PARTIAL, NOT_RUN, NOT_APPLICABLE (same vocabulary as
utils/reporting.py). No status is auto-filled from exit 0.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

from utils import reporting

# --- Gate registry (protocol §16) ------------------------------------
# (gate_id, criterion, hard_gate). Hard gates stop real-data
# execution/publication on FAIL or BLOCKED.
N9_GATES = [
    ("N9-G01", "Credentials / parent protection (V2-only, no "
               "parent write path)", True),
    ("N9-G02", "Licence scope covers private cache analysis", True),
    ("N9-G03", "Protocol lock (config LOCKED, SAP locked)", True),
    ("N9-G04", "Input fingerprints match N7/N8 manifests", True),
    ("N9-G05", "Joins / canonical counts verified", True),
    ("N9-G06", "Fold identities reproduce N8 hashes", True),
    ("N9-G07", "N8 coverage fix verified (corrected values)", True),
    ("N9-G08", "Calibration count correction verified", True),
    ("N9-G09", "N8 gate reconciliation complete (no critical "
               "underlying prerequisite unresolved)", True),
    ("N9-G10", "No formal p mislabel (H2 p NA, H3a nominal)", True),
    ("N9-G11", "Score formula verification (q<=s<=simple, "
               "V!=S bound, D, no-k)", True),
    ("N9-G12", "High-threshold equivalence proof/check "
               "(t > 0.4 condition)", True),
    ("N9-G13", "Correct score / population denominators", False),
    ("N9-G14", "Paired decision overlap (not equal counts)", False),
    ("N9-G15", "Calibration-only thresholds", True),
    ("N9-G16", "Correct exact delta / k feasibility", True),
    ("N9-G17", "Strict ties and reject-all handling", True),
    ("N9-G18", "Sensitivity: no selection, no best-cell headline",
     False),
    ("N9-G19", "Influence is sensitivity, not deletion", False),
    ("N9-G20", "H1 scope resolved or explicitly BLOCKED", False),
    ("N9-G21", "Candidate separation and approval (blocked unless "
               "separately locked)", True),
    ("N9-G22", "Tests pass, with skip evidence recorded", True),
    ("N9-G23", "Deterministic benchmark agreement (private replay "
               "matches N8 counts/U/risk)", True),
    ("N9-G24", "Figures / ledger reconcile with results", True),
    ("N9-G25", "Aggregate-only public artifacts; no secret/data "
               "leakage", True),
    ("N9-G26", "CPU actual usage; GPU budget 0 h", True),
    ("N9-G27", "Remote hash readback verified", True),
    ("N9-G28", "Checkpoint and Telegram status recorded", False),
    ("N9-G29", "Explicit decision and limitations recorded", False),
]

HARD_GATES = {g for g, _c, h in N9_GATES if h}

# Gates that must have actual pass evidence for mandatory
# scientific completion (protocol §16).
CRITICAL_GATES = {
    "N9-G01", "N9-G02", "N9-G03", "N9-G04", "N9-G05", "N9-G06",
    "N9-G07", "N9-G08", "N9-G10", "N9-G11", "N9-G12", "N9-G15",
    "N9-G16", "N9-G17", "N9-G21", "N9-G22", "N9-G23", "N9-G24",
    "N9-G25", "N9-G26", "N9-G27",
}


def n9_gate_record(gate_id: str, status: str, evidence: str = "",
                   detail: str = "") -> dict:
    """One N9 gate record. Reuses the reporting.gate_record status
    vocabulary; raises on an invalid status (fail closed)."""
    criterion = dict((g, c) for g, c, _h in N9_GATES).get(gate_id, "")
    return reporting.gate_record(gate_id, criterion, status,
                                 evidence, detail)


def evaluate_gates(evidence: dict) -> list:
    """Evaluate all 29 gates from an evidence dict.

    ``evidence`` maps gate_id -> (status, evidence_text, detail).
    Gates without evidence are NOT_RUN (never PASS by default).
    A failed HARD gate is recorded as FAIL with a blocker note;
    the caller must stop real-data execution/publication.
    Returns the list of gate records in N9-G01..G29 order.
    """
    records = []
    for gate_id, _criterion, hard in N9_GATES:
        if gate_id in evidence:
            status, ev, detail = evidence[gate_id]
            if hard and status == "FAIL":
                detail = (detail + " [HARD GATE — stops real-data "
                          "execution/publication]").strip()
            records.append(n9_gate_record(gate_id, status, ev, detail))
        else:
            records.append(n9_gate_record(
                gate_id, "NOT_RUN",
                "no evidence recorded in this run"))
    return records


def gates_summary(records: list) -> dict:
    """Count gate statuses; True only when no FAIL and no hard-gate
    BLOCKED. Also reports how many critical gates lack PASS
    evidence (a run is not scientifically closed while any
    critical gate is un-evidenced)."""
    counts = {}
    for r in records:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    hard_failed = [r["gate_id"] for r in records
                   if r["gate_id"] in HARD_GATES
                   and r["status"] in ("FAIL", "BLOCKED")]
    critical_missing = [r["gate_id"] for r in records
                        if r["gate_id"] in CRITICAL_GATES
                        and r["status"] != "PASS"]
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
        "critical_gates_without_pass": critical_missing,
        "critical_complete": not critical_missing,
    }


def sha256_file(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


# --- Decision record (protocol §12) -----------------------------------
DECISIONS = ("STOP_AND_REPORT", "DESIGN_REFINEMENT",
             "TARGETED_INFERENCE_REQUIRED")


def decision_record(decision: str, rationale: str, run_id: str,
                    evidence: dict | None = None) -> dict:
    """The mandatory N9.09 decision record. Raises on an unknown
    decision value (fail closed); a positive result is not a pass
    criterion, and the decision must be recorded explicitly."""
    if decision not in DECISIONS:
        raise ValueError(f"unknown N9 decision: {decision!r} "
                         f"(must be one of {DECISIONS})")
    return {
        "stage": "N9",
        "run_id": run_id,
        "decision": decision,
        "rationale": rationale,
        "evidence": evidence or {},
        "candidate_approved": False,
        "candidate_run_id": None,
    }


# --- LaTeX table -------------------------------------------------------
def write_latex_table(decomposition_rows: list, path) -> Path:
    """tables/n9_results.tex: CRC-only vs certified utility/risk/
    coverage per design x policy at the original budget, with the
    corrected coverage denominators. Fold rows are aggregated
    cluster-weighted (U/risk weighted by fold cluster count;
    coverage from summed item counts). Full precision; intervals
    are diagnostic, never validated CIs."""
    lines = [
        r"% N9 threshold decomposition (generated from validated "
        r"aggregates).",
        r"% Coverage uses total accepted / total items (N9 §5.1).",
        r"% Thresholds are frozen per-fold maxima; bootstrap ",
        r"% intervals are diagnostic, not validated CIs.",
        r"\begin{tabular}{llrrrrr}",
        r"\toprule",
        r"Design & Policy & $U_{CRC}$ & $U_{final}$ & Risk & "
        r"Coverage & $n$ \\",
        r"\midrule",
    ]

    def fmt(v, dec=4):
        return "NA" if v is None else f"{float(v):.{dec}f}"

    # Aggregate the per-fold rows cluster-weighted per
    # (design, policy, threshold_mode).
    agg = {}
    for r in decomposition_rows:
        if r.get("threshold_mode") not in ("crc", "final"):
            continue
        key = (r["design_id"], r["policy"], r["threshold_mode"])
        try:
            w = float(r.get("n_test_eligible") or 0)
            u = float(r["U"]) if r.get("U") not in (None, "") else None
            risk = (float(r["risk"])
                    if r.get("risk") not in (None, "") else None)
            n_tot = int(float(r["n_total"]))
            n_acc = int(float(r["n_accepted"]))
        except (TypeError, ValueError):
            continue
        a = agg.setdefault(key, {"w": 0.0, "u": 0.0, "risk": 0.0,
                                 "n_tot": 0, "n_acc": 0})
        a["w"] += w
        if u is not None:
            a["u"] += u * w
        if risk is not None:
            a["risk"] += risk * w
        a["n_tot"] += n_tot
        a["n_acc"] += n_acc
    for (design, policy) in sorted(
            {(d, p) for d, p, _m in agg}):
        crc = agg.get((design, policy, "crc"), {})
        fin = agg.get((design, policy, "final"), {})
        u_crc = (crc["u"] / crc["w"]) if crc.get("w") else None
        u_fin = (fin["u"] / fin["w"]) if fin.get("w") else None
        risk = (fin["risk"] / fin["w"]) if fin.get("w") else None
        n = fin.get("n_tot", crc.get("n_tot", "NA"))
        cov = ((fin["n_acc"] / fin["n_tot"])
               if fin.get("n_tot") else None)
        lines.append(
            f"{design} & {policy} & "
            f"{fmt(u_crc)} & {fmt(u_fin)} & "
            f"{fmt(risk)} & {fmt(cov)} & "
            f"{n} \\\\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


# --- Figures (protocol §16: exactly 4) ---------------------------------
def write_figures_n9(aggregates: dict, fig_dir) -> tuple:
    """Four N9 figures from validated aggregate tables only.
    A figure whose required analysis is blocked is omitted and
    the omission is recorded. Returns (made, skipped).
    ``aggregates`` keys: score_tails (list of dicts with policy,
    quantile, value), decomposition (list), feasibility (list),
    influence (list)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig_dir = Path(fig_dir)
    fig_dir.mkdir(parents=True, exist_ok=True)
    made, skipped = [], []

    def _guard(key):
        return bool(aggregates.get(key))

    def _f(row, key, default=None):
        try:
            v = row.get(key)
            return default if v in (None, "") else float(v)
        except (TypeError, ValueError):
            return default

    def _fig1():
        rows = aggregates.get("score_tails") or []
        if not rows:
            return False
        fig, ax = plt.subplots()
        for policy in ("mrv", "simple_a_1mb", "continuous_s"):
            pts = sorted(
                (_f(r, "quantile"), _f(r, "value")) for r in rows
                if r["policy"] == policy and r["group"] == "S")
            pts = [(q, v) for q, v in pts
                   if q is not None and v is not None]
            if pts:
                ax.plot([p[0] for p in pts], [p[1] for p in pts],
                        marker="o", label=f"{policy} (S)")
            pts = sorted(
                (_f(r, "quantile"), _f(r, "value")) for r in rows
                if r["policy"] == policy and r["group"] == "nonS")
            pts = [(q, v) for q, v in pts
                   if q is not None and v is not None]
            if pts:
                ax.plot([p[0] for p in pts], [p[1] for p in pts],
                        marker="x", linestyle="--",
                        label=f"{policy} (non-S)")
        ax.set_xlabel("quantile")
        ax.set_ylabel("score")
        ax.set_title("S / non-S score tails by policy (canonical)")
        ax.legend(fontsize=7)
        fig.tight_layout()
        fig.savefig(fig_dir / "fig_n9_01_score_tails.pdf")
        plt.close(fig)
        return True

    def _fig2():
        rows = aggregates.get("decomposition") or []
        if not rows:
            return False
        fig, ax = plt.subplots()
        xs, u_crc, u_fin = [], [], []
        for r in rows:
            if r.get("threshold_mode") == "crc":
                key = (r["design_id"], r["policy"])
                fin = next(
                    (x for x in rows
                     if x["design_id"] == key[0]
                     and x["policy"] == key[1]
                     and x.get("threshold_mode") == "final"
                     and x.get("fold_id") == r.get("fold_id")),
                    None)
                if fin is not None:
                    xs.append(f"{key[0][:3]}-f{r['fold_id']}"
                              f"-{key[1][:3]}")
                    u_crc.append(_f(r, "U", 0.0))
                    u_fin.append(_f(fin, "U", 0.0))
        if not xs:
            plt.close(fig)
            return False
        import numpy as np

        x = np.arange(len(xs))
        ax.bar(x - 0.2, u_crc, 0.4, label="CRC-only U")
        ax.bar(x + 0.2, u_fin, 0.4, label="certified U")
        ax.set_xticks(x)
        ax.set_xticklabels(xs, rotation=45, ha="right", fontsize=7)
        ax.set_ylabel("retained utility U")
        ax.set_title("CRC-only vs certified utility (true coverage)")
        ax.legend(fontsize=7)
        fig.tight_layout()
        fig.savefig(fig_dir / "fig_n9_02_crc_vs_final.pdf")
        plt.close(fig)
        return True

    def _fig3():
        rows = aggregates.get("feasibility") or []
        if not rows:
            return False
        fig, ax = plt.subplots()
        pts = sorted(
            (_f(r, "n"), _f(r, "max_feasible_k")) for r in rows)
        pts = [(n, k) for n, k in pts
               if n is not None and k is not None]
        if not pts:
            plt.close(fig)
            return False
        ax.step([p[0] for p in pts], [p[1] for p in pts],
                where="post", marker="o")
        ax.set_xlabel("calibration n")
        ax.set_ylabel("maximum feasible k")
        ax.set_title("Exact feasibility vs n (alpha=0.10, "
                     "delta_fold=0.05/3)")
        fig.tight_layout()
        fig.savefig(fig_dir / "fig_n9_03_feasibility.pdf")
        plt.close(fig)
        return True

    def _fig4():
        rows = aggregates.get("influence") or []
        if not rows:
            return False
        # Max |leave-one-out threshold change| per
        # (design, fold, policy); influence is sensitivity, not
        # deletion.
        best = {}
        for r in rows:
            if r.get("row_kind") != "loo":
                continue
            tc = _f(r, "threshold_change")
            if tc is None:
                continue
            key = (r.get("design_id"), r.get("fold_id"),
                   r.get("policy"))
            best[key] = max(best.get(key, 0.0), abs(tc))
        if not best:
            return False
        fig, ax = plt.subplots()
        xs = [f"{k[0][:3]}-f{k[1]}-{k[2][:3]}"
              for k in sorted(best)]
        ax.bar(xs, [best[k] for k in sorted(best)])
        ax.set_ylabel("|max threshold change| (leave-one-out)")
        ax.set_title("Maximum-cluster influence on thresholds")
        ax.tick_params(axis="x", labelrotation=45, labelsize=7)
        fig.tight_layout()
        fig.savefig(fig_dir / "fig_n9_04_influence.pdf")
        plt.close(fig)
        return True

    for name, fn in (
            ("fig_n9_01_score_tails.pdf", _fig1),
            ("fig_n9_02_crc_vs_final.pdf", _fig2),
            ("fig_n9_03_feasibility.pdf", _fig3),
            ("fig_n9_04_influence.pdf", _fig4)):
        try:
            if fn():
                made.append(name)
            else:
                skipped.append(f"{name}: required aggregates missing")
        except Exception as exc:  # never crash the run on a figure
            skipped.append(f"{name}: {type(exc).__name__}: {exc}")
    return made, skipped


# --- Gate file writer (N9.09) ---------------------------------------------
def write_gates(evidence: dict, results_dir, run_id: str) -> tuple:
    """Evaluate all 29 N9 gates from an ``evidence`` dict
    (gate_id -> (status, evidence_text, detail)) and write
    ``n9_quality_gates.json`` + ``n9_quality_gates.csv`` under
    ``results_dir``. Returns ``(records, summary)``. Gates without
    evidence are NOT_RUN, never PASS by default."""
    records = evaluate_gates(evidence)
    summary = gates_summary(records)
    results_dir = Path(results_dir)
    results_dir.mkdir(parents=True, exist_ok=True)
    reporting.write_json(
        {"stage": "N9", "run_id": run_id, "gates": records,
         "summary": summary},
        results_dir / "n9_quality_gates.json")
    reporting.write_csv_rows(
        records,
        ["gate_id", "criterion", "status", "evidence", "detail"],
        results_dir / "n9_quality_gates.csv")
    return records, summary
