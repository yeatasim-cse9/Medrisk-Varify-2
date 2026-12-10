# N14 — Final Independent Reproducibility, Scientific Audit and Evidence Freeze

**Part L — Final completion report**

- Run ID: `n14-20261210-035456-ec919c`
- Decision: **READY_FOR_N15_WITH_LIMITATIONS**
- Stage: N14 (Phase 2, Module E14)

## 1. Execution identity

- Protocol: `~/workspace/user/files/N14.md`, Revision 1, 10 December 2026, SHA-256 `71d2c04f59c35dd9feba8d0027f7b093f6d26c1f6fab4e2ba5f95e883ed08f15`.
- Config: `configs/n14_config.json`, LOCKED 2026-12-10 09:54 +06; lock_hash `2bd0c0e19fe013524c94f35937d8e9b142d6111c7bdf381a685df5e65d3d7290`; fingerprint `bd0cd5dabdf6bc51` (full `bd0cd5dabdf6bc516f0a966f8d38215d79e14f6d58a8b43ffcdea77aa3b2419f`); `allow_push=true` fixed at lock.
- Source commits: Phase 1 read-only `yeatasim-cse9/medrisk-verify @ 2e4e8ecd32d33333fb8a0577b509a2ab4e760519`; V2 review baseline `038c2f12fcebef7e175d77caf6b56d01f510e749`.
- Kaggle notebook: `medrisk-verify-2-n14-final-audit` (`https://www.kaggle.com/code/yeatasimbillah/medrisk-verify-2-n14-final-audit`), private, CPU / no accelerator, Internet ON, exactly the four V2 secrets (`GITHUB_TOKEN_V2`, `GITHUB_REPO_V2`, `TG_BOT_TOKEN_V2`, `TG_CHAT_ID_V2`), no Phase 1 secrets.
- Runs (all times Asia/Dhaka, 2026-12-10): preflight V1 FAILED 10:16–10:21 +06 (2 test failures, fixed); preflight V2 PASSED 10:23–10:29 +06 (295 passed / 0 failed / 35 skipped); full audit V3 10:29–10:34 +06 (decision AUDIT_BLOCKED_CRITICAL_EVIDENCE — two prep bugs, G07 + G28); full audit V4 10:38–10:47 +06 (decision READY_FOR_N15_WITH_LIMITATIONS); full + publish V5 10:47–10:53 +06 (publish refused on a stale run-state decision — missing re-finalisation, fixed); full + publish V6 10:55–11:03 +06 (scriptVersionId `380633111`, 74.4 s total, full audit 40.9 s, **publish COMPLETE**).
- Environment (published manifest): Python 3.13.18, NumPy 2.1.3, SciPy 1.16.3, seed 20261207, device CPU, **GPU 0.0 h**.
- Publication commit: `7d5f6b6f4e8d37fa8d3a2d3c7b9a4a47ff6748e5` ("N14: publish verified aggregates n14-20261210-035456-ec919c", parent `51ebb14`, +1,723 lines, 0 deletions). Execution commit at publish: `51ebb14` ("N14: V5 fix (re-finalise manifest/state/freeze after G28 scan)").

## 2. Scope and authorization

Audit of the existing study only; no new data, no new inference, no GPU, no candidate, no parent write, no external evaluation, no human annotation. All allow flags false except `allow_private_existing_cache_replay=true` and `allow_push=true` (lock decision). V2-only secrets; exact destination allow-list; no token in URL/argv/logs. The blanket approval recorded 2026-12-09 18:53 +06 (user and supervisor, 100% for all thesis work) covers the protocol steps, lock, runs, aggregate publication and Telegram notice; it does not cover unrelated purchases, external communications, credentials or destructive actions. Public artifacts are aggregate-only: no item scores, no cluster ID lists, no raw evidence, no per-cluster registry lists. The N9 fold-manifest ID exposure is a documented policy mismatch (D-008); N14 does not republish ID lists and does not rewrite history.

## 3. Prerequisites

