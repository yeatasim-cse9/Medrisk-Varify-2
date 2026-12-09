# N8 Errata — Coverage Correction and Calibration-Count Naming

**Date: 2026-12-09**
**Status: DATED ADDENDUM to the N8 final report (`docs/N8_FINAL_REPORT.md`).**
**Scope: reporting correction only. No N8 result is re-estimated, no N8 historical
file is changed, and no N8 run is re-executed.**

This erratum corrects two defects found by review of the N8 source
(`utils/crossfit.py`, `utils/multiplicity.py`) and the N8 artifacts on GitHub main
(run `n8-20261209-091500-v1`, artifact commit `cc27978`, full SHA
`cc27978031c78a2f0b8ce8d76ed12d3f3a859a64`). The corrected values below were verified
against the raw artifact CSVs on GitHub main on 2026-12-09:

- `results/n8/n8-20261209-091500-v1/n8_fold_results.csv`
- `results/n8/n8-20261209-091500-v1/n8_pooled_results.csv`

**N8 historical files are immutable.** The defective values remain in the original
N8 files as published. Corrected values live under `results/n9/` (N9 correction
namespace, e.g. `n8_pooled_results_corrected.csv`) and in this erratum. Any later
manuscript, table or figure must use the corrected values below and cite this erratum.

## 1. The coverage defect

### 1.1 What was wrong

`utils/crossfit.py` lines 479 and 548 computed:

```python
coverage = acc_s / sup_tot
```

i.e. accepted supported items divided by total supported items. That quantity is
**supported-item retention**, not coverage. The defect affects both the fold rows
and the pooled rows of the N8 results, and every table, plot and textual use derived
from them (including `docs/N8_FINAL_REPORT.md` §5, where the "Coverage" column
repeats the mean-U values, and `tables/n8/n8-20261209-091500-v1/n8_results.tex`).

### 1.2 Corrected definition

```python
mean_U = mean(cluster_U for eligible_for_U_clusters)
supported_item_retention = accepted_S / total_S if total_S else None
coverage = total_accepted / total_items if total_items else None
item_false_acceptance = accepted_nonS / total_nonS if total_nonS else None
accepted_set_unsupported_fraction = accepted_nonS / total_accepted if total_accepted else None
```

Coverage is total accepted items over total items. Supported-item retention and
cluster mean U are kept as distinct columns. For HC each cluster has two S items, so
item S retention equals cluster mean U; this equality is not generally true on
native data. **Never reuse coverage as an alias for U.**

### 1.3 Corrected values — verified against the N8 CSVs

Every corrected value below is arithmetic on counts taken directly from the cited
CSV rows (`total_accepted` / `total_items`). The defective value shown is the
`coverage` column as published in that CSV (which equals supported-item retention /
mean U in these rows).

**Pooled (from `n8_pooled_results.csv`):**

| Design | Policy | Defective coverage (as published) | Corrected coverage | Counts |
|---|---|---:|---:|---|
| A81 | MRV | 0.0370370370 (6/162) | **0.0148148148** | 12 / 810 |
| A81 | simple | 0.0370370370 (6/162) | **0.0148148148** | 12 / 810 |
| B61 | MRV | 0.0327868852 (4/122) | **0.0163934426** | 10 / 610 |
| B61 | simple | 0.0327868852 (4/122) | **0.0163934426** | 10 / 610 |

**Fold 0 (from `n8_fold_results.csv` — the only folds with any acceptance):**

| Design | Fold | Policy | Defective coverage (as published) | Corrected coverage | Counts |
|---|---|---:|---:|---:|---|
| A81 | 0 | MRV | 0.1111111111 (6/54) | **0.0444444444** | 12 / 270 |
| A81 | 0 | simple | 0.1111111111 (6/54) | **0.0444444444** | 12 / 270 |
| B61 | 0 | MRV | 0.0952380952 (4/42) | **0.0476190476** | 10 / 210 |
| B61 | 0 | simple | 0.0952380952 (4/42) | **0.0476190476** | 10 / 210 |

**All other folds (A81 folds 1–2, B61 folds 1–2, both policies):**

| Design | Fold | Corrected coverage | Counts |
|---|---|---:|---|
| A81 | 1 | **0.0** | 0 / 270 |
| A81 | 2 | **0.0** | 0 / 270 |
| B61 | 1 | **0.0** | 0 / 200 |
| B61 | 2 | **0.0** | 0 / 200 |

The defective coverage in those rows is also 0.0 (0 accepted), so the defect is
numerically invisible there — the error only changes fold 0 and the pooled rows.

### 1.4 What does NOT change

- **Mean U, risk, item false acceptance and the accepted-set unsupported fraction are
  unaffected.** They were computed from the correct counts: pooled A81 U 0.037037
  (6/162), risk 0.012346 (1/81); B61 U 0.032787 (4/122), risk 0.016393 (1/61);
  item false acceptance A81 0.009259, B61 0.012295; accepted-set unsupported fraction
  A81 0.5, B61 0.6. Fold mean U (A81 [0.111111, 0.0, 0.0]; B61 [0.095238, 0.0, 0.0]),
  thresholds (λ_crc, λ_cert, λ_final), k, binomial CDFs, bootstrap diagnostics, H2
  (p = NA, NOT established), H3a joint p-values (SciFact 0.2977, HealthFC 0.0105) and
  the Holm status (PENDING_N8) are all unchanged.
