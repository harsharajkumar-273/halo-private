# Lovable prompt for the PixelFix results site

Paste everything under "Prompt" into Lovable and attach `pixelfix_results.json` from this folder. All numbers on the site must come from that file; nothing is to be invented. Publishing makes the site public, so publish only when you're ready for the results to be seen.

---

## Prompt

Build a single-page research results site for **PixelFix**, a project in the White Circle Halo post-training competition. Load all data from the attached `pixelfix_results.json`; never hard-code or invent numbers. The tone is a careful research writeup, like a good newspaper graphics desk: clear, exact, no hype, no emoji, no marketing slogans.

**What the project found.** Gemma 4 26B-A4B was trained with reinforcement learning to repair CSS layout bugs, with rewards computed in a real browser. RL improved held-out success. But the base model wastes many turns because its reasoning fills the whole reply budget. Simply setting **low reasoning effort with a 1,536-token thinking cap**, with no training, does far better than RL. Once that setting is applied, the trained models show **no detectable improvement** over the untrained one. State it exactly that way: "no detectable improvement", never "no improvement" or "RL learned nothing", and say the evidence is from one training seed and short runs.

**Sections, in order:**

1. **Hero.** Title: "A one-line inference setting beat 25 steps of browser-rewarded RL". One-sentence subtitle explaining the setup. Three key figures in a row, from the JSON:
   - big multi-bug pages, base: 25.8% → 48–64% (default → low effort with thinking cap; range over four evaluation runs, +23 to +38 points). Do not quote 64.1% alone as "the" result;
   - best RL policy at default effort: 29.7%;
   - wasted turns on big pages: 36% → 8%.

2. **Main chart.** A tab control for the three evaluation sets: big multi-bug pages, real-world pages, single-bug pages (`results_by_set`). For each set, two side-by-side horizontal bar charts with one shared model order: held-out success, and wasted turns. Colour by reasoning setting: one colour for default reasoning, one contrasting colour for low effort, the same in both charts. Show the value label at the end of every bar. Models missing from a set show "not evaluated on this set" instead of a bar. Add a "Show as table" toggle.

3. **Confidence intervals.** A compact table of `paired_differences_pts`: each entry is [difference, CI low, CI high] in percentage points. Bold a row's value when its interval excludes zero. Caption: 95% intervals from a bootstrap over page templates, paired by task. Note that they don't include training-seed variability.

4. **Where the turns go.** From `turn_outcomes_big`: a stacked horizontal bar per model showing valid / empty / malformed turn shares. Caption: low effort removes empty replies (reasoning used the whole budget) but leaves about 8% malformed calls, which are whole-file writes cut off mid-file. Also show tokens per solved task: 87k vs 17k.

5. **One task, seven runs.** From `example_task` and `example_runs`, show the bug report, then one row per run: a strip of squares, one per turn, labelled with the tool used (check, render, write, submit). Wasted turns (kind "empty" or "cutoff") get a hatched, muted style. Show "Fixed" or "Not fixed" at the end of each row. Selecting a square shows that turn's `action` and `obs` text below, in a monospace block, as plain text: never render it as HTML.

6. **Before and after.** Render the five HTML strings in `page_snapshots_375px` in sandboxed iframes 375px wide, scaled to fit. Each is a complete page. Captions:
   - broken page;
   - base, default effort (not fixed, never wrote a file);
   - base, low effort (fixed in 6 turns);
   - RL fixed, default effort (fixed in 10 turns);
   - original page.

7. **What this means.** Four short paragraphs:
   - The measured RL advantage does not survive a budget-tuned base model.
   - RL trained at low effort shows no detectable gain yet (10 steps, one seed).
   - No verifier gaming was detected.
   - Recommendation: tune the base model's inference budget before training, and report RL gains against that tuned baseline.

   Then a "Limitations" list:
   - one seed per configuration;
   - 25 and 10 training steps;
   - step-25 policies at low effort evaluated on big pages only;
   - the setting changes both effort and the thinking cap;
   - text observations only;
   - Chromium only.

8. **Footer.** "Built with Halo 1.3.0 by White Circle. Models: Gemma 4 26B-A4B." Leave placeholder links for "Paper", "Code and data" and "Competition submission", which will be filled in later.

**Design.**
- White background, near-black text, one accent colour per reasoning setting.
- Inter or a similar clean sans-serif. Body 16–17px, generous spacing, max content width about 1100px.
- Charts must have readable labels, no dual axes and no 3D, and must work in dark mode and on a 375px phone screen without horizontal scrolling.
- Accessible: keyboard-operable tabs and squares, visible focus, alt text on iframes.
