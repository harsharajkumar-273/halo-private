# Experiment budget and spend

Moved out of the paper draft on Dec 9; this is project bookkeeping, not paper content.

## Remaining experiments within $100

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
