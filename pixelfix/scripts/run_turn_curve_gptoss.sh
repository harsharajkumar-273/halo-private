#!/bin/bash
# turn-budget curve: gpt-oss-120b on Nebius, default vs low effort, big pages. Key comes from the environment.
cd /Users/harsharajkumar/Downloads/halo/pixelfix
export EVAL_BASE_URL=https://api.tokenfactory.nebius.com/v1 EVAL_MODEL=openai/gpt-oss-120b
for T in 5 15 30; do
  for ARM in default low; do
    if [ $ARM = low ]; then EB='{"reasoning_effort":"low"}'; else EB='{}'; fi
    EVAL_EXTRA_BODY="$EB" .venv/bin/python scripts/eval_checkpoint.py --tasks data/big_bench/eval.jsonl \
      --out runs/xmodel/gptoss_nebius_${ARM}_t${T}/big --workers 12 --modes render --max-turns $T --max-renders 8 \
      --max-tokens 4096 --temperature 0 --resume > runs/xmodel/gptoss_nebius_${ARM}_t${T}.big.log 2>&1 &
  done
  wait
  echo "t$T done $(date)"
done
