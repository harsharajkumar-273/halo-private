# Shared settings for the whitehalo recipe. Sourced by train.sh and eval.sh; not run on its own.
set -euo pipefail
PF=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)            # the pixelfix checkout
VLLM_IMAGE=public.ecr.aws/whitecircle/halo:vllm-0.32.0-1.3.0
MODEL=google/gemma-4-26B-A4B-it
SCRATCH=${HALO_SCRATCH:-$HOME/halo-scratch}                      # HF cache + temp; needs ~200 GB
WHITEHALO=${WHITEHALO:-whitehalo}
DRY_RUN=${DRY_RUN:-0}                                            # 1 = print every command, run nothing
mkdir -p "$SCRATCH/hf" "$PF/checkpoints" "$PF/runs"

run() {  # print, then run unless DRY_RUN=1
  printf '+'; printf ' %q' "$@"; echo
  [ "$DRY_RUN" = 1 ] || "$@"
}

wait_healthy() {  # $1 = container name; vLLM on 127.0.0.1:8000 (host network)
  [ "$DRY_RUN" = 1 ] && { echo "+ (wait for http://127.0.0.1:8000/health)"; return; }
  for _ in $(seq 240); do                                      # up to 40 min: first weight download
    curl -sf http://127.0.0.1:8000/health >/dev/null && { echo "vLLM ready"; return; }
    docker inspect -f '{{.State.Running}}' "$1" 2>/dev/null | grep -q true || { docker logs --tail 80 "$1"; exit 1; }
    sleep 10
  done
  echo "vLLM did not become healthy in 40 min"; docker logs --tail 80 "$1"; exit 1
}
