# Medrisk-Varify-2 — Kaggle Setup (Day 1, redacted)

> This is the public, redacted copy. It contains **no personal email**.
> Never commit a token, chat ID, or personal email to this repo.

Repo: `yeatasim-cse9/Medrisk-Varify-2` (public GitHub repo — create it first,
then push this repo's contents to it).

## 1. Create the GitHub repo

1. GitHub → New repository → name `Medrisk-Varify-2`, Public.
2. Push the contents of this folder (see `README.md` for the file list).

## 2. GitHub Personal Access Token (PAT) — V2-only

1. GitHub → Settings → Developer Settings → Personal access tokens →
   **Fine-grained tokens** → Generate new token.
2. Repository access: select **only** `Medrisk-Varify-2`. (V2-only
   scope: this token must NOT be able to write to the phase-1 repo.
   The phase-1 dual-scope PAT stays exactly as it is, stored as the
   existing `GITHUB_TOKEN` Kaggle Secret — V2 code never reads it.)
3. Permissions: **Contents: Read and Write** (covers commits + Releases).
4. Expiry: 90 days. Copy the token immediately — it is shown once.
   Store it as a Kaggle Secret named `GITHUB_TOKEN_V2` (below),
   never in a file in this repo.

## 3. Telegram alert bot

1. Telegram → message `@BotFather` → `/newbot` → pick a name and a
   username ending in `bot` → copy `TG_BOT_TOKEN_V2`.
2. Press **Start** on the new bot, then message `@userinfobot` → copy
   your numeric `TG_CHAT_ID_V2`. (A new bot means a new chat ID — the
   phase-1 chat ID does not work for this bot.)

## 4. Kaggle Secrets (once per account)

Kaggle Secrets are account-wide, so phase 2 uses **new names**. Do not
overwrite the phase-1 secrets.

Open any Kaggle Notebook → **Add-ons → Secrets** → add and toggle ON:

| Secret | Value |
| :--- | :--- |
| `GITHUB_TOKEN_V2` | V2-only PAT from step 2 (Medrisk-Varify-2 only) |
| `GITHUB_REPO_V2` | `yeatasim-cse9/Medrisk-Varify-2` |
| `TG_BOT_TOKEN_V2` | From `@BotFather` (new bot) |
| `TG_CHAT_ID_V2` | From `@userinfobot` (new bot) |

Leave `GITHUB_TOKEN`, `GITHUB_REPO`, `TG_BOT_TOKEN`, and `TG_CHAT_ID`
exactly as they are — the phase-1 notebooks still use them, and V2
code never reads the plain names.

## 5. Day 1 smoke test (Kaggle CPU)

Run `scripts/00_smoke_test.py` (Internet ON, Secrets ON). It prints
`Telegram: 200 | GitHub: 200` when both work, and the Telegram message
arrives on your phone.

```python
!rm -rf Medrisk-Varify-2
!git clone https://github.com/yeatasim-cse9/Medrisk-Varify-2.git
%cd Medrisk-Varify-2
!pip install -q requests
!python scripts/00_smoke_test.py
```

Click **Save Version → Save & Run All (Commit)**. You can close your PC;
a Telegram summary arrives when it finishes.
