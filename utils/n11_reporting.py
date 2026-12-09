"""N11 reporting helpers (E13 / N11.10–N11.12).

Quality gates N11-G01..G29 (protocol §12), the N8 residual-gate
closure writer (§3), the decision record (§14), the evidence
ledger, LaTeX tables and figures (§11). All outputs contain
aggregate counts, hashes and numbers only — never item-level
scores, cluster IDs, raw dataset text, or credential values.
Fold-registry evidence is counts/hashes only (Amendment 8).

Gate semantics (protocol §12): PASS describes validated
procedure/evidence, not positive hypotheses. Design blockers are
valid outputs; do not relabel them passes. Statuses: PASS, FAIL,
BLOCKED, PARTIAL, NOT_RUN, NOT_APPLICABLE (same vocabulary as
utils/reporting.py). No status is auto-filled from exit 0.
"""

from __future__ import annotations

from pathlib import Path

from utils import reporting

# --- Gate registry (protocol §12) ------------------------------------
# (gate_id, criterion, hard_gate). Hard gates G01–G04 stop
# synthetic execution on FAIL or BLOCKED; the real-data hard
# gate is out of scope and is an explicit refusal, not a gate
# that can pass here.
N11_GATES = [
    ("N11-G01", "Correct V2 identity and parent read-only "
                "isolation", True),
    ("N11-G02", "N11 approval, config lock, synthetic-only scope",
     True),
    ("N11-G03", "Historical source and report hashes pinned",
     True),
    ("N11-G04", "No real data / candidate / GPU or new "
                "annotations in synthetic run", True),
    ("N11-G05", "Four N8 residual gates classified using exact "
                "evidence", False),
    ("N11-G06", "N9-G09 historical failure retained; no false "
                "closure", True),
    ("N11-G07", "N9 errata and denominators reconciled", False),
    ("N11-G08", "Primary risk and budget unchanged", False),
    ("N11-G09", "IID/exchangeability assumptions and eligible "
                "denominator explicit", False),
    ("N11-G10", "Theorem A proof and tight continuous boundary "
                "checked", False),
    ("N11-G11", "Strict tie / reject-all proof and tests", False),
    ("N11-G12", "Expected CRC vs high-prob guarantee distinction",
     False),
    ("N11-G13", "Rank invariance and gate bound proof correct",
     False),
    ("N11-G14", "Exact binomial table independently verified",
     False),
    ("N11-G15", "Family allocation valid, alternative contract "
                "labelled", False),
    ("N11-G16", "No unapproved candidate or best-fold selection",
     True),
    ("N11-G17", "Synthetic RNG registry / paired draws "
                "reproducible", False),
    ("N11-G18", "MC precision, uncertainty and true risk method "
                "reported", False),
    ("N11-G19", "Dependence / shift / tail counterexamples "
                "explicit", False),
    ("N11-G20", "Bootstrap nonregularity diagnostic not formal "
                "inference", False),
    ("N11-G21", "D1 prospective power design and valid "
                "conditional inference", False),
    ("N11-G22", "Fresh data feasibility verified or BLOCKED "
                "explicitly", False),
    ("N11-G23", "H1/H2/H3a and Holm no invalid substitution",
     False),
    ("N11-G24", "Regression tests and end-to-end smoke", True),
    ("N11-G25", "Actual CPU runtime, 0 GPU h", False),
    ("N11-G26", "Public artifacts aggregate-only; no credentials "
                "or restricted data", True),
    ("N11-G27", "Versioned artifact hash/readback (if approved "
                "upload)", False),
    ("N11-G28", "Checkpoint row insertion and Telegram status "
                "(if approved)", False),
    ("N11-G29", "Clear final decision, scientific limitations "
                "and stop criterion", False),
]

HARD_GATES = {g for g, _c, h in N11_GATES if h}

# Gates that must have actual pass evidence for synthetic
# execution (protocol §12: hard gates before synthetic
# execution are G01–G04; G06/G16/G24/G26 are hard gates whose
# failure also stops the run).
CRITICAL_GATES = {
    "N11-G01", "N11-G02", "N11-G03", "N11-G04", "N11-G06",
    "N11-G16", "N11-G24", "N11-G26",
}


def n11_gate_record(gate_id: str, status: str, evidence: str = "",
                    detail: str = "") -> dict:
    """One N11 gate record. Raises on an invalid status (fail
    closed)."""
    criterion = dict((g, c) for g, c, _h in N11_GATES).get(gate_id, "")
    return reporting.gate_record(gate_id, criterion, status,
                                 evidence, detail)


