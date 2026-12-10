# Submission

<!-- One page at most. This file says in words what submission.yaml says in fields, so keep the two in step:
update this file in the same commit as the manifest, and state no number here that the manifest does not hold. -->

## Track

- Track: opt-gemma
- Model: google/gemma-4-26B-A4B-it
- Category (optimization tracks): async-rl
- Reference row (optimization tracks): none (no row measures async RL on Gemma 4; own benchmark)
- Best-use tracks: modal
- Team lead: @harsharajkumar-273
- Branch of the public fork that holds the final code: rollout-opt

## What changed and why

A config-only change; Halo itself is unchanged. In Halo 1.3.0 environmental GRPO on Gemma 4 26B-A4B, much rollout compute goes to turns that reach the per-turn token limit while still thinking: the turn is cut, Halo nudges and retries, and those tokens are thrown away. For text-protocol environments Halo does not report this waste (`episode/length_cutoff_turns` stays 0). Setting `rollout_max_answer_tokens: 2560` with `rollout_max_tokens: 4096` makes Halo send vLLM a `thinking_token_budget` of 1536, so vLLM ends the thought and leaves room for the answer. `reasoning_effort: low` in `environment_kwargs` is optional and adds speed. Both keys already exist in Halo. Code, benchmark and logs are in `rollout_opt/`; the writeup draft is `rollout_opt/README.md`.

## Result

Rollout-phase wall-clock time per GRPO step (32 PixelFix episodes, max 12 turns), 1x H200, 3 rounds per arm, temperature 1.0 (`rollout_opt/results/bench-hf-repeats3/`). Lower is better.

- Median round time: 538.8 s → 302.4 s (−44%); rounds 553.4 / 538.8 / 510.9 s vs 244.0 / 304.6 / 302.4 s
- Episodes per GPU-hour: 215.6 → 406.1 (1.88×)
- Wasted turns: 29.1% → 9.1%; held-out success 50.0% → 69.8%

Also measured, below the 3-repeat minimum:

- Matched 10-step GRPO, 1 run per arm, seed 42, 2x H200: mean step time 584 s baseline vs 382 s with low effort + cap; 97 vs 64 min wall-clock; truncated episodes 32% vs 8%.
- Rollout benchmark, 32 tasks x 2 rounds per arm, temperature 1.0, 1x H200: round time 542 s baseline, 350 s cap alone, 281 s low effort + cap; wasted turns 32%, 8%, 8%; episodes per GPU-hour 213, 329, 410.

## How to reproduce

```bash
python rollout_opt/bench/compare_training.py rollout_opt/results/train-train_baseline rollout_opt/results/train-train_low_cap1536 && python rollout_opt/bench/report.py rollout_opt/results/bench-v1 && python rollout_opt/bench/report.py rollout_opt/results/bench-hf-repeats3
```

This recomputes the tables from the committed logs on CPU in about 1 minute, with no token. It does not rerun the GPU measurement. The GPU measurement (H200) is `bash rollout_opt/deploy/whitehalo/bench.sh` (1 GPU) and `bash rollout_opt/deploy/whitehalo/train.sh` (2 GPUs per run). It needs an HF token and installs Playwright and Chromium at start; see `rollout_opt/deploy/whitehalo/README.md`. Our runs used Modal with the same images, flags and configs.

## What it builds on

Nothing from other participants. Halo 1.3.0 and its Gemma 4 recipe and chat template; the PixelFix environment, our own project (branch `pixelfix`).

## Limits

- Training step time has 1 run per arm; the 3-repeat result is the rollout phase. One environment (PixelFix) only.
- 10 training steps per arm, so effects on final model quality are not measured; effort and cap were trained together.
- The answer room must fit the environment's longest legitimate tool call.
- The whitehalo rerun recipe has not run on real GPUs, and the training data repo is private.

## Acknowledgment

<!-- Filled once per participant, after reading the Competition Terms and the README of this branch. -->

- Rules read and accepted by: @harsharajkumar-273, 2026-12-05
