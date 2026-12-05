"""Main result: compare eval runs (base vs RL-fixed vs RL-sampled) on the same held-out tasks.

    .venv/bin/python scripts/compare_runs.py base=runs/eval_base rl_fixed=runs/eval_fixed \
        rl_sampled=runs/eval_sampled --mode render --out runs/compare

Each argument is LABEL=DIR, where DIR holds records.jsonl from scripts/eval_checkpoint.py. Only tasks
present in every run are compared (paired). Writes:
  results.md   table: train-condition success, held-out success, gap, held-out by axis, preservation
  results.json the same numbers + paired differences (bootstrapped over templates)
  gap.svg      train vs held-out success per run, with 95% CIs (no plotting dependencies)
"""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from eval_checkpoint import bootstrap_by_template, paired_diff  # noqa: E402
from pixelfix.workspace import HELDOUT_AXES  # noqa: E402

METRICS = [("train_success", "train cond."), ("heldout_success", "held-out"), ("heldout_fix", "held-out fix"),
           ("heldout_preservation", "held-out preserv."), ("essential_fail", "destructive")]


def load(spec, mode):
    label, _, d = spec.partition("=")
    recs = [json.loads(l) for l in (Path(d) / "records.jsonl").read_text().splitlines() if l.strip()]
    recs = [r for r in recs if r["mode"] == mode and not r.get("api_error")]
    return label, {r["task_id"]: r for r in recs}


def gap_svg(rows, path):
    """Grouped bars: train-condition vs held-out success per run, 95% CI whiskers."""
    W, H, pad, top = 120 + 140 * len(rows), 300, 50, 30
    ph = H - pad - top
    y = lambda v: top + ph * (1 - v)  # noqa: E731
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="system-ui, sans-serif" font-size="12">',
           f'<text x="{W/2}" y="18" text-anchor="middle" font-size="14">Success on train vs held-out conditions</text>']
    for t in (0, .25, .5, .75, 1):
        out.append(f'<line x1="{pad}" x2="{W-10}" y1="{y(t)}" y2="{y(t)}" stroke="#ddd"/>'
                   f'<text x="{pad-6}" y="{y(t)+4}" text-anchor="end" fill="#555">{int(t*100)}%</text>')
    colors = {"train_success": "#8a9bb0", "heldout_success": "#2f6fb0"}
    for i, (label, s) in enumerate(rows):
        x0 = pad + 30 + 140 * i
        for j, k in enumerate(("train_success", "heldout_success")):
            b, x = s[k], x0 + 42 * j
            out.append(f'<rect x="{x}" y="{y(b["mean"])}" width="36" height="{ph*b["mean"]}" fill="{colors[k]}"/>')
            out.append(f'<line x1="{x+18}" x2="{x+18}" y1="{y(b["hi"])}" y2="{y(b["lo"])}" stroke="#222"/>')
            out.append(f'<text x="{x+18}" y="{y(b["mean"])-6}" text-anchor="middle" fill="#222">{b["mean"]*100:.0f}</text>')
        out.append(f'<text x="{x0+39}" y="{H-pad+18}" text-anchor="middle">{label}</text>')
    out.append(f'<rect x="{W-200}" y="{top}" width="10" height="10" fill="{colors["train_success"]}"/>'
               f'<text x="{W-185}" y="{top+9}">train conditions</text>'
               f'<rect x="{W-200}" y="{top+16}" width="10" height="10" fill="{colors["heldout_success"]}"/>'
               f'<text x="{W-185}" y="{top+25}">held-out conditions</text></svg>')
    path.write_text("\n".join(out))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="+", help="LABEL=DIR (DIR contains records.jsonl)")
    ap.add_argument("--mode", default="render")
    ap.add_argument("--out", default=str(ROOT / "runs" / "compare"))
    a = ap.parse_args()
    runs = [load(s, a.mode) for s in a.runs]
    common = set.intersection(*(set(r) for _, r in runs))
    if not common:
        sys.exit("no tasks in common across runs")
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    stats, records = [], []
    for label, recs in runs:
        rs = [recs[t] for t in sorted(common)]
        s = {k: bootstrap_by_template(rs, k) for k, _ in METRICS}
        s["gap"] = s["train_success"]["mean"] - s["heldout_success"]["mean"]
        s["by_axis"] = {ax: bootstrap_by_template(rs, f"heldout_{ax}") for ax in HELDOUT_AXES}
        s["pool_success"] = bootstrap_by_template(rs, "pool_success")
        stats.append((label, s))
        records += [{**r, "mode": label} for r in rs]
    labels = [l for l, _ in runs]
    paired = {f"{b}-{a_}": paired_diff(records, b, a_) for i, a_ in enumerate(labels) for b in labels[i + 1:]}
    gap_paired = {}  # gap difference: per task (train - heldout) compared across runs
    for r in records:
        r["gap"] = float(r["train_success"]) - float(r["heldout_success"])
    for i, a_ in enumerate(labels):
        for b in labels[i + 1:]:
            gap_paired[f"{b}-{a_}"] = paired_diff(records, b, a_, key="gap")

    def ci(b):
        return f'{100*b["mean"]:.1f} [{100*b["lo"]:.1f}, {100*b["hi"]:.1f}]' if b.get("templates") else "–"
    md = [f"# PixelFix results ({a.mode} observations, {len(common)} paired tasks, "
          f"{stats[0][1]['heldout_success']['templates']} held-out templates)", "",
          "Success = fix AND preservation, %. 95% CIs bootstrap over source templates.", "",
          "| run | " + " | ".join(n for _, n in METRICS) + " | gap (train − held-out) |",
          "|---" * (len(METRICS) + 2) + "|"]
    for label, s in stats:
        md.append(f"| {label} | " + " | ".join(ci(s[k]) for k, _ in METRICS) + f" | {100*s['gap']:+.1f} |")
    md += ["", "## Held-out success by axis", "", "| run | " + " | ".join(HELDOUT_AXES) + " |",
           "|---" * (len(HELDOUT_AXES) + 1) + "|"]
    for label, s in stats:
        md.append(f"| {label} | " + " | ".join(ci(s["by_axis"][ax]) for ax in HELDOUT_AXES) + " |")
    md += ["", "## Paired differences (later run − earlier run)", "",
           "| comparison | held-out success | gap |", "|---|---|---|"]
    for k in paired:
        md.append(f"| {k} | {ci(paired[k]) if paired[k] else '–'} | {ci(gap_paired[k]) if gap_paired[k] else '–'} |")
    (out / "results.md").write_text("\n".join(md) + "\n")
    (out / "results.json").write_text(json.dumps({"mode": a.mode, "tasks": len(common), "runs": dict(stats),
                                                  "paired_heldout": paired, "paired_gap": gap_paired}, indent=2))
    gap_svg(stats, out / "gap.svg")
    print("\n".join(md))


if __name__ == "__main__":
    main()
