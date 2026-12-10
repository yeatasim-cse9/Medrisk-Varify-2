# N14 — Manuscript Handoff (for N15)

Authoritative claims, outline, limitations, exact source
references, and selected exhibits. N15 must cite the evidence
freeze (`manifests/n14/<run_id>/n14_evidence_freeze.json`) and
must not use any claim listed in `docs/N14_FORBIDDEN_CLAIMS.md`.

Working title (not supervisor approval):
**MedRisk-Verify: Conflict-Aware Medical Evidence Verification
under Finite-Sample Risk Constraints**

Avoid words that imply a deployed, validated, reliable
hallucination filter.

## Narrative arc

Original research question → frozen framework → original and
corrected experiments → primary null/negative finding →
root-cause diagnosis → mathematical explanation and prospective
design → feasibility limitation and stop.

The contribution is rigorous framework development and
characterisation of its limitations, not successful superiority.

## Authoritative claims (with sources)

All numbers below are from the audited freeze
(`n14_master_results.csv`, M-001..M-079). Every claim cites its
pinned source path + SHA-256 + row selector in the ledger.

### Dataset construction

- HealthContradict: 81 question clusters, 810 canonical items;
  DEV/CAL/TEST 20/36/25 clusters; 134 X2 + 162 duplicate
  diagnostics; 1,106 total profiles. The 10 canonical items per
  question are counterfactual variants, not independent
  observations. (M-001..M-004; verified from the hash-verified
  cache.)
- SciFact: 1,109 items / 572 claims (142/257/173 clusters).
  HealthFC: 750 items / 750 claims (188/338/224). MedHallu:
  1,000 pairs / 2,000 responses. (M-005..M-007.)
- No pooling of unrelated datasets to inflate n.

### Frozen framework

- Scorer C: Qwen2.5-1.5B-Instruct + empty-context prior
  subtraction, selected on DEV (Macro-F1 0.730, F1_x 0.774).
  (M-008; REPORTED_ONLY in N14.)
- Frozen parameters: β=0.00, γ=0.25, τ₀=0.40, τₓ=0.70, η=0.00,
  ζ=1.00; hinge margin 0.20; max 16 windows/source; seed
  20261207. (M-009; REPORTED_ONLY in N14.)
- Score formula verified against Phase 1 source (N9 formula
  checks 6/6 PASS). `a_gated` is gated a, not ungated a.

### Primary findings (all negative, honestly reported)

- **H1 not established.** Canonical binary Macro-F1 MRV−DeBERTa
  +0.0441282408, interval [-0.063042, 0.149866], historical p
  0.4129. Four-state endpoint -0.003891, p 0.9342. (M-013, M-014.)
- **H2 not established.** Paired MRV-minus-simple utility
  difference exactly 0.0 in both the retrospective A81 and the
  amended B61 designs; formal p = NA. Diagnostic percentile
  ranges A81 [0, 0.148], B61 [0, 0.131] — NOT validated CIs.
  (M-048..M-050.)
- **H3a SciFact not supported** (joint p 0.2977; retention leg
  fails). **H3a HealthFC supported as secondary/nominal only**
  (joint p 0.0105; no multiplicity adjustment; never relabel
  primary). (M-051, M-052.)
- **H3b not established.** MedHallu MRV AUPRC 0.564583, below
  qwen_joint 0.571527 and MiniCheck 0.624328; paired accuracy
  0.253 with ties as failures (0.740 excluding zero ties);
  658/1000 pairs are double-zero ties. (M-028..M-030.)
- **Holm incomplete** (`INCOMPLETE_VALID_INPUTS`); adjusted p NA.
  **Historical power BLOCKED** (`BLOCKED_POWER_DESIGN`). (M-053,
  M-054.)

### Corrected certification results (N8 corrected by N9)

