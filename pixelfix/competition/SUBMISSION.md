# PixelFix: ft-gemma submission

*Draft for the Halo competition. `<…>` items are links that exist only after release. The `submission.yaml` field names still have to be checked against the "How to submit" page.*

## In one paragraph

PixelFix is a browser-verified environment for repairing CSS layout bugs: overflow, overlapping elements and broken responsive layouts. A fix counts only if the bug is gone **and** nothing else on the page broke. That is checked in Chromium against a contract recorded from the original page under 20–50 conditions (screen widths, text lengths, UI states). We trained Gemma 4 26B-A4B with Halo 1.3.0 environmental GRPO under two reward regimes, **fixed** and **sampled** browser conditions at a matched render budget. RL improved held-out success on every set. The trajectories then showed *why*: the base model wastes up to 36% of its turns because its reasoning fills the whole reply budget. Simply setting **low reasoning effort with a 1,536-token thinking cap**, with no training, beats every trained model by up to 34 points. The RL policies match the untrained model once that setting is applied. **Our post-training result is that the measured RL gain was budget management, not repair skill.** We report it as such and ship the configuration that removes the bottleneck.

## Results (held-out success: fix and preservation on held-out conditions and templates)

All models are served identically: merged bf16 weights, vLLM 0.32, the training chat template, temperature 0, 10 turns, 8 renders, 4,096 tokens per turn. Paired differences are in percentage points with 95% CIs bootstrapped over templates.

| Model | Reasoning at eval | Big multi-bug (128) | Real-world MDN (203) | Single-bug (165) |
|---|---|---|---|---|
| Gemma 4 26B-A4B base | default | 25.8% | 50.7% | 88.5% |
| RL fixed, step 25 | default | 29.7% | 57.6% | 95.2% |
| RL sampled, step 25 | default | 28.9% | 56.7% | 90.3% |
| **Gemma 4 26B-A4B base** | **low + cap** | **64.1%** | **69.5%** | 95.8% |
| RL fixed, step 25 | low + cap | 64.8% | not run | not run |
| RL sampled, step 25 | low + cap | 60.9% | not run | not run |
| RL sampled trained at low effort, 10 steps | low + cap | 58.6% | 66.0% | **97.0%** |

| Paired difference | Big | Real-world | Single-bug |
|---|---|---|---|
| RL fixed − base (both default) | +3.9 [−5.5, +12.5] | +6.9 [−0.5, +14.1] | **+6.7** [+2.4, +11.8] |
| RL sampled − base (both default) | +3.1 [−6.2, +12.5] | **+5.9** [+0.5, +11.2] | +1.8 [−1.9, +5.8] |
| Base low − base default (first run) | **+38.3** [+25.8, +50.0] | **+18.7** [+12.6, +24.6] | **+7.3** [+1.7, +13.5] |
| Same, range over 4 eval runs of the capped base | +23 to +38 | +14 to +19 | +6 to +7 |
| Base low − RL fixed default | **+34.4** [+23.4, +45.3] | **+11.8** [+3.9, +20.0] | +0.6 [−2.6, +4.5] |
| RL fixed − base (both low) | +0.8 [−7.0, +8.6] | not run | not run |
| RL sampled − base (both low) | −3.1 [−14.1, +7.0] | not run | not run |
| RL sampled-low − base low | −5.5 [−12.5, +1.6] | −3.4 [−9.6, +2.5] | +1.2 [−2.6, +5.4] |
| Sampled − fixed (both default) | −0.8 [−8.6, +7.0] | −1.0 [−6.7, +5.1] | **−4.8** [−9.0, −0.6] |

**What this shows**
- **Wasted turns explain the RL gain.** On big pages the base wastes 35.7% of its turns: an empty reply because reasoning used the budget, or a tool call cut off mid-file. RL at default effort reduces that to 32%, and the low-effort setting to 8.1%.
- **Most of the RL advantage disappears once the budget is fixed; a small part remains.** Evaluated with the thinking cap and averaged over three runs each, the step-25 fixed adapter beats the untrained model by +4.4 (big), +4.8 (real-world) and +3.2 (single-bug) points. On real-world and single-bug pages its worst run beats the base's best. The single-bug gain is significant even when run-to-run noise is included (CI +1.0 to +5.7). One configuration's runs vary by up to 12 points on big pages, which is why we repeated them. Full numbers: `runs/hf_repeats.txt`.
- **The thinking cap is the active ingredient.** In controls on Hugging Face Jobs: default effort with the cap scores as well as low effort with it (61.7% vs 57.0% on big pages); low effort without the cap drops to 39.8%; doubling the reply budget without a cap reaches 51.6% at twice the tokens. A patch-edit tool instead of whole-file writes lowers success (39.1%). Full table: `runs/hf_controls.txt`.
- **Sampled vs fixed reward conditions:** no significant difference on hard pages. Fixed is ahead on single-bug pages, where bug reports use the fixed regime's own widths. We see no evidence of condition overfitting at this scale.
- **No verifier gaming.** No trained episode adds a width-keyed media query, a hiding rule or `!important`.

## What we recommend shipping

Gemma 4 26B-A4B for this task should be served with `reasoning_effort: "low"` and `thinking_token_budget: 1536` (vLLM with `--reasoning-parser gemma4`). For RL on this environment, train at the same setting (`environment_kwargs.reasoning_effort: low`, `rollout_max_answer_tokens: 2560`). In a matched 10-step comparison it cut GRPO step time by 35% (584 s → 382 s) and truncated completions from 32% to 8%; see the companion optimization submission.

