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

| Date | Section changed | Before | After | Reason | Approved by |
| :--- | :--- | :--- | :--- | :--- | :--- |
| — | — | — | — | — | — |
