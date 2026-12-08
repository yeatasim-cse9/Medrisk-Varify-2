"""N7 reporting helpers (E6/E7 / N7.06, N7.12).

Ledger rows, CSV/JSON writers, the raw-text guard, and the
Telegram message formatter. All outputs contain IDs, hashes and
numbers only — never raw dataset text, individual medical claims,
or credential values.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

from utils.metrics import round6

# Ledger statuses (protocol N7.06).
LEDGER_STATUSES = ("match", "mismatch", "unavailable",
                   "corrected_definition")

# Quality-gate statuses (protocol Part G, G3).
GATE_STATUSES = ("PASS", "FAIL", "BLOCKED", "PARTIAL", "NOT_RUN",
                 "NOT_APPLICABLE")


def write_csv_rows(rows: list, fields: list, path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({f: row.get(f, "") for f in fields})
    return path


def write_json(obj, path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2), encoding="utf-8")
    return path


def classify_reproduction(original, reproduced, tolerance: float = 1e-6,
                          rounding_decimals: int = 6) -> str:
    """Classify one reproduced metric against its original value.

    - "unavailable": either side is None (metric could not be
      recomputed or was never recorded).
    - "match": agreement after applying the original rounding
      convention (6 decimals) within ``tolerance``.
    - "mismatch": otherwise.
    Counts must match exactly (tolerance 0); callers pass
    tolerance=0 for count metrics.
    """
    if original is None or reproduced is None:
        return "unavailable"
    try:
        o = round(float(original), rounding_decimals)
        r = round(float(reproduced), rounding_decimals)
    except (TypeError, ValueError):
        return "mismatch"
    return "match" if abs(o - r) <= tolerance else "mismatch"


def reproduction_ledger_row(experiment_id: str, metric_id: str,
                            dataset: str, split: str, policy: str,
                            original, reproduced, tolerance: float,
                            source_file: str, source_sha256: str,
                            explanation: str = "",
                            resolution: str = "") -> dict:
    """One row of results/n7_reproduction_ledger.csv (N7.06)."""
    status = classify_reproduction(original, reproduced, tolerance)
    try:
        abs_diff = (None if original is None or reproduced is None
                    else abs(float(original) - float(reproduced)))
    except (TypeError, ValueError):
        abs_diff = None
    return {
        "experiment_id": experiment_id,
        "metric_id": metric_id,
        "dataset": dataset,
        "split": split,
        "policy": policy,
        "original_value": round6(original),
        "reproduced_value": round6(reproduced),
        "absolute_difference": round6(abs_diff),
        "comparison_tolerance": tolerance,
        "status": status,
        "source_file": source_file,
        "source_sha256": source_sha256,
        "explanation": explanation,
        "resolution": resolution,
    }


def discrepancy_ledger_row(ledger_row: dict, severity: str,
                           action: str) -> dict:
    """One row of results/n7_discrepancy_ledger.csv: only rows whose
    reproduction status is not 'match' belong here."""
    return {
        "experiment_id": ledger_row["experiment_id"],
        "metric_id": ledger_row["metric_id"],
        "dataset": ledger_row["dataset"],
        "split": ledger_row["split"],
        "policy": ledger_row["policy"],
        "original_value": ledger_row["original_value"],
        "reproduced_value": ledger_row["reproduced_value"],
        "absolute_difference": ledger_row["absolute_difference"],
        "severity": severity,
        "explanation": ledger_row["explanation"],
        "resolution": ledger_row["resolution"],
        "action": action,
    }


def gate_record(gate_id: str, criterion: str, status: str,
                evidence: str = "", detail: str = "") -> dict:
    """One quality-gate record (QG01–QG25). ``status`` must be one
    of GATE_STATUSES; anything else raises instead of silently
    recording an invalid status (T60)."""
    if status not in GATE_STATUSES:
        raise ValueError(f"invalid gate status {status!r}")
    return {
        "gate_id": gate_id,
        "criterion": criterion,
        "status": status,
        "evidence": evidence,
        "detail": detail,
    }


def assert_no_raw_text(paths, forbidden_markers) -> list:
    """Guard: output files must contain only IDs/hashes/numbers.
    Returns a list of violations (empty = clean). Ported from
    Phase 1 N5; the marker list is supplied by the caller."""
    bad = []
    for path in paths:
        text = Path(path).read_text(encoding="utf-8", errors="ignore")
        for marker in forbidden_markers:
            if marker in text:
                bad.append(f"{path}: forbidden marker {marker!r}")
    return bad


def format_telegram_message(stage: str, run_id: str, status: str,
                            lines: list, artifact: str = "") -> str:
    """Stage-boundary Telegram notification (protocol Part G, G1).
    Placeholders are filled from real run artifacts by the caller;
    this function never invents values and never includes tokens,
    private dataset text, individual medical claims, or sensitive
    record identifiers."""
    body = [
        "MEDRISK-VERIFY V2",
        f"STAGE: {stage}",
        f"RUN ID: {run_id}",
        f"STATUS: {status}",
        "",
    ]
    body.extend(lines)
    if artifact:
        body.append("")
        body.append(f"GitHub artifact: {artifact}")
    return "\n".join(body)