The adapter we release is **RL fixed, step 25** (`<HF model link>`). It is the best default-effort policy (+6.7 single-bug, +6.9 real-world over base). Used with the low-effort setting, it matches the untrained model on big pages.

## Reproduce the numbers

**With whitehalo 1.3.0** (the rerun recipe, full instructions in `deploy/whitehalo/README.md`). Needs Docker and Hopper/Blackwell GPUs; Halo is unmodified.

```bash
deploy/whitehalo/eval.sh base-low --extra-body '{"reasoning_effort":"low","thinking_token_budget":1536}'   # 1 GPU, ~55 min
HF_TOKEN=... deploy/whitehalo/train.sh configs/gemma4_fixed_grpo.yaml 25                                     # 2 GPUs
```

`DRY_RUN=1` prints every container command, including whitehalo's own `--dry-run` plan, without running anything.

**How we ran them** (Modal; one H200 for evaluation, about 55 minutes per model for all three sets):

```bash
modal run --detach deploy/modal_halo.py::eval_model                                  # base, default effort
modal run --detach deploy/modal_halo.py::eval_model --low-effort                     # base, low effort
modal run --detach deploy/modal_halo.py::eval_model --run gemma4_fixed_grpo --checkpoint checkpoint-25 [--low-effort]
python scripts/compare_evals.py base=DIR fixed=DIR sampled=DIR                       # paired template-bootstrap CIs
```

Without Modal, run the same thing against any OpenAI-compatible server:

```bash
EVAL_BASE_URL=<URL>/v1 EVAL_MODEL=<name> \
EVAL_EXTRA_BODY='{"reasoning_effort":"low","thinking_token_budget":1536}' \
python scripts/eval_checkpoint.py --tasks data/big_bench/eval.jsonl --workers 16 \
  --modes render --max-turns 10 --max-renders 8 --max-tokens 4096 --temperature 0 --out runs/eval/<name>
```

Training: Halo 1.3.0 environmental GRPO, LoRA r64 / alpha 128 on q, k, v, o; 8 generations per group, 32 episodes per step, DAPO loss, beta 0, learning rate 3e-6, at most 10 turns, seed 42, 2× H200 (trainer + vLLM rollout server on one node).

```bash
modal run --detach deploy/modal_halo.py::train --config configs/gemma4_fixed_grpo.yaml      # or gemma4_sampled_grpo.yaml
```

The configs are scheduled for 60 steps; ours were stopped after the step-25 checkpoint because of compute. Modifications to Halo: none. The environment is registered through `scripts/train_pixelfix.py`.

## Fresh items

```bash
python scripts/fresh_items.py --seed <any integer> --out data/fresh/seed<N>
```

This generates new browser-verified items of the same kinds on held-out and real-world pages, with new mutation constants and order. Seed 7 is committed as `data/fresh/seed7/` (290 tasks).

## Contamination

`scripts/contamination.py`: exact and near-duplicate overlap (character 8-gram Jaccard ≥ 0.8) between the **actual RL training mix** (`data/train_mix_hard/train.jsonl`, 1,223 tasks, 285 templates) and each eval set. Full report: `runs/contamination_trained_mix.md`.

| Eval set | Shared templates | Exact | Near | Max similarity |
|---|---|---|---|---|
| Big multi-bug (`data/big_bench/eval.jsonl`, 128) | 0 | 0 | 0 | 0.36 |
| Real-world MDN (`data/realworld/hard_bench/eval.jsonl`, 203) | 0 | 0 | 0 | 0.24 |
| Single-bug (`data/bench/eval.jsonl`, 165) | 0 | 0 | 0 | 0.38 |

The split is by template and was locked before training (`data/split.json`).

## Data

- **RL training mix:** `data/train_mix_hard/halo_train.jsonl`, 1,223 tasks on 285 templates, each seen twice (2,446 rows). By class: 3-bug 332, responsive 259, 2-bug 172, 4-bug 160, overlap 155, overflow 145.
- **Sources:**
  - Hand-designed component templates (`scripts/seeds/`).
  - LLM-generated training pages from DeepSeek-V4.1-Flash via Nebius Token Factory; 234 of 250 attempts kept after browser and similarity filters, every attempt logged in `data/gen_templates/_log.jsonl`.
  - Real-world pages from MDN examples (CC0), used for evaluation only.
- **Datasets and all eval outputs:** `<HF dataset link>` (`results/eval_gemma4/`, every episode's records and logs).

## Limits

- **Short training.** Default-effort runs stopped at 25 of 60 steps; the low-effort run had 10 steps. Longer low-effort training might still improve repair skill. We claim only that the gains we measured were budget management.
- **One seed per regime,** so small fixed-vs-sampled differences are not resolvable.
- **Step-25 adapters at low effort were evaluated on big pages only,** where the headroom is.
- **Checks cover tracked elements only.** Elements the agent adds are not checked. Audit flags are report-only.
- **Text observations only;** Chromium only; Gemma 4 only.

## Links

- Adapter: `<HF model link>`
- Dataset and eval outputs: `<HF dataset link>`
- Paper draft (ICML 2027 submission): "Reasoning Budgets Confound RL Gains in Browser-Verified Repair Agents"
- Writeup / demo: `<HF Space or Lovable link>`
- Platforms used: Halo 1.3.0; Modal (training and evals); Hugging Face (datasets, code); Nebius Token Factory (template generation); OpenRouter (early base-model evals).
- Team lead: `<…>`