def evaluate_gates(evidence: dict) -> list:
    """Evaluate all 29 gates from an evidence dict (gate_id ->
    (status, evidence_text, detail)). Gates without evidence are
    NOT_RUN (never PASS by default). A failed HARD gate is
    recorded as FAIL with a blocker note."""
    records = []
    for gate_id, _criterion, hard in N11_GATES:
        if gate_id in evidence:
            status, ev, detail = evidence[gate_id]
            if hard and status == "FAIL":
                detail = (detail + " [HARD GATE — stops synthetic "
                          "execution]").strip()
            records.append(n11_gate_record(gate_id, status, ev,
                                           detail))
        else:
            records.append(n11_gate_record(
                gate_id, "NOT_RUN",
                "no evidence recorded in this run"))
    return records


def gates_summary(records: list) -> dict:
    """Count gate statuses; True only when no FAIL and no
    hard-gate BLOCKED. Also reports how many critical gates lack
    PASS evidence."""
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


def write_gates(evidence: dict, results_dir, run_id: str) -> tuple:
    """Evaluate all 29 N11 gates and write
    ``n11_quality_gates.json`` + ``n11_quality_gates.csv``.
    Returns ``(records, summary)``."""
    records = evaluate_gates(evidence)
    summary = gates_summary(records)
    results_dir = Path(results_dir)
    results_dir.mkdir(parents=True, exist_ok=True)
    reporting.write_json(
        {"stage": "N11", "run_id": run_id, "gates": records,
         "summary": summary},
        results_dir / "n11_quality_gates.json")
    reporting.write_csv_rows(
        records,
        ["gate_id", "criterion", "status", "evidence", "detail"],
        results_dir / "n11_quality_gates.csv")
    return records, summary


# --- N8 residual-gate closure (protocol §3) ---------------------------
# The four unresolved N8 gates as reconciled in N9's closure
# manifest (30 PASS / 2 BLOCKED / 2 NOT_RUN). Their N11
# classification is recorded, never re-scored as PASS:
#   G12 NOT_RUN — no reconciliation check defined (N11 defines
#     the private check; the check itself runs at execution).
#   G19 BLOCKED — historical coverage defect (corrected values
#     verified in N9; the N8 run stays BLOCKED as history).
#   G20 NOT_RUN — shared-draws evidence not found.
#   G23 BLOCKED — BLOCKED_POWER_DESIGN by design.
# N9-G09 stays HISTORICAL_FAIL.

N8_RESIDUAL_GATES = {
    "N8-G12": {
        "n9_closure_status": "NOT_RUN",
        "n9_closure_detail": "no reconciliation check defined",
        "n11_classification": "CHECK_DEFINED_PRIVATE",
        "note": "N11 defines the private B61/DEV intersection "
                "check (counts/hashes only in public evidence); "
                "the check itself runs at execution against the "
                "pinned N9 fold manifest.",
    },
    "N8-G19": {
        "n9_closure_status": "BLOCKED",
        "n9_closure_detail": "historical coverage defect, "
                             "corrected values in n8_*_corrected",
        "n11_classification": "HISTORICAL_BLOCKED_VERIFIED_"
                              "CORRECTION",
        "note": "Original defect is historical BLOCKED; the "
                "corrected denominator is VERIFIED_CORRECTION "
                "with replay and N9 CSV references. Never "
                "pretend the N8 run was correct.",
    },
    "N8-G20": {
        "n9_closure_status": "NOT_RUN",
        "n9_closure_detail": "shared-draws evidence not found",
        "n11_classification": "CODE_VERIFIED_TRACE_NOT_AVAILABLE",
        "note": "Implementation verification (synthetic trace "
                "through the pinned crossfit_bootstrap code) is "
                "distinct from a historical per-replicate "
                "execution trace (not recorded). If the trace is "
                "insufficient, keep historical NOT_RUN and do "
                "not upgrade bootstrap diagnostic intervals to "
                "CIs.",
    },
    "N8-G23": {
        "n9_closure_status": "BLOCKED",
        "n9_closure_detail": "BLOCKED_POWER_DESIGN by design",
        "n11_classification": "HISTORICAL_BLOCKED",
        "note": "Historical DEV-only power stays blocked. N11 "
                "synthetic prospective planning is not a "
                "reproduction and cannot retroactively establish "
                "power.",
    },
    "N9-G09": {
        "n9_closure_status": "FAIL",
        "n9_closure_detail": "N8 reconciliation 30 PASS / "
                             "2 BLOCKED / 2 NOT_RUN",
        "n11_classification": "HISTORICAL_FAIL",
        "note": "Never force PASS. A new stage-specific "
                "authorization record may permit synthetic-only "
                "work with the limitations acknowledged; "
                "real-data work remains NO-GO until a separately "
                "approved amendment addresses prerequisites.",
    },
}


