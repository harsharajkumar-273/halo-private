#!/usr/bin/env bash
# PixelFix environmental GRPO with whitehalo 1.3.0 on one node with 2 Hopper/Blackwell GPUs:
#   GPU 1: Halo's vLLM 0.32 rollout server (weight sync over NCCL, loopback)
#   GPU 0: Halo trainer, launched with `whitehalo launch` as a custom method that registers the
#          "pixelfix" environment and then runs Halo's own environmental GRPO entrypoint, unchanged.
# Both run on the public Halo 1.3.0 images; the trainer installs Playwright + Chromium at startup
# (scripts/train_pixelfix.py, about 2-3 min), so nothing is rebuilt.
#
#   HF_TOKEN=... deploy/whitehalo/train.sh configs/gemma4_fixed_grpo.yaml [max_steps]
#   DRY_RUN=1 deploy/whitehalo/train.sh configs/gemma4_fixed_grpo.yaml   # print the commands only
#
# Our runs stopped at step 25 (the reported adapters); pass 25 to reproduce them exactly.
source "$(dirname "$0")/common.sh"
CONFIG=${1:?usage: train.sh CONFIG [max_steps]}
STEPS=${2:-}
NAME=$(basename "$CONFIG" .yaml)-$(date +%m%d-%H%M%S)
VLLM_NAME=pixelfix-vllm-$$
: "${HF_TOKEN:?set HF_TOKEN (read access to $MODEL)}"

# The training mix (137 MB) is not in git; fetch it from the dataset repo if it is missing.
DATA=data/train_mix_hard/halo_train.jsonl
DATA_REPO=${PIXELFIX_DATA_REPO:-hrajkum/pixelfix-data}
if [ ! -s "$PF/$DATA" ]; then
  run env PIXELFIX_DATA_REPO="$DATA_REPO" python3 "$PF/scripts/fetch_data.py" "$DATA"
fi

# Rollout server: Halo's Gemma 4 recipe flags (see deploy/modal_halo.py VLLM_ARGS), minus a tool-call
# parser, because PixelFix reads the action from the turn text. VLLM_SERVER_DEV_MODE=1 enables the
# endpoints Halo's weight sync calls. NCCL settings match Halo's docker-compose.vllm.yml for loopback.
run docker run -d --rm --name "$VLLM_NAME" --gpus '"device=1"' --ipc=host --network host --shm-size 32g \
  -e HF_TOKEN -e HF_HOME=/hf -v "$SCRATCH/hf:/hf" \
  -v "$PF/deploy/templates:/pf-templates:ro" -w /tmp \
  -e VLLM_SERVER_DEV_MODE=1 -e VLLM_USE_V2_MODEL_RUNNER=1 -e VLLM_ENABLE_CUDA_COMPATIBILITY=0 \
  -e VLLM_ENFORCE_STRICT_TOOL_CALLING=0 -e PYTHONPATH=/opt/vllm_patches:/opt/nccl_compat \
  -e VLLM_NCCL_SO_PATH=/usr/local/lib/python3.12/dist-packages/nvidia/nccl/lib/libnccl.so.2 \
  -e NCCL_DEBUG=WARN -e NCCL_IB_DISABLE=1 -e NCCL_NET=Socket -e NCCL_P2P_LEVEL=NVL -e NCCL_SOCKET_IFNAME=lo \
  --entrypoint vllm "$VLLM_IMAGE" serve "$MODEL" \
  --host 127.0.0.1 --port 8000 --moe-backend triton --reasoning-parser gemma4 \
  --chat-template /pf-templates/gemma4-reasoning-effort.jinja \
  --weight-transfer-config '{"backend": "nccl"}' --return-tokens-as-token-ids \
  --logprobs-mode processed_logprobs --dtype auto --enable-prefix-caching \
  --max-model-len 32768 --gpu-memory-utilization 0.88
[ "$DRY_RUN" = 1 ] || trap 'docker stop "$VLLM_NAME" >/dev/null 2>&1 || true' EXIT
wait_healthy "$VLLM_NAME"
[ "$DRY_RUN" = 1 ] || run "$WHITEHALO" probe-server http://127.0.0.1:8000

EXTRA=(--output_dir="checkpoints/$NAME")
[ -n "$STEPS" ] && EXTRA+=(--max_steps="$STEPS")
WH_DRY=(); [ "$DRY_RUN" = 1 ] && WH_DRY=(--dry-run --skip-preflight --arch hopper)
# Method "pixelfix_grpo/environmental" = scripts/train_pixelfix.py mounted where Halo looks for custom methods.
DRY_RUN=0 run "$WHITEHALO" launch pixelfix_grpo/environmental "$PF/$CONFIG" -n 1 --gpus 0 "${WH_DRY[@]}" \
  --repo image --env-file none --scratch "$SCRATCH" --format text \
  --mount "$PF:/opt/pixelfix:ro" \
  --mount "$PF/scripts/train_pixelfix.py:/workspace/scripts/training/pixelfix_grpo/environmental.py:ro" \
  --env PYTHONPATH=/workspace:/opt/pixelfix --env HF_TOKEN="$HF_TOKEN" --env DIST_NCCL_TIMEOUT_MINUTES=60 \
  --env PIXELFIX_INSTALL_BROWSER=1 \
  --env NCCL_DEBUG=WARN --env NCCL_IB_DISABLE=1 --env NCCL_NET=Socket --env NCCL_P2P_LEVEL=NVL \
  --env NCCL_SOCKET_IFNAME=lo \
  -- "${EXTRA[@]}"
echo "checkpoints: $PF/checkpoints/$NAME"
