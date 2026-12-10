# N14 — Final Independent Reproducibility, Scientific Audit and Evidence Freeze

**MedRisk-Verify | Phase 2 | Stage N14 | Revision 1 | 10 December 2026**

**Status: DRAFT — final audit protocol for review and lock.** This is not an executed audit or a declaration of successful hypotheses. N13.01 has completed its metadata review; its stop decision is accepted, with the scope qualification below. The empirical expansion is closed. N14 is an audit of the existing study, not a new experiment programme. N15 will use the audited evidence freeze. No new external evaluation, training, candidate selection, threshold tuning, GPU inference, human annotation or data acquisition is permitted under this protocol. A separate explicit amendment would be needed to reopen empirical work. The user/supervisor's recorded thesis-work approval does not remove the requirement to lock this scope and preserve historical decisions.

## 1. Research focus and decision contract

**One problem, one unified solution, one paper.** The scientific question is whether conflict-aware medical evidence verification improves supported retention under a fixed cluster-level any-error risk budget relative to the matched simple score. The original study proposes two-sided evidence profiling, qualifier/persistence modelling and selective release with CRC plus order-statistic certification. The study is evidence-grounded verification, not unrestricted medical truth determination or validated clinical hallucination filtering.

N14 must produce a defensible, traceable account of what was demonstrated, what was not, why the registered operating point failed to improve utility, and why the prospective study was not executed. An unsupported hypothesis is a legitimate result, not a reason to change endpoints. No outcome-driven selection of tables, methods, data, risk budgets or seeds. No new score, no N10 or N12 by default, no E10 window inference, no candidate r replay. N13-B remains BLOCKED. No attempt to fill missing formal p-values with convenient substitutes. No 10/10 or publication guarantee.

N13 stop decision: `BLOCKED_FRESH_CALIBRATION` means **no feasible fresh dataset verified among the resources reviewed under the locked criteria**, not that no suitable dataset exists anywhere. The two reviewed candidates were Biomedical Evidence Conflicts (release/licence unverified and question-level taxonomy) and HealthVer (existing three-way pair-level annotations; no verified candidate-answer-level four-state mapping or cluster counts). HealthVer mapping feasibility is not logically impossible; it was not established by metadata review, and no item audit was authorized. Do not represent this as exhaustive systematic review, or imply all possible datasets were excluded. No additional search or author outreach is required to finish the thesis. Preserve the prospective D1 plan as unexecuted future work.

## 2. Source and execution boundaries

- Parent repository, read-only: `yeatasim-cse9/medrisk-verify`, commit `2e4e8ecd32d33333fb8a0577b509a2ab4e760519`. Detach clone at that SHA; disable its push URL; never commit, release, tag or write to parent. Verify parent main before and after (record if independent changes occurred; do not claim authorship of changes).
- V2 repository, only permitted write target: `yeatasim-cse9/Medrisk-Varify-2`. N14 review baseline `038c2f12fcebef7e175d77caf6b56d01f510e749`. If main has advanced, audit from pinned baseline plus explicitly enumerated later approved corrections; do not silently change sources. Record exact execution SHA, tree, config hash and protocol hash; distinguish execution commit from artifact commit.
- N7 run `n7-20261208-190717-f6b933`; N8 `n8-20261209-091500-v1` (artifact commit `cc27978031c78a2f0b8ce8d76ed12d3f3a859a64`); N9 `n9-20261209-123000-v1`; N11 `n11-20261209-170421-996397` (execution `754f97fe9ac84a3af853eabce464a9a756d20a99`, publication `17c5486ac6565b452f58a2ebdebb0675d7d858c6`); N13 metadata review `n13-20261209-193735-5877d5`.
- V2-only Kaggle secrets: `GITHUB_TOKEN_V2`, `GITHUB_REPO_V2`, `TG_BOT_TOKEN_V2`, `TG_CHAT_ID_V2`. No legacy fallback. Destination exact allowlist, askpass, no token in logs, no credentials in output, no shell tracing. Verify identity and destination, not just secret presence. No external communication except existing approved run-status Telegram notification.
- CPU only, accelerator None, private Kaggle notebook if needed. Local CPU permitted for audit if available and consistent with environment policy. No new datasets. Existing permission-reviewed numerical caches may be re-read privately only for explicitly listed reproducibility checks. No raw data downloads, no new inference. Respect dataset licence restrictions and recorded author/supervisor permissions, not inferred rights from public availability. Public artifacts aggregate-only; no item scores, question/source identifiers, raw evidence or per-cluster registry lists. Keep private traces in private workspace. Use hashes/counts only for new public registry audit records.
- Do not erase historical manifests, change old run status, rewrite original results, remove repository history, or publish previously private data. Any erratum/closure is a new versioned artifact linked to its original. Review N9 fold manifest ID-list exposure as a documented policy mismatch; do not re-publish those lists. If remediation requires history changes, separate authorization is required.

## 3. Required source inventory and authority hierarchy

Use exact pinned files, not report summaries alone. Discover paths through pinned Git tree and record paths actually read, SHA-256, byte size, ref, access status and evidence scope. Do not fabricate files when missing.

