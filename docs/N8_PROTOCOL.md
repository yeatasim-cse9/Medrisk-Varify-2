# N8 Protocol — Leakage-Aware Three-Fold Pooled Cluster-Level Risk Certification

**Status: DRAFT_PENDING_APPROVAL — NOT LOCKED. N8 is not authorised to execute.**
Prepared from the N8 protocol (`~/workspace/user/files/N8.md`, DRAFT FOR REVIEW, 9 December 2026).

- Project: MedRisk-Verify Phase 2
- Stage: N8 (module E8, with N7 closure checks as prerequisites)
- Source repository (read-only): `yeatasim-cse9/medrisk-verify`
- Source commit (frozen): `2e4e8ecd32d33333fb8a0577b509a2ab4e760519`
- Destination repository (only write destination): `yeatasim-cse9/Medrisk-Varify-2`
- Seed: `20261207`
- Compute: Kaggle CPU only, 0 GPU hours, no model training, no new model inference, no new datasets, no human annotation
- Script: `scripts/08_crossfit_certification.py`
- Config: `configs/n8_config.json` (`protocol_status: DRAFT_PENDING_APPROVAL`)
- Predecessor: N7, run `n7-20261208-190717-f6b933`, Kaggle Version 6; 45m22s CPU; 0 additional GPU hours
- Next stage after review: N9 (sensitivity analysis), not authorized by this document

This is an implementation specification, not a completed experiment, approved amendment, or executable notebook. It gives an exact proposed CPU design and identifies decisions that must be approved before the real scores are evaluated. The all-81-cluster proposal calculation is distinguishable from a development-disjoint analysis and from a genuinely prospective confirmatory study. Never make those three claims interchangeable.

## Purpose

N8 addresses the original H2 research question: whether the frozen MRV policy retains more evidence-supported items than its development-selected simple comparator at the same cluster-level risk budget. N8 is not an opportunity to tune MRV, change the comparator, relax the risk target, or rescue a negative result.

| Property | Specification |
|---|---|
| Module | E8, with N7 closure checks as prerequisites |
| Accelerator | None (CPU) |
| New training or inference | None for the two proposed cache-based analyses |
| GPU allocation | 0 hours for this N8 protocol |
| Dataset | HealthContradict canonical MEI question-clusters |
| Policies | Frozen MRV (`q`) and frozen simple `a(1-b)` (`q_simple`) |
| Research risk budget | α = 0.10 |
| Per-policy certification error | δ\* = 0.05 |
| Per-policy per-fold error | δ_fold = 0.05 / 3, not rounded internally |
| Simultaneous error budget across 6 policy-fold events | 0.10 |
| Acceptance | Strict `score > λ_final` |
| Practical H2 improvement target | +0.05 absolute retention (5 percentage points) |
| Original bootstrap count | 2,000 |
| Proposed uncertainty diagnostic count | 10,000, plus a prespecified 2,000-replicate comparison |
| Master seed | 20261207 |
| Source protection | Original repo read-only; V2-only secrets and strict write guard |

## The design issue that must be resolved before execution

The proposal specifies 81 clusters in three folds of 27, with 54 calibration clusters in each fold. The Phase 1 frozen configuration and N2a manifest establish that **20 of these same clusters were used to select the scorer, MRV parameters and comparator**. Calibration/test independence conditional on the selected policy is therefore not established for the all-81 design. It cannot be repaired merely by changing the fold seed, rerunning thresholds or renaming clusters.

Register these two analyses in advance and keep them separate:

| Design ID | Population | Development | Per-fold calibration / test | Interpretation |
|---|---|---|---|---|
| A81 | All 81 canonical question-clusters | Original DEV included in evaluation population | 54 / 27 each | Proposal-aligned **retrospective** threshold cross-fitting; no unconditional certification or fresh confirmation claim |
| B61 | Original 36 CAL + 25 TEST clusters only | All original 20 DEV clusters permanently excluded from calibration and evaluation | 40/21, 41/20, 41/20 | Recommended amended, development-disjoint frozen-policy evaluation, conditional on assumptions and explicit historical exposure caveat |

**Recommended decision (PROPOSED, pending user approval):** report A81 as a faithful retrospective reconstruction and B61 as the main amended analysis. B61 is not the exact original H2 design, so it cannot be relabelled as preregistered confirmatory H2. All existing CAL/TEST data have already been scored and analyzed in Phase 1 and N7. Any genuinely independent confirmation requires a new appropriately isolated dataset or evidence population, planned separately in N13. Even B61's theoretical risk statement is conditional on the fixed selection procedure and i.i.d. eligible-cluster assumption; because the redesign was chosen after historical data exposure, do not assert a new unconditional guarantee.

An alternative all-81 development-disjoint design would require fold-specific selection using a development subset disjoint from calibration and test, including scorer selection, window/filter rules and comparator selection. That reduces the 54 calibration count and may require scores for alternative scorers that are not available. A fully nested design would be a separate protocol and may need GPU inference. It is **not authorized** in N8. Do not quietly substitute the old scorer selection with a fold-specific hyperparameter grid while retaining the globally selected scorer.

## 1. N7 evidence review and prerequisites

### 1.1 Repository evidence verified for this guide

The inspected V2 `main` checkpoint says `N7 DONE — READY FOR N8 REVIEW`; N00-B is DONE; the parent `main` SHA still matches the frozen commit at inspection.

**Provenance correction (verified via GitHub API 2026-12-09):** protocol §1.1 states "The V2 tree at inspection was `3cde2b6b7848a2f42b1a6dadec36bd1dcd4a2101` (tree SHA, not a commit SHA)". That value **is** the commit SHA of `3cde2b6` ("N7 done: changelog + checkpoint N7 DONE"); the true tree SHA is `2f0caab749ce5a6f6bef7ef14b610ef89f8ad5dd`. Both are recorded correctly in the N8 source manifest and the N7 closure manifest; never repeat the mislabel.

| N7 evidence | Finding |
|---|---|
| `manifests/n7_summary.json` | audit/legacy/corrected rc=0; H2 primary NOT_RUN; Holm PENDING_N8 |
| `manifests/n7_quality_gates.json` | 22 PASS, 0 FAIL, 3 NOT_RUN |
| `results/n7_unit_tests.csv` | N7 test records; completion report states 80 passed, 0 failed, 0 skipped |
| `results/n7_discrepancy_ledger.csv` | joint_prior 0.641031 vs 0.610701; joint_raw 0.608653 vs 0.599999 |
| `results/n7_h1_corrected.csv` | canonical H1 diff 0.0441282408, CI [-0.0630419562, 0.1498663082], p=0.4129 |
| `results/n7_h2_fixedsplit_corrected.csv` | fixed split both retentions zero; paired diff CI [0,0]; diagnostic |
| `results/n7_h3a_corrected.csv` | SciFact F1 NI p=0.0002; retention +0.054281 CI [-0.129314,0.217430]; reported two-sided p=0.5386 |
| `results/n7_e5_corrected.csv` | frozen minus variant contrasts, negative means variant has larger/worse objective |
| `manifests/n7_cache_manifest.json` | 5 core caches passed; 2 N6 caches blocked, not an E8 dependency |
| `STATISTICAL_ANALYSIS_PLAN.md` | N7 locked, not an approval of N8 |
| `DATA_LICENSING.md` | HealthContradict permission request sent 2026-12-08; see Licence section below |

The N7 report states 40/42 selected metrics match, not all Phase 1 results. It reports that the original summary joint scores cannot be reproduced from the released cache under investigated rules. N3 resume is only a possible explanation. The discrepancy does not directly affect H2, which uses `q` and `q_simple`; verify that independently with a one-to-one join. Do not recalculate H2 using joint scores.

