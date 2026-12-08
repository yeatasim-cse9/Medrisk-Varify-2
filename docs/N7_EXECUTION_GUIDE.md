# N7 Execution Guide — Step-by-Step Reproducible Instructions

**Status: DRAFT — execution is blocked until N00-B passes and the
protocol is LOCKED (`configs/n7_config.json` protocol_status).**
This guide covers preparation (available now) and the locked
execution (available after approval).

## 0. Prerequisites

- N00-B verification DONE on Kaggle (all five phases PASS +
  manifest `manifests/n00b_verification_<ts>.json` on GitHub).
- `MASTER_PLAYBOOK.md` locked; N00-C/N00-D complete.
- `configs/n7_config.json` protocol_status set to `LOCKED` by the
  approved lock step (not by editing the file casually — the lock
  is recorded in `PROTOCOL_AMENDMENTS.md` with date and approver).
- Kaggle notebook `medrisk-verify-2-n7-reproducibility-stats`
  (create after lock): Accelerator None/CPU, Internet ON, Private,
  Python. Attach ONLY `GITHUB_TOKEN_V2`, `GITHUB_REPO_V2`,
  `TG_BOT_TOKEN_V2`, `TG_CHAT_ID_V2`. Do NOT attach Phase 1
  secrets. GPU quota 0.

## 1. Local preparation (available now)

```bash
cd ~/workspace/medrisk-verify-2   # or the Kaggle clone
python -m compileall scripts utils tests
python -m pytest tests -q
python scripts/07_reproducibility_and_stats.py --selftest \
    --no_push --no_telegram
python scripts/07_reproducibility_and_stats.py --dry_run \
    --config configs/n7_config.json --no_push --no_telegram
python scripts/07_reproducibility_and_stats.py --full \
    --no_push --no_telegram   # must REFUSE while protocol is DRAFT
```

Acceptance: exit code 0 for the first four commands; exit code 2
with a clear refusal message for `--full` (and
`--corrected_stats`, `--audit_only`, `--legacy_reproduction`,
`--resume`) while the protocol is DRAFT.

## 2. Kaggle notebook setup (after lock)

Single code cell pattern (same as the N00-B smoke test):

```bash
!rm -rf Medrisk-Varify-2
!git clone https://github.com/yeatasim-cse9/Medrisk-Varify-2.git
%cd Medrisk-Varify-2
!pip install -q requests numpy pandas pyarrow scipy scikit-learn matplotlib pytest
!python scripts/07_reproducibility_and_stats.py --selftest --no_push --no_telegram
```

Then run the phases in order. Do NOT run the final `--full` cell
and the individual phase cells in the same notebook version —
that would execute every analysis twice. For the committed final
notebook, use a single integrated execution path after setup and
verification:

```bash
!python scripts/07_reproducibility_and_stats.py --full \
    --config configs/n7_config.json
```

## 3. Phase commands (after lock)

```bash
# N7.01–N7.04: snapshot freeze, cache acquisition, schema + split audit
python scripts/07_reproducibility_and_stats.py --audit_only \
    --config configs/n7_config.json --no_push

# N7.05–N7.06: legacy reproduction + ledgers
python scripts/07_reproducibility_and_stats.py --legacy_reproduction \
    --config configs/n7_config.json --no_push

# N7.07–N7.10: corrected statistics + hypothesis reanalysis
python scripts/07_reproducibility_and_stats.py --corrected_stats \
    --config configs/n7_config.json --no_push

# N7.12: everything, plus figures, final report, gates, checkpoint
python scripts/07_reproducibility_and_stats.py --full \
    --config configs/n7_config.json
```

`--no_push` disables GitHub writes; `--no_telegram` disables
Telegram messages. `--run_id` sets a custom run ID (default is a
timestamped `n7-YYYYMMDD-HHMMSS-xxxxxx` ID). `--resume` resumes a
verified incomplete run; it refuses to merge results if the config
fingerprint or source commit changed — create a new run ID
instead. `--work_dir` overrides the private work directory
(default `<repo-parent>/mrv_n7_private`).

## 4. What to check after each phase

| Phase | Check |
| ----- | ----- |
| Audit | `manifests/n7_source_manifest.json`: 22/22 files verified, 0 missing; `manifests/n7_cache_manifest.json`: 7 caches, sizes match, SHA-256 recorded; `results/n7_schema_validation.csv`: no FAIL; `results/n7_split_audit.csv` + `results/n7_leakage_audit.csv`: no prohibited overlap; NOT_VERIFIABLE_FROM_CACHE items listed, not passed |
| Legacy | `results/n7_reproduction_ledger.csv`: match/mismatch/unavailable counts; every mismatch has an explanation in `results/n7_discrepancy_ledger.csv` |
| Corrected | `results/n7_h1_corrected.csv`, `n7_h2_fixedsplit_corrected.csv`, `n7_e5_corrected.csv`, `n7_h3a_corrected.csv`: CIs, pairing diagnostics, reject-all / positive-retention frequencies; `results/n7_hypothesis_reanalysis.csv`: H2_PRIMARY = NOT_RUN, HOLM_PRIMARY_FAMILY = PENDING_N8 |
| Full | `manifests/n7_summary.json`, `manifests/n7_quality_gates.json`, `docs/N7_FINAL_REPORT.md`, figures in `figures/` |

## 5. Failure recovery

- A gate FAIL is evidence, not a crash: record it, fix the cause,
  re-run the affected phase with a new run ID if inputs changed.
- A BLOCKED analysis (missing cache, pending N6 schema) stops the
  affected analysis only; other analyses continue and the block is
  recorded in the ledger.
- If a Kaggle run is interrupted, `--resume` re-verifies completed
  packages (idempotent) instead of trusting them blindly.
- Never force-push, never overwrite a Release asset, never upload
  prediction caches to the public repo. The caches live in the
  private work directory only.

## 6. Telegram notifications

Sent by `@FinalVarify9897_bot` at stage boundaries (start, input
acquisition, schema validation, split audit, legacy reproduction,
corrected bootstrap, quality-gate failure, N7 complete). Messages
contain run ID, stage, counts and artifact links only — never
tokens, private dataset text, individual medical claims, or
sensitive record identifiers.
