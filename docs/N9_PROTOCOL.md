# N9 Protocol — Root-Cause Analysis and Targeted Policy Refinement

**Status: DRAFT — review and lock before real-data execution. PREPARATION ONLY — no Kaggle run, no GitHub push, no code changes, no config lock.**
Prepared from the N9 protocol (`~/workspace/user/files/N9.md`, DRAFT, received 2026-12-09).

- Project: MedRisk-Verify Phase 2
- Stage: N9 (module E9; E10 window inference is conditional, not authorized in this protocol)
- Source repository (read-only): `yeatasim-cse9/medrisk-verify`
- Source commit (frozen): `2e4e8ecd32d33333fb8a0577b509a2ab4e760519`
- Destination repository (only write destination): `yeatasim-cse9/Medrisk-Varify-2`
- Seed: `20261207`
- Compute: Kaggle CPU only, 0 GPU hours, no model training, no new model inference, no new datasets, no human annotation
- Script: `scripts/09_root_cause_and_refinement.py` (implementation file, built separately; DRAFT)
- Config: `configs/n9_config.json` (`protocol_status: DRAFT_PENDING_APPROVAL`)
- Predecessor: N8, run `n8-20261209-091500-v1`, Kaggle Version 7; 30m49s CPU; 0 GPU-h
- N8 artifact commit: `cc27978`, full SHA `cc27978031c78a2f0b8ce8d76ed12d3f3a859a64`
- N8 execution commit: `ee4c3c47cdd67eb9298355cd984f8788ba6c1f16`

This is an implementation specification, not a completed experiment, approved amendment, or executable notebook. It is a faithful copy of the received N9 protocol below, with review corrections recorded ONLY in the Amendments section that follows. The protocol body itself has not been silently edited.

## Amendments (2026-12-09, review corrections)

Six factual corrections verified by review on 2026-12-09. Each entry gives the original wording from the received protocol and the corrected wording. The protocol body below is reproduced verbatim; these amendments are where the corrections live. Nothing here authorizes execution: the protocol remains DRAFT, and the config is NOT locked.

### Amendment 1 — §2 Telegram delivery: confirmed, not merely reported

- **Original wording (§2):** "User reports Telegram delivery."
- **Corrected wording:** "User confirmed Telegram delivery 2026-12-09 16:40 +06."
- **Reason:** The user confirmed in chat on 2026-12-09 16:40 +06 that the N8 Telegram completion notice arrived. The N8 final report (§13) had recorded delivery confirmation as "not independently verified from the available evidence"; that is now superseded by the user's direct confirmation. Record delivery confirmation separately from the HTTP send status in the N9 run.

### Amendment 2 — §2 local test count: 164, not 163

- **Original wording (§2):** "N8 recorded 8 PASS, 26 NOT_RUN, 0 FAIL, 138 Kaggle pytest passes and 25 skips; 163 local passes are reported."
- **Corrected wording:** "N8 recorded 8 PASS, 26 NOT_RUN, 0 FAIL, 138 Kaggle pytest passes and 25 skips; 164 local passes are reported."
- **Reason:** The local suite grew from 163 to 164 with regression test T69 (checkpoint-row insertion, pinning the post-V7 `update_checkpoint` fix). The N9 protocol's "163" is stale. Use 164 as the local baseline count in N9.02 gate reconciliation and in any N9 test-matrix baseline.

### Amendment 3 — §8 "hard gate a*1[V=S]": defined as a diagnostic ablation

- **Original wording (§8):** "For each policy (q, simple, s; hard gate a*1[V=S] as ablation only), compute …"
- **Corrected wording:** The §8 ablation is defined explicitly in `docs/N9_METRIC_DEFINITIONS.md` as the diagnostic ablation policy `a_gated = a if V == S else 0` — the raw support score `a` gated by the predicted verdict (released only when the predicted verdict is S, zero otherwise). It is distinct from `q = s·1[V=S]` (the frozen MRV score gated by the verdict) and distinct from the continuous score `s` and the simple comparator `a(1-b)`.
- **Reason:** The received protocol names the ablation but never defines it. Without a definition, `a*1[V=S]` could be confused with `q` (which gates `s`, not `a`). The definition is recorded in the metric definitions, not by editing the protocol body.

### Amendment 4 — §7.2: the t > 0.4 condition stated explicitly

- **Original wording (§7.2):** "For any lambda >= .4, q>lambda iff s>lambda. … The resulting ungated and gated policies have identical final thresholds and identical release decisions for these particular folds." (The argument is given without an explicit condition on the CRC-count part.)
- **Corrected wording:** For the CRC-count part of the q/s equivalence argument, the condition is stated explicitly: **for t > 0.4, {Z > t} and {Z_s > t} coincide cluster-wise**, because V != S items cannot exceed 0.4 (per §7.2: h < .4 gives simple ≤ a < .4; X verdict gives simple ≤ .3; a ≤ b gives simple ≤ .25; hence s ≤ simple ≤ .4 on all V != S items). All N8 λ_crc are 0.644–0.761 (A81 MRV 0.704363 / 0.682557 / 0.704363; B61 MRV 0.704363 / 0.704363 / 0.643975; simple 0.707564–0.761259), so the condition holds for these folds. The equivalence must still be verified numerically per fold in the N9 diagnostics (§7.2, final paragraph) — it is an analytic prediction conditional on the cached formulas, not a measured N9 result.
- **Reason:** The CRC count argument only goes through above the 0.4 bound; below it the gate can matter. Stating the condition makes the scope of the equivalence checkable and prevents overgeneralising it to low thresholds (where §7.2 itself says the gate may matter).

### Amendment 5 — §7.3: the ten-item counterexample is generic mathematics only

- **Original wording (§7.3):** "Construct counterexample: 100 clusters, one cluster releases ten unsupported items, no supported items released; empirical cluster risk 1%, accepted-set unsupported fraction 100%."
- **Corrected wording:** The counterexample is generic mathematics only — an HC cluster has at most 8 non-S items, so releasing ten unsupported items from one cluster is not realizable within HealthContradict. Use 8 (one cluster releasing all eight of its non-S items) if a realizable version is wanted: 100 clusters, one cluster releases eight unsupported items and no supported items; empirical cluster risk 1%, accepted-set unsupported fraction 100%.
- **Reason:** The ten-item version exceeds the HC cluster size (10 items = 2 S + 8 non-S). The logical point — cluster-level risk does not bound the accepted-set unsupported fraction — is unchanged; only the realizability note is added so the example is not misread as an HC observation.

### Amendment 6 — Preexisting N9 checkpoint row added during prep

