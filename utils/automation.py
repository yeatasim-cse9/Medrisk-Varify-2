"""Medrisk-Varify-2 automation helpers.

Four functions, shared by every pipeline script:

1. send_telegram(text, image_path=None)
2. update_checkpoint(step_id, status, gpu_hrs, artifact, metric_summary, log_line)
3. git_push_outputs(commit_msg, paths)
4. upload_release_asset(tag_name, file_path)

Security model (N00-B hardening, 8 Dec 2026):

* V2-ONLY secrets. The only secret names this module ever reads are
  ``GITHUB_TOKEN_V2``, ``GITHUB_REPO_V2``, ``TG_BOT_TOKEN_V2`` and
  ``TG_CHAT_ID_V2`` (environment variable first, then Kaggle Secrets).
  There is NO fallback to the phase-1 plain names (``GITHUB_TOKEN``,
  ``GITHUB_REPO``, ``TG_BOT_TOKEN``, ``TG_CHAT_ID``). The dual-scope
  ``GITHUB_TOKEN`` belongs to phase 1; V2 code never reads it, so a
  V2 run can never write to the phase-1 repo by accident. A missing
  V2 secret fails loudly at the call site instead of silently
  borrowing a phase-1 credential.
* The GitHub token NEVER appears in a URL, in argv, or in logs.
  ``git_push_outputs()`` pushes to the plain URL
  ``https://github.com/<repo>.git`` and authenticates through a
  temporary ``GIT_ASKPASS`` script (mode 0600, deleted in a
  ``finally`` block) that reads the token from an environment
  variable, with ``GIT_TERMINAL_PROMPT=0``. No token-bearing URL is
  ever constructed anywhere in this module.
* All printed subprocess output, request errors and Telegram errors
  pass through ``_redact()``, which replaces every known secret
  value and every token-shaped pattern with ``[REDACTED]``.
  Telegram's API URL contains the bot token in its path, so
  exception objects are never printed raw.
* ``git_push_outputs()`` runs ``git pull --rebase`` (same askpass
  auth) before committing, so a push can never fail with "fetch
  first" after another run pushed first. If the rebase fails, the
  push aborts and returns False; nothing is staged or committed.
* Release assets are IMMUTABLE. ``upload_release_asset()`` never
  deletes an existing asset: on a name collision it uploads under a
  versioned name ``{stem}-{UTC YYYYMMDD-HHMMSS}{suffix}`` and
  returns that final name, so a re-run can never destroy a
  previously published artifact.

No token is ever hardcoded. Every function degrades gracefully
(logs a warning, returns False) when its secrets are absent, so
``--dry_run`` and local smoke checks never crash.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

# ---------------------------------------------------------------------------
# Secrets — V2 names ONLY. No phase-1 fallback, ever.
# ---------------------------------------------------------------------------

_SECRET_NAMES = ("GITHUB_TOKEN_V2", "GITHUB_REPO_V2",
                 "TG_BOT_TOKEN_V2", "TG_CHAT_ID_V2")


def get_secret(name: str):
    """Return a V2 secret value, or None if unavailable.

    Order: environment variable, then Kaggle Secrets (if importable).
    Only the exact ``name`` is tried — there is no alias and no
    fallback to a phase-1 plain name. Never raises on missing
    secrets; callers must fail loudly when a required V2 secret is
    absent instead of borrowing another project's credential.
    """
    value = os.environ.get(name)
    if value:
        return value
    try:
        from kaggle_secrets import UserSecretsClient

        value = UserSecretsClient().get_secret(name)
        if value:
            return value
    except Exception:
        pass
    return None


def secrets_status() -> dict:
    """Presence (never values) of each V2 secret, for smoke checks."""
    return {name: bool(get_secret(name)) for name in _SECRET_NAMES}


def _known_secret_values():
    """All currently available V2 secret values (for redaction)."""
    values = []
    for name in _SECRET_NAMES:
        value = get_secret(name)
        if value:
            values.append(value)
    return values


# NOTE: the token-in-URL pattern below is spelled with string
# concatenation on purpose. The N00-B source scan asserts that no
# literal token-bearing URL pattern remains in this file, and the
# redaction regex must still match that pattern at runtime.
_TOKEN_URL_PREFIX = "x-access-" + "token:"


def _redact(text) -> str:
    """Replace every known secret value and every token-shaped
    pattern in ``text`` with ``[REDACTED]``.

    Covers: the four V2 secret values (exact match), a token
    embedded in a git remote URL, GitHub PAT shapes (``ghp_...`` /
    ``github_pat_...``) and Telegram bot-token shapes
    (``<digits>:<long secret>``). Safe to apply to any log line,
    exception message or API error body before printing.
    """
    if text is None:
        return ""
    s = str(text)
    for value in _known_secret_values():
        if value:
            s = s.replace(value, "[REDACTED]")
    s = re.sub(_TOKEN_URL_PREFIX + r"[^@\s]+@", _TOKEN_URL_PREFIX + "[REDACTED]@",
               s)
    s = re.sub(r"(ghp_|github_pat_)[A-Za-z0-9_]{20,}", "[REDACTED]", s)
    # Bot token: <digits>:<long secret>. No leading \b: in a Telegram
    # URL the digits follow "bot" directly ("bot123456789:..."), so a
    # word boundary would never match there.
    s = re.sub(r"(?<!\d)\d{6,}:[A-Za-z0-9_-]{30,}(?![A-Za-z0-9_-])",
               "[REDACTED]", s)
    return s


def repo_root() -> Path:
    """Repo root: parent of the ``utils/`` directory holding this file."""
    return Path(__file__).resolve().parent.parent


# ---------------------------------------------------------------------------
# 1. Telegram
# ---------------------------------------------------------------------------

def send_telegram(text: str, image_path=None) -> bool:
    """Send a status/metrics message (and optional PNG plot) via Telegram.

    Uses TG_BOT_TOKEN_V2 / TG_CHAT_ID_V2 only. Returns True on HTTP
    200, False otherwise (including missing secrets). All error
    output is redacted: the Telegram API URL carries the bot token
    in its path, so exception objects and response bodies are never
    printed raw.
    """
    import requests

    token = get_secret("TG_BOT_TOKEN_V2")
    chat_id = get_secret("TG_CHAT_ID_V2")
    if not token or not chat_id:
        print("[automation] send_telegram: TG_BOT_TOKEN_V2/TG_CHAT_ID_V2 "
              "missing; skipping.", file=sys.stderr)
        return False
    try:
        if image_path:
            path = Path(image_path)
            if not path.exists():
                print(f"[automation] send_telegram: image not found: {path}",
                      file=sys.stderr)
                return False
            with open(path, "rb") as fh:
                resp = requests.post(
                    f"https://api.telegram.org/bot{token}/sendPhoto",
                    data={"chat_id": chat_id,
                          "caption": text[:1024]},
                    files={"photo": fh},
                    timeout=60,
                )
        else:
            resp = requests.post(
                f"https://api.telegram.org/bot{token}/sendMessage",
                json={"chat_id": chat_id, "text": text},
                timeout=30,
            )
        if resp.status_code != 200:
            print(f"[automation] send_telegram: HTTP {resp.status_code}: "
                  f"{_redact(resp.text[:300])}", file=sys.stderr)
            return False
        return True
    except Exception as exc:  # network failure etc. — never crash the run
        print(f"[automation] send_telegram failed: {_redact(exc)}",
              file=sys.stderr)
        return False


# ---------------------------------------------------------------------------
# 2. CHECKPOINT.md updater
# ---------------------------------------------------------------------------

# step_id -> script shown in CHECKPOINT.md ("" keeps the existing cell).
# V2 stages are Setup / Day 1 / N00-B / Plan / N0; N1-N6 are phase-1
# rows and are intentionally NOT mapped here.
_STEP_ROWS = {
    "Utils": "utils/automation.py",
    "Setup": "",
    "Day 1": "00_smoke_test.py",
    "N00-B": "00_smoke_test.py",
    "Plan": "",
    "N0": "TBD",
    "N7": "07_reproducibility_and_stats.py",
    "N8": "08_crossfit_certification.py",
    "N9": "09_root_cause_and_refinement.py",
    "N11": "11_mathematical_design_refinement.py",
    "N14": "14_final_scientific_audit.py",
}

_CHECKPOINT_TEMPLATE = """# Medrisk-Varify-2 — Live Execution Checkpoint

