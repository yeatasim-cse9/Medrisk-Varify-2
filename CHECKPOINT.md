# Medrisk-Varify-2 — Live Execution Checkpoint

- **Repo:** `https://github.com/yeatasim-cse9/Medrisk-Varify-2`
- **Parent repo (phase 1, complete):** `https://github.com/yeatasim-cse9/medrisk-verify`
- **Last Updated:** 2026-12-10 03:54 UTC
- **Total Kaggle GPU-Quota-Hours Used:** 0.000 / 40.0 hr
- **Current Stage:** N14 LOCKED — PREFLIGHT PENDING
- **Next Action Required:** Kaggle preflight of the locked N14 audit (run n14-20261210-035456-ec919c), then full audit, publish and Part L report; no real-data work

> **Budget note:** the 40 quota-hour cap is shared with phase 1
> (phase 1 used 4.423 / 40 h). Do not assume a fresh 40 h.

## Stages

| Stage | Script | Status | GPU (h) | Artifact | Note |
| :--- | :--- | :---: | :--- | :--- | :--- |
| Setup | repo + PAT + Secrets | [x] DONE | 0.000 | — | Repo public + PAT + Kaggle Secrets verified by smoke test |
| Day 1 | `00_smoke_test.py` | [x] DONE | 0.000 | `scripts/00_smoke_test.py` | Telegram 200 + GitHub read 200, 34.8s CPU, 0 GPU-h, 2026-12-08 21:51 +06; user confirmed Telegram arrived |
| N00-B | `00_smoke_test.py` | [x] DONE | 0.000 | scripts/00_smoke_test.py | N00-B phases A-C PASS; write+readback+release verified |
| Plan | Playbook lock | [x] DONE | 0.000 | — | N7 protocol + SAP LOCKED 2026-12-08 23:05 +06 (percentile CI, centered Hall p, H3a retention leg) |
| N0 | TBD | [ ] PENDING | 0.000 | — | First experiment script |
| N7 | `07_reproducibility_and_stats.py` | [x] DONE | 0.000 | manifests/n7_summary.json | V6 45m22s CPU, 0 GPU-h; selftest 80/80; legacy 40 match / 2 mismatch (joint objectives, documented finding); H1 NOT established; H3a partial; H2 primary NOT_RUN → N8 |
| N8 | `08_crossfit_certification.py` | [x] DONE | 0.000 | manifests/n8/n8-20261209-091500-v1/n8_summary.json | V7 30m49s CPU, 0 GPU-h; selftest 138 passed / 25 skipped; A81 U_mrv=U_simple=0.037, B61 0.033, paired diff 0.0; H3a SciFact joint p 0.2977 NO, HealthFC 0.0105 YES; Holm PENDING_N8; gates 8 PASS / 0 FAIL / 26 NOT_RUN; 6/6 figures; N8 row added post-run (update_checkpoint found no N8 row — same class as N7 V6) |
| N9 | `09_root_cause_and_refinement.py` | [x] DONE | 0.000 | results/n9/n9-20261209-123000-v1/ | 28/29 gates PASS; decision proposed DESIGN_REFINEMENT |
| N11 | `11_mathematical_design_refinement.py` | [x] DONE | 0.000 | docs/N11_FINAL_REPORT.md | N11 SYNTHETIC COMPLETE — REVIEW REQUIRED. V5 491.4s CPU, 0 GPU-h (run n11-20261209-170421-996397, exec commit 754f97f); decision PROSPECTIVE_DESIGN_READY_FOR_REVIEW, gates 26 PASS / 0 FAIL / 1 BLOCKED (G22 fresh-data TBD) / 2 NOT_RUN (G27/G28 publish gates, satisfied in substance by verified push + Telegram + this row — see N11 report §8); 32 aggregate files published (commit 17c5486); synthetic/theoretical only, 0 GPU-h |
| N13 | N13.01 metadata review (no script) | [x] DONE | 0.000 | docs/N13_DATASET_FEASIBILITY.md | N13.01 DONE — BLOCKED_FRESH_CALIBRATION. Review n13-20261209-193735-5877d5 (2026-12-10 01:33 +06, 0 GPU-h, no data access/inference): C1 arXiv:2611.41125 has NO public release/licence and question-level LLM-generated states (no S/C/X/I mapping); C2 HealthVer is CC BY 4.0 (README; no LICENSE file) but 3-way claim-level labels with no conflict state/candidate answers. No feasible resource verified; N11-G22 stays BLOCKED. N11 report §8 corrected (8 manifest files, not 9; 30 hash-verified at publish). Next: N14 audit + N15 thesis; manuscript drafting may begin. |
| N14 | `14_final_scientific_audit.py` | [ ] LOCKED | 0.000 | docs/N14_PROTOCOL.md | N14 LOCKED 2026-12-10 09:54 +06 (run id `n14-20261210-035456-ec919c`, lock_hash `2bd0c0e19fe01352…`, fingerprint `bd0cd5dabdf6bc51`, allow_push=true — publication flag fixed at lock per protocol §12). Prep COMPLETE 09:37 +06: full local suite 329 passed / 0 failed / 0 skipped, synthetic 8/8; dry run VALID; refusals exit 2 while DRAFT. Independent verification found and fixed two prep errors before lock: (1) D-018 was wrong — the N9 LaTeX table EXISTS at `tables/n9/n9-20261209-123000-v1/n9_results.tex` (833 B, SHA-256 `9d15f8c5…`), now RESOLVED, TAB-N9-01 VERIFIED; (2) `allow_push` was pinned False in `_REQUIRED_FIELDS`, making `--publish_verified` unreachable — now a lock decision (DRAFT must be false, LOCKED may be true), plus regression test and draft_cfg stage fix (N11 T11-46 lesson). Full suite re-run on LOCKED config pending. Next: Kaggle preflight, full audit, publish, Part L report. |