- **Original wording:** No N9 row existed in `CHECKPOINT.md` (the protocol §4.2 requires adding one before real execution, and §15 test T9-34 covers row insertion).
- **Corrected wording / action taken during preparation (2026-12-09):** A preexisting N9 checkpoint row was added to `CHECKPOINT.md` during prep, inserted after the N8 row: script `09_root_cause_and_refinement.py`, status `[ ] PENDING`, GPU 0.000, artifact `configs/n9_config.json`, note "N9 root-cause analysis + targeted refinement, DRAFT — prep only, not locked". No other checkpoint row was changed.
- **Reason:** The protocol requires the row before real execution; adding it during prep (with PENDING status and an explicit "not locked" note) satisfies §4.2's precondition without implying any execution has happened.

### Amendment 7 — Protocol LOCKED (2026-12-09 17:41 +06 / 11:41 UTC)

- **Action:** `configs/n9_config.json` flipped from `DRAFT_PENDING_APPROVAL` to `LOCKED`, with the lock-only fields the config schema requires: `licence_status: GRANTED`, `licence_evidence_ref: DATA_LICENSING.md`, `candidate_amendment_sha: ""` (empty — no candidate amendment is registered; the candidate replay stays blocked until a separate amendment lock). No other config value changed.
- **Approved protocol SHA-256:** `e55ac09bff518b90036acb7c2a16e85600c9748a6b37ab5b14f0cbd5e3d4cf88` (uploaded `~/workspace/user/files/N9.md`). The config schema is closed — `locked_at` and `protocol_sha256` are NOT config fields, so the lock timestamp and protocol SHA live here, not in the config.
- **Locked config fingerprint:** `1185a05556da494f` (replaces the DRAFT fingerprint `4b26d0ab5b47f0a2`).
- **Lock decisions (§4.2):** fixed sensitivity cells (alphas [0.05, 0.10, 0.15, 0.20] × delta_stars [0.025, 0.05, 0.10]); H1/X2 scope resolved in N9.08 or reported BLOCKED_SCOPE; no new formal inference (H2 formal p stays null, Holm stays PENDING); candidate budget zero — no candidate replay without a separate amendment lock and run ID.
- **Lock verification (local, 2026-12-09):** full suite 217 passed / 0 failed / 0 skipped (16m06s); selftest PASSED + synthetic 7/7; `--dry_run` VALID, exit 0; `--full` refuses exit 2 while DRAFT (verified before lock). First lock attempt failed dry-run validation (two non-schema fields added by mistake); corrected to the schema fields above and re-verified VALID before proceeding.
- **Authority:** user + supervisor approval 100% (2026-12-09 16:39 +06) plus the user's blanket approval (2026-12-09 16:42 +06) to proceed without further approval-seeking on the approved protocol steps.

### Provenance note (2026-12-09)

- N8 artifact commit `cc27978`, full SHA `cc27978031c78a2f0b8ce8d76ed12d3f3a859a64` (final push of the N8 V7 run, 2026-12-09 09:45:55Z, 37 artifacts). This is the commit to pin when the N9 script resolves N8 artifacts; do not assume `main` is immutable — record the post-run checkpoint/test repair commit separately when it is resolved.
- N8 Telegram delivery: user confirmed 2026-12-09 16:40 +06 (see Amendment 1).
- Protocol approval: user + supervisor approval 100% recorded 2026-12-09 16:39 +06 for the N9 protocol and its review. **LOCKED 2026-12-09 17:41 +06** (see Amendment 7); empirical execution now authorized on Kaggle preflight + `--full` under the locked config.

---

# N9 — Root-Cause Analysis and Targeted Policy Refinement

**Project:** MedRisk-Verify Phase 2  
**Module:** E9 (risk–utility bottleneck and sensitivity); E10 window inference is conditional, not authorized in this protocol.  
**Status:** DRAFT — review and lock before real-data execution.  
**Execution repository:** `yeatasim-cse9/Medrisk-Varify-2`  
**Immutable parent:** `yeatasim-cse9/medrisk-verify@2e4e8ecd32d33333fb8a0577b509a2ab4e760519`  
**N8 reference run:** `n8-20261209-091500-v1`, Kaggle V7, CPU 30m49s, execution commit `ee4c3c47cdd67eb9298355cd984f8788ba6c1f16`.  
**Accelerator:** CPU, no training, no new inference, no new annotation, 0 additional GPU hours.  
**Master seed:** 20261207.  
**Design decision:** do not expand tasks simply to finish a predetermined experiment count. This protocol supersedes the broad N9 sensitivity/window sweep until its root-cause evidence justifies further inference. It is not an authorization to modify the parent repository or replace prior results.

## 1. Scientific objective and stopping rule

One problem, one unified solution, one paper. The central question is whether conflict-aware evidence profiling can improve evidence-consistent retention at matched cluster-level risk control. N8 found no observed utility advantage over a(1-b) in either design. N9 must explain this, not manufacture improvement. It separates three bottlenecks: (i) score overlap between S and non-S; (ii) loss of useful distinctions through the frozen score and verdict gate; (iii) conservative finite-sample maximum certification. The intended manuscript contribution is a defensible explanation of the risk–utility bottleneck and, only if warranted, a bounded, prespecified refinement suitable for later independent evaluation.

The mandatory phase ends when the metrics are corrected, score/certification attribution is reproduced from cache, gate evidence is reconciled, and a signed decision is recorded: STOP_AND_REPORT, DESIGN_REFINEMENT, or TARGETED_INFERENCE_REQUIRED. A positive result is not a pass criterion. Do not start N10 or GPU inference automatically. A complete negative result may justify stopping the empirical programme after necessary theory, scope-aligned external validation and final audit. Never keep adjusting parameters, thresholds, folds or endpoints until a favourable result appears.

## 2. Verified starting point and caveats

Reference files in V2: `docs/N8_FINAL_REPORT.md`, `CHECKPOINT.md`, `manifests/n8/n8-20261209-091500-v1/n8_summary.json`, `n8_quality_gates.json`, `n8_holm_status.json`, and `results/n8/n8-20261209-091500-v1/` CSVs. Pin the actual artifact commit `cc27978` (resolve full SHA) and the post-run checkpoint/test repair commit separately. Record both; do not assume `main` is immutable.

| Quantity | A81 retrospective | B61 development-disjoint amended |
|---|---:|---:|
| Evaluation clusters | 81 | 61 |
| MRV and simple U | 6/162 = 0.0370370370 | 4/122 = 0.0327868852 |
| Cluster any-error risk (each policy) | 1/81 = 0.0123456790 | 1/61 = 0.0163934426 |
| All-item coverage, corrected | 12/810 = 0.0148148148 | 10/610 = 0.0163934426 |
| Accepted-set unsupported fraction | 6/12 = 0.5 | 6/10 = 0.6 |
| MRV - simple U | 0 | 0 |
| Positive-U folds (each policy) | 1/3 | 1/3 |
| Diagnostic bootstrap interval | [0,0.148148] | [0,0.131148] |
| Formal H2 p | NA | NA |

