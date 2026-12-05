"""SFT data from browser-verified agent trajectories (no-GPU fallback, or a warm start before RL).

1) Run a strong teacher on TRAINING tasks only (any OpenAI-compatible API):
     EVAL_BASE_URL=... EVAL_API_KEY=... EVAL_MODEL=<teacher> .venv/bin/python scripts/eval_checkpoint.py \
         --tasks data/train_mix/train.jsonl --modes render --out runs/teacher/<name> --workers 8 --temperature 0.7
2) Keep only trajectories the browser accepted, and write Halo SFT rows:
     .venv/bin/python scripts/make_sft_data.py runs/teacher/<name>/records.jsonl \
         --tasks data/train_mix/train.jsonl --out data/sft/<name>

Filter (--filter):
  train   (default) success on the train-fixed conditions = exactly what the RL reward checks
  pool    success on the sampled-reward pool too (needs --grade-pool records) = the sampled-RL analogue
  heldout success on held-out conditions of TRAINING templates. Stronger data, but it uses the held-out
          condition pool as a filter, so a model trained on it is no longer a clean test of condition
          overfitting: report it as such if used.
Rows: {"messages": [system, user, assistant, user(Observation), ...]} with the exact prompts the agent
sees (VERIFY Halo's SFT dataset field name in the gate report). Refuses held-out-template tasks.
"""

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from pixelfix.protocol import system_prompt, task_prompt  # noqa: E402
from pixelfix.tasks import read_jsonl  # noqa: E402
from pixelfix.workspace import Workspace  # noqa: E402

KEYS = {"train": "train_success", "pool": "pool_success", "heldout": "heldout_success"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("records", nargs="+")
    ap.add_argument("--tasks", default=str(ROOT / "data" / "train_mix" / "train.jsonl"))
    ap.add_argument("--out", required=True)
    ap.add_argument("--filter", choices=list(KEYS), default="train")
    ap.add_argument("--max-per-task", type=int, default=2, help="cap per task (diversity)")
    a = ap.parse_args()
    held = set(json.loads((ROOT / "data" / "split.json").read_text())["eval"])
    rw = ROOT / "data" / "realworld" / "templates"
    held |= {p.name for p in rw.iterdir()} if rw.exists() else set()
    tasks = {t.task_id: t for t in read_jsonl(Path(a.tasks))}
    rows, stats, per_task = [], Counter(), Counter()
    for path in a.records:
        for line in Path(path).read_text().splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            stats["records"] += 1
            t = tasks.get(r["task_id"])
            if t is None or t.template_id in held:
                stats["not_a_training_task"] += 1
                continue
            if r.get("api_error") or not r.get("submitted"):
                stats["incomplete"] += 1
                continue
            if r.get(KEYS[a.filter]) is not True:
                stats["rejected_by_browser"] += 1
                continue
            if r.get("essential_fail") or (r.get("audit") or {}).get("audit/media_query_near_watched_width"):
                stats["rejected_by_audit"] += 1  # never imitate width-keyed or destructive repairs
                continue
            if r.get("mode") != "render" or any(st.get("images") for st in r["transcript"]):
                stats["not_text_mode"] += 1
                continue
            if per_task[r["task_id"]] >= a.max_per_task:
                stats["over_cap"] += 1
                continue
            ws = Workspace.create(t, None)
            msgs = [{"role": "system", "content": system_prompt(ws)}, {"role": "user", "content": task_prompt(ws)}]
            for i, st in enumerate(r["transcript"]):
                msgs.append({"role": "assistant", "content": st["action"]})
                if i < len(r["transcript"]) - 1:
                    msgs.append({"role": "user", "content": "Observation:\n" + st["observation"]})
            rows.append({"messages": msgs, "task_id": r["task_id"], "template_id": t.template_id,
                         "teacher": json.loads((Path(path).parent / "summary.json").read_text()).get("model")
                         if (Path(path).parent / "summary.json").exists() else None})
            per_task[r["task_id"]] += 1
            stats["kept"] += 1
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "sft.jsonl", "w") as f:
        for row in rows:
            f.write(json.dumps(row) + "\n")
    summary = {"filter": a.filter, **stats, "tasks_covered": len(per_task),
               "templates_covered": len({r["template_id"] for r in rows})}
    (out / "summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