- N7 (run `n7-20261208-190717-f6b933`): corrected H1 +0.0441, CI [−0.063, 0.150], p_corrected 0.4129, **not established**; H2 primary NOT_RUN; H3a only partially supported; 40/42 selected metrics reproduced, 2 genuine joint paired-objective mismatches preserved.
- N8 (run `n8-20261209-091500-v1`, artifact commit `cc27978`): pooled A81 U = 0.037037 (6/162), B61 U = 0.032787 (4/122); paired difference 0.0 both designs; H2 **not established**, formal p = NA; H3a SciFact joint p 0.2977 (not supported), HealthFC joint p 0.0105 (secondary, nominal).
- N9 (run `n9-20261209-123000-v1`): decision DESIGN_REFINEMENT; gates 28 PASS / 1 FAIL (**N9-G09**, N8 reconciliation 30 PASS / 2 BLOCKED / 2 NOT_RUN) / 0 BLOCKED; corrected coverage A81 0.014815, B61 0.016393; CRC-final gap 0.3115 > 0.05; candidate NOT approved. N9 decision accepted with corrections under N11 §2.
- N11 (run `n11-20261209-170421-996397`, publish `17c5486`): decision PROSPECTIVE_DESIGN_READY_FOR_REVIEW; gates 26 PASS / 0 FAIL / 1 BLOCKED (**N11-G22**, fresh-data feasibility) / 2 NOT_RUN (G27/G28, satisfied in substance at publish, never back-edited); D1 recommended prospective design, **not executed**.
- N13.01 (review `n13-20261209-193735-5877d5`): decision **BLOCKED_FRESH_CALIBRATION** — no feasible fresh dataset verified among the resources reviewed under locked criteria (C1 arXiv:2611.41125: no public release/licence; C2 HealthVer: no conflict state, no candidate answers). This is a scoped stop, not proof no dataset exists anywhere. N11-G22 stays BLOCKED. N10/N12 DEFERRED/OMITTED_IN_FINAL_SCOPE; N13-B BLOCKED_NOT_RUN.

## 4. Artifact inventory and SHA checks

- 52/52 pinned sources fetched, 0 missing; all integrity checks PASS (14/14 in `n14_integrity_checks.csv`).
- Published run files: **26** (8 manifests, 16 results CSVs, 2 LaTeX tables) under `manifests/n14/n14-20261210-035456-ec919c/`, `results/n14/n14-20261210-035456-ec919c/`, `tables/n14/n14-20261210-035456-ec919c/`. The artifact manifest lists 23 files (itself, the run-state JSON and the freeze are hashed separately and recorded in the freeze, to avoid a self-referential loop); publish-time hash verification passed for all 23.
- Text-normalized reads are content-only, not hash-verified; binary files are SHA-256 verified without newline normalization.
- No files missing; no failed checks. The N11 32/30 manifest-count correction (report §8: 8 manifest files, 30 hash-verified at publish) is preserved.

## 5. Independent replay

Checks actually executed (REP-01–REP-09, `n14_replay_checks.csv`): 7 PASS, 1 PARTIAL, 1 BLOCKED.

- Cache replay AVAILABLE (G09 PASS): the five pinned prediction caches were downloaded from the public Phase 1 GitHub releases into the run work dir and hash-verified — `hc_item_profiles.parquet` (53,995 B), `e1_mei_scores.parquet` (43,891 B), `hc_window_scores.parquet` (186,133 B), `e3_native_scores.parquet` (228,050 B), `e4_medhallu_scores.parquet` (201,638 B). Fold-registry hashes match the published N9 manifest exactly (A81 `fc929f27…`, B61 `959c3abe…`); pooled replay matches bit-for-bit in both designs and both policies; AUROC spot-check exact (DEV continuous_s 0.87375, TEST MRV 0.7842).
- REP-08 PARTIAL — bootstrap shared-draw code verification only: joint base-fold resampling is present in `utils/crossfit.py` source; the historical per-replicate execution trace is unavailable. This is distinct from a historical trace (N8-G20 stays a trace gap, D-011 OPEN). The 10,000-replicate bootstrap was NOT re-run merely to turn a gate PASS.
- REP-09 BLOCKED — N6 caches (`m1_7b_scores.parquet`, `n6_scores.parquet`) remain BLOCKED_SCHEMA_PENDING; no replay performed; N6 values stay REPORTED_ONLY (D-012 OPEN).
- Reference methods: independent small Python/NumPy/SciPy calculations; production aggregation was never reused for the check. Feasibility tables (D0 39/58/75/91/106/120; D1 29/46/61/76/89/103; δ=.10/3 33/51/66/81/96/109) and Hoeffding thresholds (2397 one-sided, 2952 two-sided) all verified exact.