Both designs reused the same underlying HealthContradict data and overlap; do not treat them as independent replications. A81 includes 20 scorer/parameter/comparator selection clusters; B61 excludes them, but its outcomes are now known. Any N9 refinement informed by these outcomes is exploratory, even if coefficients are subsequently selected only on original DEV. A new protocol lock cannot make B61 an unseen test. H1 canonical estimate +0.044128 (95% marginal CI [-0.063042,0.149866]); original X2 scope remains unresolved. H3a primary SciFact NI leg positive, retention leg not established; HealthFC secondary nominal positive. Joint p-values in N8 are approximate percentile-tail bootstrap values, not automatically calibrated null tests; preserve them as nominal and do not assert formally valid Holm inference. H2 is evaluated but no formally valid p-value exists. Use status `PRIMARY_HOLM_PENDING_VALID_INPUTS` rather than waiting on an already completed N8. No population equivalence from a zero estimate, no unconditional certification from retrospective data, no clinical safety claim.

N8 recorded 8 PASS, 26 NOT_RUN, 0 FAIL, 138 Kaggle pytest passes and 25 skips; 163 local passes are reported. N6 caches remain blocked. User reports Telegram delivery. Licensing permission and supervisor approval are recorded as user-reported in DATA_LICENSING.md, not independently inspected; ensure approved scope covers the intended private cache analysis. Do not publish raw text or item-level scores.

## 3. Work packages and outputs

| ID | Task | Required status before proceeding |
|---|---|---|
| N9.01 | Pin source, scope, environment, permissions | prerequisites verified |
| N9.02 | N8 correction and gate reconciliation | correction verified; critical gates evidenced |
| N9.03 | Private cache and fold-registry validation | exact hashes, exact keys, canonical counts |
| N9.04 | Algebraic properties and invariance tests | proof and tests reviewed |
| N9.05 | Score separation / error-tail analysis | descriptive evidence complete |
| N9.06 | Certification bottleneck decomposition | same fixed folds, budgets, policies |
| N9.07 | Prespecified sensitivity and influence diagnostics | labelled exploratory, no selection |
| N9.08 | H1/X2 and rejection-definition closure | scope resolved or blocked explicitly |
| N9.09 | One candidate refinement design gate | written rationale or STOP |
| N9.10 | Optional locked candidate replay | only after explicit approval, otherwise NOT_RUN |
| N9.11 | Tests, reproducibility, figures, evidence ledger | required gates checked |
| N9.12 | Final review, remote readback and next-step decision | immutable run report |

## 4. N9.01 — Preconditions and protocol lock

1. Verify `GITHUB_REPO_V2` exactly equals `yeatasim-cse9/Medrisk-Varify-2`. Attach only `GITHUB_TOKEN_V2`, `GITHUB_REPO_V2`, `TG_BOT_TOKEN_V2`, `TG_CHAT_ID_V2`. No Phase 1 fallback, no shared dual-scope token, no tokens printed. Keep source reference clone detached at parent SHA, push URL DISABLED. Do not run old automation with credentials.
2. Verify N00-B manifest and N7 closure; verify N8 checkpoint and fixed N8 insertion test T69. Add a preexisting N9 checkpoint row before real execution; also test generic row insertion, idempotence, readback, no duplicate row, and known-step restriction. Update checkpoint only to DONE after remote verification. The old checkpoint text READY FOR MANUSCRIPT is historical, not authority to skip unresolved scientific work.
3. Create `docs/N9_PROTOCOL.md`, `docs/N9_METRIC_DEFINITIONS.md`, `configs/n9_config.json`, `docs/N9_EXECUTION_GUIDE.md`. Append dated amendments to SAP/registry; do not rewrite old locks. User/supervisor approves decisions: fixed sensitivity cells, scope of H1 X2 extension, no new formal inference, optional candidate budget and approval gate. Store approved protocol SHA-256. Do not rerun real-data analyses on an unlocked config.
4. Record Python executable, package versions, CPU cores, memory, threads, UTC timestamps, V2 commit and parent commit; check actual accelerator=None. No GPU quota consumed in N9 mandatory phase.
5. Author permission and supervisor approval documented; keep correspondence private. No source redistribution, no public raw caches, no question text, source IDs, per-cluster predictions, or individual bootstrap records that risk disclosure. Public aggregate results and content hashes only.
6. Plan separate private working directory `/kaggle/working/mrv_n9_private/<run_id>` and immutable public output directory `results/n9/<run_id>`. Verify free space and no collision. Use local temp files then atomic rename. A resume must check configuration, code, inputs and previous output hashes.

## 5. N9.02 — Mandatory N8 reporting correction and gate closure

### 5.1 Coverage defect (verified in source)

`utils/crossfit.py` lines 479 and 548 currently compute `coverage = acc_s / sup_tot`. Correct all-item coverage is `tot_acc / tot_items`. Keep supported-item retention as a distinct column, and cluster mean U as another. For HC each cluster has two S items, so item S retention equals cluster mean U; this equality is not generally true on native data. Never reuse coverage as an alias for U.

```python
mean_U = mean(cluster_U for eligible_for_U_clusters)
supported_item_retention = accepted_S / total_S if total_S else None
coverage = total_accepted / total_items if total_items else None
item_false_acceptance = accepted_nonS / total_nonS if total_nonS else None
accepted_set_unsupported_fraction = accepted_nonS / total_accepted if total_accepted else None
```

For A81 fold 0, actual coverage 12/270 = 0.044444; B61 fold 0, 10/210 = 0.047619. Other folds zero. Pooled actual coverage 12/810 and 10/610, not 6/162 and 4/122. Fix both fold and pooled code, check all tables, plots and textual uses. Regenerate only affected artifacts under N9 correction namespace (e.g. `n8_pooled_results_corrected.csv`); preserve original run bytes. Add regression with unequal support prevalence and separate values for all three metrics. The published counts suffice to correct this reporting defect without a full rerun; validate against private replay.

### 5.2 Calibration count naming and nontriviality

`utils/crossfit.py::calibrate_and_validate` returns `cal_any_error_count=above_crc` (line 180). Rename to `cal_any_error_count_crc` in new output; also compute `cal_any_error_count_final` at lambda_final and `cal_any_error_count_cert`. For k=0 and strict >, final calibration exceedances MUST be zero; CRC exceedances may be nonzero (N8 A81 4, B61 3). Do not change thresholds solely to repair a label. Keep threshold_feasible, threshold_below_one, observed_positive_U and MRV superiority as four distinct statuses. Fold 0 had feasible thresholds and positive observed U for both policies; folds 1–2 had zero utility. The sentence in the N8 report saying no fold had positive nontrivial utility is inconsistent with its own table. Replace in a dated addendum with: 'Both policies retain some supported items in fold 0 only; neither exhibits an advantage or positive utility in every fold.'

