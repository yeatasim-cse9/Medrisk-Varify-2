#!/usr/bin/env python3
"""Medrisk-Varify-2 Day 1 smoke test (Kaggle CPU, 0 GPU hours).

Verifies the two external connections every later script depends on:
1. Telegram: send a message via the phase-2 bot (TG_BOT_TOKEN_V2 / TG_CHAT_ID_V2).
2. GitHub: read the phase-2 repo with the dual-scope PAT (GITHUB_TOKEN).

Pass criterion: both print 200 and the Telegram message arrives.
Uses utils/automation.py secret resolution (_V2 names first).
Never prints a secret value.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "utils"))
import automation as auto  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description="Medrisk-Varify-2 Day 1 smoke test.")
    ap.add_argument("--dry_run", action="store_true",
                    help="Check secret presence only; make no network calls.")
    args = ap.parse_args()

    status = auto.secrets_status()
    print("[smoke] secrets present:", status)
    if args.dry_run:
        print("[smoke] dry_run: no network calls, exit 0.")
        return 0

    repo = auto.get_secret("GITHUB_REPO") or "yeatasim-cse9/Medrisk-Varify-2"
    ok_tg = auto.send_telegram("Medrisk-Varify-2 Day 1 Smoke Test OK!")
    print("[smoke] Telegram send:", "200" if ok_tg else "FAILED")

    import requests
    token = auto.get_secret("GITHUB_TOKEN")
    r = requests.get(
        f"https://api.github.com/repos/{repo}",
        headers={"Authorization": f"Bearer {token}"} if token else {},
        timeout=30,
    )
    print("[smoke] GitHub repo read:", r.status_code)
    print(f"Telegram: {200 if ok_tg else 'FAILED'} | GitHub: {r.status_code}")
    return 0 if (ok_tg and r.status_code == 200) else 1


if __name__ == "__main__":
    raise SystemExit(main())
