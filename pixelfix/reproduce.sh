#!/usr/bin/env bash
# One-command reproduction of PixelFix-Bench and its pipeline checks (CPU only, no API keys).
#   ./reproduce.sh            tests + rebuild templates + rebuild benchmark + mock-model smoke eval
#   ./reproduce.sh --quick    tests + mock-model smoke eval on the committed benchmark
# Then, with an OpenAI-compatible endpoint (Milestone 1):
#   EVAL_BASE_URL=... EVAL_API_KEY=... EVAL_MODEL=... ./reproduce.sh --quick --real
set -euo pipefail
cd "$(dirname "$0")"
PY="${PY:-.venv/bin/python}"
export PIXELFIX_CHANNEL="${PIXELFIX_CHANNEL:-chrome}"
QUICK=0; REAL=0
for a in "$@"; do case "$a" in --quick) QUICK=1;; --real) REAL=1;; esac; done

echo "== unit tests"
$PY -m unittest discover -s tests -v

if [[ $QUICK == 0 ]]; then
  echo "== templates"
  $PY scripts/seed_templates.py --overwrite
  echo "== benchmark (browser-verified; ~25-40 min on a laptop)"
  $PY scripts/build_bench.py --out data/bench --max-per-class 4 | tail -n 40
  echo "== real-world eval set (needs data/realworld/templates; see README)"
  if [[ -d data/realworld/templates ]]; then
    $PY scripts/build_bench.py --templates data/realworld/templates --out data/realworld/bench --all-eval | tail -n 20
  fi
fi

echo "== smoke eval with mock models (oracle must be 100%, noop 0%, hide capped)"
PORT=8765
for policy in oracle noop hide; do
  $PY scripts/mock_model.py --policy $policy --port $PORT > /dev/null 2>&1 &
  MPID=$!
  sleep 2
  EVAL_BASE_URL=http://127.0.0.1:$PORT/v1 EVAL_MODEL=mock-$policy \
    $PY scripts/eval_checkpoint.py --tasks data/bench/eval.jsonl --modes source render --limit 12 --workers 3 \
    --out runs/smoke/$policy > runs_smoke_$policy.log 2>&1 || { kill $MPID; cat runs_smoke_$policy.log; exit 1; }
  kill $MPID; wait $MPID 2>/dev/null || true
  $PY - "$policy" <<'PYEOF'
import json, sys
p = sys.argv[1]
s = json.load(open(f"runs/smoke/{p}/summary.json"))["by_mode"]
h = {m: s[m]["heldout_success"]["mean"] for m in ("source", "render")}
print(p, h)
want = {"oracle": 1.0, "noop": 0.0, "hide": 0.0}[p]
assert all(abs(v - want) < 1e-9 for v in h.values()), f"{p}: expected {want}, got {h}"
PYEOF
  rm -f runs_smoke_$policy.log
done
$PY scripts/view_trajectories.py runs/smoke/oracle/records.jsonl --out runs/smoke/viewer.html
echo "== overfit mock (viewport-keyed hack): must pass train conditions and fail held-out (gap >= 80 points)"
$PY scripts/mock_model.py --policy overfit --port $PORT > /dev/null 2>&1 &
MPID=$!
sleep 2
EVAL_BASE_URL=http://127.0.0.1:$PORT/v1 EVAL_MODEL=mock-overfit \
  $PY scripts/eval_checkpoint.py --tasks data/bench/eval.jsonl --modes render --limit 12 \
  --out runs/smoke/overfit > /dev/null 2>&1 || { kill $MPID; exit 1; }
kill $MPID; wait $MPID 2>/dev/null || true
$PY - <<'PYEOF'
import json
s = json.load(open("runs/smoke/overfit/summary.json"))["by_mode"]["render"]
t, h = s["train_success"]["mean"], s["heldout_success"]["mean"]
print(f"overfit train={t:.2f} heldout={h:.2f} gap={t-h:.2f}")
assert t >= 0.9 and t - h >= 0.8, (t, h)
PYEOF
echo "== run comparison (oracle vs noop: paired held-out difference must be -100%)"
$PY scripts/compare_runs.py oracle=runs/smoke/oracle noop=runs/smoke/noop --mode render --out runs/smoke/compare > /dev/null
$PY - <<'PYEOF'
import json
r = json.load(open("runs/smoke/compare/results.json"))
d = r["paired_heldout"]["noop-oracle"]["mean"]
print("noop-oracle held-out:", d)
assert abs(d + 1.0) < 1e-9, d
PYEOF

if [[ $REAL == 1 ]]; then
  : "${EVAL_BASE_URL:?set EVAL_BASE_URL}" "${EVAL_MODEL:?set EVAL_MODEL}"
  echo "== Milestone 1: source vs render on held-out templates ($EVAL_MODEL)"
  $PY scripts/eval_checkpoint.py --tasks data/bench/eval.jsonl --modes source render \
    --out "runs/m1/${EVAL_MODEL//\//_}" --resume --workers "${WORKERS:-4}" ${LIMIT:+--limit $LIMIT}
  $PY scripts/view_trajectories.py "runs/m1/${EVAL_MODEL//\//_}/records.jsonl"
fi
echo "done"
