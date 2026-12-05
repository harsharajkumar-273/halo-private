"""Build PixelFix-Bench from data/templates/*: verified tasks, split by template, plus Halo dataset rows.

    PIXELFIX_CHANNEL=chrome .venv/bin/python scripts/build_bench.py --out data/bench
Writes train.jsonl / eval.jsonl (task rows), halo_train.jsonl ({"prompt","answer"}), summary.json.
"""

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from pixelfix.render import Renderer  # noqa: E402
from pixelfix.tasks import build_template_tasks, load_template, split_templates, write_jsonl  # noqa: E402


def locked_split(names, eval_fraction, path):
    """Once written, a template never changes side: adding templates must not leak train pages into eval."""
    if not path.exists():
        split = split_templates(names, eval_fraction)
    else:
        locked = json.loads(path.read_text())
        new = [n for n in names if n not in locked["train"] + locked["eval"]]
        extra = split_templates(new, eval_fraction) if len(new) > 1 else {"train": new, "eval": []}
        split = {k: sorted(set(locked[k]) | set(extra[k])) for k in ("train", "eval")}
    path.write_text(json.dumps(split, indent=2) + "\n")
    return {k: [n for n in v if n in names] for k, v in split.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--templates", default=str(ROOT / "data" / "templates"))
    ap.add_argument("--out", default=str(ROOT / "data" / "bench"))
    ap.add_argument("--max-per-class", type=int, default=4)
    ap.add_argument("--max-per-name", type=int, default=2, help="cap per mutation type per template (diversity)")
    ap.add_argument("--eval-fraction", type=float, default=0.3)
    ap.add_argument("--split-file", default=str(ROOT / "data" / "split.json"),
                    help="locked template split; templates not in it are assigned by hash and appended")
    ap.add_argument("--all-train", action="store_true",
                    help="every template is training-only (LLM-generated pages); the locked split file is not touched")
    ap.add_argument("--all-eval", action="store_true",
                    help="every template is eval-only (real-world set); the locked split file is not touched")
    a = ap.parse_args()
    tdirs = sorted(p for p in Path(a.templates).iterdir() if (p / "index.html").exists())
    names = [p.name for p in tdirs]
    if a.all_eval and a.all_train:
        sys.exit("--all-eval and --all-train are exclusive")
    split = ({"train": [], "eval": names} if a.all_eval else {"train": names, "eval": []} if a.all_train
             else locked_split(names, a.eval_fraction, Path(a.split_file)))
    out, infos, by_split = Path(a.out), [], {"train": [], "eval": []}
    with Renderer() as r:
        for p in tdirs:
            tasks, info = build_template_tasks(r, p.name, load_template(p), a.max_per_class, a.max_per_name)
            info["split"] = "eval" if p.name in split["eval"] else "train"
            infos.append(info)
            by_split[info["split"]] += tasks
            print(json.dumps(info), flush=True)
    for name, tasks in by_split.items():
        write_jsonl(out / f"{name}.jsonl", tasks)
    with open(out / "halo_train.jsonl", "w") if by_split["train"] else open("/dev/null", "w") as f:
        for t in by_split["train"]:
            f.write(json.dumps({"prompt": t.prompt, "answer": json.dumps(t.to_row()), "pf_draw": 0}) + "\n")
    # 16-task smoke set (one per template, round-robin) for the GRPO smoke test (configs/smoke_grpo.yaml)
    by_tmpl: dict = {}
    for t in by_split["train"]:
        by_tmpl.setdefault(t.template_id, []).append(t)
    classes = ("overflow", "overlap", "responsive")
    smoke = []
    for i, (_, v) in enumerate(sorted(by_tmpl.items())):  # rotate bug class across templates
        want = classes[i % 3]
        smoke.append(next((t for t in v if t.bug_class == want), v[0]))
    smoke = smoke[:16]
    if smoke:
        with open(out / "halo_smoke.jsonl", "w") as f:
            for t in smoke:
                f.write(json.dumps({"prompt": t.prompt, "answer": json.dumps(t.to_row()), "pf_draw": 0}) + "\n")
    summary = {
        "templates": {k: len(v) for k, v in split.items()},
        "tasks": {k: len(v) for k, v in by_split.items()},
        "by_class": {k: dict(Counter(t.bug_class for t in v)) for k, v in by_split.items()},
        "by_mutation": {k: dict(sorted(Counter(f"{t.bug_class}/{t.mutation}" for t in v).items())) for k, v in by_split.items()},
        "templates_with_responsive": {k: len({t.template_id for t in v if t.bug_class == "responsive"}) for k, v in by_split.items()},
        "dropped_templates": [i["template"] for i in infos if i.get("error")],
        "template_split": split,
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