### 5.3 Inference corrections and gate reconciliation

H3a `utils/multiplicity.py::noninferiority_p_bootstrap` uses uncentered percentile-tail proportions (observed sampling bootstrap at the margin). This is not automatically a calibrated null p-value, particularly for discontinuous retention. Max of two valid one-sided p-values is an intersection-union test, but validity of each input must be established. Label N8 joint values 0.2977 and 0.0105 as nominal/approximate unless a justified inference method is validated. Do not swap in a new p-value until a preapproved SAP and diagnostics establish suitability. Preserve point estimates and existing nominal intervals; no primary success. H2 formal p remains NA. No new Holm result. A conservative missing-hypothesis p=1 sensitivity, if approved later, is a labelled conservative testing device, not recovered evidence. N9 does not need to generate it.

Reconcile 26 N8 NOT_RUN gates in a separate `n8_closure_<run_id>.json`: G01–03 preflight/source/credential records; G08–12 canonical counts, exclusion and lineage; G14–19 roles, exact budgets, threshold isolation, strict decisions, paired counts, pooled weighting (G19 has actual defect); G20–22 bootstrap sharing/multiplicity/interval limitations; G23 blocked power design explicitly documented; G24–26 inference and no selection; G28 synthetic checks; G29 figures/table consistency (regenerate affected coverage plots); G31–32 remote readback/checkpoint/Telegram; G34 final distinction. For each record gate_id, original status, evidence path/hash, independent check performed, status and residual limitations. Not evidence = NOT_RUN/BLOCKED; no mass PASS. Record G19 correction in new artifact, not as original pass. Assess whether gates marked hard actually fail closed on NOT_RUN, BLOCKED and FAIL. Test this. Do not call an empirical run scientifically closed with critical gate gaps.

The N8 synthetic 1/200 exceedance and 50/50 coverage are small descriptive checks, not proof of theorems or bootstrap validity. Retain N8's blocked power diagnostic; no post-hoc observed-power calculation. If N9 cannot resolve a critical dependency, stop and document it. N6 schema issue is not N9 dependency; schedule only if later required.

## 6. N9.03 — Inputs and private replay

Acquire release files with HTTP status, asset ID, size, SHA256 and schema verification against N7 and N8 manifests. Exact expected hashes:

| Asset | Rows | SHA-256 |
|---|---:|---|
| hc_item_profiles.parquet | 1106 | e61efb9ecbdd9e371fb58cece8c35417f3880dc16e19e5347fe3f0e7451e532f |
| e1_mei_scores.parquet | 1106 | 4f1b096a4ec1ebe763246acdb1dfd2243472b09147f00a616e499c606a857494 |
| hc_window_scores.parquet | 28626 | 92ff26cba12e731116f2ef2c612cc0a07a4ce5a93ba1c062ab493e1aeac6b6aa |

Optional e3 native cache for future independent H3a method audit only; N9 does not redo transfer. Verify Parquet columns a,b,h,k,D,s,q,V,q_simple,condition,proposed_answer,split,group,cluster_id,item_id. Window columns item_id,cluster_id,split,condition,source_id,window_idx,e_u,o_u,n_u,m_u,v_u. E1 has score_mrv,score_simple,score_deberta and verdicts. q_joint nulls outside DEV are expected in profile; diagnostic gold_brier_y nulls expected. No default zeros for missing required scores. Distinct source IDs within an item are not globally verified source provenance. Exact duplicate windows in DUP diagnostics were documented; retain correct semantics, do not drop canonical rows arbitrarily. Validate canonical joins, label consistency, finite [0,1] scores, formula tolerance 1e-6 (record measured error), no missing cluster scores.

Canonical population 810: S=162,C=162,X=324,I0=162; 81 clusters, 10 each; DEV 200, CAL 360, TEST 250. X2=134, DUP=162 excluded from Z/U. B61=610 items, S=122, non-S=488. Rebuild folds using N8 algorithm: sorted exact UTF-8 cluster IDs, default_rng(20261207).permutation, array_split 3. Verify full N8 hashes A81 `fc929f2722d16c5263b6fc9e88b260c8e8e5b8a4475c395e77fbd2e47b57c6d0`, B61 `959c3abe5d57cd3af43c15d163b6604014d928c8499ee0178d58a5219be1e26f` using exact N8 serialization, not a new hash convention. Expected test sizes [27,27,27] and [21,20,20], calibration [54,54,54] and [40,41,41]. No change in fold order, no seed search. Each cluster test once, calibration twice, B61 original DEV intersection zero. Verify per-policy counts, thresholds and U/risk before sensitivity. Stop on unexplained differences.

## 7. N9.04 — Mathematical diagnosis before simulation

### 7.1 Bounded score relation

From the frozen proposal and `scripts/02_stance_and_profile_cache.py::profile_q` (681–699):

```
h=max(a,b); k=2*a*b/(a+b+epsilon)
V=I if h<tau0; else X if min(a,b)>=tau_x;
  else S if a>b; else C if b>a; else I
s=a*(1-b)*(1-eta*k)*(1-zeta*D)
q=s if V==S else 0
simple=a*(1-b)
```

At eta=0, zeta=1, tau0=.4, tau_x=.7: 0 <= q <= s <= simple <= 1, assuming scores in their domains. No-k ablation is inactive; do not advertise it as a benefit. D is second-largest distinct-source opposition; with a single unique source D=0. Verify these identities on cached canonical and diagnostic items; verify using independent float64 recomputation, not by calling original metric twice. Report any tolerance failures. Do not use gold at inference.

### 7.2 Why removing only the hard verdict gate cannot rescue high-threshold release

For any non-S *predicted verdict* (not gold):
- If h<.4, simple <= a < .4.
- If min(a,b)>=.7 (X), simple <= 1*(1-.7)=.3.
- If a<=b (C or tie), simple <= a*(1-a) <= .25.
Thus on all V != S items, s <= simple <= .4. For any lambda >= .4, q>lambda iff s>lambda. For any calibration set whose max q > .4, max s equals max q: non-S-verdict s cannot exceed .4, while S-verdict s=q. At k=0, if final thresholds are calibration maxima >.4, CRC cannot increase past the max when feasible. The resulting ungated and gated policies have identical final thresholds and identical release decisions for these particular folds. This is an analytic prediction conditional on the cached formulas, not a measured N9 result. All N8 final MRV thresholds exceed .4. Verify numerically on every fold. If q and s diverge unexpectedly, inspect the actual score lineage, precision, tie rule and verdict implementation before any interpretation.

Continuous s may improve Brier/hinge on lower scores and MedHallu ranking; this does NOT imply it rescues N8 certified utility. Do not spend GPU quota solely to test s on the existing caches. For q at .4 or lower, the gate may matter; compare in prespecified descriptive sweep. Do not remove the four-state verdict from the framework without a separate approved method change.

