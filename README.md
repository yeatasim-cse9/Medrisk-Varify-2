# MedRisk-Verify — Phase 2: Independent Audit, Root-Cause Analysis, and Sample-Size Theory

**Companion Repository for B.Sc. Thesis:**
*MedRisk-Verify: Evidence Conflict Verification and Risk Control for Medical LLMs*

| | |
| :--- | :--- |
| **Author** | Yeatasim Billah, Roll 22CSE052 |
| **Supervisor** | Dr. Tania Islam, Assistant Professor, Department of Computer Science and Engineering, University of Barishal |
| **Primary Repository (Phase 1, N0–N8)** | [`yeatasim-cse9/medrisk-verify`](https://github.com/yeatasim-cse9/medrisk-verify) |
| **Status** | Audit, Proofs, and Verification Complete and Frozen (`N7–N14`, CPU-Only, `0.000` GPU-h) |

## Overview

This companion repository houses the independent reproducibility audit, cross-fitted certification diagnostics, formal finite-sample mathematical proofs (Theorems A–D), and external dataset feasibility screening for the **MedRisk-Verify** B.Sc. thesis. All stages (`N7` through `N14`) execute entirely on CPU (`0.000` additional Kaggle GPU quota-hours) using the frozen Phase 1 outputs from [`yeatasim-cse9/medrisk-verify`](https://github.com/yeatasim-cse9/medrisk-verify), leaving all primary experimental artifacts untouched.

## Key Scientific Contributions

- **Independent Reproduction & Statistical Audit (`N7`, `N14`):** Independently reproduces the Phase 1 metric tables and statistical tests, verified by **297 passing automated unit tests** (`tests/`) and **8/8 synthetic checks**, culminating in the frozen scientific audit (`docs/N14_FINAL_REPORT.md`, run `n14-20261210-035456-ec919c`, status `READY_FOR_N15_WITH_LIMITATIONS`).
- **3-Fold Cross-Fitted Certification & Root-Cause Analysis (`N8`, `N9`):** Evaluates pooled cluster-level conformal risk control under 3-fold cross-fitting over the 81 HealthContradict question-clusters and decomposes threshold behavior (`n9_threshold_decomposition.csv`, `n9_tail_attribution.csv`) to explain why finite-sample retention collapses at $n = 54$ calibration clusters per fold.
- **Formal Finite-Sample Proofs & Prospective Power Theory (`N11`):** Proves Theorems A–D (`docs/N11_MATHEMATICAL_PROOFS.md`) for exact order-statistic risk certification ($P_{\text{cal}}(R(t_{\text{cert}}) > \alpha) \le B(k; n, \alpha) \le \delta$), establishing exact minimum cluster counts ($n$ vs. $k$) and prospective calibration sample-size plans (`docs/N11_PROSPECTIVE_CALIBRATION_PLAN.md`) for future medical LLM risk-control benchmarks.
- **External Dataset Feasibility Screening (`N13`):** Documents metadata and licensing screening of candidate fresh-calibration datasets (`docs/N13_DATASET_FEASIBILITY.md`), confirming that no public dataset currently satisfies the required `S/C/X/I` conflict-state mapping and open licensing without new annotation.

## Pipeline Summary (N7–N14, Frozen)

| Stage | Script | Compute | Status | Key Outputs |
| :--- | :--- | ---: | :--- | :--- |
| `N7` | `scripts/07_reproducibility_and_stats.py` | 0.000 GPU-h (CPU) | DONE | `manifests/n7_summary.json`, `results/n7_*.csv`, `figures/fig_n7_*.pdf` |
| `N8` | `scripts/08_crossfit_certification.py` | 0.000 GPU-h (CPU) | DONE | `manifests/n8/`, `results/n8/`, `tables/n8/n8_results.tex`, `figures/n8/` |
| `N9` | `scripts/09_root_cause_and_refinement.py` | 0.000 GPU-h (CPU) | DONE | `manifests/n9/`, `results/n9/`, `tables/n9/n9_results.tex`, `figures/n9/` |
| `N11` | `scripts/11_mathematical_design_refinement.py` | 0.000 GPU-h (CPU) | DONE | `docs/N11_MATHEMATICAL_PROOFS.md`, `results/n11/`, `tables/n11/`, `figures/n11/` |
| `N13` | Metadata & licensing review (no code run) | 0.000 GPU-h | DONE | `docs/N13_DATASET_FEASIBILITY.md`, `results/n13/` |
| `N14` | `scripts/14_final_scientific_audit.py` | 0.000 GPU-h (CPU) | DONE | `docs/N14_FINAL_REPORT.md`, `results/n14/`, `tables/n14/` |

## Repository Structure

```text
Medrisk-Varify-2/
├── README.md                       # Companion repository overview
├── CHECKPOINT.md                   # Frozen execution checkpoint (N7–N14)
├── DATA_LICENSING.md               # Public dataset licensing and non-redistribution rules
├── KAGGLE_SETUP.md                 # CPU reproducibility environment setup
├── PROTOCOL_AMENDMENTS.md          # Formal protocol amendment log
├── REPRODUCIBILITY.md              # Frozen configs, manifests, and deterministic seeds
├── STATISTICAL_ANALYSIS_PLAN.md    # Preregistered statistical analysis plan
├── requirements.txt                # Pinned Python dependencies
├── configs/                        # Frozen JSON configs (n7, n8, n9, n11, n14)
├── docs/                           # Mathematical proofs, metric definitions, and audit reports
├── scripts/                        # Modular audit, cross-fit, and theory scripts (00, 07–14)
├── utils/                          # Core certification, bootstrap, multiplicity, and theory modules
├── tests/                          # 297 automated pytest unit and regression tests
├── manifests/                      # SHA-256 verified run, config, and environment manifests
├── results/                        # Frozen aggregate CSVs and evidence ledgers
├── tables/                         # LaTeX tables generated from verified aggregates
└── figures/                        # Publication-grade vector PDF figures (N7, N8, N9, N11)
```

## Verification & Testing

All analytical code, exact binomial order-statistic bounds, and aggregate integrity checks are verified by the automated test suite:

```bash
pip install -r requirements.txt
pytest -q
```

## Data Governance and Licensing

This repository redistributes **zero** raw or modified datasets. All experiments rely exclusively on public datasets under their original terms (`DATA_LICENSING.md`), and `.gitignore` excludes raw data and model caches. Only reproducible code, unit tests, aggregate CSV/LaTeX tables, SHA-256 manifests, and vector figures are committed.