## 6. Corrected final results

Master results: 79 rows — 49 VERIFIED_SOURCE, 22 VERIFIED_CACHE_REPLAY, 4 VERIFIED_ARITHMETIC, 4 REPORTED_ONLY (M-008 scorer selection Macro-F1 0.730; M-009 frozen config; M-031 7B vs 1.5B paired objective; M-032 retrieval vs control AUPRC/paired-acc — N6 values from the report/`n6_summary.json`, not replayed).

Canonical corrected N8-by-N9 values (recomputed from authoritative CSV counts, strict `score > threshold`, equality rejected):

| Design | Clusters | S accepted / total | Non-S accepted / total | Total accepted / all | U | Eligible-cluster any-error risk | Coverage | Unsupported among released |
|---|---|---|---|---|---|---|---|---|
| A81 | 81 | 6 / 162 | 6 / 648 | 12 / 810 | 0.037037 | 1/81 = 0.012346 | 0.014815 | 6/12 = 0.5 |
| B61 | 61 | 4 / 122 | 6 / 488 | 10 / 610 | 0.032787 | 1/61 = 0.016393 | 0.016393 | 6/10 = 0.6 |

MRV − simple U = 0 in both designs; paired difference 0.0; identical accepted sets, Jaccard 1. Fold 0 is the only positive-U fold (A81 0.111111, B61 0.095238; folds 1–2 zero). B61 continuous_s CRC-only U 42/122 = 0.344262 vs final 4/122 = 0.032787, gap 38/122 = 0.311475. Bootstrap diagnostic percentile ranges (NOT validated CIs): A81 [0, 0.148], B61 [0, 0.131]; 10,000 valid draws each. No new comparisons were selected by outcomes; denominators, units and interval/p status are recorded per row in `n14_master_results.csv`.

## 7. Hypothesis registry and formal-inference limitations

| Hypothesis | Decision | Key value |
|---|---|---|
| H1 (binary Macro-F1, corrected) | NOT_ESTABLISHED | +0.044128, CI [−0.063042, 0.149866], historical p 0.4129 |
| H1 four-state | NOT_ESTABLISHED | −0.003891 |
| H2 (cross-fitted, pooled) | NOT_ESTABLISHED | 0.0; formal p = NA |
| H2-D1 prospective | NOT_RUN — BLOCKED_FRESH_CALIBRATION | NA |
| H3a SciFact (primary) | NOT_SUPPORTED | NI +0.113803; retention +0.054281; joint p 0.2977 |
| H3a HealthFC (secondary) | SUPPORTED (secondary, nominal only) | NI +0.100153; retention +0.191176; joint p 0.0105 |
| H3b MedHallu | NOT_ESTABLISHED | MRV AUPRC 0.564583 vs qwen_joint 0.57152 |
| Holm (H1/H2/H3a) | INCOMPLETE | adjusted p NA — valid inputs incomplete |
| Power (historical) | BLOCKED | BLOCKED_POWER_DESIGN; N11 power table is prospective planning only |

Coverage is all accepted divided by all items — separate from supported retention. Risk is eligible-cluster any-error, not accepted-set unsupported fraction. Observed risk below α does not prove population safety. The NI margin is −0.02; the intersection-union joint p = max is valid only with valid component tests. H3a is never reported as the smallest NI p. MedHallu conditional accuracy excluding ties is not primary. The N6 retrieval comparison is descriptive/unmatched, not causal, fresh or contamination-free.

## 8. Theorem and synthetic audit