| Source family | Required content |
|---|---|
| Phase 1 proposal | `proposal/MedRisk_Verify_Final_Proposal.tex`, proposal changelog; original hypotheses, endpoint definitions, planned comparisons, original certificate and multiplicity |
| Phase 1 configuration | `manifests/n0_manifest.json`, `n1_pilot.json`, `n2_dev_frozen_config.json`, `n2_summary.json`, `n2a_dev_scorer_ablation.json`, split manifests, `n6_retrieval_manifest.json` |
| Phase 1 results | `results/e1_summary.csv`, `e2_e5_final.csv`, `e3_summary.csv`, `e4_medhallu.csv`, `e4_tie_diagnostic.csv`, `n3_summary.json`, `n4_summary.json`, `n5_summary.json`, `n6_stress.csv`, `n6_summary.json`, `latex_tables.tex` |
| V2 N7 | `docs/N7_FINAL_REPORT.md`, `STATISTICAL_ANALYSIS_PLAN.md`, N7 configs/manifests, reproduction and discrepancy ledgers, corrected H1/H2 fixed-split/E5/H3a results, tests |
| V2 N8 | `docs/N8_FINAL_REPORT.md`, `docs/N8_ERRATA.md`, N8 fold/pooled results, bootstrap manifests, H3a repair, inference status, power diagnostic, quality gates |
| V2 N9 | `docs/N9_FINAL_REPORT.md`, `docs/N9_INFERENCE_LIMITATIONS.md`, N9 corrected N8 fold/pooled CSVs, threshold counts addendum, policy overlap, separation, tail/influence, sensitivity, H1 scope and pairs, gate closure, decision |
| V2 N11 | `docs/N11_FINAL_REPORT.md`, `docs/N11_MATHEMATICAL_PROOFS.md`, `docs/N11_PROSPECTIVE_CALIBRATION_PLAN.md`, N11 decision/gates/artifact manifest, feasibility/power/simulation/counterexample CSVs, theory and simulation code |
| V2 N13 | `docs/N13_DATASET_FEASIBILITY.md`, `results/n13/n13-20261209-193735-5877d5/n13_feasibility_decision.json`, `n13_candidate_metadata.csv`, `n13_gate_closure.csv`, `n13_evidence_ledger.csv` |
| Governance | `CHECKPOINT.md`, `DATA_LICENSING.md`, protocol/lock records and execution manifests, permission references (do not copy private correspondence), automation source/tests |

Authority rule: original proposal defines original hypotheses; locked amendments define later scopes; exact verified CSV/JSON and independent replay define numerical facts; errata supersede erroneous fields only, not whole prior studies. Where sources disagree, preserve both, mark discrepancy and establish which is authoritative for manuscript use. Do not average or choose the more favorable value. Public aggregate reads are not binary-cache reproduction. A report that states a test passed is report evidence, not an independent rerun.

## 4. Work packages and stopping criteria

| WP | Task | Completion evidence |
|---|---|---|
| N14.01 | Source lock, permission and historical review | Source manifest, protocol fingerprint, scope lock |
| N14.02 | Artifact inventory and integrity | Expected/actual tree, hashes, missing/extra files, exact access status |
| N14.03 | Numerical reconciliation | Master result registry with denominators and authoritative sources |
| N14.04 | Targeted existing-cache replay, if authorized and available | Independent reference checks; explicit unavailable entries |
| N14.05 | Hypothesis and inference audit | Original/amended/secondary/exploratory status, no false formal p |
| N14.06 | Mathematical claim audit | Assumption checklist, theorem statements and boundary checks |
| N14.07 | Leakage, licensing and reproducibility review | Split/lineage evidence and residual limitations |
| N14.08 | Historical gates and errata closure | Separate closure ledger; historical statuses immutable |
| N14.09 | Final tables, figures and manuscript claims | Claim-to-source ledger, table registry, figure registry |
| N14.10 | Software and failure-path verification | Test report, regression checks, reproducibility instructions |
| N14.11 | Final decision, publish and readback | Decision, aggregate bundle, independent remote hash checks, checkpoint and delivery record |

Stop after these audit packages. Do not expand into new experiment design. If a manuscript-critical discrepancy cannot be resolved from existing artifacts or a permitted bounded replay, mark it UNRESOLVED and exclude the unsupported claim or qualify it explicitly. If the core evidence is not defensible even with exclusions, return `AUDIT_BLOCKED_CRITICAL_EVIDENCE`. If existing results are defensible with material limitations, `READY_FOR_N15_WITH_LIMITATIONS`. `READY_FOR_N15` requires all publication-critical claims traceable and limitations explicit; it does not require positive hypotheses or every historical gate PASS. No use of a new dataset to close a historical gate. A separate audit status must never be confused with hypothesis success.

## 5. Numerical reconciliation requirements

Produce `n14_master_results.csv` with `claim_id, experiment, endpoint, design, dataset, split, policy, comparison, value, unit, numerator, denominator, statistical_unit, interval_low, interval_high, interval_type, p_value, p_status, source_ref, source_path, source_sha256, source_row_selector, correction_ref, evidence_status, permitted_claim, prohibited_claim`. Missing values explicitly NA, not zero. Include exact unrounded values internally where published, round only display. Report unit differences (fraction versus percentage point), conditional denominators and per-cluster versus item aggregation. Compare counts before rounded values.

### 5.1 Phase 1 and N7

