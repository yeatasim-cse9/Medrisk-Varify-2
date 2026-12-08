# Medrisk-Varify-2 — Reproducibility

How a run in this repo must be recorded so that it can be re-run and
checked later. These rules apply from N00-B onward; a run that does
not leave these artifacts is not a verified run.

## Frozen configs

- Every experiment script takes its configuration from a frozen
  source committed to the repo before the run (script constants or a
  `configs/` file). No untracked, uncommitted, or hand-edited-on-
  Kaggle configuration counts as frozen.
- The winning / frozen configuration is written into the run's
  manifest (`manifests/*.json`) and into `CHECKPOINT.md`; later
  scripts read it from there, never from memory.

## Manifests

- Every script writes a JSON manifest with: script name and git
  commit, frozen config, random seeds, dataset versions / checksums,
  item counts, gate results, and GPU-hours used.
- Manifests contain hashes, IDs, and numbers only — never raw
  dataset text (see `DATA_LICENSING.md`).
- Manifests are pushed to the repo on every run; large result files
  go to GitHub Releases under versioned names.

## Seeds and versions

- Random seeds are fixed in the script and recorded in the manifest.
- Model identifiers (name + revision where applicable), package
  versions, and dataset checksums are recorded in the manifest so a
  later re-run can be compared exactly.

## Versioned release assets

- Release assets are immutable: `upload_release_asset()` never
  deletes an existing asset. On a name collision it uploads under
  `{stem}-{UTC YYYYMMDD-HHMMSS}{suffix}` and returns that final
  name, so a re-run can never destroy a previously published
  artifact. Always cite the exact asset name (with its timestamp)
  when referring to a result.

## Checkpoint-first rule

- Before giving code or a next step, read `CHECKPOINT.md` to verify
  which steps are `[DONE]`, `[RUNNING]`, or `[NEXT]`. Scripts update
  `CHECKPOINT.md` themselves (`update_checkpoint()`) and push it
  (`git_push_outputs()`), so the file on GitHub is the live state.

## Never trust a label alone

- Never trust Kaggle's "Successful" label alone — always check the
  script's own log lines and the manifest it wrote. (Phase 1: a run
  Kaggle labelled "Successful" had in fact crashed.)

## GPU budget

- The 40 quota-hour cap is shared with phase 1 (phase 1 used
  4.423 / 40 h; 35.577 h nominal remaining). Every run records its
  GPU-hours in its manifest and in `CHECKPOINT.md`, to 3 decimals.
