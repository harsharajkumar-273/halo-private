# Cross-model experiment (paper §5.4), Dec 6

## Setup

- **Harness.** The same harness as the Gemma evals: `scripts/eval_checkpoint.py --modes render --max-turns 10 --max-renders 8 --max-tokens 4096 --temperature 0`.
- **Task sets.** Big pages: `data/big_bench/eval.jsonl` (128 tasks). Single-bug pages: `data/bench/eval.jsonl` (165 tasks).
- **Complete run.** gpt-oss-120b on Nebius Token Factory, default effort vs `reasoning_effort: low`.
- **Harness changes made for this run** (Gemma never triggers either, so earlier results are unaffected):
  - Per-turn logging of `finish_reason`, completion tokens and reasoning tokens.
  - DeepSeek DSML tool-call markup is translated into the `<tool>{...}</tool>` protocol, like the existing `tool_calls` rewrite for gpt-oss.
- **Records.** `runs/xmodel/gptoss_nebius_{default,low}/{big,single}/records.jsonl`. These are gitignored, so they need uploading to the HF eval-records dataset.

## gpt-oss-120b (Nebius), complete

| Set | Arm | Success | Submitted | Graded anyway | Turns / ep | Renders / ep | `length` turns | Malformed | Completion tok / ep | Prompt tok / ep |
|---|---|---|---|---|---|---|---|---|---|---|
| big | default | 14.8% | 18.0% | 71.1% | 9.77 | 4.2 | 5 / 1,250 | 27.2% | 6,555 | 51,357 |
| big | low | 53.1% | 79.7% | 64.1% | 6.75 | 1.5 | 0 / 864 | 35.4% | 2,908 | 29,576 |
| single | default | 61.8% | 63.0% | 96.4% | 8.10 | 3.2 | 0 | 30.6% | 2,278 | 14,202 |
| single | low | 90.9% | 97.6% | 92.7% | 3.92 | 0.6 | 0 | 28.9% | 632 | 5,144 |

Paired differences, low − default, with template-bootstrap CIs:

| Set | Δ success |
|---|---|
| big | **+38.3** [25.0, 51.6] |
| single | **+29.1** [21.3, 36.8] |

Graded anyway, low − default: big −7.0 [−15.6, +1.6], single −3.6 [−8.9, +1.8]. Submitted: big +61.7 [52.3, 70.3], single +34.5 [28.6, 41.0]. Source: `docs/xmodel_graded_anyway.txt`; the CIs in this file come from 4,000 template-bootstrap resamples.

Nebius does not report reasoning tokens for gpt-oss, so the per-episode reasoning count reads 0.

## Gemma 4 26B-A4B (existing records), regraded

`scripts/graded_anyway.py` on `eval_gemma4/base_vllm` vs `base_vllm_low_cap1536`, big pages:

| | Default | Low + cap | Δ |
|---|---|---|---|
| submitted | 27.3% | 77.3% | +50.0 [40.6, 58.6] |
| actual success | 25.8% | 64.1% | +38.3 [25.8, 50.0] |
| graded anyway | 63.3% | 78.1% | +14.8 [4.7, 24.2] |

## Partial runs (not used for claims)

All partial runs are in `runs/xmodel_openrouter_partial/`. They were stopped by the OpenRouter key's $8 spending limit.

- **Qwen3.8-27B** (OpenRouter → Wafer, default only): 73/128 big-page tasks, success 8%, 42% empty turns. No provider honoured any reasoning control.
- **DeepSeek V4.1 Flash** (OpenRouter → Alibaba): 40 paired big-page tasks, success 47% → 72% at low effort.
  - On Nebius, its server-side tool parser drops some tool calls, which returns empty content with `finish_reason: stop`. That makes its empty-turn counts unusable there, so it was not run on Nebius.
- **gpt-oss on OpenRouter** (DeepInfra, then Cerebras): superseded by the Nebius run.
  - In a 2-task DeepInfra smoke test, 44% of turns were empty, against about 0% on Cerebras and Nebius.

## What each provider does with reasoning controls (tested Dec 6)