- Dataset counts: HC 81 question clusters, 810 canonical items; DEV/CAL/TEST 20/36/25; 134 X2 and 162 duplicate diagnostics; 1,106 total. The 10 canonical items per question are counterfactual variants, not independent observations. SciFact and HealthFC counts and components from split manifests and original E3 cache inventory; confirm exact mappings. MedHallu 1,000 pairs/2,000 responses. No pooling of unrelated datasets to inflate n.
- Confirm original freeze (DEV-only scorer selection and parameter/comparator selection; exact formula/config) and original objective. Note selected simple comparator is from DEV, not picked by TEST. Distinguish original joint comparator objective discrepancy from corrected values.
- N7 reproduction 40/42 **selected** metrics, not all metrics. Record two joint-objective discrepancies; additional rejection differences separately if verified. Do not force-match old CSVs or claim exact full reproduction. N6 cache schemas remained blocked; document optional N6 claim scope and do not rely on unsupported reproduction. Original E1/E2/E3/E4/E5 values only with scope labels.
- H1 corrected canonical binary Macro-F1 MRV−DeBERTa approximately +0.044128, interval [-0.063042, 0.149866], historical p 0.4129. Not established. Four-state endpoint separate. Check original H1 paired S→X endpoint and X2 role; N9 descriptive extended F1 is not a substitute for the original primary paired inference. Mark missing proposal-aligned inference explicitly, do not retroactively choose population.
- E5: preserve corrected both-order, occurrence-weighted paired objective estimates, full effect signs and nominal intervals; identify eta=0 inactive penalty, no automatic claim each component helps. Confirm any continuous-versus-hard-gated result refers to the intended objective and population, not certified utility superiority.
- MedHallu: compare AP/AUROC/strict pair accuracy, double-zero ties and denominator; conditional accuracy excluding ties is not primary. Use E4 evidence, never claim baseline superiority where contradicted. N6 retrieval unmatched comparison is not causal or a fresh matched external test; label descriptive or omit from core manuscript, never claim contamination-free retrieval. 7B subset check was historical, not newly selected scorer.

### 5.2 N8 corrected by N9 (critical)

| Quantity | A81 both policies | B61 both policies |
|---|---:|---:|
| Held-out clusters | 81 | 61 |
| S accepted / S total | 6/162 | 4/122 |
| non-S accepted / non-S total | 6/648 | 6/488 |
| Total accepted / all items | 12/810 | 10/610 |
| Mean supported retention U | 0.037037037037037035 | 0.03278688524590164 |
| Empirical eligible-cluster any-error risk | 1/81 = 0.012345679012345678 | 1/61 = 0.01639344262295082 |
| Correct all-item coverage | 0.014814814814814815 | 0.01639344262295082 |
| Item false acceptance | 6/648 | 6/488 |
| Unsupported fraction among released items | 6/12 = 0.5 | 6/10 = 0.6 |
| MRV minus simple U | 0 | 0 |

Recompute from authoritative corrected CSV counts, not table above alone. A81 original proposal reconstruction is retrospective and has DEV selection overlap. B61 is DEV-disjoint amended analysis, not fresh external data and not the original confirmatory H2. Same folds reproduce N8. No independent population claim from B61. Fold 0 positive utility (A81 0.111111; B61 0.095238); folds 1–2 zero. Thus positive retention in one fold, not no nontrivial fold. Strict `score > threshold`; equality rejected. CRC exceedance counts A81 4, B61 3 in each policy/fold; final/cert exceedances 0 under k=0. All-item coverage not supported retention. Selective unsupported fraction undefined if zero releases, not zero. Do not claim observed risk below alpha proves population safety. Paired overlap Jaccard 1, exact same accepted sets for MRV/simple/continuous in N9, not identical scalar scores generally.

Bootstrap A81 [0, 0.148148...] and B61 [0, 0.131147...] are diagnostic percentile ranges, **not validated confidence intervals**, 10,000 valid draws each, zero undefined reported; zero-difference fractions .547/.7324. Confirm joint base-fold resampling in source/test or private trace where available; distinguish implementation evidence from unavailable historical trace. H2 formal p = NA. Do not substitute fixed-split p, use provisional tail p as formal, assert equivalence or claim non-significance from NA. Historical zero gain and low utility are enough to conclude original success criteria not met.

### 5.3 N9 and N11

- N9 best AUROC .87375 is DEV continuous_s, not TEST MRV (.7842) or B61 MRV (.796795). Report corresponding AP/ranking populations; no proof high-tail separation from global AUROC.
- B61 continuous_s pooled CRC-only U 42/122=.344262..., final U 4/122=.032787; gap 38/122=.3114754 (31.15 percentage points). CRC expected risk and high-probability certification differ. Oracle curves are labelled TEST-label descriptive; no threshold picked from them. LOO extreme-cluster influence is sensitivity, not actual cluster removal. No new tuning.
- q/s gate redundancy at lambda >= .4, not identical scores everywhere; all historical operating thresholds > .4. D=0 for fewer than two sources is one-way only; converse empirical coincidence. Paired-rejection counts A81 8/324, B61 4/244; conditional denominators 12 and 8 pair occurrences, not 6 and 4 unique S items. Verify these from CSV.
- N11 D0/D1 feasibility table: at alpha .10 and delta .05/3, minimum n for k=0,1,2,3,4,5 is 39,58,75,91,106,120. D1 at delta .05: 29,46,61,76,89,103. Independently recompute using exact binomial CDF and verify n−1 fails; do not extrapolate as clinical utility guarantee. D1 proposed, no data evaluated.
- Hoeffding one-sided radius sqrt(2 log(1/eta)/m) for D_i in [-1,1]. At eta=.05, observed +.05 requires m strictly greater than 2396.5858..., i.e. 2397 supported independent test clusters, to have lower bound >0. This is illustrative for a specific conservative bound and observed effect, not universal required sample size or power guarantee. Simulation grid is synthetic; distinguish probability of positivity test and joint success rule. At true gap exactly .05 joint success near .5 is expected under symmetric sampling. Preserve reported variances, MC uncertainty and scenario assumptions. No use of simulation as real biomedical evidence.
- N11 tree 32 blobs (17 results, 8 manifests, 5 figures, 2 tables); artifact manifest 30 entries; the manifest itself and run-state file outside manifest hash list. Validate exactly what is listed, separately hash the two extras in new independent audit. Do not claim all 32 were hash-verified by historical publish. N13 correction documented. N13.01 metadata only; 9/9 recorded gates, no N13-B run.

