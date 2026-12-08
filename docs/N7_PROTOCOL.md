# N7 Protocol — Independent Reproducibility Audit and Statistical Correction

**Status: DRAFT_PENDING_APPROVAL — NOT LOCKED. N7 is not authorised to execute.**

- Project: MedRisk-Verify Phase 2
- Stage: N7 (experiments E6 + E7)
- Source repository: `yeatasim-cse9/medrisk-verify`
- Source commit (frozen): `2e4e8ecd32d33333fb8a0577b509a2ab4e760519`
- Destination repository: `yeatasim-cse9/Medrisk-Varify-2`
- Seed: `20261207`
- Compute: Kaggle CPU only, 0 GPU hours, no model training, no new
  model inference, no new datasets, no human annotation
- Script: `scripts/07_reproducibility_and_stats.py`
- Config: `configs/n7_config.json` (`protocol_status:
  DRAFT_PENDING_APPROVAL`)

## Purpose

N7 establishes the scientific foundation for every subsequent
experiment. It determines whether the original Phase 1 results can
be independently reproduced, identifies the exact consequences of
the statistical implementation errors, and produces a validated
statistical analysis engine for N8–N14.

N7 is not an experiment designed to improve model performance. It
is designed to improve the validity of the research evidence.

## Prerequisite gates (Part A)

N7 execution requires ALL of the following; any unresolved gate is
a blocker, recorded rather than bypassed:

| Gate | Required evidence |
| ---- | ----------------- |
| A01 | N00-B verification completed |
| A02 | V2-only token configured |
| A03 | No fallback to Phase 1 secrets |
| A04 | GitHub write and readback passed |
| A05 | GitHub Release verification passed |
| A06 | Telegram notification delivered |
| A07 | Checkpoint synchronization verified |
| A08 | No credentials exposed |
| A09 | Original repository protected from modification |
| A10 | N7 research protocol documented and locked |
| A11 | Dataset and cache use reviewed for licensing compliance |
| A12 | CPU execution environment verified |

At preparation time, N00-B was still IN PROGRESS (Kaggle V2 run:
phases E/A/B/C PASS, Phase D FAIL on a rebase-ordering bug in the
push helper; fix implemented, V3 re-run pending). The N7 protocol
is therefore DRAFT and the script refuses all execution modes
until `protocol_status` is LOCKED.

## Work packages

| Package | Module | Task |
| ------- | ------ | ---- |
| N7.01 | E6 | Freeze original research snapshot |
| N7.02 | E6 | Acquire and verify cached prediction artifacts |
| N7.03 | E6 | Validate cache schemas and numerical integrity |
| N7.04 | E6 | Independently verify split integrity and leakage controls |
| N7.05 | E6 | Reproduce original descriptive metrics |
| N7.06 | E6 | Construct discrepancy and evidence ledgers |
| N7.07 | E7 | Correct paired cluster-bootstrap infrastructure |
| N7.08 | E7 | Correct fixed-split H2 nested bootstrap |
| N7.09 | E7 | Correct E5 paired-objective and ablation calculations |
| N7.10 | E7 | Validate hypothesis testing and Holm correction |
| N7.11 | E7 | Statistical unit tests and simulation checks |
| N7.12 | E6/E7 | Final report, artifact backup and checkpoint sync |

The full cross-fitted H2 experiment remains in N8. N7 prepares and
validates the statistical machinery; it does not claim completion
of the original primary H2 experiment.

## Verified defects (established against the pinned commit)

1. **H2 nested-bootstrap defect** — `scripts/05_cluster_crc_cert_and_stats.py`,
   `nested_bootstrap_h2`: calibration and test cluster indices are
   sampled INSIDE the per-policy loop, so MRV and the simple
   comparator are evaluated on different bootstrap samples. The
   recorded guide per-group result (point 0.0, CI [-0.24, 0.24],
   p=1.0) therefore needs correction. Regression test R1 pins this.
2. **Paired-objective defect** — `scripts/02_stance_and_profile_cache.py`,
   `paired_objective` (lines 702–730): `by_key[(cluster_id,
   proposed_answer)][condition] = q` overwrites one X order with
   the other, and dict-keying collapses bootstrap multiplicity in
   the hinge term. Regression test R2 pins this.
3. **Certification budget distinction** — at n=54, alpha=0.10, k=1
   is feasible for delta\*=0.05 but NOT for delta\*=0.05/3
   (0.0237 > 0.016667); k=0 is feasible for both. Earlier planning
   that suggested k=1 feasible with 54 clusters used the
   unadjusted per-policy budget. Regression test T38 pins this.

## Hypotheses (from the pinned proposal)

| Hypothesis | Endpoint | Original success criterion |
| ---------- | -------- | -------------------------- |
| H1 | Conflict discrimination Macro-F1 | Gain ≥3 pp and CI excluding zero |
| H2 | Evidence-consistent retention | Gain ≥5 pp, CI excluding zero, nontrivial certification in every fold |
| H3a | SciFact native-label transfer | Macro-F1 non-inferiority, margin -2 pp, and no reduction in retention |
| H3b | MedHallu response-level AUPRC | Improvement with CI excluding zero; Qwen and non-Qwen evaluation |

Primary Holm family: H1, H2, H3a. H3b belongs to the extended
programme. The final primary Holm family is PENDING until N8 runs
the cross-fitted primary H2; the fixed-split H2 result must never
be substituted.

Recorded H1: MRV − DeBERTa = 0.044129 (4.41 pp), CI
[-0.057301, 0.148312] — includes zero, so H1 was not established
by the original evaluation despite the point estimate exceeding
the practical threshold.

## Open decisions (UNDECIDED — see STATISTICAL_ANALYSIS_PLAN.md)

(a) H3a retention requirement interpretation — the proposal gives
    no retention-loss margin for "does not reduce retention".
(b) The CI method for corrected bootstrap intervals (percentile is
    the current candidate, not locked).
(c) The null-based p-value procedure for each endpoint (the legacy
    uncentered procedure is preserved for historical reproduction
    only; the centered bootstrap is a candidate).

## Quality gates (QG01–QG25)

Listed in the protocol Part I and implemented in
`scripts/07_reproducibility_and_stats.py` (`_write_quality_gates`).
N7 must not be marked successful merely because the Kaggle
notebook finishes. It is entirely possible for N7 to pass its
implementation gates while H1 remains unsupported or certified
retention remains zero — that is a scientifically acceptable
outcome.

## What N7 must not do

Rerun the full Phase 1 inference pipeline; modify original Phase 1
results; tune parameters on existing TEST data; selectively exclude
unfavourable samples; increase bootstrap repetitions to obtain
significance; change hypothesis margins after seeing results; claim
complete cross-fitted H2; declare final Holm-adjusted primary
conclusions; claim guaranteed medical factual correctness; claim
zero leakage universally; upload restricted prediction caches
publicly; hide failed gates; enable GPU; begin N8 automatically.