| Quantity | A81 (both policies) | B61 (both policies) |
|---|---:|---:|
| Held-out clusters | 81 | 61 |
| S accepted / S total | 6/162 | 4/122 |
| non-S accepted / non-S total | 6/648 | 6/488 |
| Total accepted / all items | 12/810 | 10/610 |
| Mean supported retention U | 0.037037037037037035 | 0.03278688524590164 |
| Eligible-cluster any-error risk | 1/81 = 0.012345679012345678 | 1/61 = 0.01639344262295082 |
| All-item coverage | 0.014814814814814815 | 0.01639344262295082 |
| Item false acceptance | 6/648 | 6/488 |
| Unsupported fraction among released | 6/12 = 0.5 | 6/10 = 0.6 |
| MRV minus simple U | 0 | 0 |

Fold 0 holds all positive utility (A81 0.111111; B61 0.095238);
folds 1–2 are zero. CRC exceedances A81 4, B61 3 per fold;
final/cert exceedances 0 under k=0. (M-033..M-047.)

Coverage, supported retention, and cluster risk are independent
quantities with different denominators — never conflate them.

### Root-cause diagnosis (N9)

- Score overlap and conservative finite-sample maximum
  certification jointly limit utility. Do not claim the scorer is
  conclusively adequate; AUC > 0.5 does not rule out upper-tail
  failure.
- Best AUROC 0.874 is DEV continuous_s, not TEST MRV (0.784) or
  B61 MRV (0.797). No proof of high-tail separation from global
  AUROC. (M-055..M-057.)
- Certification — not ranking — is the bottleneck: B61
  continuous_s CRC-only U 42/122 = 0.344262 vs final U 4/122 =
  0.032787; gap 38/122 = 0.311475 (31.15 percentage points).
  (M-058.)
- Paired rejection A81 8/324 (conditional 8/12 pair
  occurrences), B61 4/244 (conditional 4/8). Unique S items (6/4)
  are NOT the conditional denominators. (M-059, M-060.)
- All three policies release exactly the same accepted sets
  (Jaccard 1.0); scores are not identical. The verdict gate is
  non-binding/redundant at operating thresholds (λ ≥ 0.4);
  removing it does not solve N8. (M-061, M-062.)
- D=0 follows from fewer than two unique sources (one-way
  theorem); the converse is a cache observation (810/810), not a
  theorem. (M-063.)

### Mathematical explanation and prospective design (N11)

- Exact feasibility minima: D0 (δ=.05/3) 39/58/75/91/106/120;
  D1 (δ=.05) 29/46/61/76/89/103 for k=0..5. (M-064, M-065.)
- Hoeffding: observed +0.05 needs 2,397 supported independent
  test clusters (one-sided, η=.05) / 2,952 (two-sided) for a
  lower bound above 0 — illustrative, not a universal
  requirement. (M-066, M-067.)
- Utility simulation, bootstrap-max (~0.632 atom), prospective
  power (gap 0.10 → 1.0 by m=1600; gap 0.05 max 0.5099 @ m=3200;
  gap 0.03 max 0.0845 @ m=2400; gap 0.0 max 0.0004 @ m=1600 —
  Monte Carlo noise around zero, not exactly 0.0), and
  counterexamples CE-01..CE-06 are SYNTHETIC diagnostics, not
  biomedical evidence. (M-068..M-071.)
- D1 is prospective only and was never executed. (M-065, M-072.)

### Feasibility limitation and stop (N13)

- Decision `BLOCKED_FRESH_CALIBRATION`: no feasible fresh
  calibration dataset verified among the resources reviewed under
  the locked criteria (not proof none exists anywhere). N11-G22
  stays BLOCKED. (M-073.)
- N13.01 was metadata/literature/rights only (9/9 gates); N13-B
  not run; N10/N12 omitted.

### Secondary positive evidence (labelled, not overclaimed)

- E2 SciFact General MRV U 0.478; HealthFC General MRV U 0.782
  (M-021, M-022) — native-set transfer, descriptive.
- E3 SciFact MRV Macro-F1 0.675 vs DeBERTa 0.591; HealthFC MRV
  0.587 vs DeBERTa 0.528 (M-025, M-026) — descriptive, no formal
  inference.