## 6. Inference and hypothesis registry (not a new SAP)

For each original hypothesis read the original proposal and map every required leg, comparison, population, target and rule. Build `n14_hypothesis_registry.csv` with original text reference, stage, estimand, point, uncertainty, p-type, multiplicity family, scope, eligibility, decision, limitation, allowed sentence. Preserve all original hypotheses, including negative ones.

- H1 not established; canonical N7 p historical/nominal; X2 extended descriptive. Do not report that H1 scope was fully resolved inferentially by N9.
- H2 not established at original operating budget; retrospective A81 and amended B61 both zero gain, no formal p. Original fixed-split analysis diagnostic only. D1 hypothetical/prospective only, blocked on fresh calibration. No new confirmed alternative hypothesis.
- H3a primary SciFact: noninferiority leg nominally favorable, retention leg not established; N8 joint tail statistic .2977. HealthFC secondary: joint tail .0105, nominal only. Verify exact point differences, NI margin -.02, retention interval, joint max of component tails. The intersection-union max construction is valid only with valid component tests; uncentered bootstrap tails and recalibration nonregularity require caveat. Do not label HealthFC primary, or report smallest NI p as joint p. No multiplicity-adjusted inference.
- H3b MedHallu: superiority across required baseline classes not established. Report honest relative performance and ties. Verify exact proposal wording, no reframing of endpoint post hoc.
- Holm primary family H1/H2/H3a incomplete (`INCOMPLETE_VALID_INPUTS`, historically `PENDING_N8`), adjusted p NA. Do not report completed family or adjusted intervals. N8 power `BLOCKED_POWER_DESIGN`; N11 planning cannot retroactively fix historical power. No p=0 or fabricated CI; if original intervals retained, label method and inferential scope. No equivalence/noninferiority claims beyond the evidence.

## 7. Mathematical audit

Read actual proof document and original proposal; produce `n14_theorem_audit.csv`. For each theorem state assumptions, loss, domain, threshold strictness, proof steps, counterexample/edge conditions, allowable claim. Verify:

1. Eligible cluster: at least one non-S item; Z=max non-S score; loss 1[Z>lambda]. U conditional on at least one S, undefined otherwise. Within-cluster dependence arbitrary, independent eligible clusters for order-statistic proof. A finite benchmark or disjoint IDs does not establish i.i.d. Under distribution shift no guarantee automatically applies.
2. Order-statistic theorem: k fixed by n, alpha, delta before observing scores/outcomes; if feasible lambda_cert=Z_(n-k), exact binomial tail <=delta; atoms/ties conservative by strict acceptance, reject-all lambda=1 when infeasible, no fabricated Z for empty ineligible cluster. Quantile proof valid on [0,1] using left limit. No test-dependent policy/threshold selection. At n=0 reject-all.
3. Expected CRC: invoke published theorem with bounded monotone right-continuous loss, exchangeability under fixed selection and target eligible population, finite-sample correction; distinguish expected loss over calibration and future cluster from conditional risk probability over calibration. Use exact candidate formula, fallback and strict comparison. Final max preserves both by monotonicity. No assertion one bound implies the other. A81 selection overlap precludes unqualified empirical application; B61 historical conditional assumptions not established. No OOD guarantee.
4. Union bound: two policies × three folds with delta=.05/3 gives total <=.10 if each event is valid; dependence of overlapping folds does not invalidate union bound, but does not rescue invalid marginal assumptions. D1 two policies delta=.05 each; no retroactive reinterpretation. D2 different per-policy budget; not equivalent.
5. Rank-invariance proof for strictly increasing transforms with corresponding endpoints/thresholds; not for arbitrary clipping or ties. Gate redundancy proof V!=S implies s<=.4 with frozen tau0=.4, taux=.7, eta=0, zeta=1; case bounds .4/.3/.25; release decisions identical for lambda>=.4. D=0 implication only one way. Do not claim removing gate solves H2.
6. Bootstrap maximum atom probability `1-(1-1/n)^n` for unique observed maximum, ~.632; ties alter probability. Bootstrap inability to generate higher unseen maximum illustrates nonregularity; does not by itself prove invalidity of all possible inference. N11 simulations/counterexamples synthetic, not mathematical proof or empirical success. No invented novel theorem attribution for Wilks/CRC/Hoeffding/learn-then-test.

