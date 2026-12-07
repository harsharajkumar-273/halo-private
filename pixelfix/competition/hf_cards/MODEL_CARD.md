---
base_model: google/gemma-4-26B-A4B-it
library_name: peft
license: gemma
tags:
  - lora
  - grpo
  - reinforcement-learning
  - agents
  - css
  - web
  - halo
  - white-circle-halo-competition
datasets:
  - hrajkum/pixelfix-data
---

# PixelFix LoRA adapters for Gemma 4 26B-A4B

These adapters were trained for the **White Circle Halo Competition** (post-training track, `ft-gemma`) with **Halo 1.3.0 environmental GRPO**. Halo itself is unmodified.

The task is **PixelFix**: an agent repairs CSS layout bugs (overflow, overlapping elements, broken responsive layouts) in a small web page.
- **Tools:** read files, write files, render the page as structured layout text, run checks, and submit.
- **Grading:** a repair counts only if the bug is gone on screen widths, text lengths and UI states that training never checked, **and** nothing else on the page broke. Both are checked in Chromium against a contract recorded from the original page.

| Folder | Reward conditions | Steps | Status |
|---|---|---|---|
| `fixed_ckpt25` | fixed set of browser conditions | 25 | **the submitted adapter** |
| `sampled_ckpt25` | conditions sampled per episode, matched render budget | 25 | comparison arm |

## Training

- **Recipe:** `pixelfix/configs/gemma4_fixed_grpo.yaml` in the submission branch, seed 42.
  - LoRA r 64, alpha 128, on `q/k/v/o_proj`.
  - DAPO loss, 8 generations per prompt, 32 episodes per step, learning rate 3e-6.
  - 10 turns, 4,096 tokens per turn, rollout temperature 1.0.
- **Data:** `data/train_mix_hard/halo_train.jsonl` in [hrajkum/pixelfix-data](https://huggingface.co/datasets/hrajkum/pixelfix-data). It holds 1,223 tasks from 285 page templates, written twice (2 epochs, 2,446 rows).
- **Compute:** 2× H200 on Modal. The runs stopped at step 25 of a planned 60, for compute.

## Results

Held-out task success means fix and preservation both pass on unseen conditions and eval-only templates.

**Setup.**
- vLLM 0.32 with merged bf16 weights and the training chat template.
- `reasoning_effort: low` + `thinking_token_budget: 1536`, temperature 0.
- 10 turns, 8 renders, 1× H200.
- Each row is the mean of 3 independent runs.

| Eval set | Base | This adapter |
|---|---|---|
| Big multi-bug pages (128 tasks) | 55.5% | 59.9% |
| Real-world MDN pages (203 tasks) | 66.8% | 71.6% |
| Single-bug pages (165 tasks) | 95.2% | 98.4% |

**Default reasoning effort, 1 run each:**

| Eval set | Base | This adapter |
|---|---|---|
| Big | 25.8% | 29.7% |
| Real-world | 50.7% | 57.6% |
| Single-bug | 88.5% | 95.2% |

**Use it with the thinking cap.** Most of the base model's failures at default effort are episodes that run out of turns. Too many turns spend the whole 4,096-token reply on reasoning and emit no tool call. A 1,536-token thinking cap with no training raises base success on big pages from 25.8% to 48–64% across four runs. That is more than RL adds. The adapter's gain on top of the cap is smaller but appears on every set.

## How to use

Merge the adapter into the base weights and serve with vLLM. Pass:
- `"reasoning_effort": "low"` and `"thinking_token_budget": 1536` in the request body;
- the saved `chat_template.jinja`.

The whole eval, with model serving, is one command in Halo's public vLLM image:

```bash
PIXELFIX_LOCAL=1 bash pixelfix/deploy/hf_eval_entry.sh --run-name ours \
  --adapter-repo hrajkum/pixelfix-adapters --adapter fixed_ckpt25 --score --reasoning low-cap
```

## Limitations

- One training seed per regime; 25 training steps.
- Eval noise is large on big pages: runs of one configuration differ by up to 12 points. Only the single-bug gain is significant once run noise is included.
- Text observations only (no screenshots), Chromium only, Gemma 4 only.
- Elements the agent adds to the page are not checked.
- Not evaluated outside CSS layout repair.

## Links

- Code: the `pixelfix` branch of the competition fork of `whitecircle/halo`.
- Data: [hrajkum/pixelfix-data](https://huggingface.co/datasets/hrajkum/pixelfix-data).
- Interactive demo: [hrajkum/pixelfix-demo](https://huggingface.co/spaces/hrajkum/pixelfix-demo).