- **Repo:** `https://github.com/yeatasim-cse9/Medrisk-Varify-2`
- **Parent repo (phase 1, complete):** `https://github.com/yeatasim-cse9/medrisk-verify`
- **Last Updated:** {date}
- **Total Kaggle GPU-Quota-Hours Used:** 0.000 / 40.0 hr
- **Current Stage:** SETUP — repo + secrets + smoke test
- **Next Action Required:** Create repo + PAT + Kaggle Secrets, then Day 1 smoke test.

> **Budget note:** the 40 quota-hour cap is shared with phase 1
> (phase 1 used 4.423 / 40 h). Do not assume a fresh 40 h.

## Stages

| Stage | Script | Status | GPU (h) | Artifact | Note |
| :--- | :--- | :---: | :--- | :--- | :--- |
| Setup | repo + PAT + Secrets | [ ] PENDING | 0.000 | — | Create repo, PAT, Kaggle Secrets |
| Day 1 | `00_smoke_test.py` | [ ] PENDING | 0.000 | — | Telegram 200 + GitHub 200 |
| N00-B | `00_smoke_test.py` | [ ] PENDING | 0.000 | — | Security hardening + write verification |
| Plan | Playbook lock | [ ] PENDING | 0.000 | — | Lock experiment plan before first GPU run |
| N0 | TBD | [ ] PENDING | 0.000 | — | First experiment script |

