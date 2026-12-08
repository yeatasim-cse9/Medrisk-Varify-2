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
| N7 | TBD — pending phase-2 topic decision | TBD | PENDING — NOT LOCKED |
| N8 | TBD — pending phase-2 topic decision | TBD | PENDING — NOT LOCKED |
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
- Each stage, once defined, gets: predefined scientific objective,
  implementation tests, success criteria, failure criteria, and
  required artifacts — before it runs.
- Phase 1 (N0–N6) is recorded in the phase-1 repo, not here; its
  honest summary is in `docs/PHASE_1_AUDIT.md`. Do not redo
  finished work.
