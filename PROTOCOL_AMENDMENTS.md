# Medrisk-Varify-2 — Protocol Amendments

Log of every change to the locked protocol after it is locked.
Nothing is locked yet (`MASTER_PLAYBOOK.md` is a DRAFT), so this log
is empty by design.

## Format

Each amendment gets one row:

| Date | Section changed | Before | After | Reason | Approved by |
| :--- | :--- | :--- | :--- | :--- | :--- |

- **Date:** UTC date of the change.
- **Section changed:** file + section (e.g. `MASTER_PLAYBOOK.md §3`).
- **Before / After:** the exact old and new wording or value.
- **Reason:** why the change was needed (evidence, not preference).
- **Approved by:** who approved it (supervisor for scientific
  changes; the user for operational changes).

## Rules

- A change to a frozen config, a gate, a split, or a statistical
  rule after the playbook lock MUST be logged here before the next
  run that uses it.
- Never edit history: append a new row; never rewrite an old one.
- Amendments do not retroactively change results already recorded
  in `CHECKPOINT.md` or in a manifest.

## Log

> Pre-lock preparation entry (2026-12-09): nothing is locked yet,
> so this is a preparation record, not an amendment to a locked
> protocol. It is logged here so the N8 design decisions and
> corrections are traceable before the lock.

| Date | Section changed | Before | After | Reason | Approved by |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 2026-12-09 | N8 protocol §1.1 / `utils/n8_reporting.py` (N7 closure constants) | Protocol states the V2 value `3cde2b6b7848a2f42b1a6dadec36bd1dcd4a2101` is a "tree SHA, not a commit SHA" | Value recorded as the **commit SHA** of `3cde2b6`; true tree SHA `2f0caab749ce5a6f6bef7ef14b610ef89f8ad5dd` recorded alongside | Verified via GitHub API 2026-12-09: the value IS the commit SHA of the "N7 done" commit | Preparation record; lock approval pending |
| 2026-12-09 | `configs/n8_config.json` | Protocol §3.3 proposed config (no licence fields) | Two fields added: `"licence_status": "GRANTED"`, `"licence_evidence_ref": "DATA_LICENSING.md"` | Config must enforce the licence preflight gate (protocol §1.3 hard gate #4); licence resolved 2026-12-09 by author permission + supervisor approval (user-reported; no further evidence requested per user instruction 2026-12-09 10:37 +06) | Preparation record; lock approval pending |
| 2026-12-09 | N8 design recommendation (protocol §0) | A81 (all 81) as the proposal design | A81 retrospective + B61 (DEV-disjoint, CAL+TEST only) as main amended design — **PROPOSED, pending user approval** | 20 of the 81 clusters selected the scorer/parameters/comparator on DEV; A81 cannot support an unconditional certification claim | PROPOSED; user approval pending |
| 2026-12-09 | `utils/automation.py` allow-list | `_ALLOWED_PREFIXES` without `tables/` | `"tables/"` added (protocol §11 lists `tables/n8_results.tex` as public) | N8 LaTeX table must be pushable; `data/raw/` refusal and 50 MB cap unchanged | Preparation record; lock approval pending |

| Date | Section changed | Before | After | Reason | Approved by |
| :--- | :--- | :--- | :--- | :--- | :--- |
| — | — | — | — | — | — |
