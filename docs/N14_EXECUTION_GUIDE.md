# N14 — Execution Guide

Final Independent Reproducibility, Scientific Audit and Evidence Freeze.
Protocol: `docs/N14_PROTOCOL.md` (verbatim, Revision 1, DRAFT).
Config: `configs/n14_config.json` (DRAFT_PENDING_APPROVAL until lock).

## What this audit is

An audit of the EXISTING study only. No new external evaluation,
training, candidate selection, threshold tuning, GPU inference,
human annotation, or data acquisition. No model is invoked anywhere
in `scripts/14_final_scientific_audit.py`. CPU only, GPU = 0.

Review baseline: V2 HEAD `038c2f12fcebef7e175d77caf6b56d01f510e749`.
Phase 1 frozen commit: `2e4e8ecd32d33333fb8a0577b509a2ab4e760519`.

## Commands

```bash
# Full test suite (all stages; N14 tests are tests/test_n14_audit.py)
python -m pytest -q

# Selftest: pytest + synthetic checks, outputs to a TEMP directory.
# Never rewrites repo-root evidence CSVs (N11 T11-61 lesson).
python scripts/14_final_scientific_audit.py --selftest \
    --config configs/n14_config.json

# Dry run: validate config/sources, report planned work. Exit 0
# while DRAFT. No network, no execution, no secrets required.
python scripts/14_final_scientific_audit.py --dry_run \
    --config configs/n14_config.json

# Only after scope is LOCKED (expected_run_id set, lock_hash set,
# allow_push fixed at lock — flipping it later changes the config
# fingerprint and publish will refuse):
python scripts/14_final_scientific_audit.py --audit_only \
    --config configs/n14_config.json --run_id <locked_run_id>

python scripts/14_final_scientific_audit.py --full_audit \
    --config configs/n14_config.json --run_id <locked_run_id> \
    --no_push --no_telegram

# Review evidence, gates and final decision before publishing;
# requires allow_push=true at lock.
python scripts/14_final_scientific_audit.py --publish_verified \
    --config configs/n14_config.json --run_id <locked_run_id>
```

Each mode checks the config fingerprint and input identity.
Resume only if run ID, exact source hashes and config are
unchanged, with per-work-package status:

```bash
python scripts/14_final_scientific_audit.py --resume \
    --config configs/n14_config.json --run_id <locked_run_id>
```

## What each gate needs