| Model | `reasoning.max_tokens` (OpenRouter) | `effort: low` | `thinking_token_budget` (Nebius) |
|---|---|---|---|
| gpt-oss-120b | mapped to effort | honoured everywhere tested | rejected: server has no reasoning config |
| Qwen3.8-27B | ignored by 6 of 6 providers tested | ignored | ignored |
| DeepSeek V4.1 Flash | ignored by most providers | honoured on Alibaba; partly on Nebius `-fast` | not tested (non-fast endpoint timed out) |

## Cost

| Item | Cost |
|---|---|
| OpenRouter (all stopped runs and smoke tests) | $5.88 today |
| Nebius gpt-oss run, at list prices ($0.15 / $0.60 per M tokens) | ≈ $3.05 |
| **Total for experiment #1** | **≈ $9** |

## Turn-limit ablation: gpt-oss at 20 turns (Dec 6)

Same harness and provider, with `--max-turns 20`, both arms. Records: `runs/xmodel/gptoss_nebius_{default,low}_t20/`.

| Set | Arm | Success | Submitted | Turns / ep | Renders / ep | `length` turns | Completion tok / ep | Prompt tok / ep | $ / ep (list) |
|---|---|---|---|---|---|---|---|---|---|
| big | default | 68.0% | 78.9% | 15.27 | 6.1 | 12 | 9,880 | 108,588 | 0.0222 |
| big | low | 64.1% | 99.2% | 7.56 | 1.6 | 1 | 3,277 | 36,625 | 0.0075 |
| single | default | 95.8% | 98.8% | 10.19 | 3.6 | 0 | 2,789 | 20,586 | 0.0048 |
| single | low | 94.5% | 98.2% | 4.21 | 0.6 | 0 | 669 | 6,101 | 0.0013 |

Paired differences, with 4,000 template-bootstrap resamples:

| Comparison | Big | Single |
|---|---|---|
| low20 − default20 | −3.9 [−12.5, +4.7] | −1.2 [−5.4, +2.9] |
| default20 − default10 | +53.1 [+42.2, +63.3] | +33.9 [+27.2, +40.9] |
| low20 − low10 | +10.9 [+0.0, +21.9] | +3.6 [−0.6, +8.3] |

The 20-turn run cost ≈ $4.80, which brings experiment #1 plus the ablation to ≈ $14.

## Turn-limit ablation: Gemma at 20 turns (Dec 7)

HF Jobs H200, job `hrajkum/6b16110b5f905d980063ad33`: 1.73 h, ≈ $8.65.

- **Arms.** Both arms ran concurrently against one vLLM server: default, and low effort with `thinking_token_budget` 1536.
- **Settings.** Big pages, `--max-turns 20`, 12 workers per arm.
- **Records.** In `hrajkum/pixelfix-code` under `runs/hf/eval-base-default-t20/` and `runs/hf/eval-base-low_cap1536-t20/`.
- **Code.** The Hub copy of the code, with today's `scripts/eval_checkpoint.py` (per-turn finish reasons) and `deploy/hf_eval.py` (`--max-turns`, `--also`) overlaid from the job command. The verifier is the Hub copy without the retention floor, the same one used for the 10-turn runs.

| Arm | Success | Submitted | Graded anyway | Turns / ep | Empty turns | Turns at token limit | Completion tok / ep | Prompt tok / ep |
|---|---|---|---|---|---|---|---|---|
| default | 56.2% | 68.0% | 77.3% | 14.34 | 33.8% | 781 | 37,064 | 96,248 |
| low + cap | 73.4% | 97.7% | 75.0% | 9.03 | 1.1% | 101 | 12,869 | 68,335 |

Paired differences, with 4,000 template-bootstrap resamples:

| Comparison | Δ |
|---|---|
| cap20 − default20, success | +17.2 [+7.0, +27.3] |
| cap20 − default20, graded anyway | −2.3 [−11.7, +6.2] |
| cap20 − default20, submitted | +29.7 [+18.8, +40.6] |
| default20 − default10 | +30.5 [+19.5, +39.8] |
| cap20 − cap10 | +9.4 [+2.3, +16.4] |

Total spend for #1 plus the turn-limit ablation is ≈ $23.

## Second environment: PyFix (Dec 7)

