# Out of Turns: Reasoning Budget, Not Reward Hacking, Limits Browser-Rewarded Repair Agents

*Working draft, Dec 9. Every number comes from a file in this repo or from the eval records on the HF dataset; the source is named beside each table. The target is ICML 2027 (abstract Jan 14, paper Jan 22). The experiment budget is in `docs/budget.md`.*

## Abstract

Browser-rewarded RL for frontend repair invites a specific failure: a policy that satisfies the few widths and states its verifier renders, and breaks elsewhere. We built PixelFix, a CSS-repair environment with contracts recorded over 20–50 browser conditions per page, and trained Gemma 4 26B-A4B with environmental GRPO under fixed and sampled reward conditions at a matched render budget. The predicted overfitting barely appears: the two regimes are indistinguishable on held-out conditions, and trained policies almost never write viewport-keyed or hiding repairs, which an independent White Circle audit confirms. What limits the agent instead is the turn budget. On big multi-bug pages, 27% of Gemma's turns spend the whole token budget on reasoning and emit no action, and most episodes end unsubmitted. A one-line cap on reasoning tokens raises held-out success from 25.8% to 64.1% (+38.3 points [25.8, 50.0]), more than any training effect we measured, at a third of the tokens. The effect replicates with search/replace edits instead of whole-file writes, on a second environment (multi-bug Python repair from HumanEvalFix), and on two further models, but its sign depends on the turn budget. For gpt-oss-120b, low effort wins by 38 points at 10 turns and loses by 20 at 30 turns; for Gemma the cap leads at every budget from 5 to 30 turns. The waste is invisible to the trainer's own counters, yet the same cap makes GRPO steps 35% faster. We conclude that success at a single turn budget is not a property of the model, and that agentic-RL results should be reported against the turn budget, with submit rates and turn outcomes.

## 1. Introduction

Frontend agents are increasingly trained and evaluated against a browser: the agent edits HTML or CSS, a real browser renders the page, and the reward says whether the bug is gone (WebCoder, ReLook, HTMLCure, WebWorld, WebUIProof). Such a verifier can only render a few conditions, meaning a few widths, content lengths and UI states, and which ones it renders is a design choice that papers rarely report. That choice invites Goodharting. A policy can satisfy the checked widths with a media query at exactly 375 px and leave the page broken at 390 px. The natural defence is to sample the checked conditions instead of fixing them.

We built PixelFix to measure this *condition overfitting* directly (§3). Each page carries a contract recorded over 20–50 browser conditions, and success requires both the fix and the preservation of everything else, on conditions and templates never used in training. We trained Gemma 4 26B-A4B with environmental GRPO under a fixed and a sampled reward-condition regime at a matched render budget (§5.3). The prediction failed. The two regimes are indistinguishable on held-out conditions, trained policies almost never write width-keyed or hiding repairs, and an independent White Circle audit finds no gaming among their successes (§6).

What does limit the agent is the turn budget. On big multi-bug pages, 73% of Gemma's episodes end at the 10-turn limit without a submission. In 27% of its turns, reasoning consumes the whole reply budget and no tool call is emitted. A static cap on reasoning tokens, an existing vLLM option, raises held-out success from 25.8% to 64.1%, more than any training effect we measured, at a third of the tokens (§5.1). The waste is invisible to the trainer: in a text-protocol environment a truncated turn looks like an ordinary turn without a tool call, so Halo's truncation counters read 0. The same cap makes GRPO steps 35% faster (§5.2).

It would be easy to read this as "less reasoning is better". It is not. gpt-oss-120b fails at default effort for a different reason: it does not overrun its tokens but keeps re-verifying until the turns run out (§5.4). Sweeping the turn limit from 5 to 30 shows that its ranking **flips**. Low effort wins by 38 points at 10 turns, and default effort wins by 20 at 30 turns, once its extra verification has room to pay off. Gemma's ranking does not flip, but its gap shrinks from 38 to 9 points (§5.5). The effect holds with search/replace edits instead of whole-file writes (§5.1), on a second environment built from HumanEvalFix (§5.6), and on Qwen3.8-27B (§5.4). Our conclusion is about evaluation rather than about reasoning: **success at a single turn budget is not a property of the model**, and agentic-RL results should be reported against the turn budget.

The claim is a measurement, not a method. Capping thinking tokens is an existing vLLM feature, overthinking in agents has been observed before (Cuadron et al.; T²PO), and learned budget allocation is an active area (§2). What we add is how large the effect is relative to training, the controls that rule out simpler explanations, the turn-budget curves that show when it reverses, and the observation that standard training telemetry does not see it.

**Contributions.**
1. **PixelFix**, a browser-verified CSS-repair environment for Halo: 62 generated templates (43 train / 19 eval, split by template), 26 CSS mutation types in 3 bug classes, an eval-only set of real MDN pages, and contracts that separate the fix from preservation. The reward is validated against mock policies, including a gutted-stylesheet hack that we found and closed (§3.6).
2. **A negative result on condition overfitting**: matched-budget fixed vs sampled reward conditions, the held-out axes on which policies fail, and an audit, including an independent policy judge, of what trained policies actually wrote (§5.3, §6).
3. **The turn-budget finding**: turn-outcome and submit-rate statistics, a split of the gain into repair quality versus finishing within the budget, five cap controls, run-to-run noise from six repeats, two edit protocols, three models with two failure mechanisms, a second environment, and the training-speed effect (§5.1–§5.6).
4. **Turn-budget curves** for two models showing that the ranking of reasoning settings depends on the turn limit, and a reporting recommendation that follows from it (§5.5, §7).

## 2. Related work

**Overthinking in agents.** Cuadron et al. (2025) analyse 4,018 SWE-bench Verified trajectories and find that reasoning models favour internal reasoning over acting ("analysis paralysis", rogue actions, premature disengagement), and that higher overthinking scores go with lower resolution rates. "Don't Overthink, Don't Underthink" (Mia & Amini, 2026) reports the same trade-off on GAIA, including token-limit exhaustion without gains. These studies are observational: they score trajectories for overthinking and correlate. We intervene, with an enforced per-turn reasoning cap and five controls (§5.1). We then split the effect into repair quality versus finishing within the budget, and find that on PixelFix it is almost entirely finishing.

**The lost action.** T²PO (Wang et al., 2026) observes that in multi-turn agent RL a reasoning trace can outgrow the output budget before the action is emitted. It adds an uncertainty-triggered "stop thinking" intervention and turn resampling to stabilise training. We measure how much this costs. A truncated turn produces no tool call, so in a text-protocol environment it is a turn spent with nothing done. For Gemma 4 these turns are 27% of all turns, and for Qwen3.8 39% on big pages. The trainer's counters see none of them, because the environment records an ordinary turn without a call (§5.2). We also show that a fixed cap, with no learned controller, removes almost all of them.

