# N14 — Forbidden Claims

Claims that must NOT appear in the thesis manuscript, in any form.
Each is listed with the reason it is forbidden. The claim ledger
(`results/n14/<run_id>/n14_claim_evidence_ledger.csv`, C-017..C-020)
maps each to its evidence. If a draft contains one of these, remove
or rewrite it before N15.

## 1. Clinical safety

- "MedRisk-Verify is safe for clinical use."
- "The system can be deployed as a medical hallucination filter."
- Any claim that the framework is validated for patient-facing,
  clinical, or safety-critical use.

Reason: no clinical validation exists; all evidence is
benchmark-only (HealthContradict, SciFact, HealthFC, MedHallu).

## 2. General medical hallucination filtering guarantee

- "The framework filters medical hallucinations."
- "A general guarantee against medical hallucinations."

Reason: certified utility on HealthContradict is 0.037 (A81) /
0.033 (B61); no nontrivial certified policy exists on
HealthContradict (E2, U = 0.0). The framework characterises its
own limitations; it does not guarantee filtering.

## 3. Population-level risk demonstrated by observed benchmark risk

- "Observed risk 0.012 (A81) / 0.016 (B61) proves the population
  risk is below alpha."
- Any population-safety claim drawn from the observed benchmark
  risk alone.

Reason: finite-sample certification is conditional on its
assumptions (exchangeability, fixed k, fixed selection). Observed
risk below alpha does not prove population safety.

## 4. Proof of superiority / equivalence

- "MRV is superior to the simple baseline." (Paired difference
  exactly 0.0 in both designs; H2 not established.)
- "MRV is superior on MedHallu." (MRV AUPRC 0.565 < qwen_joint
  0.572 < MiniCheck 0.624.)
- "MRV is equivalent to the baseline." (No equivalence inference
  was performed; H2 formal p is NA.)
- "H1 established." (H1 +0.044, CI includes 0, p 0.4129.)
- "SciFact H3a supported." (Joint p 0.2977; retention leg fails.)

Reason: the primary findings are negative; report them as such.

## 5. Validated H2 confidence intervals

- Any "95% CI" for the H2 paired difference.

Reason: the A81 [0, 0.148] and B61 [0, 0.131] ranges are
diagnostic percentile ranges from 10,000 bootstrap draws, NOT
validated confidence intervals. H2 formal p = NA.

## 6. Adjusted p-values

- Any Holm-adjusted p-value or adjusted interval.

Reason: the Holm primary family (H1/H2/H3a) is incomplete
(`INCOMPLETE_VALID_INPUTS`, historically `PENDING_N8`); H2 has
no valid p-value to adjust.

## 7. Fresh D1 outcome

- Any result attributed to the prospective D1 design.
- "D1 was executed / D1 shows ..."

Reason: D1 is prospective only. No fresh calibration dataset was
verified (N13 `BLOCKED_FRESH_CALIBRATION`); D1 was never executed.

## 8. Absence of all leakage

- "No leakage exists in the study."
- "The study is leakage-free."

Reason: leakage limitations remain — A81 has DEV selection
overlap by design; the N9 fold manifest contains actual cluster
ID lists (documented policy mismatch D-008); disjoint IDs do not
establish i.i.d. sampling. Report the specific checks that were
done, not an absence claim.

## 9. All gates pass

- "All quality gates passed."

Reason: N9-G09 stays FAIL; N8-G19 is a recorded defect; N8-G20
is a trace gap; N8-G23 and N11-G22 stay BLOCKED; N11-G27/G28
stay NOT_RUN in the run record; N7 has 3 NOT_RUN gates. Report
the tallies exactly.

## 10. All metrics reproduced

- "All metrics were reproduced exactly."

Reason: N7 reproduced 40 of 42 SELECTED metrics; the two
joint-objective mismatches (joint_prior, joint_raw) are genuine
Phase 1 discrepancies, recorded not force-matched.

## 11. Dataset nonexistence

- "No fresh dataset exists (anywhere)."
- "No dataset could ever support D1."

Reason: N13 was a metadata/literature/rights feasibility review
of two candidates under locked criteria, not an exhaustive
systematic review. The decision is `BLOCKED_FRESH_CALIBRATION`:
no feasible resource verified among those reviewed.

## 12. Invented novelty

- Novelty claims for Wilks tolerance limits, conformal risk
  control, Learn-then-Test, or the Hoeffding inequality.
- "A new theorem" for any standard result.

Reason: these are standard results, correctly attributed in the
proofs document. The contribution is rigorous framework
development and characterisation of its limitations, not
successful superiority and not new standard theory.

## 13. Causal / contamination-free retrieval benefit

- "Open retrieval causally improves verification."
- "Retrieval is contamination-free."

Reason: the N6 retrieval comparison is unmatched and
descriptive (AUPRC 0.848 vs 0.634 on 88 pairs; the retrieval arm
had only 88/100 pairs — Gate 3 failed). Label it descriptive or
omit it from the core manuscript.

## 14. Threshold-zero utility as evidence for a useful safe policy

- "At threshold zero the utility is high, so a useful policy
  exists."

Reason: threshold-zero high utility comes with high risk (A81
MRV U 0.8642, risk 0.6543). It is not evidence for a useful SAFE
policy.
