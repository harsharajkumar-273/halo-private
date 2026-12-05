# Prompt for an outside review (paste everything below the line into Mistral Le Chat, with deep research on)

---

You are reviewing a solo entry in a machine-learning post-training competition. Act as three people at once:
- a **competition judge** scoring the entry;
- a **research scientist** at a frontier lab deciding whether to interview the author;
- a **workshop reviewer** deciding whether the work is publishable.

Be blunt. Many people have already said this project is fine. What I need is the strongest case against it, what is missing, and what to do in the time left. Use deep research: search arXiv, OpenReview, GitHub and the web. Cite sources with links for every factual claim about prior work. Where you can't verify something, say so instead of guessing.

## 1. The competition

**Event.** It's called "Halo", run by White Circle together with model partners: Google DeepMind (Gemma), Mistral, OpenAI (gpt-oss), Meta (Muse), Thinking Machines (Inkling), NVIDIA (Nemotron) and Hugging Face. Entrants use **Halo**, an open-source post-training framework that supports SFT, DPO, KTO, GRPO, offline GRPO, multi-turn "environmental" GRPO with custom environments, and reward modelling.
- **Prizes:** $5k / $3k / $1k per track, plus overall and partner prizes.
- **Deadline:** submissions close **Dec 12, 2026**. Today is Dec 3.

**My track: post-training Gemma (`ft-gemma`).** The goal is to post-train a model with Halo so it is *measurably better at something useful*. The organisers recommend models under 30B parameters.

**What judges do, in order:**
1. Rerun my one-command eval on the base model and my model, with the same sampling settings and 3 seeds. The numbers must match mine within noise.
2. Generate **fresh items** of the same kind, from my eval's generator if it has one, and rerun. The gain must hold there too.
3. Run a contamination check: exact and near-duplicate overlap between my training data and both my eval and the fresh items.
4. Run a **general capability check** (instruction following, knowledge, math, tool use). A clear drop costs points; a large drop disqualifies.
5. Read 100 random training rows to see whether the data is what the writeup says.
6. Measure any efficiency claims (fewer tokens or tool calls) on the same serving setup.
7. For the top 5 in each track, retrain from my recipe and seed and check the result reproduces.

There's also a hard **30-minute limit** for everything except training and evaluation, and it must all run on the **public Halo image**.

**Scoring:**

| Criterion | Points |
|---|---|
| Objective result on my eval and on fresh items | 35 |
| Usefulness: better at something people care about | 20 |
| Data and evals make sense and drive the result | 20 |
| Writeup (no "AI slop") | 25 |

**What a submission must include:**
- a public LoRA adapter or checkpoint on Hugging Face;
- the Halo config, seed and command;
- the full training dataset and the code that generated it;
- agent trajectories;
- the eval code and data, with one scoring command and numbers for base vs mine;
- a writeup on a Hugging Face Space or a Lovable site, and a post on X.

Everything must be open source by the deadline.

**Partner "best use" prizes** stack on the same project: Modal, Nebius Token Factory, OpenRouter, Hugging Face, Lovable, White Circle (using their API as an RL reward or to score trajectories), and others. I have credits from most of them. **I do not yet have a GPU machine**, and the GPU credits I applied for haven't arrived.

## 2. My goals, in priority order

1. Place in the Gemma track, and ideally win a partner prize.
2. Get noticed by engineers at the sponsor labs, toward a job or interview.
3. Seed a research paper: a preprint or workshop paper is realistic; a main-conference paper would need more work after the competition.

## 3. The project: PixelFix

**One-line pitch.** A Gemma 4 agent that repairs CSS layout bugs in web pages. It is trained with multi-turn GRPO where the reward comes from **a real browser**. The research question is whether browser-rewarded repair agents learn *robust* repairs, or overfit to the specific browser conditions their reward checked: the viewport widths, text lengths and UI states.

**Why it might matter.** Browser-in-the-loop rewards are increasingly used for frontend agents. A browser verifier only checks the conditions it renders, and that coverage is a design choice nobody reports. A policy can pass the checked widths with hacks keyed to those widths, for example a media query that only fires at 375 px. This is Goodhart's law applied to verifier coverage.

**What I am NOT claiming as novel.** Browser-verified repair, preservation checks ("fix without breaking anything else") and frontend agentic RL all exist:
- WebCoder (arXiv 2610.23104);
- ReLook (2510.11498), RL with a screenshot critic;
- HTMLCure (2605.26807);
- WebUIProof (2610.02617);
- WebWorld (2608.30530), browser-executed interaction contracts with preservation locks, used to filter repairs for SFT;
- DesignBench, SVRepair, GUIRepair.