def n8_residual_closure_rows() -> list:
    """One row per residual gate for n11_gate_closure.csv."""
    rows = []
    for gate_id, rec in N8_RESIDUAL_GATES.items():
        rows.append({
            "gate_id": gate_id,
            "n9_closure_status": rec["n9_closure_status"],
            "n9_closure_detail": rec["n9_closure_detail"],
            "n11_classification": rec["n11_classification"],
            "note": rec["note"],
        })
    return rows


def write_gate_closure(results_dir) -> Path:
    """Write n11_gate_closure.csv (the §3 closure table)."""
    path = Path(results_dir) / "n11_gate_closure.csv"
    reporting.write_csv_rows(
        n8_residual_closure_rows(),
        ["gate_id", "n9_closure_status", "n9_closure_detail",
         "n11_classification", "note"],
        path)
    return path


# --- Decision record (protocol §14) ------------------------------------
DECISIONS = (
    "PROSPECTIVE_DESIGN_READY_FOR_REVIEW",
    "BLOCKED_FRESH_CALIBRATION",
    "MATHEMATICAL_REFINEMENT_NOT_JUSTIFIED",
    "TARGETED_SCORE_REFINEMENT_REVIEW",
    "IMPLEMENTATION_BLOCKED",
)


def decision_record(decision: str, rationale: str, run_id: str,
                    evidence: dict | None = None) -> dict:
    """The N11 decision record. Raises on an unknown decision
    value (fail closed). The decision is a proposal for review;
    it never authorizes real-data work by itself."""
    if decision not in DECISIONS:
        raise ValueError(f"unknown N11 decision: {decision!r} "
                         f"(must be one of {DECISIONS})")
    return {
        "stage": "N11",
        "run_id": run_id,
        "decision": decision,
        "rationale": rationale,
        "evidence": evidence or {},
        "candidate_approved": False,
        "candidate_run_id": None,
        "real_data_authorized": False,
    }


def propose_decision(evidence: dict) -> dict:
    """Pre-registered descriptive proposal rule (§14). The rule
    is descriptive only; the run's decision record carries
    human_review_required: True and the reviewer confirms or
    overrides. Hard invariant failure -> IMPLEMENTATION_BLOCKED.
    No feasible fresh design -> BLOCKED_FRESH_CALIBRATION.
    Otherwise PROSPECTIVE_DESIGN_READY_FOR_REVIEW when proofs,
    simulations and the power plan are all complete; a tail
    failure that justifies a fixed score refinement ->
    TARGETED_SCORE_REFINEMENT_REVIEW; no valid improvement
    construction -> MATHEMATICAL_REFINEMENT_NOT_JUSTIFIED."""
    if evidence.get("hard_invariant_failed"):
        return {"decision": "IMPLEMENTATION_BLOCKED",
                "rationale": "a hard invariant failed during "
                             "synthetic execution"}
    if evidence.get("fresh_calibration_blocked"):
        return {"decision": "BLOCKED_FRESH_CALIBRATION",
                "rationale": "no suitable independent dataset or "
                             "feasible sample size for D1"}
    if evidence.get("tail_refinement_justified"):
        return {"decision": "TARGETED_SCORE_REFINEMENT_REVIEW",
                "rationale": "tail failure suggests a justified "
                             "fixed score refinement (separate "
                             "development / independent "
                             "calibration / test required)"}
    if not evidence.get("proofs_complete"):
        return {"decision": "MATHEMATICAL_REFINEMENT_NOT_JUSTIFIED",
                "rationale": "no valid improvement construction "
                             "established"}
    return {"decision": "PROSPECTIVE_DESIGN_READY_FOR_REVIEW",
            "rationale": "proofs and design locked, fresh-data "
                         "feasibility and power plan established; "
                         "no empirical run yet"}


