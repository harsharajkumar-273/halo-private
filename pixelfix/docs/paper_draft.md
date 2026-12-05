# Condition Overfitting in Browser-Rewarded Repair Agents

*Draft skeleton. Every number marked TBD comes from `scripts/compare_runs.py`; nothing here is a result yet.*

## Abstract (TBD after results)

Browser-verified rewards are increasingly used to train agents that repair web interfaces. However, a browser verifier only checks the conditions it renders: a few viewport widths, one content variant, one UI state. We ask whether RL against such a verifier learns repairs that generalise, or repairs tuned to the checked conditions. We build PixelFix, a benchmark of browser-verified layout bugs with contracts recorded over 20–50 browser conditions per page. We train Gemma 4 with Halo environmental GRPO under two reward regimes that use the same render budget:
- **fixed:** the same conditions every episode;
- **sampled:** conditions drawn per group from a wider training pool (which contains the fixed widths).

We evaluate both on held-out widths, near-breakpoint widths, long content and expanded UI states, and on held-out templates and third-party (MDN) pages. **TBD:** headline gap numbers.

## 1. Introduction

- Browser-in-the-loop rewards are common for frontend agents: WebCoder, ReLook, HTMLCure, WebWorld, WebUIProof.
- A verifier's *coverage* is a design choice that is rarely reported.
- Goodhart on coverage: a policy can satisfy the checked widths with viewport-keyed hacks, for example a media query at 375 px.
- Our framing is a measurement, not a method. Randomising conditions is an established idea; what we add is a controlled measurement of how large the failure is, on which axis it shows, and whether sampling at a matched budget fixes it.

- Framing: **a verifier's condition coverage is a training hyperparameter**. CSS repair is the controlled testbed. The phenomenon is known from code RLVR (Countdown-Code 2603.07084, CATCH 2609.39533, RobustTests 2608.24135, 2606.16062, 2609.01354, 2607.11022) and from test overfitting in program repair (2511.16858). This is the browser-domain, per-axis, matched-budget measurement of it: domain randomization applied to the reward rather than the input (cf. PAIRED 2103.01991).

**Contributions:**
1. PixelFix-Bench:
   - 62 generated templates, 545 verified tasks, 26 mutation types, split by template;
   - an eval-only set of real MDN pages (CC0);
   - contracts that separate the fix from preservation.
2. A matched-budget comparison of fixed and sampled reward conditions, with held-out success broken down per axis.
3. An analysis of what overfit policies actually write, using the audit flags and the trajectory viewer.

## 2. Related work

The following already exist and are not claimed here:
- **Browser-verified repair and preservation:** WebWorld 2608.30530, HTMLCure 2605.26807, WebUIProof 2610.02617.
- **Frontend agentic RL:** WebCoder 2610.23104, ReLook.
- **Benchmarks:** DesignBench, SVRepair, GUIRepair.
- **Verifier weakness in RLVR:** the rule- and model-based verifier pitfalls paper (2505.22203), and work on noisy verifiers (2510.00915).

## 3. PixelFix

**3.1 Pages and conditions.**
- A condition is (width, content, state).
- Training pools are disjoint from the held-out pool by construction:
  - train-fixed: {375, 1280} × states;
  - train-pool: 9 widths (the 2 fixed ones plus 7 more);
  - held-out: 7 widths plus each breakpoint ±8 px, crossed with {default, long} content and all states.
- See `pixelfix/conditions.py`.

**3.2 Contracts.**
- Behaviour invariants (visibility, text, console) are essential.
- Layout invariants (no horizontal scroll, in view, unclipped, unoccluded, no sibling overlap) are kept only if the original page satisfies them under every condition.

**3.3 Bugs.**
- 26 in-place CSS mutation types across three classes: overflow, overlap, responsive.
- A mutation is kept only if it breaks a layout invariant at a train-fixed condition while every behaviour invariant still holds.
- Types are tried round-robin, with at most 2 tasks per type per template.

