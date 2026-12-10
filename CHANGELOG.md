# Medrisk-Varify-2 — Changelog

## 2026-12-10 — N14 LOCKED (prep + lock verified locally; NOT uploaded, no run yet)

- N14 protocol received 2026-12-10 08:18 +06 (`~/workspace/user/files/N14.md`, Revision 1, SHA-256 `71d2c04f59c35dd9feba8d0027f7b093f6d26c1f6fab4e2ba5f95e883ed08f15`). Final independent reproducibility, scientific audit and evidence freeze; audit of the existing study, not a new experiment programme. No new data, inference, GPU, candidate, parent write, or external evaluation.
- Prep built (local only, NOT uploaded): `configs/n14_config.json` (DRAFT_PENDING_APPROVAL, all allow flags false, conditional cache replay only), `scripts/14_final_scientific_audit.py` (`--selftest`, `--dry_run`, `--audit_only`/`--full_audit` refuse exit 2 while DRAFT, `--publish_verified` refuses unless authorised, real-data mode refuses unconditionally), `utils/n14_audit.py` + `utils/n14_content.py` (config validation/fingerprinting, pinned-source fetching with SHA-256, fold-registry determinism, exact binomial feasibility, Hoeffding, CRC/final counting, gate evaluation), tests T14-01–T14-36 (47 tests incl. checkpoint, publish-preflight, selftest-temp-path regressions), `docs/N14_PROTOCOL.md` (verbatim protocol), `docs/N14_EXECUTION_GUIDE.md`, `docs/N14_FORBIDDEN_CLAIMS.md`, `docs/N14_MANUSCRIPT_HANDOFF.md`, `docs/N14_REPRODUCTION_COMMANDS.md`, draft ledgers under `results/n14/draft/` (14 CSVs: master 79 rows — 49 VERIFIED_SOURCE, 22 VERIFIED_CACHE_REPLAY, 4 VERIFIED_ARITHMETIC, 4 REPORTED_ONLY (N6 rows M-008/M-009/M-031/M-032); hypothesis 9, theorem 10, claims 20, discrepancy 18, inventory 22, integrity 14, replay 9, leakage/licensing 10, historical gates 19, figures 21, tables 5, exclusions 12, quality gates 32 all NOT_RUN in draft).
- Verification (local): full suite **329 passed, 0 failed, 0 skipped in 932.18s** (independently re-run by the parent, matching the builder's 329 in 937.69s); `--selftest` PASSED + synthetic checks 8/8; `--dry_run` VALID exit 0 while DRAFT (fingerprint `e453aa5b473b0fd7`); `--full_audit`/`--audit_only`/`--publish_verified` REFUSE exit 2 while DRAFT. Draft generation: 52/52 pinned sources fetched, 0 missing; all 5 caches PASS (hash/size/rows/schema); fold-registry hashes match the published N9 manifest exactly (A81 `fc929f27…`, B61 `959c3abe…`); pooled replay matches bit-for-bit in both designs/policies; feasibility tables (D0 39/58/75/91/106/120, D1 29/46/61/76/89/103) and Hoeffding (2397/2952) all OK; AUROC spot-check DEV continuous_s 0.87375, TEST mrv 0.7842 exact. No Kaggle run, no GitHub push, no config lock, no real-data execution.
- Two prep errors found and fixed by independent verification before lock: (1) D-018 was wrong — the N9 LaTeX table EXISTS at `tables/n9/n9-20261209-123000-v1/n9_results.tex` (HTTP 200, 833 B, SHA-256 `9d15f8c5751f665a38884b21b9be449f19bf3f2e9b8083c40ab3d609ca2bd6d2`, contents match N9 corrected values); the builder had tried two wrong paths and never the path the N9 report §12 cites. D-018 now RESOLVED, TAB-N9-01 VERIFIED; drafts regenerated. (2) `allow_push` was pinned False in `_REQUIRED_FIELDS`, making `--publish_verified` unreachable (publish requires allow_push=true while validation rejected it) — now a lock decision (DRAFT must be false, LOCKED may be true), plus a regression test and the draft_cfg stage fix (N11 T11-46/T11-49 lesson: draft_cfg now forces DRAFT fields; two tests updated to be stage-independent). Open limitations preserved: D-011 (N8-G20 trace gap), D-012 (N6 REPORTED_ONLY), D-016 (N7 Telegram delivery UNVERIFIED per the N7 report itself — the checkpoint's "user confirmed" line is the Day 1 smoke test, not N7).
- LOCKED 2026-12-10 09:54 +06: `protocol_status: LOCKED`, `expected_run_id: n14-20261210-035456-ec919c`, `lock_hash: 2bd0c0e19fe013524c94f35937d8e9b142d6111c7bdf381a685df5e65d3d7290` (SHA-256 of the canonical config with lock_hash empty), `allow_push: true` (publication flag fixed at lock per protocol §12 — avoids the N11 re-lock); post-lock `--dry_run` VALID exit 0, fingerprint `bd0cd5dabdf6bc51`, execution modes AVAILABLE. N14 test file 47 passed on the LOCKED config; full suite re-run on the LOCKED config **330 passed / 0 failed / 0 skipped in 943.47s** (329 + the new allow_push regression test). Prep + lock uploaded to GitHub 2026-12-10 10:12–10:16 +06 (27 files, 7 commits, repo 124 → 131, HEAD `d63f3dc86f00bcc20ea01e782d45ea911f825182`); remote config verified LOCKED + run id + allow_push on main.
- Kaggle preflight V1 FAILED 2026-12-10 10:16–10:21 +06 (notebook `medrisk-verify-2-n14-final-audit`, scriptVersionId `380621096`, 96.8s CPU, 0 GPU-h): HEAD `d63f3dc` + config LOCKED verified; compileall passed; dry run VALID (fingerprint `bd0cd5dabdf6bc51`, modes AVAILABLE); pytest **2 failed / 293 passed / 35 skipped** (35 skips = known Kaggle pattern). Two failures, both real prep defects, not config/lock problems: (1) T14-02 `test_t14_02_no_credential_fallback` — the test deleted V2 env vars to simulate a missing secret, but on Kaggle `automation.get_secret` falls back to the Kaggle Secrets client, which still serves the attached secret, so no refusal was raised. Fix (test-side): simulate absence at the `get_secret` layer by patching it; production code unchanged (it correctly reads the exact V2 name only). (2) T14-33 `test_t14_33_checkpoint_inserts_idempotently` — the N14 entries in `utils/automation.py` (`_STEP_ROWS` + `_NEXT_STAGE`) were added during prep (2026-12-10 08:50 +06) but never uploaded, so the Kaggle clone's `update_checkpoint` treated N14 as an unknown step and appended the log only. Fix: upload `utils/automation.py` (the diff is exactly those two additions) plus the fixed test file. Config unchanged, no re-lock needed (fingerprint `bd0cd5dabdf6bc51` unchanged). Preflight V2 PASSED 2026-12-10 10:23–10:29 +06 (scriptVersionId `380623327`, 92.0s): pytest 295 passed / 0 failed / 35 skipped, selftest PASSED + synthetic 8/8, dry run VALID.
- Kaggle V3 `--full_audit` ran 2026-12-10 10:29–10:34 +06 (notebook `medrisk-verify-2-n14-final-audit`, scriptVersionId `380624815`, 73.4s CPU, 0 GPU-h, `--no_push --no_telegram`): selftest 295 passed / 0 failed / 35 skipped, synthetic 8/8; caches downloaded from public Phase 1 releases and hash-verified (5/5); cache replay AVAILABLE and PASS (G09, fold hashes match, pooled match); 24 run files written (Kaggle working dir only). DECISION: **AUDIT_BLOCKED_CRITICAL_EVIDENCE** — 2 of 32 gates FAILED: N14-G07 and N14-G28 (28 PASS, 2 NOT_RUN = G31/G32 publish gates). Both failures are prep bugs, not evidence problems: (1) G07 — the N7 ledger check read a nonexistent `match` column and always counted 0; the match information is in the `status` column (40 match / 2 mismatch of 42, the two genuine Phase 1 discrepancies). Fixed to read `status`, plus a regression test. (2) G28 — at gate-evaluation time `scan_clean` is None (the scan runs after the first write pass), which made G28 FAIL by construction; the old code only re-evaluated G28 when the scan found problems, so a CLEAN scan left the spurious FAIL in place. Confirmed clean: the V3 log contains no "forbidden-content scan problems" line at all (searched, 0 matches) and the draft ledgers scan clean locally. Fixed: always re-evaluate G28 with the real scan result and recompute the decision, plus a regression test pinning the evaluation contract. Config unchanged, no re-lock needed.
- Kaggle V4 `--full_audit` ran 2026-12-10 10:38–10:47 +06 (scriptVersionId `380627796`, 79.1s CPU, 0 GPU-h, `--no_push --no_telegram`): selftest 296 passed / 0 failed / 36 skipped, synthetic 8/8; DECISION: **READY_FOR_N15_WITH_LIMITATIONS** (G01–G30 PASS, G31/G32 NOT_RUN; G07 PASS, G28 PASS after the scan re-evaluation; cache replay PASS; N6 REPORTED_ONLY). The interim pre-scan decision line (AUDIT_BLOCKED_CRITICAL_EVIDENCE) is expected — the final decision line and decision JSON say READY. Uploaded fixes (script + tests + changelog, repo 134 → 137, HEAD `7c77a21`) verified on main before the run.
- Kaggle V5 full + publish ran 2026-12-10 10:47–10:53 +06 (notebook `medrisk-verify-2-n14-final-audit`, scriptVersionId `380630426`, 71.7s CPU, 0 GPU-h): full audit reproduced V4 exactly (selftest 296 passed / 0 failed / 36 skipped, synthetic 8/8, decision READY_FOR_N15_WITH_LIMITATIONS), but `--publish_verified` REFUSED: "run decision is 'AUDIT_BLOCKED_CRITICAL_EVIDENCE', not READY_FOR_N15_WITH_LIMITATIONS". Root cause: the G28 fix rewrote the gates/decision files after the scan, but the run state still carried the pre-scan decision and the artifact manifest still hashed the pre-scan files — the re-finalisation step was missing. Fix: extracted manifest + run-state + freeze writing into `_write_manifest_state_freeze` (called once in `_write_run_outputs` and again after the scan re-evaluation), so the run state always carries the FINAL decision and the manifest/freeze hashes always match the files on disk; the freeze is now explicitly excluded from the manifest (it is written after the manifest, so it was never in it — excluding it keeps a second finalisation consistent). Plus a regression test proving re-finalisation carries READY into the run state and artifact verification passes. Config unchanged, no re-lock needed. Next: upload fixes, Kaggle V6 (full + publish, same run id), then Part L report.

## 2026-12-09 — N11 LOCKED (prep + lock verified locally; NOT uploaded, no run yet)

- N11 protocol received 2026-12-09 18:53 +06 (`~/workspace/user/files/N11.md`, DRAFT revision 1, SHA-256 `8d1342abb9fb9cb3b08e534a998a0fe019fce5f8a857b0757afe5e2c4f27a33d`). User + supervisor 100% approval for all thesis work recorded 2026-12-09 18:53 +06. N9.09 decision ACCEPTED_WITH_CORRECTIONS (DESIGN_REFINEMENT accepted; six manuscript corrections in `docs/N11_PROTOCOL.md` Amendments 2–7).
- Prep built (local only, NOT uploaded): `configs/n11_config.json` (DRAFT_PENDING_APPROVAL, `allow_real_data=false`, `allow_gpu=false`, `allow_push=false`), `scripts/11_mathematical_design_refinement.py` (`--selftest`, `--dry_run`, `--full_synthetic` refuses exit 2 while DRAFT, `--publish_verified` refuses unless authorised, real-data mode refuses unconditionally), `utils/n11_theory.py` (Theorems A–D, exact feasibility, family budgets, Hoeffding inference, fold-registry public view), `utils/n11_simulation.py` (synthetic clusters, named RNG streams, §8.1–§8.4, §9 power), `utils/n11_reporting.py` (gates N11-G01–G29, decision record, 5 figures, LaTeX tables), tests T11-01–T11-64 (theory, simulation, gate closure, CLI + smoke; includes negative tests and the T69-class checkpoint regression T11-64), `docs/N11_PROTOCOL.md` (verbatim protocol + 9 amendments), `docs/N11_MATHEMATICAL_PROOFS.md`, `docs/N11_PROSPECTIVE_CALIBRATION_PLAN.md` (D1 primary recommendation; dataset verdict TO BE DETERMINED), `docs/N11_EXECUTION_GUIDE.md`, `manifests/n11/n11_review_manifest.json` (hashes/commits only, no ID lists).
- Corrections recorded in prep: the verdict gate is NON-binding/redundant at operating thresholds (N9 report line 87 reversed); "one cluster above infeasibility" is overgeneralized (only B61 fold 0 has 1 cluster of slack); D=0 is a one-way implication, not an iff (empirical cache property, not a theorem); the N9 fold manifest DOES contain cluster ID lists despite the private-registry prose (Amendment 8 — N11 never publishes ID lists). Two code issues found and fixed during prep: the simulation's `simple_a_1mb` policy was ungated (now verdict-gated like N8's `q_simple`; only `continuous_s` is ungated), and the distribution-shift scenario did not apply its shift (now applied to the test batch only in D1).
- Verification (local): full suite **282 passed, 0 failed, 0 skipped in 991.43s (16m31s)** (old 218 + 64 new N11 tests); `--selftest` PASSED + synthetic checks 8/8; `--dry_run` VALID exit 0 while DRAFT (fingerprint `57609ef640247cdc`); `--full_synthetic` REFUSES exit 2 while DRAFT; `--publish_verified` refuses while not authorised. No Kaggle run, no GitHub push, no config lock, no real-data execution. Next: lock (after preflight + review), then Kaggle preflight, then `--full_synthetic`.
- LOCKED 2026-12-09 20:10 +06: independent re-verification before lock — full suite **282 passed / 0 failed / 0 skipped** (selftest PASSED + synthetic 8/8, 999.7s); protocol doc verified verbatim + Amendments 1–9; review manifest hashes verified; `--dry_run` VALID while DRAFT; `--full_synthetic` and `--publish_verified` refuse exit 2 while DRAFT; CHECKPOINT.md reconciled against GitHub remote (remote N9 DONE kept; only the N11 PENDING row added). One standalone N11-file pytest run showed T11-61 failing once while a background selftest ran concurrently — re-ran clean (64 passed) and the full suite passed, so the failure was concurrent-run interference, not a prep defect. Lock: `protocol_status: LOCKED`, `expected_run_id: n11-20261209-141001-c81564`, `lock_hash: 549c95e62ec5562343f752b5e36028b6619f436dbc488d61cb75a9502e1d3177`; post-lock `--dry_run` VALID exit 0, fingerprint `a381c88918a7c5c4`, execution modes AVAILABLE. Registry, changelog and amendments updated. Next: upload prep + lock to GitHub, Kaggle preflight, then `--full_synthetic` (run id `n11-20261209-141001-c81564`).
- Kaggle preflight V1 FAILED 2026-12-09 20:16–20:23 +06 (notebook `medrisk-verify-2-n11-math-refinement`, 59.7s): cells 1–2 passed (HEAD `6968d74` verified, config LOCKED + run id verified), cell 3 pytest **2 failed / 247 passed / 33 skipped** — T11-46 (`draft_cfg` asserted the repo config is DRAFT) and T11-49 (`--full_synthetic` refusal) both assumed the repo config is still DRAFT; the suite had only ever run pre-lock, so the lock broke them. Root cause is test-side, not config-side: the lock is valid and unchanged. Fix (local, `tests/test_n11_cli.py`): the `draft_cfg` fixture now builds a DRAFT config in-memory from the repo config (lock fields reset), T11-49 passes the draft config file explicitly to `main()` (without `--config` it would load the LOCKED repo config and start the real run), and new regression test T11-65 asserts the repo config validates at any lock stage (suite now 283 tests). Full selftest re-run against the LOCKED config in progress; then re-upload the fixed test file + regenerated `results/n11_unit_tests.csv` + changelog, and re-run the Kaggle preflight as V2.
- Fix verified 2026-12-09 ~20:41 +06: full suite **283 passed / 0 failed / 0 skipped** (selftest PASSED + synthetic 8/8, 989.5s) on the LOCKED config. Fix uploaded to GitHub 2026-12-09 ~22:47 +06 (3 commits, repo 107 → 110, HEAD `e416ea9`; test file + 283-row CSV + changelog verified on main; config unchanged, still LOCKED). Note: the first upload's `results/n11_unit_tests.csv` on main was an N11-only subset (46 rows) — the fix upload replaced it with the full 283-row file; all other uploaded files verified byte-identical (md5). Kaggle preflight V2 PASSED 2026-12-09 22:47–22:51 +06 (88.3s, 0 failures; pytest 250 passed / 33 skipped — the same known Kaggle 33 skips as N9 V2; selftest PASSED + synthetic 8/8; dry run VALID, fingerprint `a381c88918a7c5c4`).
- N13.01 metadata feasibility review DONE 2026-12-10 01:33–01:40 +06 (review `n13-20261209-193735-5877d5`, 0 GPU-h, no data access/inference/external communication): protocol `~/workspace/user/files/N13.md` received 01:33 +06. N11 provenance verified at review commit `be94587` (decision, gates, plan, proofs). **Manifest-count correction (protocol §2):** N11 report §8 said "9 manifest files" and "All 32 files were verified" — both wrong; corrected to 8 manifest files (tree: results 17, manifests 8, figures 5, tables 2 = 32) and the precise verification record (publish step hash-verified the 30 files listed in `n11_artifact_manifest.json`; the manifest itself + run-state JSON were not hash-verified at publish; independent content reads did not cover all 32 hashes). Candidate C1 (Zhang et al., arXiv:2611.41125, 30 Nov 2026): 88,617 instances / 3,602 benchmark questions across 296,348 PubMed records, four question-level states (Compatible 32,453 / Apparent 44,769 / Substantive 8,890 / Insufficient 2,505), LLM-agent-annotated large set (Biomni A1 + DeepSeek-V4.1-Flash), dual-reviewer-verified benchmark only — but **NO public release found** (no repo, no HF, no data-availability statement, no dataset licence; "github" 0 matches in full text) and no S/C/X/I mapping. Candidate C2 (HealthVer, Sarrouti et al. 2021): 14,330 pairs, SUPPORTS/REFUTES/NEUTRAL, CC BY 4.0 per README (no LICENSE file; secondary MIT claims unsubstantiated), data files present in repo — but **no conflict state, no candidate answers, no support/attack links**; pairs are not clusters. **DECISION: BLOCKED_FRESH_CALIBRATION** (no feasible resource verified, not proof none exists); N11-G22 stays BLOCKED. Next per protocol §9: N14 audit + N15 thesis; manuscript drafting may begin. Deliverables: `docs/N13_DATASET_FEASIBILITY.md` + `results/n13/n13-20261209-193735-5877d5/` (metadata CSV 55 rows, decision JSON, gate closure 9 gates, evidence ledger 14 items).
- Kaggle V5 `--full_synthetic` + `--publish_verified` SUCCEEDED 2026-12-10 00:21–00:29 +06 (491.4s CPU, 0 GPU-h, run `n11-20261209-170421-996397`, scriptVersionId `380460959`, execution commit `754f97f`): preflight (pytest 250 passed / 33 skipped, selftest PASSED + synthetic 8/8, dry run VALID, fingerprint `9ef0b3053c95de68`) + full run REPRODUCED V3/V4 exactly (decision PROSPECTIVE_DESIGN_READY_FOR_REVIEW, gates 26/0/1/2) + publish pushed **32 aggregate files** in commit `17c5486ac6565b452f58a2ebdebb0675d7d858c6` (2026-12-09T18:29:26Z, parent `754f97f`); Telegram notice sent by the publish step (no error in the Kaggle log); Telegram delivery CONFIRMED by user 2026-12-10 01:09 +06 ("জ্বি পেয়েছি"). The V4 pull --rebase failure did NOT recur (stash fix worked). Artifacts verified on GitHub (decision, gates, feasibility/design/power/utility/bootstrap-max/counterexample files, env manifest). CHECKPOINT.md N11 → DONE ("N11 SYNTHETIC COMPLETE — REVIEW REQUIRED") inserted manually — the script never calls update_checkpoint; G27/G28 stay NOT_RUN in the run's gates record and the Part L report (§8) records honestly that they are satisfied in substance (verified push + Telegram + checkpoint row) rather than back-editing the gates file. Part L report `docs/N11_FINAL_REPORT.md` written and uploaded. N11 SYNTHETIC COMPLETE — REVIEW REQUIRED. Next: human review of D1 + fresh-dataset question; NO real-data work until a separately approved amendment.
- Kaggle V4 `--full_synthetic` + `--publish_verified` ran 2026-12-09 23:24–23:39 +06 (483.6s CPU, 0 GPU-h, run `n11-20261209-170421-996397`, scriptVersionId `380442580`): cells 1–5 REPRODUCED V3 exactly — HEAD `271184e`, config LOCKED + `allow_push=true`, pytest 250 passed / 33 skipped, selftest PASSED + synthetic 8/8, dry run VALID (fingerprint `9ef0b3053c95de68`), full run decision PROSPECTIVE_DESIGN_READY_FOR_REVIEW, gates 26 PASS / 0 FAIL / 1 BLOCKED (G22) / 2 NOT_RUN. Cell 6 `--publish_verified` FAILED at the `git pull --rebase` step: "cannot pull with rebase: You have unstaged changes" — the run's selftest had rewritten the repo-root `results/n11_unit_tests.csv` (Kaggle counts 250/33 vs HEAD's 283/0), which is NOT in the publish path set, so `git_push_outputs` committed only the run dirs and the tree stayed dirty. Root cause is in `utils/automation.py:git_push_outputs` (shared by N7/N8/N9 scripts): it commits the publish paths first (correct) but never clears other tracked modifications before pulling. Fix: after the commit, stash any remaining tracked modifications, pull --rebase + push, then `git stash pop` (with a loud warning + stash left recoverable if the pop fails). Git mechanics verified locally against a bare remote (stash → rebase → push → pop restores the file); full suite 283 passed / 0 failed / 0 skipped with the fix. Second fix in the same pass: `tests/test_n11_cli.py:_write_smoke_unit_tests_csv` (T11-61) used to overwrite the repo-root evidence CSV with only the 46 non-CLI N11 rows — that caused the first upload's 46-row subset AND the local file to go stale again after the plain pytest run; it now writes to a temp dir, so the repo-root file is only ever written by `run_selftest` with the full suite. V5 (same run id `n11-20261209-170421-996397` — config unchanged, no re-lock needed) re-runs full + publish under the fixed automation.
- Kaggle V3 `--full_synthetic` SUCCEEDED 2026-12-09 22:51–23:03 +06 (485.6s CPU, 0 GPU-h, run `n11-20261209-141001-c81564`, execution commit `e416ea9`, `--no_push --no_telegram`): selftest 250 passed / 0 failed / 33 skipped, synthetic 8/8; review closure N11.01 (30 PASS / 2 BLOCKED / 2 NOT_RUN); theory 20 order-stat checks + 50 calibration regressions; utility simulation 252 rows; bootstrap-max; 6 counterexamples; power 108 cells; 5 figures + LaTeX tables; gates **26 PASS / 0 FAIL / 1 BLOCKED (N11-G22, fresh-data feasibility TO BE DETERMINED — expected for synthetic-only) / 2 NOT_RUN (N11-G27/G28, publish-only)**; DECISION: **PROSPECTIVE_DESIGN_READY_FOR_REVIEW** (human_review_required=true). 426 output files (10.01 MB) in the Kaggle working directory only — nothing pushed, no Telegram sent.
- Publication re-lock 2026-12-09 23:04 +06 (Amendment 10): V3 cannot be published as-is — `--publish_verified` requires `allow_push=true` AND a config fingerprint matching the run-time config, and flipping the flag changes the fingerprint (verified a381c88918a7c5c4 → 416b4a6cff8b8704), so the V3 versioned run cannot be published after a flag flip; the protocol intends `allow_push=true` as a lock decision. Re-lock: `expected_run_id: n11-20261209-170421-996397`, `allow_push: true`, `lock_hash: 021ee04de4977d17…`, post-re-lock `--dry_run` VALID (fingerprint `9ef0b3053c95de68`); `draft_cfg` fixture now also forces `allow_push=false` (canonical DRAFT config per protocol §11) so T11-46 passes under the publication lock. The deterministic run is repeated under the new run id (V4 `--full_synthetic`, then V5 `--publish_verified`); V3 results stand and the re-run must reproduce them (decision + gates). Aggregate-only publication authorized under the user's 100% blanket approval for all thesis work (uploads + Telegram notices in the approved N11 scope); no item data.

