#!/usr/bin/env python3
"""Medrisk-Varify-2 N00-B verification script (Kaggle CPU, 0 GPU hours).

Extends the Day 1 smoke test into the full N00-B environment
verification. Five phases; ANY phase failure exits 1 with a clear
message. Nothing here ever touches ``main``: the write probe lives
on a scratch branch that is deleted afterwards, and the release
probe is deleted after verification.

Phase A — connectivity (as Day 1): Telegram send via the phase-2
  bot (TG_BOT_TOKEN_V2 / TG_CHAT_ID_V2) + GitHub repo read with
  GITHUB_TOKEN_V2. Pass: Telegram 200 and GitHub 200.
Phase B — authenticated write + readback: create scratch branch
  ``n00b-writeback-probe`` from main HEAD, create
  ``tests/writeback_probe_<timestamp>.json`` on that branch, GET it
  back and byte-compare, then DELETE the branch.
Phase C — release upload verification: create release tag
  ``n00b-probe-<timestamp>``, upload the tiny probe file with
  ``upload_release_asset()``, list the release assets to verify it
  is there, then DELETE the release.
Phase D — checkpoint sync: ``update_checkpoint()`` for N00-B DONE
  and ``git_push_outputs()`` for CHECKPOINT.md (tests the askpass +
  rebase push end-to-end). Fails clearly when not in a git repo.
Phase E — no-fallback proof (local-only, also runs under
  ``--dry_run``): source-scan ``utils/automation.py`` and this file
  asserting no ``get_secret()`` call passes a plain phase-1 name
  (GITHUB_TOKEN, GITHUB_REPO, TG_BOT_TOKEN, TG_CHAT_ID), no
  token-bearing URL pattern remains, and no alias map remains;
  plus the ``_redact()`` unit test.

``--dry_run`` runs Phase E plus a secret-presence report only and
makes no network calls, so it works locally. Never prints a secret
value; all API error bodies are redacted.

The run writes ``manifests/n00b_verification_<timestamp>.json`` —
the evidence record for gates G01–G15 (phase results, environment,
source commit, secret-presence booleans only, never values) — and
pushes it after Phase D. The manifest is immutable: each run writes
a new timestamped file, never overwrites.
"""
import argparse
import base64
import datetime
import json
import platform
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "utils"))
import automation as auto  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent
PROBE_BRANCH = "n00b-writeback-probe"

# The forbidden token-URL fragment is built by concatenation on
# purpose: Phase E asserts the literal never appears in source.
_FORBIDDEN_URL_FRAGMENT = "x-access-" + "token:"
_PLAIN_SECRET_CALL = re.compile(
    r"""get_secret\(\s*['"](GITHUB_TOKEN|GITHUB_REPO|TG_BOT_TOKEN|TG_CHAT_ID)['"]\s*\)""")


def _utc_ts() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d-%H%M%S")


def _gh(token, method, path, **kwargs):
    """One GitHub API call. Returns (status, parsed JSON or {}).
    Error bodies are redacted before printing."""
    import requests

    url = f"https://api.github.com{path}"
    headers = {"Authorization": f"Bearer {token}",
               "Accept": "application/vnd.github+json"}
    try:
        resp = requests.request(method, url, headers=headers,
                                timeout=60, **kwargs)
    except Exception as exc:
        print(f"[smoke] GitHub API {method} {path} failed: "
              f"{auto._redact(exc)}", file=sys.stderr)
        return 0, {}
    try:
        data = resp.json()
    except Exception:
        data = {}
    if resp.status_code >= 400:
        print(f"[smoke] GitHub API {method} {path} -> "
              f"{resp.status_code}: {auto._redact(resp.text[:300])}",
              file=sys.stderr)
    return resp.status_code, data


def phase_e_no_fallback_proof() -> bool:
    """Phase E: source-scan + redaction unit test. Local-only."""
    print("[phase E] no-fallback proof: source scan + _redact unit test")
    ok = True
    for rel in ("utils/automation.py", "scripts/00_smoke_test.py"):
        text = (REPO_ROOT / rel).read_text(encoding="utf-8")
        bad_calls = _PLAIN_SECRET_CALL.findall(text)
        if bad_calls:
            print(f"[phase E] FAIL: {rel} still calls get_secret() with "
                  f"plain phase-1 name(s): {sorted(set(bad_calls))}",
                  file=sys.stderr)
            ok = False
        if _FORBIDDEN_URL_FRAGMENT in text:
            print(f"[phase E] FAIL: {rel} still contains a token-bearing "
                  f"URL pattern", file=sys.stderr)
            ok = False
        if rel.endswith("automation.py") and "_V2_ALIASES" in text:
            print(f"[phase E] FAIL: {rel} still defines the _V2_ALIASES "
                  f"fallback map", file=sys.stderr)
            ok = False
    if not auto.test_redaction():
        print("[phase E] FAIL: _redact unit test", file=sys.stderr)
        ok = False
    print(f"[phase E] {'PASS' if ok else 'FAIL'}")
    return ok


