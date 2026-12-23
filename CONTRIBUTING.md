# Contributing

MedRisk-Verify Phase 2 is a university thesis research repository. The
evidence base is **frozen**: results, manifests, tables, and stage
reports record what was actually run and must not be edited to change
conclusions.

## What is welcome

- Bug reports in the analysis code (`utils/`, `scripts/`, `tests/`)
  with a minimal reproduction.
- Documentation corrections (typos, broken links, unclear definitions).
- Questions about the methodology, statistical design, or
  reproducibility of a specific stage.

## Ground rules

1. **Do not modify frozen evidence.** Files under `results/`,
   `manifests/`, and `tables/`, and the final reports in `docs/`, are
   the audited record. Corrections go through an errata document, as in
   [docs/N8_ERRATA.md](docs/N8_ERRATA.md).
2. **No dataset content.** Never commit item-level dataset text, scores,
   or identifiers. Published artifacts are aggregate-only; see
   [DATA_LICENSING.md](DATA_LICENSING.md).
3. **Protocol first.** Any new analysis needs a written protocol in
   `docs/` before execution, following the existing stage format.
4. **Tests must pass.** Run `python -m pytest tests/ -q` before
   proposing a change, and add tests for new code.
5. **Honest reporting.** Negative, blocked, and inconclusive outcomes
   are reported as they stand. Claims listed in
   [docs/N14_FORBIDDEN_CLAIMS.md](docs/N14_FORBIDDEN_CLAIMS.md) must not
   be introduced.

## Licensing

No licence is granted for the code or artifacts in this repository
beyond viewing and citation for academic purposes. Please contact the
author (Yeatasim Billah, University of Barishal) for any other use.