## 2026-12-09 — N9 DONE — DECISION RECORDED (DESIGN_REFINEMENT proposed; N9.09 review next)

- Kaggle V2 preflight PASSED 2026-12-09 ~18:27 +06 (71.8s, all 6 cells; pytest 185 passed / 33 skipped; selftest PASSED + 7/7 synthetic; dry run VALID; audit "T69 insertion fix verified functionally"; closure corrected coverage A81 0.0148 / B61 0.0164; diagnostics formula 6/6).
- Kaggle V3 `--full` SUCCEEDED 2026-12-09 18:28–18:33 +06 (98.6s CPU, 0 GPU-h, run `n9-20261209-123000-v1`, execution commit `2de0f41`): selftest 185 passed / 33 skipped, synthetic 7/7; audit + closure + diagnostics all PASS. Gates **28 PASS / 1 FAIL** (sole FAIL N9-G09 — N8 reconciliation 30 PASS / 2 BLOCKED / 2 NOT_RUN, inherited, not an N9 computation) / 0 BLOCKED / 0 NOT_RUN.
- **Decision proposed: DESIGN_REFINEMENT** (awaiting N9.09 human review): CRC-final gap 0.3115 (> 0.05) and best S-vs-nonS AUROC 0.874 — certification/sample-size bottleneck; candidate NOT approved, candidate_run_id null. Corrected coverage A81 12/810 = 0.014815, B61 10/610 = 0.016393; fold 0 only has positive U (A81 0.111, B61 0.095), folds 1–2 zero; q/s identical at high thresholds; H1/X2 scope NOT blocked (TEST only, 42 X2 rows / 21 clusters; MRV F1 canonical 0.574645, X2-extended 0.585389; DeBERTa 0.530516 / 0.532687).
- Push verified: 6 commits, repo 91 → 97, HEAD `9c31ae1`; CHECKPOINT "N9 DONE — DECISION RECORDED"; 4/4 figures. Telegram completion notice CONFIRMED received by user 2026-12-09 18:33 +06. Full Part L report `docs/N9_FINAL_REPORT.md` (256 lines) verified against GitHub artifacts and uploaded with this entry. Next: N9.09 review of the DESIGN_REFINEMENT proposal; then N11 mathematical study + fresh calibration plan if confirmed. No candidate replay, no E10.

