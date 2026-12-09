# N11 Protocol — Mathematical Design Refinement and Prospective Calibration

**Status: DRAFT_PENDING_APPROVAL — review and lock before synthetic execution. PREPARATION ONLY — no Kaggle run, no GitHub push, no config lock, no real-data execution.**
Prepared from the N11 protocol (`~/workspace/user/files/N11.md`, DRAFT revision 1, received 2026-12-09 18:53 +06).

- Project: MedRisk-Verify Phase 2
- Stage: N11 (module E13; synthetic/theoretical only)
- Source repository (read-only): `yeatasim-cse9/medrisk-verify`
- Source commit (frozen): `2e4e8ecd32d33333fb8a0577b509a2ab4e760519`
- Destination repository (only write destination): `yeatasim-cse9/Medrisk-Varify-2`
- Seed: `20261207`
- Compute: Kaggle CPU only, 0 GPU hours, no model training, no new model inference, no new datasets, no human annotation
- Script: `scripts/11_mathematical_design_refinement.py` (implementation file, built separately; DRAFT)
- Config: `configs/n11_config.json` (`protocol_status: DRAFT_PENDING_APPROVAL`)
- Predecessor: N9, run `n9-20261209-123000-v1`, Kaggle Version 3; 98.6 s CPU; 0 GPU-h; gates 28 PASS / 1 FAIL (N9-G09)
- N9 execution commit: `2de0f41`, full SHA `2de0f41c9a9549e3b2bf9361c7d9a3936d100d82`
- N9 config fingerprint: `1185a05556da494f`
- N8 run: `n8-20261209-091500-v1`; N8 artifact commit: `cc27978`, full SHA `cc27978031c78a2f0b8ce8d76ed12d3f3a859a64`
- V2 main HEAD at review: `5aef817`, full SHA `5aef81796781db4a16345b566f54c2574362a675`
- Protocol SHA-256 (received file): `8d1342abb9fb9cb3b08e534a998a0fe019fce5f8a857b0757afe5e2c4f27a33d` (309 lines)

This is an implementation specification, not a completed experiment, approved amendment, or executable notebook. It is a faithful copy of the received N11 protocol below, with review corrections recorded ONLY in the Amendments section that follows. The protocol body itself has not been silently edited.

## Amendments (2026-12-09, review corrections and N9.09 decision record)

Seven items: the N9.09 decision record, the six manuscript corrections from protocol §2 (each verified against the pinned sources on 2026-12-09), and the fold-manifest ID-exposure flag from protocol §3. The protocol body below is reproduced verbatim; these amendments are where the corrections live. Nothing here authorizes execution: the protocol remains DRAFT, and the config is NOT locked.

### Amendment 1 — N9.09 decision: DESIGN_REFINEMENT ACCEPTED_WITH_CORRECTIONS; 100% approval

- **Decision:** N9.09 reviewer decision recorded in protocol §1: `DESIGN_REFINEMENT_ACCEPTED_WITH_CORRECTIONS`. N9 empirical work is accepted; N9-G09 remains a failed hard gate (HISTORICAL_FAIL — never force PASS). The original N10/E11, E10 window experiment, candidate replay and GPU inference are deferred; N11 is brought forward deliberately.
- **Authority:** the user stated on 2026-12-09 18:53 +06 (Bengali): "আমার কাছ থেকে বা আমার সুপারভাইজার কারো কাছে আর অনুমোদন নেয়ার দরকার। আমাদের ১০০% অনুমোদন আছে সবকিছুতে" — no further approval needed from the user or the supervisor; 100% approval for everything. This extends the 2026-12-09 16:42 blanket approval (which covered approved protocol/execution steps) to the supervisor as well and to all thesis work. Scope still excludes only things outside the thesis work itself (unrelated purchases, external communications, credentials, destructive actions). The N9.09 decision is therefore ACCEPTED per N11 §2, and N11 scope is approved for execution under its own protocol once locked.
- **Effect:** the six manuscript corrections in protocol §2 apply (Amendments 2–7 below). The N9 historical report is NOT edited; corrections live here and in the N11 proofs/plan documents.

### Amendment 2 — §2 correction 1: joint limitation wording (scorer adequacy not claimed)

- **Original wording (N9 report §14/§16):** the frozen gate and the certification are presented as the explanation of the N8 null, in a way that can be read as ruling out scorer inadequacy.
- **Corrected wording (protocol §2 item 1):** use "score overlap and conservative finite-sample maximum certification jointly limit utility"; do not claim the scorer is conclusively adequate. AUC above 0.5 is insufficient to rule out upper-tail failure. At threshold zero, high utility is accompanied by high risk (A81 MRV U = 0.8642, risk = 0.6543). This is not evidence for a useful safe policy.
- **Verification:** A81 MRV threshold-zero U 0.8642 / risk 0.6543 from `results/n9/n9-20261209-123000-v1/n9_risk_utility_curve.csv` (verified against GitHub artifacts 2026-12-09). DEV continuous_s AUROC 0.87375 is a ranking measure only; the CAL MRV >0.9 tail (2 hits, condition C, 1 cluster, max 0.96097) shows the upper tail is not controlled by AUC.

### Amendment 3 — §2 correction 2: the gate is NON-binding/redundant at operating thresholds

- **Original wording (N9 report line 87, §6):** "the verdict gate is binding at every operating threshold."
- **Corrected wording (protocol §2 item 2):** q and s give the same release decisions above the bound, not identical scores everywhere. The gate is **non-binding/redundant** at the operating thresholds; the report's wording "binding" is reversed. At lower thresholds the gate can matter. Do not claim removing it solves N8.
- **Verification:** N9 `n9_qs_equivalence.csv` shows λ_crc and λ_final identical for q and s in all 6 folds and acceptance agreeing above 0.4; Theorem D (N11 §6) proves V≠S implies s ≤ 0.4 in every verdict branch, verified against the Phase 1 `profile_q` source (`scripts/02_stance_and_profile_cache.py` in the frozen reference clone). Note: N9 report line 225, "The certification is the binding constraint", is correct usage and is NOT corrected.
- **Code consequence:** `utils/n11_theory.py` implements the bound as `gate_bound_by_cases` with the non-binding statement; tests T11-16–T11-20 pin it.

### Amendment 4 — §2 correction 3: D=0 is a one-way implication, not an iff

- **Original wording (N9 report §6, formula check (d)):** "D = 0 iff single unique source", passed 810/810 on the cache.
- **Corrected wording (protocol §2 item 3):** that is an EMPIRICAL cache property, not a general theorem. One-way theorem: n_unique_sources < 2 ⟹ D = 0 (the second-largest of fewer than two values is 0 by definition). The converse is false in general: two or more sources can have zero second-largest opposition. In N11 the check is relabelled as one-way theorem + cache observation; the iff is never presented as a theorem. `a_gated` is gated a (`a` if V == S else 0), not ungated a.
- **Verification:** confirmed against the Phase 1 `profile_q` source definition of D (second-largest source-level opposition, 0 if fewer than two unique sources). The N9 cache test measured the empirical coincidence on 810 cached items; it did not prove the converse.
- **Code consequence:** `utils/n11_theory.py::d_zero_one_way` and test T11-18 assert the implication and exhibit an explicit counterexample to the converse (two sources, both opposition 0).

### Amendment 5 — §2 correction 4: paired rejection denominators