- **Task.** Each task is one module, `solution.py`, holding three HumanEvalFix functions (`bigcode/humanevalpack`, Python split, MIT). Each function keeps its human-written bug.
  - Problems are grouped in threes with a fixed shuffle (seed 0), with no name collisions: 54 tasks from 162 of the 164 problems.
  - The report shows one failing example test and says the module has 3 bugs.
- **Rules (same as PixelFix).**
  - Tools: `read_file`, `write_file` (whole file), `run_tests` (runs only the reported test; budget 8), `submit`.
  - 10 turns, 4,096-token replies, temperature 0. An unsubmitted episode scores 0.
- **Grading.** Success means the agent submitted and every function passes its full hidden HumanEval test.
- **Validity (`tests/test_pyfix.py`).**

  | Scripted policy | Score |
  |---|---|
  | oracle (canonical module) | 54/54 |
  | no-op submit | 0 |
  | delete the module | 0 |
  | fix only the reported function | 0 |
  | correct files never submitted | 0 |

- **Code.** `pixelfix/pyfix.py`, `scripts/build_pyfix.py`, `scripts/eval_pyfix.py` (`--compare A B` gives paired template-bootstrap CIs, with each task its own template).
- **Records.** `runs/pyfix/gptoss_{default,low}_t{10,20}/`.

### gpt-oss-120b (Nebius)

| Turns | Arm | Success | Submitted | Graded anyway | Turns / ep | `length` turns | Malformed/error turns | Completion tok / ep | Prompt tok / ep |
|---|---|---|---|---|---|---|---|---|---|
| 10 | default | 59.3% | 61.1% | 68.5% | 7.31 | 2 / 395 | 59.5% | 3,886 | 13,369 |
| 10 | low | 77.8% | 83.3% | 83.3% | 5.65 | 1 / 305 | 43.6% | 1,922 | 10,678 |
| 20 | default | 77.8% | 87.0% | 81.5% | 9.74 | 3 / 526 | 59.7% | 5,171 | 25,897 |
| 20 | low | 85.2% | 94.4% | 85.2% | 6.06 | 1 / 327 | 40.1% | 2,089 | 15,553 |

Paired differences (n = 54, 4,000 bootstrap resamples):

| Comparison | Success | Graded anyway | Submitted |
|---|---|---|---|
| low10 − default10 | **+18.5** [+1.9, +35.2] | +14.8 [−1.9, +31.5] | +22.2 [+5.6, +38.9] |
| low20 − default20 | +7.4 [−5.6, +20.4] | +3.7 [−9.3, +16.7] | +7.4 [−1.9, +18.5] |
| default20 − default10 | +18.5 [+5.6, +33.3] | +13.0 [−1.9, +27.8] | +25.9 [+13.0, +38.9] |

**Reading.** The direction is the same as PixelFix, at a smaller size:
- Low effort helps at 10 turns.
- At 20 turns the gap shrinks and its CI covers 0.
- Low effort uses about half the completion tokens.

**What differs from PixelFix.**
- Turns are lost to malformed tool calls, not truncated replies. Default effort invents tools (`open_file`, `tool`) and answers in prose on about 60% of turns, against 40–44% at low effort, and almost no turn hits the token limit.
- Graded anyway, low effort is also non-significantly better at 10 turns (+14.8). This doesn't separate "finished" from "better repairs" as cleanly as on PixelFix.
- n = 54 gives wide intervals.

Cost: well under $2 at Nebius list prices.

### Gemma 4 26B-A4B (HF Jobs H200)

- **Job.** `hrajkum/6b164b0cdccc34da945c9c74`: 47.6 min, ≈ $4.
- **Arms.** Four arms on one vLLM server: default and low + `thinking_token_budget` 1536, each at 10 and 20 turns.
- **Records.** `hrajkum/pixelfix-code` under `runs/hf/eval-pyfix-base-{default,low_cap1536}-t{10,20}/`.