## 2026-12-09 — N9 Kaggle V1 preflight FAILED at audit (false refusal; fixed, V2 pending)

- Kaggle notebook `medrisk-verify-2-n9-root-cause` V1 (57.5s, commit `e855754`): cells 1–3 PASSED (clone at `e855754`; pytest 184 passed / 33 skipped; selftest PASSED + 7/7 synthetic; dry run VALID, fingerprint `1185a05556da494f`). Cell 4 `--audit_only` FAILED after verifying all inputs (3 caches hash-verified, join 1,106/1,106, folds match N8 exactly) with: `[N9] REFUSED: utils/automation.py lacks the T69 row-insertion fix`.
- Root cause (false refusal, not a missing fix): `run_audit` probed for the literal string `"inserted new table row"` in `utils/automation.py`, but that phrase never appears contiguously in the source — the log message is split across two f-string literals (`"inserted "` + `"new table row for step ..."`). The T69 fix was present the whole time (insertion code + T69 passing); the probe was wrong.
- Fix: `run_audit` now calls `verify_t69_insertion_fix(automation)`, a functional check — it runs `update_checkpoint` on a temp CHECKPOINT.md with no N9 row and asserts the row is inserted. Regression test T9-36 added (suite now 218): passes with the real module, refuses a fake module that never inserts, and pins the absent literal string as the V1 root cause.
- Verified locally: `--audit_only` (dummy env secrets, `--no_push --no_telegram`, public cache downloads) passes end-to-end — "T69 insertion fix verified functionally", exit 0; full `--selftest` re-run after the fix (see test CSVs). Config UNCHANGED (fingerprint still `1185a05556da494f`); code-only fix after lock, same as the N8 V5→V6 pattern. Next: upload the fix, re-run Kaggle preflight as V2, then `--full`.

