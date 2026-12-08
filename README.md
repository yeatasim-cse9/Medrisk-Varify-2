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
`https://github.com/yeatasim-cse9/medrisk-verify` — the N0–N6 pipeline
finished 100% complete per its CHECKPOINT (8 Dec 2026), but the record
is mixed, not all-pass: N5 gates 10/10 PASS; N6 gates 3/4 (Gate 3 FAIL —
retrieval arm only 88/100 pairs, 12 got no retrieved candidates);
N2 Gate 2 FAIL (truncation 91.27%); H1 not significant (+0.044, 95% CI
[−0.057, 0.148], p_Holm 0.814); E2 HealthContradict: no certified
policy (U=0.0 — an honest negative); E3 wins significant on both
native sets (SciFact +0.114, p=0.002; HealthFC +0.100, p=0.001).
Read its `CHECKPOINT.md` and `results/` before planning anything
here; do not redo finished work. Full audit: `docs/PHASE_1_AUDIT.md`.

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
├── MASTER_PLAYBOOK.md                  # DRAFT skeleton — NOT LOCKED (topic TBD)
├── DATA_LICENSING.md                   # licence rules (no redistribution)
├── REPRODUCIBILITY.md                  # frozen configs, manifests, versioning
├── EXPERIMENT_REGISTRY.md              # N00-A DONE, N00-B IN PROGRESS, N7–N15 TBD
├── PROTOCOL_AMENDMENTS.md              # amendment log (empty)
├── CHANGELOG.md
├── requirements.txt
├── .gitignore
├── docs/
│   ├── QUALITY_GATES.md                # the 11 N00-B gates
│   └── PHASE_1_AUDIT.md                # honest phase-1 record
├── utils/
│   └── automation.py                   # GitHub push + Release + Telegram + CHECKPOINT
├── scripts/
│   └── 00_smoke_test.py                # N00-B verification (Kaggle CPU, 0 GPU hrs)
├── manifests/                          # auto-saved JSON manifests
├── results/                            # auto-saved final CSV / LaTeX tables
└── figures/                            # auto-saved 300-DPI plots
```

**Current stage:** N00-B IN PROGRESS — see `CHECKPOINT.md`.

## Secrets (V2-only — phase-1 secrets are untouched and never read)

Kaggle Secrets are account-wide, so phase 2 uses its own names.
V2 code reads ONLY the `_V2` names; there is no fallback to the
phase-1 plain names, so a V2 run can never write to the phase-1 repo.

| Secret | Value |
| :--- | :--- |
| `GITHUB_TOKEN_V2` | V2-only fine-grained PAT (Medrisk-Varify-2 only, Contents Read/Write) |
| `GITHUB_REPO_V2` | `yeatasim-cse9/Medrisk-Varify-2` |
| `TG_BOT_TOKEN_V2` | New bot token from `@BotFather` |
| `TG_CHAT_ID_V2` | Your numeric chat ID for the new bot |

`GITHUB_TOKEN` (the dual-scope PAT) belongs to phase 1 and is left
exactly as it is — V2 code never reads it. Do not overwrite it.

**Hardening (N00-B):** no cross-repo credential fallback; GitHub
auth via a temporary `GIT_ASKPASS` script against a plain URL (the
token never appears in a URL, argv, or log); all subprocess and API
error output is redacted (`[REDACTED]`); `git pull --rebase` runs
before every push; Release assets are immutable and versioned on
name collision (nothing is ever deleted to make room).

## How to run the N00-B verification

In a Kaggle Notebook (Accelerator: **None / CPU**, Internet: **ON**,
Secrets: **ON** — including the new `GITHUB_TOKEN_V2`):

```python
!rm -rf Medrisk-Varify-2
!git clone https://github.com/yeatasim-cse9/Medrisk-Varify-2.git
%cd Medrisk-Varify-2
!pip install -q requests
!python scripts/00_smoke_test.py
```

Then **Save Version → Save & Run All (Commit)** and close the PC.
The script runs five phases (A: Telegram 200 + GitHub 200;
B: scratch-branch write + readback, branch deleted after;
C: probe release upload + asset check, release deleted after;
D: CHECKPOINT.md sync via askpass + rebase push;
E: no-fallback source scan + redaction unit test).
**Pass criterion:** all five phases PASS. Nothing is written to
`main` except the Phase D checkpoint sync.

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
