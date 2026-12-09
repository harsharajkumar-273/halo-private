# Out of Turns: Reasoning Budget, Not Reward Hacking, Limits Browser-Rewarded Repair Agents

*Working draft, Dec 9. Every number comes from a file in this repo or from the eval records on the HF dataset; the source is named beside each table. The target is ICML 2027 (abstract Jan 14, paper Jan 22). Section 9 lists what was spent and what is left of the $100 budget.*

## Abstract

Browser-rewarded RL for frontend repair invites a specific failure: a policy that satisfies the few widths and states its verifier renders, and breaks elsewhere. We built PixelFix, a CSS-repair environment with contracts recorded over 20–50 browser conditions per page, and trained Gemma 4 26B-A4B with environmental GRPO under fixed and sampled reward conditions at a matched render budget. The predicted overfitting barely appears: the two regimes are indistinguishable on held-out conditions, and trained policies almost never write viewport-keyed or hiding repairs, which an independent White Circle audit confirms. What limits the agent instead is the turn budget. On big multi-bug pages, 27% of Gemma's turns spend the whole token budget on reasoning and emit no action, and most episodes end unsubmitted. A one-line cap on reasoning tokens raises held-out success from 25.8% to 64.1% (+38.3 points [25.8, 50.0]), more than any training effect we measured, at a third of the tokens. The effect replicates with search/replace edits instead of whole-file writes, on a second environment (multi-bug Python repair from HumanEvalFix), and on two further models, but its sign depends on the turn budget. For gpt-oss-120b, low effort wins by 38 points at 10 turns and loses by 20 at 30 turns; for Gemma the cap leads at every budget from 5 to 30 turns. The waste is invisible to the trainer's own counters, yet the same cap makes GRPO steps 35% faster. We conclude that success at a single turn budget is not a property of the model, and that agentic-RL results should be reported against the turn budget, with submit rates and turn outcomes.

## Summary of findings

We set out to measure *condition overfitting*: whether RL against a browser verifier that renders only a few widths and states learns repairs that fail under conditions it never checked. We built PixelFix, a CSS-repair environment with browser contracts recorded over 20–50 conditions per page. We trained Gemma 4 26B-A4B with Halo environmental GRPO under a fixed and a sampled reward-condition regime at a matched render budget.

The overfitting we designed for barely shows up. Trained policies almost never write viewport-keyed or hiding repairs (0 hiding, `!important` or near-breakpoint flags in 1,190 trained-policy successes on the train conditions; an independent White Circle policy check catches 10/10 known probe overwrites and confirms none among them). Fixed and sampled regimes are indistinguishable on held-out success (paired difference +0.8 and −3.1 points on big multi-bug pages, CIs spanning zero).

The failure that does dominate is mundane: **episodes run out of turns before they submit.** On big multi-bug pages, 73% of Gemma's default-setting episodes end at the 10-turn limit unsubmitted. The cause is wasted turns: 27% of turns spend the whole token budget on reasoning and emit no tool call. A one-line cap on reasoning tokens raises base-model held-out success on big pages from 25.8% to 64.1% (+38.3 points [25.8, 50.0]), larger than every training effect we measured. Doubling the turn limit to 20 does not close the gap: the cap still adds +17.2 [7.0, 27.3], because 43% of default turns still hit the token limit. At 20 turns, the cap does not produce better PixelFix repairs: grading unsubmitted work anyway gives 77.3% vs 75.0% (−2.3 [−11.7, +6.2]). The whole effect is finishing within the budget, at a third of the completion tokens.

gpt-oss-120b shows the same outcome through a different mechanism. It almost never overruns its token budget, but at default effort it keeps re-rendering and verifying. 82% of its big-page episodes end unsubmitted, although their final CSS would pass about as often as at low effort. At 10 turns, low effort raises its success from 14.8% to 53.1% (+38.3 [25.0, 51.6]). A turn-budget curve from 5 to 30 turns shows the ranking **flip**. Low effort leads by +32.8 at 5 turns and +38.3 at 10. The gap closes at 20 turns. At 30 turns default leads by 20.3 points [10.9, 31.2] (73.4% vs 53.1%), at 3.4× the tokens. Low effort submits after about 7 turns whatever the budget. Default needs about 15 turns, and only then does its extra verification pay off. Gemma's curve does not flip: the cap leads at every budget from 5 to 30 turns, shrinking from +38.3 at 10 turns to +9.4 [0.8, 17.2] at 30, at a third of the tokens. On Qwen3.8-27B, the enforced cap removes the same wasted turns (42.5% → 0.4% of big-page turns hit the limit). It raises graded-anyway repairs by +27.3 [16.4, 39.8], but success stays low because Qwen rarely submits.

