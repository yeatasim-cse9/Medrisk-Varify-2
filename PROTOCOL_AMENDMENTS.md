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
| 2026-12-09 | N9 protocol §2 / `docs/N9_PROTOCOL.md` Amendment 1 | "User reports Telegram delivery." | "User confirmed Telegram delivery 2026-12-09 16:40 +06." | User confirmed in chat 2026-12-09 16:40 +06 that the N8 Telegram completion notice arrived; supersedes the N8 report §13 "not independently verified" note | Preparation record; user + supervisor approval 100% recorded 2026-12-09 16:39 +06; protocol NOT locked |
| 2026-12-09 | N9 protocol §2 / `docs/N9_PROTOCOL.md` Amendment 2 | "163 local passes are reported." | "164 local passes are reported." | Suite grew to 164 with regression test T69 (checkpoint-row insertion, pinning the post-V7 `update_checkpoint` fix) | Preparation record; user + supervisor approval 100% recorded 2026-12-09 16:39 +06; protocol NOT locked |
| 2026-12-09 | N9 protocol §8 / `docs/N9_METRIC_DEFINITIONS.md` §2, Amendment 3 | "hard gate a*1[V=S] as ablation only" (undefined) | Defined as diagnostic ablation `a_gated = a if V == S else 0`, distinct from `q = s·1[V=S]` | Received protocol names the ablation but never defines it; without a definition it could be confused with q | Preparation record; user + supervisor approval 100% recorded 2026-12-09 16:39 +06; protocol NOT locked |
| 2026-12-09 | N9 protocol §7.2 / `docs/N9_METRIC_DEFINITIONS.md` §7, Amendment 4 | q/s equivalence stated without an explicit condition on the CRC-count part | Condition stated explicitly: for t > 0.4, {Z > t} and {Z_s > t} coincide cluster-wise (V!=S items cannot exceed 0.4); all N8 λ_crc 0.644–0.761, so it holds for these folds — verify numerically per fold in diagnostics | CRC-count argument only goes through above the 0.4 bound; below it the gate may matter | Preparation record; user + supervisor approval 100% recorded 2026-12-09 16:39 +06; protocol NOT locked |
| 2026-12-09 | N9 protocol §7.3 / `docs/N9_METRIC_DEFINITIONS.md` §8, Amendment 5 | Counterexample: one cluster releases ten unsupported items | Noted as generic mathematics only — an HC cluster has at most 8 non-S items, so it is not realizable within HC; use 8 for a realizable version | Ten-item version exceeds the HC cluster size (2 S + 8 non-S); logical point unchanged | Preparation record; user + supervisor approval 100% recorded 2026-12-09 16:39 +06; protocol NOT locked |
| 2026-12-09 | `CHECKPOINT.md` / `docs/N9_PROTOCOL.md` Amendment 6 | No N9 row in `CHECKPOINT.md` | Preexisting N9 row added during prep (after the N8 row): script `09_root_cause_and_refinement.py`, status [ ] PENDING, GPU 0.000, artifact `configs/n9_config.json`, note "N9 root-cause analysis + targeted refinement, DRAFT — prep only, not locked" | Protocol §4.2 requires the row before real execution; added during prep with PENDING status without implying execution | Preparation record; user + supervisor approval 100% recorded 2026-12-09 16:39 +06; protocol NOT locked |
| 2026-12-09 | N9 protocol received + reviewed (prep only) | — | N9 protocol (`~/workspace/user/files/N9.md`, DRAFT, 18 sections) received 2026-12-09, reviewed, six corrections above recorded; docs built (`docs/N9_PROTOCOL.md`, `docs/N9_METRIC_DEFINITIONS.md`, `docs/N9_EXECUTION_GUIDE.md`, `docs/N8_ERRATA.md`, `docs/N9_INFERENCE_LIMITATIONS.md`); N8 errata verified against GitHub CSVs; N8 artifact commit `cc27978` (full SHA `cc27978031c78a2f0b8ce8d76ed12d3f3a859a64`) recorded | Traceability before lock; preparation only — NOT locked, no execution authorized | Preparation record; user + supervisor approval 100% recorded 2026-12-09 16:39 +06; protocol NOT locked |
| 2026-12-09 | N9 protocol LOCKED (`configs/n9_config.json`, `docs/N9_PROTOCOL.md` Amendment 7) | `protocol_status: DRAFT_PENDING_APPROVAL` | `protocol_status: LOCKED`; lock-only fields `licence_status: GRANTED`, `licence_evidence_ref: DATA_LICENSING.md`, `candidate_amendment_sha: ""` (empty — no candidate registered); approved protocol SHA-256 `e55ac09bff518b90036acb7c2a16e85600c9748a6b37ab5b14f0cbd5e3d4cf88`; locked config fingerprint `1185a05556da494f` | Lock authorizes Kaggle preflight + `--full` under the locked config; candidate replay stays blocked until a separate amendment lock | Verified locally: full suite 217 passed / 0 failed (16m06s), selftest PASSED + 7/7 synthetic, `--dry_run` VALID exit 0; first lock attempt failed validation (non-schema fields `locked_at`/`protocol_sha256`), corrected and re-verified | User + supervisor approval 100% (16:39 +06) + user blanket approval (16:42 +06) |
| 2026-12-09 | N11 protocol LOCKED (`configs/n11_config.json`, `docs/N11_PROTOCOL.md` Amendment 9) | `protocol_status: DRAFT_PENDING_APPROVAL` | `protocol_status: LOCKED`; lock-only fields `expected_run_id: n11-20261209-141001-c81564`, `lock_hash: 549c95e62ec5562343f752b5e36028b6619f436dbc488d61cb75a9502e1d3177` (fingerprint of the locked design with `lock_hash` itself empty — a hash cannot contain itself); approved protocol SHA-256 `8d1342abb9fb9cb3b08e534a998a0fe019fce5f8a857b0757afe5e2c4f27a33d`; locked config fingerprint `a381c88918a7c5c4` (post-lock dry run); DRAFT fingerprint was `57609ef640247cdc` | Lock authorizes Kaggle preflight + `--full_synthetic` (run id `n11-20261209-141001-c81564`) under the locked config; real-data mode refuses unconditionally regardless of lock; candidate replay stays blocked | Verified locally: full suite 282 passed / 0 failed / 0 skipped (independent re-run, selftest PASSED + synthetic 8/8, 999.7s), `--dry_run` VALID exit 0 after lock (modes AVAILABLE); one standalone N11-file pytest run showed T11-61 failing once while a background selftest ran concurrently — re-ran clean (64 passed) and full suite passed, so the failure was concurrent-run interference, not a prep defect | User + supervisor approval 100% for all thesis work recorded 2026-12-09 18:53 +06; blanket approval covers N11 scope |