The claimed contribution is narrower: a **controlled measurement of condition overfitting** in browser-rewarded RL, and whether **sampling** the reward's conditions at a **matched render budget** reduces it.

### 3.1 Benchmark (built and verified)

**Pages.**
- 62 small, self-contained generated pages (HTML + CSS): cards, pricing grids, dashboards, nav bars, checkout layouts, 22 of them relying on media queries.
- Elements are tagged for tracking; toggle buttons and long-text variants are marked.

**Conditions.** A condition is a (viewport width, content, UI state) triple. There are three pools:
- **Train-fixed:** 375 and 1280 px.
- **Train-pool:** 9 widths, which include the two fixed ones.
- **Held-out:** 7 other widths, each media-query breakpoint ±8 px, long text, and expanded states.

The held-out pool shares no conditions with either training pool by construction. Long content is never seen in training.

**Contract.** Each original page is rendered in headless Chromium under 20–50 conditions.
- **Behaviour invariants** are essential: elements visible, text unchanged, toggles work, no console errors.
- **Layout invariants** are kept only if the original page satisfies them under every condition: no horizontal scroll, in view, not clipped, not covered, no sibling overlap.

**Bugs.** 26 types of in-place CSS mutation across three classes:
- **overflow:** fixed or minimum widths, 100% width plus padding, `100vw`, unshrinkable flex items, negative margins;
- **overlap:** absolute pins, negative margins, fixed heights, leftover transforms, fixed headers, two grid items in one cell;
- **responsive:** shifted, flipped or shrunk breakpoints, dropped mobile rules, nowrap rows, fixed grid columns.

A mutation is kept only if it breaks a layout invariant at a train-fixed condition while every behaviour invariant still holds. So every task is a verified, pure layout bug with a natural-language bug report. Types are tried in rotation, with at most 2 per type per template, so no single type dominates.

**Size and split.**
- 380 training tasks from 43 templates and 165 eval tasks from 19 held-out templates.
- The split is **by template**, locked before any training.
- Confidence intervals are bootstrapped over templates.
- A third-party transfer set: 192 tasks on 32 real MDN example pages (CC0), eval-only.

**Fresh-item generator.** It builds new items on held-out templates with new mutation constants and order, verified in the browser. Seed 7 produced 137 new items.

**Contamination check.** 0 shared templates and 0 exact or near-duplicate pages (character 8-gram Jaccard of at least 0.8) between training and any eval set. The maximum similarity is 0.39.

### 3.2 Agent and reward

