# N14 — Reproduction Commands

Every command needed to reproduce the N14 audit from the pinned
sources. All paths are relative to the repo root
(`yeatasim-cse9/Medrisk-Varify-2`). CPU only; GPU = 0.

## Environment

- Python 3.13 (Kaggle) / local venv `~/workspace/.n7-venv`
  (numpy 2.5.5, scipy 1.18.1, pandas 3.1.2, pyarrow 26.0.1).
- Seed: 20261207. No model is invoked; no GPU is used.
- Review baseline: V2 HEAD
  `038c2f12fcebef7e175d77caf6b56d01f510e749`.
- Phase 1 frozen commit:
  `2e4e8ecd32d33333fb8a0577b509a2ab4e760519`.

## 1. Verify the pinned sources

```bash
# Protocol (SHA-256 must match the config)
sha256sum ~/workspace/user/files/N14.md
# 71d2c04f59c35dd9feba8d0027f7b093f6d26c1f6fab4e2ba5f95e883ed08f15

# Phase 1 reference clone (detached at the frozen commit,
# push disabled — read-only)
cd ~/workspace/.n7-work/mrv_phase1_reference
git rev-parse HEAD
# 2e4e8ecd32d33333fb8a0577b509a2ab4e760519
git remote -v   # push URL must be DISABLED
```

## 2. Verify the five hash-verified caches (protocol §8)

```bash
cd ~/workspace/.n7-work/phase1_cache
sha256sum hc_item_profiles.parquet e1_mei_scores.parquet \
    hc_window_scores.parquet e3_native_scores.parquet \
    e4_medhallu_scores.parquet
# e61efb9ecbdd9e371fb58cece8c35417f3880dc16e19e5347fe3f0e7451e532f
# 4f1b096a4ec1ebe763246acdb1dfd2243472b09147f00a616e499c606a857494
# 92ff26cba12e731116f2ef2c612cc0a07a4ce5a93ba1c062ab493e1aeac6b6aa
# 2eb70fe785dde9c0e1b2f7b3fdcb4bbd1941f8afc4575403f4678ca2f7cae4dd
# 39d1e6891628bb76a50f484e698c7f4936cddfd3beb8cbe0eef6d91a78220b6b
```

`m1_7b_scores.parquet` and `n6_scores.parquet` remain
BLOCKED_SCHEMA_PENDING; N6 claims stay REPORTED_ONLY.

## 3. Run the tests

```bash
cd ~/workspace/medrisk-verify-2
~/workspace/.n7-venv/bin/python -m pytest tests/test_n14_audit.py -q
# 46 tests implementing T14-01..T14-36 (functional tests, temp
# dirs, no network except T14-04's 404 check)

# Full suite (all stages)
~/workspace/.n7-venv/bin/python -m pytest -q
```

## 4. Selftest and dry run (prep; DRAFT config)

```bash
~/workspace/.n7-venv/bin/python \
    scripts/14_final_scientific_audit.py --selftest \
    --config configs/n14_config.json
# Outputs go to a TEMP directory; repo-root evidence CSVs are
# never rewritten.

~/workspace/.n7-venv/bin/python \
    scripts/14_final_scientific_audit.py --dry_run \
    --config configs/n14_config.json
# Exit 0 while DRAFT; prints the config fingerprint.
```

## 5. Bounded cache replay (the independent check)