| Gate | Needs (evidence) |
|---|---|
| G01 | Config destination `yeatasim-cse9/Medrisk-Varify-2`; V2-only secrets; Phase 1 clone push disabled. |
| G02 | LOCKED config with all scope flags false (no new data / inference / GPU / candidate / test tuning / public item data). |
| G03 | Permissions + data boundaries in the leakage/licensing audit (`n14_leakage_licensing_audit.csv`). |
| G04 | Every pinned source fetched + SHA-256 verified at the baseline; missing files classified, never substituted. |
| G05 | Artifact inventory (`n14_artifact_inventory.csv`) with counts + method per file. |
| G06 | N11 32-blob tree vs 30-entry manifest reconciled (manifest itself + run-state JSON hashed separately). |
| G07 | N7 reproduction scope 40/42 selected metrics; the 2 joint-objective mismatches preserved. |
| G08 | Dataset counts / cluster unit / split lineage from the hash-verified caches. |
| G09 | Bounded cache replay executed (or BLOCKED with reason when caches are absent, e.g. on Kaggle). |
| G10 | A81/B61 designs + DEV selection overlap described correctly. |
| G11 | Pooled U/risk/coverage re-executed from cache, exact match to N9 corrected CSVs. |
| G12 | Fold thresholds + CRC/final exceedance counts verified. |
| G13 | Bootstrap diagnostic scope explicit; historical per-replicate trace gap recorded (code verification only). |
| G14 | H1 scope + X2/paired limitations preserved. |
| G15 | H2 formal p NA; zero gain stated as the finding. |
| G16 | H3a primary/secondary labels, nominal IUT max, margin -0.02. |
| G17 | H3b/MedHallu ties + N6 REPORTED_ONLY limits. |
| G18 | Holm incomplete; historical power BLOCKED. |
| G19 | N9 ranking, threshold bottleneck, gate redundancy, pair denominators. |
| G20 | Exact binomial feasibility + Hoeffding recomputed; theorem assumptions checked. |
| G21 | Synthetic vs empirical scope; D1 prospective only. |
| G22 | N13 metadata-only stop + non-exhaustive search limitation. |
| G23 | Historical N9-G09 FAIL, N8-G19 defect, N8-G20 trace gap, N8-G23 BLOCKED, N11-G22 BLOCKED, N11-G27/G28 NOT_RUN in run record — all preserved. |
| G24 | Leakage limitations + N9 fold-manifest ID-exposure disposition explicit. |
| G25 | Every manuscript-critical claim mapped to evidence or excluded (`n14_claim_evidence_ledger.csv`). |
| G26 | Figures/tables use corrected definitions, uncertainty labels, provenance; superseded N8 figures marked. |
| G27 | Test counts + skip/failure evidence recorded (Kaggle's 33 known skips recorded with reasons). |
| G28 | Forbidden-content scan clean on every public output; aggregate-only. |
| G29 | CPU-only actual usage (GPU 0.0 h) + deterministic replay evidence. |
| G30 | Final decision + omissions + blockers + limitations recorded. |
| G31 | (Conditional publish) Remote hash/readback verified after push. |
| G32 | (Conditional publish) Checkpoint actually inserted + Telegram status recorded. |

Decision logic (§14): `READY_FOR_N15_WITH_LIMITATIONS` only when
every critical gate passes, residual limitations are disclosed, and
every unsupported claim is excluded. `AUDIT_BLOCKED_CRITICAL_EVIDENCE`
when material contradictions remain. `AUDIT_IMPLEMENTATION_BLOCKED`
when software/access prevents essential checks. **Never emit READY
with unresolved critical claims (T14-36).**

## Publish preflight

Before `--publish_verified`, the script checks, in order:

1. Protocol LOCKED, `allow_push=true`.
2. Run state exists, run ID matches, config fingerprint matches
   the run-time fingerprint.
3. Run decision is `READY_FOR_N15_WITH_LIMITATIONS`.
4. Every artifact in `n14_artifact_manifest.json` verifies by
   SHA-256 + size; the manifest itself and the run-state JSON are
   verified against the freeze record.
5. Forbidden-content scan over every publish candidate (no item
   scores, cluster IDs, question/source identifiers, secrets).
6. Push via `utils/automation.py:git_push_outputs` (allow-list
   enforced; stash-around-rebase fix from N11 so a dirty worktree
   cannot break publish).
7. Checkpoint row inserted functionally (`update_checkpoint`,
   step `N14`).
8. Telegram notice sent (V2 secrets only). Telegram failure is
   separate; no fabricated confirmation. Receipt is user
   confirmation only.

Post-publication, `n14_publication_closure.json` records the
remote readback + checkpoint + Telegram status separately from
the run-time gate manifest (G31/G32 stay NOT_RUN in the run
record until actual verification).

## Cache replay on Kaggle vs locally

- Locally: the five Phase 1 prediction caches are read from
  `~/workspace/.n7-work/phase1_cache/` and hash-verified against
  the pinned SHA-256 values (protocol §8).
- On Kaggle: caches are acquired from the public Phase 1 GitHub
  releases (N7 pattern: `utils/cache_validation.py`,
  `download_release_file` + SHA-256 verification) into the
  private work directory. They are NEVER uploaded to the public
  V2 repo, a public release, or a public notebook output.
- If caches are absent, replay is BLOCKED with the reason and the
  audit continues; it does not fail the whole audit.
- `m1_7b_scores.parquet` and `n6_scores.parquet` remain
  BLOCKED_SCHEMA_PENDING; N6 claims stay REPORTED_ONLY.

## Outputs

Run directories: `manifests/n14/<run_id>/`,
`results/n14/<run_id>/`, `tables/n14/<run_id>/` (figures only if
a corrected replacement is needed — none is required by default).

Drafts for pre-lock review live under `results/n14/draft/`; they
are generated by the same content builders the script uses at
`--full_audit` time and are NOT the authoritative outputs.

## Failure modes

- `--full_audit` / `--publish_verified` while DRAFT: refused,
  exit 2. There is no override path.
- Config fingerprint changed since the run: publish and resume
  refuse. Re-lock (new run ID) is the only path, as in N11.
- Selftest failures: `--full_audit` still runs but records the
  failures as unresolved critical claims; the decision cannot be
  READY.
- Secret-bearing logs: `_redact()` in `utils/automation.py`;
  never print secret values. A failure message must not contain
  raw material.