| 2026-12-09 | N11 protocol LOCKED (`configs/n11_config.json`, `docs/N11_PROTOCOL.md` Amendment 9) | `protocol_status: DRAFT_PENDING_APPROVAL` | `protocol_status: LOCKED`; lock-only fields `expected_run_id: n11-20261209-141001-c81564`, `lock_hash: 549c95e62ec5562343f752b5e36028b6619f436dbc488d61cb75a9502e1d3177` (fingerprint of the locked design with `lock_hash` itself empty — a hash cannot contain itself); approved protocol SHA-256 `8d1342abb9fb9cb3b08e534a998a0fe019fce5f8a857b0757afe5e2c4f27a33d`; locked config fingerprint `a381c88918a7c5c4` (post-lock dry run); DRAFT fingerprint was `57609ef640247cdc` | Lock authorizes Kaggle preflight + `--full_synthetic` (run id `n11-20261209-141001-c81564`) under the locked config; real-data mode refuses unconditionally regardless of lock; candidate replay stays blocked | Verified locally: full suite 282 passed / 0 failed / 0 skipped (independent re-run, selftest PASSED + synthetic 8/8, 999.7s), `--dry_run` VALID exit 0 after lock (modes AVAILABLE); one standalone N11-file pytest run showed T11-61 failing once while a background selftest ran concurrently — re-ran clean (64 passed) and full suite passed, so the failure was concurrent-run interference, not a prep defect | User + supervisor approval 100% for all thesis work recorded 2026-12-09 18:53 +06; blanket approval covers N11 scope |