def phase_a_connectivity(token, repo) -> bool:
    """Phase A: Telegram send + GitHub repo read."""
    print("[phase A] connectivity: Telegram + GitHub read")
    ok_tg = auto.send_telegram("Medrisk-Varify-2 N00-B verification: Phase A OK")
    print(f"[phase A] Telegram send: {'200' if ok_tg else 'FAILED'}")
    status, data = _gh(token, "GET", f"/repos/{repo}")
    ok_gh = status == 200 and data.get("full_name") == repo
    print(f"[phase A] GitHub repo read: {status} "
          f"(full_name={data.get('full_name')})")
    ok = bool(ok_tg and ok_gh)
    print(f"[phase A] {'PASS' if ok else 'FAIL'}")
    return ok


def phase_b_writeback(token, repo) -> bool:
    """Phase B: scratch-branch write + readback + branch delete."""
    print("[phase B] authenticated write + readback (scratch branch only)")
    ts = _utc_ts()
    probe_path = f"tests/writeback_probe_{ts}.json"
    payload = {"probe": "n00b-writeback", "repo": repo,
               "created_utc": ts, "branch": PROBE_BRANCH}
    content = json.dumps(payload, indent=2).encode()

    # Best-effort cleanup of a stale probe branch from a failed run.
    _gh(token, "DELETE", f"/repos/{repo}/git/refs/heads/{PROBE_BRANCH}")
    try:
        status, main_ref = _gh(token, "GET", f"/repos/{repo}/git/ref/heads/main")
        if status != 200:
            print("[phase B] FAIL: cannot read main HEAD", file=sys.stderr)
            return False
        head_sha = main_ref["object"]["sha"]
        status, _ = _gh(token, "POST", f"/repos/{repo}/git/refs",
                         json={"ref": f"refs/heads/{PROBE_BRANCH}",
                               "sha": head_sha})
        if status != 201:
            print("[phase B] FAIL: cannot create probe branch", file=sys.stderr)
            return False
        print(f"[phase B] probe branch {PROBE_BRANCH} created from {head_sha[:12]}")
        status, created = _gh(
            token, "PUT", f"/repos/{repo}/contents/{probe_path}",
            json={"message": f"N00-B writeback probe {ts}",
                  "content": base64.b64encode(content).decode(),
                  "branch": PROBE_BRANCH})
        if status not in (200, 201):
            print("[phase B] FAIL: cannot create probe file", file=sys.stderr)
            return False
        print(f"[phase B] probe file created: {probe_path}")
        status, fetched = _gh(
            token, "GET",
            f"/repos/{repo}/contents/{probe_path}?ref={PROBE_BRANCH}")
        if status != 200:
            print("[phase B] FAIL: cannot read probe file back", file=sys.stderr)
            return False
        back = base64.b64decode(fetched.get("content", ""))
        if back != content:
            print("[phase B] FAIL: readback bytes differ from what was "
                  "written", file=sys.stderr)
            return False
        print("[phase B] readback byte-compare: MATCH")
        print("[phase B] PASS")
        return True
    finally:
        status, _ = _gh(token, "DELETE",
                         f"/repos/{repo}/git/refs/heads/{PROBE_BRANCH}")
        print(f"[phase B] probe branch deleted (HTTP {status})")


def phase_c_release(token, repo) -> bool:
    """Phase C: probe release upload + asset listing + release delete."""
    print("[phase C] release upload verification (probe release only)")
    ts = _utc_ts()
    tag = f"n00b-probe-{ts}"
    probe = {"probe": "n00b-release", "repo": repo, "created_utc": ts}
    tmp = Path(tempfile.gettempdir()) / f"n00b_probe_{ts}.json"
    tmp.write_text(json.dumps(probe, indent=2), encoding="utf-8")
    try:
        final_name = auto.upload_release_asset(tag, tmp)
        if not final_name:
            print("[phase C] FAIL: upload_release_asset returned False",
                  file=sys.stderr)
            return False
        print(f"[phase C] uploaded asset: {final_name}")
        status, release = _gh(token, "GET", f"/repos/{repo}/releases/tags/{tag}")
        if status != 200:
            print("[phase C] FAIL: cannot read probe release back",
                  file=sys.stderr)
            return False
        status, assets = _gh(token, "GET",
                              f"/repos/{repo}/releases/{release['id']}/assets")
        names = [a.get("name") for a in assets] if status == 200 else []
        if final_name not in names:
            print(f"[phase C] FAIL: asset {final_name} not in release "
                  f"asset list {names}", file=sys.stderr)
            return False
        print(f"[phase C] asset verified in release asset list: {names}")
        print("[phase C] PASS")
        return True
    finally:
        tmp.unlink(missing_ok=True)
        ok = auto.delete_release(tag)
        print(f"[phase C] probe release {tag} deleted: {ok}")


