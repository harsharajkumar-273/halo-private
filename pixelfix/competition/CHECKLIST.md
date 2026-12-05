# PixelFix submission checklist (ft-gemma)

This checklist is based on the post-training track page and the "How to submit" page, both pasted by the user on Dec 5, 2026.

**Deadline:** Dec 13, 11:59 PM PT (Dec 14, 07:59 UTC). Judging Dec 14–20; winners Dec 21.

Status key: ✅ done · 🟡 partly done · ❌ missing · 🔒 needs the user's go-ahead (publishing, spending, accounts)

## What a submission includes

| Requirement | Status | Where / what's left |
|---|---|---|
| `competition/submission.yaml` + `competition/SUBMISSION.md` **in the public fork** | 🟡 | The drafts are in `pixelfix/competition/`. There is no fork yet: the user needs to run Halo's setup script (a private repo from the `competition` branch), then we copy PixelFix in. The yaml field names still need the "How to submit" page. |
| Checkpoint or adapter, public | 🟡🔒 | `hrajkum/pixelfix-adapters/fixed_ckpt25` exists but is private. It needs a model card, then a switch to public. |
| Training recipe: config, seed, command, modifications | ✅ | `configs/gemma4_fixed_grpo.yaml`, seed 42, `deploy/whitehalo/train.sh`. Halo is unmodified. |
| Full training dataset + the code that generated it, including which models | 🟡🔒 | The data is on `hrajkum/pixelfix-data` (private). The generators are `scripts/gen_templates.py` (DeepSeek-V4.1-Flash via Nebius; every attempt is logged in `data/gen_templates/_log.jsonl`), `build_bench.py`, `build_big_pages.py` and `make_train_mix.py`. It needs a dataset card, then a switch to public. |
| Agent trajectories | 🟡🔒 | Eval episodes for every run are on the dataset repo (`results/`). Training rollouts (completions) need to be checked for completeness and then uploaded. |
| Eval: code, data, **one command that scores a model**, base and our numbers | 🟡 | `scripts/score.py` is the one command, but its sampling settings (T=1.0, single-bug set only) **differ from the numbers we report** (T=0, all three sets). Judges check that a rerun matches what we report, so the command and the reported numbers must use the same protocol (see Gaps). |
| Writeup on an HF Space or Lovable, no sign-in, with "Platforms used" and team lead | 🟡🔒 | The Lovable prompt and data are ready (`competition/lovable/`), and there is a local demo (`demo/`). The user builds and publishes it. |
| Post on X linking to the writeup | ❌🔒 | The user posts it. |

## What the judges do, and whether we pass

| Step | Status | Notes |
|---|---|---|
| 1. Rerun our eval, base and ours, 3 seeds, must match within noise | 🟡 | We have 3 repeats each at low effort with the cap. Base: 55.5 / 66.8 / 95.2. Ours: 59.9 / 71.6 / 98.4. Run-to-run spread on big pages is up to 12 points, so report means ± spread. `score.py` must run exactly this protocol. |
| 2. Fresh items | ✅ | `scripts/fresh_items.py --seed N`. Seed 7 is committed (290 tasks). Our adapter has **not been evaluated on fresh items yet**: worth one run so we know before the judges do. |
| 3. Contamination | ✅ | `runs/contamination_trained_mix.md`: 0 exact, 0 near-duplicates, max similarity 0.38. |
| 4. General check (instruction following, knowledge, math, tool use) | ❌ | Not measured. A large drop disqualifies. The adapter is LoRA r64 on attention only, trained for 25 steps, so the drop should be small, but we need numbers. |
| 5. Data review (100 random training rows) | 🟡 | The rows are machine-generated tasks with bug reports. Check that the dataset card describes them exactly, including the 2× epoch duplication and `pf_draw`. |
| 6. Efficiency claims measured | ✅ | Tokens per solve (87k → 17k) and wasted-turn shares come from the eval records and are measured the same way for both models. |
| 7. Retrain (top 5) | 🟡 | `deploy/whitehalo/train.sh` has passed dry runs only, not a real GPU run. |

## Running rules