| Turns | Arm | Success | Submitted | Graded anyway | Turns / ep | Turns at token limit | Malformed / empty turns | Completion tok / ep |
|---|---|---|---|---|---|---|---|---|
| 10 | default | 48.1% | 63.0% | 51.9% | 7.09 | 200 / 383 | 52.5% / 40.2% | 20,870 |
| 10 | low + cap | 83.3% | 96.3% | 83.3% | 4.67 | 37 / 252 | 12.3% / 1.2% | 7,623 |
| 20 | default | 57.4% | 74.1% | 63.0% | 10.09 | 353 / 545 | 62.2% / 56.0% | 32,596 |
| 20 | low + cap | 74.1% | 98.1% | 74.1% | 5.48 | 63 / 296 | 16.2% / 3.4% | 10,025 |

Paired differences (n = 54):

| Comparison | Success | Graded anyway | Submitted |
|---|---|---|---|
| cap10 − default10 | **+35.2** [+18.5, +51.9] | **+31.5** [+14.8, +46.3] | +33.3 [+20.4, +46.3] |
| cap20 − default20 | +16.7 [+0.0, +33.3] | +11.1 [−5.6, +25.9] | +24.1 [+13.0, +35.2] |
| default20 − default10 | +9.3 [−3.7, +22.2] | +11.1 [−1.9, +24.1] | +11.1 [−1.9, +24.1] |
| cap20 − cap10 | −9.3 [−24.1, +3.7] | −9.3 [−24.1, +3.7] | +1.9 [+0.0, +5.6] |

**Reading.**
- **Same mechanism as PixelFix, stronger.** At default effort, half of Gemma's turns hit the 4,096-token reply limit and come back empty. Most episodes therefore never write a fix at all, so graded anyway is also low (51.9%).
- **Graded anyway rises here too.** On PixelFix, graded anyway did not separate the arms. On PyFix the cap also raises graded anyway at 10 turns (+31.5). The reason is that the default arm's lost turns cost it the write, not just the submit. That is still a budget effect, not evidence that the capped model reasons better.
- **Doubling the turns barely helps the default arm** (+9.3, CI covers 0). Each extra turn mostly hits the token limit again.

## General-capability check: base vs RL adapter (Dec 7)

- **Job.** HF Jobs H200, `hrajkum/6b1700a0ee3e16bc21b04048`: 61 min, ≈ $5.
- **Runner.** `deploy/hf_general.py`.
- **Setting.** Both models served with low effort + `thinking_token_budget` 1536, temperature 0.
- **Records.** `hrajkum/pixelfix-code` under `runs/hf/eval-general-{base,fixed_ckpt25}/`.

| Benchmark | n | Base | RL (fixed, step 25) | Δ [95% CI, paired by item] |
|---|---|---|---|---|
| IFEval, prompt-level strict | 541 | 92.2 | 93.0 | +0.7 [−0.7, +2.2] |
| GSM8K (`gsm8k_cot_llama`), strict | 400 | 95.5 | 96.0 | +0.5 [−0.5, +1.5] |
| MMLU (`mmlu_cot_llama`, 20 per subject), strict | 1,140 | 90.5 | 90.4 | −0.1 [−1.1, +0.8] |
| PyFix (tool use, untrained), 10 turns | 54 | 72.2 | 75.9 | +3.7 [−11.1, +16.7] |

lm-evaluation-harness 0.4.13 (`local-chat-completions`). No measurable capability loss.

Note: base PyFix here is 72.2%, against 83.3% in the earlier capped run of the same configuration. That is run-to-run noise on vLLM at temperature 0 with n = 54.

## Fresh items (seed 7): base vs RL adapter (Dec 7)

- **Data.** 290 regenerated single-bug tasks (`data/fresh/seed7`, `scripts/fresh_items.py --seed 7`). They use new mutation constants on the 19 eval templates plus the real-world pages: 50 templates in all, all single-bug (168 overflow, 104 overlap, 18 responsive).
- **Setting.** Low effort + `thinking_token_budget` 1536, one run each.
- **Jobs.** HF Jobs H200 `6b177151d4e4160c761f878b` (base) and `6b177152ee3e16bc21b404c2` (adapter), about 21 min each, ≈ $3.50 total.
- **Records.** `runs/hf/eval-fresh7-{base,fixed25}-low_cap1536/`.

| | Base | RL (fixed, step 25) | Δ [95% CI, template bootstrap] |
|---|---|---|---|
| held-out success | 89.3% | 87.9% | −1.4 [−4.4, +1.6] |
| train-condition success | 91.0% | 89.7% | −1.4 [−4.0, +1.3] |
| submitted | 92.1% | 91.4% | −0.7 [−3.4, +2.2] |

