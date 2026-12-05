"""Contamination check: exact and near-duplicate overlap between training data and eval sets.

    .venv/bin/python scripts/contamination.py --eval data/bench/eval.jsonl data/realworld/bench/eval.jsonl \
        data/fresh/seed7/eval.jsonl --out runs/contamination.md

Compares, per eval task, its page (index.html + mutated styles.css, whitespace-normalised) with every
training task: exact match, and Jaccard similarity of character 8-gram shingles (near-duplicate).
Also compares TEMPLATES (original pages): a train template that is a near-copy of an eval template would
leak the held-out page even though task ids differ. Report-only; thresholds are flags, not filters.
"""

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from pixelfix.tasks import read_jsonl  # noqa: E402

K = 8
NEAR = 0.8


def norm(files: dict) -> str:
    return re.sub(r"\s+", " ", files.get("index.html", "") + "\n" + files.get("styles.css", "")).strip().lower()


def shingles(text: str) -> set:
    return {text[i:i + K] for i in range(max(1, len(text) - K + 1))}


def jacc(a: set, b: set) -> float:
    return len(a & b) / max(1, len(a | b))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--train", default=str(ROOT / "data" / "bench" / "train.jsonl"))
    ap.add_argument("--eval", nargs="+", default=[str(ROOT / "data" / "bench" / "eval.jsonl")])
    ap.add_argument("--out", default=str(ROOT / "runs" / "contamination.md"))
    a = ap.parse_args()
    train = read_jsonl(Path(a.train))
    tr_task = [(t.task_id, norm(t.files)) for t in train]
    tr_exact = {s for _, s in tr_task}
    tr_sh = [(tid, shingles(s)) for tid, s in tr_task]
    tr_tmpl = {}
    for t in train:
        tr_tmpl.setdefault(t.template_id, shingles(norm(t.original_files)))
    md = ["# Contamination check", "", f"Train: {a.train} ({len(train)} tasks, {len(tr_tmpl)} templates). "
          f"Near-duplicate = Jaccard of character {K}-gram shingles >= {NEAR}.", ""]
    report = {}
    for ef in a.eval:
        ev = read_jsonl(Path(ef))
        exact = sum(norm(t.files) in tr_exact for t in ev)
        best = []
        for t in ev:
            sh = shingles(norm(t.files))
            best.append(max((jacc(sh, s), tid) for tid, s in tr_sh))
        near = [(round(j, 3), t.task_id, tid) for (j, tid), t in zip(best, ev) if j >= NEAR]
        tmpl_best = {}
        for t in ev:
            if t.template_id in tmpl_best:
                continue
            sh = shingles(norm(t.original_files))
            tmpl_best[t.template_id] = max((round(jacc(sh, s), 3), n) for n, s in tr_tmpl.items())
        shared_tmpl = sorted({t.template_id for t in ev} & set(tr_tmpl))
        sims = sorted(j for j, _ in best)
        report[ef] = {"tasks": len(ev), "exact": exact, "near": len(near), "shared_templates": shared_tmpl,
                      "max_task_sim": sims[-1] if sims else 0, "median_task_sim": sims[len(sims) // 2] if sims else 0,
                      "closest_templates": sorted(((v[0], k, v[1]) for k, v in tmpl_best.items()), reverse=True)[:5]}
        r = report[ef]
        md += [f"## {ef}", "", f"- tasks: {r['tasks']}",
               f"- exact duplicates of a training task: **{r['exact']}**",
               f"- near duplicates (>= {NEAR}): **{r['near']}**" + (f", e.g. {near[:3]}" if near else ""),
               f"- templates shared with training: **{len(shared_tmpl)}** {shared_tmpl if shared_tmpl else ''}",
               f"- task similarity to nearest training task: median {r['median_task_sim']:.3f}, max {r['max_task_sim']:.3f}",
               "- closest eval→train template pairs: " + ", ".join(f"{e}→{t} ({j:.2f})" for j, e, t in r["closest_templates"]), ""]
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text("\n".join(md) + "\n")
    Path(a.out).with_suffix(".json").write_text(json.dumps(report, indent=2))
    print("\n".join(md))


if __name__ == "__main__":
    main()