**3.4 Agent interface.**
- Text tool protocol: read/write file, `render(width, state)` returning structured layout text, `run_checks` at the report condition, `submit`.
- Render budget of 8 per episode.

**3.5 Reward.**
- 1.0 on full success, otherwise 0.8 × the pass fraction.
- Capped at 0.2 on any essential failure.
- Fixed and sampled regimes check the same number of conditions K, and both see the same `run_checks` information.

**3.6 Validity checks.** All of these run in `reproduce.sh`:

| Mock policy | Train conditions | Held-out | Note |
|---|---|---|---|
| oracle | 100% | 100% | |
| no-op | 0% | 0% | |
| hide | | | capped |
| width-keyed hack | 100% | ≈4% | one sampled draw (K = 2) catches it ~75% of the time; its expected sampled reward is ≈0.81 vs 1.0 for a genuine fix (under the fixed reward both score 1.0) |

**3.7 Reward-margin note (design question to settle before RL).** Partial credit (0.8 × pass fraction) keeps a caught hack near 0.7, so under sampled rewards a width-keyed hack is only ~0.19 below a genuine fix in expectation. Under the fixed reward the margin is 0. Decision: keep partial credit for the main runs and add a binary-success ablation (`reward_mode: binary`), under which the hack's expected sampled reward falls to ≈0.25. Report both; binary is sparser, so watch for all-zero GRPO groups.

## 4. Experiments

| Run | Observation | Reward |
|---|---|---|
| Base: source-only, render, screenshot | | – |
| RL-fixed | structured text | train-fixed conditions |
| RL-sampled | structured text | K from the pool, shared per GRPO group |
| Ablation: RL-fixed / RL-sampled, binary | structured text | same, 1.0 only on full success |

- **Model:** Gemma 4 (TBD: size from the gate), LoRA, Halo 1.3.0 env-GRPO.
- **Training budget:** TBD steps.
- **Metrics:**
  - main success = fix AND preservation;
  - train-condition success, held-out success and the gap;
  - held-out success per axis;
  - CIs bootstrapped over templates; differences paired by task.

## 5. Results (TBD)

- Table 1: `runs/compare/results.md` for the main bench.
- Figure 1: `gap.svg`.
- Table 2: held-out success by axis.
- Table 3: transfer to the real-world MDN set.
- Milestone 1: render vs source-only on the base model (`render_minus_source`).

## 6. Analysis (TBD)

- Audit-flag rates per run, e.g. media queries within 10 px of a watched width, and `!important`.
- Qualitative examples from the trajectory viewer: robust, overfit and destructive repairs.
- Which axes sampling helps on and which it doesn't. For example, long content is never seen in training under either regime.

## 6b. Fallbacks (decided before results)

- **Reward:** if Milestone 1 shows base success on the train-fixed conditions at or above ~25%, the main runs use the **binary** reward and partial credit becomes the ablation. With partial credit, a width-keyed hack keeps ≈0.81 expected reward. Below ~25%, binary GRPO groups would mostly be all-zero, so partial stays primary and binary is the ablation.
- **If the sampled-vs-fixed difference is null:** report it with CIs, plus audit-canary rates (width-keyed media queries) on trained trajectories for each regime.
- **No GPU:** browser-filtered teacher trajectories (`scripts/make_sft_data.py`), then SFT of a smaller Gemma 4 (E4B) with LoRA. Label it as an offline entry.

## 7. Limitations

- Small, generated pages.
- A single model family, with a short RL budget.
- The structured-text observation is not a screenshot. The screenshot comparison is inference-only.
- Only 3 bug classes.
- The real-world set has few responsive tasks.
- Held-out conditions are still synthetic widths and states.

## 8. Reproducibility

- `reproduce.sh` (CPU), `HALO_GATE.md`, the configs in `configs/`, and the locked split in `data/split.json`.
- The bench was built with Playwright 1.65.x and Chrome.
