"""Split an effort/cap effect into "finished within the turn budget" vs "better repairs".

Unsubmitted episodes score 0 by rule. This regrades each unsubmitted episode's final files as if it had
been submitted, then reports, for a pair of runs (A = default, B = limited):
  actual success, graded-anyway success, submit rate, and paired differences with template-bootstrap CIs.

Usage: python scripts/graded_anyway.py TASKS.jsonl A_records.jsonl B_records.jsonl
"""
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pixelfix.render_server import make_renderer  # noqa: E402
from pixelfix.tasks import read_jsonl  # noqa: E402
from pixelfix.workspace import Workspace, grade  # noqa: E402


def regrade(records, tasks, renderer):
    out = {}
    for r in records:
        if r.get("api_error"):
            continue
        anyway = bool(r["heldout_success"])
        if not r["submitted"]:
            t = tasks[r["task_id"]]
            ws = Workspace.create(t, renderer, max_renders=8, allow_render=True, render_mode="text")
            ws.files, ws.submitted = dict(r["final_files"]), True
            anyway = bool(grade(ws, t.conditions["eval"])["success"])
        out[r["task_id"]] = (r["template_id"], bool(r["heldout_success"]), anyway, bool(r["submitted"]))
    return out


def paired_ci(a, b, keys, idx, n=4000, seed=0):
    by_t = defaultdict(list)
    for k in keys:
        by_t[a[k][0]].append(int(b[k][idx]) - int(a[k][idx]))
    temps, rng, stats = list(by_t), random.Random(seed), []
    for _ in range(n):
        v = [x for t in (rng.choice(temps) for _ in temps) for x in by_t[t]]
        stats.append(sum(v) / len(v))
    stats.sort()
    mean = sum(x for t in temps for x in by_t[t]) / len(keys)
    return 100 * mean, 100 * stats[int(0.025 * n)], 100 * stats[int(0.975 * n)]


def main(tasks_path, a_path, b_path):
    tasks = {t.task_id: t for t in read_jsonl(Path(tasks_path))}
    renderer = make_renderer()
    try:
        a = regrade([json.loads(l) for l in open(a_path)], tasks, renderer)
        b = regrade([json.loads(l) for l in open(b_path)], tasks, renderer)
    finally:
        renderer.close()
    keys = sorted(set(a) & set(b))
    for name, d in (("A", a), ("B", b)):
        n = len(keys)
        print(f"{name}: n={n} actual={100 * sum(d[k][1] for k in keys) / n:.1f} "
              f"graded_anyway={100 * sum(d[k][2] for k in keys) / n:.1f} submitted={100 * sum(d[k][3] for k in keys) / n:.1f}")
    for label, idx in (("actual", 1), ("graded_anyway", 2), ("submitted", 3)):
        m, lo, hi = paired_ci(a, b, keys, idx)
        print(f"B-A {label:14s} {m:+.1f} [{lo:+.1f}, {hi:+.1f}]")


if __name__ == "__main__":
    main(*sys.argv[1:4])
