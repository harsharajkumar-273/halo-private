"""Measure browser throughput and estimate the render cost of one GRPO step.

    PIXELFIX_CHANNEL=chrome .venv/bin/python scripts/bench_render.py --browsers 1 2 4
    PIXELFIX_RENDER_URL=http://host:8790 .venv/bin/python scripts/bench_render.py --browsers 8   # remote server

Each "browser" is one renderer used from its own thread (local: one Chromium each; remote: concurrent
requests). Reports snapshots/second, then the renders one GRPO step needs:
  prompts x generations x (agent renders per episode + reward conditions K)
and how long that takes at the measured rate. Use it to decide whether rendering needs its own
machines (remote render server) or fits beside the GPU job.
"""

import argparse
import json
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from pixelfix import conditions as C  # noqa: E402
from pixelfix.render_server import make_renderer  # noqa: E402
from pixelfix.tasks import read_jsonl  # noqa: E402


def measure(tasks, n_browsers: int, per_browser: int) -> float:
    renderers = [make_renderer() for _ in range(n_browsers)]
    try:
        for r, t in zip(renderers, tasks):  # warm-up
            r.snapshot(t.files, C.Condition(375), t.long_text, t.toggles)

        def run(i):
            r = renderers[i]
            for j in range(per_browser):
                t = tasks[(i * per_browser + j) % len(tasks)]
                key = t.conditions["pool"][j % len(t.conditions["pool"])]
                r.snapshot(t.files, C.Condition.from_key(key), t.long_text, t.toggles)
        threads = [threading.Thread(target=run, args=(i,)) for i in range(n_browsers)]
        t0 = time.time()
        for th in threads:
            th.start()
        for th in threads:
            th.join()
        return n_browsers * per_browser / (time.time() - t0)
    finally:
        for r in renderers:
            r.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--browsers", type=int, nargs="+", default=[1, 2, 4])
    ap.add_argument("--per-browser", type=int, default=30)
    ap.add_argument("--prompts", type=int, default=8, help="prompts per GRPO step")
    ap.add_argument("--generations", type=int, default=8)
    ap.add_argument("--agent-renders", type=float, default=4.0, help="mean render/run_checks calls per episode (max 8)")
    ap.add_argument("--k", type=int, default=2, help="reward conditions per episode (2, or 4 for templates with toggles)")
    a = ap.parse_args()
    tasks = read_jsonl(ROOT / "data" / "bench" / "train.jsonl")[:64]
    per_step = a.prompts * a.generations * (a.agent_renders + a.k)
    out = {"renders_per_grpo_step": per_step, "results": []}
    for n in a.browsers:
        rate = measure(tasks, n, a.per_browser)
        out["results"].append({"browsers": n, "snapshots_per_s": round(rate, 1),
                               "seconds_per_grpo_step": round(per_step / rate, 1)})
        print(json.dumps(out["results"][-1]), flush=True)
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