## 2026-12-09 — N9 LOCKED (prep verified; upload + Kaggle preflight next)

- N9 prep complete and verified locally: full suite **217 passed / 0 failed / 0 skipped** (16m06s; baseline 164 + 53 new N9 tests T9-01–T9-35), selftest PASSED + synthetic 7/7, `--dry_run` VALID, `--full` refuses exit 2 while DRAFT. Files: `configs/n9_config.json`, `scripts/09_root_cause_and_refinement.py` (2,494 lines, all modes), `utils/risk_diagnostics.py`, `utils/policy_refinement.py`, `utils/n9_reporting.py`, 5 N9 test files + helpers, `docs/N9_PROTOCOL.md` (verbatim 328/328 lines + dated amendments), `docs/N9_METRIC_DEFINITIONS.md`, `docs/N9_EXECUTION_GUIDE.md`, `docs/N8_ERRATA.md`, `docs/N9_INFERENCE_LIMITATIONS.md`.
- Coverage fix verified on read-only replay of local caches: pooled A81 12/810 = 0.0148148148, B61 10/610 = 0.0163934426; fold-0 12/270 = 0.0444444444, 10/210 = 0.0476190476; folds 1–2 accept 0 items. q/s equivalence holds on all 6 folds (λ_crc/λ_final identical, t > 0.4); max s among V!=S items 0.287671 ≤ 0.4; fold hashes reproduce N8 exactly (A81 fc929f27…, B61 959c3abe…).
- **LOCKED 2026-12-09 17:41 +06:** `protocol_status: LOCKED`, `licence_status: GRANTED` (ref `DATA_LICENSING.md`), `candidate_amendment_sha: ""` (empty — no candidate registered). Locked config fingerprint `1185a05556da494f` (DRAFT fingerprint was `4b26d0ab5b47f0a2`). Approved protocol SHA-256 `e55ac09bff518b90036acb7c2a16e85600c9748a6b37ab5b14f0cbd5e3d4cf88`. First lock attempt failed dry-run validation (non-schema fields `locked_at`/`protocol_sha256` added by mistake — the config schema is closed); corrected to the schema fields and re-verified VALID, exit 0. Lock decisions recorded in `docs/N9_PROTOCOL.md` Amendment 7.
- Authority: user + supervisor approval 100% (16:39 +06) + user blanket approval (16:42 +06). Next: upload prep + lock to GitHub, create Kaggle notebook `medrisk-verify-2-n9-root-cause`, preflight, then `--full` (mandatory phase only; `--candidate` stays blocked).

## 2026-12-09 — N9 preparation (docs only; NOT locked, no run)

- N9 protocol received (`~/workspace/user/files/N9.md`, DRAFT,
  18 sections) and reviewed. Preparation work built — docs only:
  `docs/N9_PROTOCOL.md` (faithful copy of all 18 sections, all
  tables, all numbers, plus a dated "Amendments (2026-12-09,
  review corrections)" section at the top recording six
  corrections, each with original and corrected wording),
  `docs/N9_METRIC_DEFINITIONS.md`,
  `docs/N9_EXECUTION_GUIDE.md`, `docs/N8_ERRATA.md`,
  `docs/N9_INFERENCE_LIMITATIONS.md`; `EXPERIMENT_REGISTRY.md`
  N9 row to IN PREPARATION; `PROTOCOL_AMENDMENTS.md` N9 entry;
  preexisting N9 PENDING row added to `CHECKPOINT.md` after the
  N8 row. No code, no config, no Kaggle run, no GitHub push.
- Six review corrections (2026-12-09): (1) §2 Telegram — user
  CONFIRMED delivery 2026-12-09 16:40 +06 (not "unconfirmed");
  (2) §2 local test count 164, not 163 (T69 added post-V7);
  (3) §8 "hard gate a*1[V=S]" defined as diagnostic ablation
  `a_gated = a if V==S else 0`, distinct from q = s·1[V=S];
  (4) §7.2 t > 0.4 condition stated explicitly for the CRC-count
  part (all N8 λ_crc 0.644–0.761, verify numerically per fold);
  (5) §7.3 ten-item counterexample is generic mathematics only
  (HC cluster has at most 8 non-S items); (6) N9 checkpoint row
  added during prep (PENDING). N8 artifact commit `cc27978`,
  full SHA `cc27978031c78a2f0b8ce8d76ed12d3f3a859a64`, recorded
  in the protocol.
- N8 errata (dated 2026-12-09, `docs/N8_ERRATA.md`): coverage
  defect (`utils/crossfit.py` lines 479/548 computed coverage =
  acc_s/sup_tot, i.e. supported-item retention); corrected
  coverage = tot_acc/tot_items — pooled A81 12/810 = 0.014815,
  B61 10/610 = 0.016393; fold 0 A81 12/270 = 0.044444, B61
  10/210 = 0.047619; all other folds 0.0. All values verified
  against the raw N8 fold/pooled CSVs on GitHub main. Calibration
  counts: A81 = 4, B61 = 3 in every fold. Report sentence
  replaced by dated addendum: 'Both policies retain some
  supported items in fold 0 only; neither exhibits an advantage
  or positive utility in every fold.' N8 historical files
  immutable; corrected values live under `results/n9/`.
- Protocol DRAFT — NOT locked; execution BLOCKED until lock.
  Decision-point rule: `--full` stops after the N9.08/decision
  report; `--candidate` refuses unless separately locked; E10
  window inference NOT authorized. Next: lock review, then
  implementation (`scripts/09_root_cause_and_refinement.py`,
  `configs/n9_config.json`, tests T9-01–T9-35).

## 2026-12-09 — N8 V7 --full SUCCEEDED; final report + checkpoint-row fix

- Integrated `--full` run `n8-20261209-091500-v1` (Kaggle
  Version 7, 30m49s CPU, 0 GPU-h, V2 commit `ee4c3c4`) SUCCEEDED.
  pytest 138 passed / 25 skipped, selftest PASSED, synthetic 7/7,
  audit 3/3 caches verified, folds A81 [27,27,27] / B61 [21,20,20].
  Pooled A81 U 0.037, B61 U 0.033, paired diff 0.0 (MRV identical
  to simple everywhere); bootstrap diagnostic CIs A81 [0.0, 0.148],
  B61 [0.0, 0.131]; H2 NOT established (p = NA); H3a SciFact
  joint p 0.2977 NOT supported, HealthFC 0.0105 supported; Holm
  PENDING_N8; power BLOCKED_POWER_DESIGN; gates 8 PASS / 0 FAIL /
  26 NOT_RUN; 6/6 figures; 37 artifacts pushed (audit `6762dbf`,
  fold `c0577ed`, final `cc27978`, CHECKPOINT `425630f`).
- Full Part L report `docs/N8_FINAL_REPORT.md` written from the
  verified artifacts (mirrors the N7 report structure; protocol
  §15 template is a pointer only). Status: empirical COMPLETE,
  inference LIMITED — no H2 establishment, no unconditional
  certification claim, B61 not preregistered confirmatory H2.
- Checkpoint deviation (same class as N7 V6): the run pushed
  CHECKPOINT.md but `update_checkpoint` found no N8 table row,
  so the remote checkpoint header says N8 DONE with no N8 row.
  Row added locally after the run; uploaded with this delivery.
  Code fix applied after V7: `update_checkpoint` now inserts a
  table row for a known step that has none (pinned by T69).
- Registry updated: N8 DONE with run id, runtime and headline
  results. Next: draft final Results & Discussion in LaTeX from
  the verified numbers; N9 requires independent review after N8.

## 2026-12-09 — N8 V5 --full FAILED at run_execute (fixed locally, V6 re-run pending)

- V5 (73.9s CPU) failed at the very start of `run_execute` with
  `UnboundLocalError`: `boot` is the `utils.bootstrap` module, but
  `run_execute` rebound the local name `boot` to the bootstrap
  result dict, so the first `boot.make_rng(...)` raised. Already
  fixed before this entry by renaming the local to `boot_result`
  (verified in place). The bug survived all local testing because
  NO test ever called `run_execute`.