## 8. Independent replay: bounded, not new research

Run the lightest reference checks sufficient to audit the manuscript-critical results. Separate `VERIFIED_ARITHMETIC`, `VERIFIED_SOURCE`, `VERIFIED_CACHE_REPLAY`, `REPORTED_ONLY`, `BLOCKED`, `EXCLUDED` (and explicit mismatch) in the evidence ledger. A second run of the same implementation is deterministic replication, not independent algorithmic verification. Implement small independent reference calculations using Python/NumPy/SciPy, not reuse production aggregation function for the check; compare against existing output. If original binary assets cannot be accessed with permission and verified hash, stop that replay and rely on aggregate-only qualified evidence. No rerun of full N7/N8/N9/N11 unless a documented manuscript-critical defect requires it and separate scope approval obtained.

Existing cache audit reference, if available: `hc_item_profiles.parquet` SHA256 `e61efb9ecbdd9e371fb58cece8c35417f3880dc16e19e5347fe3f0e7451e532f`; `e1_mei_scores.parquet` `4f1b096a4ec1ebe763246acdb1dfd2243472b09147f00a616e499c606a857494`; `hc_window_scores.parquet` `92ff26cba12e731116f2ef2c612cc0a07a4ce5a93ba1c062ab493e1aeac6b6aa`; `e3_native_scores.parquet` `2eb70fe785dde9c0e1b2f7b3fdcb4bbd1941f8afc4575403f4678ca2f7cae4dd`; `e4_medhallu_scores.parquet` `39d1e6891628bb76a50f484e698c7f4936cddfd3beb8cbe0eef6d91a78220b6b`. Verify sizes/schema/columns and joins against pinned manifests before reading. No missing or non-finite required scores silently dropped. N6 schema-blocked caches not required; if no lawful schema-resolved evidence, retain BLOCKED and omit strong claims.

Reference N8/N9 checks: independently derive deterministic fold registry (UTF-8 sorted IDs, seed 20261207, permutation/array_split), match hashes; B61 DEV intersection 0 in both roles; test once/cal twice; calibration thresholds from calibration only, reconstruct strict accepted counts, U and risk, exact paired overlap. Use same frozen scores and exact conventions, float64; six-decimal cache tolerance documented from source. Compare all 12 original design/fold/policy records plus pooled rows. Check optional q/s decisions using existing continuous score, no new policy. Record mismatches and refuse invented fixes. Verify no ID lists exported. Historical per-replicate trace unavailable: inspect source and run small synthetic shared-draw/multiplicity tests, label code verification only. Do not rerun 10k bootstrap solely to turn gate PASS. Existing H1/H3a/E5/E4 aggregate count/metric checks and selected private reference spot-checks only; if necessary scope unresolved CI as diagnostic instead of new inference. For any replay, deterministic commands and environment recorded, no new seeds selected based on outcome.

## 9. Gate closure and artifact integrity

Historical N9-G09 remains FAIL. N8 closure 30 PASS/2 BLOCKED/2 NOT_RUN is historical. N8-G12 DEV exclusion can receive a **separate** new verified closure if private registry and frozen split IDs independently reconcile. N8-G19 original coverage defect stays recorded; corrected counts/figures can be marked corrected-verified in closure. N8-G20 bootstrap execution trace gap stays distinct from code-level synthetic verification. N8-G23 historical power remains BLOCKED. N11-G22 remains BLOCKED. N11-G27/G28 run-time NOT_RUN preserved; separately report post-publication readback and user-confirmed N11 Telegram. N13 review 9/9 does not mean D1 passed. No force-PASS or silent reclassification. N10/N12 `DEFERRED/OMITTED_IN_FINAL_SCOPE`; N13-B `BLOCKED_NOT_RUN`. N15 must explicitly state planned-but-unexecuted modules.

Inventory all referenced public result files at pinned commit. Verify expected bytes/sha256 when manifest exists; no newline-normalization for byte hashes. If downloaded through a text interface that normalizes bytes, mark content-only, not hash-verified. PDF/figure hashes from binary bytes, not screenshot or extracted text. Check figures actually exist and open; visual review axes, units, labels, legends, uncertainty labeling, no overlap/truncation; no decorative new figures. Replace erroneous coverage plots with corrected versions or mark superseded in figure registry. Do not overwrite originals. Check LaTeX tables align with corrected data and no old coverage value appears under wrong label. Check publication manifests do not include secrets or private IDs. Record source tree counts and avoid counting directory nodes as blobs. Use manifest for file integrity, separately record manifest/run-state hashes without self-referential hash loops.

## 10. Manuscript integration and final claim ledger

Produce `n14_claim_evidence_ledger.csv` mapping every proposed headline claim to exact source(s), rows, units, stage, scope, corrected version, strength, limitations, use/exclude and rationale. At minimum include dataset construction, scorer selection, formula, H1/H2/H3a/H3b, E5 ablations, MedHallu ties, N9 upper-tail and certification bottleneck, N11 mathematical/synthetic outcomes, N13 stop rule, risk definition, reproducibility and permission. Include a `forbidden_claims.md` list: clinical safety, general medical hallucination filtering guarantee, population-level risk demonstrated by observed benchmark, proof of superiority/equivalence, validated H2 CIs, adjusted p-values, fresh D1 outcome, absence of all leakage, all gate pass, all metrics reproduced, dataset nonexistence, and invented novelty.

