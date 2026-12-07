---
license: cc0-1.0
task_categories:
  - text-generation
tags:
  - web
  - css
  - layout
  - code-repair
  - reinforcement-learning
  - agents
  - halo
  - white-circle-halo-competition
pretty_name: PixelFix
---

# PixelFix: browser-verified CSS layout repair

This dataset holds the training and evaluation data for **PixelFix**, made for the **White Circle Halo Competition** (post-training track, `ft-gemma`).

It was used to train Gemma 4 26B-A4B with **Halo 1.3.0 environmental GRPO**. The adapters are in [hrajkum/pixelfix-adapters](https://huggingface.co/hrajkum/pixelfix-adapters).

Each task is a small web page (`index.html` + `styles.css`) with injected CSS layout bugs and a bug report. A repair counts only if the bug is gone on held-out screen widths, text lengths and UI states **and** nothing else on the page broke. Both are checked in Chromium against a contract recorded from the original page.

## Files

Paths mirror the code repository. `pixelfix/scripts/fetch_data.py` downloads them by path.

| File | Rows | Use |
|---|---|---|
| `data/train_mix_hard/halo_train.jsonl` | 2,446 | **The training set** for the submitted adapter: 1,223 tasks from 285 templates, written twice (2 epochs). |
| `data/train_mix_hard/train.jsonl` | 1,223 | The same tasks in full task format. |
| `data/big_bench/eval.jsonl` | 128 | Eval: big multi-bug pages (3–4 bugs), 16 eval-only templates. **Headline set.** |
| `data/realworld/hard_bench/eval.jsonl` | 203 | Eval: real-world MDN pages (2–3 bugs), 27 templates. **Eval only.** |
| `data/bench/eval.jsonl` | 165 | Eval: single-bug pages, 19 eval-only templates. |
| `data/fresh/seed7/eval.jsonl` | 290 | Fresh items regenerated with `scripts/fresh_items.py --seed 7`. |
| `data/bench/train.jsonl`, `data/big_bench/train.jsonl` | 380, 320 | Source task pools that the training mix draws from. |
| `data/templates/`, `data/big_templates/`, `data/gen_templates/` | | Page templates: hand-designed, combined big pages, and LLM-generated. |

**Training-mix composition** (`train.jsonl`, by template source):

| Source | Tasks | Templates |
|---|---|---|
| hand-designed | 426 | 43 |
| big combined pages | 320 | 40 |
| generated | 477 | 202 |

By bug class:

| Class | Tasks |
|---|---|
| responsive | 259 |
| overlap | 155 |
| overflow | 145 |
| 2-bug | 172 |
| 3-bug | 332 |
| 4-bug | 160 |

`halo_train.jsonl` rows are `{"prompt", "answer", "pf_draw"}`. `pf_draw` seeds the per-episode condition draw for the sampled-reward regime, so the Halo config must list it in `context_fields`.

Each task row contains:
- `task_id`, `template_id`, `bug_class`, `mutation`;
- the bug `report` and `report_condition`;
- the failing invariants;
- the mutated and original files;
- toggle and long-text variants;
- the `fixed` / `pool` / `eval` condition sets;
- the `contract` recorded from the original page.

The `results/` folder holds eval records (transcripts, final files, audit flags) for every reported run.

## How it was made

1. **Templates.** There are three sources:
   - **Hand-designed** pages: written as code with an AI coding assistant (Claude Code), then checked in the browser.
   - **Generated** pages: written by `deepseek-ai/DeepSeek-V4.1-Flash-1017` via **Nebius Token Factory** (`scripts/gen_templates.py`, temperature 0.9, seed 2). 234 of 250 attempts were kept; the 16 rejects were unparseable replies. Every attempt is logged in `gen_templates/_log.jsonl`. The highest similarity of a kept page to any eval template is 0.339.
   - **Real-world** pages: MDN `css-examples` and `learning-area` (CC0), converted automatically. **Eval only.**
2. **Contract.** Each original page is rendered in headless Chromium (Playwright 1.65) under every condition (width × content × UI state). Layout invariants are kept only if the original satisfies them everywhere.
3. **Mutations.** 26 in-place CSS mutation types in three classes: overflow, overlap and responsive. A mutation is kept only if it breaks a layout invariant at a train condition and keeps every behaviour invariant.
4. **Split.** Train and eval are split **by template** before mutation (`data/split.json`).
5. **Contamination check.** The training mix has 0 exact and 0 near-duplicate matches with the eval sets; the maximum similarity is 0.38.

Code: `pixelfix/scripts/make_train_mix.py`, with `gen_templates.py`, `build_bench.py`, `build_big_pages.py` and `seed_templates.py`, in the `pixelfix` branch of the competition fork of `whitecircle/halo`.

## Grading

- **Success:** every invariant passes under every graded condition (fix and preservation).
- **Training reward:** 1.0 for success; otherwise partial credit of 0.8 × the fraction of invariants that pass.
- **Destructive edits cap the reward at 0.2:** hiding or deleting elements, editing text, breaking toggles, or console errors.

## Limitations

- Pages are small, and most are generated. Held-out conditions are synthetic.
- Single-bug tasks are easy for current models; the multi-bug and big-page sets carry the difficulty.
- Responsive bugs are under-represented in the real-world set.
- Only elements tracked in the original page are checked.
- Layout is measured in Chromium; other engines may differ by a pixel.

## License

CC0-1.0. The real-world pages derive from MDN examples (CC0-1.0), and their provenance is in `data/realworld/MANIFEST.json`.