# --- LaTeX tables --------------------------------------------------------
def write_latex_tables(aggregates: dict, tables_dir) -> list:
    """Tables generated from CSVs, never manually retyped.
    Returns the list of written table paths."""
    tables_dir = Path(tables_dir)
    tables_dir.mkdir(parents=True, exist_ok=True)
    made = []
    feas = aggregates.get("feasibility") or []
    if feas:
        lines = [
            r"% N11 exact feasibility (generated from "
            r"n11_feasibility.csv).",
            r"% Minimum calibration n for each k; alpha=0.10.",
            r"\begin{tabular}{rrrr}",
            r"\toprule",
            r"$k$ & 3-fold ($\delta=.05/3$) & single "
            r"($\delta=.05$) & joint ($\delta=.10/3$) \\",
            r"\midrule",
        ]
        for r in feas:
            lines.append(
                f"{r['k']} & {r['three_fold_separate']} & "
                f"{r['single_fixed_pair']} & "
                f"{r['joint_envelope_fold']} \\\\")
        lines += [r"\bottomrule", r"\end{tabular}"]
        p = tables_dir / "n11_feasibility.tex"
        p.write_text("\n".join(lines) + "\n", encoding="utf-8")
        made.append(p)
    power = aggregates.get("power") or []
    if power:
        lines = [
            r"% N11 prospective power (generated from "
            r"n11_prospective_power.csv).",
            r"% Power of the Hoeffding joint criterion "
            r"(point >= .05 and lower bound > 0), eta=.05.",
            r"\begin{tabular}{rrrrr}",
            r"\toprule",
            r"Mean gap & Var & $m$ & Power (joint) & Power "
            r"(Hoeffding $p$) \\",
            r"\midrule",
        ]
        for r in power:
            lines.append(
                f"{float(r['mean_gap']):.2f} & "
                f"{float(r['variance']):.2f} & {r['m']} & "
                f"{float(r['power_joint_point_and_lower']):.3f} & "
                f"{float(r['power_hoeffding_p']):.3f} \\\\")
        lines += [r"\bottomrule", r"\end{tabular}"]
        p = tables_dir / "n11_power.tex"
        p.write_text("\n".join(lines) + "\n", encoding="utf-8")
        made.append(p)
    return made


