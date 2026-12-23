# MedRisk-Verify — Phase 2

**Counterfactual Evidence Verification with Qualifier-Aware Conflict Modeling
and Cluster-Level Conformal Risk Control for Medical LLMs**

![Python](https://img.shields.io/badge/Python-3.13-blue)
![Status](https://img.shields.io/badge/status-audit%20complete%20with%20limitations-orange)
![Data](https://img.shields.io/badge/data-public%20%C2%B7%20aggregate--only-green)
![Institution](https://img.shields.io/badge/University%20of%20Barishal-CSE-lightgrey)

Phase 2 is the diagnostic and audit programme that follows the primary
MedRisk-Verify thesis study. It re-examines the Phase 1 evidence under
stricter statistical designs — cross-fitted certification, root-cause
analysis of the risk-control bottleneck, a prospective design study, and a
final independent reproducibility audit — and records, without
embellishment, which conclusions survive that scrutiny and which do not.

| | |
|---|---|
| **Author** | Yeatasim Billah (Roll 22CSE052) |
| **Supervisor** | Dr. Tania Islam |
| **Institution** | Department of Computer Science and Engineering, University of Barishal |
| **Phase 1 repository** | [yeatasim-cse9/medrisk-verify](https://github.com/yeatasim-cse9/medrisk-verify) |
| **Documentation index** | [docs/INDEX.md](docs/INDEX.md) |

---

## Overview

MedRisk-Verify verifies medical claims made by large language models
against retrieved evidence. Evidence is segmented into windows, scored by a
compact instruction-tuned model (Qwen2.5-1.5B-Instruct) with empty-context
prior subtraction, weighted by qualifier awareness (population, dosage,
and scope conditions attached to a claim), and tested counterfactually:
if removing or reversing a piece of evidence changes the verdict, that
evidence is treated as causally load-bearing. The system returns one of
four verdicts — **Supported (S)**, **Contradicted (C)**, **Conflicted
(X)**, or **Insufficient evidence (I)** — and a cluster-level conformal
risk-control layer decides which supported answers may be released under a
pre-specified error budget (α = 0.10).

Phase 1 established the method and its primary evaluation. Phase 2 asks
the harder questions: do the results reproduce exactly, does the
risk-control guarantee hold under cross-fitting, why is the certified
release rate so low, and what would a properly powered prospective study
require?

## Research questions and hypothesis status

Results are reported as they stand. Two of the three primary hypotheses
are **not established**; identifying that, and explaining why, is a
central outcome of this phase.

| Hypothesis | Statement | Status |
|---|---|---|
| **H1** | Qualifier-aware conflict modelling improves verification accuracy over a strong encoder baseline (DeBERTa). | **Not established.** Difference +0.0441 Macro-F1, 95% CI [−0.063, 0.150], p = 0.4129. The direction is favourable; the evidence is not decisive. |
| **H2** | Cluster-level conformal risk control releases a useful fraction of answers while keeping the released-error rate within budget. | **Not established.** Under 3-fold cross-fitting the certified release utility is very low (pooled U = 0.037 and 0.033 under the two designs) and identical to a simple release rule (paired difference exactly 0.0). |
| **H3a** | The method transfers to external medical claim-verification datasets (SciFact, HealthFC). | **Partially supported.** SciFact: Macro-F1 0.648 vs. 0.534 for the baseline — the strongest result in the programme and the only contrast surviving Holm correction. HealthFC transfer is descriptive. |

## Experiment map

Each stage was specified in a written protocol before execution and is
reported in full, including negative and blocked outcomes.

| Stage | Purpose | Outcome | Report |
|---|---|---|---|
| **N7** | Independent reproduction and statistical re-analysis of Phase 1 results | 40 of 42 selected metrics reproduced exactly; 2 genuine discrepancies preserved and documented | [N7_FINAL_REPORT.md](docs/N7_FINAL_REPORT.md) |
| **N8** | 3-fold cross-fitted certification of the risk-control layer | H2 not established; certified release utility near zero under both designs | [N8_FINAL_REPORT.md](docs/N8_FINAL_REPORT.md) |
| **N9** | Root-cause analysis of the certification bottleneck | Bottleneck identified: the verdict gate binds at every operating threshold, so almost no answer can be certified; design refinement recommended, no candidate approved | [N9_FINAL_REPORT.md](docs/N9_FINAL_REPORT.md) |
| **N11** | Mathematical design refinement and prospective study design | Prospective design (D1) specified and ready for review; **not executed** — it requires fresh calibration data | [N11_FINAL_REPORT.md](docs/N11_FINAL_REPORT.md) |
| **N13** | Feasibility review for a fresh calibration dataset | **Blocked:** no feasible public dataset met the locked criteria; empirical expansion stopped | [N13_DATASET_FEASIBILITY.md](docs/N13_DATASET_FEASIBILITY.md) |
| **N14** | Final independent reproducibility and scientific audit; evidence freeze | Audit complete **with limitations**; evidence base frozen for manuscript preparation | [N14_FINAL_REPORT.md](docs/N14_FINAL_REPORT.md) |

Supporting documents — protocols, metric definitions, statistical
analysis plans, and mathematical proofs — are indexed in
[docs/INDEX.md](docs/INDEX.md).

## Key findings

1. **Transfer is the strongest evidence.** On SciFact the method exceeds
   the baseline by roughly 0.11 Macro-F1, and this contrast survives
   multiplicity correction.
2. **The risk-control layer is too strict to be useful as configured.**
   The final maximum-threshold rule reduces certified release from about
   34% (conformal layer alone) to about 3%; the verdict gate, not the
   scorer, is the binding constraint.
3. **Ablations confirm the components matter.** Removing persistence or
   replacing the soft gate with a hard gate degrades performance clearly;
   qualifier modelling contributes a smaller, positive effect.
4. **Evidence quantity can hurt.** Under window-matched stress controls,
   Macro-F1 falls from 0.575 to 0.383–0.443 as window counts grow — a
   window-count artefact identified by the study itself.
5. **Honest negatives are preserved.** Discrepant metrics, blocked
   stages, and unexecuted designs are documented rather than removed.

## Repository structure

```text
.
├── configs/        Frozen per-stage configuration (JSON)
├── docs/           Protocols, final reports, metric definitions, proofs
├── figures/        Publication figures (PDF)
├── manifests/      Run manifests: seeds, hashes, environment, provenance
├── results/        Aggregate result tables (CSV) — no item-level data
├── scripts/        Stage entry points (07, 08, 09, 11, 14)
├── tables/         Manuscript-ready tables (LaTeX)
├── tests/          Unit and regression tests (pytest)
└── utils/          Shared library: metrics, certification, bootstrap, audit
```

## Reproducibility

The analysis stack is deliberately lightweight: NumPy, pandas, SciPy,
scikit-learn, matplotlib, and pytest (see
[requirements.txt](requirements.txt)). No model weights are required to
reproduce the Phase 2 analyses, which operate on frozen aggregate
artifacts.

```bash
git clone https://github.com/yeatasim-cse9/Medrisk-Varify-2.git
cd Medrisk-Varify-2
pip install -r requirements.txt
python -m pytest tests/ -q
```

Random seeds are fixed (20261207) and recorded, together with package
versions and artifact hashes, in [manifests/](manifests/). Stage
protocols in [docs/](docs/) define each analysis before execution, and
[REPRODUCIBILITY.md](REPRODUCIBILITY.md) describes the recording rules
every run follows. Exact reproduction commands for the final audit are in
[docs/N14_REPRODUCTION_COMMANDS.md](docs/N14_REPRODUCTION_COMMANDS.md).

## Data and licensing

All datasets used in this programme are public research datasets
(HealthContradict, SciFact, HealthFC, MedHallu). **No dataset content is
redistributed in this repository**: published artifacts are aggregate
statistics only — no item-level text, scores, or cluster identifiers.
HealthContradict is used for non-commercial academic research with the
author's and supervisor's approval recorded in
[DATA_LICENSING.md](DATA_LICENSING.md). No licence is granted for the
code or artifacts in this repository beyond viewing and citation for
academic purposes; please contact the author for any other use.

## Limitations

- H1 and H2 are not established; the certified release rate is too low
  for practical deployment in its current form.
- The prospective design (N11/D1) has not been executed, and no feasible
  fresh calibration dataset was found (N13), so the risk-control claims
  rest on retrospective and cross-fitted analyses.
- Phase 2 reuses Phase 1 evaluation data for diagnostics; it is not an
  independent confirmatory study.
- This is a research system. It is **not a clinical decision-support
  tool** and must not be used for patient care.

## Future work

- Execute the prospective calibration design (D1) when a suitable fresh
  dataset becomes available.
- Redesign the release rule so the verdict gate no longer binds at every
  operating threshold, then re-certify under cross-fitting.
- Evaluate larger scorer models (e.g. 7B class) to separate scorer
  quality from risk-control effects.
- Address the window-count artefact through evidence selection rather
  than evidence accumulation.

## Citation

```bibtex
@misc{billah2026medriskverify2,
  author       = {Billah, Yeatasim},
  title        = {{MedRisk-Verify} Phase 2: Diagnostic Evaluation and
                  Independent Audit of Counterfactual Evidence
                  Verification for Medical {LLMs}},
  year         = {2026},
  institution  = {Department of Computer Science and Engineering,
                  University of Barishal},
  note         = {Supervisor: Dr. Tania Islam. Phase 1:
                  https://github.com/yeatasim-cse9/medrisk-verify},
  howpublished = {\url{https://github.com/yeatasim-cse9/Medrisk-Varify-2}}
}
```

A machine-readable citation is provided in [CITATION.cff](CITATION.cff).

## Acknowledgements

Supervised by Dr. Tania Islam, Department of Computer Science and
Engineering, University of Barishal. The HealthContradict dataset is used
with the approval of its author, Boya Zhang, and the supervisor.