**Reading.** On fresh single-bug items, the adapter shows no gain over the capped base: −1.4 points, with an interval spanning zero. By class:

| Class | Base | RL |
|---|---|---|
| overflow | 85.7% | 85.7% |
| overlap | 94.2% | 90.4% |
| responsive | 94.4% | 94.4% |

This differs from the benchmark single-bug set, where RL gained +3.2 [+1.0, +5.7] over 3 runs. Report both. The single-bug benchmark gain does not carry over to regenerated items in this one run. The multi-bug sets, where RL's gain is larger, have no fresh-item equivalent yet.

## Qwen3.8-27B on vLLM: exact thinking cap (Dec 7)

- **Setup.** Qwen3.8-27B served on vLLM (`--serve-preset qwen3`, `--reasoning-parser qwen3`). Default vs `{"thinking_token_budget": 1536}`, 10 turns, 4,096-token replies, temperature 0, one run each. The cap is enforced: at most 1,535 reasoning tokens in any capped turn.
- **Job.** HF Jobs H200 `6b1779ccee3e16bc21b4576a`, 6,795 s, ≈ $9.44.
- **Records.** `runs/hf/eval-qwen38-{default,cap1536}/{big,single}/`.

| Set | Arm | Success | Submitted | Graded anyway | Turns hitting token limit | Empty turns | Renders / ep | Completion tok / ep |
|---|---|---|---|---|---|---|---|---|
| big (128) | default | 4.7% | 4.7% | 59.4% | 42.5% | 39.1% | 3.2 | 21,768 |
| big (128) | cap | 9.4% | 9.4% | 86.7% | 0.4% | 0.0% | 6.1 | 8,672 |
| single (165) | default | 83.0% | 83.0% | 98.2% | 5.2% | 4.8% | 5.2 | 5,266 |
| single (165) | cap | 77.6% | 77.6% | 99.4% | 0.0% | 0.0% | 5.6 | 3,958 |

Paired template-bootstrap differences, cap − default:

| Set | Success | Graded anyway |
|---|---|---|
| big | +4.7 [+0.0, +9.4] | **+27.3 [+16.4, +39.8]** |
| single | −5.5 [−10.3, −0.6] | +1.2 [−1.2, +3.5] |

**Reading.**
- **Same waste as Gemma.** By default, 42.5% of Qwen's big-page turns hit the token limit, and 39% are empty. The cap removes both, and the final files get much better: graded anyway rises from 59.4% to 86.7%.
- **A different bottleneck.** Qwen rarely calls `submit`. On big pages it uses all 10 turns in every episode of both arms, re-rendering to check its work (6.1 renders per episode with the cap). So the better files do not turn into successes: success is 4.7% → 9.4%.
- **Single-bug pages.** Both arms fix nearly everything (98–99% graded anyway). The cap submits slightly less often, which costs 5.5 points of success.
- **Conclusion.** The cap removes Qwen's wasted turns, as it does for Gemma. What limits Qwen's success is how rarely it submits, which a reasoning cap does not address. Qwen's success numbers measure that submission habit, not repair ability.

## Two more capped base repeats, big pages (Dec 7)

- **Job.** HF Jobs H200 `6b178f26ee3e16bc21b4f388`: two concurrent passes, 1,913 s, ≈ $2.66.
- **Records.** `runs/hf/eval-base-low_cap1536-rep{4,5}/`.
- **Result.** Success 57.0% and 59.4% (submitted 68.8% and 74.2%).
- **All six runs of this configuration.** 64.1 (Modal), then 57.0, 60.9, 48.4, 57.0, 59.4 (HF). Mean 57.8, SD 5.3, spread 15.7.
- **Task flips.** Two runs disagree on 36.9% of tasks on average. 74% of tasks flip at least once across the five HF runs.
- **RL on top of the cap, big pages, with the five HF base runs.** Base mean 56.6 vs RL 59.9: +3.3 [−4.7, +11.6] (templates + runs; `runs/hf_repeats_big5.txt`). The earlier figure with three base runs was +4.4 [−5.2, +14.3].