```bash
~/workspace/.n7-venv/bin/python <<'EOF'
import sys
sys.path.insert(0, '.')
import pandas as pd
from utils import crossfit

profiles = pd.read_parquet(
    '/home/hatch/workspace/.n7-work/phase1_cache/hc_item_profiles.parquet')
clusters = crossfit.build_canonical_clusters(profiles)
for did in ('A81_RETROSPECTIVE', 'B61_DEV_DISJOINT_AMENDED'):
    reg = crossfit.build_fold_registry(clusters, did)
    print(did, reg['fold_sizes'], reg['registry_hash'][:16])
    res = crossfit.execute_design(did, reg, clusters, 0.10, 0.05/3)
    for pol in ('mrv', 'simple_a_1mb'):
        p = res['pooled'][pol]
        print(' ', pol, 'mean_U=', p['mean_U'], 'risk=', p['risk'],
              'coverage=', p['coverage'])
EOF
# Expected registry hashes: A81 fc929f2722d16c52..., B61 959c3abe5d57cd3a...
# Expected pooled: A81 U 0.037037037037037035, risk 0.012345679012345678,
# coverage 0.014814814814814815; B61 U 0.03278688524590164,
# risk 0.01639344262295082, coverage 0.01639344262295082.
# Compare against results/n9/n9-20261209-123000-v1/
# n8_pooled_results_corrected.csv (pinned baseline).
```

## 6. Exact feasibility + Hoeffding (independent arithmetic)

```bash
~/workspace/.n7-venv/bin/python <<'EOF'
import sys
sys.path.insert(0, '.')
from utils import n14_audit as A
print('D0:', [A.min_calibration_n(k, 0.10, 0.05/3) for k in range(6)])
print('D1:', [A.min_calibration_n(k, 0.10, 0.05) for k in range(6)])
print('Hoeffding 1-sided m:', A.min_test_clusters_one_sided(0.05))
print('Hoeffding 2-sided m:', A.min_test_clusters_two_sided(0.05))
EOF
# Expected: D0 [39, 58, 75, 91, 106, 120]; D1 [29, 46, 61, 76, 89, 103];
# Hoeffding 2397 / 2952.
```

## 7. Full audit (only after lock)

```bash
# Lock first (separate step, not part of this script): set
# protocol_status LOCKED, expected_run_id, lock_hash, allow_push
# (fixed at lock — flipping it later changes the fingerprint).
~/workspace/.n7-venv/bin/python \
    scripts/14_final_scientific_audit.py --full_audit \
    --config configs/n14_config.json --run_id <locked_run_id> \
    --no_push --no_telegram
```

## 8. Publish (only after reviewing gates + decision)

```bash
~/workspace/.n7-venv/bin/python \
    scripts/14_final_scientific_audit.py --publish_verified \
    --config configs/n14_config.json --run_id <locked_run_id>
# Requires LOCKED + allow_push=true + fingerprint match + all
# artifact hashes verified + forbidden-content scan clean.
# Then: checkpoint row (N14) + Telegram notice (V2 secrets only).
# Post-publication closure (n14_publication_closure.json) records
# remote readback + checkpoint + Telegram status separately.
```

## 9. Verify a published run

```bash
# Artifact manifest lists every run file with SHA-256 (the
# manifest itself + run-state JSON are hashed in the freeze).
python3 -c "
import json
m = json.load(open('manifests/n14/<run_id>/n14_artifact_manifest.json'))
print('files:', m['n_files'])
f = json.load(open('manifests/n14/<run_id>/n14_evidence_freeze.json'))
print('decision:', f['decision'])
print('claim ledger sha:', f['claim_ledger_sha256'][:16])
"
# Compare each listed file's sha256sum against the manifest.
```

## Notes

- Never write to the Phase 1 repo/clone.
- Never include item scores, cluster IDs, question/source
  identifiers, raw evidence, or private correspondence in any
  output. Aggregate-only; hashes/counts only.
- Historical gates are immutable (N9-G09 FAIL; N8-G19 defect;
  N8-G20 trace gap; N8-G23 BLOCKED; N11-G22 BLOCKED; N11-G27/G28
  NOT_RUN in the run record). No force-PASS, no silent
  reclassification.
- If a pinned source fetch fails (e.g. GitHub rate limit), the
  script records it as missing and classifies it; it never
  substitutes content. Re-run the fetch later; do not edit the
  ledgers by hand.