- E5 ablations: no_qualifier -0.031, no_persistence -0.080,
  hard_gate -0.279, continuous +0.018 (interval includes 0).
  (M-016..M-019.)
- N6 7B slightly better than 1.5B on the 50-pair TEST subset;
  open retrieval improves AUPRC/paired accuracy descriptively on
  88 pairs (REPORTED_ONLY — schema-blocked caches). (M-031,
  M-032.)

## Limitations (must appear in the manuscript)

1. H1 not established; H2 not established (formal p NA); H3a
   SciFact not supported; H3b not established; Holm incomplete;
   historical power blocked.
2. No nontrivial certified policy on HealthContradict (E2 U 0.0).
3. A81 is retrospective with DEV selection overlap; B61 is an
   amended DEV-disjoint analysis, not fresh external data and not
   the original confirmatory H2.
4. Diagnostic bootstrap ranges are not validated CIs; the
   historical per-replicate trace is unavailable (N8-G20).
5. N9-G09 stays FAIL; N8-G19 is a recorded coverage defect
   (corrected values verified); N6 caches stay
   BLOCKED_SCHEMA_PENDING.
6. The N9 fold manifest contains actual cluster ID lists
   (documented policy mismatch D-008); N14 publishes
   counts/hashes only.
7. D1 is prospective; no fresh calibration data was verified.
8. HealthContradict has no LICENSE file; use is recorded as
   GRANTED through author permission + supervisor approval, both
   user-reported (the assistant never saw either approval
   message). Do not redistribute the dataset.
9. N7 reproduced 40/42 SELECTED metrics; two joint-objective
   mismatches are genuine Phase 1 discrepancies.
10. All N11 simulations/counterexamples are synthetic; the
    bootstrap-max atom (~0.632) illustrates nonregularity but
    does not by itself prove invalidity of all inference.

## Permissions

- HealthContradict: author permission (Boya Zhang,
  user-reported) + supervisor approval (Dr. Tania Islam,
  user-reported). Recorded as GRANTED; no further evidence
  requested per user instruction 2026-12-09 10:37 +06.
- HealthVer (N13 candidate C2): CC BY 4.0 per README, no LICENSE
  file; metadata only, not used.
- Biomedical Evidence Conflicts (N13 candidate C1): no public
  release found; metadata only, not usable.

## Selected exhibits (core)

1. Dataset/split provenance table (M-001..M-007).
2. Frozen policy + matched baselines (M-008, M-009).
3. H1 canonical corrected + descriptive scope (M-013, M-014).
4. H2 corrected A81/B61 utility/risk/coverage + unsupported
   fraction (M-033..M-042).
5. Fold threshold decomposition / overlap (M-043..M-047, M-061).
6. Native transfer + MedHallu limitations (M-021..M-030).
7. Focused ablation table (M-016..M-019).
8. N9 tail/feasibility figure (FIG-N9-01/02/03).
9. N11 exact feasibility + synthetic diagnostic figure
   (FIG-N11-01/04/05).
10. Hypothesis status table + limitations (M-074..M-079,
    `n14_hypothesis_registry.csv`).

Appendix: exploratory sensitivity grids, detailed error ledgers,
extra synthetic scenarios. Do not automatically copy every figure
from all runs. Three N8 figures are SUPERSEDED (uncorrected
coverage) — use the N9 corrected versions instead.

## Outline (suggested; Results and Discussion may be separate or
## combined per university requirements)

1. Introduction — research question, frozen framework.
2. Methods — datasets, scorer, certification (Theorems A–D),
   designs A81/B61, D1 prospective.
3. Results — original experiments (E1–E5, N6), corrected N8/N9,
   N11 mathematics/synthetics, N13 stop.
4. Discussion — root cause (score overlap + certification),
   limitations, what the negative findings mean.
5. Conclusion — framework + characterisation of limitations;
   no superiority claim.

N14 does not settle institution-specific formatting. N15 prepares
final LaTeX with source citations and compilation checks.
