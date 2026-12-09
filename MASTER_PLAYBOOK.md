# Medrisk-Varify-2 — Master Playbook (DRAFT — NOT LOCKED)

> **STATUS: DRAFT SKELETON ONLY. NOT LOCKED.**
> The phase-2 topic is PROPOSED, not decided. Proposed working
> title (2026-12-08, not locked): "Robust Counterfactual Evidence
> Verification and Leakage-Aware Cluster-Level Risk Certification
> for Medical Large Language Models: Statistical Revalidation and
> Generalization Analysis" — a continuation of MedRisk-Verify, not
> an unrelated topic. This file defines the structure and the locked
> constraints, but contains NO experiment methods for N7–N15. No
> GPU run may be based on this draft. The playbook is locked only
> after the topic decision, and the lock is recorded in
> `EXPERIMENT_REGISTRY.md` and `PROTOCOL_AMENDMENTS.md`.

## Proposed scientific objectives (not locked)

- Correct all identified Phase 1 statistical and methodological
  deficiencies.
- Establish valid, leakage-aware cluster-level risk certification.
- Investigate the limitations of qualifier-aware conflict
  modelling.
- Evaluate robustness under evidence perturbation and
  distribution shift.
- Compare against competitive baselines under identical
  evaluation conditions.
- Establish independent reproducibility and transparent
  statistical reporting.

> **Independence distinction (recorded 2026-12-08):** Phase 2 must
> NOT be presented as an entirely independent confirmatory study if
> it reuses previously examined Phase 1 test data. Any genuinely
> independent validation must use an appropriately isolated
> evaluation population. This constrains the N00-C/N00-D design:
> reuse of Phase 1 test data is revalidation, not independent
> confirmation.

## Locked constraints (apply to every phase-2 experiment)

- **100% public data, 0% new human annotation, Kaggle-only compute.**
  Same constraints as phase 1.
- **GPU budget: 40 quota-hours cap, shared with phase 1.**
  Phase 1 used 4.423 / 40 h; 35.577 h nominal remaining. Do not
  assume a fresh 40 h.
- **Licences:** see `DATA_LICENSING.md`. No redistribution of
  HealthContradict (no LICENSE file; permission request sent
  2026-12-08, reply requested by 12 Dec 2026, decision point
  14 Dec 2026). HealthFC CC BY-NC-ND 4.0 — never push raw or
  transformed data. Public-repo rules + allow-list / `.gitignore`
  enforcement.
- **Reproducibility:** see `REPRODUCIBILITY.md` (frozen configs,
  manifests, seeds/version logging, no raw text in manifests,
  versioned release assets, checkpoint-first rule).
- **Quality gates:** see `docs/QUALITY_GATES.md`. A failed gate
  blocks GPU runs.

## Stages

| Stage | Status |
| :--- | :--- |
| N00-A — environment connectivity | DONE (2026-12-08) |
| N00-B — security hardening + write verification | IN PROGRESS |
| N00-C — research topic, literature gap and mathematical design | PENDING — proposed topic recorded below, not locked |
| N00-D — protocol and statistical analysis plan lock | PENDING — blocked on N00-C |
| N7 — reproducibility audit + statistical correction (E6/E7) | IN PREPARATION — scripts, modules, tests, docs built; protocol DRAFT_PENDING_APPROVAL; execution BLOCKED until N00-B + N00-C/N00-D lock |
| N8 — leakage-aware 3-fold pooled cluster-level risk certification (E8) | IN PREPARATION — scripts, modules, tests, docs built 2026-12-09; protocol DRAFT_PENDING_APPROVAL; execution BLOCKED until preflight + design lock pass; licence GRANTED 2026-12-09 |
| N9–N15 | PENDING — topic TBD, methods NOT defined in this draft |

## What locking the playbook requires

1. The phase-2 topic decision (with the supervisor).
2. The experiment list with frozen configs, datasets, and GPU
   budget — written into this file and into
   `EXPERIMENT_REGISTRY.md`.
3. The statistical analysis plan (N00-D, gate G14/G15 evidence
   in `docs/QUALITY_GATES.md`).
4. N00-B fully verified on Kaggle (all five phases PASS + manifest
   on GitHub).

Until then, this file stays a DRAFT and no N7–N15 experiment may
EXECUTE. Preparation work (scripts, tests, documentation) is
allowed — N7 preparation was built 2026-12-08 with its protocol
in DRAFT and its script refusing all execution modes until the
protocol is LOCKED, and N8 preparation was built 2026-12-09 on
the same pattern (A81 retrospective + B61 main amended designs,
joint-fold bootstrap diagnostic, protocol DRAFT_PENDING_APPROVAL,
licence GRANTED 2026-12-09) — but no Kaggle run, no GitHub push
of results, and no GPU use follows from preparation alone.
