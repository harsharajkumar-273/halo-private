# Lovable prompts: design fixes after reviewing the first build (Dec 7)

Send these **one at a time, in order**, after the five prompts in `POLISH_PROMPT.md`. Check the preview after each one.

---

## 1. Add the missing "Did RL hurt anything else?" section

Attach the updated `pixelfix_results.json` and say:

> Replace the data file with the attached `pixelfix_results.json`. It now has a `general_check` section with `"status": "done"`. Add a section titled "Did RL hurt anything else?" between "RL on top of the cap" and "What does the work". Show a table from `general_check.rows`:
> - columns: benchmark, what it measures, base, RL, difference;
> - put the 95% interval under each difference in small grey text;
> - bold a difference only if its interval excludes zero (none do).
>
> Put `general_check.takeaway` above the table as one plain sentence, and `general_check.note` below it as a caption.

## 2. Bar charts: labels where the eye is

> In the Results section's bar charts:
> - Put each value label right at the end of its bar, not at the far right edge.
> - Make bars about twice as thick.
> - Shorten the row labels to two lines at most, for example "Base · default" or "RL fixed · cap". Explain the abbreviations once, in a single line above the charts.
> - Keep the shared order and colours.

## 3. Before and after: no scrolling inside frames

> In "Before and after", the five page frames are tall and scroll inside themselves, so the bug isn't visible at a glance. Change each frame to a fixed-height thumbnail:
> - Show the top 560px of the page at 375px wide, scaled to fit, with no inner scrollbar.
> - Lay them out in one row of five on desktop and as a horizontal swipe row on phones.
> - Clicking a thumbnail opens it full-size in a dialog that can scroll.
> - Mark the broken page with a red outline and the original with a grey one.

## 4. A shorter page to read

> The page is very long. Without removing any content:
> - Make "One task, seven runs" and "Before and after" start collapsed, behind a "Show" button, each with a one-line summary visible.
> - Add a slim table of contents on desktop that stays fixed on the left and highlights the current section. Hide it on phones.
> - Add a "Back to top" link at the end of each section.

## 5. Honest emphasis in the replication table

> In "Beyond this model and this task", bold a difference only where its interval excludes zero. The gpt-oss 20-turn row (−3.9 [−12.5, +4.7]) must not be bold. Use the same muted grey as other non-significant values on the page.
