Tasks: 32 × 3 rounds per arm, max_turns 12, temperature 1.0, 1× H200 serving. Thinking-cap preflight: enforced (33 reasoning tokens under a 32 budget).

| arm | wasted turns | cut in reasoning | cut in answer | empty | unparseable call | reasoning tok/turn (p50/p90/max) | completion tok/episode | tok per useful action | truncated | held-out success | round wall (median) | episodes/GPU-h | useful actions/GPU-h |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| baseline | 29% | 21% | 8% | 0% | 1% | 1569/4096/4096 | 22,939 | 3,054 | 43% | 50% | 539 s | 216 | 1619 |
| low_cap1536 | 9% | 0% | 8% | 1% | 4% | 743/1537/1537 | 11,488 | 1,584 | 11% | 70% | 302 s | 406 | 2944 |

Against baseline (round wall-clock = the rollout phase of one 32-episode GRPO step):

| arm | round time | episodes/GPU-h | held-out successes/GPU-h | tokens per useful action | truncation | held-out success, paired diff [95% CI] |
|---|---|---|---|---|---|---|
| low_cap1536 | -44% | 1.88× | 283 vs 108 | -48% | 11% vs 43% | +20% [+8%, +31%] |

Halo config per arm:

- **baseline**: PixelFix's Halo config as trained: 4096/turn, thinking on, no cap, no effort level
  ```yaml
  rollout_max_tokens: 4096
  ```
- **low_cap1536**: effort_low + cap1536
  ```yaml
  rollout_max_tokens: 4096
  rollout_max_answer_tokens: 2560   # vLLM thinking_token_budget = 1536
  environment_kwargs: {reasoning_effort: low}
  ```