- **Original wording (N9 report §9):** paired-rejection table columns "S released" 6 (A81) and 4 (B61), with "Success given S released" 0.6667 / 0.5.
- **Corrected wording (protocol §2 item 4):** A81 has 324 canonical S–X-order comparisons (81 × 2 polarities × 2 orders), 8 successes, **12 S-release pair occurrences**, 6 unique accepted S items; B61 has 244, 4 successes, **8 occurrences**, 4 unique S. Conditional rates 8/12 and 4/8. The N9 CSV fields are `n_s_released` = unique items and `denominator_s_released` = pair occurrences. Distinguish unique supported items from repeated pair occurrences. These crossfit diagnostics are not a replacement for proposal H1 held-out paired S–X CIs.
- **Verification:** `results/n9/n9-20261209-123000-v1/n9_h1_scope_and_pairs.csv` (verified against GitHub artifacts 2026-12-09): A81 n_pairs 324, n_success 8, n_s_released 6, denominator_s_released 12; B61 n_pairs 244, n_success 4, n_s_released 4, denominator_s_released 8.

### Amendment 6 — §2 correction 5: coverage and risk denominators

- **Original wording (N8 report, historical):** "coverage" was computed as supported-item retention (acc_s / sup_tot).
- **Corrected wording (protocol §2 item 5):** coverage is all accepted / all items, separate from supported retention, and risk is eligible-cluster any-error, not accepted-set unsupported fraction. Use the N9 erratum (`docs/N8_ERRATA.md`) and corrected CSVs; keep N8 originals immutable.
- **Verification:** corrected pooled coverage A81 12/810 = 0.014815, B61 10/610 = 0.016393 (`n8_pooled_results_corrected.csv`); N9 closure replay `matches: true`. No new correction is needed in N11 beyond recording this; the N11 code reports all three denominators separately (cluster risk, item coverage, supported retention) in every aggregate.

### Amendment 7 — §2 correction 6: "one cluster above infeasibility" is overgeneralized

- **Original wording (N9 report §8 and line 225):** "The design lives one cluster above infeasibility."
- **Corrected wording (protocol §2 item 6):** "One cluster above infeasibility" applies only to B61 fold 0 (n = 40 vs minimum 39). B61 folds 1–2 (n = 41) have 2 clusters of slack and A81 (n = 54) has 15. Having feasible order k = 0 is not useful utility.
- **Verification:** exact feasibility table (SciPy `binom.cdf`, α = 0.10, δ_fold = 0.05/3): k = 0 minimum n = 39. Slack: B61 fold 0: 40 − 39 = 1; B61 folds 1–2: 41 − 39 = 2; A81: 54 − 39 = 15. Implemented in `utils/n11_theory.py::feasibility_table` and tested in T11-01–T11-10.

### Amendment 8 — §3 fold-manifest ID exposure: policy/documentation mismatch flagged

- **Finding:** `manifests/n9/n9-20261209-123000-v1/n9_fold_manifest.json` DOES contain actual cluster ID lists, despite the N8/N9 "private registry, aggregate counts/hashes only" prose. The N9 report §4 states "Registries are private; only aggregate counts and hashes are public" — that describes the intended policy, but the pushed manifest contains the ID lists.
- **Disposition:** flagged here as a policy/documentation mismatch. Do NOT delete history without separate authorization; do NOT replicate ID lists in N11 (counts/hashes only). N11 code that reads a fold manifest must refuse to publish ID lists and must record only counts/hashes in its own outputs (see `utils/n11_theory.py::fold_registry_public_view` and test T11-41). The N9-G09 / N8-G12 closure work in N11 reads the B61 registry privately at run time only; no ID list is written to any N11 artifact.
- **Verification:** confirmed by reading the pushed N9 fold manifest on GitHub 2026-12-09 (ID lists present under the fold entries).

### Amendment 9 — Lock record (placeholder; filled at lock time)

- **Status:** DRAFT_PENDING_APPROVAL. Not locked. Lock requires: user + supervisor approval of this specific amended scope (already recorded in Amendment 1 as 100% approval for all thesis work), prep verification (full suite, selftest, dry run), and the lock-only config fields decided at lock time (see `configs/n11_config.json`).
- **To be recorded at lock:** lock timestamp (UTC and +06), config fingerprint, protocol SHA-256 (above), approved run ID, and the lock decisions from protocol §2–§3.

---

# N11 — Mathematical Design Refinement and Prospective Calibration Protocol

**MedRisk-Verify | Stage N11 (E13) | revision 1 | 9 December 2026**

**Status: DRAFT_PENDING_APPROVAL.** This document is a proposed controlling execution guide, not an executed experiment or supervisor authorization. N9.09 reviewer decision: `DESIGN_REFINEMENT_ACCEPTED_WITH_CORRECTIONS`. N9 empirical work is accepted; N9-G09 remains a failed hard gate. The original N10/E11, E10 window experiment, candidate replay and GPU inference are deferred. N11 is brought forward deliberately. Its initial synthetic/theoretical work does not require clearing a real-data gate. Do not interpret this document as permission to run a new real-data experiment, upload results, change the primary hypothesis or modify the original repository. Obtain the user's and, where required, supervisor's approval of this specific amended scope and protocol before execution.

## 1. One research problem and one solution

**Research question:** Can conflict-aware evidence verification retain more genuinely supported medical claims than a matched simple verifier, while controlling the probability of any non-supported release within a question cluster, at the same prespecified risk and certification error budgets?

**Scientific necessity:** N8 and N9 established that the frozen policy does not improve certified utility at the registered operating point. N11 must explain what can and cannot be improved under the exact guarantee, and define a feasible independent validation design. It is not a parameter search, a new task, or an exercise in finding a favourable number.

**Proposed methodological contribution:** a mathematically explicit, calibration-aware selective verification design, with finite-sample feasibility limits, a proof of operating-region gate redundancy, separation of marginal expected risk from high-probability risk, and a prospective calibration/test design. The order-statistic construction and Learn-then-Test are established methods; do not claim invention of either. Any new score, joint calibration construction or allocation must be identified as an amendment, not an original confirmed contribution. Novelty requires a literature comparison and an independent empirical result.

**Paper integration:** Methodology chapter (loss, assumptions, calibration and proof); Results & Discussion (N8 null, N9 mechanism, N11 feasibility/simulation, independent validation if feasible); limitations (finite benchmark, upper-tail overlap, dependence, selective accuracy). Keep a separate theorem/proof appendix and an evidence ledger.

**Stopping criterion:** Finish when the mathematics is independently checked, feasibility arithmetic and simulation are reproducible, the inherited limitations are accurately classified, and one prospective protocol is either feasible and frozen for review or explicitly blocked. Do not continue searching until something beats the baseline. A rigorous impossibility/feasibility result is valid output.

## 2. N9.09 decision and source-of-truth review

Read the uploaded N9 report and these immutable or pinned artifacts before coding. The reviewed V2 main head reported by GitHub at review was `5aef81796781db4a16345b566f54c2574362a675`; verify actual git commit/tree locally (do not assume a later main is unchanged). N9 execution code commit `2de0f41c9a9549e3b2bf9361c7d9a3936d100d82`; N9 run `n9-20261209-123000-v1`; N8 run `n8-20261209-091500-v1`; N8 artifact commit `cc27978031c78a2f0b8ce8d76ed12d3f3a859a64`. Phase 1 immutable source `yeatasim-cse9/medrisk-verify@2e4e8ecd32d33333fb8a0577b509a2ab4e760519`. The parent main was still at this commit at review; that is a head check, not proof about all refs/assets or historical writes.

