# Medrisk-Varify-2 — Day 1–3 Execution Guide (Setup + Smoke Test)

Phase 2 of MedRisk-Verify. Phase 1 (N0–N6) is 100% complete in
`yeatasim-cse9/medrisk-verify` — read its `CHECKPOINT.md` before
planning anything here. Do not redo finished work.

## Day 1 — Accounts and secrets (~30 min, no GPU)

1. **GitHub repo:** create `Medrisk-Varify-2` (Public) under
   `yeatasim-cse9`. Empty repo, no README added on GitHub.
2. **GitHub PAT:** a NEW fine-grained token scoped to **only**
   `Medrisk-Varify-2`, Contents Read and Write, 90-day expiry.
   Copy it once — GitHub never shows it again. Store it as Kaggle
   Secret `GITHUB_TOKEN_V2`. Do NOT touch the existing `GITHUB_TOKEN`
   secret — it belongs to phase 1 and V2 code never reads it.
3. **Telegram bot:** `@BotFather` → `/newbot` → name + username
   ending in `bot`. Suggested username: `MedriskVerify2_bot`
   (if taken, BotFather will say so — pick another). Press **Start**
   on the new bot. Get your numeric chat ID for this bot via
   `@userinfobot`. (The phase-1 chat ID does not work for a new bot.)
4. **Kaggle Secrets** (account-wide — use the new names, do not
   overwrite phase 1):
   - Add `GITHUB_TOKEN_V2` → the new V2-only PAT.
   - Add `GITHUB_REPO_V2` = `yeatasim-cse9/Medrisk-Varify-2`.
   - Add `TG_BOT_TOKEN_V2` = new bot token.
   - Add `TG_CHAT_ID_V2` = new numeric chat ID.
   - Leave `GITHUB_TOKEN`, `GITHUB_REPO`, `TG_BOT_TOKEN`, `TG_CHAT_ID`
     untouched.
5. **Push this scaffold** to the new repo (main branch) and verify
   every file is live on GitHub.

## Day 2 — Smoke test (Kaggle CPU, 0 GPU hours)

New Kaggle notebook (`medrisk-verify-2-smoke-test`), Accelerator
**None / CPU**, Internet **ON**, Secrets **ON**:

```python
!rm -rf Medrisk-Varify-2
!git clone https://github.com/yeatasim-cse9/Medrisk-Varify-2.git
%cd Medrisk-Varify-2
!pip install -q requests
!python scripts/00_smoke_test.py
```

Click **Save Version → Save & Run All (Commit)**.

**N00-B pass criterion:** the run prints `N00-B verification PASSED`
(all five phases A–E). Phase A still prints `Telegram: 200 | GitHub:
200` and the Telegram message arrives on your phone. If Telegram
prints FAILED, the usual causes are: the bot was not started (press
Start on the new bot first), or the chat ID belongs to the old bot.
If GitHub prints 401/403, the PAT scope is wrong (it must cover
`Medrisk-Varify-2` — and must be the V2-only token stored as
`GITHUB_TOKEN_V2`) or the Kaggle secret was not toggled ON for the
notebook.

## Day 3 — Lock the plan, then the first experiment

1. Write the phase-2 playbook: the exact experiment list, frozen
   configs, datasets, and GPU budget — before the first GPU run.
   Candidates from phase 1's own notes: 3-fold cross-fitting over
   the 81 HealthContradict clusters (N5 design note), aligning the
   thesis text to one calibration design, reviewer-response
   ablations, and the manuscript.
2. Only after the playbook is locked: build the first experiment
   script the same way phase 1 built N0–N6 — `py_compile`,
   `--selftest` 0 failures, `--dry_run` exit 0, local verification,
   push, then Kaggle Commit. Never trust Kaggle's "Successful"
   label alone; always check the script's own log lines and manifest.

## Rules carried over from phase 1 (do not break them)

- Cloud browser only for all browser work (never the PC Chrome
  extension).
- Kaggle queue rule: if a Commit sits in queue over 15 minutes,
  cancel and re-commit — but tell the user BEFORE doing it.
- Never paste a token, chat ID, or password in chat. Tokens go
  straight into Kaggle Secrets or the secure entry card.
- Never push raw dataset text, `data/raw/`, or model files to the
  public repo. Only code, hashes, aggregate metrics, plots, and
  `CHECKPOINT.md`.
- `git push` from Kaggle must `pull --rebase` first (the phase-1 N4
  "fetch first" lesson). Never force-push.
