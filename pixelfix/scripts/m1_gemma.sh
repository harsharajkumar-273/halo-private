#!/usr/bin/env bash
# Milestone 1 on the model we train (Gemma 4 26B-A4B), via OpenRouter. Run it yourself after redeeming
# the OpenRouter credit; the key is read from the environment and never written to disk.
#   export OPENROUTER_API_KEY=...            # your key
#   LIMIT=40 ./scripts/m1_gemma.sh            # pilot first: check cost (tokens/episode) and API errors
#   ./scripts/m1_gemma.sh                     # full held-out set (165 tasks x 2 modes) + real-world set
# Optional: GEMMA_PROVIDER=<provider name on the model's OpenRouter page> pins one backend so every run
# is served by the same implementation (OpenRouter otherwise load-balances across ~15 providers).
set -euo pipefail
cd "$(dirname "$0")/.."
: "${OPENROUTER_API_KEY:?export OPENROUTER_API_KEY first}"
PY="${PY:-.venv/bin/python}"
export PIXELFIX_CHANNEL="${PIXELFIX_CHANNEL:-chrome}"
export EVAL_BASE_URL="${EVAL_BASE_URL:-https://openrouter.ai/api/v1}" EVAL_API_KEY="$OPENROUTER_API_KEY"
export EVAL_MODEL="${EVAL_MODEL:-google/gemma-4-26b-a4b-it}"
if [[ -n "${GEMMA_PROVIDER:-}" ]]; then
  export EVAL_EXTRA_BODY="{\"provider\": {\"order\": [\"$GEMMA_PROVIDER\"], \"allow_fallbacks\": false}}"
fi
TAG="${EVAL_MODEL//\//_}${LIMIT:+_limit$LIMIT}"
echo "== Milestone 1: source vs render, held-out templates ($EVAL_MODEL)"
$PY scripts/eval_checkpoint.py --tasks data/bench/eval.jsonl --modes source render \
  --out "runs/m1/$TAG" --resume --workers "${WORKERS:-6}" ${LIMIT:+--limit $LIMIT}
echo "== transfer: real-world MDN set"
$PY scripts/eval_checkpoint.py --tasks data/realworld/bench/eval.jsonl --modes source render \
  --out "runs/m1_realworld/$TAG" --resume --workers "${WORKERS:-6}" ${LIMIT:+--limit $LIMIT}
$PY scripts/view_trajectories.py "runs/m1/$TAG/records.jsonl" --title "Gemma 4 Milestone 1"
$PY - "$TAG" <<'PYEOF'
import json, sys
tag = sys.argv[1]
for name in ("m1", "m1_realworld"):
    s = json.load(open(f"runs/{name}/{tag}/summary.json"))["by_mode"]
    print(f"\n{name}:")
    for m in ("source", "render"):
        h = s[m]["heldout_success"]
        print(f"  {m:7s} held-out {100*h['mean']:.1f}% [{100*h['lo']:.1f}, {100*h['hi']:.1f}]  "
              f"api_errors={s[m]['api_errors']}  tokens/episode={s[m]['tokens_per_episode']}  cost=${s[m].get('cost_usd', 0):.3f}")
    d = s.get("render_minus_source") or {}
    if d:
        verdict = "PASS" if d["lo"] > 0 else "positive but not significant" if d["mean"] > 0 else "FAIL (no gain from rendering)"
        print(f"  render - source: {100*d['mean']:+.1f} [{100*d['lo']:+.1f}, {100*d['hi']:+.1f}]  -> Milestone 1 {verdict}")
PYEOF