Base URL: https://github.com/yeatasim-cse9/Medrisk-Varify-2/blob/main/

- `docs/N9_FINAL_REPORT.md`, `docs/N8_ERRATA.md`, `docs/N9_INFERENCE_LIMITATIONS.md`, `configs/n9_config.json`, `CHECKPOINT.md`.
- Under `results/n9/n9-20261209-123000-v1/`: `n9_decision.json`, `n9_quality_gates.json`, `n9_score_ranking.csv`, `n9_policy_overlap.csv`, `n9_qs_equivalence.csv`, `n9_threshold_decomposition.csv`, `n9_extreme_influence.csv`, `n9_feasibility_grid.csv`, `n9_sensitivity_pooled.csv`, `n9_tail_attribution.csv`, `n9_h1_scope_and_pairs.csv`, `n8_pooled_results_corrected.csv`, `n8_threshold_counts_addendum.csv`.
- Under `manifests/n9/n9-20261209-123000-v1/`: `n8_gate_closure_n9-20261209-123000-v1.json`, `n9_fold_manifest.json`, `n9_input_manifest.json`, `n9_replay_check.json`, `n9_summary.json`.
- N8 manifests: `n8_bootstrap_manifest.json`, `n8_holm_status.json`, `n8_inference_status.json`, `n8_fold_manifest.json`; source `utils/crossfit.py`, `utils/crossfit_bootstrap.py`, `utils/certification.py`, `utils/multiplicity.py`, `utils/policy_refinement.py`, `utils/risk_diagnostics.py`, `scripts/09_root_cause_and_refinement.py`.

Record hashes and exact commits in `n11_review_manifest.json`; no writes to historical run directories. Review findings to carry forward:

| Finding | Value / interpretation |
|---|---|
| N9 run | 98.6 s CPU, 0 GPU-h, 28 PASS / 1 FAIL; 185 passed / 33 skipped Kaggle; 218 local passes reported |
| A81 frozen MRV/simple | U=6/162=0.037037; risk=1/81; coverage=12/810=0.014815; unsupported among accepted=6/12=0.50 |
| B61 frozen MRV/simple | U=4/122=0.032787; risk=1/61; coverage=10/610=0.016393; unsupported among accepted=6/10=0.60 |
| Final accepted-set identity | Jaccard 1, symmetric difference 0 for q/simple/s on both designs; scores themselves are NOT identical |
| B61 continuous s CRC-only | U=42/122=0.344262; final 4/122; gap 38/122=0.311475; CRC-only is not the same high-probability guarantee |
| AUROC 0.87375 | DEV continuous s only; TEST MRV 0.7842, simple 0.7562, continuous 0.8126; B61 MRV 0.796795 |
| Calibration | k=0 throughout N8; maxima 0.821432/0.860765 and 0.960970; fold 0 has positive retention, folds 1–2 have none |
| High non-S tail | CAL MRV >0.9 in C items from one cluster, max 0.960970; score overlap is real; AUC is not tail control |
| Influence | LOO changes utility if maxima removed; do NOT remove clusters or treat deletion as a valid improved protocol |
| Hypotheses | H1 not established, H2 not established and formal p=NA, H3a SciFact not established, HealthFC secondary nominal; Holm incomplete |

Corrections for final manuscript:

1. Use 'score overlap and conservative finite-sample maximum certification jointly limit utility'; do not claim the scorer is conclusively adequate. AUC above 0.5 is insufficient to rule out upper-tail failure. At threshold zero, high utility is accompanied by high risk (A81 MRV U=.8642, risk=.6543). This is not evidence for a useful safe policy.
2. q and s give the same release decisions above the bound, not identical scores everywhere. The gate is **non-binding/redundant** at the operating thresholds; the report's wording 'binding' is reversed. At lower thresholds the gate can matter. Do not claim removing it solves N8.
3. The N9 formula report's `D=0 iff single unique source` is not a general theorem: zero or one source implies D=0, but two or more sources may have zero second-largest opposition. Check exactly what the cache test measured; label empirical coincidence rather than equivalence theorem. `a_gated` is gated a, not ungated a.
4. Correct paired rejection denominators: A81 has 324 canonical S–X-order comparisons (81×2 polarities×2 orders), 8 successes, 12 S-release pair occurrences, 6 unique accepted S items; B61 has 244, 4 successes, 8 occurrences, 4 unique S. Conditional rates 8/12 and 4/8. Distinguish unique supported items from repeated pair occurrences. These crossfit diagnostics are not a replacement for proposal H1 held-out paired S–X CIs.
5. Coverage is all accepted/all items, separate from supported retention, and risk is eligible-cluster any-error, not accepted-set unsupported fraction. Use N9 erratum and corrected CSVs; keep N8 originals immutable.
6. 'One cluster above infeasibility' applies only to B61 fold 0 (n=40 vs 39). B61 folds 1–2 have 2 clusters of slack and A81 has 15. Having feasible order k=0 is not useful utility.

## 3. Prerequisite closure and authorization boundaries (N11.01)

The actual four unresolved N8 gates in N9's closure manifest are G12 NOT_RUN (no reconciliation check), G19 BLOCKED (historical coverage defect), G20 NOT_RUN (shared-draw evidence not found), G23 BLOCKED (power design). Holm incompleteness is a separate inference limitation, not one of these four gate IDs. Preserve historical N9-G09 FAIL and N8 status. Do not simply waive or recode it.

Create `manifests/n11/<run_id>/n9_review_closure.json`:

- N8-G12: read verified B61 registry and original DEV IDs privately, assert exact intersection zero in every CAL and TEST role, fold counts, one test/two calibration occurrences. Public evidence may contain counts/hashes only. N9 fold manifest already exposes IDs despite its 'private' prose; don't replicate ID lists, flag policy/documentation mismatch and handle under actual permission; do not delete history without separate authorization.
- N8-G19: record original defect as historical BLOCKED, corrected denominator as VERIFIED_CORRECTION with replay and N9 CSV references. Check corrected figures/tables; never pretend the N8 run was correct.
- N8-G20: inspect pinned N8 `crossfit_bootstrap` code; prove actual shared base-fold draws across policies and roles via a small synthetic trace and regression tests. Distinguish implementation verification from historical per-replicate execution trace (not available unless recorded). If insufficient, keep historical NOT_RUN, note limitation, and do not upgrade bootstrap diagnostic intervals to CIs.
- N8-G23: keep BLOCKED_POWER_DESIGN for historical DEV-only power. N11 synthetic prospective planning is not a reproduction and cannot retroactively establish power.
- N9-G09: status HISTORICAL_FAIL; new stage-specific authorization record may permit synthetic-only work with the limitations acknowledged. Real-data work remains NO-GO until a separately approved amendment explicitly addresses prerequisites and intended claim scope. Never force PASS.
- H3a: joint=max is the correct intersection-union combining rule **if** component p-values are valid; N8's uncentered percentile-tail proportions are nominal. No formal Holm inputs from them without justified inference. H1 canonical is historical; X2 extended results are descriptive. Do not replace missing H2 p with 1.0 or fixed-split p. Final inferential status can remain limited.

This is a draft design review, not a scientific or institutional authorization. User and supervisor must decide any scope amendment, before actual empirical use. Synthetic simulation can be approved separately without exposing new labels.