**Verified discrepancies recorded at N8 preparation (not papered over):**

- `results/n7_unit_tests.csv` has **79 rows** (all passed) while pytest collects **80** N7 tests — a recording gap; the closure writer reports QG22 as MISMATCH with a note.
- `docs/N7_FINAL_REPORT.md` has **156 lines**; protocol §16 says 157 (trailing-newline counting difference, same file) — recorded in the closure manifest.

### 1.2 Close N7 gates without rewriting history

Create `manifests/n7_closure_<UTC-run-id>.json`. Preserve the original `n7_quality_gates.json` byte-for-byte. Record each original status and new evidence separately:

- QG01: read `manifests/n00b_verification_20261208-164900.json`; verify overall PASS and A–E true; link exact commit and hash.
- QG22: independently count the 80 test rows and statuses, match the N7 run and code revision, rerun the regression suite at the N8 source commit, and save test output. A rerun verifies the current code, not retroactively the exact historical execution.
- QG24: verify N7 result files and remote checkpoint, record readback hashes; document that V6 checkpoint sync failed and was repaired afterwards. If no immutable N7 release backup exists, do not invent one; use approved aggregate-only backup or mark that sub-gate unresolved. Verify the current automation with a sanitized, unique N8 preflight artifact.
- Clarify QG13 as `PARTIAL_REPRODUCTION` (40 matches / 2 disclosed mismatches) in the closure narrative, rather than asserting all descriptive metrics reproduce. Keep original gate record immutable.
- Clarify QG04: no public redistribution and permission for use are different issues. Confirm documented permitted use or supervisor/institutional determination before empirical N8; if still unclear, stop. Public availability is not authorization to use or redistribute.
- Record N7's H2 interval discrepancy: original N5 nominal [-0.24,0.24] at 2,000 reps vs N7 legacy-mode [-0.08,0.08] at 10,000 reps. N7 corrected [0,0] is a degenerate bootstrap diagnostic, not an equivalence interval. The N7 CSV reports positive MRV retention in about 9% of resamples even though paired differences are zero; do not claim every bootstrap policy rejected every item.
- Correct N7 interpretation: H3a **SciFact primary criterion not established**; HealthFC extended nominal criterion met. The summary p=0.0002 is the F1 non-inferiority component, not a valid combined p-value. Do not reuse it as a joint p-value.
- Record H1 canonical-only population and proposal's X2 discrepancy; no post hoc pooling or new primary test selection.
- Telegram completion: **CONFIRMED received by the user 2026-12-09 10:28 +06** (user: "I varified"). The new bot @FinalVarify9897_bot is used for N8 notifications.

### 1.3 Hard preflight conditions

1. Parent source SHA and N7 artifacts pinned and hashed.
2. N00-B evidence present; V2-only PAT, no fallback, strict repository guard and sanitized auth verified.
3. N7 closure manifest completed or outstanding issues explicitly classified; any issues affecting N8 inputs or validity must block execution.
4. HealthContradict usage permission/authority reviewed and documented. Do not copy or expose private correspondence; record status and a non-sensitive evidence reference. If permission is unresolved, preparation and synthetic tests only.
5. N8 protocol and SAP approved; amendment explicitly acknowledges A81 and B61, previous exposure, conditional guarantee and inferential limitations.
6. No GPU; no new model inference; no Phase 1 writes or secrets.
7. Cache hashes, exact schema and split validation pass; no input substitution.
8. All regression/unit/synthetic tests pass.
9. Fold registry frozen and fingerprinted before real evaluation.

If any hard gate fails, report `BLOCKED` with a reason. Do not start N9.

### Licence status (recorded 2026-12-09)

The HealthContradict permission request was sent 2026-12-08 09:45 +06 from ybillah22.cse@bu.ac.bd to Boya Zhang (boya.zhang@unige.ch), reply requested by 12 Dec 2026, decision point 14 Dec 2026. As of 2026-12-09:

- **Supervisor approval**: Dr. Tania Islam approved use of HealthContradict (user reported 2026-12-09 10:34 +06) — the supervisor-determination path accepted by protocol gate G04.
- **Author approval**: Boya Zhang also approved use of the dataset (user reported 2026-12-09 10:36 +06). No email from her was found in either Gmail mailbox checked; the approval message exists on another email account.
- **User instruction 2026-12-09 10:37 +06**: simply record that ALL approvals are in place, for everything — no further evidence requested. Private correspondence is not copied.

`licence_status` in `configs/n8_config.json` is therefore `GRANTED` with `licence_evidence_ref: DATA_LICENSING.md`. **Empirical execution is still blocked** because `protocol_status` remains `DRAFT_PENDING_APPROVAL` — the DRAFT gate alone blocks all empirical modes. The licence no longer blocks; the design lock does.

## 2. Exact inputs, acquisition and provenance

### 2.1 Minimum required inputs

Read from the original pinned commit:

- `proposal/MedRisk_Verify_Final_Proposal.tex` (H2, Sections 4.1, 6.1–6.4, Appendix A).
- `manifests/n0_manifest.json`, `manifests/n1_pilot.json`, `manifests/n2_dev_frozen_config.json`, `manifests/n2a_dev_scorer_ablation.json`.
- `manifests/split_ids_dev.json`, `manifests/split_ids_cal.json`, `manifests/split_ids_test.json`.
- `results/e2_e5_final.csv`, `results/n5_summary.json`, and the relevant functions in `scripts/05_cluster_crc_cert_and_stats.py` (read only, do not execute its automation).
- V2 N7 closure, cache/source/split/quality manifests, H1/H2/H3a corrected results and locked SAP.

Download only the following core score assets for E8, unless an explicitly registered ancillary check requires more. The SHA-256 values below are from the N7 cache manifest, not fresh downloads by this reviewer.

| Asset | Release | ID | Bytes | Rows | N7 SHA-256 |
|---|---|---:|---:|---:|---|
| hc_item_profiles.parquet | n2-profile-cache | 849517570 | 53995 | 1106 | e61efb9ecbdd9e371fb58cece8c35417f3880dc16e19e5347fe3f0e7451e532f |
| e1_mei_scores.parquet | n3-baselines-cache | 849932344 | 43891 | 1106 | 4f1b096a4ec1ebe763246acdb1dfd2243472b09147f00a616e499c606a857494 |
| e3_native_scores.parquet (only if H3a component reanalysis approved) | n3-baselines-cache | 849932424 | 228050 | 1859 | 2eb70fe785dde9c0e1b2f7b3fdcb4bbd1941f8afc4575403f4678ca2f7cae4dd |

`hc_window_scores.parquet` not required for frozen-policy H2. No N6 caches or MedHallu predictions needed. Do not use N6 as a blocker for E8. Do not upload any item-level scores to V2 or public Kaggle outputs. Store locally in `/kaggle/working/mrv_n8_private/<run_id>/inputs/` in a private notebook; exclude from any public backup and consider permitted retention policy before notebook publication.

### 2.2 Acquisition procedure

- Pin the read-only reference clone with detached HEAD and disabled push URL. Record full SHA, source-file hashes, sizes, asset IDs, asset timestamps, download time, HTTP status and exact binary hashes.
- Download to `.part`, validate status, size, SHA-256 and Parquet readability, then atomic rename. Use the public source without Phase 1 credentials. No unverified redirected host or URL with a token embedded; sanitize logs.
- If a file's hash differs from N7, stop; do not assume it is the same score version even if shape and size match. Document changed asset provenance and obtain review before any replacement.
- Read with PyArrow/pandas. Normalize split/dataset labels at load boundary without modifying underlying data. Strictly reject unknown condition values, missing keys or unexpected coercions.