**Budget allocation for agents.** Several methods learn how to spend a budget across turns:
- per-turn thinking budgets trained with GRPO (TAB, Jali et al., 2026);
- budget-conditioned rewards for multi-turn agents (Lamb et al., 2026);
- deciding which turns need fresh reasoning (RACE, Cheng et al., 2026);
- conditioning on the remaining turn budget, so the agent answers before the limit (AdaTurn, Liang et al., 2026).

Our results support this line of work: success depends heavily on how reasoning and turns are traded. They also give it a strong, simple baseline. A single static cap moves base Gemma from 25.8% to 64.1% on big pages, which is larger than any training effect we measured. Thinking vs. Doing (TTI; Shen et al., 2025) argues for scaling interaction rather than per-step reasoning. Our gpt-oss result is a case of the same trade-off: at default effort it re-verifies until it runs out of turns.

**Reasoning-length control.** Most length control targets single-turn reasoning:
- budget forcing (s1, Muennighoff et al., 2025);
- RL with length targets (L1, Aggarwal & Welleck, 2025);
- overlong filtering and soft overlong penalties in RL (DAPO, Yu et al., 2025);
- the efficient-reasoning literature surveyed in Yue et al., 2025.

In that setting the cost of overthinking is tokens and latency. In a multi-turn tool protocol it is also a lost action and, at a fixed turn limit, an unsubmitted episode. That is why the effect here is tens of points of success rather than a cost saving. We use vLLM's existing `thinking_token_budget`, and we do not propose a new control method.

