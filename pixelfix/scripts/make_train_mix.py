"""Combine training sets into one Halo dataset: the hand-designed bench + LLM-generated pages.

    .venv/bin/python scripts/make_train_mix.py data/bench/train.jsonl data/gen_bench/train.jsonl --out data/train_mix

Writes train.jsonl (task rows), halo_train.jsonl ({"prompt","answer"}), and summary.json. Refuses any
row whose template is in the held-out split or the real-world set (belt and braces: generated pages
were already filtered for similarity to them).
"""

import argparse
import json
import random
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from pixelfix.tasks import read_jsonl, write_jsonl  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("inputs", nargs="+")
    ap.add_argument("--out", default=str(ROOT / "data" / "train_mix"))
    ap.add_argument("--seed", type=int, default=0, help="shuffle seed (row order of the Halo dataset)")
    ap.add_argument("--epochs", type=int, default=2,
                    help="appearances of each task in halo_train.jsonl, one per epoch, each with its own pf_draw "
                         "(the sampled reward's draw index; Halo passes row columns as the episode context)")
    a = ap.parse_args()
    held = set(json.loads((ROOT / "data" / "split.json").read_text())["eval"])
    rw = ROOT / "data" / "realworld" / "templates"
    held |= {p.name for p in rw.iterdir()} if rw.exists() else set()
    tasks, per_input = [], {}
    for p in a.inputs:
        ts = read_jsonl(Path(p))
        bad = sorted({t.template_id for t in ts if t.template_id in held})
        if bad:
            sys.exit(f"refusing: {p} contains held-out templates {bad}")
        per_input[p] = {"tasks": len(ts), "templates": len({t.template_id for t in ts})}
        tasks += ts
    ids = [t.task_id for t in tasks]
    assert len(ids) == len(set(ids)), "duplicate task ids across inputs"
    random.Random(a.seed).shuffle(tasks)
    out = Path(a.out)
    write_jsonl(out / "train.jsonl", tasks)
    with open(out / "halo_train.jsonl", "w") as f:
        for draw in range(a.epochs):  # epoch-major: every task once per block, a new order and pf_draw per block
            order = list(tasks)
            random.Random(f"{a.seed}:{draw}").shuffle(order)
            for t in order:
                f.write(json.dumps({"prompt": t.prompt, "answer": json.dumps(t.to_row()), "pf_draw": draw}) + "\n")
    summary = {"inputs": per_input, "tasks": len(tasks), "templates": len({t.template_id for t in tasks}),
               "by_class": dict(Counter(t.bug_class for t in tasks)), "shuffle_seed": a.seed,
               "epochs": a.epochs, "halo_rows": len(tasks) * a.epochs}
    (out / "summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