### 7.3 Risk estimand versus accepted-set error

For G, Z=max_{nonS} q and L=1{Z>lambda}. U=mean_{S} 1{q>lambda}. Pooled L is mean over eligible clusters. Accepted-set unsupported fraction is item ratio among accepted items; no implication of <=alpha follows from cluster-level risk without additional assumptions. Construct counterexample: 100 clusters, one cluster releases ten unsupported items, no supported items released; empirical cluster risk 1%, accepted-set unsupported fraction 100%. Low risk achieved by near-universal abstention is not a useful hallucination filter. Report both, do not silently change the estimand. An additional selective-risk guarantee would be a different theorem/endpoint and requires a separate proposal amendment and independent validation, not a quick fix.

## 8. N9.05 — Score-separation and tail audit (mandatory CPU)

For each policy (q, simple, s; hard gate a*1[V=S] as ablation only), compute for DEV, original CAL, original TEST, B61 and A81. These are descriptive; do not treat overlapping populations as independent. Canonical S,C,X,I0 separately; X2 and DUP as separate diagnostics. Record n, zero count, unique values, mean, median, quantiles 0.05/0.25/0.75/0.90/0.95/0.99, min,max; specify numpy percentile method, use full precision. Report count of ties at thresholds. Include a,b,D and V stratification. No private source/claim text in public output. Small cells may be suppressed for redistribution/privacy per permission; record suppression, do not change computations.

For each cluster compute Z=max nonS score, Smin, Smax, Smean, margins S_i-Z for both supported items, and count S_i>Z. Distinguish within-cluster discrimination from global calibration ranking; a large local margin does not guarantee release under a global threshold. Report proportion with any positive local margin, both positive, none, and empirical distributions. For each population calculate all-item AP/AUROC for S vs nonS, explicit positive class S, fixed ties, and S-vs-C, S-vs-X contrasts (diagnostic). These are score ranking metrics, not verdict H1. Compare MRV score reduction `simple-q`, `simple-s`, `s-q` on S vs nonS, with separate analysis of top nonS maxima. Count how often score penalties change the ranking of decisive nonS maxima. Inspect nonS items that receive very high score (>0.8, >=0.9, exact thresholds) using only cache attributes. Record condition, verdict, support/opposition values, D, number of sources/windows and polarity aggregated; never infer the semantic reason from numbers alone. If text review is needed, use permission-controlled local inspection, no new human labels, no public text. Distinguish false-support scoring vs conflicting supplied evidence vs dataset construction. Verify whether highest-max cluster is shared across calibration folds (private IDs only; publish occurrence count/hash). Track ties and multiplicity, identify whether one extreme cluster affects two folds, but do not delete it. Verify whether MRV and simple accept identical item IDs, not merely equal aggregate counts: report symmetric difference size, supported/nonS overlap, Jaccard if union nonempty, exact tie cases. For N8 report's 'identical policies' claim, distinguish identical observed decisions from identical formulas or equal pooled metrics.

Required `n9_score_distribution.csv`, `n9_cluster_margin_summary.csv`, `n9_tail_attribution.csv`, `n9_policy_overlap.csv`, `n9_score_formula_checks.csv`. Keep detailed item/cluster traces private.

## 9. N9.06 — Certification bottleneck decomposition

For each frozen policy q/simple/s and both exact N8 fold designs, calculate on calibration only, separately:

