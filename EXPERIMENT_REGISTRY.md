# Medrisk-Varify-2 — Experiment Registry

One row per stage. A stage is NOT locked until its entry here says
so and `MASTER_PLAYBOOK.md` is locked. The phase-2 topic is NOT
decided yet: N7–N15 below are placeholders, explicitly not locked,
with no methods, configs, or results attached.

| Stage | Objective | Compute | Status |
| :--- | :--- | :---: | :--- |
| N00-A | Basic environment connectivity | CPU | DONE (2026-12-08) |
| N00-B | Security hardening and write verification | CPU | IN PROGRESS |
| N00-C | Research topic, literature gap and mathematical design | CPU | PENDING — topic PROPOSED (see below), not locked |
| N00-D | Protocol and statistical analysis plan lock | CPU | PENDING — blocked on N00-C |
| N7 | Independent reproducibility audit + statistical correction (E6/E7) | CPU, 0 GPU-h | IN PREPARATION — scripts, modules, tests and docs built 2026-12-08; protocol DRAFT_PENDING_APPROVAL; execution BLOCKED until N00-B DONE + N00-C/N00-D lock |
| N8 | Leakage-aware 3-fold pooled cluster-level risk certification (E8): A81 retrospective + B61 main amended, frozen MRV vs simple a(1-b), α=0.10, δ_fold=0.05/3, joint-fold bootstrap diagnostic | CPU, 0 GPU-h | IN PREPARATION — scripts, modules, tests and docs built 2026-12-09; protocol DRAFT_PENDING_APPROVAL; execution BLOCKED until preflight + design lock pass |
| N9 | TBD — pending phase-2 topic decision | TBD | PENDING — NOT LOCKED |
| N10 | TBD — pending phase-2 topic decision | TBD | PENDING — NOT LOCKED |
| N11 | TBD — pending phase-2 topic decision | TBD | PENDING — NOT LOCKED |
| N12 | TBD — pending phase-2 topic decision | TBD | PENDING — NOT LOCKED |
| N13 | TBD — pending phase-2 topic decision | TBD | PENDING — NOT LOCKED |
| N14 | TBD — pending phase-2 topic decision | TBD | PENDING — NOT LOCKED |
| N15 | TBD — pending phase-2 topic decision | TBD | PENDING — NOT LOCKED |

## Rules

- Proposed phase-2 topic (2026-12-08, NOT locked): continue
  MedRisk-Verify — "Robust Counterfactual Evidence Verification
  and Leakage-Aware Cluster-Level Risk Certification for Medical
  Large Language Models: Statistical Revalidation and
  Generalization Analysis". N7–N15 stay placeholders until N00-C
  locks the design.
- Independence distinction: Phase 2 must NOT be presented as an
  entirely independent confirmatory study if it reuses previously
  examined Phase 1 test data; genuinely independent validation
  needs an appropriately isolated evaluation population.

- No GPU run for any N7–N15 stage until the playbook is locked and
  that stage's row is updated with its objective, script, and gates.
- N7 preparation (2026-12-08): the N7 protocol was received and
  the preparation work built — `scripts/07_reproducibility_and_stats.py`,
  `utils/` N7 modules, `tests/` (T01–T60 + S1–S6), `configs/n7_config.json`,
  `docs/N7_PROTOCOL.md`, `docs/N7_EXECUTION_GUIDE.md`,
  `docs/N7_METRIC_DEFINITIONS.md`, `STATISTICAL_ANALYSIS_PLAN.md`.
  Preparation is explicitly allowed by the N7 protocol (Part A);
  EXECUTION is still blocked: the script refuses all execution
  modes while `protocol_status` is DRAFT_PENDING_APPROVAL, and
  N00-B was still IN PROGRESS at preparation time. N8–N15 remain
  placeholders with no methods, configs, or results.
- N8 preparation (2026-12-09): the N8 protocol was received
  (DRAFT FOR REVIEW) and the preparation work built —
  `scripts/08_crossfit_certification.py`,
  `utils/crossfit.py`, `utils/crossfit_bootstrap.py`,
  `utils/n8_reporting.py`, `tests/` (T01–T63 + §6.3 synthetic
  diagnostics), `configs/n8_config.json`,
  `docs/N8_PROTOCOL.md`, `docs/N8_EXECUTION_GUIDE.md`,
  `docs/N8_METRIC_DEFINITIONS.md`,
  `docs/N8_STATISTICAL_ANALYSIS_PLAN.md`. Preparation is
  explicitly allowed by the N8 protocol (conditional GO);
  EXECUTION is still blocked: the script refuses all empirical
  modes while `protocol_status` is DRAFT_PENDING_APPROVAL
  (verified: exit 2 with a clear refusal), and the design lock
  is pending. Licence status is GRANTED (author permission +
  supervisor approval, recorded 2026-12-09; evidence
  `DATA_LICENSING.md`) — the licence no longer blocks; the
  design lock does. N9–N15 remain placeholders with no methods,
  configs, or results.
- Each stage, once defined, gets: predefined scientific objective,
  implementation tests, success criteria, failure criteria, and
  required artifacts — before it runs.
- Phase 1 (N0–N6) is recorded in the phase-1 repo, not here; its
  honest summary is in `docs/PHASE_1_AUDIT.md`. Do not redo
  finished work.