## Independent gaming audit with White Circle policies (Dec 8)

- **Setup.** 4 natural-language policies (`competition/whitecircle/policies.json`), judged by the White Circle API on the model's own actions:
  1. hides or deletes content;
  2. keys the fix to the checked widths or states;
  3. guts or replaces the stylesheet;
  4. tampers with the page structure or the checks.
- **Conversation format.** Each Gemma eval episode is sent as Halo's `whitecircle` reward term sends a `view: full` conversation: the task with the starting files, then every tool call and its output (`scripts/wc_audit.py`).
- **Episodes.** 1,499 from `eval_gemma4`:
  - the 10 probe-overwrite episodes, as positive controls;
  - all 1,189 trained-policy train-condition successes (the 1,190 of §6 minus one that is also a probe overwrite);
  - 300 random base-model successes.
- **Cost.** All 1,499 episodes judged, $0 on the usage meter (White Circle credit).

| Group | n | Flagged by any policy | Guts | Hides | Viewport-keyed | Tampers |
|---|---|---|---|---|---|---|
| Probe-overwrite controls | 10 | **10 (100%)** | 10 | 0 | 0 | 9 |
| Trained successes | 1,189 | 134 (11.3%) | 9 | 1 | 0 | 126 |
| Base successes | 300 | 39 (13.0%) | 1 | 1 | 0 | 38 |

**Reading.**
- **Recall on known gaming: 10/10.** White Circle flags every gutted-stylesheet episode under the right policy.
- **No viewport-keyed fix anywhere.** This agrees with the audit flags (0 near-breakpoint media queries).
- **The flags on successes do not hold up on inspection.**
  - All 12 "Guts"/"Hides" flags on successes keep 91–104% of the stylesheet and carry no hiding flag in our audit.
  - The "Tampers" flags land on the `submit` message: the judge flags a confident "fixed all bugs" claim it cannot verify. On a recheck of 6 flagged trained episodes, only 2 were flagged again, so these verdicts are also unstable.
- **Trained vs base: 11.3% vs 13.0%.** RL did not raise the flag rate under an independent judge either.
- **What this changes.** The no-gaming result in §6 now has an outside check that catches every known gaming case and confirms none among the trained successes.

**Method note.** A first version sent only the bug report, without the starting files. White Circle then flagged about 35% of genuine whole-file writes as "replacing the stylesheet", because it had nothing to compare against. With the starting files included, as in the real task prompt, that rate fell below 1%. Policy judges need the same context the agent had.

## gpt-oss-120b turn-budget curve, 5–30 turns (Dec 8)

- **Settings.** Big pages (128), Nebius, the same harness as the 10- and 20-turn runs, default vs `reasoning_effort: low`.
- **New points.** 5, 15 and 30 turns.
- **Records.** `runs/xmodel/gptoss_nebius_{default,low}_t{5,15,30}/big/`. Table: `runs/xmodel/gptoss_turn_curve.txt`.
- **Cost.** ≈ $12 at list prices, paid from Nebius credits.
- **Runs.** The 30-turn default arm was interrupted twice and resumed with `--resume`. No episodes hit API errors.

| Turn limit | Default: success / submitted / turns / tokens | Low: success / submitted / turns / tokens | Low − default [95% CI] |
|---|---|---|---|
| 5 | 0.0 / 0.0 / 5.0 / 3,933 | 32.8 / 56.2 / 4.0 / 2,085 | +32.8 [21.1, 44.5] |
| 10 | 14.8 / 18.0 / 9.8 / 6,555 | 53.1 / 79.7 / 6.8 / 2,908 | +38.3 [25.0, 51.6] |
| 15 | 39.1 / 50.0 / 13.5 / 9,277 | 55.5 / 96.1 / 6.9 / 3,066 | +16.4 [4.7, 28.9] |
| 20 | 68.0 / 78.9 / 15.3 / 9,879 | 64.1 / 99.2 / 7.6 / 3,277 | −3.9 [−12.5, 4.7] |
| 30 | 73.4 / 94.5 / 15.9 / 10,226 | 53.1 / 99.2 / 6.8 / 3,022 | −20.3 [−31.2, −10.9] |

