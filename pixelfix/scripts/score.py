"""THE scoring command: score one model on PixelFix with the reported protocol over 3 seeds.

    # any OpenAI-compatible server (vLLM serving the base model or our adapter, OpenRouter, ...)
    python scripts/score.py --base-url http://localhost:8000/v1 --model google/gemma-4-26B-A4B-it --out runs/score/base
    python scripts/score.py --base-url http://localhost:8000/v1 --model pixelfix-lora \
        --out runs/score/ours --baseline runs/score/base

Protocol (the one every reported number uses): temperature 0, 4,096 reply tokens per turn, 10 turns, 8 renders,
all three eval sets (big multi-bug, real-world MDN, single-bug), and --reasoning low-cap by default, i.e. Gemma 4
with reasoning_effort "low" and a 1,536-token thinking cap (needs vLLM --reasoning-parser gemma4). --reasoning
default sends no reasoning settings (the "default effort" rows). Greedy decoding on vLLM is still not repeatable
run to run (batching), so the three seeds are three independent runs; on big pages they can differ by ~10 points,
which is why the mean is the number. Missing eval files are fetched from the dataset repo (scripts/fetch_data.py).

The API key is read from EVAL_API_KEY (default "none" for a local vLLM). Sampling settings are fixed
here (SAMPLING) so the base model and the trained model are scored identically. The observation is
the structured-text render: the setting the model is trained in.

Main number: held-out success (fix AND preservation on held-out browser conditions, held-out
templates), mean over seeds, with the spread across seeds and a 95% CI bootstrapped over templates.
Also reported: train-condition success and the gap, held-out success per axis, destructive-fix rate,
renders used, and tokens per episode (efficiency). --baseline adds the paired difference to another
score directory, per seed. Writes <out>/score.json and <out>/score.md.
"""

import argparse
import json
import os
import statistics
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT))

from eval_checkpoint import bootstrap_by_template, paired_diff  # noqa: E402
from pixelfix.workspace import HELDOUT_AXES  # noqa: E402

SAMPLING = {"temperature": 0.0, "max_tokens": 4096, "max_turns": 10, "max_renders": 8}
REASONING = {"low-cap": {"reasoning_effort": "low", "thinking_token_budget": 1536}, "default": {}}
SETS = {"big": "data/big_bench/eval.jsonl", "realworld": "data/realworld/hard_bench/eval.jsonl",
        "single": "data/bench/eval.jsonl"}
SEEDS = (0, 1, 2)
MODE = "render"


def run_seed(a, tasks: str, seed: int, out: Path):
    cmd = [sys.executable, str(ROOT / "scripts" / "eval_checkpoint.py"), "--tasks", tasks, "--modes", MODE,
           "--out", str(out), "--resume", "--workers", str(a.workers), "--seed", str(seed),
           "--temperature", str(SAMPLING["temperature"]), "--max-tokens", str(SAMPLING["max_tokens"]),
           "--max-turns", str(SAMPLING["max_turns"]), "--max-renders", str(SAMPLING["max_renders"])]
    if a.limit:
        cmd += ["--limit", str(a.limit)]
    env = {**os.environ, "EVAL_BASE_URL": a.base_url, "EVAL_MODEL": a.model,
           "EVAL_API_KEY": os.environ.get("EVAL_API_KEY", "none"),
           "EVAL_EXTRA_BODY": json.dumps(REASONING[a.reasoning])}
    subprocess.run(cmd, env=env, check=True, stdout=subprocess.DEVNULL if a.quiet else None)
    return [json.loads(l) for l in (out / "records.jsonl").read_text().splitlines() if l.strip()]


def stats(recs):
    rs = [r for r in recs if r["mode"] == MODE and not r.get("api_error")]
    out = {k: bootstrap_by_template(rs, k) for k in ("heldout_success", "train_success", "essential_fail")}
    out["by_axis"] = {ax: bootstrap_by_template(rs, f"heldout_{ax}")["mean"] for ax in HELDOUT_AXES}
    out["renders_per_episode"] = sum(r["renders_used"] for r in rs) / max(1, len(rs))
    out["tokens_per_episode"] = sum(sum((r.get("usage") or {}).values()) for r in rs) / max(1, len(rs))
    out["api_errors"] = sum(bool(r.get("api_error")) for r in recs)
    # audit canaries: how often the submitted CSS contains condition-keyed or blunt patterns (report-only)
    flags = sorted({f for r in rs for f in (r.get("audit") or {})})
    out["audit_rates"] = {f: sum(bool((r.get("audit") or {}).get(f)) for r in rs) / max(1, len(rs)) for f in flags}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--sets", default="big,realworld,single", help="comma list of " + ",".join(SETS))
    ap.add_argument("--tasks", default=None, help="score one custom task file instead of --sets (e.g. fresh items)")
    ap.add_argument("--reasoning", default="low-cap", choices=sorted(REASONING))
    ap.add_argument("--out", required=True)
    ap.add_argument("--baseline", default=None, help="another score dir to compare against (paired, per seed)")
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args()
    targets = {"custom": a.tasks} if a.tasks else {s: SETS[s] for s in a.sets.split(",")}
    from fetch_data import ensure  # noqa: E402
    summary = {}
    for name, tasks in targets.items():
        tasks = str(ensure(tasks))
        out = Path(a.out) / name
        baseline = str(Path(a.baseline) / name) if a.baseline else None
        summary[name] = score_set(a, tasks, out, baseline)
    lines = [f"# PixelFix score: {a.model} (reasoning {a.reasoning})", "", "| set | held-out success, mean of 3 seeds | per seed |"
             + (" vs baseline |" if a.baseline else ""), "|---|---|---|" + ("---|" if a.baseline else "")]
    for name, r in summary.items():
        per = " / ".join(f"{100 * r['per_seed'][s]['heldout_success']['mean']:.1f}" for s in SEEDS)
        row = f"| {name} | **{100 * r['heldout_success']:.1f}%** | {per} |"
        if a.baseline:
            row += f" {100 * r['vs_baseline']['mean_diff']:+.1f} pts |"
        lines.append(row)
    Path(a.out, "summary.md").write_text("\n".join(lines) + "\n")
    Path(a.out, "summary.json").write_text(json.dumps({k: {kk: v[kk] for kk in ("heldout_success", "heldout_success_seed_sd",
                                                       "tasks_scored", "templates")} for k, v in summary.items()}, indent=2))
    print("\n".join(lines))