- **No conclusion changes.** The corrected coverage values are smaller than the
  defective ones, which only strengthens the N8 finding that retained utility is
  minimal; the headline (paired difference 0.0, H2 not established) is untouched.
  The published counts suffice to correct this reporting defect without a full
  rerun; N9 validates the correction against private replay (protocol §5.1).

### 1.5 Fix required in code (N9, not in N8)

Fix both the fold and pooled code paths in `utils/crossfit.py` (lines 479 and 548),
check all tables, plots and textual uses, and regenerate only the affected artifacts
under the N9 correction namespace (e.g. `n8_pooled_results_corrected.csv`); preserve
original run bytes. Add a regression test with unequal support prevalence and
separate values for all three metrics (mean U, supported-item retention, coverage),
so the three can never again coincide silently (protocol §5.1, tests T9-09–T9-11).

## 2. Calibration-count naming note

`utils/crossfit.py::calibrate_and_validate` returns `cal_any_error_count = above_crc`
(line 180) — the count of calibration clusters whose Z exceeds λ_crc. The name does
not say which threshold it counts against. N9 renames and splits it:

- `cal_any_error_count_crc` = #{calibration clusters with Z > λ_crc}. **N8 values,
  verified against `n8_fold_results.csv`: A81 = 4, B61 = 3 in every fold** (all three
  folds of each design, both policies).
- `cal_any_error_count_final` = #{calibration clusters with Z > λ_final}. **k = 0
  rule: for k = 0 and strict >, final calibration exceedances MUST be zero**,
  because λ_final = max calibration Z at k = 0. (N8 has k = 0 in every fold.)
- `cal_any_error_count_cert` = #{calibration clusters with Z > λ_cert}.

CRC exceedances may be nonzero (N8 A81 4, B61 3); do not change thresholds solely to
repair a label. The naming correction does not change any N8 threshold, count or
conclusion.

## 3. Report-sentence addendum

The N8 final report §5 contains the sentence:

> 'No fold shows a nontrivial certified policy with positive retained utility for either policy'

That sentence is inconsistent with the report's own fold table: fold 0 in both
designs has feasible thresholds (λ_final 0.821432 / 0.860765, below 1) and positive
observed U (A81 0.111111, B61 0.095238) for both policies. It is replaced, in this
dated addendum, by the following sentence (verbatim):

> 'Both policies retain some supported items in fold 0 only; neither exhibits an advantage or positive utility in every fold.'

The true claim is "no MRV advantage": the only positive U (fold 0 in both designs)
is identical for MRV and simple (paired difference 0.0), so there is no MRV advantage
to certify. The original sentence remains in the N8 report as published history; this
addendum is the correction of record.

## 4. Verification log (2026-12-09)

Checked against the raw GitHub CSVs
(`https://raw.githubusercontent.com/yeatasim-cse9/Medrisk-Varify-2/main/results/n8/n8-20261209-091500-v1/`):

| Value checked | Source row(s) | Result |
|---|---|---|
| Pooled A81 coverage 12/810 = 0.0148148148 | `n8_pooled_results.csv`, A81 mrv + simple rows (`total_accepted` 12, `total_items` 810; published `coverage` 0.0370370370) | ✓ confirmed |
| Pooled B61 coverage 10/610 = 0.0163934426 | `n8_pooled_results.csv`, B61 mrv + simple rows (`total_accepted` 10, `total_items` 610; published `coverage` 0.0327868852) | ✓ confirmed |
| Fold 0 A81 coverage 12/270 = 0.0444444444 | `n8_fold_results.csv`, A81 fold 0 mrv + simple (`total_accepted` 12, `total_items` 270; published `coverage` 0.1111111111) | ✓ confirmed |
| Fold 0 B61 coverage 10/210 = 0.0476190476 | `n8_fold_results.csv`, B61 fold 0 mrv + simple (`total_accepted` 10, `total_items` 210; published `coverage` 0.0952380952) | ✓ confirmed |
| All other folds coverage 0.0 (0 accepted) | `n8_fold_results.csv`, A81 folds 1–2 (`total_accepted` 0, `total_items` 270), B61 folds 1–2 (`total_accepted` 0, `total_items` 200), both policies | ✓ confirmed |
| Calibration counts A81 = 4, B61 = 3 every fold | `n8_fold_results.csv`, `cal_any_error_count` column, all 12 rows (A81: 4, 4, 4; B61: 3, 3, 3) | ✓ confirmed |
| Defective coverage equals supported-item retention in the affected rows | Published `coverage` equals `supported_accepted / supported_total` in every nonzero row (e.g. fold 0 A81 6/54 = 0.111111; pooled A81 6/162 = 0.037037) | ✓ confirmed |
| Unaffected quantities (U, risk, item FA, unsupported fraction, thresholds) | Same CSV rows: `mean_U`, `risk`, `item_false_acceptance`, `accepted_set_unsupported_fraction`, `lambda_crc`, `lambda_cert`, `lambda_final` match `docs/N8_FINAL_REPORT.md` §5 | ✓ confirmed |

All six values named in the task brief (pooled A81 12/810, pooled B61 10/610, fold 0
A81 12/270, fold 0 B61 10/210, all other folds 0.0) verified against the raw GitHub
CSVs. No value in this erratum rests on the local copy or on memory.
