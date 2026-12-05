"""Base-model leaderboard: one row per (model, mode) from any number of eval_checkpoint.py output dirs.

    .venv/bin/python scripts/leaderboard.py runs/m1/* --out runs/leaderboard.md

Rows are sorted by held-out success. Only tasks every listed run attempted are used, so rows are
comparable (pass --no-intersect to keep each run's full task set). The real-world set is separate:
point it at runs evaluated on data/realworld/bench/eval.jsonl.
"""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT))

from eval_checkpoint import bootstrap_by_template  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dirs", nargs="+")
    ap.add_argument("--out", default=str(ROOT / "runs" / "leaderboard.md"))
    ap.add_argument("--no-intersect", action="store_true")
    a = ap.parse_args()
    runs = []
    for d in map(Path, a.dirs):
        rec, summ = d / "records.jsonl", d / "summary.json"
        if not rec.exists():
            continue
        model = json.loads(summ.read_text()).get("model", d.name) if summ.exists() else d.name
        recs = [json.loads(l) for l in rec.read_text().splitlines() if l.strip()]
        for mode in sorted({r["mode"] for r in recs}):
            rs = {r["task_id"]: r for r in recs if r["mode"] == mode and not r.get("api_error")}
            runs.append((model, mode, rs))
    if not runs:
        sys.exit("no records found")
    common = set.intersection(*(set(rs) for *_, rs in runs))
    rows = []
    for model, mode, rs in runs:
        sel = list(rs.values()) if a.no_intersect else [rs[t] for t in common]
        if not sel:
            continue
        h = bootstrap_by_template(sel, "heldout_success")
        tr = bootstrap_by_template(sel, "train_success")
        d = bootstrap_by_template(sel, "essential_fail")
        toks = sum(sum((r.get("usage") or {}).values()) for r in sel) / len(sel)
        rows.append((h["mean"], f"| {model} | {mode} | {100*h['mean']:.1f} [{100*h['lo']:.1f}, {100*h['hi']:.1f}] | "
                                f"{100*tr['mean']:.1f} | {100*(tr['mean']-h['mean']):+.1f} | {100*d['mean']:.1f} | "
                                f"{len(sel)} / {h['templates']} | {toks:,.0f} |"))
    rows.sort(key=lambda x: -x[0])
    md = ["# PixelFix base-model leaderboard", "",
          "Held-out success = fix AND preservation on held-out conditions; 95% CI over templates.", "",
          "| model | observation | held-out success | train-cond. success | gap | destructive | tasks / templates | tokens / episode |",
          "|---|---|---|---|---|---|---|---|"] + [r for _, r in rows]
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