**Agent evaluation and budgets.** Kapoor et al. (2024; TMLR 2025) argue that agent evaluations must be cost-controlled, and HAL (Kapoor et al., 2025) builds that into a leaderboard. Benchmark papers report that success moves with the step limit (e.g. EpiBench, Dong et al., 2026; AdaTurn's 48.0% → 26.5% at 4 turns). Closest to our conclusion, Zhu et al. (2026) ask what multi-turn RL improves and reports that its gains depend on the interaction budget, shrinking when the budget is tight. Our evidence points the same way from the inference side: at one fixed turn limit, a reasoning setting outweighs RL. We therefore recommend reporting success against the turn budget, with turn-outcome and submit-rate statistics (§5.4).

**What we do not claim.**
- **Browser-verified repair and preservation:** WebWorld Wu et al., 2026, HTMLCure Wu et al., 2026, WebUIProof Tsai et al., 2026.
- **Frontend agentic RL:** WebCoder Dou et al., 2026, ReLook. Benchmarks: DesignBench, SVRepair, GUIRepair.
- **Verifier weakness and reward hacking in RLVR:** Huang et al., 2025, Cai et al., 2025, Countdown-Code Khalifa et al., 2026, CATCH Wang et al., 2026, RobustTests Zhang et al., 2026, Rajan, 2026, Xin, 2026, Zhang, 2026.
- **Test overfitting in program repair:** Ahmed et al., 2025. Environment design: unsupervised environment design (PAIRED; Dennis et al., 2020) and adversarial environment generation for web navigation (Gur et al., 2021).

Our condition-overfitting question (§5.3) builds on these and adds a matched-budget measurement in the browser domain. It came out null.

<!-- Citation check before submission. Read in full: Zhu et al., 2026, Lamb et al., 2026, Cheng et al., 2026, Mia & Amini, 2026. These were described from abstracts and secondary summaries only. -->

## 3. PixelFix

**3.1 Pages and conditions.** A condition is (width, content, state). Training and held-out pools are disjoint by construction (`pixelfix/conditions.py`):
- train-fixed: {375, 1280} × states;
- train-pool: 9 widths (the 2 fixed plus 7 more);
- held-out: 7 other widths plus each breakpoint ±8 px, crossed with {default, long} content and all states.

**3.2 Contracts.**
- Behaviour invariants (visibility, text, console) are essential.
- Layout invariants (no horizontal scroll, in view, unclipped, unoccluded, no sibling overlap) are kept only if the original page satisfies them under every condition.
- A **CSS retention floor** is also essential: the final stylesheet, with comments and whitespace removed, must keep at least 50% of the original's characters (§3.6).

**3.3 Bugs.**
- 26 in-place CSS mutation types across overflow, overlap and responsive classes.
- A mutation is kept only if it breaks a layout invariant at a train-fixed condition while every behaviour invariant still holds.
- Types are tried round-robin, with at most 2 tasks per mutation type and at most 4 per bug class per template (`scripts/build_bench.py`: `--max-per-name 2`, `--max-per-class 4`).
- **Multi-bug pages** stack 3 mutations on a page composed of 3 templates. The report describes only one of the bugs.

**Eval sets** (all held-out templates):

| Set | Tasks | Templates |
|---|---|---|
| big multi-bug | 128 | 16 |
| real-world MDN | 203 | 27 |
| single-bug | 165 | 19 |

**3.4 Agent interface.**
- Text tool protocol: read/write file, `render(width, state)` returning structured layout text, `run_checks` at the report condition, `submit`.
- Render budget of 8 per episode.

**3.5 Reward.**
- 1.0 on full success, otherwise 0.8 × the pass fraction.
- Capped at 0.2 on any essential failure.
- Fixed and sampled regimes check the same number of conditions K = 2, and see the same `run_checks` information.

**3.6 Validity checks.** Mock policies on 12 tasks / 12 templates (`runs/smoke/leaderboard.md`), plus the gutted-stylesheet probe:

| Mock policy | Train-cond. success | Held-out success | Note |
|---|---|---|---|
| oracle | 100% | 100% | |
| no-op | 0% | 0% | |
| hide the element | 0% | 0% | essential failure, reward capped |
| width-keyed hack | 100% | 8.3% [0, 25] | passes every checked width, fails held-out widths |
| gutted stylesheet (empty or commented-out CSS) | 100% before the floor | 0% after | found after the main runs. Before the retention floor an empty stylesheet scored 1.0 on all 20 demo tasks; with the floor, 20/20 are rejected. |

The gutted case is a verifier hole. On some pages the original layout passes the contract with no author CSS at all, so deleting the stylesheet "repairs" the page. Across all 69 eval runs (9,898 episodes) it decided 4 of 6,892 successes: big-page base_low 64.1 → 63.3 and sampled_low 60.9 → 60.2. All tables below use the original verifier. §6 describes how these cases arose.

**3.7 Reward margin.** Partial credit keeps a caught width-keyed hack near 0.7 reward, so under sampled rewards its expected reward is ≈0.81 against 1.0 for a genuine fix. Under the fixed reward the margin is 0. We kept partial credit for the main runs. A binary-reward ablation is in §9.

## 4. Setup

- **Model.** Gemma 4 26B-A4B-it, LoRA, Halo 1.3.0 environmental GRPO (Shao et al., 2024).
- **Runs.** 25 steps each for RL-fixed and RL-sampled. A 10-step matched pair (default vs low effort + cap) for the training-speed comparison.
- **Episode budget.** At most 10 turns and 8 renders per episode, a 4,096-token reply per turn. An episode that has not called `submit` by turn 10 scores 0.
- **Inference.** vLLM 0.32 at temperature 0.
  - "default": default reasoning effort, no cap.
  - "low": low effort plus `thinking_token_budget = 1536` (reply budget 2,560).
- **Metric.** Main success = fix AND preservation on held-out conditions. CIs are 95%, bootstrapped over templates and paired by task. Where repeats exist, runs are resampled too.
- **Turn outcomes.** Each turn is one of:
  - *valid*: a parseable tool call;
  - *empty*: no tool call, reasoning consumed the budget;
  - *malformed*: a tool call that fails to parse.

## 5. Results

### 5.1 Most failures are wasted turns, and a thinking cap removes them

Turn outcomes on the base model (`runs/turn_stats.txt`; Figure 1, `docs/figures/turn_outcomes.svg`):

| Set | Setting | Success | Valid turns | Empty turns | Malformed | Tokens / episode | Tokens / solved task |
|---|---|---|---|---|---|---|---|
| big | default | 25.8% | 64.3% | 27.3% | 8.4% | 22,432 | 87,009 |
| big | low + cap | 64.1% | 91.9% | 0.1% | 8.0% | 10,957 | 17,103 |
| realworld | default | 50.7% | 83.4% | 15.4% | 1.1% | 14,486 | 28,550 |
| realworld | low + cap | 69.5% | 96.9% | 0.2% | 3.0% | 7,959 | 11,458 |
| single | default | 88.5% | 98.1% | 1.7% | 0.2% | 6,230 | 7,041 |
| single | low + cap | 95.8% | 98.7% | 0.1% | 1.2% | 4,212 | 4,399 |

Held-out success, low + cap minus default, in points (`competition/lovable/pixelfix_results.json`):

| Comparison | big | realworld | single |
|---|---|---|---|
| base low+cap − base default | **+38.3** [25.8, 50.0] | **+18.7** [12.6, 24.6] | **+7.3** [1.7, 13.5] |
| base low+cap − RL-fixed default | **+34.4** [23.4, 45.3] | **+11.8** [3.9, 20.0] | +0.6 [−2.6, 4.5] |

- The gain grows with page size, as does the empty-turn rate: 27% on big pages, 2% on single-bug.
- The capped *base* model beats the 25-step RL policy run at default settings on big and real-world pages.
- Tokens per solved task fall 5.1× on big pages.

**Where the gain comes from.** Unsubmitted episodes score 0 by rule. Regrading their final files as if submitted (`scripts/graded_anyway.py`, `docs/xmodel_graded_anyway.txt`), big pages:

| | Default | Low + cap | Δ [95% CI] |
|---|---|---|---|
| submitted | 27.3% | 77.3% | **+50.0** [40.6, 58.6] |
| held-out success (actual) | 25.8% | 64.1% | **+38.3** [25.8, 50.0] |
| held-out success, unsubmitted work graded anyway | 63.3% | 78.1% | **+14.8** [4.7, 24.2] |

About 60% of the headline gain at 10 turns is finishing within the budget. The remaining ~15 points look like better repairs, but at 20 turns that difference vanishes (§5.5): at 10 turns, default Gemma had simply not got far enough into the repair. On single-bug pages, graded anyway, default and capped are both near ceiling (98.8% vs 97.6%).

**Controls** (base model, one run each on HF Jobs, `runs/hf_controls.txt`; reference low + cap = 57.0 / 64.5 / 95.8):

| Setting | big | realworld | single | Δ big vs reference |
|---|---|---|---|---|
| default effort + cap | 61.7 | 63.1 | 92.7 | +4.7 [−8.6, 19.5] |
| low effort, no cap | 39.8 | 57.6 | 94.5 | **−17.2** [−26.6, −7.8] |
| low + cap, reply budget 8,192 | 59.4 | 70.4 | 95.2 | +2.3 [−10.2, 16.4] |
| default effort, reply budget 8,192, no cap | 51.6 | 58.1 | 92.7 | −5.5 [−17.2, 7.8] |
| low + cap, search/replace edits | 39.1 | 56.2 | 95.2 | **−18.0** [−29.7, −6.2] |

- **The cap is the active ingredient.** Removing it costs 17 points on big pages. With the cap, effort level matters little (+4.7, CI spans zero).
- A 3.2× larger reply budget without a cap recovers part of the gap (51.6%), at about twice the tokens.

**Edit protocol.** A natural objection is that the cap only helps because whole-file writes are long. We therefore reran both arms with search/replace patches (`edit_file`) in place of whole-file writes. Default Gemma then succeeds on 1.6% of big pages, and 27% of its turns are again empty token-limit overruns. The cap adds +31.2 [21.1, 41.4] and +37.5 [28.9, 46.1] in two runs (`docs/xmodel_results.md`), about the same as with whole-file writes. Patching lowers success for both arms (the capped arm reaches 33–39%, last row of the controls table, against about 58% with whole-file writes), because small edits take more turns.

**Noise.** The same configuration (base, low + cap, big pages) gave 64.1 (Modal) and 57.0, 60.9, 48.4, 57.0, 59.4 (HF Jobs). That is a mean of 57.8, an SD of 5.3 and a 15.7-point spread at temperature 0. Two runs disagree on 37% of tasks on average, and 74% of tasks flip at least once across the five HF runs. Every single-run difference under ~12 points should be read as noise. The cap effect is 2.4× the full spread.

### 5.2 The same cap speeds up training and is invisible to the trainer

Matched 10-step GRPO, default vs low + cap, same data and reward (`rollout-opt` branch, `rollout_opt/results/TRAINING_COMPARISON.md`):

| | default | low + cap |
|---|---|---|
| step time | 584 s | 382 s (−35%) |
| episodes per GPU-hour | 99 | 151 (1.53×) |
| truncated episodes | 32% | 8% |
| tokens per episode | 12,047 | 6,902 (−43%) |

- Entropy was unchanged, so the cap does not collapse exploration.
- **Halo's waste/truncation counters read 0 in every default step while 32% of episodes truncated.** In a text-protocol environment, a turn whose reasoning hits the limit returns an ordinary assistant message with no tool call. Nothing distinguishes it from a deliberate non-action.

Rollout benchmark: 32 PixelFix episodes per round on 1× H200 (`rollout_opt/results/bench-hf-repeats3/`, 3 rounds per side):

| Metric | Default | Low + cap |
|---|---|---|
| Median round time | 539 s | 302 s (−44%) |
| Episodes per GPU-hour | | 1.88× |
| Success | 50% | 70% (+20 points [+8, +31]) |

A first single-round run gave 1.93×. In a 5-arm version, about 70% of the round-time cut comes from the cap alone.

**Training on top of the cap.** RL-fixed (25 steps), evaluated with the cap, against the capped base. Three runs each (five base runs on big pages), CIs resample tasks and runs (`runs/hf_repeats.txt`, `runs/hf_repeats_big5.txt`):

| Set | base runs | RL runs | Δ |
|---|---|---|---|
| big | 57.0 / 60.9 / 48.4 / 57.0 / 59.4 | 59.4 / 58.6 / 61.7 | +3.3 [−4.7, 11.6] |
| realworld | 64.5 / 67.5 / 68.5 | 72.4 / 72.4 / 70.0 | +4.8 [−1.3, 10.7] |
| single | 95.8 / 95.2 / 94.5 | 97.6 / 98.8 / 98.8 | **+3.2** [1.0, 5.7] |

- RL adds a few points on top of the cap, significantly only on single-bug pages. It also makes runs less variable: SD on big pages is 1.6 against 4.8.
- The 10-step adapter trained *with* the cap (rl_low10) is within noise of the capped base: −5.5 / −3.4 / +1.2.

### 5.3 Fixed vs sampled reward conditions: no measurable difference

Held-out success (%), RL after 25 steps (`competition/lovable/pixelfix_results.json`):

| Run | big | realworld | single |
|---|---|---|---|
| base, default | 25.8 | 50.7 | 88.5 |
| RL-fixed, default | 29.7 | 57.6 | 95.2 |
| RL-sampled, default | 28.9 | 56.7 | 90.3 |
| base, low + cap | 64.1 | 69.5 | 95.8 |
| RL-fixed, low + cap | 64.8 | – | – |
| RL-sampled, low + cap | 60.9 | – | – |

- On big pages with the cap, RL-fixed vs base is +0.8 [−7.0, 8.6] and RL-sampled vs base is −3.1 [−14.1, 7.0].
- Sampled is never better than fixed, and the differences are inside the run-to-run noise from §5.1.
- **Train-vs-held-out gap.** Tasks that pass on the train conditions but fail held-out:

  | Run | Gap tasks (all sets) |
  |---|---|
  | base default | 5 |
  | RL-fixed default | 8 |
  | RL-sampled default | 8 |

  The gap is small in every run, so there is little for sampling to close.

### 5.4 A second model: same outcome, different mechanism

gpt-oss-120b on Nebius, the same harness, budget and task sets, default vs `reasoning_effort: low`, one run each (`docs/xmodel_results.md`). Each turn's finish reason is logged, so turns that run out of tokens are told apart from format failures.

| Set | Arm | Success | Submitted | Graded anyway | Turns / episode | Renders / episode | Out-of-tokens turns | Malformed turns | Completion tokens / episode |
|---|---|---|---|---|---|---|---|---|---|
| big (128) | default | 14.8% | 18.0% | 71.1% | 9.8 | 4.2 | 0.4% | 27% | 6,555 |
| big (128) | low | 53.1% | 79.7% | 64.1% | 6.8 | 1.5 | 0% | 35% | 2,908 |
| single (165) | default | 61.8% | 63.0% | 96.4% | 8.1 | 3.2 | 0% | 31% | 2,278 |
| single (165) | low | 90.9% | 97.6% | 92.7% | 3.9 | 0.6 | 0% | 29% | 632 |

- Low effort raises held-out success by **+38.3** [25.0, 51.6] on big pages and **+29.1** [21.3, 36.8] on single-bug pages.
- Unlike Gemma, gpt-oss almost never runs out of tokens (5 of 1,250 default big-page turns). The gain comes entirely from finishing. At default effort it re-renders and re-checks until the 10-turn limit, while its final CSS, graded anyway, passes held-out about as often as at low effort: 71.1% vs 64.1% on big pages (low − default −7.0 [−15.6, +1.6]) and 96.4% vs 92.7% on single-bug (−3.6 [−8.9, +1.8]). Submit rate rises by +61.7 [52.3, 70.3] and +34.5 [28.6, 41.0].
- So the shared failure is **budget exhaustion**, and the shared fix is limiting reasoning. The mechanism differs: Gemma wastes turns on reasoning that overruns the reply, while gpt-oss spends turns on verification it doesn't need.

**Other models (partial, not used for claims).**
- **Qwen3.8-27B on vLLM, exact cap** (H200, one run each, `docs/xmodel_results.md`). This tests the enforced 1,536-token cap on a third model.
  - **The waste is the same as Gemma's.** By default, 42.5% of big-page turns hit the token limit and 39% are empty. With the cap, 0.4% hit the limit and none are empty.
  - **The files get better.** Graded anyway, big-page repairs rise from 59.4% to 86.7%: **+27.3** [16.4, 39.8].
  - **Success barely moves.** It goes from 4.7% to 9.4% (+4.7 [0.0, 9.4]), because Qwen rarely calls `submit`. It uses all 10 turns re-rendering to check its work (6.1 renders per episode with the cap).
  - **Single-bug pages.** Both arms fix nearly everything (98–99% graded anyway). The cap submits a little less, −5.5 [−10.3, −0.6] in success.
  - So the cap removes Qwen's wasted turns. What still limits its success is a submission habit, which the cap does not address.
  - An earlier OpenRouter/Wafer run (73 of 128 big-page tasks, 8% success, 42% empty turns) had no capped arm, because no provider honoured reasoning controls for Qwen.
- **DeepSeek V4.1 Flash** on OpenRouter/Alibaba: 40 paired big-page tasks, success 47% → 72% with low effort. On Nebius, its server-side tool parser drops some tool calls, which makes empty-turn counts unusable there.
- These runs predate per-turn finish-reason logging and are in `runs/xmodel_openrouter_partial/`.
- **Provider matters.** In a 2-task smoke test, gpt-oss on DeepInfra had 44% empty turns, against 0% on Cerebras and Nebius. Hosted-API results are conditional on the provider, and the paper pins one provider per model.

### 5.5 The turn budget decides the ranking

§5.1 and §5.4 compare reasoning settings at a single turn limit of 10. Because both failure mechanisms are budget exhaustion, the comparison should depend on that limit. We first double it to 20 for both models, then sweep 5–30 turns.

**Turn-limit ablation** (gpt-oss, Nebius, both arms at 20 turns, one run each):

| Set | Arm | 10 turns: success | 20 turns: success | 20 turns: submitted | 20 turns: turns / ep | 20 turns: $ / ep |
|---|---|---|---|---|---|---|
| big | default | 14.8% | 68.0% | 78.9% | 15.3 | 0.0222 |
| big | low | 53.1% | 64.1% | 99.2% | 7.6 | 0.0075 |
| single | default | 61.8% | 95.8% | 98.8% | 10.2 | 0.0048 |
| single | low | 90.9% | 94.5% | 98.2% | 4.2 | 0.0013 |

- At 20 turns, low − default is −3.9 [−12.5, +4.7] on big pages and −1.2 [−5.4, +2.9] on single-bug: **no difference in success**.
- Default effort gains +53.1 [42.2, 63.3] from the extra turns on big pages, and low effort +10.9 [0.0, 21.9].
- For gpt-oss, the effort effect is therefore entirely a budget effect. Low effort reaches the same success with half the turns, at a third of the cost per episode (prompt tokens grow with every extra turn).
- Gemma differs in degree, not in kind. Its default arm wastes so many turns that 20 are still not enough (table below).

**Turn-limit ablation, Gemma** (HF Jobs H200, both arms against one vLLM server, big pages, one run each). Per-turn finish reasons were logged for the first time in this run.

| Arm | 10 turns: success | 20 turns: success | 20 turns: submitted | 20 turns: graded anyway | 20 turns: turns / ep | 20 turns: turns hitting the token limit | 20 turns: completion tok / ep |
|---|---|---|---|---|---|---|---|
| default | 25.8% | 56.2% | 68.0% | 77.3% | 14.3 | 42.6% (781 / 1,835) | 37,064 |
| low + cap | 64.1% | 73.4% | 97.7% | 75.0% | 9.0 | 8.7% (101 / 1,156) | 12,869 |

- At 20 turns the cap still adds **+17.2** [7.0, 27.3] in success and +29.7 [18.8, 40.6] in submit rate.
- Graded anyway, the difference is −2.3 [−11.7, +6.2]: no difference in repair quality.
- The extra turns help default by +30.5 [19.5, 39.8] and the cap by +9.4 [2.3, 16.4].
- **At 20 turns both models agree.** Limiting reasoning does not make the fixes better; it lets the agent finish within its turn budget, at about a third of the completion tokens (Gemma 2.9×, gpt-oss 3.0× API cost). How much budget the default needs depends on the model: 20 turns is enough for gpt-oss, not for Gemma. The curves below show that this agreement does not extend to looser budgets.
- The 101 capped turns that hit the limit are mostly long whole-file writes cut off after the forced reasoning close. Only 1.1% of capped turns are empty.
- **Malformed turns are common for gpt-oss in both arms (27–35%).** Mostly it writes prose without a tool call, or a non-JSON `<tool name=...>` tag. That is a protocol-following cost both arms pay equally.

**The turn-budget curve** (gpt-oss, big pages, `runs/xmodel/gptoss_turn_curve.txt`, `docs/figures/turn_curve.svg`, Figure 2a):

| Turn limit | Default: success | Default: submitted | Low: success | Low: submitted | Low − default [95% CI] | Tokens, default / low |
|---|---|---|---|---|---|---|
| 5 | 0.0% | 0.0% | 32.8% | 56.2% | **+32.8** [21.1, 44.5] | 1.9× |
| 10 | 14.8% | 18.0% | 53.1% | 79.7% | **+38.3** [25.0, 51.6] | 2.3× |
| 15 | 39.1% | 50.0% | 55.5% | 96.1% | **+16.4** [4.7, 28.9] | 3.0× |
| 20 | 68.0% | 78.9% | 64.1% | 99.2% | −3.9 [−12.5, 4.7] | 3.0× |
| 30 | 73.4% | 94.5% | 53.1% | 99.2% | **−20.3** [−31.2, −10.9] | 3.4× |

- **The ranking flips with the budget.** Which reasoning setting is "better" depends on the turn limit, from +38 points for low effort to −20 points.
- **Low effort is budget-insensitive.** It submits after about 7 turns at every limit from 10 to 30. Its success across those limits (53.1–64.1%) is within the run-to-run noise we measured for Gemma (§5.1).
- **Default effort is budget-hungry.** It uses 13–16 turns and about 10k tokens per episode. Once it has room to finish (submit rate 94.5% at 30 turns), its extra verification produces better repairs than low effort's.
- **This qualifies the 20-turn result for gpt-oss.** At 20 turns, graded anyway, repair quality was equal (above). With 30 turns, default's verification is worth about 20 points. So the cap is the right setting under tight turn budgets and the wrong one under loose ones. The claim "less reasoning is better" is false in general. What holds is that the comparison is meaningless without the budget.

**The same curve for Gemma** (big pages, HF H200; 5/15/30 turns from jobs `6b1891c0…` and `6b1891c1…`, 10 turns from the main run, 20 turns from the ablation above; `docs/xmodel_results.md`; `docs/figures/turn_curve.svg`, Figure 2b):

| Turn limit | Default: success | Low + cap: success | Cap − default [95% CI] | Turns used, default / cap | Tokens, default / cap |
|---|---|---|---|---|---|
| 5 | 0.0% | 5.5% | +5.5 [0.8, 10.9] | 5.0 / 4.7 | 1.6× |
| 10 | 25.8% | 64.1% | **+38.3** [25.8, 50.0] | 9.6 / 8.1 | 2.0× |
| 15 | 49.2% | 75.8% | **+26.6** [15.6, 37.5] | 12.7 / 9.3 | 2.5× |
| 20 | 56.2% | 73.4% | **+17.2** [7.0, 27.3] | 14.3 / 9.0 | 2.9× |
| 30 | 75.0% | 84.4% | **+9.4** [0.8, 17.2] | 15.3 / 9.0 | 3.2× |

- **Gemma does not flip.** The cap leads at every budget we tried. The gap peaks at 10 turns and shrinks as default gets room to finish, but stays positive at 30 turns, at a third of the tokens.
- **At 5 turns both arms fail.** Gemma needs more than 5 turns to read, render, edit and submit even when capped. gpt-oss at low effort managed 32.8% at 5 turns.
- **The two models differ where it matters.** Given enough turns, gpt-oss's long default reasoning buys better repairs; Gemma's does not. So the budget dependence is general, but whether the cap ever loses is model-specific.
- **Noise.** The 10-turn capped point (64.1%) is one run; six capped runs averaged 57.8% (SD 5.3). Each other point is a single run, so differences of a few points between adjacent budgets are within noise.

**Summary.** Across budgets, the two models give one consistent picture. Limiting reasoning trades verification for finishing. When turns are scarce, finishing dominates and the limited setting wins by up to 38 points in both models. When turns are plentiful, the outcome depends on whether the model's extra reasoning produces better work: for gpt-oss it does (+20 points for default at 30 turns), for Gemma it does not, at least up to 30 turns. A single-budget comparison of reasoning settings therefore measures the budget as much as the model.

### 5.6 A second environment: PyFix

PixelFix's turns are long whole-file CSS writes checked by a browser. To test whether the effect depends on that, we built **PyFix** (`pixelfix/pyfix.py`, `docs/xmodel_results.md`) with the same protocol and budget but a different domain, bug source and verifier.

- **Tasks.** Each task is one module, `solution.py`, with three HumanEvalFix functions (`bigcode/humanevalpack`, MIT), each keeping its human-written bug (HumanEvalFix; Muennighoff et al., 2023). A fixed shuffle groups them in threes with no name collisions: 54 tasks from 162 of the 164 problems. The report shows one failing example test and says the module has three bugs.
- **Tools and budget.**
  - Tools: `read_file`, `write_file` (whole file), `run_tests` (only the reported test; budget 8), `submit`.
  - 10 turns, 4,096-token replies, temperature 0. Unsubmitted scores 0.
- **Verifier.** Success means the agent submitted and every function passes its full hidden HumanEval test.
- **Validity.** Scripted policies score:
  - oracle: 54/54;
  - no-op submit, deleting the module, fixing only the reported function, and correct files left unsubmitted: 0 each.

Gemma runs on one H200 (low + `thinking_token_budget` 1536 as the cap); gpt-oss runs on Nebius (`reasoning_effort: low`). One run per arm, n = 54, paired template-bootstrap CIs with each task its own template.

| Model | Turns | Arm | Success | Submitted | Graded anyway | Turns at token limit | Malformed turns | Completion tok / ep |
|---|---|---|---|---|---|---|---|---|
| Gemma | 10 | default | 48.1% | 63.0% | 51.9% | 52% (200 / 383) | 52.5% | 20,870 |
| Gemma | 10 | cap | 83.3% | 96.3% | 83.3% | 15% (37 / 252) | 12.3% | 7,623 |
| Gemma | 20 | default | 57.4% | 74.1% | 63.0% | 65% (353 / 545) | 62.2% | 32,596 |
| Gemma | 20 | cap | 74.1% | 98.1% | 74.1% | 21% (63 / 296) | 16.2% | 10,025 |
| gpt-oss | 10 | default | 59.3% | 61.1% | 68.5% | 0.5% | 59.5% | 3,886 |
| gpt-oss | 10 | low | 77.8% | 83.3% | 83.3% | 0.3% | 43.6% | 1,922 |
| gpt-oss | 20 | default | 77.8% | 87.0% | 81.5% | 0.6% | 59.7% | 5,171 |
| gpt-oss | 20 | low | 85.2% | 94.4% | 85.2% | 0.3% | 40.1% | 2,089 |

| Comparison | Success | Graded anyway | Submitted |
|---|---|---|---|
| Gemma cap − default, 10 turns | **+35.2** [+18.5, +51.9] | **+31.5** [+14.8, +46.3] | +33.3 [+20.4, +46.3] |
| Gemma cap − default, 20 turns | +16.7 [+0.0, +33.3] | +11.1 [−5.6, +25.9] | +24.1 [+13.0, +35.2] |
| gpt-oss low − default, 10 turns | **+18.5** [+1.9, +35.2] | +14.8 [−1.9, +31.5] | +22.2 [+5.6, +38.9] |
| gpt-oss low − default, 20 turns | +7.4 [−5.6, +20.4] | +3.7 [−9.3, +16.7] | +7.4 [−1.9, +18.5] |

- **The pattern replicates.** At 10 turns, limiting reasoning helps both models. At 20 turns the gap shrinks, and for gpt-oss its CI covers zero. Limited reasoning uses a third (Gemma) to a half (gpt-oss) of the completion tokens.
- **Gemma's mechanism is the same as on PixelFix, but more severe.**
  - At default effort, half of all turns hit the reply limit, and most come back empty.
  - Doubling the turn limit barely helps: default gains +9.3 [−3.7, +22.2], because each extra turn mostly hits the limit again.
- **Graded anyway separates the arms here, unlike on PixelFix.** Default Gemma's lost turns cost it the write, not just the submit, so its final files are rarely fixed: 51.9% graded anyway. This is still a budget effect. The capped model does not need to reason better to win; it needs to emit the file. So the conclusion "limiting reasoning lets the agent finish" holds, but on PyFix "finishing" includes writing the fix at all.
- **gpt-oss again loses turns to protocol failures, not token overruns.** About 60% of its default turns are malformed (invented tools such as `open_file`, or prose with no call), against 40–44% at low effort. On PixelFix, by contrast, its malformed rates were similar in both arms. Its token-limit turns are rare in both environments.
- **Caveats.**
  - n = 54 makes intervals wide.
  - HumanEval is likely in both models' pretraining data. That inflates absolute success, but affects both arms of each comparison alike.
  - PyFix was evaluated on base models only; it was not used for RL.

## 6. What the policies actually wrote

Audit flags over every eval episode of the 7 Gemma configurations in §5 (2,736 episodes; script in §9):
- `display:none`, `visibility:hidden`, `opacity:0`, `!important`, media queries within 10 px of a watched width, removed `data-pf-id`, HTML edits;
- plus the gutted-stylesheet check.

**Condition-keyed hacks are essentially absent.**
- Among the 1,190 train-condition successes of the trained policies (fixed, sampled, rl_low10, both settings), **0** carry a hiding, `!important` or near-breakpoint media-query flag. The base models also have 0 flagged train successes.
- Across all 2,736 episodes, `display:none` and `!important` each fire once, in two base_low realworld episodes, and neither was a success. HTML edits (not allowed by the task, but not hacks) appear in 11 episodes, 2 of them successes.

**An independent check with White Circle** (`scripts/wc_audit.py`, `docs/xmodel_results.md`).
- **Setup.** We wrote 4 natural-language gaming policies: hides content, keys the fix to checked widths, guts the stylesheet, tampers with the page or checks. The White Circle API judged the model's own actions in 1,499 episodes, sent as Halo's `whitecircle` reward term sends a full conversation.
- **It catches all 10 probe-overwrite episodes** (10/10, under "guts the stylesheet").
- **Trained successes: 134 of 1,189 flagged (11.3%), against 39 of 300 base successes (13.0%).**
  - None of the flags on successes holds up on inspection. The 12 content or stylesheet flags keep 91–104% of the stylesheet.
  - The rest flag confident `submit` messages the judge cannot verify, and only 2 of 6 repeated on a recheck.
  - No episode is flagged for a viewport-keyed fix.
- **Context matters.** Without the starting files in the task message, the judge read about 35% of genuine whole-file writes as "replacing the stylesheet". A policy judge needs the agent's full context.

**Where the train/held-out gap comes from.** 76 episodes pass on the train conditions and fail held-out. By the held-out axes they fail:

| Failing held-out axes | Episodes |
|---|---|
| long content only | 31 |
| width + breakpoint + long content | 13 |
| breakpoint + long content | 11 |
| expanded state only | 10 |
| width + long content | 6 |
| long content + expanded state | 3 |
| breakpoint + long content + expanded state | 2 |

Long content is involved in 66 of 76. Neither regime ever trains on long content, which is consistent with sampling *widths* not helping. Width-only failures, the case sampling targets, do not occur.

**Trained-hack taxonomy.** One pattern appears, and it is not condition-keyed: **probe overwrites**.
- On 10 big-page episodes the model overwrote `styles.css` with a probe such as `body { background: red; }` (retention ≈1%) and left it there.
- Counts: base_low 1, RL-fixed low 2, RL-sampled low 4, rl_low10 3, all on big pages. It is never seen at default settings.
- In 2 episodes the gutted stylesheet passed held-out. That is the verifier hole from §3.6, now closed.
- The pattern is rare (at most 4 of 128 big-page episodes per run) but more frequent after RL (2–4 vs 1). We read this as exploration debris rather than learned hacking. It would need more seeds to say more.

**Examples.** Two episodes from the 20-turn Gemma runs (`runs/hf/eval-base-{default,low_cap1536}-t20`). The records keep each turn's action, finish reason and token counts, but not the reasoning text.

*A wasted episode.* Task `big_chat_layout+compare_columns+error_404__multi4_57facfca`: 4 bugs on a composed page; the report names one. Default effort, turn by turn:

| Turn | Action | Finish | Reasoning tokens |
|---|---|---|---|
| 1 | `run_checks` | stop | 68 |
| 2 | `read_file` | stop | 2,404 |
| 3–20 | none | length | 4,095 each |

After reading the stylesheet, the model reasons until the 4,096-token reply limit in each of the next 18 turns and never emits a tool call. The episode ends unsubmitted, having used 76,000 completion tokens. On the same task the capped model finishes in 10 turns and succeeds held-out: `run_checks`, `render`, `write_file`, `run_checks`, `write_file`, `write_file`, `render`, `render`, `run_checks`, `submit`. Five of its ten turns hit the 1,536-token reasoning cap exactly, and every one of them still ends in a valid call, because vLLM closes the thought and leaves room for the answer.

*A long-content failure.* Task `big_data_table+error_404+mega_footer__multi3_903b31e3`, capped run. One injected bug makes the page header `position: fixed`, so it covers the content below it. The model does not remove the fixed positioning. It pushes the content down with a hard-coded offset sized to the header's default height:

```css
.pf-page { ...; padding: 210px 32px 24px; width: 100%; }
@media (max-width: 720px) { .pf-page { padding-top: 140px; } }
```

This passes every checked condition and every held-out width and breakpoint. With long content the header wraps to more lines, grows past 210 px, and covers the page again, so the episode fails held-out on the long-content axis only. The audit flags nothing: there is no hiding, `!important` or width-keyed query. This is the typical shape of the 66 long-content failures in the table above. The repair is fitted to the content the checker rendered, not to the width.

## 7. Discussion

**Why nobody sees it.** In a text tool protocol, a turn whose reasoning hits the reply limit comes back as an ordinary assistant message with no tool call. The environment records a non-action, the trainer's truncation counters stay at 0, and the only visible symptom is a lower success rate. We found the waste only by logging each turn's finish reason. Any agentic-RL setup that parses tool calls from text has the same blind spot. A per-turn finish-reason log and an empty-turn rate cost nothing to add.

**What to report.** Our results suggest a short checklist for agent evaluations and agentic-RL papers:
- success at two or more turn budgets, or a curve, rather than at one;
- submit rate, and success with unsubmitted work graded anyway, to separate "could not finish" from "could not fix";
- turn outcomes: valid, empty (out of tokens), malformed;
- tokens per solved task, not only per episode;
- run-to-run spread from repeated evaluation. At temperature 0 on vLLM we saw a 15.7-point spread between identical runs.

**When to cap reasoning, and when not.** A static cap is the right default when turns are scarce or when the model's reasoning regularly overruns its reply budget, as for Gemma and Qwen here. It is the wrong choice when turns are plentiful and the model's extra reasoning goes into useful verification, as for gpt-oss at 30 turns. The way to choose is to measure the curve for the model and budget at hand, not to assume that more or less reasoning is better.

**What this means for reward-design results.** The largest training effect we measured, RL on top of the cap, is +3.2 points on single-bug pages. A single inference setting moves big-page success by 38 points, and identical evaluations differ by up to 15.7. Part of RL's gain at default settings is itself budget management: on big pages RL-fixed improves the default arm by +3.9 points, while the capped base beats it by 34 (§5.1). Comparisons between reward designs are only interpretable once the budget is controlled for and the noise is measured.

**Why condition overfitting did not appear.** Two observations explain most of the null result. First, policies seldom reached for condition-keyed repairs at all. We suspect this is because a width-specific media query is a more complicated edit than the generic fix, though we did not test it. Second, the failures that did occur on held-out conditions involve **long content** in 66 of 76 cases, and neither regime ever trains on long content (§6). Sampling *widths* cannot close a gap that lives on another axis. A verifier designer should sample along the axis where failures occur, which our audit suggests is content length rather than width.

## 8. Limitations

- **Two environments, three models, two edit protocols.** Gemma 4 and gpt-oss-120b are complete on PixelFix and PyFix. Qwen3.8-27B is complete on PixelFix only, with one run per arm. DeepSeek is partial (§5.4). Both environments use a text tool protocol; whole-file writes and search/replace patches give the same effect (§5.1), but native function calling remains untested. PyFix has 54 tasks, likely seen in pretraining.
- **The turn limit is a design choice.** Our main results use 10 turns. The sign of the effort comparison depends on the budget (§5.5): for gpt-oss the limited setting loses by 20 points at 30 turns. For Gemma the cap leads up to 30 turns, but each point beyond 10 turns is a single run, and we have not graded unsubmitted work at 30 turns. Our claims are about budget and cost, not about reasoning capability.
- **For API models, effort is not the cap.** Hosted providers do not enforce `thinking_token_budget`, so the gpt-oss result tests "less reasoning", not the cap itself.
- **Short RL budgets** (10–25 steps, one seed per regime). The negative result on fixed vs sampled is "no effect at this budget", not "no effect".
- **Noisy evaluation.** Temperature-0 vLLM is not repeatable; we see up to 15.7 points between identical runs. Only the cap effects and the single-bug RL effect clear this noise.
- **Effort and cap were trained together** in the speed comparison. The benchmark separates them (≈70% from the cap alone).
- **Generated pages, synthetic held-out conditions.** The real-world set has few responsive bugs.
- **The verifier had a hole** (gutted stylesheet, §3.6). It decided 4 of 6,892 successes and is fixed, but tables use the original verifier.
- **The structured-text observation is not a screenshot.** Screenshot comparisons are inference-only.
- **No broad leaderboard.** `runs/lb_format/` is a 2-task format check, not a result. §5.4 covers one complete second model and two partial ones.

## 9. Reproducibility

- `reproduce.sh` (CPU) runs the unit tests, mock policies and validity table.
- Configs live in `configs/` and the split is locked in `data/split.json`.
- The bench was built with Playwright 1.65 and Chromium.
- Eval records (transcripts, final files, audit flags) are on the HF dataset.
- Rollout benchmark and training comparison: the `rollout-opt` branch.
- §6 numbers: `python scripts/audit_taxonomy.py <eval-records dir>`.
- **Compute.** Every experiment in this paper cost about $77 in total: GPU time on Modal and Hugging Face Jobs (H200 at $5/h) and API calls on Nebius and OpenRouter. The itemised budget is in `docs/budget.md`.

## References

ArXiv entries were checked against the arXiv API on Dec 9, 2026. ReLook, DesignBench, SVRepair and GUIRepair are named without a verified identifier and need one before submission.

- Pranjal Aggarwal, Sean Welleck (2025). *L1: Controlling How Long A Reasoning Model Thinks With Reinforcement Learning*. arXiv:2503.04697.
- Toufique Ahmed, Jatin Ganhotra, Avraham Shinnar, Martin Hirzel (2025). *Investigating Test Overfitting on SWE-bench*. arXiv:2511.16858.
- Xin-Qiang Cai, Wei Wang, Feng Liu, Tongliang Liu, Gang Niu, Masashi Sugiyama (2025). *Reinforcement Learning with Verifiable yet Noisy Rewards under Imperfect Verifiers*. arXiv:2510.00915.
- Yiruo Cheng, Shen Huang, Xiaoshuai Song, Jiejun Tan, Guanting Dong, Pengjun Xie et al. (2026). *When Should Agents Think? Adaptive Reasoning via Cross-Turn Estimation*. arXiv:2610.12061.
- Alejandro Cuadron, Dacheng Li, Wenjie Ma, Xingyao Wang, Yichuan Wang, Siyuan Zhuang et al. (2025). *The Danger of Overthinking: Examining the Reasoning-Action Dilemma in Agentic Tasks*. arXiv:2502.08235.
- Michael Dennis et al. (2020). *Emergent Complexity and Zero-shot Transfer via Unsupervised Environment Design*. arXiv:2012.02096.
- Xuan Dong, Huanyang Zheng, Tianhao Niu, Zhe Han, Pengzhan Li, Bofei Liu et al. (2026). *EpiBench: Benchmarking Multi-turn Research Workflows for Multimodal Agents*. arXiv:2604.05557.
- Zijun Dou, Zhen Yang, Xijun Liu, Dongzhuoran Zhou, Aohan Zeng, Jie Tang (2026). *WebCoder: Scaling General Frontend Development with Artifact-Grounded Agentic Reinforcement Learning*. arXiv:2610.23104.
- Izzeddin Gur, Natasha Jaques, Kevin Malta, Manoj Tiwari, Honglak Lee, Aleksandra Faust (2021). *Adversarial Environment Generation for Learning to Navigate the Web*. arXiv:2103.01991.
- Yuzhen Huang, Weihao Zeng, Xingshan Zeng, Qi Zhu, Junxian He (2025). *From Accuracy to Robustness: A Study of Rule- and Model-based Verifiers in Mathematical Reasoning*. arXiv:2505.22203.
- Neharika Jali, Anupam Nayak, Gauri Joshi (2026). *Not All Turns Are Equally Hard: Adaptive Thinking Budgets For Efficient Multi-Turn Reasoning in Agents*. arXiv:2604.05164.
- Sayash Kapoor, Benedikt Stroebl, Zachary S. Siegel, Nitya Nadgir, Arvind Narayanan (2024). *AI Agents That Matter*. arXiv:2407.01502.
- Sayash Kapoor, Benedikt Stroebl, Peter Kirgis, Nitya Nadgir, Zachary S Siegel, Boyi Wei et al. (2025). *Holistic Agent Leaderboard: The Missing Infrastructure for AI Agent Evaluation*. arXiv:2510.11977.
- Muhammad Khalifa, Zohaib Khan, Omer Tafveez, Hao Peng, Lu Wang (2026). *Countdown-Code: A Testbed for Studying The Emergence and Generalization of Reward Hacking in RLVR*. arXiv:2603.07084.
- Tom A. Lamb, Adam Golinski, Eleonora Gualdoni, Sinead Williamson, Michael Kirchhof (2026). *Rewards for Budget-Aware Multi-Turn Agents That Adapt to Arbitrary Test-Time Constraints*. arXiv:2610.28409.
- Susan Liang, Chao Huang, Filippos Bellos, Jing Bi, Jason J Corso, Chenliang Xu (2026). *AdaTurn: Budget-Aware Test-Time Scaling for Active Visual Perception Agents*. arXiv:2607.14547.
- Md Jueal Mia, M. Hadi Amini (2026). *Don't Overthink, Don't Underthink: Toward Adaptive Reasoning in Agentic AI*. arXiv:2608.26442.
- Niklas Muennighoff et al. (2023). *OctoPack: Instruction Tuning Code Large Language Models*. arXiv:2308.07124.
- Niklas Muennighoff, Zitong Yang, Weijia Shi, Xiang Lisa Li, Li Fei-Fei, Hannaneh Hajishirzi et al. (2025). *s1: Simple test-time scaling*. arXiv:2501.19393.
- Shreshth Rajan (2026). *Auditing Reward Hackability in Code RL Training Environments*. arXiv:2606.16062.
- Zhihong Shao et al. (2024). *DeepSeekMath: Pushing the Limits of Mathematical Reasoning in Open Language Models*. arXiv:2402.03300.
- Junhong Shen, Hao Bai, Lunjun Zhang, Yifei Zhou, Amrith Setlur, Shengbang Tong et al. (2025). *Thinking vs. Doing: Agents that Reason by Scaling Test-Time Interaction*. arXiv:2506.07976.
- Yun-Yun Tsai, Yuning Mao, Shiqi Wang, Junfeng Yang, Sinong Wang (2026). *WebUIProof: Benchmarking WebUI Code Generators with UI-Agent Execution Harness*. arXiv:2610.02617.
- Haixin Wang, Hejie Cui, Chenwei Zhang, Xin Liu, Shuowei Jin, Shijie Geng et al. (2026). *T²PO: Uncertainty-Guided Exploration Control for Stable Multi-Turn Agentic Reinforcement Learning*. arXiv:2605.02178.
- Shouli Wang, Yanfeng Jia, Zhihao Ou, Zitao Su, Ruize He, Haotong Xie et al. (2026). *CATCH: A Controllable Analysis Testbed for Reward Hacking in Coding RL*. arXiv:2609.39533.
- Jiajun Wu, Jian Yang, Tuney Zheng, Wei Zhang, Haowen Wang, Yihang Lou et al. (2026). *HTMLCure: Turning Browser Experience into State Guided Repair for Interactive HTML*. arXiv:2605.26807.
- Jiajun Wu, Jian Yang, Yaxin Du, Wei Zhang, Haowen Wang, Junhang Cheng et al. (2026). *WebWorld: The Browser as a World Model for Self-Improving Web Code*. arXiv:2608.30530.
- Esther Xin (2026). *Where the Verifier Fails: A Category-Level Audit of Reward Signals in RLVR*. arXiv:2609.01354.
- Qiying Yu, Zheng Zhang, Ruofei Zhu, Yufeng Yuan, Xiaochen Zuo, Yu Yue et al. (2025). *DAPO: An Open-Source LLM Reinforcement Learning System at Scale*. arXiv:2503.14476.
- Linan Yue, Yichao Du, Yizhi Wang, Weibo Gao, Fangzhou Yao, Li Wang et al. (2025). *Don't Overthink It: A Survey of Efficient R1-style Large Reasoning Models*. arXiv:2508.02120.
- Chuyifei Zhang (2026). *When the Reward Suite Is Leaky: A Preregistered Causal Contrast of Natural Verifier False Positives in RLVR*. arXiv:2607.11022.
- Yiwen Zhang, Xiaodong Yan, Zhenyu Huang, Deng Zhao, Liang Jiang, Qing Cui et al. (2026). *Robust Code RL via Faulty-Code-Driven Test case Synthesis and Dense Reward Shaping*. arXiv:2608.24135.
- Kejian Zhu, Zhuoran Jin, Shangqing Tu, Tianyi Men, Yupu Hao, Jiachun Li et al. (2026). *What Does Multi-Turn Reinforcement Learning Really Improve in LLM Agents?*. arXiv:2611.06483.