def phase_d_checkpoint_sync() -> bool:
    """Phase D: update_checkpoint (N00-B DONE) + git push of
    CHECKPOINT.md. Fails clearly when not in a git repo."""
    print("[phase D] checkpoint sync: update_checkpoint + git push")
    ok = auto.update_checkpoint(
        "N00-B", "DONE", 0.0,
        "scripts/00_smoke_test.py",
        "N00-B phases A-C PASS; write+readback+release verified",
        "N00-B DONE: phases A-C PASS on Kaggle CPU, 0 GPU-h",
    )
    if not ok:
        print("[phase D] FAIL: update_checkpoint returned False",
              file=sys.stderr)
        return False
    print("[phase D] CHECKPOINT.md updated to N00-B DONE")
    if not (REPO_ROOT / ".git").exists():
        print("[phase D] FAIL: not in a git repo (no .git/ in "
              f"{REPO_ROOT}); clone the repo before running Phase D",
              file=sys.stderr)
        return False
    pushed = auto.git_push_outputs(
        "N00-B: checkpoint sync after verification",
        ["CHECKPOINT.md"])
    if not pushed:
        print("[phase D] FAIL: git_push_outputs returned False",
              file=sys.stderr)
        return False
    print("[phase D] CHECKPOINT.md pushed")
    print("[phase D] PASS")
    return True


def _git_head_sha() -> str:
    try:
        out = subprocess.run(["git", "rev-parse", "HEAD"],
                             cwd=str(REPO_ROOT), capture_output=True,
                             text=True, timeout=30)
        return out.stdout.strip() if out.returncode == 0 else "unknown (not a git repo)"
    except Exception:
        return "unknown (git rev-parse failed)"


def _write_manifest(results) -> Path | None:
    """Write the timestamped, non-sensitive N00-B verification
    manifest. Phase results, environment, source commit and secret
    presence booleans only — never any secret value. Each run writes
    a new file; nothing is ever overwritten. Returns the manifest
    path, or None on failure."""
    ts = _utc_ts()
    import requests  # version info only
    manifest = {
        "run": "N00-B",
        "repo": auto.get_secret("GITHUB_REPO_V2") or "yeatasim-cse9/Medrisk-Varify-2",
        "created_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "phases": results,
        "overall": "PASS" if all(results.values()) else "FAIL",
        "environment": {
            "python": sys.version.split()[0],
            "platform": platform.platform(),
            "requests": getattr(requests, "__version__", "unknown"),
            "source_commit": _git_head_sha(),
        },
        "secrets_present": auto.secrets_status(),
        "gpu_hours": 0.0,
        "gpu_note": "CPU notebook (Accelerator: None); no GPU used by this script",
        "gates": "G01-G15 (see docs/QUALITY_GATES.md)",
    }
    path = REPO_ROOT / "manifests" / f"n00b_verification_{ts}.json"
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        print(f"[smoke] verification manifest written: {path}")
        return path
    except Exception as exc:
        print(f"[smoke] FAIL: cannot write manifest: {exc}", file=sys.stderr)
        return None


def main() -> int:
    ap = argparse.ArgumentParser(description="Medrisk-Varify-2 N00-B verification.")
    ap.add_argument("--dry_run", action="store_true",
                    help="Phase E + secret presence only; no network calls.")
    args = ap.parse_args()

    # Phase E runs first and also under --dry_run: fail fast, no network.
    if not phase_e_no_fallback_proof():
        print("[smoke] N00-B verification FAILED at Phase E.")
        return 1

    status = auto.secrets_status()
    print("[smoke] V2 secrets present:", status)
    if args.dry_run:
        print("[smoke] dry_run: Phase E PASS, no network calls, exit 0.")
        return 0

    repo = auto.get_secret("GITHUB_REPO_V2") or "yeatasim-cse9/Medrisk-Varify-2"
    token = auto.get_secret("GITHUB_TOKEN_V2")
    if not token:
        print("[smoke] FAIL: GITHUB_TOKEN_V2 is missing. V2 code never "
              "falls back to the phase-1 token; add the V2-only PAT as "
              "Kaggle Secret GITHUB_TOKEN_V2 and re-run.", file=sys.stderr)
        return 1

    results = {}
    results["E"] = True  # reached here only if Phase E passed
    results["A"] = phase_a_connectivity(token, repo)
    results["B"] = phase_b_writeback(token, repo) if results["A"] else False
    results["C"] = phase_c_release(token, repo) if results["B"] else False
    results["D"] = phase_d_checkpoint_sync() if results["C"] else False
    print("[smoke] N00-B phases:", results)
    manifest_path = _write_manifest(results)
    manifest_pushed = False
    if manifest_path is not None:
        manifest_pushed = auto.git_push_outputs(
            "N00-B: verification manifest",
            [str(manifest_path.relative_to(REPO_ROOT))])
        print(f"[smoke] verification manifest pushed: {manifest_pushed}")
    ok = all(results.values()) and manifest_pushed
    print(f"[smoke] N00-B verification {'PASSED' if ok else 'FAILED'}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