Theorem audit (10 rows): order-statistic certification (Theorem A), expected CRC + final maximum rule (Theorem B), rank invariance (Theorem C — monotone rescaling cannot solve the bottleneck), frozen gate redundancy (Theorem D — V≠S implies s≤0.4; verified against `profile_q` source), D one-way implication (`n_unique<2 ⟹ D=0` is a theorem; the converse was a cache-empirical coincidence, 810/810), bootstrap-max atom probability ≈ 1−1/e, union bound, and the standard-fact attributions (Wilks, CRC, Hoeffding, Learn-then-Test) with no invented novelty. Synthetic checks 8/8 passed (20,000 uniform + 5,000 nonuniform distribution-free checks; 20 order-statistic + 50 calibration regressions). D1 was NOT executed — it remains a prospective design, blocked on fresh calibration (N13).

## 9. Leakage, licensing, privacy, discrepancies, excluded claims

- Leakage/licensing audit (10 rows): Phase 1 read-only at the frozen commit; V2-only write target; licence GRANTED (author permission + supervisor approval, both user-reported); HealthContradict public repo has no LICENSE file (default no redistribution) — use rests on the recorded approvals, not on a repo licence. No ID lists published; fold-registry public view is counts/hashes only.
- Discrepancies (18 rows): D-011 OPEN (N8-G20 shared-draw trace gap), D-012 OPEN (N6 REPORTED_ONLY), D-016 OPEN (N7 Telegram delivery UNVERIFIED per the N7 report itself — the checkpoint's "user confirmed" line is the Day 1 smoke test, not N7). All others RESOLVED / CORRECTED / RECORDED / CLOSED, including D-018 (N9 LaTeX table exists at `tables/n9/n9-20261209-123000-v1/n9_results.tex`, 833 B, SHA-256 `9d15f8c5…`) and D-017 (the N9 closure file 404 was transient).
- Historical gates preserved (19 rows): N9-G09 FAIL (never waived or recoded); N8-G23 BLOCKED; N11-G22 BLOCKED; N8-G12/G19/G20 NOT_RUN with their recorded dispositions; N11-G27/G28 NOT_RUN in the run-time record (satisfied in substance at publish). N13 9/9 PASS does not mean D1 passed.
- Forbidden claims (see `docs/N14_FORBIDDEN_CLAIMS.md`): clinical safety, general hallucination-filtering guarantee, population risk demonstrated by benchmark, proof of superiority/equivalence, validated H2 CIs, adjusted p-values, fresh D1 outcome, absence of all leakage, all gates pass, all metrics reproduced, dataset nonexistence, invented novelty. None of these is claimed anywhere in this report.

## 10. Automated tests, skips, gate evidence

- Local full suite on the LOCKED config: **330 passed / 0 failed / 0 skipped** (329 + the allow_push lock-decision regression test), synthetic 8/8.
- Kaggle V6 selftest inside the audit: **297 passed / 0 failed / 36 skipped** (36 skips = the known Kaggle pattern — tests needing local caches/real data; locally all 283 N11 + 50 N14 tests run), synthetic 8/8.
- N14 gates (32): **30 PASS (G01–G30), 0 FAIL, 0 BLOCKED, 2 NOT_RUN (G31, G32)**. G31/G32 are conditional publish gates, evaluated NOT_RUN at full-audit time; they are satisfied in substance by the verified publish below (§12) and are NOT back-edited in the gates file — the same honest pattern as N11 G27/G28.
- Audit-process defects found and fixed during N14 (all prep bugs, not evidence problems): (1) G07 read a nonexistent `match` column — fixed to read `status` (40/42 match). (2) G28's scan result never reached the gates — fixed to always re-evaluate and recompute the decision. (3) The run state still carried the pre-scan decision after the G28 fix, so V5's publish refused — fixed by `_write_manifest_state_freeze` re-finalisation (run state, manifest and freeze all rewritten with the final decision). Each fix carries a regression test (N14 test file: 50 passed locally).
- The interim pre-scan decision line (AUDIT_BLOCKED_CRITICAL_EVIDENCE, unresolved G28) is expected in every full-audit log — the scan runs after the first write pass; the FINAL decision line and decision JSON say READY.

## 11. Figure, table and claim ledgers; frozen evidence handoff; reproducibility

- Figures: 21/21 SELECTED (registry verified; no N8 figure plots the defective coverage values — the defect affects N8 CSV fold rows, not the figures).
- Tables: 5 rows — 2 SELECTED, 2 TO_BE_GENERATED_AT_FULL_AUDIT (published as `n14_hypothesis_status.tex` and `n14_master_results.tex` in this run), 1 VERIFIED (N9 LaTeX table, 833 B, SHA-256 `9d15f8c5…`).
- Claim ledger: 20 claims, each mapped to its source; manuscript handoff in `docs/N14_MANUSCRIPT_HANDOFF.md`; forbidden claims in `docs/N14_FORBIDDEN_CLAIMS.md`; reproduction commands in `docs/N14_REPRODUCTION_COMMANDS.md`.
- Evidence freeze: `manifests/n14/n14-20261210-035456-ec919c/n14_evidence_freeze.json` — decision, config fingerprint, script SHA-256, artifact-manifest hash, run-state hash, claim-ledger hash, master-results hash, discrepancy-ledger hash, exclusions. N15 must cite this freeze version.
- Reproduction: `python scripts/14_final_scientific_audit.py --full_audit --config configs/n14_config.json --run_id n14-20261210-035456-ec919c --no_push --no_telegram` (CPU only, 0 GPU-h; the audit replays the pinned caches deterministically).

## 12. Final decision, blockers, publication and delivery record

- **Final decision: READY_FOR_N15_WITH_LIMITATIONS.** Rationale: "All critical audit requirements passed; residual scientific limitations are explicitly disclosed and every unsupported claim is excluded." Unresolved critical claims: none. `real_data_authorized: false`, `human_review_required: true`, `candidate_approved: false`, `candidate_run_id: null`.
- Remaining blockers/limitations: D-011 (trace gap), D-012 (N6 REPORTED_ONLY), D-016 (N7 Telegram UNVERIFIED); historical N9-G09 FAIL, N8-G23 BLOCKED, N11-G22 BLOCKED preserved; H1/H2/H3a/H3b not established; Holm incomplete; historical power BLOCKED; D1 prospective and blocked on fresh calibration.
- Publication: 26 aggregate files pushed in commit `7d5f6b6f4e8d37fa8d3a2d3c7b9a4a47ff6748e5` (parent `51ebb14`); independently verified on GitHub by readback — HEAD `7d5f6b6`, decision JSON READY with unresolved `[]`, gates CSV 30 PASS / 2 NOT_RUN, run state decision READY with 30 PASS / 2 NOT_RUN and selftest 297/0/36, tree listing 26 run-dir blobs (8 manifests, 16 results, 2 tables). G31 satisfied in substance (verified push + hash readback).
- Checkpoint: the publish step reported "checkpoint: updated", but the checkpoint file itself is not in the publish path set, so the N14 DONE row was inserted by a separate records upload (this report's companion commit), not by the publish commit. G32 satisfied in substance for the checkpoint part.
- Telegram: the publish step sent the notice "[N14] Audit run n14-20261210-035456-ec919c published: decision READY_FOR_N15_WITH_LIMITATIONS. Aggregate-only outputs, no item data."; delivery **confirmed by the user** (the user forwarded the received message). G32 satisfied in substance.
- Report links:
  - Final report: `docs/N14_FINAL_REPORT.md`
  - Decision: `manifests/n14/n14-20261210-035456-ec919c/n14_decision.json`
  - Master results: `results/n14/n14-20261210-035456-ec919c/n14_master_results.csv`
  - Claim ledger: `results/n14/n14-20261210-035456-ec919c/n14_claim_evidence_ledger.csv`
  - Freeze: `manifests/n14/n14-20261210-035456-ec919c/n14_evidence_freeze.json`
  - Checkpoint: `CHECKPOINT.md` (N14 DONE)

## 13. Next action

N15 manuscript only — the audit allows it, with the limitations above. No automatic new experiment. The study must not be labelled a proven superiority result. Narrative: question → frozen framework → original/corrected experiments → primary null/negative finding → root-cause diagnosis → mathematical explanation and prospective design → feasibility limitation and stop. The contribution is rigorous framework development and limitation characterization, not successful superiority.

**Stopping rule:** when the manuscript evidence is traceable and qualified, stop experiments. The goal is a rigorous B.Sc. thesis and honest research paper, not artificially positive findings or a guaranteed journal outcome.