A second environment replicates the effect. PyFix is a multi-bug Python repair task built from HumanEvalFix's human-written bugs, run under the same tool protocol and turn budget. At 10 turns the cap raises success by **+35.2** [18.5, 51.9] for Gemma and +18.5 [1.9, 35.2] for gpt-oss, and the gaps shrink at 20 turns. Here, default Gemma's wasted turns cost it the write itself, not just the submit: half its turns hit the token limit, and its final files are rarely fixed at all.

The same cap makes GRPO steps 35% faster and the rollout benchmark 1.88× more episodes per GPU-hour, reproduced over 3 rounds. Halo's own waste counters read 0 throughout. The lesson is that **success at a single turn budget is not a property of the model**. Reasoning effort trades turns and tokens for success, so agentic-RL papers should report success against the turn budget, together with turn-outcome and submit-rate statistics, before reward-design results.

- **The edit protocol does not matter.** With search/replace patches instead of whole-file writes, default Gemma succeeds on 1.6% of big pages and the cap adds +31.2 [21.1, 41.4] and +37.5 [28.9, 46.1] in two runs (§5.1).

## 1. Introduction

- Browser-in-the-loop rewards are now common for frontend agents: WebCoder, ReLook, HTMLCure, WebWorld, WebUIProof. A verifier's *coverage* (which widths, content and states it renders) is a design choice that is rarely reported. Coverage could be Goodharted: a policy might satisfy the checked widths with a media query at exactly 375 px.
- We built a controlled testbed to measure this (§3) and ran the planned comparison (§5.3). The predicted gap is small and within noise, and trained policies do not write the predicted hacks (§6).
- What limits the agent instead is the turn budget. Episodes end unsubmitted, through turns wasted on overlong reasoning (Gemma) or through over-verification (gpt-oss). Wasted turns are invisible to the trainer's counters in a text-protocol environment, because a truncated turn looks like an ordinary turn without a tool call. Limiting reasoning fixes most of it at inference and in training (§5.1, §5.2, §5.4).
- The effect is not specific to PixelFix. In a second environment, PyFix, it appears for both models: multi-bug Python repair with human-written bugs and a unit-test verifier (§5.5).
- **The claim is a measurement, not a method.** Capping thinking tokens is an existing vLLM feature. Overthinking in agents has been observed before (Cuadron et al.; T²PO), and learned budget allocation is an active area (§2). What we add:
  - how large the effect is, against training effects;
  - which controls rule out simpler explanations;
  - that it is invisible to standard monitoring.

**Contributions.**
1. **PixelFix**: 62 generated templates (43 train / 19 eval, split by template), 26 CSS mutation types in 3 bug classes, plus an eval-only set of real MDN pages (CC0). Contracts separate the fix from preservation, and the reward is validated against mock policies including a gutted-stylesheet hack (§3.6).
2. **The turn-budget finding**: turn-outcome and submit-rate statistics, a split of the gain into repair quality vs finishing on time, a cap ablation with 5 controls, run-to-run noise from 6 repeats, a second model with a different failure mechanism, a second environment (PyFix, from HumanEvalFix), and the training-speed and rollout-throughput effect (§5.1, §5.2, §5.4).
3. **A negative result on condition overfitting**: matched-budget fixed vs sampled reward conditions, per-axis held-out success, and an audit of what trained policies actually wrote (§5.3, §6).

## 2. Related work

**Overthinking in agents.** Cuadron et al. (2502.08235) analyse 4,018 SWE-bench Verified trajectories and find that reasoning models favour internal reasoning over acting ("analysis paralysis", rogue actions, premature disengagement), and that higher overthinking scores go with lower resolution rates. "Don't Overthink, Don't Underthink" (2608.26442) reports the same trade-off on GAIA, including token-limit exhaustion without gains. These studies are observational: they score trajectories for overthinking and correlate. We intervene, with an enforced per-turn reasoning cap and five controls (§5.1). We then split the effect into repair quality versus finishing within the budget, and find that on PixelFix it is almost entirely finishing.

