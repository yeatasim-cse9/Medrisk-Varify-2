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
| N8 | Leakage-aware 3-fold pooled cluster-level risk certification (E8): A81 retrospective + B61 main amended, frozen MRV vs simple a(1-b), α=0.10, δ_fold=0.05/3, joint-fold bootstrap diagnostic | CPU, 0 GPU-h | DONE (2026-12-09) — run n8-20261209-091500-v1, Kaggle V7, 30m49s CPU, 0 GPU-h; selftest 138 passed / 25 skipped, synthetic 7/7; audit 3/3 caches verified; folds A81 [27,27,27] / B61 [21,20,20]; pooled A81 U 0.037, B61 U 0.033, paired diff 0.0 (MRV = simple everywhere); bootstrap diagnostic CIs A81 [0.0, 0.148], B61 [0.0, 0.131]; H2 NOT established (p = NA); H3a SciFact joint p 0.2977 NOT supported, HealthFC 0.0105 supported; Holm PENDING_N8; power BLOCKED_POWER_DESIGN; gates 8 PASS / 0 FAIL / 26 NOT_RUN; 6/6 figures; report docs/N8_FINAL_REPORT.md |
| N9 | Root-cause analysis + targeted policy refinement (E9): explain N8's zero MRV advantage (paired diff 0.0, both designs) via score separation, verdict-gate and certification-bottleneck decomposition; prespecified α×δ\* sensitivity + influence diagnostics; H1/X2 scope closure; one conditional candidate gate; decision STOP_AND_REPORT / DESIGN_REFINEMENT / TARGETED_INFERENCE_REQUIRED | CPU, 0 GPU-h | **LOCKED (2026-12-09 17:41 +06)** — config fingerprint `1185a05556da494f`; licence GRANTED (ref DATA_LICENSING.md); candidate amendment none registered (`candidate_amendment_sha: ""`); approved protocol SHA-256 `e55ac09bff518b90036acb7c2a16e85600c9748a6b37ab5b14f0cbd5e3d4cf88`. Verified locally: full suite 217 passed / 0 failed (16m06s), selftest PASSED + 7/7 synthetic, `--dry_run` VALID. Prep + lock upload DONE 2026-12-09 ~17:49 +06 (repo 80 → 87, HEAD `e855754`); V1 false refusal fixed and uploaded (repo → 91, HEAD `2de0f41`); V2 preflight PASSED; V3 `--full` DONE 2026-12-09 18:33 +06 (run `n9-20261209-123000-v1`, 98.6s CPU, 0 GPU-h): gates **28 PASS / 1 FAIL (N9-G09)** / 0 BLOCKED / 0 NOT_RUN; **decision proposed DESIGN_REFINEMENT** (CRC-final gap 0.3115, AUROC 0.874; candidate NOT approved); corrected coverage A81 0.014815 / B61 0.016393; repo 91 → 97, HEAD `9c31ae1`; CHECKPOINT "N9 DONE — DECISION RECORDED"; Telegram confirmed by user 18:33 +06; full report `docs/N9_FINAL_REPORT.md`. Next: N9.09 review. Decision-point rule: `--full` stops after the N9.08/decision report; `--candidate` refuses unless separately locked. E10 window inference NOT authorized. |
| N10 | TBD — pending phase-2 topic decision | TBD | PENDING — NOT LOCKED |
| N11 | Mathematical design refinement + prospective calibration (E13): Theorems A–D (order-statistic certification, CRC + final max rule, rank invariance, frozen gate bound), exact feasibility table, distribution-free MC checks, paired synthetic utility simulation (7 scenarios), bootstrap-max diagnostic, counterexamples, prospective power design (§9), D1 recommended prospective amendment (one frozen independent calibration set + one untouched test set) | CPU, 0 GPU-h | LOCKED 2026-12-09 20:10 +06 (run id `n11-20261209-141001-c81564`); lock_hash `549c95e62ec55623…`, post-lock fingerprint `a381c88918a7c5c4`; V3 `--full_synthetic` SUCCEEDED 22:51–23:03 +06 (485.6s, decision PROSPECTIVE_DESIGN_READY_FOR_REVIEW, gates 26/0/1/2). Publication re-lock 23:04 +06 (Amendment 10): `expected_run_id: n11-20261209-170421-996397`, `allow_push: true`, `lock_hash: 021ee04de4977d17…`, fingerprint `9ef0b3053c95de68` — V3 cannot be published as-is (`--publish_verified` needs `allow_push=true` + fingerprint match; flipping the flag changes it), so the deterministic run repeats under the new run id (V4 full, V5 publish). V4 (23:24–23:39 +06) reproduced V3 exactly but publish FAILED at `git pull --rebase` (unstaged repo-root CSV); fixed in `utils/automation.py` (stash around rebase) + T11-61 temp-dir fix, suite 283 passed, uploaded HEAD `754f97f`. **V5 SUCCEEDED 2026-12-10 00:21–00:29 +06 (491.4s, 0 GPU-h): decision PROSPECTIVE_DESIGN_READY_FOR_REVIEW, gates 26/0/1/2; 32 aggregate files published (commit `17c5486`); Telegram sent, user-confirmed 01:09 +06. CHECKPOINT.md N11 → DONE ("N11 SYNTHETIC COMPLETE — REVIEW REQUIRED", inserted manually — script never calls update_checkpoint; G27/G28 stay NOT_RUN in the gates record, satisfied in substance per report §8). Part L report `docs/N11_FINAL_REPORT.md` uploaded (report §8 corrected 2026-12-10: 8 manifest files not 9; 30 hash-verified at publish). N9.09 decision ACCEPTED_WITH_CORRECTIONS (DESIGN_REFINEMENT accepted; six manuscript corrections in protocol Amendments 2–7); user + supervisor 100% approval for all thesis work recorded 2026-12-09 18:53 +06. Files: `configs/n11_config.json`, `scripts/11_mathematical_design_refinement.py`, `utils/n11_theory.py`, `utils/n11_simulation.py`, `utils/n11_reporting.py`, tests T11-01–T11-65, `docs/N11_PROTOCOL.md`, `docs/N11_MATHEMATICAL_PROOFS.md`, `docs/N11_PROSPECTIVE_CALIBRATION_PLAN.md`, `docs/N11_EXECUTION_GUIDE.md`, `docs/N11_FINAL_REPORT.md`, `manifests/n11/n11_review_manifest.json`. Next: human review of D1 + fresh-dataset question; NO real-data work until a separately approved amendment. |
| N13 | Prospective dataset feasibility (N13.01, metadata only) | — | 0 GPU-h | DONE 2026-12-10 01:33–01:40 +06 (review `n13-20261209-193735-5877d5`, 0 GPU-h, no data access/inference) | Protocol received 2026-12-10 01:33 +06 (`~/workspace/user/files/N13.md`, review draft). C1 arXiv:2611.41125 (Zhang et al., 30 Nov 2026): NO public release/licence found; question-level LLM-generated states, no S/C/X/I mapping. C2 HealthVer (Sarrouti et al. 2021): CC BY 4.0 per README (no LICENSE file); 14,330 pairs, 3-way claim-level labels, no conflict state/candidate answers. **DECISION: BLOCKED_FRESH_CALIBRATION** (no feasible resource verified); N11-G22 stays BLOCKED. Files: `docs/N13_DATASET_FEASIBILITY.md`, `results/n13/n13-20261209-193735-5877d5/` (metadata CSV 55 rows, decision JSON, gate closure 9 gates, evidence ledger 14 items). Next per protocol §9: N14 audit + N15 thesis; manuscript drafting may begin. |
| N12 | TBD — pending phase-2 topic decision | TBD | PENDING — NOT LOCKED |
| N13 | TBD — pending phase-2 topic decision | TBD | PENDING — NOT LOCKED |
| N14 | Final independent reproducibility, scientific audit and evidence freeze | — | 0 GPU-h | DONE 2026-12-10 11:03 +06 (run `n14-20261210-035456-ec919c`, lock_hash `2bd0c0e19fe01352…`, fingerprint `bd0cd5dabdf6bc51`, allow_push=true) — DECISION **READY_FOR_N15_WITH_LIMITATIONS** | Protocol received 2026-12-10 08:18 +06 (`~/workspace/user/files/N14.md`, Rev 1, SHA-256 `71d2c04f…`). Prep COMPLETE 09:37 +06: suite 329 passed / 0 failed / 0 skipped, synthetic 8/8; dry run VALID; refusals exit 2 while DRAFT. Independent verification fixed D-018 (N9 table exists, now RESOLVED) and the allow_push pin (now a lock decision) before lock. 11 work packages N14.01–N14.11, tests T14-01–T14-36, gates N14-G01–G32. Kaggle: preflight V1 failed (2 test failures, fixed), V2 passed (295/0/35); full audit V3 blocked (G07 + G28 prep bugs, fixed), V4 READY (30 PASS / 2 NOT_RUN); V5 publish refused (stale run-state decision, re-finalisation fix); V6 full + publish SUCCEEDED (selftest 297/0/36, synthetic 8/8, 26 aggregate files in commit `7d5f6b6`, verified by readback). Telegram delivery confirmed by user 2026-12-10 11:05 +06. Part L report `docs/N14_FINAL_REPORT.md`. Open limitations: D-011, D-012, D-016; historical N9-G09 FAIL, N8-G23 BLOCKED, N11-G22 BLOCKED; H1/H2/H3a/H3b not established; Holm incomplete; historical power BLOCKED; D1 prospective, blocked on fresh calibration. Next: N15 manuscript from the N14 evidence freeze. |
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
- N8 completion (2026-12-09): integrated `--full` run
  `n8-20261209-091500-v1` (Kaggle V7, 30m49s CPU, 0 GPU-h)
  SUCCEEDED after V1/V2/V5 failures (see failure history in
  `docs/N8_FINAL_REPORT.md` §2). Headline: pooled A81 U 0.037,
  B61 U 0.033, paired diff 0.0 (MRV = simple everywhere); H2 NOT
  established (p = NA, diagnostic intervals only); H3a SciFact
  joint p 0.2977 NOT supported, HealthFC 0.0105 supported; Holm
  PENDING_N8; power BLOCKED_POWER_DESIGN; gates 8 PASS / 0 FAIL /
  26 NOT_RUN; 6/6 figures; 37 artifacts pushed. Report:
  `docs/N8_FINAL_REPORT.md` (Part L, from verified artifacts).
  Checkpoint deviation: the run's `update_checkpoint` found no
  N8 table row (same class as N7 V6) — row added locally after
  the run, pending upload. Next: draft final Results &
  Discussion in LaTeX; N9 requires independent review after N8.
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
- N9 preparation (2026-12-09, docs only — no code, no config, no
  Kaggle run, no GitHub push): the N9 protocol was received
  (`~/workspace/user/files/N9.md`, DRAFT) and reviewed; the
  preparation work built — `docs/N9_PROTOCOL.md` (faithful copy
  of all 18 sections plus a dated amendments section recording
  six review corrections), `docs/N9_METRIC_DEFINITIONS.md`,
  `docs/N9_EXECUTION_GUIDE.md`, `docs/N8_ERRATA.md` (coverage
  correction, values verified against the N8 GitHub CSVs),
  `docs/N9_INFERENCE_LIMITATIONS.md`, a preexisting N9 PENDING
  row in `CHECKPOINT.md`, and registry/amendment/changelog
  entries. Protocol DRAFT — NOT LOCKED; execution BLOCKED until
  lock. Decision-point rule: `--full` stops after the N9.08 /
  decision report (STOP_AND_REPORT / DESIGN_REFINEMENT /
  TARGETED_INFERENCE_REQUIRED); `--candidate` refuses unless
  separately locked; E10 window inference NOT authorized. N8
  historical files are immutable; corrected values live under
  `results/n9/`. N10–N15 remain placeholders with no methods,
  configs, or results.
- Each stage, once defined, gets: predefined scientific objective,
  implementation tests, success criteria, failure criteria, and
  required artifacts — before it runs.
- Phase 1 (N0–N6) is recorded in the phase-1 repo, not here; its
  honest summary is in `docs/PHASE_1_AUDIT.md`. Do not redo
  finished work.