## Verified Run Log
- 2026-12-08 15:51 UTC: [Day 1] Smoke test PASSED on Kaggle CPU (34.8s, 0 GPU-h): Telegram 200, GitHub repo read 200; user confirmed the Telegram message arrived.
- 2026-12-08 16:13 UTC: [N00-B] Hardening in progress: cross-project fallback removed, askpass auth, redacted logs, pull --rebase before push, immutable versioned release assets. Local verification: py_compile, utils/automation.py --smoke, scripts/00_smoke_test.py --dry_run (Phase E PASS).
- 2026-12-08 16:48 UTC: [N00-B] N00-B DONE: phases A-C PASS on Kaggle CPU, 0 GPU-h
- 2026-12-08 17:05 UTC: [Plan] N7 protocol + Statistical Analysis Plan LOCKED (percentile 95% CIs; centered (Hall) bootstrap p-values; H3a retention leg CI lower >= 0).
- 2026-12-08 19:51 UTC: [N7] N7 DONE (run n7-20261208-190717-f6b933, Kaggle V6, 45m22s CPU, 0 GPU-h): audit 5 PASS / 0 FAIL / 2 BLOCKED (N6 schemas pending); legacy 40 match / 2 mismatch / 0 unavailable (joint objectives = genuine Phase 1 discrepancy, documented); H1 diff +0.0441 [-0.063, 0.150] p 0.4129 NOT established; H2 fixed-split 0.0 [0.0, 0.0] diagnostic only, primary NOT_RUN (N8); H3a NI both datasets but retention leg FAIL SciFact / PASS HealthFC (partially supported); Holm family PENDING_N8; quality gates 22 PASS / 0 FAIL / 3 NOT_RUN; 6/6 figures; report docs/N7_FINAL_REPORT.md. Checkpoint sync fixed after V6 (N7 row support added to update_checkpoint; run_full now pushes CHECKPOINT.md).
- 2026-12-09 09:45 UTC: [N8] N8 n8-20261209-091500-v1 complete
- 2026-12-09 12:30 UTC: [N9] N9 n9-20261209-123000-v1 complete