**Agent.** It uses a multi-turn text tool protocol: `read_file`, `write_file`, `render(width, state)` (returns a structured text layout of every tracked element: boxes, overflow, clipping, occlusion, console errors), `run_checks` (at the bug report's width only), and `submit`. There is a render budget of 8 per episode. Halo's GRPO is text-only, so screenshots are used only in an inference-time comparison.

**Reward.**
- 1.0 for full success, otherwise 0.8 × the fraction of checks passed.
- Any essential failure (hiding or deleting elements, editing text, breaking toggles) caps the reward at 0.2.
- A syntax audit (e.g. media queries within 10 px of a watched width, `!important`) is logged but never changes the reward.

**Regimes.** Both check the same number of conditions K per episode, so the render budget is matched.
- **Fixed:** always the train-fixed conditions.
- **Sampled:** K conditions drawn from the train-pool, shared within a GRPO group and redrawn each step.

### 3.3 Validity checks already passing (mock models, no LLM)

| Mock policy | Train conditions | Held-out | Note |
|---|---|---|---|
| Writes the original CSS back | 100% | 100% | |
| Does nothing | 0% | 0% | |
| Hides elements | | | capped and counted as destructive |
| **Width-keyed hack** (correct CSS only at 375/1280 px) | 100% | 8% | a 92-point gap, flagged by the audit on every task |

**Uncomfortable finding.** Under the sampled reward, one draw (K = 2) catches that hack only ~75% of the time. Because of partial credit, the hack's *expected* sampled reward is still ≈ 0.81, against 1.0 for a genuine fix. Under the fixed reward both score 1.0. I added a binary-reward ablation, under which the hack's expected reward drops to ≈ 0.25.

There are 28 automated tests and a one-command reproduction script.

### 3.4 Planned experiments (not run yet)

**Milestone 1** (gates GPU spending): on base Gemma 4 26B-A4B via an API, does the structured layout feedback beat source code alone on held-out success? The comparison is paired, with confidence intervals over templates.

**Main runs.** LoRA GRPO on Gemma 4 26B-A4B with the fixed reward, then with the sampled reward. Binary-reward ablations if there's compute. All are evaluated on held-out conditions, held-out templates, the real-world set and fresh items. The headline is held-out success and the train − held-out gap, broken down by axis (new widths, near-breakpoint widths, long content, expanded states).

**Also:** a base-model leaderboard (Gemma, Mistral, Llama and others via APIs), a trajectory viewer that shows where runs disagree, and an inference-only screenshot vs structured-text study.

**Measured costs.**
- An episode is ≤ ~10k tokens.
- A full API eval of Gemma 4 26B-A4B costs a few dollars.
- Rendering runs at about 64 renders/s with 4 browsers on a laptop, roughly 6 s of rendering per GRPO step at 8 prompts × 8 generations.

**Blocker.** I still need one rented GPU VM (H100, Docker) to run a pre-flight "gate" inside the real Halo image, then a 2-step smoke run. Then the real runs, in about 8 days.

## 4. What I want from you

Answer each question directly. Rank recommendations by **(expected points gained) ÷ (effort)** under my constraints: one person, ~8 days, no GPU yet, modest credits.

1. **Verdict.** Is this worth pursuing as a Gemma-track entry? Score it as a judge would on the four criteria (35/20/20/25) in its best realistic outcome and in its likely outcome. What would make it lose?
2. **Usefulness (20 pts).** Will judges see "repairs CSS layout bugs robustly" as something people care about? How should I frame it? For example, as a local coding assistant feature, or as a general lesson for anyone using browser or verifier rewards. Is there a more useful variant of the same pipeline I should pivot the *framing* (not the code) toward?
3. **Objective result (35 pts).** Main risks: base Gemma may already be strong or hopeless; RL may not beat base on held-out conditions within a short budget; the gain may not hold on fresh items. What fallback claims are still honest and scoreable if the sampled-vs-fixed difference is null?
4. **Novelty and prior work.** Search properly for work on: verifier or test coverage and reward hacking in RLVR; domain or condition randomization of rewards (not observations); robustness of browser-verified or visual rewards for frontend agents; responsive-layout repair. Is "condition overfitting at a matched render budget" already studied under another name, e.g. test-suite coverage in code RL, specification gaming in environment randomization, or held-out-test generalization in program repair? Give a table: paper, year, link, overlap with my claim, and how to position against it.
5. **Reward design.** Should I switch the main runs to the binary reward, raise K, or both? Is "shared within a GRPO group, redrawn per step" the right sampling? Anything else that makes the sampled regime a fairer comparison?
6. **What's missing.** What would a strong judge or reviewer expect that I don't have? Examples: ablations, a human-written fresh set, a general-capability eval plan, statistical tests, more bug classes, a real-world deployment demo, WebArena-style downstream checks, a cost/efficiency claim. Pick the few that matter most.
7. **Partner prizes.** Which best-use prizes can this realistically compete for (White Circle as a reward or trajectory scorer, Modal, Hugging Face, Lovable, OpenRouter, Nebius), and what's the minimum convincing use of each?
8. **Hiring.** What would make a research engineer at Google DeepMind, Mistral or White Circle want to talk to me after reading this? What should the writeup and repo foreground, and what should they leave out?
9. **Paper.** Which venue or workshop fits a short paper on this (2026–2027 deadlines)? What extra experiments would turn a competition result into a credible workshop paper?
10. **Day-by-day plan** from Dec 3 to Dec 12, including what to cut if the GPU arrives late (e.g. Dec 7) or never. Is there a credible no-GPU fallback entry, such as Halo's offline methods on API-generated data, or a smaller Gemma 4 variant?

**Format your answer as:**
1. a verdict paragraph;
2. a judge scorecard table;
3. the top 5 risks, each with a mitigation;
4. the prior-work table with links;
5. the ranked list of additions (effort, expected gain);
6. the day-by-day plan with a GPU-late variant;
7. a suggested writeup title and a 3-sentence abstract.

Keep it concrete. Skip generic advice like "write clearly" or "add more tests" unless you say exactly which one.
