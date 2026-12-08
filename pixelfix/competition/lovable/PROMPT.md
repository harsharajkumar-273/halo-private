# Lovable prompt for the PixelFix writeup site

Paste everything under "Prompt" into Lovable and attach `pixelfix_results.json` from this folder. Every number on the site must come from that file. The links are already filled in. The model, dataset and code links only work once those repositories are public, which happens at submission. Publishing makes the site public, so publish only when you're ready for the results to be seen. This site is the competition writeup, so it must stay public with no sign-in.

`general_check` in the JSON says `"status": "pending"` until the general-capability run finishes; the file will be updated before you build. If it is still pending when you build, Lovable should leave section 7 out.

---

## Prompt

Build a single-page research writeup for **PixelFix**, an entry in the White Circle Halo Competition (post-training track, Gemma). Load all data from the attached `pixelfix_results.json`, and never hard-code or invent a number.

**Tone.** A careful research writeup, in the style of a good newspaper graphics desk. Short, exact sentences. No hype words ("revolutionary", "game-changing", "unlock"), no emoji and no marketing slogans. Where the data is uncertain, say so plainly.

**The story.**
- Gemma 4 26B-A4B was trained with reinforcement learning, using Halo's environmental GRPO, to repair CSS layout bugs: overflow, overlapping elements and broken responsive layouts.
- A repair counts only if the bug is gone **and** nothing else on the page broke. Both are checked in a real browser, on screen widths, text lengths and UI states the model never saw.
- RL improved held-out success. The trajectories then showed why: at default settings the model wastes many turns, because its reasoning fills the whole reply budget.
- A 1,536-token thinking cap, with no training at all, does more than RL did.
- With the cap applied, the RL model still keeps a smaller, consistent gain of 3 to 5 points on every eval set. The gain is significant on single-bug pages even once run-to-run noise is counted. On the other two sets it is consistent but within noise.
- State all of this exactly, and never say "RL learned nothing".

**Sections, in order:**

1. **Hero.** Title: "Does the fix hold where nobody checked?" Subtitle, one sentence: "Browser-verified CSS repair with Halo, and what RL actually changed in Gemma 4." Three key figures from the JSON:
   - Big multi-bug pages, base model: 25.8% at default settings, against 48–64% with the thinking cap across six runs (`eval_noise`).
   - RL on top of the cap, mean of repeated runs: +3.3, +4.8 and +3.2 points (`repeats_low_cap`).
   - Wasted turns (empty or malformed) on big pages, base model: 36% → 8% (`turn_outcomes_big`: empty + malformed).

2. **Try it.** Embed `https://hrajkum-pixelfix-demo.hf.space` in an iframe at full content width and about 900px tall. Under it, add a button linking to `https://huggingface.co/spaces/hrajkum/pixelfix-demo` that opens in a new tab. Text: "Edit a broken page yourself and the browser verifier grades it on conditions you can't see. Try hiding the element: it gets caught. Or watch the untrained model repair a page live, with and without the thinking cap."

3. **What we did and why.** Two short paragraphs:
   - Why it matters: CSS fixes that look right at one screen width often break at another, and a verifier that checks only a few conditions can be gamed.
   - What PixelFix checks: fix plus preservation, on held-out conditions, in Chromium, against a contract recorded from the original page.

4. **Method.** A compact list:
   - Halo 1.3.0 environmental GRPO.
   - LoRA r64 on the attention layers.
   - 8 rollouts per task, 32 episodes per step.
   - Up to 10 turns, with tools: read file, write file, render the page as structured text at a chosen width, run the visible checks, submit.
   - Two reward regimes at a matched render budget: fixed browser conditions vs sampled ones.
   - Training seed 42; runs stopped at step 25 of 60 because of compute.

5. **Results.** A tab control with the three eval sets from `results_by_set`: big multi-bug pages, real-world pages and single-bug pages.
   - For each set, two side-by-side horizontal bar charts with one shared model order: held-out success, and wasted turns.
   - Colour by reasoning setting, the same in both charts: one colour for default reasoning, one contrasting colour for the thinking cap.
   - Put a value label at the end of every bar.
   - A model missing from a set shows "not evaluated on this set" instead of a bar.
   - Add a "Show as table" toggle.

6. **RL on top of the cap.** From `repeats_low_cap`, one small dot plot per set: every base run and every RL run as dots (big pages have five base runs, the rest three), with the two means marked. Next to each plot, show the difference and its interval. Caption it with the note from the JSON. Say plainly that run-to-run noise is large on big pages, which is why each configuration was run several times. End the section with a short block titled "On freshly generated tasks" from `fresh_items`: base, RL, and the difference with its interval, then the `takeaway` as one plain sentence and the `note` as a caption. Nothing in bold.

7. **Did RL hurt anything else?** From `general_check`: a table with one row per benchmark and columns for base, RL and the difference. The benchmarks are IFEval (instruction following), GSM8K (math), MMLU (knowledge) and PyFix (multi-turn tool use in Python, a task RL never trained on). Both models run with the thinking cap. Caption it with the JSON's `note`, and state the takeaway from the JSON in one sentence. Leave this section out if `general_check.status` is "pending".

8. **What does the work.** A table from `controls_base_model`, base model only:
   - one row per setting, columns for the three sets;
   - each value with its difference against the reference row;
   - a value in bold only where its interval excludes zero.

   End with the takeaway sentence from the JSON. Add one sentence: "Search/replace edits instead of whole-file writes made things worse, so whole-file writes are not the bottleneck."