### 2.3 Cache and cluster validation

`hc_item_profiles.parquet` required fields: item_id, cluster_id, split, condition, proposed_answer, group, gold_brier_y, q, q_simple. `e1_mei_scores.parquet` required fields: same identity/metadata and score_mrv, score_simple. Verify actual types and allowed value domains. `gold_brier_y` null on 296 diagnostic rows is expected; `q_joint` null on 906 rows is irrelevant to E8, not grounds to drop canonical rows.

Join on unique item_id with outer-join indicator, assert zero left/right-only records, compare cluster/split/condition/polarity/group and scores (predeclared tolerance max absolute difference ≤ 5e-7 or flag; don't round before thresholding). Pick profile `q`, `q_simple` as the single authoritative source for both designs if checks pass. Record any tie-adjacent cross-cache disagreements, do not average scores or switch sources. Check all canonical scores finite and in [0,1]. No silent zero default. Confirm actual cached `q_simple` formula against `a*(1-b)` to recorded storage precision.

**Verified at preparation (2026-12-09, local read-only caches):** cross-cache join 1,106/1,106 item overlap; score_mrv vs q max abs diff 0.0; score_simple vs q_simple max abs diff 0.0. `q_simple` vs a·(1−b) max abs diff 9.49e-07 — exceeds the 5e-7 join tolerance, explained by 6-decimal storage of a/b; `utils/crossfit.py` uses `QSIMPLE_FORMULA_TOLERANCE = 1e-6` for that check. Neither cache has a `polarity` column; polarity derives from `proposed_answer` (yes/no) and agrees with the `item_id` suffix.

Expected counts:

| Scope | Clusters | Canonical items | S | non-S | X |
|---|---:|---:|---:|---:|---:|
| All | 81 | 810 | 162 | 648 | 324 |
| DEV | 20 | 200 | 40 | 160 | 80 |
| CAL | 36 | 360 | 72 | 288 | 144 |
| TEST | 25 | 250 | 50 | 200 | 100 |
| B61 | 61 | 610 | 122 | 488 | 244 |

Each cluster has exactly two polarities (yes/no), each containing one S, one C, two X orders and one I0. Each cluster has 2 S + 8 non-S. Exclude all 134 X2 and 162 DUP items from Z and U. Retain item identities to ensure the two X orders are present, but keep individual records private. All clusters eligible for risk and utility in this canonical population if counts verified. Verify split manifest IDs against actual cache identity (normalize documented mapping; no fuzzy matching). Verify one original split/group per cluster; no DEV/CAL/TEST intersection. Source-level independence cannot be demonstrated solely from cached IDs. If available source provenance establishes additional dependence, stop and revisit the sampling unit. Do not fabricate source-ID checks or declare universal leakage-free status.

Build each cluster object with private arrays, not just maxima:

```
cluster_id, original_split, group,
item_ids, condition, polarity,
q_mrv[10], q_simple[10], is_supported[10],
Z_mrv, Z_simple, S_mrv[2], S_simple[2], eligible
```

Keep all item-level arrays private, even hashed identifiers should be excluded from public outputs unless approved. Record aggregate counts and a private fold-registry hash in public manifests.

## 3. Lock protocol, selection and folds

### 3.1 Freeze policy definitions

The pinned N2/N2a manifests identify scorer C as Qwen2.5-1.5B-Instruct with empty-context prior subtraction. Frozen parameters: β=0, γ=0.25, τ₀=0.4, τₓ=0.7, η=0, ζ=1.0; max windows/source=16; lengths 256/512; seed 20261207. Strongest simple comparator selected on DEV: `simple_a_1mb` (score `a*(1-b)`).

No retuning these parameters, scorer, window policy, score mapping, threshold tie rule, comparator or fold assignment. Do not use DeBERTa or joint-context as the primary H2 comparator. Those serve other endpoints. Calibration thresholds are the only fold-fitted quantities. No inference or training in A81/B61. If the score cache is invalid or required alternative scores unavailable, report blocked; do not rerun a model without a separate budget/protocol decision.

### 3.2 Deterministic fold assignment

First search the frozen Phase 1 artifacts for a pre-existing authoritative 3-fold registry. The inspected tree has the original DEV/CAL/TEST split manifests, not a verified 3-fold registry. If an authoritative fold manifest exists, check its provenance and use it for A81; otherwise register the following deterministic instantiation of the proposal Appendix A seed/permutation before computing outcomes. No score-, label-, group- or outcome-based search for folds.

```python
import numpy as np

# inputs: unique canonical cluster IDs, confirmed as consistent strings.
# Sort by exact UTF-8 bytes to make order independent of parquet row ordering.
def make_folds(cluster_ids, seed=20261207):
    ids = sorted(cluster_ids, key=lambda s: s.encode('utf-8'))
    if len(ids) != len(set(ids)):
        raise ValueError('duplicate cluster id')
    ix = np.random.default_rng(seed).permutation(len(ids))
    return [[ids[int(i)] for i in part]
            for part in np.array_split(ix, 3)]
```

A81 input 81; test sizes [27,27,27], cal [54,54,54]. B61 input original CAL+TEST only; test sizes [21,20,20], cal [40,41,41]. Use seed 20261207 independently for both registered designs (or exact preexisting A81 registry); do not try multiple seeds and pick the best. Folds are `0,1,2`, each cluster occurs once as held-out and twice as calibration across the three folds. No cluster is in its own test fold's calibration set. In B61, DEV intersection zero for every fold in BOTH roles. For A81, count original DEV in every fold and explicitly report contamination/selection overlap.

Save full registry privately (cluster IDs, original split, fold, algorithm, seed, input hash); publish only approved aggregate fold counts, hash and code/seed. Commit the locked config, protocol, fold-manifest fingerprint and selection-lineage matrix before evaluating test metrics. If the original DEV includes additional source-linked clusters in CAL/TEST not verifiable from cache, explicitly qualify B61 independence.

### 3.3 Required protocol files and config

Create `docs/N8_PROTOCOL.md`, `docs/N8_EXECUTION_GUIDE.md`, `docs/N8_METRIC_DEFINITIONS.md`, `docs/N8_STATISTICAL_ANALYSIS_PLAN.md`, `configs/n8_config.json`. Append dated amendment to `PROTOCOL_AMENDMENTS.md` and register designs in `EXPERIMENT_REGISTRY.md`. Preserve the N7 SAP and original proposal. Add a reference in `MASTER_PLAYBOOK.md`; do not edit Phase 1.

Proposed config (must validate types and reject unknown/missing fields; no scores in config) — see `configs/n8_config.json`, which is exactly the protocol §3.3 config plus two added fields required by the preparation task: `"licence_status"` and `"licence_evidence_ref": "DATA_LICENSING.md"`, documented in the SAP/amendment/changelog.

The lock must also specify null-inference status, interval interpretation, missing-replicate rule, H3a repair decision, multiplicity method, power diagnostic, selection overlap, licensing status, input hashes, and exact V2 commit. Record approval timestamp and configuration SHA-256. Do not silently mark LOCKED based on this guide.

## 4. Mathematical specification and exact arithmetic

### 4.1 Estimands

For eligible cluster G and fixed policy p, let Z_p(G) = max of q_p over the eight non-supported canonical items. At threshold t, L_p(G,t) = 1[Z_p(G)>t]. Let U_p(G,t) = mean over the two S-item indicators 1[q_p>t]. For a test set, average L over eligible clusters, U over clusters containing supported items. In HealthContradict these denominators should coincide with cluster count. Support is evidence-relative, not medical truth.

All thresholds must be derived exclusively from calibration clusters' Z scores. Test gold labels are used only for evaluation, never for threshold construction. Inference uses the strict comparison to a frozen threshold, never consults gold. Report separate any-error cluster risk, item-level non-S false acceptance, all-item coverage, accepted-set unsupported fraction (undefined if zero accepts), and U. For zero eligibility/support denominators report null/undefined, not zero.

### 4.2 CRC threshold

Use the smallest candidate t in {0,1} ∪ sorted unique Z such that

`(sum(z > t for z in Z) + 1) / (n + 1) ≤ α`.

If no candidate feasible or n=0, return threshold 1 (deterministic reject-all for scores in [0,1]). Under the proposal's cluster exchangeability and fixed-policy assumptions this is the marginal CRC calculation; do not confuse it with high-probability order-statistic certification. Validate the N7 `utils/certification.py` implementation against a separate reference and test exact-boundary floating-point cases.

### 4.3 Exact order-statistic certification

Compute largest integer k in [0,n−1] with `scipy.stats.binom.cdf(k, n, α) ≤ δ_fold`. In sorted ascending `z`, use zero-based index `n−k−1`. If no feasible k, λ_cert=1 and explicitly flag infeasible nontrivial certification. `λ_final = max(λ_crc, λ_cert)`.

Use α=0.10 and δ_fold=0.05/3 for BOTH designs, BOTH policies and ALL folds. Do not round to 0.0167 before feasibility arithmetic.

| n | P(Bin(n,.1)≤0) | P(Bin(n,.1)≤1) | k at .05/3 | k at .05 (single policy, single split) |
|---:|---:|---:|---:|---:|
| 36 | 0.02252840 | 0.11264200 | none | 0 |
| 38 | 0.01824800 | 0.09529513 | none | 0 |
| 39 | 0.01642320 | 0.08759042 | 0 | 0 |
| 40 | 0.01478088 | 0.08047370 | 0 | 0 |
| 41 | 0.01330279 | 0.07390441 | 0 | 0 |
| 54 | 0.00338139 | 0.02366974 | 0 | 1 |

Verified with scipy at preparation: the table is exact. **k=0 needs n≥39 at δ_fold=0.05/3** (n=36/38 NOT feasible); k=0 needs n≥29 at δ=0.05; CRC needs n≥9 at α=0.1. A81 cal n=54, B61 cal n=40/41 — all k=0 feasible.

Analytical checks: CRC needs n≥9 at α=.1; single-policy single-split k=0 needs n≥29 at δ=.05; simultaneous per-fold k=0 needs n≥39. These are calculated feasibility results, not measured retention. With n=54, using k=1 at .05/3 would violate the proposal. For n=40,41,54 and k=0, λ_cert is the largest observed non-S calibration score; with strict thresholding and valid inputs it is at least as large as λ_crc. Recompute both nevertheless and verify final equals calibration max in these designs. A threshold below 1 does not establish positive observed U.

### 4.4 What can be claimed

For a policy chosen independently of its calibration sample, if eligible cluster maxima are i.i.d. conditional on the development artefacts, the k order statistic bound controls the probability that population any-error risk exceeds α. A strict release rule handles ties conservatively. A union bound gives at most six times δ_fold=0.10 for the six prespecified events within one design (no independence among events required). The guarantee is about a hypothetical eligible-cluster stream, not a bound on observed benchmark error, truth, or OOD/clinical risk.

- A81: original selection overlap violates the needed independence justification. Calculate numerical order statistics for retrospective comparison, but flag `selection_overlap`, `theoretical_claim_not_established`.
- B61: selection DEV excluded. The mathematical implication remains conditional on actual sampling/design assumptions and prior selection lineage; empirical benchmark performance remains retrospective. Do not claim i.i.d. merely because split IDs differ.
- Do not claim 90% simultaneous confidence over both A81 and B61 (12 events) with the six-event allocation. B61 is proposed main amended design; A81 is descriptive. No extra comparisons are folded into the six-event guarantee.
- If λ_final=1, deterministic zero release is safe for bounded scores but fails nontriviality. If λ_final<1 yet observed S retention=0, call it `FEASIBLE_THRESHOLD_ZERO_OBSERVED_UTILITY`, not useful certification.
- Risk certification α/δ is distinct from hypothesis-testing significance level and bootstrap confidence level. The latter cannot repair the former.

## 5. Exact fold execution (E8A/E8B)

### 5.1 Before every policy-fold run

Read approved config, fold registry hash, canonical arrays, expected n and lineage flags. Assert correct roles, same calibration/test IDs for MRV and simple, no DEV in B61, all required scores present, and approved scope. Compute calibration maxima separately per policy on the same cluster IDs. Save threshold, k, CDF, calibration eligibility, n, CRC correction value and observed strict calibration error count. Hash frozen threshold record. Only then call evaluator on the held-out fold. Do not retune based on held-out utility.

### 5.2 Reference pseudocode (not yet an executable script)

```python
for design in registered_designs:
    folds = read_frozen_folds(design)
    for f in range(3):
        test = folds[f]
        cal = [g for j in range(3) if j != f for g in folds[j]]
        assert_role_integrity(design, cal, test)
        threshold_records = {}
        for p in ('mrv', 'simple'):
            z = [clusters[g]['z'][p] for g in cal]
            threshold_records[p] = calibrate_and_validate(z, .10, .05/3)
        freeze_threshold_records(threshold_records)
        for p in ('mrv', 'simple'):
            for g in test:
                record = evaluate_cluster(clusters[g], p, threshold_records[p])
                save_private_record(design, f, g, p, record)
    aggregate_from_private_records(design)
```

Never reconstruct item-level coverage from Z alone (Z records any error, not the number of non-S accepts); use full private arrays. Cross-check against N7 certification utilities but do not rely on their placeholder `accepted_nons=None` output. Record S/non-S and polarity-specific counts. If duplicate occurrences appear in actual nonbootstrap held-out assignments, fail.

### 5.3 Required fold-level columns (12 rows: 2 designs × 3 folds × 2 policies)

`run_id, design_id, fold_id, policy, source_sha, config_hash, fold_registry_hash, n_cal, n_eligible_cal, n_test, n_test_eligible, n_test_with_S, original_dev_cal_count, original_dev_test_count, alpha, delta_fold, k, binom_cdf_k, lambda_crc, lambda_cert, lambda_final, cal_any_error_count, test_any_error_count, risk, supported_accepted, supported_total, nonS_accepted, nonS_total, total_accepted, total_items, mean_U, coverage, item_false_acceptance, accepted_set_unsupported_fraction, threshold_feasible, threshold_below_one, observed_positive_U, scope, assumption_status, status`.

Each A81 held-out fold has 270 items, 54 S, 216 non-S; B61 folds 210/200/200 items, 42/40/40 S, 168/160/160 non-S. Assert exact observed counts. Any source-specific additional dependence is a documented blocker or limitation, not an invitation to pretend all 81 units are independent.

### 5.4 Pooled comparison

Compute U by averaging per-cluster U over all held-out assignments (81 or 61 unique clusters). Do not average unequal fold means without cluster weighting. Likewise risk is total any-error clusters / eligible held-out clusters. Coverage uses all item denominators. The empirical paired difference is `mean(U_mrv(G)−U_simple(G))` with identical held-out clusters and each fold's thresholds. Verify it equals difference of pooled means to tolerance. Record fold-wise difference, pooled difference, observed positive-retention count, max/min threshold and any fold lacking utility. Because all clusters have two S items, item-pooled S retention equals mean cluster U here; don't generalize that identity to other datasets.

Record yes/no polarity separately as evidence-relative diagnostics using the same thresholds (no extra certification for polarity or clinical groups). Report all folds, even when one has zero utility. Include clinical-action/general subgroup descriptions only with observed denominators; no group-specific guarantee under pooled α.

### 5.5 H2 decision rubric

Report separately: (i) empirical benchmark outcomes, (ii) per-fold arithmetic feasibility, (iii) assumptions/selection independence, (iv) uncertainty diagnostic, (v) whether the original H2 was established. The original H2 criterion includes a gain ≥ .05, CI excluding zero in positive direction, and nontrivial certification in every fold. Report positive observed U for both policies per fold (at minimum MRV must have positive U in all folds; require both-policy nontriviality for strict comparator interpretation unless the approved amendment says otherwise). A81 cannot establish the original confirmatory H2 because of known selection overlap. B61 cannot retrospectively satisfy an untouched preregistration claim. Even if point gain ≥.05 and diagnostic interval excludes zero, label `RETROSPECTIVE_SUPPORT` or `AMENDED_DESIGN_EMPIRICAL_SUPPORT` only, with assumptions and inference limitations. If effect smaller, nontriviality fails or interval includes zero, explicitly report the unmet criteria. No guarantee that N8 improves retention.

## 6. Joint cross-fitting uncertainty

### 6.1 Why N7 fixed-split bootstrap is not enough

Each original cluster appears once in test and twice in calibration across the three folds. Independently bootstrapping each fold's calibration/test sets destroys these cross-fold dependencies. Sharing indices between policies but not across roles is also insufficient. In addition, the exact k=0 maximum threshold is a nonregular statistic: ordinary empirical bootstrap cannot generate an unobserved larger maximum, so percentile intervals and centered bootstrap p-values are not automatically calibrated.

Register the following **conditional-on-fixed-folds empirical bootstrap diagnostic**. It preserves role and model pairing. It does not by itself establish valid population confidence coverage for the max-threshold functional. A real inferential claim requires an additional validated argument; if that cannot be justified, p-value is NA and final Holm inference remains pending. Do not promise a nondegenerate confidence interval.

### 6.2 Exact resampling algorithm

For each design separately, sample WITH replacement once within each of the three frozen folds, using its original size. Preserve multiplicities (occurrence IDs or array indices). Construct bootstrap calibration for fold f from the other two sampled fold arrays and bootstrap test from sampled fold f. Recompute both thresholds independently on the same shared calibration draws, evaluate the same shared test draws, and aggregate with cluster-occurrence weights. A duplicated cluster never crosses its original fold; its multiple occurrences carry through every role consistently.

Use named RNG streams from `SeedSequence`, stable across order and process. Lock 10,000 diagnostic reps; use first 2,000 of the same stream as a prespecified Monte Carlo count comparison (not an exact historical replay). Vectorize cluster counts and score comparisons if slow. Preserve draws locally only; publish aggregate quantiles/diagnostics, not identifiable data. Track n_requested, n_valid, n_undefined and explicit reasons. In this fully observed canonical population all U denominators should be defined; undefined required replicates signal error, not a reason to filter. Reruns use same seeds and exact config. No optional stopping when p-value looks favorable.

Report percentile 2.5%/97.5% endpoints explicitly as *empirical bootstrap diagnostic interval* pending statistical validation, plus standard error, number of unique differences, zero-difference fraction, threshold distributions, per-fold nontriviality frequency, positive U frequency, tie/degeneracy flags, actual observed point estimate, bootstrap range and 2,000/10,000 comparison. Distinguish threshold=1 reject-all from zero observed coverage and zero difference. If using a centered null-based p-value for comparison with N7, prelabel it as provisional and do not elevate to valid primary p without justified inference. N7 centered helper can return zero directly: explicitly guard finite Monte Carlo p reporting and document tail convention/adjustment; prefer `(exceedances+1)/(B+1)` for Monte Carlo tail estimates where appropriate, not as a guarantee of test validity.

### 6.3 Synthetic diagnostics and statistical-method gate

Run tests before reading real outcome scores for N8. Include:

1. Identical policies: all paired differences exactly zero, independent threshold paths agree.
2. Known three-fold toy data: manually verify repeated role coupling and weighted pooled utility.
3. Tied discrete scores: strict >; threshold exactly 1; calibration max repeated; near boundary scores not rounded.
4. Unequal fold sizes: weighted cluster means differ from unweighted fold means on a hand fixture.
5. One or several high non-S maxima, rare-support tails, and different policies with dependent scores.
6. Synthetic independent eligible clusters with known score distribution: threshold failure probability compare to analytic binomial bound; report Monte Carlo uncertainty. Include continuous uniform, tied two-point, and boundary-mass cases. Generate clusters directly; not actual biomedical data. Simulate each prespecified scenario (recommended ≥2,000 independently generated datasets; prelock counts). For a synthetic distribution known analytically, compute true tail risk for each fitted threshold; record six-event any-failure frequency separately for a design. Never conflate benchmark empirical risk with synthetic population risk.
7. Explicitly investigate nonregular percentile bootstrap coverage under synthetic null and alternative scenarios if making an inference claim. Use a known/analytically evaluated target or a separate high-precision simulation of the fixed algorithm's population target, not the realized sample effect as the truth. Predefine target (fixed-threshold policy vs repeated-training algorithm), scenario, effect size and Monte Carlo uncertainty. A small simulation cannot prove uniform validity. If the bootstrap is inadequate or no target can be justified, report descriptive uncertainty only and p=NA for H2.

Any computationally substantial inference-method study belongs to N11. N8 may finish with H2 empirical calculation complete and formal inference blocked, rather than inventing an interval or a test. A simpler conditional paired test with externally fixed thresholds may be possible on an independent future sample, but not by treating the cross-fitted fold predictions as independent fixed-threshold observations. Do not do a naive item-level t-test, fold-level t-test with n=3, sign permutation without justified exchangeability, or a bootstrap confidence interval on six policy-fold events.

### 6.4 Original proposal power diagnostic

The proposal requires a DEV-only power simulation for 3, 5 and 10 pp gains. The original DEV scores are permitted for this diagnostic only after licensing preflight. Reproduce the Phase 1 `bootstrap_power_dev` definition as a historical reference (record its assumptions); propose and prelock a synthetic paired cluster model with known target effect and same registered thresholds/fold coupling if making a new algorithm-level power statement. If original DEV data or a valid effect-generation mechanism is unavailable, mark `BLOCKED_POWER_DESIGN`, not an invented power estimate. Never modify H2's 5 pp target or analysis after seeing power. Avoid a full expensive simulation nested inside 10,000 bootstraps; use explicit compute budget and N11 for deeper coverage work. No power estimate from observed N8 test results.

## 7. Primary family and N7 hypothesis repairs

N8 completion alone does not authorize final Holm conclusions. Original family = H1, H2, H3a; H3b outside. Keep N7 and original N5 p-values as historical records.

- H1: original canonical effect +0.044128, nominal percentile interval includes zero, H1 not established. The proposal assigns X2 a role, N7 primary canonical analysis excluded it. Before a proposal-aligned primary family, resolve scope/weighting and record any amendment; do not choose the analysis with the smaller p-value. N7 canonical p=0.4129 is historical corrected result, not automatic fully proposal-aligned p.
- H2: fixed-split N7 p=1.0 is diagnostic and must never stand in for cross-fitted primary H2. A81 is retrospective due to DEV selection overlap. B61 amended, historical exposure. A formally valid original-primary p-value may remain unavailable even when both computations finish.
- H3a: original primary is SciFact only. NI component null is F1 difference ≤ −0.02; retention component requires no loss. For formal evidence of positive retention under the N7 strict interpretation, test the one-sided boundary H0: retention difference ≤0 (no invented margin; CI rule lower ≥0 remains reported). If a non-increase/equality boundary is interpreted differently, obtain a documented amendment. A combined alternative requires BOTH legs. With valid marginal one-sided p-values for both legs, an intersection-union test uses `p_joint = max(p_NI, p_retention)`. No independence required for that maximum rule. Do not use min across datasets or endpoint legs. A two-sided bootstrap p-value in N7 CSV cannot simply be halved without the underlying signed test/tail convention and valid procedure. H3a NI p=0.0002 alone is not p_joint. No need to rerun H3a if required data or validated inference unavailable; record pending. If approved, use the SciFact cache and paired calibration/test resampling with selection/discontinuity caveats; report HealthFC separately as extended secondary.
- Holm: validate existing `utils/multiplicity.py` against known examples, reject invalid/missing p-values, and only use the full three primary hypothesis-level p-values if scope and validity established. Sort ascending; adjusted values cumulative max of `(3−rank)*p` capped at 1. Document ordinary 95% intervals vs simultaneous confidence bounds. If any p invalid/unavailable, report `PRIMARY_HOLM_PENDING_VALID_INPUTS` and leave adjusted values NA. A conservative no-rejection placeholder p=1 for unavailable tests may be shown as a separately labelled sensitivity procedure only if approved; not a computed p and not a substitute for original evidence. Do not fabricate family completion. If formal adjusted CIs required by proposal, use a prespecified valid simultaneous procedure or explicitly state unavailable; Holm p adjustment does not automatically make marginal CIs simultaneous.

Required output `results/n8_hypothesis_status.csv`: hypothesis, registered_endpoint, design_scope, point, nominal_ci, p_value, p_method, validity_status, provenance, adjusted_p, decision, unresolved_reason. `results/n8_holm_status.json` must state family, each component's status, whether eligible for joint adjustment, and explanation. If pending, N8 can still be scientifically useful; report it as empirical completion with inferential limitation.

## 8. Software architecture and implementation work packages

Proposed files to create in V2 only:

```
configs/n8_config.json
docs/N8_PROTOCOL.md
docs/N8_EXECUTION_GUIDE.md
docs/N8_METRIC_DEFINITIONS.md
docs/N8_STATISTICAL_ANALYSIS_PLAN.md
docs/N8_FINAL_REPORT.md
scripts/08_crossfit_certification.py
utils/crossfit.py
utils/crossfit_bootstrap.py
utils/n8_reporting.py
tests/test_n8_inputs.py
tests/test_n8_folds.py
tests/test_n8_certification.py
tests/test_n8_crossfit.py
tests/test_n8_bootstrap.py
tests/test_n8_inference.py
tests/test_n8_integration.py
```

Reuse the hardened V2 automation, provenance, certification, metrics and multiplicity modules only after inspection. Do not modify N7 outputs or retrospectively rerun N7 under new definitions. If fixing shared modules, add regression tests and record change in CHANGELOG; preserve old code commits for reproducibility.

| Work package | Objective | Stop criterion | Output |
|---|---|---|---|
| N8.01 | Reconcile N7 & permission | Unresolved input/permission/security blocker | closure manifest |
| N8.02 | Lock designs and statistical plan | Missing explicit approval | locked config/plan |
| N8.03 | Acquire exact caches | Hash/schema/key mismatch | input manifest |
| N8.04 | Canonical cluster validation | Any unsupported role/count drift | audit table |
| N8.05 | Freeze fold registry | Role overlap, DEV in B61 | private registry + hash |
| N8.06 | Validate math/software on fixtures | Any required test fails | test/simulation results |
| N8.07 | Execute A81 retrospective | invalid thresholds/denominators | fold/pool tables |
| N8.08 | Execute B61 amended | selection/role violation | fold/pool tables |
| N8.09 | Paired joint-fold bootstrap | pairing/multiplicity error | diagnostic summaries |
| N8.10 | Power, inference & multiplicity review | invalid inferential claim | hypothesis statuses |
| N8.11 | Final figures, independent checks | inconsistent aggregate / figure | artifacts |
| N8.12 | Versioned push, readback, checkpoint | artifact/hash/backup mismatch | closure manifest |

Implement CLI modes: `--selftest`, `--dry_run`, `--audit_only`, `--freeze_folds`, `--synthetic`, `--full`, `--resume`, `--no_push`, `--no_telegram`, `--config`, `--run_id`, `--work_dir`. Modes must be mutually exclusive; real empirical evaluation requires approved locked config, licensing preflight, verified input hashes, frozen registry and passing required tests. Draft dry run and synthetic testing must be possible without real data or write credentials. `--no_push` genuinely prevents all writes. `--resume` validates code/config/input/fold/output hashes before using checkpoints. Always fail closed on V2 identity mismatch. Save atomic manifests even when blocked. Never accidentally execute N7 scripts with old automation.

## 9. Mandatory test suite

Retain and run all existing 80 N7 tests and add the following explicit N8 cases (protocol §9, T01–T63). Parametrized cases may change pytest's total; report actual test counts, no artificial count requirement.

### Inputs and selection lineage

| Test | Requirement |
|---|---|
| N8-T01 | Wrong original source SHA rejected |
| T02 | Missing core cache rejected |
| T03 | SHA-256 mismatch rejected despite matching size |
| T04 | Duplicate item ID rejected |
| T05 | Outer-join unmatched ID rejected |
| T06 | Split/group/condition/polarity mismatch rejected |
| T07 | Missing/NaN/inf/out-of-range score rejected |
| T08 | Score-only join tolerance documented and enforced |
| T09 | Diagnostics excluded, canonical count verified |
| T10 | Each polarity S/C/X/X/I0 exact |
| T11 | Two S and eight non-S per cluster |
| T12 | Selection lineage original DEV identified |
| T13 | A81 known overlap flags no confirmatory claim |
| T14 | B61 contains no original DEV in either role |
| T15 | Unapproved licensing/protocol blocks empirical run |

### Fold construction and calibration

| Test | Requirement |
|---|---|
| T16 | Fold assignment independent of row order |
| T17 | Same seed produces same registry hash |
| T18 | A81 sizes exactly 27/27/27 |
| T19 | B61 sizes exactly 21/20/20 |
| T20 | Each cluster held out once, calibrated twice |
| T21 | Per-fold test/calibration disjoint |
| T22 | Both policies use identical role IDs |
| T23 | No test scores used to fit thresholds (alter test scores, cal thresholds unchanged) |
| T24 | CRC n=0 / insufficient n returns reject-all |
| T25 | k=0 requires n≥39 at α=.1, δ=.05/3 |
| T26 | n=54 k=1 rejected at fold delta, accepted at .05 |
| T27 | n=40/41/54 k=0 feasible, final equals calibration max |
| T28 | Ties at threshold rejected exactly |
| T29 | Z excludes S and X2/DUP |
| T30 | Final threshold max(CRC,cert) |
| T31 | Six times delta_fold equals .10 to numeric tolerance |
| T32 | A81 and B61 not advertised as one simultaneous six-event family |

### Metrics, bootstrap and inference

| Test | Requirement |
|---|---|
| T33 | Manual U, risk, coverage, false acceptance counts verified |
| T34 | Zero accept denominator yields undefined accepted-set fraction |
| T35 | Weighted pooling for unequal fold sizes |
| T36 | Per-policy pooled difference equals mean paired difference |
| T37 | Polarity counts reconcile to aggregate |
| T38 | λ<1 but U=0 distinguished from threshold infeasibility |
| T39 | Identical policies yield exact zero difference every bootstrap draw |
| T40 | Draw once per fold, shared by both policies |
| T41 | Same sampled occurrence reused in both calibration roles |
| T42 | Duplicate occurrence weight preserved |
| T43 | Each bootstrap fold recalibrated both policies |
| T44 | Fold sizes unchanged in stratified bootstrap |
| T45 | Bootstrap deterministic per named seed |
| T46 | Undefined replicate counted and gate flagged |
| T47 | Degenerate diagnostic interval not labelled equivalence proof |
| T48 | H2 fixed-split p cannot be substituted |
| T49 | H3a primary dataset SciFact only |
| T50 | Joint H3a p=max(valid component p's), not minimum |
| T51 | Missing or invalid p blocks full Holm declaration |
| T52 | Monte Carlo tail reporting never literally zero |
| T53 | Conditional guarantee scope explicit; no medical truth/OOD claim |

### Integration and safety

| Test | Requirement |
|---|---|
| T54 | Wrong destination repository aborts |
| T55 | No fallback to old secrets |
| T56 | Dry run performs no real data evaluation / remote writes |
| T57 | no_push prevents commits, releases and checkpoint writes |
| T58 | Private cache/row arrays blocked from public publication |
| T59 | Resume hash mismatch refuses reuse |
| T60 | Failed gate never yields scientific PASS |
| T61 | Readback hash checked; remote checkpoint updated only after artifacts |
| T62 | Telegram failures logged with redaction, independent of science status |
| T63 | Figures/tables reflect actual metrics and undefined states |

Required synthetic tests from Section 6 are additional to unit checks. Use manually computable fixtures, independent SciPy/sklearn/NumPy cross-checks where applicable, and seeded null/alternative scenarios. Do not rely solely on tests that assert hardcoded text labels or compare a function with itself.

## 10. Kaggle execution: exact order

See `docs/N8_EXECUTION_GUIDE.md` for the full execution guide: notebook settings, secure clone, compile/selftest/dry run, lock and acquire, final integrated run.

## 11. Output schema and artifact inventory

Use immutable per-run directories `results/n8/<run_id>/`, `figures/n8/<run_id>/`, `manifests/n8/<run_id>/` or an equivalent registered structure supported by the V2 allow-list; do not overwrite N7 or any prior N8 run. If automation uses flat paths, use run-ID suffixes and manifest mapping. All public artifacts must pass content/permission review; private artifacts remain private.

### Public manifests (aggregate only, subject to clearance)

| Name | Contents |
|---|---|
| n8_source_manifest.json | frozen parent and V2 commit, source hashes, N7 artifact hashes |
| n8_input_manifest.json | asset IDs, sizes, hashes, schema, validation |
| n8_environment_manifest.json | Python/packages, CPU, seed, runtime, secret presence booleans only |
| n8_protocol_lock.json | design approval, config/SAP hash, assumptions, dated amendment |
| n8_fold_manifest.json | design, fold counts, algorithm, seed, private registry hash, selection lineage counts |
| n8_bootstrap_manifest.json | method, streams, repetitions, scope, diagnostics, nonregularity limitations |
| n8_quality_gates.json | all gate statuses, evidence pointers and blockers |
| n8_artifact_manifest.json | per-file SHA-256, sizes, visibility and backup path |
| n8_summary.json | actual pooled results, status, hypothesis scope, elapsed/GPU, next action |
| n7_closure_<run_id>.json | separate reconciliation, original N7 preserved |

### Public statistical tables (only approved aggregate outputs)

| Name | Content |
|---|---|
| n8_cache_validation.csv | count/domain/join checks |
| n8_fold_audit.csv | membership counts and role intersections (no IDs) |
| n8_selection_lineage.csv | original DEV overlap, policy selection provenance |
| n8_cert_feasibility.csv | theoretical n/α/δ/k arithmetic |
| n8_fold_results.csv | 12 policy-fold rows, full columns from Section 5.3 |
| n8_pooled_results.csv | 4 design-policy rows, exact counts and rates |
| n8_paired_effects.csv | 2 design contrasts, fold-specific and pooled effects |
| n8_polarity_diagnostics.csv | aggregate yes/no results by design/policy |
| n8_bootstrap_diagnostics.csv | interval diagnostics, degeneracy, feasibility, tail status |
| n8_power_diagnostics.csv | design, assumptions, actual simulation results or blocked |
| n8_synthetic_checks.csv | known-null/alternative calibration diagnostics |
| n8_hypothesis_status.csv | original/amended hypotheses and inferential validity |
| n8_unit_tests.csv | actual test outcomes and code commit |
| n8_evidence_ledger.csv | claim-to-artifact/field, hash, denominator and status |
| n8_holm_status.json | full primary family validity/NA reasons |

Private files (not commit/release): actual cluster membership/IDs, item-level q arrays, calibration/test role records, bootstrap draws, per-cluster accepted decisions, downloaded score caches. No raw evidence or question text. Retain according to authorized use and privacy constraints. Use aggregate histograms/summary tables instead of item-level release dumps. Do not claim a private backup exists if not verified.

### Figures and LaTeX tables

Generate from validated aggregate tables, not fabricated numbers. Suggested vector PDF + PNG (300 dpi where useful):

1. `fig_n8_01_fold_retention_risk`: MRV/simple by design/fold, separate clearly labelled panels/axes for retention and empirical risk; risk-budget reference .10, not a measured guarantee.
2. `fig_n8_02_thresholds`: CRC, certification and final threshold by fold and policy; show actual max thresholds and strict tie rule.
3. `fig_n8_03_pooled_effects`: pooled paired difference and diagnostic intervals, vertical zero and +.05 target; label retrospective/amended and uncertainty status.
4. `fig_n8_04_calibration_feasibility`: binomial k=0/k=1 vs n, δ=.05/3, markers n=36,39,40,41,54; mathematical not empirical data.
5. `fig_n8_05_bootstrap_degeneracy`: aggregate distribution or frequency of zero differences and positive-retention events; no identifying data; if degenerate, show it explicitly.
6. `fig_n8_06_selection_lineage`: aggregate design diagram/counts showing original DEV overlap A81 and B61 exclusion; no raw IDs.

Create `tables/n8_results.tex` with denominators, thresholds, utility, risk, coverage, interval interpretation and explicit NA. Use one significant-precision convention for publication (e.g. percentages with one/two decimals); keep full precision in computation and recorded tables. No visual suppression of null results or data exclusions. A risk–retention sweep belongs to N9, not a threshold selection tool in N8. If figure prerequisites are missing, record blocked with reason instead of dummy plot.

## 12. Automation, publication and checkpoint

- Before any remote write, resolve only V2 secrets, verify exact repo, sanitized auth, V2-only PAT scope and no old fallback. Use hardened askpass mechanism (no token in URL/command output); never print requests exception URLs with Telegram token. No force-push. Do not use Phase 1 as a destination even for a smoke test.
- Telegram start: run ID, source SHA, config hash, stage, CPU, design labels. Progress: validated inputs, fold registry, per-design completion, bootstrap summary, gate failure. Final: actual statuses and public artifact link only after verified. No data rows/secret values. Record delivery response status and user confirmation separately.
- Atomic local output writes; record code/config/input/fold hashes and per-file hashes. Keep unique run IDs and immutable versioned release names, subject to actual redistribution rights. Git commits and releases are not substitutes for a license.
- Push only explicit reviewed paths with aggregate artifacts; audit staged diff/allow-list, avoid `git add .` and forced ignores. Rebase safely before push; conflicts abort for human review. Verify remote bytes/hash and record remote commit and release asset metadata. No deletion/overwrite of original results or earlier releases.
- `CHECKPOINT.md`: add explicit N8 row before run; sync N8 running state after preflight; on completion reflect actual outcomes and reasons, not automatic GO for N9. Update remote only after artifacts verified. Test checkpoint sync (N7 V6 had this bug). A failed notification is a separate operational issue. If science done but backup failed, mark `SCIENCE_COMPLETE_BACKUP_PENDING`.
- Read parent main SHA before/after for audit (a changed parent main due to another actor does not prove this run wrote it; investigate; compare pinned source and write log). Never try writing to the old repo to test restrictions.

## 13. N8 quality gates

A negative H2 result is scientifically acceptable. Gate PASS describes validated procedure/evidence, not positive hypotheses. Use PASS/FAIL/BLOCKED/PARTIAL/NOT_RUN/NOT_APPLICABLE and evidence references. Do not assign PASS to a merely documented plan.

| Gate | Required criterion |
|---|---|
| N8-G01 | N00-B evidence and N7 closure reviewed |
| G02 | Actual V2-only credential/identity isolation verified |
| G03 | Parent source pinned and no authorized write path |
| G04 | Dataset/cache use permission/authority documented |
| G05 | N8 protocol, design scope and SAP locked |
| G06 | Input hashes match N7, source provenance recorded |
| G07 | Cache schema, required score domains, joins pass |
| G08 | Canonical 81/810 and DEV/CAL/TEST counts verified |
| G09 | Diagnostics excluded from primary risk/utility |
| G10 | Original policy/comparator selection lineage documented |
| G11 | A81 overlap explicitly flagged, no false claim |
| G12 | B61 DEV exclusion verified in both roles |
| G13 | Fold registry deterministic and pre-evaluation hash locked |
| G14 | Within-fold roles disjoint, test-once/cal-twice |
| G15 | Correct exact delta allocation and k=0 feasibility |
| G16 | Thresholds calibrated solely from respective calibration folds |
| G17 | Strict release, tie handling and valid denominators |
| G18 | Shared roles/policy pairing and full counts reconciled |
| G19 | Correct weighted pooled U/risk/coverage |
| G20 | Bootstrap shared across all fold roles and policies |
| G21 | Multiplicity/undefined/degenerate bootstrap checks |
| G22 | Scope of statistical interval/p-values justified or limitation recorded |
| G23 | DEV-only power diagnostic reproduced or blocker declared |
| G24 | H1/H3a provenance and joint endpoint status correct |
| G25 | Holm family never filled with invalid or substitute p-values |
| G26 | No post-hoc parameter/fold/risk-budget selection |
| G27 | Existing and new required software tests pass |
| G28 | Synthetic checks completed, limitations disclosed |
| G29 | Figures/LaTeX/evidence ledger consistent with results |
| G30 | Reviewed aggregate-only public artifacts; no secret/data leakage |
| G31 | Versioned backup and remote readback verified |
| G32 | Checkpoint synchronization verified; Telegram status recorded |
| G33 | CPU-only and actual zero GPU usage |
| G34 | N8 final status distinguishes empirical completion from confirmation |

G22/G23/G24/G25 may yield explicitly limited empirical completion when scientifically valid inference is blocked, not automatic full scientific PASS. G04/G05/G06/G07/G12/G13/G15/G16/G17/G18/G20/G27/G30 and repository isolation are hard gates: if failed, stop relevant real-data execution/publication. Failure of B61 role independence cannot be papered over by A81. Define final status as `BLOCKED`, `EMPIRICAL_COMPLETE_INFERENCE_LIMITED`, `COMPLETE_WITH_DISCLOSED_LIMITATIONS`, or other approved precise category; no `H2_ESTABLISHED` solely from A81/B61.

## 14. Proposed time and compute planning

No additional model inference is planned. N7 used 0 GPU hours and Phase 1 logged 4.423/40 hours, so nominal 35.577 remains, subject to reconciliation of full quota history. N8 requires zero GPU hours if both cache-based designs are valid. The 10,000 joint-fold recalibrations involve small arrays; vectorize and benchmark a synthetic subset before full run. A realistic preliminary estimate is 3–6 active hours for preparation/implementation/review plus CPU runtime to be measured (not a guaranteed time). Licensing or statistical review may dominate; do not spend GPU on blocked data or a scope change. N11 will address deeper theoretical/simulation issues if registered. N9 will handle α/δ/sample-size and window sensitivity; never use N9 to retrospectively choose N8 thresholds.

## 15. Completion report template — populate actual values only

See `docs/N8_FINAL_REPORT.md` (to be populated from the protocol §15 template only after the run — not part of preparation).

## 16. Traceable source references and decisions made in this guide

Inspected original sources (pinned):

- https://github.com/yeatasim-cse9/medrisk-verify/blob/2e4e8ecd32d33333fb8a0577b509a2ab4e760519/proposal/MedRisk_Verify_Final_Proposal.tex — H2, H3a, Assumption A, order statistic, 3-fold error allocation and Appendix A.
- https://github.com/yeatasim-cse9/medrisk-verify/blob/2e4e8ecd32d33333fb8a0577b509a2ab4e760519/manifests/n2_dev_frozen_config.json — DEV-only scorer/parameter/comparator selection.
- https://github.com/yeatasim-cse9/medrisk-verify/blob/2e4e8ecd32d33333fb8a0577b509a2ab4e760519/manifests/n2a_dev_scorer_ablation.json — original 20 DEV clusters.
- https://github.com/yeatasim-cse9/medrisk-verify/blob/2e4e8ecd32d33333fb8a0577b509a2ab4e760519/scripts/05_cluster_crc_cert_and_stats.py — historical calibration/bootstrap and power implementation.

Inspected V2 sources: `CHECKPOINT.md`, `manifests/n7_summary.json`, `manifests/n7_quality_gates.json`, `manifests/n7_cache_manifest.json`, `manifests/n00b_verification_20261208-164900.json`, `results/n7_hypothesis_reanalysis.csv`, `results/n7_h1_corrected.csv`, `results/n7_h2_fixedsplit_corrected.csv`, `results/n7_h3a_corrected.csv`, `results/n7_e5_corrected.csv`, `results/n7_discrepancy_ledger.csv`, `results/n7_unit_tests.csv`, `STATISTICAL_ANALYSIS_PLAN.md`, `DATA_LICENSING.md`, `utils/bootstrap.py`, `utils/certification.py` under https://github.com/yeatasim-cse9/Medrisk-Varify-2. Also reviewed supplied `N7_FINAL_REPORT.md` (156 lines as counted at preparation; protocol §16 says 157 — trailing-newline counting difference, same file). The actual binary caches, private notebook logs, phone notification, and PDF figure contents were not independently downloaded/rendered in this review. No repositories were modified.

Reviewer-proposed decisions requiring approval: A81 retrospective + B61 main amended design; exact deterministic fold ordering if no previous registry; joint-fold bootstrap as diagnostic only until inferential validity established; 10,000 diagnostic reps, first 2,000 comparison; synthetic scenarios; output structure, test coverage and gate identifiers; conditional zero-GPU execution; separate N7 closure. These are not completed actions or guaranteed results. The mathematical feasibility values were calculated from binomial probabilities. Do not call the new analysis preregistered in the historical sense or claim a new external confirmation solely because it lives in another GitHub repository.