# --- Figures (protocol §11: exactly 5) -----------------------------------
def write_figures_n11(aggregates: dict, fig_dir) -> tuple:
    """Five N11 figures from validated aggregate tables only.
    Simulated results are labelled as simulated, never as
    medical benchmark results. Returns (made, skipped)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig_dir = Path(fig_dir)
    fig_dir.mkdir(parents=True, exist_ok=True)
    made, skipped = [], []

    def _f(row, key, default=None):
        try:
            v = row.get(key)
            return default if v in (None, "") else float(v)
        except (TypeError, ValueError):
            return default

    def _fig1():
        rows = aggregates.get("feasibility") or []
        if not rows:
            return False
        fig, ax = plt.subplots()
        for col, label in (
                ("three_fold_separate", "3-fold, delta=.05/3"),
                ("single_fixed_pair", "single, delta=.05"),
                ("joint_envelope_fold", "joint, delta=.10/3")):
            pts = sorted((_f(r, "k"), _f(r, col)) for r in rows)
            pts = [(k, n) for k, n in pts
                   if k is not None and n is not None]
            if pts:
                ax.plot([p[0] for p in pts], [p[1] for p in pts],
                        marker="o", label=label)
        ax.set_xlabel("k (order-statistic tolerance)")
        ax.set_ylabel("minimum calibration n")
        ax.set_title("Minimum eligible n vs k across budget "
                     "contracts (alpha=0.10)")
        ax.legend(fontsize=7)
        fig.tight_layout()
        fig.savefig(fig_dir / "fig_n11_01_min_n_vs_k.pdf")
        plt.close(fig)
        return True

    def _fig2():
        rows = aggregates.get("mc") or []
        if not rows:
            return False
        fig, ax = plt.subplots()
        xs, exact, obs = [], [], []
        for r in rows:
            if r.get("dist") != "uniform":
                continue
            xs.append(_f(r, "n"))
            exact.append(_f(r, "exact_failure_prob"))
            obs.append(_f(r, "observed_failure_rate"))
        pts = [(x, e, o) for x, e, o in zip(xs, exact, obs)
               if x is not None and e is not None
               and o is not None]
        if not pts:
            plt.close(fig)
            return False
        ax.plot([p[0] for p in pts], [p[1] for p in pts],
                marker="o", label="exact B(k; n, alpha)")
        ax.plot([p[0] for p in pts], [p[2] for p in pts],
                marker="x", linestyle="--",
                label="simulated failure rate")
        ax.set_xlabel("calibration n")
        ax.set_ylabel("failure probability")
        ax.set_title("Simulated vs exact failure probability "
                     "(uniform Z, MC uncertainty in table)")
        ax.legend(fontsize=7)
        fig.tight_layout()
        fig.savefig(fig_dir / "fig_n11_02_sim_vs_exact.pdf")
        plt.close(fig)
        return True

    def _fig3():
        rows = aggregates.get("utility") or []
        if not rows:
            return False
        fig, ax = plt.subplots()
        xs, u_mrv, u_simple = [], [], []
        for r in rows:
            if r.get("scenario") != "improved_ordering":
                continue
            if r.get("design") != "D1" or r.get("policy") != "mrv":
                continue
            xs.append(_f(r, "n_cal"))
            u_mrv.append(_f(r, "U_mean"))
        for r in rows:
            if r.get("scenario") != "improved_ordering":
                continue
            if r.get("design") != "D1" \
                    or r.get("policy") != "simple_a_1mb":
                continue
            u_simple.append(_f(r, "U_mean"))
        pts = [(x, a, b) for x, a, b in zip(xs, u_mrv, u_simple)
               if x is not None and a is not None
               and b is not None]
        if not pts:
            plt.close(fig)
            return False
        ax.plot([p[0] for p in pts], [p[1] for p in pts],
                marker="o", label="MRV (simulated)")
        ax.plot([p[0] for p in pts], [p[2] for p in pts],
                marker="x", linestyle="--",
                label="simple (simulated)")
        ax.set_xlabel("calibration n (D1)")
        ax.set_ylabel("mean utility U (simulated)")
        ax.set_title("Synthetic risk-utility by calibration n "
                     "(improved-ordering scenario)")
        ax.legend(fontsize=7)
        fig.tight_layout()
        fig.savefig(fig_dir / "fig_n11_03_risk_utility.pdf")
        plt.close(fig)
        return True

    def _fig4():
        rows = aggregates.get("bootstrap_max") or []
        if not rows:
            return False
        fig, ax = plt.subplots()
        xs = [_f(r, "n") for r in rows]
        th_vals = [_f(r, "theory_p_equal") for r in rows]
        ob_vals = [_f(r, "observed_p_equal") for r in rows]
        pts = [(x, t, o) for x, t, o in zip(xs, th_vals, ob_vals)
               if x is not None and t is not None
               and o is not None]
        if not pts:
            plt.close(fig)
            return False
        ax.plot([p[0] for p in pts], [p[1] for p in pts],
                marker="o", label="theory 1-(1-1/n)^n")
        ax.plot([p[0] for p in pts], [p[2] for p in pts],
                marker="x", linestyle="--", label="simulated")
        ax.set_xlabel("n")
        ax.set_ylabel("P*(M* = M)")
        ax.set_title("Bootstrap maximum degeneracy (n-out-of-n)")
        ax.legend(fontsize=7)
        fig.tight_layout()
        fig.savefig(fig_dir / "fig_n11_04_bootstrap_max.pdf")
        plt.close(fig)
        return True

    def _fig5():
        rows = aggregates.get("power") or []
        if not rows:
            return False
        fig, ax = plt.subplots()
        gaps = sorted({float(r["mean_gap"]) for r in rows
                       if r.get("mean_gap") not in (None, "")})
        for gap in gaps:
            pts = sorted(
                (_f(r, "m"), _f(r, "power_joint_point_and_lower"))
                for r in rows if float(r["mean_gap"]) == gap)
            pts = [(m, p) for m, p in pts
                   if m is not None and p is not None]
            if pts:
                ax.plot([p[0] for p in pts], [p[1] for p in pts],
                        marker="o", label=f"mean gap {gap:.2f}")
        ax.set_xscale("log")
        ax.set_xlabel("test clusters m (log scale)")
        ax.set_ylabel("power (joint criterion)")
        ax.set_title("Prospective power curves (Hoeffding, "
                     "eta=0.05, target 0.05)")
        ax.legend(fontsize=7)
        fig.tight_layout()
        fig.savefig(fig_dir / "fig_n11_05_power_curves.pdf")
        plt.close(fig)
        return True

    for name, fn in (
            ("fig_n11_01_min_n_vs_k.pdf", _fig1),
            ("fig_n11_02_sim_vs_exact.pdf", _fig2),
            ("fig_n11_03_risk_utility.pdf", _fig3),
            ("fig_n11_04_bootstrap_max.pdf", _fig4),
            ("fig_n11_05_power_curves.pdf", _fig5)):
        try:
            if fn():
                made.append(name)
            else:
                skipped.append(f"{name}: required aggregates missing")
        except Exception as exc:  # never crash the run on a figure
            skipped.append(f"{name}: {type(exc).__name__}: {exc}")
    return made, skipped
