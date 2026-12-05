"""Hard PixelFix-Bench: multi-bug tasks composed from the verified single-bug bench (same template split).

    PIXELFIX_CHANNEL=chrome .venv/bin/python scripts/build_hard_bench.py --src data/bench --out data/hard_bench
    PIXELFIX_CHANNEL=chrome .venv/bin/python scripts/build_hard_bench.py --src data/realworld/bench \
        --out data/realworld/hard_bench --splits eval
Why: base Gemma 4 26B-A4B solves ~97% of single-bug held-out tasks with rendering, which leaves GRPO
no signal. A k-bug task passes only if all k independently verified bugs are fixed.
"""

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from pixelfix.render_server import make_renderer  # noqa: E402
from pixelfix.tasks import build_multi_tasks, read_jsonl, write_jsonl  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=str(ROOT / "data" / "bench"))
    ap.add_argument("--out", default=str(ROOT / "data" / "hard_bench"))
    ap.add_argument("--splits", default="train,eval")
    ap.add_argument("--k", default="2,3", help="bugs per task")
    ap.add_argument("--per-template", type=int, default=4, help="max tasks per template per k")
    ap.add_argument("--seed", default="hard1")
    a = ap.parse_args()
    out = Path(a.out)
    summary = {}
    r = make_renderer()
    try:
        for split in a.splits.split(","):
            by_t = defaultdict(list)
            for t in read_jsonl(Path(a.src) / f"{split}.jsonl"):
                by_t[t.template_id].append(t)
            tasks = []
            for tid, singles in sorted(by_t.items()):
                for k in (int(x) for x in a.k.split(",")):
                    got = build_multi_tasks(r, singles, k, a.per_template, a.seed)
                    tasks += got
                print(json.dumps({"split": split, "template": tid, "singles": len(singles),
                                  "multi": dict(Counter(t.bug_class for t in tasks if t.template_id == tid))}), flush=True)
            write_jsonl(out / f"{split}.jsonl", tasks)
            if split == "train":
                with open(out / "halo_train.jsonl", "w") as f:
                    for t in tasks:
                        f.write(json.dumps({"prompt": t.prompt, "answer": json.dumps(t.to_row()), "pf_draw": 0}) + "\n")
            summary[split] = {"tasks": len(tasks), "templates": len({t.template_id for t in tasks}),
                              "by_k": dict(Counter(t.bug_class for t in tasks))}
    finally:
        r.close()
    (out / "summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
