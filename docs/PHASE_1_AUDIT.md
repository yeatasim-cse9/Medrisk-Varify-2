# Phase-1 Audit — Honest Record (MedRisk-Verify, N0–N6)

Source: the phase-1 repo `yeatasim-cse9/medrisk-verify`
(`CHECKPOINT.md`, `results/`, `manifests/`). Only the verified
numbers listed below are claimed here. Phase-1 detail lives in that
repo — do not redo finished work.

## Headline

- Pipeline 100% complete per phase-1 CHECKPOINT (8 Dec 2026):
  N0–N6 DONE, READY FOR MANUSCRIPT.
- Total GPU use: **4.423 / 40 quota-hours**. The 40-hour cap is
  shared with phase 2 (35.577 h nominal remaining).
- The record is MIXED, not all-pass. The failures below are part of
  the result, not footnotes to hide.

## N6 — optional retrieval + 7B check (8 Dec 2026)

- Runtime 48m38s, 0.800 GPU-h (Kaggle V1, T4 x2).
- Gates 3/4. **Gate 3 FAIL:** the retrieval arm has only 88 pairs —
  12 pairs got no retrieved knowledge despite 0 API failures, so
  retrieval-vs-control mixes 88 vs 100 pairs.
- 7B check (25 HC test clusters / 250 items): 7B objective 0.187 vs
  1.5B 0.201; Macro-F1 0.583 vs 0.575 — 7B slightly better, story
  unchanged.
- Open retrieval improves everything: MRV s(E) AUPRC retrieval
  0.848 vs control 0.634; paired accuracy 0.852 vs 0.670.
- Continuous ungated s(E) crushes hard-gated q(E): control paired
  accuracy 0.68 vs 0.25 (zero-tie 0.0 vs 0.65); retrieval 0.852 vs
  0.670.

## N5 — cluster CRC, certification, statistics (8 Dec 2026)

- Kaggle CPU, 128.2s, 0 GPU-h. Gates 10/10 PASS.
- E2 certified retention: HealthFC General — MRV U=0.782 (risk
  0.104) vs DeBERTa 0.564 (risk 0.122); SciFact General — MRV
  U=0.478 vs DeBERTa 0.404. Both above the preregistered +5% target.
- E2 HealthContradict: NO certified policy under any design (U=0.0)
  — an honest negative: public benchmarks lack enough independent
  high-risk clusters for α=0.05 certification.
- H1 MRV−DeBERTa Macro-F1 +0.044, 95% CI [−0.057, 0.148],
  p_Holm 0.814 — NOT significant; the +3pt criterion was NOT met.
- E3 native 3-way: SciFact +0.114 (p=0.002), HealthFC +0.100
  (p=0.001) — MRV clearly ahead on both.
- E4 MedHallu: zero-tie fraction 0.658 (658/1000 pairs);
  tie-excluded paired accuracy 0.740 (vs strict 0.253).

## Earlier failures that shaped the design

- N2 Gate 2 FAIL: truncation 91.27% (28,652/328,328 windows) —
  the 16/source cap vs ~350 candidates/item.
- N1 silent bug (found by live audit): all 20/20 HealthContradict
  dev clusters had empty evidence; fixed by a hard evidence-join
  assertion in N2.
- N2a scorer A/B: Qwen label bug (`'Unclear'` is not a single
  token) and a VRAM device-index bug were found and fixed before
  the winning scorer was locked.

## What this means for phase 2

- Do not re-run N0–N6. Build on the released caches and manifests.
- The honest negatives (E2 HealthContradict U=0.0, H1 not
  significant, N6 Gate 3 88/100) are part of the thesis story and
  must stay in the record — see `README.md`.
- Any phase-2 design must respect the same constraints: 100%
  public data, 0% new human annotation, Kaggle-only compute.