**The lost action.** T²PO (2605.02178, ICML 2026) observes that in multi-turn agent RL a reasoning trace can outgrow the output budget before the action is emitted. It adds an uncertainty-triggered "stop thinking" intervention and turn resampling to stabilise training. We measure how much this costs. A truncated turn produces no tool call, so in a text-protocol environment it is a turn spent with nothing done. For Gemma 4 these turns are 27% of all turns, and for Qwen3.8 39% on big pages. The trainer's counters see none of them, because the environment records an ordinary turn without a call (§5.2). We also show that a fixed cap, with no learned controller, removes almost all of them.

**Budget allocation for agents.** Several methods learn how to spend a budget across turns:
- per-turn thinking budgets trained with GRPO (TAB, 2604.05164);
- budget-conditioned rewards for multi-turn agents (2610.28409);
- deciding which turns need fresh reasoning (RACE, 2610.12061);
- conditioning on the remaining turn budget, so the agent answers before the limit (AdaTurn, 2607.14547).

Our results support this line of work: success depends heavily on how reasoning and turns are traded. They also give it a strong, simple baseline. A single static cap moves base Gemma from 25.8% to 64.1% on big pages, which is larger than any training effect we measured. Thinking vs. Doing (TTI, 2506.07976, NeurIPS 2025) argues for scaling interaction rather than per-step reasoning. Our gpt-oss result is a case of the same trade-off: at default effort it re-verifies until it runs out of turns.

**Reasoning-length control.** Most length control targets single-turn reasoning:
- budget forcing (s1, 2501.19393);
- RL with length targets (L1, 2503.04697);
- overlong filtering and soft overlong penalties in RL (DAPO, 2503.14476);
- the efficient-reasoning literature surveyed in 2508.02120.

In that setting the cost of overthinking is tokens and latency. In a multi-turn tool protocol it is also a lost action and, at a fixed turn limit, an unsubmitted episode. That is why the effect here is tens of points of success rather than a cost saving. We use vLLM's existing `thinking_token_budget`, and we do not propose a new control method.

