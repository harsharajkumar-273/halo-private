# Submission

<!-- One page at most. This file says in words what submission.yaml says in fields, so keep the two in step:
update this file in the same commit as the manifest, and state no number here that the manifest does not hold. -->

## Track

- Track: ft-gemma
- Model: google/gemma-4-26B-A4B-it
- Category (optimization tracks): n/a
- Reference row (optimization tracks): n/a
- Best-use tracks: modal, nebius, openrouter, lovable, white-circle
- Team lead: @harsharajkumar-273
- Branch of the public fork that holds the final code: pixelfix

## What changed and why

PixelFix adds a Halo environment for repairing CSS layout bugs: overflow, overlapping elements and broken responsive layouts (`pixelfix/pixelfix/halo_env.py`, registered by `pixelfix/scripts/train_pixelfix.py`; Halo itself is unchanged). A repair counts only if the bug is gone on screen widths, text lengths and UI states unseen in training **and** nothing else on the page broke. Both are checked in Chromium against a contract recorded from the original page. We trained Gemma 4 26B-A4B with Halo 1.3.0 environmental GRPO (LoRA r64), with fixed vs sampled browser conditions in the reward at a matched render budget. RL improved held-out success, but most of the gain at default reasoning effort was budget management: low reasoning effort with a 1,536-token thinking cap, with no training, does more. With the cap, the RL adapter keeps a smaller gain on every eval set. Full writeup: `pixelfix/competition/SUBMISSION.md`.

## Result

Held-out task success, base model → RL adapter (fixed conditions, step 25). Setup: vLLM 0.32, merged bf16 weights, low effort + 1,536-token thinking cap, temperature 0, 4,096 reply tokens per turn, 10 turns, 8 renders, 1× H200. Each low-effort row is the mean of 3 independent runs; training seed 42.

- Big multi-bug pages (headline, 128 tasks): 55.5% → 59.9%
- Real-world MDN pages (203 tasks): 66.8% → 71.6%
- Single-bug pages (165 tasks): 95.2% → 98.4%
- Default reasoning, 1 run each: big 25.8% → 29.7%, real-world 50.7% → 57.6%, single-bug 88.5% → 95.2%

## How to reproduce

```bash
PIXELFIX_LOCAL=1 bash pixelfix/deploy/hf_eval_entry.sh --run-name ours --adapter-repo hrajkum/pixelfix-adapters --adapter fixed_ckpt25 --score --reasoning low-cap
```

Run it in Halo's public vLLM image (`public.ecr.aws/whitecircle/halo:vllm-0.32.0-1.3.0`) on 1 GPU. We measured on H200; it takes about 165 minutes (3 seeds × 3 sets). Drop the two `--adapter` options to score the base model. Retraining (2 GPUs): `bash pixelfix/deploy/whitehalo/train.sh configs/gemma4_fixed_grpo.yaml 25`. Instructions for both: `pixelfix/deploy/whitehalo/README.md`.

## What it builds on

Nothing from other participants. Halo 1.3.0 and its Gemma 4 recipe; Playwright/Chromium; MDN example pages (CC0) for the real-world eval set.

## Limits

- One training seed per regime; training stopped at step 25 of 60.
- Eval noise is large on big pages (runs of one configuration differ by up to 12 points), so only the single-bug gain is significant once run noise is included.
- Text observations, Chromium and Gemma 4 only.
- Elements the agent adds are not checked.
- Fresh items (seed 7, 290 single-bug tasks, one run each): base 89.3% vs RL 87.9% (−1.4, CI −4.4 to +1.6). The single-bug benchmark gain did not carry over to regenerated items. The generator makes single-bug items only, so the multi-bug gains have no fresh-item test.
- No measurable loss of general capability (both models with the thinking cap, one run each): IFEval 92.2 vs 93.0, GSM8K 95.5 vs 96.0, MMLU 90.5 vs 90.4, PyFix tool use 72.2 vs 75.9; every 95% interval includes zero.

## Acknowledgment

<!-- Filled once per participant, after reading the Competition Terms and the README of this branch. -->

- Rules read and accepted by: @harsharajkumar-273, 2026-12-05