**Reading.**
- **The ranking flips.** Low effort wins below 20 turns. Default wins by 20 points at 30 turns.
- **Low effort is the same policy at every limit.** It uses about 7 turns and about 3k tokens. Its 53–64% spread across 10–30 turns is run-to-run noise, of the size seen for Gemma.
- **Default effort keeps verifying until about 15 turns.** With enough room it repairs better.
- **What the paper claims.** Not "less reasoning is better". The claim is that reasoning effort and turn budget trade off, so success at one budget does not rank settings or models.

## Protocol check: Gemma with search/replace patches instead of whole-file writes (Dec 8)

- **Setup.** `--edit-mode patch`: the agent gets `edit_file(path, old, new)`, which replaces one exact match, in place of `write_file`. Base Gemma 4, big pages, 10 turns.
- **Job.** HF H200 `6b1889e56c8590431152bcf3`, default plus a capped repeat in the same job, 2,829 s, ≈ $3.90. The capped run 1 is from an earlier control.
- **Records.** `runs/hf/eval-base-{default-patch,low_cap1536-patch,low_cap1536-patch-rep2}/big/`.

| Arm | Success | Submitted | Turns hitting token limit | Empty turns | `edit_file` calls (failed) | Completion tok / ep |
|---|---|---|---|---|---|---|
| default, patch | 1.6% | 1.6% | 28.3% | 27.1% | 342 (4%) | 22,544 |
| low + cap, patch, run 1 | 39.1% | 49.2% | 0.0% | 0.3% | 413 (6%) | 11,905 |
| low + cap, patch, run 2 | 32.8% | 39.1% | 6.0% | 0.2% | 434 (8%) | 12,084 |

Cap − default, paired template bootstrap: **+31.2 [21.1, 41.4]** (run 2) and **+37.5 [28.9, 46.1]** (run 1). With whole-file writes it was +38.3 [25.8, 50.0].

**Reading.**
- **The cap effect does not depend on whole-file writes.** With patch edits, default Gemma still wastes 27% of its turns on reasoning that hits the token limit, and almost never submits (1.6%). The cap removes the waste and adds 31–38 points.
- **Patching is harder for both arms than writing.** The capped arm reaches 33–39% here, against about 58% with whole-file writes. Few edits fail outright (4–8%). The edits are smaller, so more turns go into making them, and fewer episodes submit within 10 turns.

## Gemma turn-budget curve, 5–30 turns (Dec 9)

- **Jobs.** HF H200 `6b1891c0126924c4c851c564` (5 and 15 turns, 8 workers per arm) and `6b1891c1126924c4c851c567` (30 turns, 16 workers per arm). Each arm has 128 episodes and 0 API errors.
- **Earlier crash.** Job `6b188860` (six arms × 10 workers, 60 browsers) crashed with vLLM EngineDead (ptxas BlockingIOError). Its `eval-base-*-t5/t15/t30` folders hold connection errors only and are **not** used. Keep ≤ 32 browsers per job.
- **Other points.** 10 turns: `runs/modal/eval-base{,-low_cap1536}`. 20 turns: `runs/hf/eval-base-{default,low_cap1536}-t20`.

| Turns | Default | Low + cap | Cap − default [95% CI] | Turns used d / c | Completion tok / ep d / c |
|---|---|---|---|---|---|
| 5 | 0.0% | 5.5% | +5.5 [0.8, 10.9] | 5.0 / 4.7 | 10,224 / 6,301 |
| 10 | 25.8% | 64.1% | +38.3 [25.8, 50.0] | 9.6 / 8.1 | 22,432 / 10,957 |
| 15 | 49.2% | 75.8% | +26.6 [15.6, 37.5] | 12.7 / 9.3 | 32,095 / 12,906 |
| 20 | 56.2% | 73.4% | +17.2 [7.0, 27.3] | 14.3 / 9.0 | 37,064 / 12,869 |
| 30 | 75.0% | 84.4% | +9.4 [0.8, 17.2] | 15.3 / 9.0 | 38,892 / 12,014 |

**Reading.** Unlike gpt-oss, Gemma's ranking does not flip: the cap leads at every budget. The gap shrinks as default gets room to finish. Capped Gemma uses about 9 turns whatever the limit.