1. lambda=0 (strict positive-score reference, not certified).
2. lambda_crc with finite correction (#Z>t + 1)/(n+1)<=alpha.
3. lambda_cert using exact binomial CDF and delta_fold=.05/3.
4. lambda_final=max(lambda_crc,lambda_cert).
5. lambda=1 reject-all control.

For each threshold evaluate held-out fold using strict >, no gold used to select release. Compute all denominators and metrics defined in section 5. Report exact k, binomial CDF, feasibility, CRC and final exceedances, threshold below one, observed U, gap lambda_final-lambda_crc and utility loss U_crc-U_final (nonnegative by nesting), risk change L_crc-L_final, coverage change and accepted-set unsupported fraction. CRC-only expected risk bound under applicable exchangeability is not the high-probability order-statistic bound; retrospective A81 cannot support unconditional inference. For s as an added exploratory policy, original 0.10 family applies to q/simple within design only; its comparable nominal delta is not simultaneous control for three policies, two designs or sensitivity sweep. No family guarantee for post-hoc score selection. At k=0 and sufficient n, final=max calibration Z. If no feasible k use lambda=1; zero support denominator undefined not zero. No floating rounding before comparison.

Expected feasibility (verify independently with scipy.stats.binom.cdf and direct stable binomial sum): alpha=.10, delta=.05/3, minimum n for k=0 is 39, k=1 58, k=2 75, k=3 91. At n=54 CDF0=.0033813919, CDF1=.0236697434 >.0166667; n=40 CDF0=.0147808829; n=41 CDF0=.0133027946. These are mathematical values, not experiment outcomes. With only 61 development-disjoint clusters, three-fold calibration cannot attain 58 per fold. Larger calibration sets need additional independent clusters or a different preapproved design, not oversampling or treating variants as independent. Use exact budget and document if feasible rank changes at ties.

`n9_threshold_decomposition.csv` rows: design, fold, policy, threshold_mode, n_cal_eligible,n_test_eligible,k,alpha,delta,lambda_crc,lambda_cert,lambda_used,cal_exceedances,n_S_total,n_S_accepted,n_nonS_total,n_nonS_accepted,n_total,n_accepted,U,risk,coverage,item_FA,unsupported_fraction,scope,assumption_status. Pooled rows weight cluster U/risk by valid denominators, item counts by counts; no unweighted fold average on unequal B61. Include fixed split as reference if already verified, not a new primary result. Report decomposition without causal attribution claims about unseen population.

## 10. N9.07 — Small sensitivity grid and extreme-cluster influence

Lock finite cells before computing N9 results; no selection or redefinition of the original budget. Mandatory grid only: alpha in {.05,.10,.15,.20}, per-policy delta_star in {.025,.05,.10}, with delta_fold=delta_star/3. In each design and frozen q/simple/s evaluate 12 combinations (3 policies × 2 designs × 3 folds × 12 = 216 fold-policy cells; pooled 72). The original .10/.05 cell is reference. All other cells are exploratory tradeoff descriptors, not alternatives to claim the original H2. They carry their own nominal per-design budgets for TWO original policies only; do not claim simultaneous coverage across grid or added variants. Report infeasible cells even when no acceptance. No best-cell headline, no data-dependent pruning. Compute exact feasibility for n=10,20,29,36,39,40,41,46,54,58,61,75,81,91,100; these are arithmetic planning counts, not fabricated extra data. Any sample-size experiment that subsamples existing clusters is dependent and may not create a fresh population; keep out of this mandatory phase.

Influence: for each fixed fold and q/simple, privately compute top three calibration Z values, number tied at max, gap to second distinct and second rank. For each calibration cluster, remove exactly that cluster, recalculate threshold using reduced n and original alpha/delta_fold, evaluate same held-out clusters. Report aggregate range, median, max absolute threshold/utility changes, fraction of removals changing threshold, and number infeasible. Show removal of max cluster separately as *counterfactual sensitivity*, never an improved certified result. At n=40 reduction to39 remains k0 feasible; at 39 to38 would not. If ties, removing one may not affect max. No test sample deletion, no outlier removal policy, no seed shopping. Do not claim influence proves causal semantic failure.

Risk–utility envelope diagnostic: evaluate a prespecified threshold grid including 0, .05, .10, ...,1 and exact observed-score breakpoints (if using exact breakpoints, mark TEST label-based curve strictly retrospective). Report risk, U, coverage and accepted-set unsupported fraction per threshold. Equal-risk comparisons using test labels are descriptive upper-envelope/oracle, never valid operating points. Keep actual calibration-derived threshold markers. For visual clarity, annotate original .10 budget, no curve with pseudo-certification. Do not optimize any threshold on TEST.

Outputs: `n9_feasibility_grid.csv`, `n9_sensitivity_fold.csv`, `n9_sensitivity_pooled.csv`, `n9_extreme_influence.csv`, `n9_risk_utility_curve.csv`. No extra GPU or full bootstrap grid required. If uncertainty requested for descriptive contrasts, use paired cluster-level diagnostic resampling, 2,000 pilot only for performance then 10,000 if required by lock, same shared fold draws and labels, not formal max-statistic CIs. Do not turn sensitivity into p-value search.

## 11. N9.08 — Resolve H1 X2 scope without expanding the research task

The pinned proposal assigns X2 a role in H1 and D prevalence; N7 H1 canonical excludes X2. Extract the relevant sections and source definitions. Canonical H1 remains historical. Before computing the extension, register the exact population: original TEST only; S,C,canonical X and optionally X2 mapped to X under explicitly approved definition; I0 and DUP excluded. Count X2 by cluster and polarity from cache; do not assume equal representation, and report missing X2 as design absence not missing scores. Compare canonical MRV/DeBERTa and an X2-extended binary macro-F1 as labelled sensitivity, not silently replace the original primary estimate. Report X2-only recall and D distribution (no F1 for single-label subset unless fixed labels and interpretation explicitly defined). If scope remains ambiguous, output BLOCKED_SCOPE. All resampling question-cluster paired; use fixed label list, actual denominators, no tuning, preserve two X orders, document item weighting vs cluster weighting and report separate estimates if approved. No invented labels.

Paired rejection: proposal states S released and X rejected, not score ranking or X verdict!=S alone. Use each N8 policy's frozen fold threshold, match cluster/polarity and both X orders, strict > for S and <= for X; denominator all valid S-X pairs, report both unconditional success and conditional on S released with denominator, undefined if none. For fixed split use applicable frozen threshold and mark historical diagnostic. Do not use a threshold chosen from TEST or claim a score-only comparator has verdict F1. Preserve legacy score-drop statistic as distinct. Since new H1 extension is after outcome access and original scope ambiguous, no new primary-family p by default. No automatic Holm completion. `n9_h1_scope_and_pairs.csv` and `docs/N9_INFERENCE_LIMITATIONS.md`.

## 12. N9.09–10 — Conditional methodological refinement, not indiscriminate experiments

After N9.01–08, STOP and review evidence. This is the mandatory decision point, not permission to fit ten alternatives. Use the following decision matrix, whose categories may coexist:

| Finding | Next action |
|---|---|
| CRC-only utility meaningfully higher than final, score ordering adequate | Certification/sample-size bottleneck; mathematical study N11 and fresh calibration plan. Do not relax alpha/delta to win. |
| q and simple release same items at final threshold, but MRV improves at other matched-risk regions | Quantify boundary-specific advantage; retain original negative H2; consider independent population only if justified. |
| q/s/ simple poor S vs nonS separation, high nonS scores driven by low opposition/high support | Scorer/evidence interpretation bottleneck; design exactly one targeted candidate or inference intervention. |
| s and q identical at high thresholds (predicted by section 7.2) | Do not authorize ungating alone as a rescue; it may still matter for other endpoints, only if scope-aligned. |
| No defensible route to utility at fixed risk | Stop, report limitation; no extra broad experiments to conceal negative result. |

An optional *single* parameter-free candidate for discussion, not preapproved or required: margin-discounted continuous conflict profile `r = s * max(a-b, 0)`. It retains boundedness and is monotone nonincreasing as b and D increase for fixed a, all else fixed. It penalizes weak net support, but may also reduce S scores and could fail when incorrect nonS has high a/low b; it is not known to improve rank separation. Confirm its theoretical reason using the observed error mode, not its TEST performance. If a different targeted candidate is warranted (e.g. source-consistency signal with an independently defensible definition), register it INSTEAD, not in addition. Do not assume independent windows from overlapping chunks, do not use number of documents as a gold proxy, do not use gold labels for inference. New score must be deterministic, in [0,1], answer/evidence-relative, strict release, no additional tuning on B61/A81. A formula with negative factor or post-hoc threshold is invalid. Keep four-state verdict diagnostic separate. Note that ungating can permit release of a non-S predicted verdict at low thresholds; explicitly choose and approve whether gate retained, with interpretation. For candidate `r` if keeping original veto, define `r_gate=r*1[V=S]` as chosen policy (choose one in lock; no test comparison to select). Do not silently switch semantics.

Register candidate code, formula, exact evaluation design, selection lineage, rationale, applicable proof assumptions, anticipated failure, test plan, hash, baseline and stopping rule in `docs/N9_REFINEMENT_AMENDMENT.md`. Only one optional candidate replay on known A81/B61 after review; label all as EXPLORATORY_POST_OUTCOME. Use same folds, same original alpha/delta, exact same release calibration procedure. Comparators q and simple retained; if discussing simultaneous three-policy theoretical confidence allocate a new budget prospectively for a future independent study; never relabel this adaptive replay as certified comparative success. Report all candidate outcomes, positive or negative; don't select it on existing test. A later independent evaluation requires a separately registered suitable annotated benchmark with comparable conflict/evidence targets, provenance checks, licence, genuine fresh holdout, separate selection/cal/test roles, and sample-size feasibility. If no suitable benchmark exists, BLOCKED not invented synthetic labels; do not claim clinical safety or universal hallucination detection. No new human annotation or patient recruitment. No GPU use authorized here.

If score tail audit points to missing evidence windows rather than scoring formula, prepare a narrowly scoped GPU proposal for one intervention (e.g. BM25 top16 vs one predeclared larger cap with same scorer, budgets and same DEV-only method lock). Do not run it until review and available evidence/text/model versions are verified. Do not run a 8/16/24/32/full sweep just to choose a winning test configuration. The earlier broad N9 E10 window sweep is deferred. Reuse cached window primitives when the intervention can actually be evaluated on them; the top16 cache cannot reconstruct never-scored windows. No training, no extra model unless indispensable to the specific failure.

## 13. Computational optimization and accelerator strategy

Mandatory N9 CPU only. Compute sufficient cluster summaries once, then use sorted score arrays and searchsorted/bisect_right for strict exceedances. Cache feasible k by (n,alpha,delta); precompute threshold ranks and aggregate counts. Use vectorized NumPy comparisons in manageable chunks, deterministic SeedSequence streams if diagnostic resampling; avoid nested pandas loops. Use a slow independent reference on synthetic and small real subsets to check exact counts and close float64 equivalence. Benchmark reference vs optimized implementation with timing and memory (do not claim measured speedup until run). 216 fold-policy grid cells is small; GPU overhead unnecessary. Set threads deliberately, avoid parallel oversubscription, preserve deterministic output order. No CUDA/PyTorch/transformers dependency for mandatory work. Measure CPU run time; nominal shared project remaining GPU budget 35.577 h based on recorded Phase1 4.423/40, not current Kaggle entitlement. No estimate is a promised execution time.

## 14. Implementation contract and run commands

Suggested additions: `scripts/09_root_cause_and_refinement.py`, `utils/risk_diagnostics.py`, `utils/policy_refinement.py` (optional), `tests/test_n9_metric_regression.py`, `tests/test_n9_tail.py`, `tests/test_n9_certification.py`, `tests/test_n9_scope.py`, `tests/test_n9_workflow.py`. Reuse verified N7/N8 functions only after regression review; fix crossfit metric names without overwriting results. Main must implement --selftest, --dry_run, --audit_only, --closure, --diagnostics, --figures, --full, --no_push, --no_telegram, --config, --run_id, --resume. Optional --candidate requires explicit amendment lock and separate run ID. --full stops after mandatory N9.08/decision report, not automatic candidate. Reject --full with protocol draft, missing inputs, mandatory critical gates not evidenced or permission unresolved. --dry_run/selftest synthetic allowed before lock; don't falsely PASS empirical gates. No write to parent, no broad commits, sanitize errors and notifications, explicit allowlist and immutable run files. Log actual exit codes.

Initial config (proposed, lock after approval):

```json
{
  "stage":"N9", "protocol_status":"DRAFT_PENDING_APPROVAL",
  "source_commit":"2e4e8ecd32d33333fb8a0577b509a2ab4e760519",
  "destination_repo":"yeatasim-cse9/Medrisk-Varify-2",
  "n8_run_id":"n8-20261209-091500-v1", "seed":20261207,
  "device":"cpu", "gpu_budget_hours":0, "new_model_inference":false,
  "designs":["A81_RETROSPECTIVE","B61_DEV_DISJOINT_AMENDED"],
  "alpha_primary":0.10, "delta_star_primary":0.05, "folds":3,
  "alphas_diagnostic":[0.05,0.10,0.15,0.20],
  "delta_stars_diagnostic":[0.025,0.05,0.10],
  "policies":["mrv","simple_a_1mb","continuous_s"],
  "allow_test_tuning":false, "allow_candidate":false,
  "h2_formal_p":null, "allow_holm_final":false,
  "allow_parent_writes":false, "allow_public_item_cache_upload":false
}
```

Kaggle notebook `medrisk-verify-2-n9-root-cause`, private, Internet ON, accelerator None, V2 four secrets only. Clone V2 fresh or verify clean existing checkout, pin full execution SHA. Commands below are intended CLI, not yet existing verified scripts:

```bash
cd /kaggle/working/Medrisk-Varify-2
python -m compileall scripts utils tests
python -m pytest tests -q
python scripts/09_root_cause_and_refinement.py --selftest --no_push --no_telegram
python scripts/09_root_cause_and_refinement.py --dry_run --config configs/n9_config.json --no_push --no_telegram
# AFTER lock and permission/preflight approval:
python scripts/09_root_cause_and_refinement.py --audit_only --config configs/n9_config.json --no_push
python scripts/09_root_cause_and_refinement.py --closure --config configs/n9_config.json --no_push
python scripts/09_root_cause_and_refinement.py --diagnostics --config configs/n9_config.json --no_push
# Final integrated version: use one full execution path, not duplicate phases.
python scripts/09_root_cause_and_refinement.py --full --config configs/n9_config.json
```

Use actual run ID consistently, private cache location, capture clean worktree before/after, avoid duplicate executions. Ensure a synthetic end-to-end --full smoke test exercises figures, gate writer, push-list construction and checkpoint update with fake/no-write backend before Kaggle integrated run. Don't rely on one stale Kaggle Logs tab. Verify post-run remote bytes/hash for each output, no public private traces. Telegram messages at start, closure, diagnostic completion, blocker and final with sanitized status; user confirmation separate from HTTP status.

## 15. Required test matrix (minimum 35 checks, not a claim of existing tests)

| ID | Test |
|---|---|
| T9-01 | wrong repo rejected, no parent write path |
| T9-02 | missing V2 secret fails, no fallback |
| T9-03 | input SHA mismatch stops |
| T9-04 | incomplete item joins stop |
| T9-05 | missing score/invalid domain rejected |
| T9-06 | exact canonical counts and diagnostic exclusion |
| T9-07 | deterministic fold hashes match N8 |
| T9-08 | B61 excludes DEV, within-fold role disjoint |
| T9-09 | coverage differs from U when expected |
| T9-10 | fold and pooled coverage use all items |
| T9-11 | unequal folds weighted correctly |
| T9-12 | zero accepted unsupported fraction undefined |
| T9-13 | zero support/eligible denominator undefined |
| T9-14 | strict > ties rejected |
| T9-15 | CRC and final exceedances separately named |
| T9-16 | k0 final calibration exceedances zero |
| T9-17 | exact n=39,58,75,91 feasibility |
| T9-18 | n=54 k1 not feasible at delta/3 |
| T9-19 | q<=s<=simple with frozen domains |
| T9-20 | V!=S implies s<=.4 (boundary cases) |
| T9-21 | q/s identical acceptance above .4 |
| T9-22 | same max-cal threshold q/s when max q>.4 |
| T9-23 | D=0 for one unique source; no-k inactive |
| T9-24 | no score filling on missing items |
| T9-25 | tied max removal preserves max if tie remains |
| T9-26 | influence recalculates reduced n and k |
| T9-27 | sensitivity grid exact expected cells and labels |
| T9-28 | paired item overlap distinct from equal counts |
| T9-29 | X2 extension excludes I0/DUP, scope locked |
| T9-30 | paired release/rejection both orders, denominators |
| T9-31 | candidate blocked unless separate lock |
| T9-32 | formal H2 p NA, no invalid Holm |
| T9-33 | NOT_RUN hard gate prevents full scientific PASS |
| T9-34 | checkpoint insert/update/readback, no duplicate row |
| T9-35 | synthetic integrated execution including figures/push allowlist |

Add tests for candidate range/monotonicity if approved, deterministic rerun hashes (exclude timestamps/runtime fields), independent calculation of binomial CDF, public artifact scanning and failed push semantics. Record test command, exact counts, skips and reasons, commit. Tests requiring actual input should run after acquisition or be explicitly replaced by equivalent audit checks; never claim skipped tests passed. Preserve original N7/N8 tests. A negative effect is not a failed unit test.

## 16. Deliverables, evidence gates, manuscript integration

Mandatory run outputs: `manifests/n9/<run_id>/n9_input_manifest.json`, `n9_environment_manifest.json`, `n9_protocol_lock.json`, `n9_gate_closure.json`, `n9_quality_gates.json`, `n9_summary.json`, `n9_artifact_manifest.json`; corrected N8 coverage fold/pooled CSVs, threshold-count addendum, dated `docs/N8_ERRATA.md`; all CSVs from sections 8–11; `n9_unit_tests.csv`, `n9_evidence_ledger.csv`, `n9_decision.json`. Optional candidate outputs in separate namespace only. Raw private traces never published. Public figures (vector PDF; PNG optional) limited to 4 useful figures: (1) S/nonS tail distribution by q/simple/s, (2) CRC vs final risk/utility with true coverage denominators, (3) exact feasibility vs n and fixed-budget sensitivity, (4) maximum-cluster influence/score separation. Label all curves and candidate analyses retrospective/diagnostic where appropriate. No placeholders presented as measurements. Verify every plotted point from ledger; no misleading confidence bands. Cite exact original source SHA, N8 artifact commit, output path/hash, code version and metric definition for every claim. Update `docs/N9_FINAL_REPORT.md`, `EXPERIMENT_REGISTRY.md`, `PROTOCOL_AMENDMENTS.md`, `CHECKPOINT.md`, `CHANGELOG.md` only in V2. N8 historical files immutable; addenda explicit.

Quality-gate acceptance (each evidence path/hash and status): G01 credentials/parent protection; G02 licence scope; G03 protocol lock; G04 input fingerprints; G05 joins/canonical counts; G06 fold identities; G07 N8 coverage fix; G08 calibration count correction; G09 N8 gate reconciliation; G10 no formal p mislabel; G11 formula verification; G12 high-threshold equivalence proof/check; G13 correct score/population denominators; G14 paired decision overlap; G15 calibration-only thresholds; G16 correct exact delta/k; G17 strict ties and reject-all; G18 sensitivity no selection; G19 influence not deletion; G20 H1 scope resolved or blocked; G21 candidate separation and approval; G22 tests with skip evidence; G23 deterministic benchmark agreement; G24 figures/ledger reconciliation; G25 aggregate-only public artifacts; G26 CPU actual usage; G27 remote hash readback; G28 checkpoint and Telegram status; G29 explicit decision and limitations. Critical G01–08,G10–12,G15–17,G21–27 must have actual pass evidence for mandatory scientific completion; G21 PASS means optional work correctly blocked or approved and separated, not candidate run success. G09 critical unresolved underlying prerequisites block execution. No status auto-fill from exit 0. Define valid NOT_APPLICABLE and BLOCKED reasons; no blanket success. Publish counts for all statuses.

Paper integration: N7 audit → reproducibility subsection; N8 crossfit → main risk–utility results with corrected coverage; N9 decomposition → mechanism-of-failure subsection, not a separate unrelated problem. N11 theory → conditional risk bound and nonregular inference limitations; later independent validation only if the candidate and data warrant it. An evidence-relative verifier is not a factual truth oracle. Draft Results & Discussion now if labelled interim; do not finalize title's performance claims or final manuscript before N9 decision. No guarantee of superiority, clinical utility, Q1 acceptance, or top percentile.

## 17. Completion-report template (copy and fill with real values)

```
N9 COMPLETION REPORT
Run ID / date / notebook version / CPU runtime / GPU hours:
Parent SHA / V2 execution SHA / protocol and config hashes:
N8 coverage erratum path and corrected A81/B61 values:
Calibration exceedance labels and final exceedance check:
N8 gate closure original counts / newly evidenced / unresolved / blockers:
Licensing authority / no public private-cache upload:
Inputs verified / row counts / cross-cache join and formula checks:
Exact fold hashes / DEV exclusion / test-once-cal-twice:
q<=s<=simple check / non-S verdict bound / q-s high-threshold equivalence:
Private replay matches N8 counts and U/risk:
Score separation (S/nonS quantiles, AP/AUROC, local margins):
High nonS tail attribution / top-max influence / tie counts:
MRV vs simple item decision symmetric difference by fold:
CRC-only U/risk/coverage vs certified U/risk/coverage (all policies):
Delta/alpha feasibility and sensitivity (all cells, no chosen winner):
Accepted-set unsupported fractions, denominator policy:
H1 X2 scope outcome / paired-release rejection definition and results:
H2 formal p NA / Holm pending / H3a nominal status:
Test total / pass / fail / skip reasons / independent reference check:
Figures / evidence ledger / quality-gate counts / artifact hashes:
Candidate decision: NOT_RUN / separate locked exploratory replay (if approved):
If candidate proposed: mechanism, formula, theoretical limitations, fresh data plan:
Final root-cause attribution: score separation / calibration / both / unresolved:
Next action: STOP_AND_REPORT / DESIGN_REFINEMENT / TARGETED_INFERENCE_REQUIRED:
Checkpoint remote commit / Telegram delivery / parent repo unchanged:
Remaining scientific limitations and failures:
```

Return `n9_summary.json`, `n9_decision.json`, gate reconciliation, threshold decomposition, score tail and policy-overlap CSVs, and the corrected coverage outputs for independent review. No secret values, raw medical text, or private claim-level score data. Do not start N10 automatically.

## 18. Source and reviewer limitations

This guide is based on the uploaded N8 final report, remote V2 checkpoint, N8 pooled/fold/bootstrap/H3a/gate artifacts, inspected `utils/crossfit.py`, `utils/multiplicity.py` and pinned Phase 1 proposal/profile implementation. No N9 experiment has been run and no binary caches were independently evaluated by the reviewer. The coverage and calibration-count defects are established from source and counts; the q/s equivalence is a mathematical consequence of frozen definitions that still requires cache verification. The proposed sensitivity grid, software files and test matrix, conditional candidate and gate policy are new planning decisions, not observations or prior approvals. Confirm protocol with supervisor before actual run. No repository writes were made by the reviewer.