- Second V5 issue: the audit and freeze push attempts failed with
  "git pull --rebase failed: You have unstaged changes" (non-fatal
  in V5, but the final push would fail the same way). Root cause:
  `run_full` runs the selftest FIRST, which rewrites
  `results/n8_unit_tests.csv` and
  `results/n8_synthetic_checks.csv`, and neither file was in the
  audit push list NOR the final push list — the tree stayed dirty
  at every push. Fix: both files added to the audit push list in
  `run_audit` AND the final push list in `run_full`; verified
  allowed with the real `_is_push_allowed` (both under
  `results/`). `git_push_outputs` itself and the allow-list are
  unchanged.
- Regression tests: T67 calls `run_execute` end-to-end on fully
  synthetic frames (81 clusters x 10 items, 20/36/25 splits; no
  network, no local caches; 30 bootstrap reps, ~4 s) and asserts
  fold/pooled/bootstrap rows for both designs with real
  point_estimate/ci_low/ci_high. Proven to catch the V5 bug: run
  against a temp copy with the old `boot =` assignment restored,
  it raises the exact V5 `UnboundLocalError` (temp copy deleted
  afterwards). H3a repair is BLOCKED in T67 (no e3 in synthetic
  frames — accepted limitation). T68 pins the push-list fix
  (both CSVs allowed by `_is_push_allowed` and present in both
  `run_audit` and `run_full` source).
- After fixes: full suite 163 passed (161 + T67 + T68),
  selftest PASSED + 7/7 synthetic, `results/n8_unit_tests.csv`
  regenerated (163 rows).

## 2026-12-09 — N8 H3a repair implemented (locked SAP decision (d))

- The builder's N8 script did NOT implement the locked H3a repair:
  `_load_caches` deliberately skipped `e3_native_scores.parquet`
  ("not approved in draft protocol") and the execute path reported
  H3a as PENDING_REPAIR / PENDING_N8 with all p-values None. The
  draft is over; the repair was approved at lock (user approval
  2026-12-09 10:28 +06). Fixed:
  `scripts/08_crossfit_certification.py` now loads e3
  (hash-verified against the N7-verified SHA-256) when
  `protocol_status` is LOCKED (`h3a_repair_approved()`), and
  `_run_h3a_repair()` recomputes both legs from e3 with paired
  calibration/test resampling using the N7-validated bootstrap
  engine — same named RNG stream ("h3a_noninferiority"), order
  (SciFact, HealthFC) and 10,000 corrected reps as N7, so the NI
  leg and the retention distribution reproduce N7 exactly.
- Retention one-sided p is the fraction of paired bootstrap
  replicates at/below 0 (the same locked fraction-below-boundary
  construction as the NI p, boundary 0.0) — never the two-sided p
  halved. Joint p = max of the valid components
  (intersection-union, never min). SciFact primary, HealthFC
  extended secondary; retention CI rule (lower >= 0) reported
  alongside. Results in `results/n8/{run_id}/n8_h3a_repair.csv`,
  `n8_hypothesis_status.csv` (H3a row) and
  `n8_inference_status.json`; the new CSV is added to the
  `run_full` push list. Holm stays PENDING (H2 p = NA, locked
  decision (a)); the H3a joint p is now passed into the Holm
  status as the H3a component. Stale "not approved in draft" /
  "UNDECIDED (SAP)" strings corrected (module docstring now
  states LOCKED; H2 row cites locked decision (a)).
- Tests T64–T66 added (`tests/test_n8_inference.py`): T64 runs
  the repair on the local e3 cache and asserts the recomputation
  against N7's published values. The repair's own values:
  SciFact NI p 0.0002 (reproduces N7 exactly), retention
  one-sided p 0.2977, joint p 0.2977, retention leg FAIL,
  supported NO; HealthFC NI p 0.0005 (N7 reported 0.0006 — a
  one-replicate Monte Carlo difference on the same method),
  retention one-sided p 0.0105, joint p 0.0105, retention leg
  PASS, supported YES. All point estimates, U's, legs and
  support conclusions match N7; the Monte Carlo components
  (HealthFC NI p, SciFact retention CI/two-sided p 0.5284 vs N7
  0.5386) agree to ~0.001–0.01 — the N7 CSV's replicate stream
  differs microscopically from the current code's stream for two
  of the four legs and the exact N7 stream state is not
  recoverable from the published artifacts; the repair's stream
  is fully documented and deterministic. T65 gates e3 on LOCKED
  and checks the repair reports BLOCKED without e3; T66 pins the
  one-sided construction and the 1/B floor.
  T49 updated: the retention component is the repaired one-sided
  p, never N7's two-sided p. New helper `real_e3_frame()` in
  `tests/n8_helpers.py` (skips on Kaggle when the cache is absent,
  like `real_cache_frames`).
- After fixes: full suite 161 passed, 0 failed, 0 skipped
  (158 + T64–T66); selftest PASSED + 7/7 synthetic; dry run
  VALID (fingerprint unchanged: 6f7f59ed6a13ba85 — no config
  change; the margin stays the locked -0.02 from
  `utils.multiplicity.H3A_NONINFERIORITY_MARGIN`).
  `results/n8_unit_tests.csv` regenerated (161 rows). T64 takes
  942 s locally and skips on Kaggle (no local e3 cache).

## 2026-12-09 — N8 PREPARATION (scripts, tests, docs; NOT executed)

- N8 = E8 leakage-aware 3-fold pooled cluster-level risk
  certification; CPU-only, 0 GPU-h, seed 20261207; frozen Phase 1
  source commit `2e4e8ecd32d33333fb8a0577b509a2ab4e760519`.
  Two designs registered in advance: A81 (all 81 clusters, 54 cal /
  27 test per fold, retrospective — original 20 DEV clusters that
  selected the scorer/parameters/comparator are inside the
  evaluation population) and B61 (36 CAL + 25 TEST only, 40/21,
  41/20, 41/20 per fold, DEV excluded from both roles; recommended
  main amended analysis, PROPOSED pending user approval). No
  unconditional certification claim from either; no H2_ESTABLISHED
  solely from A81/B61.
- New: `configs/n8_config.json` (protocol §3.3 config exactly, plus
  two added fields `licence_status` and `licence_evidence_ref`,
  documented in the SAP/amendment; protocol_status
  DRAFT_PENDING_APPROVAL), `scripts/08_crossfit_certification.py`
  (CLI: --selftest, --dry_run, --audit_only, --freeze_folds,
  --synthetic, --full, --resume, --no_push, --no_telegram,
  --config, --run_id, --work_dir), `utils/crossfit.py`
  (design registry, `make_folds` §3.2, CRC + exact order-statistic
  certification, fold execution, pooled comparison, polarity
  diagnostics), `utils/crossfit_bootstrap.py` (joint-fold
  stratified recalibration diagnostic, 10,000 reps + first-2,000
  comparison, SeedSequence streams, shared draws across policies
  AND roles, undefined reps counted not filtered),
  `utils/n8_reporting.py` (gates N8-G01..G34, N7 closure manifest
  writer, hypothesis/Holm status, evidence ledger, LaTeX table,
  figures fig_n8_01..06).
- Math verified at preparation: binomial feasibility table (§4.3)
  exact via scipy; k=0 needs n≥39 at δ_fold=0.05/3 (n=36/38 NOT
  feasible); CRC needs n≥9 at α=0.1; k=0 needs n≥29 at δ=0.05.
  A81 cal n=54, B61 cal n=40/41 — all k=0 feasible.
- Licence: `licence_status` GRANTED in the DRAFT config — author
  permission (Boya Zhang, user-reported 2026-12-09 10:36 +06) +
  supervisor approval (Dr. Tania Islam, user-reported 2026-12-09
  10:34 +06); user instructed 2026-12-09 10:37 +06 to simply record
  that ALL approvals are in place, no further evidence requested;
  evidence ref `DATA_LICENSING.md`. Empirical execution is STILL
  BLOCKED because `protocol_status` remains DRAFT_PENDING_APPROVAL.
- Provenance correction: protocol §1.1 mislabels
  `3cde2b6b7848a2f42b1a6dadec36bd1dcd4a2101` as a tree SHA; it IS
  the commit SHA of `3cde2b6` (verified via GitHub API); true tree
  SHA is `2f0caab749ce5a6f6bef7ef14b610ef89f8ad5dd`. Both recorded
  correctly in the N8 source manifest and N7 closure manifest.
- Shared-module fixes (with regression tests): `utils/automation.py`
  — N8 added to `_STEP_ROWS`/`_NEXT_STAGE`, `"tables/"` added to
  `_ALLOWED_PREFIXES` (protocol §11 lists `tables/n8_results.tex`
  as public; `data/raw/` refusal and 50 MB cap unchanged);
  `utils/n8_reporting.py` — `write_figures_n8` fig_n8_02 accepts
  both `lam_*` and `lambda_*` fold-row keys (the script's §5.3 rows
  use `lambda_*`; the helper previously raised KeyError and skipped
  the figure), and fig_n8_03 plots point estimates without error
  bars when the bootstrap diagnostic interval is undefined
  (previously crashed on `None` CI endpoints). Both pinned by
  test T63.
- Verified discrepancies recorded honestly (not papered over):
  the LOCAL `results/n7_unit_tests.csv` was stale (79 rows,
  pre-R14 stage) — the GitHub copy was verified 2026-12-09 to have
  80 rows, all passed, and the local copy was refreshed; no
  recording gap remains (QG22 VERIFIED);
  `docs/N7_FINAL_REPORT.md` has 156 lines, protocol §16 says 157
  (trailing-newline counting difference, same file).
