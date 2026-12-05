#!/usr/bin/env bash
# Held-out PixelFix eval on one Hopper/Blackwell GPU, inside Halo's vLLM 0.32 image: same procedure as
# every number in the submission (merged bf16 weights, training chat template, T=0, 10 turns, 8 renders).
#
#   deploy/whitehalo/eval.sh NAME [hf_eval.py options]
#
# Recommended config (the submission's headline setting):
#   deploy/whitehalo/eval.sh base-low --extra-body '{"reasoning_effort":"low","thinking_token_budget":1536}'
# Trained adapter (local folder holding adapter_model.safetensors, e.g. from train.sh or the released adapter):
#   deploy/whitehalo/eval.sh fixed25-low --adapter-path checkpoints/<run>/checkpoint-25 \
#     --extra-body '{"reasoning_effort":"low","thinking_token_budget":1536}'
# Quick smoke (4 tasks per set): add --limit 4.   Results: runs/whitehalo/eval-NAME/<set>/summary.json
source "$(dirname "$0")/common.sh"
NAME=${1:?usage: eval.sh NAME [options]}; shift
: "${HF_TOKEN:?set HF_TOKEN (read access to $MODEL)}"
run docker run --rm --gpus '"device=0"' --ipc=host --network host --shm-size 32g \
  -e HF_TOKEN -e HF_HOME=/hf -e PIXELFIX_LOCAL=1 -e PIXELFIX_OUT=/opt/pixelfix/runs/whitehalo -v "$SCRATCH/hf:/hf" -v "$PF:/opt/pixelfix" -w /tmp \
  --entrypoint bash "$VLLM_IMAGE" /opt/pixelfix/deploy/hf_eval_entry.sh --run-name "$NAME" "$@"
