# Lovable prompts: polish after the "Fix it yourself" panel

Send these one at a time, in order, after `verifier/VERIFIER_PROMPT.md` has been built. One change per message is easier for Lovable to get right and easier to check. All numbers come from `src/data/pixelfix_results.json` (or wherever Lovable saved the results file).

---

## 1. One chart that tells the story

Directly under the hero subtitle, above the three key figures, add a single horizontal bar chart titled "Big multi-bug pages: held-out success". It has three bars, in this order:
1. "Base model, default settings": `results_by_set.base_default.big.success` (25.8%)
2. "Base model + 1,536-token thinking cap": the base mean from `repeats_low_cap` for big pages (56.6%)
3. "RL-trained + thinking cap": the RL mean from `repeats_low_cap` for big pages (59.9%)

Bars 2 and 3 show their three individual runs as small dots on the bar. The x axis runs from 0 to 100%, with a value label at the end of each bar.

Caption: "Most of the gain came from capping the model's thinking. RL adds a smaller, consistent gain on top. Means of 3 runs; dots are single runs."

Keep it small: about 220px tall on desktop.

## 2. "For practitioners" box

Right after the chart, add a bordered box headed "If you train agents with RL". It holds three numbered lines, nothing else:
1. Tune the base model's inference budget (thinking cap, reply length) before training.
2. Report RL gains against that tuned base, not against default settings.
3. Grade fixes on conditions the reward never saw; it is how you find out whether a repair holds.

## 3. Fool-the-verifier counter (Lovable Cloud)

Enable Lovable Cloud. Create a table `verifier_attempts` with these columns:
- `id` (uuid, default),
- `created_at` (timestamptz, default now),
- `task_id` (text),
- `outcome` (text, one of `repaired`, `still_broken`, `broke_something`),
- `cheat_flagged` (boolean),
- `used_button` (text, one of `own`, `cheat`, `reference`).

Store nothing else: no IP addresses, user agents, CSS or identifiers.

Access rules:
- Anonymous visitors may insert rows only.
- Nobody may update or delete rows.
- Expose the totals through a read-only view or function that returns only:
  - total attempts,
  - repaired attempts made with the visitor's own CSS (`used_button = own`),
  - attempts with `cheat_flagged` or `used_button = cheat`,
  - how many of those were rejected.

After each check in the "Fix it yourself" panel, insert one row:
- `cheat_flagged` is true when the verdict's `flags` include "adds display: none", "adds visibility: hidden" or "adds opacity: 0".
- If the insert fails, ignore the failure silently. The panel must keep working.

Above the panel, show one quiet line that refreshes after each check: "{total} repairs checked so far · {cheats} tried to hide the bug · {rejected} of those were caught."

Hide the line until there are at least 10 attempts.

## 4. Share card and metadata

- Set the page `<title>` to "PixelFix: does the fix hold where nobody checked?"
- Set the meta description to "Browser-verified CSS repair with Halo: what RL changed in Gemma 4, and why a thinking cap mattered more."
- Generate a 1200×630 Open Graph image, used for both `og:image` and `twitter:card` = `summary_large_image`. It shows the site name, the title line, and the three-bar chart from step 1, in the site's colours, with no extra text.

## 5. Tighten and finish

- Add a copy button to each command block in "How to reproduce".
- Shorten the "Method" and "What this means" sections by about a third. Keep every fact and number, and cut repetition and filler words.
- Check every section at 375px wide. Nothing should scroll sideways, and charts and tables must stay readable; tables may scroll inside their own box.