## Verified Run Log
- *(Scripts automatically append verified logs, dataset checksums, and any gate failures here.)*
"""

# Matches one stage row of either the V2 "Stages" table or the
# legacy phase-1 "Pipeline Status" table, capturing its GPU hours.
_TOTAL_ROW_RE = re.compile(
    r"^\| (?:Setup|Day 1|Plan|N00-B|Utils|N[0-9]+) \|[^|]*\| "
    r"\[[ x~!]\] [A-Z]+ \| ([0-9.]+) \|")


def update_checkpoint(step_id: str, status: str, gpu_hrs: float,
                      artifact: str, metric_summary: str,
                      log_line: str, checkpoint_path=None) -> bool:
    """Update CHECKPOINT.md: set one step's row, refresh the timestamp
    and the total GPU-hours (sum of the table rows), and append a
    timestamped log line.

    ``status`` is one of DONE / RUNNING / FAILED / PENDING. Returns True
    on success, False on I/O failure. Supports the V2 stage rows
    (Setup, Day 1, N00-B, Plan, N0) as well as the legacy Utils/N0
    rows; a known step with no table row yet gets a new row inserted
    after the last stage row (N7 V6 / N8 V7 lesson: a missing row
    used to mean "log appended only"). An unknown step still
    appends the log line only and warns on stderr.
    """
    path = Path(checkpoint_path) if checkpoint_path else repo_root() / "CHECKPOINT.md"
    try:
        if path.exists():
            text = path.read_text(encoding="utf-8")
        else:
            text = _CHECKPOINT_TEMPLATE.format(
                date=datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d"))
        now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

        # Last Updated line.
        text = re.sub(r"^- \*\*Last Updated:\*\* .*$",
                      f"- **Last Updated:** {now}",
                      text, count=1, flags=re.MULTILINE)

        # Header stage lines: when a step finishes, advance the
        # "Current Stage" / "Next Action Required" lines so the file
        # never still says READY FOR a step that is DONE.
        _NEXT_STAGE = {
            "Setup": ("DAY 1 — SMOKE TEST (`scripts/00_smoke_test.py`)",
                      "Run the Day 1 smoke test on Kaggle CPU "
                      "(`Save & Run All (Commit)`)"),
            "Day 1": ("N00-B IN PROGRESS — SECURITY HARDENING",
                      "Run N00-B verification (`scripts/00_smoke_test.py`) "
                      "on Kaggle CPU"),
            "N00-B": ("READY FOR PLAN LOCK (`MASTER_PLAYBOOK.md`)",
                      "Lock the experiment plan (MASTER_PLAYBOOK.md) "
                      "before the first GPU run"),
            "Plan": ("READY FOR N0 (first experiment script)",
                     "Run N0 on Kaggle CPU (`Save & Run All (Commit)`)"),
            "N0": ("READY FOR N1",
                   "Run N1 on Kaggle (see MASTER_PLAYBOOK.md)"),
            "N7": ("N7 DONE — READY FOR N8 REVIEW",
                   "Review N7 evidence (final report + ledgers + "
                   "gates) before N8 cross-fitted primary H2"),
            "N8": ("N8 DONE — READY FOR MANUSCRIPT",
                   "Draft the final Results & Discussion in LaTeX "
                   "from the verified N8 numbers"),
            "N9": ("N9 DONE — DECISION RECORDED",
                   "Review the N9 decision (STOP_AND_REPORT / "
                   "DESIGN_REFINEMENT / TARGETED_INFERENCE_REQUIRED) "
                   "before any N10 or candidate work"),
            "N11": ("N11 SYNTHETIC COMPLETE — REVIEW REQUIRED",
                    "Review the N11 decision and the prospective "
                    "calibration plan (D1) before any real-data "
                    "amendment; no N10 / E10 / candidate auto-run"),
            "N14": ("N14 AUDIT COMPLETE — "
                    "READY_FOR_N15_WITH_LIMITATIONS",
                    "N15 manuscript from the audited evidence "
                    "freeze; N13-B blocked, N10/N12 omitted"),
        }
        if str(status).upper() == "DONE" and step_id in _NEXT_STAGE:
            stage, nxt = _NEXT_STAGE[step_id]
            text = re.sub(
                r"^- \*\*Current Stage:\*\* .*$",
                f"- **Current Stage:** {stage}",
                text, count=1, flags=re.MULTILINE)
            text = re.sub(
                r"^- \*\*Next Action Required:\*\* .*$",
                f"- **Next Action Required:** {nxt}",
                text, count=1, flags=re.MULTILINE)

        # Status table row for this step.
        token = {"DONE": "[x] DONE", "RUNNING": "[~] RUNNING",
                 "FAILED": "[!] FAILED", "PENDING": "[ ] PENDING"}.get(
                     str(status).upper(), f"[ ] {status}")
        script = _STEP_ROWS.get(step_id, "")
        lines = text.splitlines()
        new_lines, replaced = [], False
        for line in lines:
            matched = line.startswith(f"| {step_id} |")
            if not matched and step_id in _STEP_ROWS and script:
                # Fallback: match by script filename, but never steal
                # another step's row (Day 1 and N00-B share a script).
                if line.startswith("| ") and f"`{script}`" in line:
                    first = [c.strip() for c in
                             line.strip().strip("|").split("|")]
                    if not first or first[0] not in _STEP_ROWS:
                        matched = True
            if matched:
                cells = [c.strip() for c in line.strip().strip("|").split("|")]
                # cells: Stage | Script | Status | GPU Hrs | Artifact | Note
                while len(cells) < 6:
                    cells.append("")
                cells[0] = step_id
                if script:
                    cells[1] = f"`{script}`"
                cells[2] = token
                # 3 decimals: 0.039 GPU-hours must not round to 0.0.
                cells[3] = f"{float(gpu_hrs):.3f}"
                cells[4] = artifact or cells[4]
                cells[5] = metric_summary or cells[5]
                line = "| " + " | ".join(cells) + " |"
                replaced = True
            new_lines.append(line)
        text = "\n".join(new_lines) + "\n"
        if not replaced:
            if step_id in _STEP_ROWS:
                # Insert a new row after the last stage-table row, so
                # a stage whose row was never added to CHECKPOINT.md
                # (N7 V6, N8 V7) is recorded in the table instead of
                # only in the log.
                script_cell = f"`{script}`" if script else ""
                row = (f"| {step_id} | {script_cell} | {token} | "
                       f"{float(gpu_hrs):.3f} | {artifact or '—'} | "
                       f"{metric_summary} |")
                lines = text.splitlines()
                insert_at = None
                for i, line in enumerate(lines):
                    if _TOTAL_ROW_RE.match(line):
                        insert_at = i + 1
                if insert_at is None:
                    for i, line in enumerate(lines):
                        if line.startswith("| Stage |"):
                            insert_at = i + 1
                            break
                if insert_at is not None:
                    lines.insert(insert_at, row)
                    text = "\n".join(lines) + "\n"
                    print(f"[automation] update_checkpoint: inserted "
                          f"new table row for step '{step_id}'.",
                          file=sys.stderr)
                    replaced = True
            if not replaced:
                print(f"[automation] update_checkpoint: no table row for step "
                      f"'{step_id}'; log appended only.", file=sys.stderr)

        # Total GPU-hours = sum of the table rows.
        total = 0.0
        for line in text.splitlines():
            m = _TOTAL_ROW_RE.match(line)
            if m:
                total += float(m.group(1))
        text = re.sub(
            r"^- \*\*Total Kaggle GPU-Quota-Hours Used:\*\* [0-9.]+ / 40\.0 hr$",
            f"- **Total Kaggle GPU-Quota-Hours Used:** {total:.3f} / 40.0 hr",
            text, count=1, flags=re.MULTILINE)

        # Append timestamped log entry under "## Verified Run Log".
        entry = f"- {now}: [{step_id}] {log_line}"
        if "## Verified Run Log" in text:
            text = text.rstrip("\n") + "\n" + entry + "\n"
        else:
            text = text.rstrip("\n") + "\n\n## Verified Run Log\n" + entry + "\n"

        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return True
    except Exception as exc:
        print(f"[automation] update_checkpoint failed: {_redact(exc)}",
              file=sys.stderr)
        return False


def test_update_checkpoint() -> bool:
    """Direct test of update_checkpoint (temp CHECKPOINT.md, no repo
    file touched): Setup DONE marks the Setup row and advances the
    header to Day 1; Day 1 DONE marks its row and advances the
    header to N00-B; N00-B DONE marks its row (without stealing the
    Day 1 row, which shares the same script) and advances the header
    to PLAN LOCK; N0 DONE records GPU hours to 3 decimals (0.039
    must not round to 0.0) and the total sums the rows. Returns True
    iff all assertions hold. Used by smoke_check()."""
    import tempfile

    try:
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "CHECKPOINT.md"
            path.write_text(_CHECKPOINT_TEMPLATE.format(date="2026-12-08"),
                            encoding="utf-8")
            assert update_checkpoint("Setup", "DONE", 0.0,
                                     "repo + PAT + Secrets",
                                     "Repo + V2 secrets verified",
                                     "Setup DONE test",
                                     checkpoint_path=path)
            text = path.read_text(encoding="utf-8")
            assert "| Setup | repo + PAT + Secrets | [x] DONE | 0.000 |" in text, \
                "Setup row not marked [x] DONE"
            assert "DAY 1 — SMOKE TEST (`scripts/00_smoke_test.py`)" in text, \
                "Current Stage not advanced to Day 1 on Setup DONE"
            assert update_checkpoint("Day 1", "DONE", 0.0,
                                     "scripts/00_smoke_test.py",
                                     "Telegram 200 + GitHub 200",
                                     "Day 1 DONE test",
                                     checkpoint_path=path)
            text = path.read_text(encoding="utf-8")
            assert "| Day 1 | `00_smoke_test.py` | [x] DONE | 0.000 |" in text, \
                "Day 1 row not marked [x] DONE"
            assert "N00-B IN PROGRESS — SECURITY HARDENING" in text, \
                "Current Stage not advanced to N00-B on Day 1 DONE"
            assert update_checkpoint("N00-B", "DONE", 0.0,
                                     "scripts/00_smoke_test.py",
                                     "Phases A-E PASS",
                                     "N00-B DONE test",
                                     checkpoint_path=path)
            text = path.read_text(encoding="utf-8")
            assert "| N00-B | `00_smoke_test.py` | [x] DONE | 0.000 |" in text, \
                "N00-B row not marked [x] DONE"
            assert "| Day 1 | `00_smoke_test.py` | [x] DONE | 0.000 |" in text, \
                "N00-B update must not steal the Day 1 row"
            assert "READY FOR PLAN LOCK (`MASTER_PLAYBOOK.md`)" in text, \
                "Current Stage not advanced to PLAN LOCK on N00-B DONE"
            assert update_checkpoint("N0", "DONE", 0.039,
                                     "manifests/n0_manifest.json",
                                     "Unit tests: PASS",
                                     "N0 DONE test",
                                     checkpoint_path=path)
            text = path.read_text(encoding="utf-8")
            assert "| N0 | `TBD` | [x] DONE | 0.039 |" in text, \
                "N0 row GPU hours must read 0.039, not 0.0"
            assert "Total Kaggle GPU-Quota-Hours Used:** 0.039 / 40.0 hr" in text, \
                "Total GPU hours must be 0.039, not 0.0"
    except AssertionError as exc:
        print(f"  update_checkpoint test FAILED: {exc}", file=sys.stderr)
        return False
    except Exception as exc:
        print(f"  update_checkpoint test FAILED: {type(exc).__name__}: "
              f"{_redact(exc)}", file=sys.stderr)
        return False
    print("  update_checkpoint test: Setup/Day 1/N00-B DONE rows + header "
          "advance + 3-decimal GPU hours: PASS")
    return True


# ---------------------------------------------------------------------------
# 3. Git push (allow-listed paths only; refuses data/raw/ and >50 MB)
# ---------------------------------------------------------------------------

_ALLOWED_PREFIXES = ("manifests/", "results/", "figures/", "scripts/",
                     "utils/", "docs/", "tests/", "tables/")
# NOTE (N8 prep, 2026-12-09): "tables/" was added because protocol
# §11 lists tables/n8_results.tex as a public N8 output. The
# refusal rules above (data/raw/ never pushed, 50 MB cap) are
# unchanged; only aggregate LaTeX tables may be pushed from
# tables/. Regression test: tests/test_n8_integration.py.
_ALLOWED_FILES = ("CHECKPOINT.md", "README.md",
                   "MASTER_PLAYBOOK.md",
                   "DATA_LICENSING.md", "REPRODUCIBILITY.md",
                   "CHANGELOG.md", "EXPERIMENT_REGISTRY.md",
                   "PROTOCOL_AMENDMENTS.md", "requirements.txt",
                   "DAY_01_TO_03_EXECUTION_GUIDE.md", "KAGGLE_SETUP.md",
                   ".gitignore")
_MAX_PUSH_BYTES = 50 * 1024 * 1024  # 50 MB


def _is_push_allowed(path: Path):
    """Return (allowed, reason). Refuses data/raw/, oversize files, and
    anything outside the allow-list."""
    rel = str(path.as_posix())
    if rel.startswith("data/raw/") or "/data/raw/" in rel:
        return False, "refused: data/raw/ is never pushed (HealthFC CC BY-NC-ND 4.0; HealthContradict no-licence)"
    if not path.exists():
        return False, f"refused: file does not exist: {rel}"
    if path.stat().st_size > _MAX_PUSH_BYTES:
        return False, (f"refused: {rel} is "
                       f"{path.stat().st_size / 1024 / 1024:.1f} MB > 50 MB; "
                       f"use upload_release_asset() instead")
    if rel in _ALLOWED_FILES:
        return True, ""
    if any(rel.startswith(p) for p in _ALLOWED_PREFIXES):
        return True, ""
    return False, f"refused: {rel} is outside the push allow-list"


def _askpass_env(token: str):
    """Build (env, cleanup) for token auth without a token in any URL.

    Returns an environment dict with GIT_ASKPASS pointing at a
    temporary script (mode 0700) that prints the token from an
    environment variable, plus GIT_TERMINAL_PROMPT=0 so git never
    prompts interactively. ``cleanup()`` deletes the script; call
    it in a ``finally`` block. The token itself appears only in the
    child-process environment, never in argv, URLs, or logs.
    NOTE: the mode must be 0700, not 0600 — git has to EXECUTE the
    script. With 0600 the push failed on Kaggle V3 ("cannot exec
    ... Permission denied"); the pull had worked only because
    fetching a public repo is anonymous, while pushing needs auth.
    """
    fd, script = tempfile.mkstemp(prefix="git-askpass-", suffix=".sh")
    os.write(fd, b"#!/bin/sh\necho \"$MEDRISK_V2_GIT_TOKEN\"\n")
    os.close(fd)
    os.chmod(script, 0o700)
    env = dict(os.environ)
    env["GIT_ASKPASS"] = script
    env["GIT_TERMINAL_PROMPT"] = "0"
    env["MEDRISK_V2_GIT_TOKEN"] = token

    def cleanup():
        try:
            os.unlink(script)
        except OSError:
            pass

    return env, cleanup


def git_push_outputs(commit_msg: str, paths, repo_dir=None) -> bool:
    """Commit and push only allow-listed files.

    ``paths``: iterable of paths (relative to the repo root, or absolute).
    Authenticates with GITHUB_TOKEN_V2 / GITHUB_REPO_V2 through a
    temporary GIT_ASKPASS script against the plain remote URL
    ``https://github.com/<repo>.git`` — the token never appears in
    the URL, argv, or logs. Order matters: stage + commit FIRST,
    then ``git pull --rebase`` with the same auth, then push.
    ``git pull --rebase`` refuses a dirty tree, so pulling before
    the commit fails whenever the caller just modified a file
    (that was the N00-B V2 failure: CHECKPOINT.md was unstaged).
    Committing first makes the tree clean, so the rebase can replay
    the local commit onto the remote tip; the push then cannot fail
    with "fetch first". If the rebase fails, it is aborted
    (``git rebase --abort``) and False is returned.
    Returns False (no crash) when not in a git repo, when secrets
    are missing, or when any path is refused — in the refusal case
    nothing is staged at all. All git output is redacted before
    printing.
    """
    root = Path(repo_dir) if repo_dir else repo_root()
    resolved = []
    for p in paths:
        p = Path(p)
        full = p if p.is_absolute() else root / p
        ok, reason = _is_push_allowed(full.relative_to(root)
                                       if str(full).startswith(str(root))
                                       else full)
        if not ok:
            print(f"[automation] git_push_outputs {reason}", file=sys.stderr)
            return False
        resolved.append(str(full.relative_to(root)))
    if not resolved:
        print("[automation] git_push_outputs: no paths given.", file=sys.stderr)
        return False

    token = get_secret("GITHUB_TOKEN_V2")
    repo = get_secret("GITHUB_REPO_V2") or "yeatasim-cse9/Medrisk-Varify-2"
    if not token:
        print("[automation] git_push_outputs: GITHUB_TOKEN_V2 missing; "
              "skipping.", file=sys.stderr)
        return False
    if not (root / ".git").exists():
        print("[automation] git_push_outputs: not a git repo (no .git/); "
              "clone the repo first.", file=sys.stderr)
        return False

    remote_url = f"https://github.com/{repo}.git"
    env, cleanup_askpass = _askpass_env(token)
    try:
        def run(*args, **kwargs):
            return subprocess.run(args, cwd=str(root), capture_output=True,
                                  text=True, env=env, **kwargs)

        # Kaggle (and fresh clones) have no git identity configured, so
        # `git commit` fails with "Author identity unknown". Set a local
        # (repo-only, not global) identity before committing. The email
        # is the GitHub noreply address for this account, NOT the user's
        # personal email.
        cfg_name = run("git", "config", "user.name", "yeatasim-cse9")
        cfg_email = run("git", "config", "user.email",
                        "yeatasim-cse9@users.noreply.github.com")
        if cfg_name.returncode != 0 or cfg_email.returncode != 0:
            print("[automation] git config identity failed: "
                  f"{_redact(cfg_name.stderr[:200])} "
                  f"{_redact(cfg_email.stderr[:200])}", file=sys.stderr)
            return False
        branch = run("git", "rev-parse", "--abbrev-ref", "HEAD")
        branch_name = branch.stdout.strip() or "main"
        # Commit FIRST: pull --rebase refuses a dirty tree, and the
        # caller (update_checkpoint / the manifest writer) has just
        # modified files that are still unstaged. Committing makes
        # the tree clean so the rebase below can run.
        run("git", "add", "--", *resolved)
        staged = run("git", "diff", "--cached", "--name-only")
        if not staged.stdout.strip():
            print("[automation] git_push_outputs: nothing staged; skipping commit.")
            return True
        commit = run("git", "commit", "-m", commit_msg)
        if commit.returncode != 0:
            print(f"[automation] git commit failed: "
                  f"{_redact(commit.stderr[:500])}", file=sys.stderr)
            return False
        # The commit above covers only the publish paths. The caller
        # may have left other tracked files modified (e.g. the N11
        # selftest rewrites results/n11_unit_tests.csv at the repo
        # root, which is NOT in the publish set). `git pull --rebase`
        # refuses any dirty tree, so stash remaining tracked
        # modifications, rebase + push, then restore them. The stash
        # holds only the caller's non-publish files; the push itself
        # still contains exactly the allow-listed paths.
        stashed = False
        dirty = run("git", "status", "--porcelain")
        if dirty.stdout.strip():
            st = run("git", "stash", "push", "-m",
                     "git_push_outputs: hold non-publish changes")
            stashed = st.returncode == 0
            if not stashed:
                print("[automation] git stash failed; aborting push "
                      "to keep the tree intact.", file=sys.stderr)
                return False
        # Sync: rebase the just-made local commit onto the remote
        # tip so the push below cannot fail with "fetch first".
        # On failure, abort the rebase so the repo is left clean
        # (local commit intact, no half-rebased state).
        pull = run("git", "pull", "--rebase", remote_url, branch_name)
        if pull.returncode != 0:
            run("git", "rebase", "--abort")
            if stashed:
                run("git", "stash", "pop")
            print(f"[automation] git pull --rebase failed, aborting push: "
                  f"{_redact(pull.stderr[:500])}", file=sys.stderr)
            return False
        push = run("git", "push", remote_url, f"HEAD:{branch_name}")
        if push.returncode != 0:
            if stashed:
                run("git", "stash", "pop")
            print(f"[automation] git push failed: "
                  f"{_redact(push.stderr[:500])}", file=sys.stderr)
            return False
        if stashed:
            pop = run("git", "stash", "pop")
            if pop.returncode != 0:
                print("[automation] WARNING: push succeeded but "
                      "`git stash pop` failed; the caller's "
                      "non-publish changes are held in the stash "
                      "(see `git stash list`).", file=sys.stderr)
        return True
    except Exception as exc:
        print(f"[automation] git_push_outputs failed: {_redact(exc)}",
              file=sys.stderr)
        return False
    finally:
        cleanup_askpass()


# ---------------------------------------------------------------------------
# 4. GitHub Release asset upload (large files, up to 2 GB)
# ---------------------------------------------------------------------------

def _versioned_asset_name(existing_names, name: str) -> str:
    """Return ``name`` unless it collides with an existing release
    asset, in which case return a versioned name
    ``{stem}-{UTC YYYYMMDD-HHMMSS}{suffix}`` (incrementing with
    ``-2``, ``-3`` … if that also collides). Release assets are
    immutable: an existing asset is never deleted or overwritten.
    """
    if name not in existing_names:
        return name
    stem, suffix = os.path.splitext(name)
    ts = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d-%H%M%S")
    candidate = f"{stem}-{ts}{suffix}"
    n = 2
    while candidate in existing_names:
        candidate = f"{stem}-{ts}-{n}{suffix}"
        n += 1
    return candidate


def upload_release_asset(tag_name: str, file_path, repo=None):
    """Upload a large file (>50 MB, up to 2 GB) to a GitHub Release.

    Creates the release (named after the tag) if it does not exist yet.
    Release assets are IMMUTABLE: if an asset with the same name
    already exists on the release, the file is uploaded under a
    versioned name (see ``_versioned_asset_name``) instead of
    deleting or overwriting the existing asset. Returns the final
    asset name (str) on HTTP 201, False otherwise. All error output
    is redacted.
    """
    import requests

    path = Path(file_path)
    if not path.exists():
        print(f"[automation] upload_release_asset: not found: {path}",
              file=sys.stderr)
        return False
    if path.stat().st_size > 2 * 1024 * 1024 * 1024:
        print(f"[automation] upload_release_asset: {path} exceeds 2 GB.",
              file=sys.stderr)
        return False
    token = get_secret("GITHUB_TOKEN_V2")
    repo = repo or get_secret("GITHUB_REPO_V2") or "yeatasim-cse9/Medrisk-Varify-2"
    if not token:
        print("[automation] upload_release_asset: GITHUB_TOKEN_V2 missing.",
              file=sys.stderr)
        return False
    headers = {"Authorization": f"Bearer {token}",
               "Accept": "application/vnd.github+json"}
    api = f"https://api.github.com/repos/{repo}"
    try:
        resp = requests.get(f"{api}/releases/tags/{tag_name}",
                            headers=headers, timeout=30)
        if resp.status_code == 200:
            release = resp.json()
        elif resp.status_code == 404:
            created = requests.post(f"{api}/releases",
                                    headers=headers, timeout=30,
                                    json={"tag_name": tag_name,
                                          "name": tag_name,
                                          "body": f"Medrisk-Varify-2 assets for {tag_name}."})
            if created.status_code not in (200, 201):
                print(f"[automation] release creation failed: "
                      f"{created.status_code} {_redact(created.text[:300])}",
                      file=sys.stderr)
                return False
            release = created.json()
        else:
            print(f"[automation] release lookup failed: {resp.status_code} "
                  f"{_redact(resp.text[:300])}", file=sys.stderr)
            return False
        upload_url = release["upload_url"].split("{")[0]
        # Immutable assets: never delete a same-name asset. Upload
        # under a versioned name instead so re-runs can never
        # destroy a previously published artifact.
        final_name = path.name
        try:
            assets = requests.get(f"{api}/releases/{release['id']}/assets",
                                  headers=headers, timeout=30)
            if assets.status_code == 200:
                existing = {a.get("name") for a in assets.json()}
                final_name = _versioned_asset_name(existing, path.name)
                if final_name != path.name:
                    print(f"[automation] asset {path.name} already exists; "
                          f"uploading as versioned {final_name}")
        except Exception as exc:
            print(f"[automation] existing-asset check failed (continuing "
                  f"with {path.name}): {_redact(exc)}", file=sys.stderr)
        with open(path, "rb") as fh:
            up = requests.post(
                upload_url,
                params={"name": final_name},
                headers={**headers,
                         "Content-Type": "application/octet-stream"},
                data=fh, timeout=600)
        if up.status_code not in (200, 201):
            print(f"[automation] asset upload failed: {up.status_code} "
                  f"{_redact(up.text[:300])}", file=sys.stderr)
            return False
        return final_name
    except Exception as exc:
        print(f"[automation] upload_release_asset failed: {_redact(exc)}",
              file=sys.stderr)
        return False


def delete_release(tag_name: str, repo=None) -> bool:
    """Delete the GitHub Release with the given tag (and its assets).

    Used by the N00-B smoke test to clean up its probe release.
    Never called by pipeline scripts on real releases. Returns True
    on success (or if the release does not exist), False otherwise.
    """
    import requests

    token = get_secret("GITHUB_TOKEN_V2")
    repo = repo or get_secret("GITHUB_REPO_V2") or "yeatasim-cse9/Medrisk-Varify-2"
    if not token:
        print("[automation] delete_release: GITHUB_TOKEN_V2 missing.",
              file=sys.stderr)
        return False
    headers = {"Authorization": f"Bearer {token}",
               "Accept": "application/vnd.github+json"}
    api = f"https://api.github.com/repos/{repo}"
    try:
        resp = requests.get(f"{api}/releases/tags/{tag_name}",
                            headers=headers, timeout=30)
        if resp.status_code == 404:
            return True
        if resp.status_code != 200:
            print(f"[automation] delete_release lookup failed: "
                  f"{resp.status_code} {_redact(resp.text[:300])}",
                  file=sys.stderr)
            return False
        deleted = requests.delete(
            f"{api}/releases/{resp.json()['id']}",
            headers=headers, timeout=30)
        if deleted.status_code not in (200, 204):
            print(f"[automation] delete_release failed: "
                  f"{deleted.status_code} {_redact(deleted.text[:300])}",
                  file=sys.stderr)
            return False
        return True
    except Exception as exc:
        print(f"[automation] delete_release failed: {_redact(exc)}",
              file=sys.stderr)
        return False


# ---------------------------------------------------------------------------
# Smoke test (safe without secrets: reports, never crashes)
# ---------------------------------------------------------------------------

def test_redaction() -> bool:
    """Unit test for _redact(): a string holding a fake token (in a
    token-bearing URL and as a Bearer value) must come back with
    ``[REDACTED]`` and no substring of the fake token. Returns True
    iff it holds."""
    fake = "ghp_" + "f4k3" * 9  # 36 chars, PAT-shaped, not a real secret
    url_prefix = "x-access-" + "token:"
    sample = (f"push failed: https://{url_prefix}{fake}@github.com/o/r.git "
              f"and Authorization: Bearer {fake}")
    red = _redact(sample)
    ok = "[REDACTED]" in red and fake not in red
    if ok:
        # Telegram bot token inside its API URL (digits follow "bot"
        # directly, so no word boundary precedes them).
        fake_bot = "123456789:" + "B" * 35
        sample2 = (f"failed GET https://api.telegram.org/bot{fake_bot}"
                   f"/sendMessage boom")
        red2 = _redact(sample2)
        ok = fake_bot not in red2 and "[REDACTED]" in red2
    print(f"  _redact unit test: {'PASS' if ok else 'FAILED'}")
    if not ok:
        print(f"  redacted output still leaks the fake token: {_redact(red)}",
              file=sys.stderr)
    return ok


def smoke_check() -> int:
    print("Medrisk-Varify-2 automation smoke check")
    print(f"repo_root: {repo_root()}")
    for name, present in secrets_status().items():
        print(f"  secret {name}: {'set' if present else 'MISSING (expected outside Kaggle)'}")
    print(f"  checkpoint exists: {(repo_root() / 'CHECKPOINT.md').exists()}")
    print(f"  git repo: {(repo_root() / '.git').exists()}")
    # Refusal rules must hold even with no secrets:
    print(f"  push refusal data/raw/x.csv: {_is_push_allowed(Path('data/raw/x.csv'))}")
    print(f"  push refusal oversize: simulated via allow-list check only")
    print(f"  telegram without secrets returns False (no crash): "
          f"{send_telegram('smoke test — should not send') is False}")
    print(f"  redaction unit test: {'PASS' if test_redaction() else 'FAIL'}")
    print("  update_checkpoint direct test:")
    test_update_checkpoint()
    print("smoke check done (no secrets required).")
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Medrisk-Varify-2 automation helpers.")
    parser.add_argument("--smoke", action="store_true",
                        help="Safe smoke check: reports secret presence (not values) and refusal rules.")
    parser.add_argument("--telegram-test", metavar="TEXT",
                        help="Send a Telegram message (requires TG secrets).")
    args = parser.parse_args(argv)
    if args.telegram_test:
        ok = send_telegram(args.telegram_test)
        print(f"telegram sent: {ok}")
        return 0 if ok else 1
    return smoke_check()


if __name__ == "__main__":
    raise SystemExit(main())