**Agent evaluation and budgets.** Kapoor et al. (2407.01502, TMLR 2025) argue that agent evaluations must be cost-controlled, and HAL (2510.11977, ICLR 2026) builds that into a leaderboard. Benchmark papers report that success moves with the step limit (e.g. EpiBench 2604.05557; AdaTurn's 48.0% → 26.5% at 4 turns). Closest to our conclusion, 2611.06483 asks what multi-turn RL improves and reports that its gains depend on the interaction budget, shrinking when the budget is tight. Our evidence points the same way from the inference side: at one fixed turn limit, a reasoning setting outweighs RL. We therefore recommend reporting success against the turn budget, with turn-outcome and submit-rate statistics (§5.4).

**What we do not claim.**
- **Browser-verified repair and preservation:** WebWorld 2608.30530, HTMLCure 2605.26807, WebUIProof 2610.02617.
- **Frontend agentic RL:** WebCoder 2610.23104, ReLook. Benchmarks: DesignBench, SVRepair, GUIRepair.
- **Verifier weakness and reward hacking in RLVR:** 2505.22203, 2510.00915, Countdown-Code 2603.07084, CATCH 2609.39533, RobustTests 2608.24135, 2606.16062, 2609.01354, 2607.11022.
- **Test overfitting in program repair:** 2511.16858. Domain randomization of the environment: PAIRED 2103.01991.

Our condition-overfitting question (§5.3) builds on these and adds a matched-budget measurement in the browser domain. It came out null.

<!-- Citation check before submission. Read in full: 2611.06483, 2610.28409, 2610.12061, 2608.26442. These were described from abstracts and secondary summaries only. -->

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

- **Model.** Gemma 4 26B-A4B-it, LoRA, Halo 1.3.0 environmental GRPO.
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

Turn outcomes on the base model (`runs/turn_stats.txt`):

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

About 60% of the headline gain at 10 turns is finishing within the budget. The remaining ~15 points look like better repairs, but at 20 turns that difference vanishes (§5.4): at 10 turns, default Gemma had simply not got far enough into the repair. On single-bug pages, graded anyway, default and capped are both near ceiling (98.8% vs 97.6%).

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
- Switching from whole-file writes to search/replace edits hurts on big pages (−18.0). This argues against "the cap just shortens outputs" as the explanation.

**Edit protocol.** With search/replace patches (`edit_file`) in place of whole-file writes, default Gemma succeeds on 1.6% of big pages. 27% of its turns are again empty token-limit overruns. The cap adds +31.2 [21.1, 41.4] and +37.5 [28.9, 46.1] in two runs (`docs/xmodel_results.md`). So the effect is not an artifact of long whole-file writes. Patching lowers success for both arms: the capped arm reaches 33–39% against about 58% with whole-file writes.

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
- **Both models agree.** Limiting reasoning does not make the fixes better. It lets the agent finish within its turn budget, at about a third of the completion tokens (Gemma 2.9×, gpt-oss 3.0× API cost). How much budget the default needs depends on the model: 20 turns is enough for gpt-oss, not for Gemma.
- The 101 capped turns that hit the limit are mostly long whole-file writes cut off after the forced reasoning close. Only 1.1% of capped turns are empty.
- **Malformed turns are common for gpt-oss in both arms (27–35%).** Mostly it writes prose without a tool call, or a non-JSON `<tool name=...>` tag. That is a protocol-following cost both arms pay equally.

**The turn-budget curve** (gpt-oss, big pages, `runs/xmodel/gptoss_turn_curve.txt`, `docs/figures/turn_curve.svg`, panel a):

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
- **This qualifies the PixelFix claim for gpt-oss.** At 20 turns, graded anyway, repair quality was equal (§5.4 above). With 30 turns, default's verification is worth about 20 points. So the cap is the right setting under tight turn budgets and the wrong one under loose ones. The claim "less reasoning is better" is false in general. What holds is that the comparison is meaningless without the budget.

**The same curve for Gemma** (big pages, HF H200; 5/15/30 turns from jobs `6b1891c0…` and `6b1891c1…`, 10 turns from the main run, 20 turns from §5.4; `docs/xmodel_results.md`; `docs/figures/turn_curve.svg`, panel b):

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

### 5.5 A second environment: PyFix

PixelFix's turns are long whole-file CSS writes checked by a browser. To test whether the effect depends on that, we built **PyFix** (`pixelfix/pyfix.py`, `docs/xmodel_results.md`) with the same protocol and budget but a different domain, bug source and verifier.

- **Tasks.** Each task is one module, `solution.py`, with three HumanEvalFix functions (`bigcode/humanevalpack`, MIT), each keeping its human-written bug. A fixed shuffle groups them in threes with no name collisions: 54 tasks from 162 of the 164 problems. The report shows one failing example test and says the module has three bugs.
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

Audit flags over every eval episode of the 7 Gemma configurations in §5 (2,736 episodes; script in §8):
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

**Qualitative examples** (to add from the trajectory viewer):
- a wasted turn: reasoning to the limit, no tool call;
- a capped turn: forced close, then a correct write;
- a long-content failure: a fixed width that wraps badly with long text;
- a probe overwrite.

## 7. Limitations

- **Two environments, three models, two edit protocols.** Gemma 4 and gpt-oss-120b are complete on PixelFix and PyFix. Qwen3.8-27B is complete on PixelFix only, with one run per arm. DeepSeek is partial (§5.4). Both environments use a text tool protocol. A PixelFix check with search/replace patches in place of whole-file writes gives the same effect for Gemma: +31.2 [21.1, 41.4] and +37.5 [28.9, 46.1] over two capped runs, with 27% empty default turns (§5.1). Native function calling remains untested. PyFix has 54 tasks, likely seen in pretraining.
- **The turn limit is a design choice.** The main results use 10 turns per episode. At 20 turns, gpt-oss's gap disappears and at 30 it reverses, while Gemma's shrinks from +38.3 to +9.4 at 30 but remains (§5.4). At 20 turns, on PixelFix, in neither model does the cap improve repair quality once unsubmitted work is graded; we have not graded unsubmitted work at 30 turns. On PyFix, default Gemma often never writes a fix, so graded anyway also favours the cap (§5.5). The claims are therefore about budget and cost, not capability. For gpt-oss we ran 5–30 turns: the cap wins below 20 turns and loses by 20 points at 30 (§5.4). For Gemma the cap leads at every budget from 5 to 30 turns, but each point beyond 10 turns is a single run.
- **For API models, effort is not the cap.** Hosted providers do not enforce `thinking_token_budget`, so the gpt-oss result tests "less reasoning", not the cap itself.
- **Short RL budgets** (10–25 steps, one seed per regime). The negative result on fixed vs sampled is "no effect at this budget", not "no effect".
- **Noisy evaluation.** Temperature-0 vLLM is not repeatable; we see up to 15.7 points between identical runs. Only the cap effects and the single-bug RL effect clear this noise.
- **Effort and cap were trained together** in the speed comparison. The benchmark separates them (≈70% from the cap alone).
- **Generated pages, synthetic held-out conditions.** The real-world set has few responsive bugs.
- **The verifier had a hole** (gutted stylesheet, §3.6). It decided 4 of 6,892 successes and is fixed, but tables use the original verifier.
- **The structured-text observation is not a screenshot.** Screenshot comparisons are inference-only.
- **No broad leaderboard.** `runs/lb_format/` is a 2-task format check, not a result. §5.4 covers one complete second model and two partial ones.

## 8. Reproducibility

- `reproduce.sh` (CPU) runs the unit tests, mock policies and validity table.
- Configs live in `configs/` and the split is locked in `data/split.json`.
- The bench was built with Playwright 1.65 and Chromium.
- Eval records (transcripts, final files, audit flags) are on the HF dataset.
- Rollout benchmark and training comparison: the `rollout-opt` branch.
- §6 numbers: `python scripts/audit_taxonomy.py <eval-records dir>`.

## 9. Remaining experiments within $100

Prices:
- HF Jobs: H200 at $5/h.
- OpenRouter/Nebius API calls: ≈$0.5–3 per model over the 128 big-page tasks, judging by tokens per episode.

All GPU launches still need approval one by one.

| # | Experiment | Why | Est. cost |
|---|---|---|---|
| 1 | ~~Cap effect on other models via API~~ **Done** (§5.4): gpt-oss complete; Qwen and DeepSeek partial | | spent ≈ $9 |
| 1b | ~~Turn-limit ablation~~ **Done** (§5.4): gpt-oss at 20 turns (≈ $4.80), Gemma at 20 turns on H200 (1.73 h, ≈ $8.65) | | ≈ $13.45 |
| 1c | ~~Exact cap on a second open model~~ **Done** (§5.4): Qwen3.8-27B on vLLM, default vs cap, big + single (H200, 1.89 h) | | ≈ $9.44 |
| 2 | ~~Second environment~~ **Done** (§5.5): PyFix from HumanEvalFix; gpt-oss on Nebius (≈ $1) and Gemma on H200 (47.6 min, ≈ $4), each at 10 and 20 turns | | ≈ $5 |
| 3 | **Second training seed** for RL-fixed and RL-sampled at 25 steps with the cap (2× H200, ≈1.2 h each) | Turns the fixed-vs-sampled null into a 2-seed null and tests the probe-overwrite trend | $25 |
| 4 | **Binary-reward ablation**, 1 run, 25 steps | Settles §3.7; checks whether removing partial credit changes hacking | $12 |
| 6 | ~~Turn-budget curves, 5–30 turns~~ **Done** (§5.4): gpt-oss on Nebius (≈ $12, credits) and Gemma on H200 (two jobs, 3.4 h, ≈ $17; plus ≈ $1.20 for a crashed first attempt) | | ≈ $30 |
| 7 | ~~Edit-protocol check~~ **Done** (§5.1): Gemma with search/replace patches, default + capped repeat (47 min, ≈ $3.90) | | ≈ $3.90 |
| 5 | ~~Two more capped base repeats on big pages~~ **Done** (§5.1): 57.0 and 59.4 (32 min, ≈ $2.66) | | ≈ $2.66 |
| – | Buffer for reruns and failed jobs | | $5–15 |

Spent so far: ≈ $77 (≈ $48 before Dec 8, then the items below).
- OpenRouter: $5.88, including the stopped runs.
- Nebius, at list prices: ≈ $3.05 for the 10-turn run, ≈ $4.80 for the 20-turn run, ≈ $1 for PyFix.
- HF Jobs:
  - ≈ $8.65 for Gemma at 20 turns;
  - ≈ $3.96 for Gemma on PyFix;
  - ≈ $5.09 for the general-capability check;
  - ≈ $3.52 for the fresh items;
  - ≈ $9.44 for the Qwen cap run;
  - ≈ $2.66 for the two capped base repeats.

- Since Dec 8: ≈ $12 Nebius for the gpt-oss curve, ≈ $18.30 HF for the Gemma curve (including the crashed attempt), ≈ $3.90 HF for the patch check. The White Circle audit cost $0.

#4 is dropped. About $23 is left: #3 (≈ $25) no longer fits with a buffer, so it moves to after the competition.