Final narrative: original research question → frozen framework → original and corrected experiments → primary null/negative finding → root-cause diagnosis → mathematical explanation and prospective design → feasibility limitation and stop. The contribution is rigorous framework development and characterization of its limitations, not successful superiority. Explicitly describe score overlap and finite-sample certification jointly limiting utility. Preserve positive secondary evidence only with nominal status. Proposed manuscript title should reflect evidence scope, e.g. `MedRisk-Verify: Conflict-Aware Medical Evidence Verification under Finite-Sample Risk Constraints` (working title, not supervisor approval). Avoid words that imply a deployed, validated reliable hallucination filter.

Recommended core exhibits: dataset/split provenance table; frozen policy and matched baselines; H1 canonical corrected and descriptive scope; H2 corrected A81/B61 utility/risk/coverage and unsupported fraction; fold threshold decomposition/overlap; native transfer and MedHallu limitations; focused ablation table; N9 tail/feasibility figure; N11 exact feasibility and synthetic diagnostic figure; hypothesis status table and limitations. Put exploratory sensitivity grids, detailed error ledgers and extra synthetic scenarios in appendix. Do not automatically copy every figure from all runs. Record which verified source figure is selected, why, and exact caption wording; no unsupported precision. Results and Discussion may be separate chapters or combined per university requirements; N14 does not settle institution-specific formatting. N15 will prepare final LaTeX with source citations and compilation checks.

## 11. Computational optimization and accelerator strategy

CPU only, GPU=0. Primary work is metadata integrity and count/statistic verification. Use vectorized NumPy/Pandas for existing-cache checks, batch exact binomial calculations and bounded multiprocessing only when useful. Benchmark small reference loops against optimized calculations; exact equality for counts, strict ties and fold assignment, tolerances for floats fixed before comparisons. Limit BLAS threads to avoid oversubscription. SHA-256 stream in chunks; do not duplicate huge files or download unrelated caches. Reuse pinned cached aggregates and input manifests, not recompute neural scores. Record actual runtime, RAM, environment and GPU usage rather than estimates; phase 1 reported 4.423 GPU h and Phase 2 0, shared quota not reset. No need to use remaining GPU budget simply because available. Preserve deterministic seed streams and no hidden selection. Audit preparation, commands and final report are expected to be light relative to prior experiments; runtime depends on cache and connector availability.

## 12. Implementation plan and commands

Suggested new files (not present yet; create in V2 only): `configs/n14_config.json`, `docs/N14_PROTOCOL.md`, `docs/N14_EXECUTION_GUIDE.md`, `scripts/14_final_scientific_audit.py`, `utils/n14_audit.py`, `tests/test_n14_audit.py`. Reuse existing safe provenance and automation primitives only after inspection. New config must include exact source SHAs, review baseline, historical run IDs, protocol hash, approved audit scope, `allow_new_data=false`, `allow_new_inference=false`, `allow_gpu=false`, `allow_test_tuning=false`, `allow_candidate=false`, `allow_parent_write=false`, `allow_public_item_data=false`, `allow_private_existing_cache_replay` explicit, `allow_push` explicit at lock. Fail closed if fields missing/incorrect. Approval/lock before audit execution. Publication flag fixed at lock, not flipped after run. Use immutable run ID after lock. No direct copy of N11's dirty-worktree publication bug; do not silently stash secrets or destructive local modifications. Publish only allowlisted tracked output paths; use isolated clean output/worktree and verify preflight, no accidental root CSV rewrites.

Suggested CLI (implement and test; these commands are a specification, not existing executable features):

```bash
python -m pytest -q
python scripts/14_final_scientific_audit.py --selftest --config configs/n14_config.json
python scripts/14_final_scientific_audit.py --dry_run --config configs/n14_config.json
# Only after scope is LOCKED:
python scripts/14_final_scientific_audit.py --audit_only --config configs/n14_config.json --run_id <locked_run_id>
python scripts/14_final_scientific_audit.py --full_audit --config configs/n14_config.json --run_id <locked_run_id> --no_push --no_telegram
# Review evidence, gates and final decision before publishing; requires allow_push=true at lock.
python scripts/14_final_scientific_audit.py --publish_verified --config configs/n14_config.json --run_id <locked_run_id>
```

Each mode checks config fingerprint and input identity. Resume only if run ID, exact source hashes and config unchanged, with per-WP status. Audit mode must not invoke a model. Dry-run must not publish or fetch item data. Selftest must run in temp directories, not mutate authoritative evidence CSVs. Use `sys.executable`, package imports and actual functional tests, not brittle string probes. Fail with useful redacted error if source/hash/destination mismatch. Publish validates manifest, no raw data, and correct output status before push. Remote readback compares bytes/hashes; checkpoint row insertion functional (T69) tested and executed for N14, not assumed. Telegram failure separate, no fabricated confirmation. Post-publish closure separate from run-time gate manifest. If any critical gate unresolved, publish audit findings only if safe/authorized, not READY status. No secret or raw material in traceback.

## 13. Required regression checks

Minimum checks below; expand only to cover actual code paths. Report executed, failed, skipped, reasons and environment. Do not claim full suite pass when cache-required tests skipped. A synthetic check is not a real-data result.