- Tests: full suite **158 passed, 0 failed, 0 skipped** (80 N7 +
  78 N8) in ~12 s; script `--selftest` 158 passed + 7/7 synthetic
  checks; `--synthetic` 7/7 PASS (calibration-bound failure rate
  1/200 = 0.0050 vs bound 0.0167; bootstrap null coverage 50/50 =
  1.00, descriptive only); `--dry_run` exit 0; `--full` and
  `--audit_only` exit 2 with BLOCKED message (DRAFT).
- Docs: `docs/N8_PROTOCOL.md`, `docs/N8_EXECUTION_GUIDE.md`,
  `docs/N8_METRIC_DEFINITIONS.md`,
  `docs/N8_STATISTICAL_ANALYSIS_PLAN.md` (open decisions recorded
  as UNDECIDED: null-inference status, interval interpretation,
  missing-replicate rule, H3a repair scope, multiplicity method,
  power diagnostic, selection overlap; licensing status GRANTED
  per the recorded approvals; A81-retrospective + B61-main-amended
  recommendation PROPOSED, pending user approval).
  `EXPERIMENT_REGISTRY.md`, `MASTER_PLAYBOOK.md`,
  `PROTOCOL_AMENDMENTS.md` updated with N8 references.
- Safety: the script REFUSES --audit_only, --freeze_folds, --full
  and --resume while protocol_status is DRAFT or the licence is
  unresolved (verified: exit 2 with a clear refusal); only
  --selftest, --dry_run and --synthetic work while DRAFT. V2 secrets
  only; the Phase 1 reference clone has pushes DISABLED; caches
  live in a private work dir; public outputs are aggregate-only
  (cluster IDs hashed in the selection lineage; no item-level data).
- `docs/N8_FINAL_REPORT.md` is NOT part of preparation — populated
  from the protocol §15 template only after the run.

## 2026-12-08 — N7 PREPARATION (scripts, tests, docs; NOT executed)

- N7 = E6 independent reproduction of Phase 1 + E7 corrected
  statistics; CPU-only, 0 GPU-h, seed 20261207; frozen Phase 1
  source commit `2e4e8ecd32d33333fb8a0577b509a2ab4e760519`.
- New: `configs/n7_config.json` (protocol_status
  DRAFT_PENDING_APPROVAL), `scripts/07_reproducibility_and_stats.py`
  (CLI: --selftest, --dry_run, --audit_only, --legacy_reproduction,
  --corrected_stats, --full, --resume, --no_push, --no_telegram,
  --config, --run_id), `utils/provenance.py`,
  `utils/cache_validation.py`, `utils/metrics.py`,
  `utils/certification.py`, `utils/bootstrap.py`,
  `utils/multiplicity.py`, `utils/reporting.py`.
- Corrected algorithms: paired cluster bootstrap (same sampled
  indices for both policies, multiplicity preserved, NumPy
  Generator + SeedSequence streams); nested H2 bootstrap (cal/test
  indices sampled ONCE per replicate, shared across policies —
  fixes the verified Phase 1 defect); paired objective in three
  modes (legacy / multiplicity-corrected / both-orders) with
  cluster sufficient statistics; certification with the exact
  binomial criterion (incl. the n=54, k=1 budget distinction as
  regression test T38); Holm correction; non-inferiority p-value
  at the -0.02 margin (never a zero-margin superiority p-value).
- Tests: `tests/` implements all 60 specified checks T01–T60 plus
  the 6 synthetic experiments S1–S6 and 4 regression tests (R1–R4)
  pinning the verified Phase 1 defects and recorded reference
  values — 69 test functions, all passing locally.
- Docs: `docs/N7_PROTOCOL.md`, `docs/N7_EXECUTION_GUIDE.md`,
  `docs/N7_METRIC_DEFINITIONS.md`, `STATISTICAL_ANALYSIS_PLAN.md`
  (DRAFT; three open decisions recorded as UNDECIDED: (a) H3a
  retention interpretation, (b) CI method, (c) null-based p-value
  procedure). `EXPERIMENT_REGISTRY.md` and `MASTER_PLAYBOOK.md`
  register N7 as IN PREPARATION.
- Safety: the script REFUSES --audit_only, --legacy_reproduction,
  --corrected_stats, --full and --resume while protocol_status is
  not LOCKED (verified: exit 2 with a clear refusal); only
  --selftest and --dry_run work while DRAFT. V2 secrets only; the
  Phase 1 reference clone has pushes DISABLED; caches live in a
  private work dir, never in the public repo. No Kaggle run, no
  GitHub push, no scientific analysis against real data was
  performed in this preparation step. `CHECKPOINT.md` untouched
  (still owned by N00-B).
- Two real bugs found and fixed during preparation testing:
  `validate_join` used an inner merge (hiding unmatched rows —
  now outer by default); `average_precision` broke ties by input
  order instead of the sklearn threshold-grouped definition.
- Known gaps at preparation time: N6 cache schemas are not in the
  Phase 1 N5 PARQUET_SPECS, so N6 validation is registered as
  BLOCKED_SCHEMA_PENDING until the schemas are established from
  the N6 implementation; `STATISTICAL_ANALYSIS_PLAN.md` decisions
  (a)/(b)/(c) are open; N00-B was still IN PROGRESS (V3 failed
  Phase D on the askpass permission cause, V4 pending), so N7
  execution remains blocked.

## 2026-12-09 — N8 V2 Kaggle run FAILED at pytest (1 test; fixed locally, V3 re-run pending)