## 4. Immutable inputs, repository and compute (N11.02)

Only `yeatasim-cse9/Medrisk-Varify-2` may receive authorized outputs. Phase 1 clone detached at pinned SHA, push URL disabled; no credentials usable for parent. Four Kaggle V2 secrets ONLY: `GITHUB_TOKEN_V2`, `GITHUB_REPO_V2`, `TG_BOT_TOKEN_V2`, `TG_CHAT_ID_V2`. No fallback, no credential strings in URLs/logs, no force push, no overwriting previous releases or results. Verify exact repo allowlist and private notebook. No raw medical text, private correspondence, item-level scores, fitted weights or restricted dataset derivatives in public GitHub; only approved aggregate outputs, hashes, code and figures. No new human annotation. HealthContradict permission is reported granted in project records; do not expand its scope to new datasets or redistribute. No external communications without approval. No model inference or data download is needed for synthetic N11. Optional private historical checks require existing permission and separate approval if the hard gate applies.

Accelerator=None, CPU only, Internet ON if needed for approved V2 code/data retrieval. Nominal 35.577 GPU hours remaining based on Phase 1 4.423 and N7–N9 zero, subject to actual Kaggle accounting. Do not consume any in N11. Vectorized NumPy/SciPy, precompute binomial cutoffs, use batches of 250–2000 simulated calibration sets, memory limits (target <2 GiB), profile wall/CPU time, deterministic named RNG streams. Do not increase replications selectively. Record actual CPU runtime and 0 GPU h. Do not use GPU to accelerate short statistics unless a separate benchmark and approval justify it.

## 5. Mathematical contract: retain the original risk (N11.03)

For a complete question cluster G with at least one non-S item and fixed frozen policy j, define

```
Z_j(G) = max_{x in G: y(x) != S} q_j(x)
L_j(G,t) = 1{Z_j(G) > t}
R_j(t) = P(L_j(G_new,t)=1 | eligible, frozen development)
U_j(G,t) = mean_{x in G: y(x)=S} 1{q_j(x)>t}
```

All score values in [0,1]. Strict release >, not >=. Empty non-S set: ineligible for risk calibration, never invent Z=0 as an observation; no S set: U undefined, retain denominator separately. Preserve actual connected components (question/source/duplicate grouping where verifiable); multiple items and interventions from a cluster are dependent and do not inflate n. No changes to definition of S, X, C, I0. All HC canonical groups have 2 S and 8 non-S items. New benchmark need not have identical item counts; cluster-weighted U differs from item retention, and both must be reported. New labels must support task alignment and source provenance; no pooling incompatible native datasets to artificially enlarge n. For guarantee: conditional on policy and fixed development, calibration and future eligible clusters i.i.d. from the same target population; exchangeability for expected CRC as specified by theorem. Dependence within a cluster arbitrary. A finite benchmark is not evidence of i.i.d.; scope is hypothetical same-distribution stream, not clinical safety or distribution shift.

Risk budget alpha=.10. Per-policy confidence error delta*=.05. Two policies simultaneous family delta_total=.10. Three-fold original per-policy-fold delta=.05/3. Preserve all three numbers, exact division. Distinguish confidence error over random calibration samples from empirical error among held-out clusters and error among accepted items. Never claim 90% of accepted claims are correct from this guarantee: e.g., only one bad cluster among 61 can contain six unsupported releases. If future accepted-set error control is desired, it is a different estimand, a separate study, not a shortcut.

## 6. Exact finite-sample analysis (N11.04)

### Theorem A: order-statistic certification

Let Z_1,...,Z_n i.i.d. in [0,1], with order statistics Z_(1)<=...<=Z_(n). For alpha in (0,1) and delta in (0,1), choose the largest integer k in [0,n-1] with B(k;n,alpha)=P(Binomial(n,alpha)<=k)<=delta. If none exists set t_cert=1. Otherwise t_cert=Z_(n-k). Then P_cal(R(t_cert)>alpha)<=B(k;n,alpha)<=delta. Proof: define t_alpha=inf{t:F_Z(t)>=1-alpha}. Failure implies t_cert<t_alpha. At least n-k independent Z values are strictly below t_alpha, each with probability F(t_alpha-)<=1-alpha. Binomial tail gives bound. For continuous strictly increasing F on support, equality holds in failure probability (derive via uniform transform); with atoms strict acceptance is conservative. At threshold 1 reject all, risk 0 deterministically. State endpoint and ties carefully. No claim that this is universally optimal among all possible algorithms; exact sharpness is within the fixed-score order-statistic family. Selecting k by looking at test outcomes invalidates guarantee.

### Theorem B: expected CRC and final rule