9. **Where the turns go.** From `turn_outcomes_big`, a stacked horizontal bar per model showing the shares of valid, empty and malformed turns. Caption: "Low effort with the cap removes empty replies (reasoning used the whole budget) but leaves about 8% malformed calls, mostly whole-file writes cut off mid-file." Also show tokens per solved task: 87k vs 17k.

9b. **An independent check for cheating.** From `whitecircle_audit`: a small three-row table (group, episodes, flagged %). Highlight that all 10 known cheats are caught. Put `inspection` below it as plain text, and end with `takeaway`. One sentence of context: "White Circle, the competition's sponsor, judged every action of 1,499 episodes against four plain-language cheating policies." Nothing in bold except the 100%.

10. **Beyond this model and this task.** From `replications`: a compact table with columns model, task, turn limit, default, capped, and difference with its interval. Bold a difference only where its interval excludes zero. For the Qwen rows, also show the graded-anyway numbers (`graded_anyway_*`) as a small second line. Below the table, add `qwen_note` as one plain sentence. Caption it with the JSON's `note`, and end with its `takeaway`. One sentence of context: "PyFix is a second environment with the same tools and turn rules: three buggy Python functions per task, taken from the human-written bugs in HumanEvalFix and graded by hidden unit tests."

11. **One task, seven runs.** From `example_task` and `example_runs`:
   - Show the bug report, then one row per run: a strip of squares, one per turn, labelled with the tool used (check, render, write, submit).
   - Give wasted turns (kind "empty" or "cutoff") a hatched, muted style.
   - Show "Fixed" or "Not fixed" at the end of each row.
   - Selecting a square shows that turn's `action` and `obs` below, in a monospace block, as plain text. Never render it as HTML.

12. **Before and after.** Render the five HTML strings in `page_snapshots_375px` in sandboxed iframes 375px wide, scaled to fit. Each is a complete page. Captions:
    - broken page;
    - base, default reasoning (not fixed, never wrote a file);
    - base, thinking cap (fixed in 6 turns);
    - RL fixed, default reasoning (fixed in 10 turns);
    - original page.

13. **What this means.** Three short paragraphs:
    - Tune the base model's inference budget before RL, and report RL gains against that tuned baseline.
    - On this task, RL's remaining gain over a tuned base is small but consistent.
    - No verifier gaming was detected: none of the 1,190 trained-policy successes used a width-keyed media query, a hiding rule or `!important`.

    Then a "Limitations" list:
    - one training seed per regime;
    - training stopped at step 25 of 60;
    - large run-to-run eval noise on big pages;
    - text observations only;
    - Chromium only;
    - Gemma 4 only for training (the cap was also tested on gpt-oss-120b, without training);
    - elements the agent adds to the page are not checked;
    - the verifier had one hole, found after the main runs: deleting most of the stylesheet could pass on a few pages. It decided 4 of 6,892 successes across all eval runs. It is fixed now, but the reported numbers use the original verifier.

14. **How to reproduce.** A code block with these two commands, and a sentence pointing to the code repository for the full instructions:
    - `PIXELFIX_LOCAL=1 bash pixelfix/deploy/hf_eval_entry.sh --run-name ours --adapter-repo hrajkum/pixelfix-adapters --adapter fixed_ckpt25 --score --reasoning low-cap` (1 GPU, Halo's public vLLM image)
    - `bash pixelfix/deploy/whitehalo/train.sh configs/gemma4_fixed_grpo.yaml 25` (2 GPUs, whitehalo 1.3.0)

15. **Third-party materials.** A table:

    | Material | Version |
    |---|---|
    | google/gemma-4-26B-A4B-it | base model |
    | deepseek-ai/DeepSeek-V4.1-Flash-1017 | generated training page templates |
    | Halo | 1.3.0 |
    | vLLM | 0.32.0 |
    | Playwright / Chromium | 1.65.0 |
    | MDN example pages | CC0, real-world eval set only |
    | openai/gpt-oss-120b | second model for the thinking-cap comparison (via Nebius Token Factory) |
    | HumanEvalFix (bigcode/humanevalpack, Python) | MIT, PyFix second environment |
    | lm-evaluation-harness | general-capability check (IFEval, GSM8K, MMLU) |

16. **Platforms used.** A table:

    | Platform | What we used it for |
    |---|---|
    | Modal | GRPO training on 2× H200 (fixed and sampled runs to step 25) and the main held-out evals on 1× H200 |
    | Hugging Face | Jobs for the control, repeat, PyFix and general-capability evals (1× H200); hosts the model, datasets, code and the demo Space |
    | Token Factory by Nebius | Generated 250 training page templates with DeepSeek-V4.1-Flash (234 kept after browser and similarity filters); served gpt-oss-120b for the second-model comparison |
    | OpenRouter | Early base-model evals, and the live model in the demo Space |
    | Lovable | Hosts this writeup |

17. **Footer.**
    - "Team lead: @harsharajkumar-273".
    - "Built with Halo 1.3.0 by White Circle. Model: Gemma 4 26B-A4B."
    - Links:
      - Model: `https://huggingface.co/hrajkum/pixelfix-adapters`
      - Datasets: `https://huggingface.co/datasets/hrajkum/pixelfix-data`
      - Code: `https://github.com/harsharajkumar-273/halo/tree/pixelfix`
      - Demo: `https://huggingface.co/spaces/hrajkum/pixelfix-demo`

**Design.**
- White background, near-black text, one accent colour per reasoning setting.
- Inter or a similar clean sans-serif. Body text 16–17px, generous spacing, content no wider than about 1,100px.
- Charts: readable labels, no dual axes, no 3D. They must work in dark mode and on a 375px-wide phone without horizontal scrolling.
- Accessible: keyboard-operable tabs and squares, visible focus, alt text on every iframe.