| ID | Test |
|---|---|
| T14-01 | Config rejects unapproved real data, inference, GPU, candidate or parent write |
| T14-02 | Wrong destination, credential fallback, secret-bearing logs refused |
| T14-03 | Pinned source SHA and config fingerprint mismatch refused |
| T14-04 | Missing/malformed manifest, binary hash mismatch distinguished from content-only read |
| T14-05 | Count only tree blobs, manifest self-reference excluded |
| T14-06 | N11 32 files vs 30 manifest entries distinguished |
| T14-07 | All-item coverage and supported retention independent |
| T14-08 | Undefined accepted-set fraction when zero release |
| T14-09 | Eligibility and U undefined with missing label class |
| T14-10 | Strict > threshold, ties rejected, score 1 rejected at threshold 1 |
| T14-11 | Calibration CRC/final exceedance counts distinct |
| T14-12 | Correct occurrence-weighted pooled metrics for unequal folds |
| T14-13 | Per-policy same-fold pairing, accepted-set overlap and Jaccard |
| T14-14 | Fold registry determinism, DEV exclusion, test once/cal twice |
| T14-15 | No public IDs/scores in manifest or ledger, deny unexpected fields |
| T14-16 | k=0 and k>=1 feasibility boundaries, n−1 failure |
| T14-17 | No eligible calibration and infeasible k reject-all |
| T14-18 | Gate redundancy lambda=.4 and below-bound counterexample |
| T14-19 | D one-way implication and converse counterexample |
| T14-20 | Strict monotone-transform acceptance invariance, tie/clipping case |
| T14-21 | Bootstrap base-fold shared draws preserve repeated cluster multiplicities |
| T14-22 | Diagnostic H2 interval never labelled formal CI, p remains NA |
| T14-23 | Holm missing input prevents adjusted p; H3a IUT max never min |
| T14-24 | SciFact primary and HealthFC secondary labels immutable |
| T14-25 | Original and amended scope distinct; no prospective D1 results invented |
| T14-26 | Unique S count vs repeated pair-occurrence denominator |
| T14-27 | AUROC DEV continuous vs TEST MRV not interchanged |
| T14-28 | Exact arithmetic for N8 corrected values and N9 gap |
| T14-29 | H1 historical and X2 descriptive cannot be merged into primary |
| T14-30 | Historical FAIL/BLOCKED/NOT_RUN never overwritten by closure |
| T14-31 | N13 stop decision enforces no N10/N12/N13-B execution |
| T14-32 | Missing evidence yields qualified/excluded status, never assumed PASS |
| T14-33 | Checkpoint inserts row idempotently, no duplicate rows, functional test |
| T14-34 | Publish preflight clean tree, allowlist, remote mismatch, resume behavior |
| T14-35 | Selftest temp paths do not rewrite evidence; post-publication gate closure separate |
| T14-36 | Output decision READY cannot be emitted with unresolved critical claims |

## 14. Quality gates and decision logic

Statuses `PASS`, `FAIL`, `BLOCKED`, `NOT_RUN`, `PARTIAL`; evidence path/hash and residual limitation mandatory. Critical = publication-critical audit condition, not scientific hypothesis success. For a gate phrased as disclosure of an unavailable result, PASS means disclosure/exclusion is verified, not that missing result was obtained. No auto-pass based on absence of failures. Record original historical states in a separate ledger.

| Gate | Requirement | Critical |
|---|---|---|
| G01 | Exact V2 destination, parent read-only, no legacy secrets | Yes |
| G02 | Scope lock and no new data/inference/GPU/candidate | Yes |
| G03 | Permissions and private/public data boundaries recorded | Yes |
| G04 | All required source references pinned; missing files classified | Yes |
| G05 | Artifact inventory counts and integrity method accurate | Yes |
| G06 | N11 32/30 artifact discrepancy reconciled | Yes |
| G07 | Phase 1/N7 selected reproduction scope and discrepancies preserved | Yes |
| G08 | Original dataset counts, cluster unit, split lineage correct | Yes |
| G09 | Cache replay performed if available or explicitly scoped out | No |
| G10 | N8 A81/B61 designs and selection overlap correctly described | Yes |
| G11 | Corrected coverage/risk/U/counts independently reconciled | Yes |
| G12 | Fold threshold and CRC/final error counts verified | Yes |
| G13 | Bootstrap diagnostic scope and trace limitation explicit | Yes |
| G14 | Original H1 scope and X2/paired limitations preserved | Yes |
| G15 | H2 formal p NA, zero gain and nontriviality correctly stated | Yes |
| G16 | H3a primary/secondary, nominal IUT and margin correct | Yes |
| G17 | H3b/MedHallu ties and N6 limits correctly reported | Yes |
| G18 | Holm and historical power remain incomplete/blocked | Yes |
| G19 | N9 ranking, threshold bottleneck, gate redundancy and pair denominators correct | Yes |
| G20 | Exact feasibility arithmetic and theorem assumption checks | Yes |
| G21 | Synthetic vs empirical and D1 prospective scope correct | Yes |
| G22 | N13 metadata-only stop and non-exhaustive search limitation preserved | Yes |
| G23 | Historical N9-G09 and N8/N11 residual gates preserved | Yes |
| G24 | Leakage limitations and fold-ID exposure disposition explicit | Yes |
| G25 | All manuscript-critical claims mapped to evidence or excluded | Yes |
| G26 | Figures/tables use corrected definitions, uncertainty labels and provenance | Yes |
| G27 | Required tests and actual skip/failure evidence recorded | Yes |
| G28 | Public outputs aggregate-only, no sensitive data, no unauthorized writes | Yes |
| G29 | CPU-only actual usage and deterministic replay evidence | Yes |
| G30 | Final decision, omissions, blockers and limitations recorded | Yes |
| G31 | Remote publication hash/readback verified after push | Conditional publish |
| G32 | Checkpoint actual insertion and Telegram status recorded after push | Conditional publish |

