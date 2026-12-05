"""Fresh eval items of the same kinds, for graders: new mutation constants and a new mutation order
on the held-out templates (and the real-world pages), verified in the browser like the benchmark.

    PIXELFIX_CHANNEL=chrome .venv/bin/python scripts/fresh_items.py --seed 7 --out data/fresh/seed7
    .venv/bin/python scripts/score.py ... --tasks data/fresh/seed7/eval.jsonl

Every fresh task is checked to differ from every benchmark task (no identical mutated stylesheet).
Templates are the eval-split ones only: nothing a model trained on comes back. For fully unseen
pages, add new templates (data/templates format) and build them with scripts/build_bench.py --all-eval.
"""

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from pixelfix.mutators import fresh_params  # noqa: E402
from pixelfix.render_server import make_renderer  # noqa: E402
from pixelfix.tasks import build_template_tasks, load_template, read_jsonl, write_jsonl  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--out", default=None)
    ap.add_argument("--max-per-class", type=int, default=4)
    ap.add_argument("--no-realworld", action="store_true")
    a = ap.parse_args()
    out = Path(a.out or ROOT / "data" / "fresh" / f"seed{a.seed}")
    params = fresh_params(a.seed)
    split = json.loads((ROOT / "data" / "split.json").read_text())
    sources = [(ROOT / "data" / "templates" / n, n) for n in split["eval"]]
    if not a.no_realworld and (ROOT / "data" / "realworld" / "templates").exists():
        sources += [(p, p.name) for p in sorted((ROOT / "data" / "realworld" / "templates").iterdir())
                    if (p / "index.html").exists()]
    existing = set()
    for f in ("data/bench/train.jsonl", "data/bench/eval.jsonl", "data/realworld/bench/eval.jsonl"):
        if (ROOT / f).exists():
            existing |= {t.files["styles.css"] for t in read_jsonl(ROOT / f)}
    tasks, dup = [], 0
    with make_renderer() as r:
        for path, name in sources:
            got, info = build_template_tasks(r, name, load_template(path), a.max_per_class,
                                             params=params, order_seed=f"fresh{a.seed}")
            for t in got:
                if t.files["styles.css"] in existing:
                    dup += 1
                    continue
                t.task_id = f"fresh{a.seed}__{t.task_id}"
                tasks.append(t)
            print(json.dumps({"template": name, "kept": len(got)}), flush=True)
    write_jsonl(out / "eval.jsonl", tasks)
    summary = {"seed": a.seed, "params": params, "tasks": len(tasks), "dropped_identical_to_bench": dup,
               "templates": len({t.template_id for t in tasks}),
               "by_class": dict(Counter(t.bug_class for t in tasks)),
               "by_mutation": dict(sorted(Counter(f"{t.bug_class}/{t.mutation}" for t in tasks).items()))}
    (out / "summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