| Rule | Status |
|---|---|
| Works on the **public** Halo image, with no rebuilt image | ✅ Since Dec 5, both eval and training install the browser at startup, with no derived image (`Dockerfile.trainer` removed). |
| Setup ≤ 30 min, excluding training and eval | 🟡 Expected ~5–10 min (browser install 2–3 min, image pull). Not timed on a real host. |
| Downloads only during the rerun | ✅ Uploads happen only in the Modal/HF-Jobs paths, not in the whitehalo recipe. |

## Submission mechanics ("How to submit")

| Rule | Status | What to do |
|---|---|---|
| Setup script: public fork + private repo + GitHub App on both | ❌🔒 | The user runs `bash setup.sh` (it asks before creating anything). It creates GitHub repos, so only the user does it. |
| Work pushed to the private repo as you go (logged every 30 min; settles who had a method first) | ❌ | Nothing is pushed there yet. Push PixelFix on its own branch from `competition` as soon as the repo exists. |
| One branch per unrelated track, each with its own `competition/submission.yaml` | ❌ | `pixelfix` branch (ft-gemma) and `rollout-opt` branch (opt-gemma). |
| No file over 10 MB; changed files under 100 MB in total, history included; no datasets or checkpoints committed | ❌ | PixelFix tracks **186 MB**, with 7 jsonl files of 11–28 MB (big_bench, realworld, fresh/seed7, big_bench_single). Copy a slim tree into the fork, with **no old history**. The eval and training sets are fetched from the public HF dataset by a script (downloads are allowed during the rerun). |
| No symlinks, submodules or nested `.git` | ✅ | None found. |
| `submission.yaml` fields: track, what you worked on, result, reproduce command, `base_commit`, `writeup`, `finetune.post`, `trajectories`, `builds_on`, `partner_tracks`, `partner`, `final_review: true` | 🟡 | Content drafted in `competition/submission.yaml`. Move it into the template the setup script creates (exact key names). |
| Writeup sections: what/why, method, results, reproduce, third-party materials with versions, `Team lead: @handle`, Platforms used table | 🟡 | `SUBMISSION.md` has most of it. Still missing: the Platforms used table with amounts, the team lead line, and a third-party versions list. |
| Model and dataset cards say they are for the White Circle Halo competition and trained with Halo | ❌ | Write the cards. |
| Trajectories: agent sessions, **secrets removed**, archive on HF or <10 MB in repo | ❌ | The sessions are in `~/.claude/projects/-Users-harsharajkumar-Downloads-halo*/` (three folders). **They contain the OpenRouter and Nebius keys, promo codes and the user's email in plain text.** Redact and scan them (trufflehog plus our own patterns), and never include `memory/`. Better still, the user **rotates those keys** before release. |
| Private repo collaborators = the team (solo) | ✅ | Solo. |
| No secrets in the repo, including history | 🟡 | The fork starts with fresh history; scan the tree before the first push. |

## Gaps, in priority order

0. **User: run the setup script and install the GitHub App.** Every push to the private repo after that counts for priority.
1. ✅ (Dec 5, d186477) **Make `score.py` the reported protocol.** It should run all three sets at the reported settings for 3 runs and print means ± spread, with an option for the low-effort, capped setting. Then quote exactly what it prints. No GPU needed to write it.
2. **Fork + "How to submit" format.** The user runs the setup script, and we move the code into the fork.
3. **General check.** A small lm-eval-harness set (IFEval, MMLU subset, GSM8K, a tool-use set) on base vs ours. GPU spend 🔒.
4. **Fresh-item eval of base vs ours.** One HF Jobs run (~$10). GPU spend 🔒.
5. **Real GPU run of the whitehalo recipe.** Needs NVIDIA credits 🔒.
6. **Model card and dataset cards.** Then the switch to public at submission 🔒.
7. **Lovable writeup + X post.** User 🔒.

## Score weights (for prioritising)

| Criterion | Points |
|---|---|
| Objective result | 35 |
| Writeup | 25 |
| Usefulness | 20 |
| Data and evals | 20 |

The writeup is a quarter of the score, and the page warns against "AI slop". It should be short, exact and ours: the budget finding, the controls, and what a practitioner should do.