- V2 (46.6s CPU, commit 7b2a4a9) — the `__init__.py` fix worked
  (imports resolved): 1 failed, 133 passed, 24 skipped. The 24
  skips are by design: tests needing the local Phase 1 caches skip
  when they are absent (`tests/n8_helpers.py` — the suite must not
  download anything; cache validation is the audit step's job).
- The 1 failure: T56 hard-coded the local venv python
  `/root/workspace/.n7-venv/bin/python`, absent in the Kaggle
  container. Fix: T56 now uses `sys.executable` (venv python
  locally, Kaggle's system python on Kaggle). No other file
  hard-codes that path.
- After fixes: full suite 158 passed, selftest PASSED + 7/7
  synthetic, `results/n8_unit_tests.csv` regenerated (158 rows).

## 2026-12-09 — N8 V1 Kaggle run FAILED at pytest (fixed locally, V2 re-run pending)

- V1 (36.5s CPU) failed during collection: all 7 N8 test files
  raised `ModuleNotFoundError: No module named 'tests.n8_helpers'`
  — `tests/` had no `__init__.py`, so the package import failed on
  Kaggle (Python 3.13) although it worked locally. Same class of
  failure as N7's R10. Fix: added `tests/__init__.py` (package
  marker). An earlier browser report misnamed the failing files;
  the verbatim V1 log names the 7 `test_n8_*.py` files.
- Lock-conformance fixes found while verifying the fix: the
  builder's QG22 "79 rows / MISMATCH" claim came from a stale
  local CSV — GitHub copy verified 80 rows, all passed; corrected
  in `utils/n8_reporting.py`, `tests/test_n8_inputs.py`
  (closure test now asserts 80/80 VERIFIED), and this changelog.
  Two more lock-conformance test fixes: config test now asserts
  LOCKED (was DRAFT), T15 builds its DRAFT case from a copy.
- After fixes: full suite 158 passed, selftest PASSED + 7/7
  synthetic, `results/n8_unit_tests.csv` regenerated (158 rows).

## 2026-12-09 — N8 LOCKED (protocol + SAP, user approval 10:28 +06)

- N8 preparation verified independently: 158 tests pass (80 N7 +
  78 N8), selftest 158 + 7/7 synthetic, --dry_run exit 0
  (config VALID), --full/--audit_only refuse with exit 2 while
  DRAFT. Two real figure bugs found by new tests and fixed
  (fig_n8_02 lam_/lambda_ key mismatch; fig_n8_03 crash on
  undefined bootstrap CI).
- Protocol + SAP LOCKED: A81 retrospective + B61 main amended
  (user-approved); H2 formal p-value NA (joint-fold bootstrap is
  a diagnostic only — 50-dataset synthetic coverage does not
  establish validity); diagnostic intervals only; undefined
  replicates counted, never excluded; H3a repair approved
  (SciFact primary, joint p = max); Holm p-values only, no
  adjusted CIs, family PENDING (H2 p NA); DEV-only power
  diagnostic attempted with BLOCKED fallback. Licence GRANTED
  (author + supervisor approvals, user-reported).
- Corrections recorded at lock: protocol §1.1 "tree SHA"
  3cde2b6b78... is the commit SHA; true tree SHA 2f0caab749...;
  local n7_unit_tests.csv was stale (79 rows, pre-R14) — GitHub
  copy verified 80 rows, all passed; local copy refreshed.
- Config fingerprint after lock: 6f7f59ed6a13ba85.

## 2026-12-09 — N7 DONE (Kaggle V6 full run, 45m22s CPU, 0 GPU-h)

- V6 (--full): selftest 80 passed, audit 5 PASS / 0 FAIL /
  2 BLOCKED (N6 schemas pending), legacy 42 compared — 40 match,
  2 mismatch (joint objectives, documented finding), 0 unavailable;
  corrected stats identical to V5; 6/6 figures made; final report
  + quality gates (22 PASS / 0 FAIL / 3 NOT_RUN) + summary pushed
  to GitHub (commit 3a2097c; audit commit faea23a). Run
  n7-20261208-190717-f6b933, completed 2026-12-08T19:51:53Z.
- Headline results: H1 NOT established (+0.0441 [-0.063, 0.150],
  p 0.4129); H2 fixed-split 0.0 [0.0, 0.0] diagnostic only,
  primary NOT_RUN (N8); H3a NI both datasets but retention leg
  FAIL SciFact / PASS HealthFC (partially supported); Holm family
  PENDING_N8.
- Deviation found in V6 and fixed after the run: CHECKPOINT.md
  was NOT synced — update_checkpoint had no table row for step
  "N7" (log appended only) and run_full never pushed the file.
  Fixed: N7 added to _STEP_ROWS/_NEXT_STAGE (N7 DONE → READY
  FOR N8 REVIEW); run_full now pushes CHECKPOINT.md after the
  update; the remote checkpoint was reconciled and uploaded
  (N7 [x] DONE, Plan [x] DONE). Also fixed a misleading line in
  the generated final report ("exit 0 = all compared metrics
  matched" — exit 0 means no unclassified mismatches, not zero
  mismatches).
- The script-generated final report was replaced by a full Part L
  completion report (docs/N7_FINAL_REPORT.md) populated from the
  verified artifacts.
- Telegram completion notice: UNVERIFIED from the V6 log (no
  confirmation line); user to confirm receipt.

## 2026-12-09 — N7 V5 Kaggle run: corrected stats DONE (37m35s CPU, 0 GPU-h)

- V5 (selftest + dry run + audit + legacy + corrected_stats, one
  cell): selftest 79 passed, audit 5 PASS / 0 FAIL / 2 BLOCKED,
  legacy 42 compared — 40 match, 2 mismatch (joint objectives),
  0 unavailable. All match the local runs exactly.
- Corrected stats (10,000-replicate paired cluster bootstraps):
  H1 binary Macro-F1 diff +0.0441, 95% CI [-0.063, 0.150],
  p_corrected 0.4129 — H1 NOT established; four-state diff
  -0.0039, CI [-0.096, 0.087], p 0.9342. H2 fixed-split diff
  0.0 [0.0, 0.0] both designs/modes (diagnostic only; primary
  H2 NOT_RUN, runs in N8). E5 TEST frozen vs no_qualifier
  -0.0307 [-0.0670, -0.0004], vs no_persistence -0.0796
  [-0.1151, -0.0462], vs hard_gate -0.2794 [-0.4005, -0.1625],
  vs continuous +0.0177 [-0.0009, 0.0418]. H3a: NI holds on
  both datasets (SciFact p 0.0002, HealthFC p 0.0006) but the
  retention leg FAILS on SciFact (diff 0.054, CI [-0.129, 0.217])
  and PASSES on HealthFC (diff 0.191, CI [0.042, 0.381]) — H3a
  only PARTIALLY supported. Holm primary family PENDING_N8.
- Note: V5 took 37m35s, not the ~10-15 min the timing probe
  suggested (probe measured one nested call; the full corrected
  path has 6 nested calls + 4 paired bootstraps on Kaggle's
  slower CPU). Corrected-stats runtime estimate updated.
- Local corrected run was interrupted 2026-12-09 00:02 +06 by a
  VM restart (H1 done, H2/E5/H3a never ran); /tmp work dir wiped
  — rebuilt persistently at ~/workspace/.n7-work.

## 2026-12-09 — N7 final-run fixes: legacy exit code, figures 2-6, full-run push list

- BUG: run_legacy returned exit 1 whenever any mismatch existed,
  so run_full would mark CHECKPOINT N7 as FAILED even though the
  2 joint-objective mismatches are investigated, documented
  findings. Fixed: _legacy_return_code returns 0 when every
  mismatch is a documented finding (action report_as_finding)
  and no metric is unavailable; 1 only for unclassified
  mismatches or missing evidence. Regression test R14 added
  (suite now 80 passed).
- Figures 2-6 were placeholders (skipped, "omitted rather than
  fabricated"). Implemented from the corrected CSVs: fig2 H2
  bootstrap forest, fig3 E5 ablation forest, fig4 hypothesis
  effects, fig5 certification feasibility, fig6 MedHallu ties.
  Each skips honestly if its inputs are missing; a plot error
  never fails the run.
- E5 corrected CSV had no CI columns (CIs only in the log):
  bootstrap rows now record ci_low/ci_high.
- run_full push list extended from 4 files to the full artifact
  set (summary, gates, cache/split/bootstrap manifests, all
  corrected + reproduction CSVs, ledgers, final report, made
  figures), filtered to files that actually exist so a missing
  output cannot refuse the whole push.

## 2026-12-08 — N7 legacy reproduction: case-normalisation bug + genuine joint-score discrepancy

- Local legacy run (real caches, pinned ref clone): first run
  reported "9 match, 0 mismatch, 13 unavailable" — misleading.
  Root cause, same class as the split audit: the caches store
  split labels LOWERCASE ('dev'/'cal'/'test') and dataset labels
  lowercase ('scifact'/'healthfc'), but the reproduction and
  corrected-stats code compared against UPPERCASE literals and
  silently computed on empty frames (E1 TEST rows, E2/E5 values,
  all E3 rows). Fix: _load_caches normalises split/dataset to
  lowercase at the single load boundary; all comparisons use
  lowercase; output rows keep uppercase display labels. The
  corrected-stats path (H1/H2/E5/H3a) had the same bug and is
  fixed in the same pass.
- E1 verdict F1s also used the wrong item set: the original N3
  definitions exclude I0 from binary X-vs-(S/C) and exclude
  X2/duplicates from both F1s; verdict X-rejection is the
  fraction of X items whose verdict is NOT S. Fixed; E1 n_items
  now reports canonical counts (TEST 250, not 342).
- After fixes, local legacy: 42 compared metrics — 40 match,
  2 mismatch, 0 unavailable. The 2 mismatches are the joint
  paired objectives (prior 0.641031 vs 0.610701; raw 0.608653
  vs 0.599999). INVESTIGATED, not a local bug: no split, mode,
  or X-order rule (last/first/max/min) reproduces them from the
  released cache, and the joint score-based S-X rejection also
  differs (0.56/0.60 vs 0.48/0.48) while every other system
  reproduces exactly, including the joint verdict F1s. The
  summary's joint objectives do not follow from the released
  cache (likely superseded joint scores, N3 resume). Recorded
  in the discrepancy ledger as a finding for the final report.
- Evidence ledger (n7_evidence_ledger.csv) was never written by
  the script — added, with source SHA-256 values filled in from
  the pinned clone for E2/E3/E5 rows that had left them blank.
- Suite now 79 passed, 0 failed (added R12/R13); S1–S6 PASS.

## 2026-12-08 — N7 V2 Kaggle run: audit 5/5 PASS, split audit had 2 code bugs, 1 test bug

- V2 (47.5s CPU, 0 GPU-h): dry run PASS; selftest 75 passed / 1
  FAILED; audit 5 PASS / 0 FAIL / 2 BLOCKED (N6, expected).
  R1/R2 RAN (0 skipped) and passed — the pre-selftest ref clone
  worked. The 2,529 exact-duplicate note confirmed in
  n7_schema_validation.csv.
- R10 failure: `import tests.test_regression` — tests/ has no
  __init__.py, so it is not a package on Kaggle. Fix: load the
  module by file path with importlib.
- Split audit "found 0 clusters" + leakage row FAIL (from the V2
  output CSVs): (a) the manifests store QUESTION texts
  (question_ids), not cluster IDs, so the code fell back to the
  profile cache comparing split.upper() ('DEV') against the
  cache's lowercase labels ('dev') — 0 matches. The manifests
  at the pinned commit hold 20/36/25 questions, exactly the
  expected cluster counts. Fix: cluster sets come from the cache
  with case-normalised matching; manifest question counts are a
  cross-check. (b) The leakage cluster_id_overlap_splits row
  mirrored the GLOBAL audit flag and reported FAIL whenever any
  unrelated check failed, despite zero actual overlap. Fix: it
  now reflects the actual overlap result. Verified end-to-end
  locally on the real data: all 13 split checks PASS, leakage
  cluster row PASS, source/semantic NOT_VERIFIABLE_FROM_CACHE.
- Suite now 77 passed, 0 failed (added R11); S1–S6 PASS.

## 2026-12-08 — N7 V1 Kaggle run: NOT a clean pass (Kaggle "Successful" label misleading)

- V1 (51.1s CPU, 0 GPU-h, run n7-20261208-171623-edd69b): dry run
  PASS (config VALID, modes AVAILABLE, LOCKED); selftest 69 passed
  / 2 FAILED; audit 2 PASS / 3 FAIL / 2 BLOCKED.
- Selftest failures R1/R2: tests hard-coded the Phase 1 reference
  path ~/workspace/medrisk-verify, which never exists on Kaggle
  (the audit clones Phase 1 to <work>/mrv_phase1_reference AFTER
  selftest runs). Not a code defect. Fix: tests resolve the clone
  via N7_PHASE1_REF_DIR, else the audit clone path, else the local
  checkout — and SKIP (not fail) when the pinned source is absent
  (the audit's source manifest verifies the pinned commit).
  Kaggle V2 cell clones Phase 1 before selftest and exports the
  variable so R1/R2 actually run.
- Audit FAILs (all validator false positives, verified against
  the real downloaded caches): gold_brier_y null on 296 rows =
  exactly X2 (134) + DUP_NEG (81) + DUP_POS (81) — undefined for
  diagnostic rows by design; q_joint null except the 200 DEV
  canonical rows — computed only for DEV; hc_window_scores
  "duplicate item_id" — item_id is not unique (many windows per
  item) and 2,529 exact-duplicate rows for DUP items carry
  identical scores (documented Phase 1 quirk). Fix in
  utils/cache_validation.py: nullable_columns with a scope-aware
  nonnull_scope (nulls outside scope counted, never failed;
  nulls inside scope still fail), composite key
  (item_id, source_id, window_idx) for windows with an
  exact-duplicate note; differing scores under one key still
  FAIL. Schema-validation CSV gains a notes column. New tests
  R7/R8/R9/R9b/R10. Local re-validation: all 3 caches PASS.
- Suite now 76 passed, 0 failed; S1–S6 PASS. N6 caches remain
  BLOCKED_SCHEMA_PENDING (expected, needs N6 schemas).

## 2026-12-08 — N7 protocol LOCKED (user approval 23:05 +06)

- `configs/n7_config.json`: protocol_status DRAFT_PENDING_APPROVAL
  → LOCKED. All three open decisions resolved as recorded in
  `STATISTICAL_ANALYSIS_PLAN.md`: (a) H3a retention — CI must
  exclude any loss (lower limit ≥ 0), no invented margin; H3a
  supported only if non-inferiority AND retention legs both hold;
  (b) CI method — percentile bootstrap intervals, 95%, for all
  estimand families (BCa / bootstrap-t considered, not chosen);
  (c) p-value — centered (Hall) bootstrap for all primary
  endpoints, legacy uncentered preserved for historical
  reproduction only; no cluster permutation in N7 (no
  exchangeability assumption approved). User instruction from
  this approval onward: proceed with N7/thesis execution steps
  without asking for approval at each step.
- N7 prep files uploaded to GitHub (29 files, 7 batches, commits
  20b5e0f / 9c5f218 / 452c244 / 00d466c / 339084f / d3c243c /
  23c4b2f; repo 13 → 20 commits), independently verified
  (spot-checked files HTTP 200, config DRAFT at upload time,
  CHECKPOINT.md untouched — still N00-B DONE).

## 2026-12-08 — N00-B V3 Kaggle run: Phases E/A/B/C PASS, Phase D FAIL again (new cause, fixed, V4 pending)

- Kaggle V3 (47.2s CPU, 0 GPU-h, 22:32 +06): Phase E PASS, Phase A
  PASS (Telegram 200, GitHub read 200), Phase B PASS (probe branch
  created from 8dbc3d0, readback MATCH, deleted), Phase C PASS
  (probe release verified, deleted). The rebase-ordering fix worked
  (no dirty-tree error); the failure moved to the push step.
- Phase D FAILED with a new cause: `fatal: cannot exec
  '/tmp/git-askpass-*.sh': Permission denied`. The askpass helper
  was created with mode 0600 (read+write, no execute bit), so git
  could not run it. The pull had succeeded only because fetching a
  public repo is anonymous; pushing needs auth, which invokes the
  helper. Neither CHECKPOINT.md nor the manifest reached GitHub.
- Fix (this change): `_askpass_env()` now uses mode 0700 (owner
  read+write+execute, nobody else). Verified locally: the helper
  executes and prints the token (dummy-token test), py_compile,
  --smoke and --dry_run Phase E all PASS. V4 re-run pending after
  this upload.

## 2026-12-08 — N00-B V2 Kaggle run: Phases E/A/B/C PASS, Phase D FAIL (fixed, re-run pending)

- Kaggle V2 (41.4s CPU, 0 GPU-h, 22:25 +06): Phase E PASS
  (no-fallback proof), Phase A PASS (Telegram 200, GitHub read
  200), Phase B PASS (scratch-branch write + readback MATCH,
  branch deleted), Phase C PASS (probe release upload + asset
  verified, release deleted). The hardening itself is verified.
- Phase D FAILED: `git_push_outputs()` ran `git pull --rebase`
  BEFORE committing, while CHECKPOINT.md was still unstaged — git
  refuses rebase on a dirty tree ("cannot pull with rebase: You
  have unstaged changes"). Neither CHECKPOINT.md nor the
  verification manifest reached GitHub; GitHub state unchanged;
  probe branch/release cleaned up.
- Fix (this change): `git_push_outputs()` now stages + commits
  FIRST, then `git pull --rebase`, then pushes; a failed rebase is
  aborted (`git rebase --abort`) and returns False. Verified
  locally (py_compile, --smoke, --dry_run Phase E PASS) and by a
  local git simulation reproducing the exact V2 error with the old
  order and succeeding with the new order.
- `docs/QUALITY_GATES.md`: 15-gate list (G01–G15; G12 data
  protection, G13 software tests, G14 environment manifest, G15
  zero-GPU accounting). `scripts/00_smoke_test.py` now writes a
  timestamped immutable `manifests/n00b_verification_<ts>.json`
  (phase results, environment, source commit, secret-presence
  booleans only) and pushes it after Phase D.
- `MASTER_PLAYBOOK.md`, `EXPERIMENT_REGISTRY.md`: phase-2 topic
  PROPOSED (not locked) — continue MedRisk-Verify, working title
  "Robust Counterfactual Evidence Verification and Leakage-Aware
  Cluster-Level Risk Certification for Medical Large Language
  Models: Statistical Revalidation and Generalization Analysis";
  independence distinction recorded (reuse of Phase 1 test data is
  revalidation, not independent confirmation).

## 2026-12-08 — N00-B (in progress): environment security hardening

- `utils/automation.py`: removed the cross-project credential
  fallback entirely (no `_V2_ALIASES`, no plain-name reads). All
  secrets are V2-only (`GITHUB_TOKEN_V2`, `GITHUB_REPO_V2`,
  `TG_BOT_TOKEN_V2`, `TG_CHAT_ID_V2`); a missing V2 secret fails
  loudly instead of borrowing a phase-1 credential.
- `utils/automation.py`: `git_push_outputs()` now authenticates via
  a temporary `GIT_ASKPASS` script (mode 0600, deleted in a
  `finally` block) against the plain URL `https://github.com/<repo>.git`
  with `GIT_TERMINAL_PROMPT=0`; the token never appears in a URL,
  argv, or log. Added `git pull --rebase` before committing (aborts
  the push on failure). Added `_redact()` applied to all printed
  subprocess output, request errors, and Telegram errors.
- `utils/automation.py`: `upload_release_asset()` no longer deletes
  a same-name asset; on collision it uploads under a versioned name
  `{stem}-{UTC YYYYMMDD-HHMMSS}{suffix}` and returns that final
  asset name (str) on success, False on failure. Added
  `delete_release()` for smoke-test probe cleanup only.
- `utils/automation.py`: `update_checkpoint()` now supports the V2
  stage rows (Setup, Day 1, N00-B, Plan, N0) and the V2
  `CHECKPOINT.md` table; added `test_redaction()` unit test.
- `scripts/00_smoke_test.py`: extended from a Day 1 read-only check
  into the N00-B verification script (Phases A–E): Telegram +
  GitHub read; scratch-branch write + readback (branch deleted);
  probe release upload + asset check (release deleted); checkpoint
  sync via askpass + rebase push; no-fallback source scan +
  redaction unit test. `--dry_run` runs Phase E locally, no network.
- `README.md`: corrected the phase-1 record (mixed, not all-pass —
  N6 Gate 3 FAIL, N2 Gate 2 FAIL, H1 not significant, E2
  HealthContradict U=0.0, E3 wins significant); secrets table now
  lists `GITHUB_TOKEN_V2` and states the phase-1 `GITHUB_TOKEN` is
  never read by V2 code; hardening noted.
- `CHECKPOINT.md`: Setup DONE, Day 1 smoke DONE (Telegram 200,
  GitHub read 200, 34.8s CPU, 0 GPU-h, 2026-12-08 21:51 +06, user
  confirmed the Telegram message arrived); stage N00-B IN PROGRESS.
- New docs: `DATA_LICENSING.md`, `REPRODUCIBILITY.md`,
  `EXPERIMENT_REGISTRY.md`, `PROTOCOL_AMENDMENTS.md`,
  `MASTER_PLAYBOOK.md` (DRAFT skeleton, NOT LOCKED),
  `docs/QUALITY_GATES.md`, `docs/PHASE_1_AUDIT.md`,
  `requirements.txt`.
- `KAGGLE_SETUP.md`, `DAY_01_TO_03_EXECUTION_GUIDE.md`: V2-only
  PAT instructions (the old dual-scope wording removed).

## 2026-12-08 — N00-A: environment setup (DONE)

- Repo `yeatasim-cse9/Medrisk-Varify-2` created (public); 8-file
  scaffold pushed (README, CHECKPOINT, KAGGLE_SETUP, Day 1–3 guide,
  utils/automation.py, scripts/00_smoke_test.py, .gitignore).
- Day 1 smoke test PASSED on Kaggle CPU (34.8s, 0 GPU-h):
  Telegram 200, GitHub repo read 200; user confirmed the Telegram
  message arrived.
