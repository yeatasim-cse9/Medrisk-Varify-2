# N7 Final Report — Independent Reproducibility Audit and Statistical Correction

- Run ID: n7-20261208-190717-f6b933
- Date (UTC): 2026-12-08T19:51:53Z
- Source commit: 2e4e8ecd32d33333fb8a0577b509a2ab4e760519
- Protocol status: LOCKED
- GPU hours: 0.0 (CPU only)

## Reproduction (E6)

- Compared metrics matching the original aggregates: 40
- Legacy reproduction exit code: 0 (0 = all compared metrics matched)

## Corrected statistics (E7)

- Corrected analysis exit code: 0
- H1: REANALYSED (paired cluster bootstrap, MRV vs DeBERTa)
- H2 primary: NOT_RUN (cross-fitted primary H2 runs in N8)
- H2 fixed-split: REANALYSED (corrected paired nested bootstrap)
- H3a: REANALYSED if supported on both datasets (non-inferiority
  AND retention CI lower >= 0), else
  REANALYSED_OR_PARTIALLY_BLOCKED — see
  results/n7_h3a_corrected.csv (retention_leg, h3a_supported)
- Holm primary family: PENDING_N8

## Limitations

- The H2 primary endpoint is not established by N7 by design.
- The CI method (percentile) and the null-based p-value procedure
  (centered Hall bootstrap) are LOCKED (SAP 2026-12-08); legacy
  p-values are reported alongside only as historical records.
- Source-level leakage checks that the caches cannot support are
  recorded as NOT_VERIFIABLE_FROM_CACHE, not passed.
- N6 cache schemas were pending at preparation time; N6 reproduction
  is BLOCKED_SCHEMA_PENDING until the schemas are registered.

## Artifacts

- manifests/n7_summary.json, manifests/n7_quality_gates.json
- results/n7_reproduction_ledger.csv, results/n7_discrepancy_ledger.csv
- results/n7_h1_corrected.csv, results/n7_h2_fixedsplit_corrected.csv
- results/n7_e5_corrected.csv, results/n7_h3a_corrected.csv
- results/n7_hypothesis_reanalysis.csv
