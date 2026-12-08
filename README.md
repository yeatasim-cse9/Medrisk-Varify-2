# Medrisk-Varify-2

Phase 2 of the MedRisk-Verify thesis programme — follow-up experiments and
manuscript. Continuation of
[yeatasim-cse9/medrisk-verify](https://github.com/yeatasim-cse9/medrisk-verify),
where the N0–N6 pipeline finished 100% complete on 8 December 2026
(CHECKPOINT: PIPELINE 100% COMPLETE — READY FOR MANUSCRIPT).

Thesis project — CSE, University of Barishal. Supervisor: Dr. Tania Islam.

## What this repo is

The execution repo for phase 2. It reuses the exact system that carried
phase 1: locked proposal, master execution playbook, modular pipeline
scripts, live `CHECKPOINT.md`, GitHub Release backups, and Telegram
alerts — nothing else, no endless exploration.

**Parent repo (phase 1, complete):**
`https://github.com/yeatasim-cse9/medrisk-verify` — N0–N6, all gates and
figures verified. Read its `CHECKPOINT.md` and `results/` before
planning anything here; do not redo finished work.

## Scope — read this before running anything

- **100% public data, 0% new human annotation, Kaggle-only compute.**
  Same constraints as phase 1.
- **Experiment plan: to be locked in this repo's playbook before the
  first GPU run.** Candidate phase-2 work (decide with the supervisor):
  3-fold cross-fitting over the 81 HealthContradict question-clusters
  (the N5 design note: proposal folds of n=54 would support k=1
  certification, which the single-split N5 could not test), aligning
  the thesis text to one calibration design (guide per-group vs.
  proposal pooled — logged in phase-1 `results/n5_summary.json`),
  reviewer-response ablations, and the manuscript itself.
- **GPU budget: 40 quota-hours cap**, same as phase 1 (Kaggle free
  quota ≈ 30 GPU-quota-hours / week, reset Sat 00:00 UTC, T4 x2,
  12 h max session). Phase 1 used 4.423 / 40 h. This repo starts
  from that same cap; do not assume a fresh 40 h.
- **Licences — do not redistribute data.** HealthContradict: no
  LICENSE file in the public repo (default is no redistribution);
  non-commercial academic use only. HealthFC: CC BY-NC-ND 4.0 —
  never push raw or transformed HealthFC data to this public repo.
  `.gitignore` blocks `data/raw/` and all large model/cache files.
  Only code, split IDs/hashes, aggregate CSV metrics, plots, and
  `CHECKPOINT.md` are ever pushed.

## Repo structure

```text
Medrisk-Varify-2/
├── README.md
├── DAY_01_TO_03_EXECUTION_GUIDE.md    # Day 1–3 micro-guide (setup + smoke test)
├── CHECKPOINT.md                       # live execution checkpoint (auto-updated)
├── KAGGLE_SETUP.md                     # Day 1 setup, redacted (no personal email)
├── .gitignore
├── utils/
│   └── automation.py                   # GitHub push + Release + Telegram + CHECKPOINT
├── scripts/
│   └── 00_smoke_test.py                # Day 1 smoke test (Kaggle CPU, 0 GPU hrs)
├── manifests/                          # auto-saved JSON manifests
├── results/                            # auto-saved final CSV / LaTeX tables
└── figures/                            # auto-saved 300-DPI plots
```

**Current stage:** SETUP — see `CHECKPOINT.md`.

## Secrets (new names — phase-1 secrets are untouched)

Kaggle Secrets are account-wide, so phase 2 uses new names. The old
MedRisk-Verify notebooks keep working on the old names.

| Secret | Value |
| :--- | :--- |
| `GITHUB_TOKEN` | Dual-scope fine-grained PAT (both repos, Contents Read/Write) |
| `GITHUB_REPO_V2` | `yeatasim-cse9/Medrisk-Varify-2` |
| `TG_BOT_TOKEN_V2` | New bot token from `@BotFather` |
| `TG_CHAT_ID_V2` | Your numeric chat ID for the new bot |

`utils/automation.py` reads the `_V2` secrets first and falls back to
the plain names only for `GITHUB_TOKEN`.

## How to run the Day 1 smoke test

In a Kaggle Notebook (Accelerator: **None / CPU**, Internet: **ON**,
Secrets: **ON**):

```python
!rm -rf Medrisk-Varify-2
!git clone https://github.com/yeatasim-cse9/Medrisk-Varify-2.git
%cd Medrisk-Varify-2
!pip install -q requests
!python scripts/00_smoke_test.py
```

Then **Save Version → Save & Run All (Commit)** and close the PC.
**Day 1 pass criterion:** `Telegram: 200 | GitHub: 200` and the
Telegram message arrives on your phone.

## Zero-hallucination rules (project instructions)

1. Never assume a dataset, column name, file path, GPU quota, or metric
   exists unless verified in `CHECKPOINT.md`, `manifests/*.json`, or
   pasted terminal output.
2. Never invent numbers, p-values, citations, URLs, or model scores.
   If a value is not in a logged output file, write `[NOT RUN YET]`.
3. Follow the locked plan exactly (100% public datasets, 0 new human
   annotations, Kaggle-only, ≤ 40 quota-hours).
4. Checkpoint-first: before giving code or a next step, read
   `CHECKPOINT.md` to verify which scripts are `[DONE]`, `[RUNNING]`,
   or `[NEXT]`.
5. Never trust Kaggle's "Successful" label alone — always check the
   script's own log lines and the manifest it wrote.

## Resume prompt (new chat / new device)

```text
Look at my GitHub repository: https://github.com/yeatasim-cse9/Medrisk-Varify-2
Read CHECKPOINT.md and README.md. Also read the phase-1 repo
https://github.com/yeatasim-cse9/medrisk-verify (its CHECKPOINT.md
and results/) for what is already done — do not redo it.
Tell me: (1) what is verified complete, (2) any failed gates or
blockers, and (3) the exact next script and Kaggle Commit command.
```

## Links

- This repo: https://github.com/yeatasim-cse9/Medrisk-Varify-2
- Phase 1 repo: https://github.com/yeatasim-cse9/medrisk-verify
- Thesis due: 6 January 2027