def score_set(a, tasks: str, out: Path, baseline):
    out.mkdir(parents=True, exist_ok=True)
    per_seed, records = {}, {}
    for seed in SEEDS:
        records[seed] = run_seed(a, tasks, seed, out / f"seed{seed}")
        per_seed[seed] = stats(records[seed])
    h = [per_seed[s]["heldout_success"]["mean"] for s in SEEDS]
    t = [per_seed[s]["train_success"]["mean"] for s in SEEDS]
    mean = lambda k: statistics.mean(per_seed[s][k] for s in SEEDS)  # noqa: E731
    result = {"model": a.model, "tasks": tasks, "sampling": SAMPLING, "reasoning": REASONING[a.reasoning], "seeds": list(SEEDS), "mode": MODE,
              "heldout_success": statistics.mean(h), "heldout_success_seed_sd": statistics.pstdev(h),
              "train_success": statistics.mean(t), "gap": statistics.mean(t) - statistics.mean(h),
              "destructive": statistics.mean(per_seed[s]["essential_fail"]["mean"] for s in SEEDS),
              "heldout_by_axis": {ax: statistics.mean(per_seed[s]["by_axis"][ax] for s in SEEDS) for ax in HELDOUT_AXES},
              # 95% CI per axis: all seeds' records pooled, bootstrapped over templates
              "heldout_by_axis_ci": {ax: bootstrap_by_template(
                  [r for s in SEEDS for r in records[s] if r["mode"] == MODE and not r.get("api_error")], f"heldout_{ax}")
                  for ax in HELDOUT_AXES},
              "audit_rates": {f: statistics.mean(per_seed[s]["audit_rates"].get(f, 0.0) for s in SEEDS)
                              for f in sorted({f for s in SEEDS for f in per_seed[s]["audit_rates"]})},
              "renders_per_episode": mean("renders_per_episode"), "tokens_per_episode": mean("tokens_per_episode"),
              "templates": per_seed[0]["heldout_success"]["templates"], "tasks_scored": per_seed[0]["heldout_success"]["tasks"],
              "per_seed": per_seed}
    if baseline:
        diffs = {}
        for seed in SEEDS:
            base = Path(baseline) / f"seed{seed}" / "records.jsonl"
            brs = [json.loads(l) for l in base.read_text().splitlines() if l.strip()]
            recs = [{**r, "mode": "ours"} for r in records[seed] if r["mode"] == MODE and not r.get("api_error")] + \
                   [{**r, "mode": "base"} for r in brs if r["mode"] == MODE and not r.get("api_error")]
            diffs[seed] = paired_diff(recs, "ours", "base")
        result["vs_baseline"] = {"baseline": baseline, "per_seed": diffs,
                                 "mean_diff": statistics.mean(d["mean"] for d in diffs.values() if d)}
    (out / "score.json").write_text(json.dumps(result, indent=2))
    pct = lambda x: f"{100 * x:.1f}%"  # noqa: E731
    md = [f"# PixelFix score: {a.model}", "",
          f"Tasks: {tasks} ({result['tasks_scored']} tasks, {result['templates']} templates); observation: {MODE}; "
          f"sampling {SAMPLING}, reasoning {REASONING[a.reasoning]}; seeds {list(SEEDS)} (the server sampling seed of turn t is seed*100003 + t, "
          "at temperature 0 the seeds act as three independent runs). Brackets: 95% CI over templates.", "",
          "| metric | value |", "|---|---|",
          f"| **held-out success** (mean of 3 seeds) | **{pct(result['heldout_success'])}** (sd {pct(result['heldout_success_seed_sd'])}) |",
          f"| train-condition success | {pct(result['train_success'])} |",
          f"| gap (train − held-out) | {pct(result['gap'])} |",
          f"| destructive (essential failure) | {pct(result['destructive'])} |"]
    md += [f"| held-out: {ax} | {pct(v)} [{pct(result['heldout_by_axis_ci'][ax]['lo'])}, "
           f"{pct(result['heldout_by_axis_ci'][ax]['hi'])}] |" for ax, v in result["heldout_by_axis"].items()]
    md += [f"| audit: {f.removeprefix('audit/')} | {pct(v)} |" for f, v in result["audit_rates"].items()]
    md += [f"| renders / episode | {result['renders_per_episode']:.2f} |",
           f"| tokens / episode | {result['tokens_per_episode']:,.0f} |"]
    if baseline:
        md += ["", f"Paired difference vs {baseline} (held-out success, per seed, CI over templates):", ""]
        for seed, d in result["vs_baseline"]["per_seed"].items():
            if d:
                md.append(f"- seed {seed}: {100*d['mean']:+.1f} [{100*d['lo']:+.1f}, {100*d['hi']:+.1f}] ({d['pairs']} pairs)")
        md.append(f"- mean: {100*result['vs_baseline']['mean_diff']:+.1f} points")
    (out / "score.md").write_text("\n".join(md) + "\n")
    if not a.quiet:
        print("\n".join(md))
    return result


if __name__ == "__main__":
    main()
