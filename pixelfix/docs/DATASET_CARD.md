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
pretty_name: PixelFix-Bench
---

# PixelFix-Bench

*Draft card for a later Hugging Face release. Nothing has been published.*

PixelFix-Bench is a benchmark of browser-verified web-layout bugs for repair agents. It is built to measure **condition overfitting**: a repair that passes at the browser conditions a reward checked but fails at others.

## Contents

| File | Rows | Use |
|---|---|---|
| `bench/train.jsonl` | 380 tasks, 43 templates | RL training |
| `bench/eval.jsonl` | 165 tasks, 19 templates | held-out templates |
| `bench/halo_train.jsonl` | 380 | Halo env-GRPO dataset rows, `{"prompt", "answer"}` |
| `bench/halo_smoke.jsonl` | 16 | 2-step smoke test |
| `gen_bench/train.jsonl` | `<…>` tasks, `<…>` LLM-generated pages | RL training (training-only) |
| `train_mix/halo_train.jsonl` | `<…>` | the RL dataset: hand-designed + generated |
| `realworld/bench/eval.jsonl` | see `realworld/bench/summary.json` | MDN pages (CC0), **eval only** |

Each task row contains:
- `task_id`, `template_id`, `bug_class`, `mutation`;
- the bug `report` and `report_condition`;
- the failing invariants (`targets`);
- the mutated and original `files` (`index.html`, `styles.css`);
- `toggles` and `long_text` variants;
- condition keys for the `fixed` / `pool` / `eval` pools;
- the `contract` (behaviour and layout invariants recorded from the original page).

## How tasks were made

1. **Generated templates.** Small, self-contained components with `data-pf-*` tracking attributes.
2. **Contract.** The original page is rendered in headless Chromium under every condition (width × content × UI state). Layout invariants are kept only if the original satisfies them everywhere.
3. **Mutations.** In-place CSS mutations across 26 types and three classes: overflow, overlap, responsive.
4. **Verification.** A mutation is kept only if it breaks a layout invariant at a train-fixed condition and preserves every behaviour invariant.
5. **Split.** Train and eval are split **by template** before mutation; the split is locked in `split.json`.

## Who wrote the pages

- **Hand-designed pages** (`templates/`, 62): written as code (`scripts/seeds/`) with an AI coding assistant (Claude), then checked in the browser.
- **Generated pages** (`gen_templates/`, training only): written by `deepseek-ai/DeepSeek-V4.1-Flash-1017` via Nebius Token Factory (temperature 0.9, seed 2) with `scripts/gen_templates.py`. Each page's `meta.json` records the model, prompts, seed and filter results, and `_log.jsonl` lists every rejected attempt with its reason. 234 of 250 attempts were kept; all 16 rejects were unparseable replies. The highest similarity of a kept page to any eval template is 0.339 (`max_eval_sim` in `meta.json`).
- **Real-world pages** (`realworld/templates/`): MDN examples (CC0), converted automatically.

## Grading

Grading needs a browser. Use `pixelfix.workspace.grade`, or the remote render server.

- **Success:** every invariant passes under every graded condition (fix and preservation).
- **Partial reward:** 0.8 × the pass fraction.
- **Destructive edits:** hiding or deleting elements, editing text, breaking toggles or console errors cap the reward at 0.2.

Report held-out success per axis (width, breakpoint, long content, expanded state), with confidence intervals bootstrapped over templates.

## Limitations

- The pages are small and mostly generated.
- Single-bug tasks are easy for strong current models (base Gemma 4 26B-A4B fixes ~90% with browser evidence); the multi-bug and big-page tasks carry most of the difficulty.
- Conditions are synthetic.
- Responsive bugs are under-represented in the real-world set.
- Only elements tracked in the original page are checked; elements an agent adds are not.
- Layout measurements were made with Chromium (Playwright 1.65). Other engines may differ by a pixel.

## License

- **Generated templates and tasks:** CC0-1.0 (proposed; your call before release).
- **Real-world set:** derived from MDN `css-examples` and `learning-area` (CC0-1.0). Provenance for each file is in `realworld/MANIFEST.json`.