Decision `READY_FOR_N15_WITH_LIMITATIONS` recommended if all critical audit requirements passed, residual scientific limitations are explicitly disclosed and every unsupported claim excluded. `AUDIT_BLOCKED_CRITICAL_EVIDENCE` if material data, mathematical or integrity contradictions remain that prevent a defensible thesis. `AUDIT_IMPLEMENTATION_BLOCKED` if software/access prevents essential checks. Never output all-pass status merely because empirical work stopped. Conditional publish gates remain NOT_RUN until actual verification, then append independent closure record. A final report may be drafted before publish, but never claim remote success before readback.

## 15. Output contract and evidence freeze

Run directories `manifests/n14/<run_id>/`, `results/n14/<run_id>/`, optional `figures/n14/<run_id>/`, `tables/n14/<run_id>/`; aggregate-only. Minimum required deliverables:

- `n14_source_manifest.json`, `n14_environment_manifest.json`, `n14_config_manifest.json`, `n14_artifact_manifest.json`, `n14_run_state.json`, `n14_decision.json`, `n14_quality_gates.json`, separate `n14_publication_closure.json` after readback.
- `n14_artifact_inventory.csv`, `n14_integrity_checks.csv`, `n14_master_results.csv`, `n14_replay_checks.csv`, `n14_discrepancy_ledger.csv`, `n14_hypothesis_registry.csv`, `n14_theorem_audit.csv`, `n14_leakage_licensing_audit.csv`, `n14_historical_gate_closure.csv`, `n14_claim_evidence_ledger.csv`, `n14_figure_registry.csv`, `n14_table_registry.csv`, `n14_unit_tests.csv`, `n14_quality_gates.csv`, `n14_exclusions.csv`.
- `docs/N14_FINAL_REPORT.md` (Part L), `docs/N14_MANUSCRIPT_HANDOFF.md` (authoritative claims, outline, limitations, exact source references, selected exhibits), `docs/N14_FORBIDDEN_CLAIMS.md`, `docs/N14_REPRODUCTION_COMMANDS.md`.
- Minimal corrected LaTeX tables (if needed) with labels and scope; preserve earlier tables as historical. No mandatory new plots solely for number of deliverables. Existing verified figures may be referenced; corrected replacements only if necessary.
- Immutable `n14_evidence_freeze.json` naming all authoritative sources, execution/artifact hashes, claim ledger hash, excluded sources/claims, final decision, and note N15 must cite this version. Do not create self-referential manifest hash. Post-publication receipt links commit and content hashes independently.

Checkpoint update: exact `N14` row, status `AUDIT COMPLETE — READY_FOR_N15_WITH_LIMITATIONS` only if decision supports; otherwise `AUDIT BLOCKED — REVIEW REQUIRED`. Record N13.01 complete and N13-B blocked, N10/N12 omitted, N15 pending. Include zero GPU if verified. Notification subject and content reflect audit decision, not hypothetical performance. Telegram receipt user confirmation only. Historical reports preserved except separately documented authorized errata already made. Parent SHA verify after publish. No automatic N15 publication or external submission.

## 16. Part L — Final completion report template

1. Execution identity: run ID, notebook/version, dates/time zone, actual runtime, CPU/GPU, source/exec/publication commits, protocol/config hashes.
2. Scope/authorization and no-new-data/inference evidence; permission references and privacy limits.
3. Prerequisites N7/N8/N9/N11/N13, explicit historical gates and N13 stop decision.
4. Artifact inventory and SHA checks: counts, listed/unlisted, missing, content-only vs exact hash, failed checks.
5. Independent replay: which checks were actually executed, reference methods, cache hashes, mismatches, skipped/unavailable reasons.
6. Corrected final results: exact source-backed table, denominators, scope, no new comparisons selected by outcomes.
7. Hypothesis registry and formal-inference limitations; original H1/H2/H3a/H3b, Holm and power.
8. Theorem and synthetic audit: assumptions, correct guarantee scope, D1 not executed.
9. Leakage/licensing/privacy and historical discrepancy dispositions, excluded claims.
10. Automated tests, skips, actual gate evidence; historical FAIL preserved.
11. Figure/table/claim ledgers, frozen evidence handoff and reproducibility commands.
12. Final decision and all remaining blockers, report links and artifact hashes, publication/readback record, checkpoint and Telegram status.
13. Next action: N15 manuscript only if audit allows; no automatic new experiment. Do not label study a proven superiority result. Provide exact links to final report, decision, master results, claim ledger, freeze and checkpoint.

**Stopping rule:** when the manuscript evidence is traceable and qualified, stop experiments. The goal is a rigorous B.Sc. thesis and honest research paper, not artificially positive findings or a guaranteed journal outcome.