CRC candidate t_crc=min {t in [0,1]:(#{Z_i>t}+1)/(n+1)<=alpha}, else 1. Invoke the monotone-loss CRC theorem under its assumptions; verify upper bound, right continuity, nonincreasing loss, and independent/exchangeable complete cluster objects. Final t=max(t_crc,t_cert) preserves both guarantees by monotonicity. For k feasible and n fixed, show t_cert dominates CRC in the tested regime (check exact rather than assert universal). Distinguish finite-sample marginal expected risk over calibration+future data from P_cal(R>alpha). Do not use CRC-only utility as proof of simultaneous high-probability safety.

### Theorem C: rank-preserving transformation cannot solve the bottleneck

For strictly increasing transformation f of score on its domain, with consistent transformed thresholds including reject-all, f(Z_(r))=order statistic of f(Z). With strict release, f(q)>f(t) iff q>t. The order-statistic policy is invariant; CRC comparisons are rank-based too, with a correctly mapped lower endpoint. No monotone rescaling, sigmoid or temperature transform of the final scalar score alone improves acceptance when recalibrated by the same ranks (ties or non-strict clipping can change decisions; analyze separately, not as a claimed benefit). A score change must improve supported vs non-supported ordering at the upper tail, or calibration design must change. This is a mathematical consequence, not a novel result by itself.

### Theorem D: frozen gate redundancy

With a,b,D in [0,1], eta=0, zeta=1, tau0=.4, taux=.7, s=a(1-b)(1-D), q=s*I[V=S]. Non-S predicted verdict can occur because h=max(a,b)<.4 (then s<=a<.4); min(a,b)>=.7 (s<=.3); b>=a (s<=a(1-a)<=.25, includes tie). Other branch order as implemented. Thus V!=S implies s<=.4. For all t>=.4 strict release is identical under q and s. If both calibrated thresholds are >=.4, candidate exceedance counts agree in that region; prove equality of CRC/cert thresholds when they are both in the common region; do not infer equality at low thresholds. Verify synthetic corner a=b, h=tau0, min=taux, s=t, D=0/1. General coefficients only if bounded nonnegative penalties and same verdict rule. Gate redundant at N8 operating point, not necessarily elsewhere.

### Exact feasibility calculations

Use scipy.stats.binom.cdf (and independent recurrence or high-precision sum as cross-check). For k=0, n_min=ceil(log(delta)/log(1-alpha)); for higher k find first n with CDF<=delta, assert previous n fails. Do not round delta before decisions.

| k | 3-fold separate (delta=.05/3) | single fixed pair (delta=.05) | joint-envelope fold (delta=.10/3, different marginal contract; diagnostic only) |
|---:|---:|---:|---:|
| 0 | 39 | 29 | 33 |
| 1 | 58 | 46 | 51 |
| 2 | 75 | 61 | 66 |
| 3 | 91 | 76 | 81 |
| 4 | 106 | 89 | 96 |
| 5 | 120 | 103 | 109 |

At n=40/41/54 original delta .05/3 k=0. At n=54 delta .05/3, B(1) about .02367 > .01667; assert exact. A three-fold balanced disjoint design needs at least 87 total independent clusters for >=58 calibration each; to obtain k>=2 at 75 cal, balanced total >=113 (smallest cal=floor(2N/3)). More clusters do not guarantee more retained utility; they reduce sampling conservatism and may reveal worse tails. If sample-size targets cannot be met, report BLOCKED_FRESH_CALIBRATION rather than invent n. Fixed single-split n=46 is merely k>=1 feasibility, not test power or guaranteed practical utility.

## 7. Refined design options — no change to H2 (N11.05)

### D0 (reference): registered three-fold, separate per-policy thresholds

Reproduce only analytical/synthetic design. Three folds each calibrated on the other two; 6 failure events union bound <=.10; per-policy across folds <=.05. A81 selection overlap retrospective; B61 original DEV removed but historical data seen. Preserve N8 result, no new confirmatory claim. Never choose the best fold, remove the maximum or reassign folds after seeing data.

### D1 (recommended prospective amendment): one frozen independent calibration set, one untouched test set, two separate policies

A single pair of thresholds is selected on one eligible calibration set; each policy delta=.05, pair union <=.10. No per-fold multiplicity because there is one fixed deployed pair, not three crossfit thresholds. Same alpha, same per-policy and family budgets as original study, different design and estimand (one calibrated pair's conditional test utility versus crossfit procedure). Proof by theorem A/B and union bound, no dependence assumption between the two policies beyond i.i.d. clusters. Feasibility n>=46 for k>=1, preferred planning target >=76 for k>=3 if obtainable, potentially >=103 for k>=5; planning target must be fixed without using new labels/scores. Calibration and test must be independent of all score design/model selection. Need both calibration eligibility and supported-test denominators; total number of eligible calibration clusters, not items. This is a proposed amendment; do not retroactively call D1 the original preregistered H2. Do not split the previously seen B61 into 46/15 and call it independent. That split, if ever explored under separate approval, is retrospective and underpowered for many effects.

D1 should first compare frozen MRV q vs frozen simple a(1-b), not a candidate selected by N9 outcomes. Additional candidate scores require a separate approved development protocol and untouched data, and multiplicity accounting for extra certified policies. If a fresh dataset cannot meet labels, domain, provenance, license, eligibility, n and test size requirements, STOP_AND_REPORT current result, no new empirical claim.

### D2 (theory-only optional comparator): joint envelope

For pre-fixed nondecreasing threshold maps t_j(u) (identity simplest), define union loss L_union(G,u)=max_j L_j(G,t_j(u)). For identity maps Z_union=max(Z_1,Z_2), calibrate with order-statistic at chosen joint budget. With a common threshold R_j<=R_union for each policy. At delta=.10/3 in three folds, union bound gives joint failure <=.10, but per-policy across folds bound is only .10, NOT .05. So this cannot replace D0/D1 if per-policy .05 is mandatory. At joint delta=.05/3 it preserves stronger per-policy family bound but may be more conservative. Joint risk <=.10 is also stronger than separate R_j<=.10. Common threshold can reduce utility, no promise of benefit. At n54 joint .10/3 k=1 possible but not comparable to original marginal contract. Mark alternative estimand/guarantee and do not use as headline. If maps fitted on development, freeze before calibration; no adaptation on test. Keep synthetic only. Do not broaden to arbitrary calibrator search.

### D3 (optional arithmetic only): deterministic unequal allocation

Three-fold policy budget sum delta_jf<=.05; may explore pre-fixed allocation solely on n, never data/score/fold utility. E.g. A81 (.025,.0125,.0125) allows k=1 for first fold at n54, k=0 others; B61 n40/41 cannot k=1 even at .05. This is unequal fold confidence and post-N8 choice, not a confirmatory replacement. No selecting fold 0 because it previously retained utility. This option is not recommended for empirical replay now; describe as theoretical sensitivity only.

### D4 (related literature, not an invented algorithm): Learn-then-Test

For a fixed threshold candidate t selected independently of certification calibration, K=sum L_i(t), use exact lower-tail p=B(K;n,alpha) for null R(t)>=alpha (boundary conservative under binomial i.i.d.). Fixed candidate grid/order from development, family-wise error correction (Bonferroni or properly pre-fixed fixed-sequence testing stopping at first non-rejection) before choosing certified candidates; no uncorrected search. For nested threshold family, compare to exact order-statistic, do not assume it magically bypasses sample size. For nonnested score/policy candidates need genuine family control. Only mathematical demonstration unless a separate protocol is approved. Report known-method attribution, not novel theorem.

## 8. Simulation plan (N11.06–N11.07)

**Do not fit synthetic parameters to A81/B61 outputs.** Freeze grid, seeds, scenarios, n, metrics and analysis code before real-data work. Use synthetic complete clusters, no private data. Seed=20261207, named deterministic streams via stable SHA256/SeedSequence, independent calibration and evaluation streams; preserve pairing across methods and policy scores within a trial. Save seed derivation and config SHA256. Two phases: exact mathematical boundary checks and utility demonstration under synthetic scenarios, with all registered scenarios reported.

### 8.1 Distribution-free certification checks

For n=[20,29,36,38,39,40,41,45,46,51,54,57,58,60,61,66,75,76,91,103,120] and delta=[.05/3,.05,.10/3], alpha=.10; deterministic analytic feasibility table all grid. Primary simulated n=[29,39,40,41,46,54,58,75,76,103] and delta=[.05/3,.05], 20,000 independent calibration repetitions per cell for continuous uniform Z. Simulate in blocks; verify analytic exact failure B(k) (or zero for reject all) against observed rate and exact binomial MC CI. Compute true R(t)=1-t for uniform, not a finite test estimate. Report per-cell CDF, k, empirical failure, exact Clopper-Pearson MC interval, expected marginal risk, threshold quantiles. Predeclare simultaneous simulation-check criterion (e.g. Bonferroni-adjusted two-sided MC intervals over all tested cells); a flagged cell triggers implementation investigation, not selective rerun. MC intervals measure simulation uncertainty, not guarantee proof. No all-pass claim solely from observing no violations. Report exact rejection probability below/above delta. Example at n39 k0 failure .9^39~.01642. Use stable binomial cdf. For atoms: choose Z distribution supported {0,.2,.8,1} with prespecified weights [.1,.3,.5,.1], compute R(t)=sum w 1{z>t}; include ties at max and score=1. Demonstrate conservative bound and reject all behavior. Add bounded skew distributions (Beta(2,5), Beta(5,2)) with analytic CDF; verify strict tie test separately. 5,000 repeats per n=[40,54,76] per nonuniform cell, report MC uncertainty.

### 8.2 Paired cluster utility and upper-tail stress

Construct synthetic question clusters with 2 S, 8 non-S, paired policies driven by common latent cluster quality. Proposed toy model (all fixed before execution): generate one shared H~Normal(0,1), independent eps_i~Normal(0,1), score logits S=mu_S+0.7H+eps, nonS=mu_N+0.7H+eps. baseline score sigmoid(logit). MRV alternative reduces non-S logits only in simulation by gamma with shared policy noise, and reduces S by epsilon to represent cost; this is an oracle-labelled generative scenario, **not deployable algorithm**. Generate all 10 item scores for calibration/test, derive Z and U. Scenarios: identical policies (gamma=0, epsilon=0, no additional noise), improved ordering (gamma=.4, epsilon=.05), adverse support cost (gamma=.2, epsilon=.5), rare non-S high-tail contamination (Bernoulli .02 per cluster; replace one non-S score with .98 under both), tie/saturation (round all scores to 1 decimal), within-cluster dependence (shared H stronger 1.5), distribution shift (test mu_N+1, deliberately outside guarantee). Use mu_S=1.5, mu_N=-.5 as illustrative not fitted. Explicit scenario registry, verify all label-dependent parameters are synthetic only. Do not claim this proves real MRV gain. Test cohort n_test=1000 for simulation precision, not real-data sample-size recommendation. Compare D0 and D1 on matched cal size n=[40,54,76,103], D1 at 46 too; separate original fold study using balanced N=[61,81,87,113] with deterministic roles, pooled OOF U by cluster count. Use 2,000 independent trials per scenario/design/n, reduce predeclared only if CPU benchmark indicates excessive memory/runtime and before executing main run; no outcome-based truncation. Reuse synthetic cluster draws across matched methods to reduce variance; don't reuse calibration/test within a single D1 trial. Report expected and empirical risk, utility, coverage, accepted-set unsupported fraction, threshold distribution, probability of any positive utility, proportion of trials failing each policy and simultaneous family, paired U difference, tail contamination effect, all denominators and MC errors. For known true risk under latent dependence either integrate numerically with controlled error, or use a separate large reference sample and label approximate; no falsely exact claim. Analytic section 8.1 provides exact proof check; empirical Monte Carlo cannot validate all data-generating distributions.

### 8.3 Inference nonregularity demonstration

Use n=40/54, continuous Z, max statistic M. Ordinary empirical n-out-of-n bootstrap cannot produce M*>M, and with continuous sample unique max, P*(M*=M)=1-(1-1/n)^n≈.632. Derive and simulate. Demonstrate why recalibration bootstrap for H2 cannot simply be interpreted as validated percentile CI. If alternative subsampling/m-out-of-n/parametric tail inference is considered, explicitly state extra assumptions and validation needed; no formal H2 p-value retroactively. Synthetic experiment may compare diagnostic coverage under prespecified smooth and contaminated distributions, but does not establish universal validity. Keep original H2 p=NA.

### 8.4 Counterexamples required

High AUROC but poor upper-tail utility: construct many correctly ranked non-S items and one rare extreme negative tail. Show exact certificate can reject all S despite high global AUROC. Show failure of iid under duplicated calibration clusters (one latent draw replicated n times) and shifted target. Show item-level resampling of dependent cluster rows overstates n. Show gate redundancy and monotone transform invariance. Show accepted-set error fraction can be 1 while cluster risk small. Use simple analytic or synthetic examples with explicit probabilities, not empirical dataset rows. Counterexamples are part of Results appendix, not additional tasks.

## 9. Prospective data and power plan (N11.08)

Write `docs/N11_PROSPECTIVE_CALIBRATION_PLAN.md` with one primary D1 recommendation, no real-data access or score evaluation at this stage. Identify whether an existing *independent*, licensed, labeled biomedical claim-evidence conflict dataset can supply enough connected components, without collecting new annotations. Only metadata/literature/rights checks initially. Require supported, contradicted, conflicting and insufficient labels or a defensible, independently specified mapping; no automatic label invention. Connected-component grouping over question/source/document hashes and duplicates; pretraining/semantic overlap limits separately disclosed. No HealthContradict DEV/CAL/TEST reuse as new confirmation, no same-questions-with-new-variants as independent n, no SciFact/HealthFC pooling merely to inflate HC n. Do not claim a dataset exists or has enough eligible components until verified. Check author/supervisor permissions, license, access terms, prior exposure of model and researchers; aggregate-only reporting. New independent target population may differ from HC; define domain and conditional guarantee, no transfer claim. If impossible, record `BLOCKED_FRESH_CALIBRATION` and use stop-and-report path.

### Conditional utility comparison after freezing one pair of thresholds

Given independent held-out clusters with S, define paired D_i=U_MRV(G_i)-U_simple(G_i) in [-1,1]. Conditional on the frozen calibration and independent identically distributed test clusters in the target supported population, mean D estimates conditional utility gain. Hoeffding gives one-sided lower bound L=mean(D)-sqrt(2 log(1/eta)/m), clipped to [-1,1]. Two-sided interval radius sqrt(2 log(2/eta)/m). This is valid for bounded paired cluster outcomes, conservative, includes degenerate cases, and is conditional on thresholds (not a CI integrating calibration procedure variability). Use m independent clusters with defined U under both policies; missing scores not silently excluded; predeclare eligibility and missing rules. If formal test of positive gain needed, p=min(1, exp(-m max(mean(D),0)^2/2)) under null mean<=0; justify via Hoeffding. For practical target +.05, require point>=.05 and lower>0 under separately locked analysis; do not change original success criteria. For formal test of gain>.05 subtract .05 in null, a distinct and stronger claim. If two-sided interval and one-sided tests both used, label roles and allocate confidence appropriately. Conditional inference on fixed thresholds does not resolve original crossfit H2. If a tighter empirical Bernstein or exact multinomial method is adopted, prove assumptions and validity in new SAP rather than select after results. At eta=.05 and observed mean .05, conservative one-sided lower bound >0 needs m>2 log(20)/.05^2 (about 2397); this illustrates bound conservatism, not universal sample size. For two-sided .05 radius <.05 requires m>2 log(40)/.05^2 (about 2952). More practical power planning must use prespecified synthetic effect distributions, not observed N8 test effects.

Prospective power design: simulate D_i values in {-1,-.5,0,.5,1} for two-S clusters, predefined mean gaps 0,.03,.05,.10 and multiple variances (construct feasible discrete probability vectors, verify actual mean and variance). n_test candidates [25,50,100,200,400,800,1600,2400,3200]; 10,000 trials per cell, compute power of *chosen valid procedure* under its actual null/alternative, with exact MC binomial intervals. Distinguish point>=.05 criterion, positivity test, and risk certification probability. Power at true gap exactly .05 for a requirement estimate>=.05 may be around one half asymptotically under symmetric sampling, not automatically >=.8; do not promise 80% joint success at boundary. Include conservative design sizing and sensitivity; lock target sample size and data scope before looking at new labels or scores. If power inadequate, report underpowered rather than relaxing target. Do not fabricate DEV-only original power estimate. New plan is not a repair of historical Holm family. Original formal family remains incomplete; report nominal H3a components and H1 historical unless independently justified. If any new confirmatory hypothesis family arises, register it prospectively including alpha and multiplicity before new data.

## 10. H1/H3a and unresolved quality limitations (N11.09)

No new hypothesis fishing. Review original proposal H1 X2 scope and S–X definition; register separate future statistical plan if a valid confirmatory endpoint remains possible. Preserve observed canonical H1 0.044128, CI [-.06304,.14987], nominal historical p .4129. N9 X2 extension 0.585389 vs 0.532687 is descriptive. No H1 positive claim. H3a NI margin -.02, retention no-loss criterion; SciFact primary not supported. HealthFC secondary nominally satisfies both legs; intersection-union max only valid if both component tests are valid. N8 percentile-tail p-values not automatically valid, especially with recalibrated nonregular threshold. Do not create a new formal p by halving, centering or rounding a tail without a justified testing method and preregistered scope. Keep Holm `INCOMPLETE_VALID_INPUTS` (historical status PENDING_N8) and adjusted p NA. A conservative placeholder of 1 is not an observed p-value and not authorized in current SAP. H3b remains not established; blocked N6 schemas remain separate, defer until needed. No final 10/10 or superiority claim.

## 11. Implementation plan, outputs and test contracts (N11.10)

Proposed files (new, not assumed to exist):

```
configs/n11_config.json
N11_EXECUTION_GUIDE.md
docs/N11_PROTOCOL.md
docs/N11_MATHEMATICAL_PROOFS.md
docs/N11_PROSPECTIVE_CALIBRATION_PLAN.md
docs/N11_FINAL_REPORT.md
scripts/11_mathematical_design_refinement.py
utils/n11_theory.py
utils/n11_simulation.py
utils/n11_reporting.py
tests/test_n11_theory.py
tests/test_n11_simulation.py
tests/test_n11_gate_closure.py
tests/test_n11_cli.py
```

Do not change historical `calibrate` behavior silently; compare N11 reference implementation to existing code in regression tests. Config draft with schema version, status DRAFT_PENDING_APPROVAL, approved source/run hashes, seed, alpha=.1, delta_policy=.05, delta_family=.1, folds=3, grid above, fixed simulation counts, method IDs D0–D4, D1 proposed not approved, `allow_real_data=false`, `allow_candidate=false`, `allow_gpu=false`, `allow_test_tuning=false`, `allow_parent_write=false`, `allow_public_item_data=false`, `allow_push=false` until explicit authorized output, expected run_id and lock hash. Use separate run directory `manifests/n11/<run_id>/`, `results/n11/<run_id>/`, `figures/n11/<run_id>/`. No overwriting; resume only with matching config/code fingerprints. No raw synthetic row dumps necessary; aggregate results. A draft config can run pure dry-run/selftest, not main synthetic simulation until approved; real-data mode must refuse regardless of synthetic lock. CLI help and invalid-flag refusal tests. Test end-to-end `--full_synthetic` against fake output and temp checkpoint; functional insertion regression (N9 T69 class); no brittle string probing. Require code/tests/approval/push manifest content readback; verify SHA256 and distinguish local reports from actual Kaggle run.

Minimum new regression specifications (do not claim number passed until run):

| IDs | Contract |
|---|---|
| T11-01–05 | Alpha/delta validation, n=0, n=38/39 boundary, n54 k=1 rejected at .05/3, n46 k=1 accepted at .05 |
| T11-06–10 | Independent exact CDF check, n_min previous n fails, strict ties, score=1 reject all, undefined supported denominator |
| T11-11–15 | Continuous proof numeric equality, discrete conservative true risk, monotone transform rank invariance, CRC vs cert max, no inflated eligible n |
| T11-16–20 | Gate non-S bound by cases, boundary .4/.7/ties, D=0 one-way implication, q/s acceptance above .4, counterexample below .4 |
| T11-21–25 | Family budget sum, per-policy vs joint distinction, joint union Z, unequal allocation fixed before scores, D1 no extra fold events |
| T11-26–30 | Paired synthetic policies identical exactly, shared noise, independent calibration/test, contamination registry, RNG repeatability |
| T11-31–35 | Cluster vs item denominators, all-item coverage, accepted-set fraction, risk 0 not accuracy guarantee, D1 Hoeffding toy/edge cases |
| T11-36–40 | No test-derived power, effect distribution means, MC interval accuracy, bootstrap-max support impossibility, undefined handling |
| T11-41–45 | Gate G12 private DEV exclusion, G19 historic correction preserved, G20 code vs trace distinction, G23 stays blocked, N9-G09 remains historical FAIL |
| T11-46–50 | Draft refusal, real-data refusal, parent URL refusal, output allowlist, temp-checkpoint row insertion + end-to-end synthetic smoke |

Report actual independent assertions and pytest counts, not 50 if combined tests differ. Preserve old tests, document any skips and conditions. No test named PASS unless executed/verified. Add negative tests injecting a fold overlap, wrong delta, wrong denominator, data-dependent threshold, parent destination, invalid gate status and corrupted manifest. Synthetic run must fail on hard invariant violations, not on null/negative utility.

Required versioned outputs:

- Manifests: `n11_review_manifest.json`, `n9_review_closure.json`, `n11_config_manifest.json`, `n11_environment_manifest.json`, `n11_simulation_registry.json`, `n11_run_state.json`, `n11_quality_gates.json`, `n11_artifact_manifest.json`, `n11_decision.json`, `n11_summary.json`.
- Aggregate CSVs: `n11_feasibility.csv`, `n11_orderstat_exact_checks.csv`, `n11_certification_mc.csv`, `n11_joint_budget_comparison.csv`, `n11_utility_simulation.csv`, `n11_tail_stress.csv`, `n11_bootstrap_max_diagnostics.csv`, `n11_counterexamples.csv`, `n11_prospective_power.csv`, `n11_design_comparison.csv`, `n11_unit_tests.csv`, `n11_evidence_ledger.csv`, `n11_gate_closure.csv`.
- Figures: (1) minimum eligible n vs k across legitimate budget contracts, (2) simulated vs exact failure probability with MC uncertainty, (3) synthetic risk–utility and tail contamination, (4) bootstrap maximum degeneracy, (5) prospective power curves. Mark simulated results explicitly, not medical benchmark results. Use PDF/PNG with readable axis labels, exact denominators, no decorative charts. If figure unavailable, record status; no placeholder data. Tables generated from CSVs not manually retyped.
- Literature note with exact citations and distinctions: CRC = expected monotone loss; order-statistic binomial tolerance limit = high-probability; LTT = multiple testing framework. Compare to prior art without claiming novelty from standard facts.

## 12. Quality gates (N11.11)

Every gate needs evidence pointer, observed value, status PASS/FAIL/BLOCKED/NOT_RUN/NOT_APPLICABLE, scope and limitation. `N11-Gxx` are new-stage gates, not revisions of N8/N9 history. Hard gates before synthetic execution: G01–G04. Hard gates before real data: out of scope, explicit refusal. Design blockers are valid outputs; do not relabel them passes. If N9-G09 unresolved, only synthetic/theoretical path under explicit new approval.

| Gate | Criterion |
|---|---|
| G01 | Correct V2 identity and parent read-only isolation |
| G02 | N11 approval, config lock, synthetic-only scope |
| G03 | Historical source and report hashes pinned |
| G04 | No real data/candidate/GPU or new annotations in synthetic run |
| G05 | Four N8 residual gates classified using exact evidence |
| G06 | N9-G09 historical failure retained; no false closure |
| G07 | N9 errata and denominators reconciled |
| G08 | Primary risk and budget unchanged |
| G09 | IID/exchangeability assumptions and eligible denominator explicit |
| G10 | Theorem A proof and tight continuous boundary checked |
| G11 | Strict tie/reject-all proof and tests |
| G12 | Expected CRC vs high-prob guarantee distinction |
| G13 | Rank invariance and gate bound proof correct |
| G14 | Exact binomial table independently verified |
| G15 | Family allocation valid, alternative contract labelled |
| G16 | No unapproved candidate or best-fold selection |
| G17 | Synthetic RNG registry/paired draws reproducible |
| G18 | MC precision, uncertainty and true risk method reported |
| G19 | Dependence/shift/tail counterexamples explicit |
| G20 | Bootstrap nonregularity diagnostic not formal inference |
| G21 | D1 prospective power design and valid conditional inference |
| G22 | Fresh data feasibility verified or BLOCKED explicitly |
| G23 | H1/H2/H3a and Holm no invalid substitution |
| G24 | Regression tests and end-to-end smoke |
| G25 | Actual CPU runtime, 0 GPU h |
| G26 | Public artifacts aggregate-only; no credentials or restricted data |
| G27 | Versioned artifact hash/readback (if approved upload) |
| G28 | Checkpoint row insertion and Telegram status (if approved) |
| G29 | Clear final decision, scientific limitations and stop criterion |

## 13. Kaggle execution sequence (N11.12)

These commands are proposed interfaces to implement and test, not existing runnable commands today. Do not simply paste before the new script exists and is approved. Use private CPU notebook, only V2 secrets, fixed commit. Do not attach original PAT. Never put token in shell arguments or output. No actual network pushes in first preflight.

```
# Clone V2 using approved askpass or public read, no token in URL
cd /kaggle/working/Medrisk-Varify-2
# Verify current SHA and lock; checkout approved execution commit as appropriate
python -m compileall -q utils scripts tests
python -m pytest -q
python scripts/11_mathematical_design_refinement.py --selftest --no_push --no_telegram
python scripts/11_mathematical_design_refinement.py --dry_run --config configs/n11_config.json --no_push --no_telegram
# after approval and fingerprint verification, synthetic only
python scripts/11_mathematical_design_refinement.py --full_synthetic --config configs/n11_config.json --run_id <approved_unique_run_id> --no_push --no_telegram
```

Inspect exit codes, stdout redaction, state manifest and all outputs. An empirical or candidate mode must refuse. Once user authorizes aggregate-only publication to V2, use reviewed `--publish_verified` for the same versioned run (no recomputation) with exact destination allowlist, git pull --rebase as safe, no force, verify remote hashes, insert checkpoint row `N11 SYNTHETIC COMPLETE — REVIEW REQUIRED`, no N10 auto-run. Optional Telegram sanitized summary only if approved. Verify delivery with response or user confirmation. If publication not authorized, keep outputs private and status `NOT_APPLICABLE` or `NOT_RUN` for publication gates. No claiming full completion based solely on exit 0. Handle stale notebook logs by checking notebook version/run ID and readback, not status tab alone.

## 14. Decision rule and subsequent roadmap

N11 outputs one of: `PROSPECTIVE_DESIGN_READY_FOR_REVIEW` (proofs and design locked, actual fresh data feasibility and power plan established; no empirical run yet); `BLOCKED_FRESH_CALIBRATION` (valid method but no suitable independent data or feasible sample size); `MATHEMATICAL_REFINEMENT_NOT_JUSTIFIED` (no valid improvement construction; retain original theory and null results); `TARGETED_SCORE_REFINEMENT_REVIEW` (tail failure suggests a justified fixed score refinement, but requires separate development/independent calibration/test, not replay on A81/B61 as confirmation); `IMPLEMENTATION_BLOCKED` (hard invariant fails). Preserve N9 decision, no automatic approval. Candidate `r=s*max(a-b,0)` remains NOT_RUN, no new candidate registered here. A scalar penalty may reduce both S and non-S; no guarantee of better utility. If valid and feasible D1 is approved, subsequent N13 can be *one* independent focused validation of frozen MRV vs simple at same guarantee, optionally targeted N10 component analysis only if needed to explain ranking. N12 robustness conditional on the same mechanism, not unrelated tasks. N14 independent audit and N15 manuscript required; if no feasible fresh design, stop with limitations rather than prolong experiments. E10 window inference, N10 and N12 remain deferred unless separately justified. No GPU until specific required inference is approved.

## 15. Part L — completion report template

Submit actual report and aggregate artifacts, not this template filled with predicted numbers.

1. Run ID, notebook version/URL, timestamps UTC and Dhaka, source and config SHA, lock approval, parent SHA before/after, CPU/runtime/GPU actual, exit codes. Distinguish theory review, synthetic execution and empirical NOT_RUN.
2. N9.09 review record; G09 historical FAIL; N8 G12/G19/G20/G23 exact statuses/evidence; errata wording, paired denominators and inference limitations.
3. Theorem statements, assumptions, proof checks, rank invariance, gate bound, counterexamples, literature citations. List any failed proof or unresolved claim.
4. Feasibility table k=0..5, original vs D1 and joint alternative, exact CDF checks; n54 k=1 correction, prospective n cal and n test separate.
5. Synthetic registry and actual repetitions, seeds, MC exact vs observed rates/intervals, ties, dependence and shift; every scenario including negative results.
6. Utility comparisons (synthetic labelled), risk, retention, coverage, unsupported fraction, true risk evaluation method, threshold and uncertainty; no medical claims from simulation.
7. Bootstrap max diagnostic; H2 formal p NA, H1 historical, H3a nominal, Holm incomplete; no invalid substitution.
8. D1 prospective dataset/license/independence/eligibility feasibility; conditional inference proof; power design and chosen planning criteria; reasons if BLOCKED; no new annotation.
9. Tests executed/pass/fail/skipped, negative and integration tests, all gates and evidence pointers; distinguish hard failures and honest blockers. Figure/table consistency.
10. Artifact hashes/links, GitHub readback if authorized, checkpoint/Telegram status, zero GPU budget verified. Record no writes to original repo and no historical artifact overwrites.
11. One final decision with rationale, remaining blockers, proposed next stage and explicit NO-GO list. Candidate replay, E10 and N10 not started automatically. Ask for scientific review before any real-data work.

## 16. Primary literature and scope

- Angelopoulos, Bates, Fisch, Lei, Schuster, *Conformal Risk Control*, ICLR 2024. Official abstract: https://proceedings.iclr.cc/paper_files/paper/2024/hash/f3549ef9b5ff520a7e41ff3cc306ab2b-Abstract-Conference.html . Expected monotone-loss control, not identical to conditional high-probability risk certification.
- Angelopoulos et al., *Learn then Test: Calibrating Predictive Algorithms to Achieve Risk Control*. https://arxiv.org/abs/2110.01052 ; journal record: https://www.gsb.stanford.edu/faculty-research/publications/learn-then-test-calibrating-predictive-algorithms-achieve-risk . Multiple testing for finite-sample risk guarantees. Review full paper and assumptions before any implementation beyond the simple fixed-threshold binomial proof above.
- Distribution-free one-sided order-statistic tolerance limits (Wilks): https://www.jmp.com/support/help/en/19.2/jmp/statistical-details-for-tolerance-intervals.shtml . Check exact binomial derivation above independently; do not claim this classical construction as new.
- Hoeffding bounded-variable inequality: classical concentration for independent bounded test cluster differences; proof and limitations to include in N11 mathematical appendix.

**Final principle:** the paper remains about conflict-aware selective medical evidence verification. A mathematically honest design limitation, an independently validated refinement, or a well-supported negative result is preferable to a larger pile of disconnected experiments. N11 must decide what is feasible without sacrificing the original risk contract. No fabricated evidence, no automatic escalation, no target relaxation to win.
