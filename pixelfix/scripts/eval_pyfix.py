"""Evaluate a model on PyFix (pixelfix/pyfix.py) with the same budget rules and API client as PixelFix.

    EVAL_BASE_URL=... EVAL_API_KEY=... EVAL_MODEL=... [EVAL_EXTRA_BODY='{"reasoning_effort":"low"}'] \
        python scripts/eval_pyfix.py --out runs/pyfix/<arm> --max-turns 10 --workers 16 --resume

Each record has heldout_success (submitted AND every hidden test passes, the main metric), graded_anyway
(hidden tests on the final files whether or not submitted), submitted, and per-turn finish reasons.
Compare two arms with: python scripts/eval_pyfix.py --compare A/records.jsonl B/records.jsonl
"""
import argparse
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from eval_checkpoint import chat  # noqa: E402
from graded_anyway import paired_ci  # noqa: E402
from pixelfix.pyfix import PyWorkspace, apply_action, grade, read_tasks, system_prompt, task_prompt  # noqa: E402


def run_episode(task, a):
    ws = PyWorkspace.create(task, max_runs=a.max_runs)
    msgs = [{"role": "system", "content": system_prompt(ws)}, {"role": "user", "content": task_prompt(ws)}]
    transcript, error = [], None
    usage = {"prompt_tokens": 0, "completion_tokens": 0, "reasoning_tokens": 0}
    for _ in range(a.max_turns):
        try:
            reply, u = chat(msgs, a.model, a.base_url, a.api_key, a.max_tokens, a.temperature)
        except Exception as e:
            error = f"{type(e).__name__}: {e}"[:300]
            break
        for k in ("prompt_tokens", "completion_tokens"):
            usage[k] += int(u.get(k) or 0)
        usage["reasoning_tokens"] += int((u.get("completion_tokens_details") or {}).get("reasoning_tokens") or 0)
        obs, done = apply_action(ws, reply)
        transcript.append({"action": reply, "observation": obs, "finish_reason": u.get("finish_reason"),
                           "completion_tokens": u.get("completion_tokens")})
        msgs += [{"role": "assistant", "content": reply}, {"role": "user", "content": "Observation:\n" + obs}]
        if done:
            break
    g = grade(task, ws.files)
    return {"task_id": task.task_id, "template_id": task.template_id, "heldout_success": ws.submitted and g["success"],
            "graded_anyway": g["success"], "n_pass": g["n_pass"], "submitted": ws.submitted, "turns": len(transcript),
            "runs_used": ws.runs_used, "api_error": error, "usage": usage, "transcript": transcript,
            "final_files": ws.files}


def compare(a_path, b_path):
    load = lambda p: {r["task_id"]: r for r in map(json.loads, open(p)) if not r.get("api_error")}  # noqa: E731
    A, B = load(a_path), load(b_path)
    keys = sorted(set(A) & set(B))
    fields = ("heldout_success", "graded_anyway", "submitted")
    conv = lambda d: {k: (d[k]["template_id"], *(bool(d[k][f]) for f in fields)) for k in keys}  # noqa: E731
    a, b = conv(A), conv(B)
    for name, d, raw in (("A", a, A), ("B", b, B)):
        n = len(keys)
        rs = [raw[k] for k in keys]
        lt = sum(t.get("finish_reason") == "length" for r in rs for t in r["transcript"])
        nt = sum(len(r["transcript"]) for r in rs)
        print(f"{name}: n={n} success={100 * sum(d[k][1] for k in keys) / n:.1f} "
              f"graded_anyway={100 * sum(d[k][2] for k in keys) / n:.1f} submitted={100 * sum(d[k][3] for k in keys) / n:.1f} "
              f"turns/ep={nt / n:.2f} length_turns={lt}/{nt} "
              f"compl_tok/ep={sum(r['usage']['completion_tokens'] for r in rs) / n:.0f} "
              f"prompt_tok/ep={sum(r['usage']['prompt_tokens'] for r in rs) / n:.0f}")
    for i, f in enumerate(fields, 1):
        m, lo, hi = paired_ci(a, b, keys, i)
        print(f"B-A {f:15s} {m:+.1f} [{lo:+.1f}, {hi:+.1f}]")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tasks", default=str(ROOT / "data" / "pyfix" / "eval.jsonl"))
    ap.add_argument("--out", default=str(ROOT / "runs" / "pyfix"))
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--max-turns", type=int, default=10)
    ap.add_argument("--max-runs", type=int, default=8)
    ap.add_argument("--max-tokens", type=int, default=4096)
    ap.add_argument("--temperature", type=float, default=0.0)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--compare", nargs=2, metavar=("A", "B"))
    a = ap.parse_args()
    if a.compare:
        return compare(*a.compare)
    a.base_url, a.api_key, a.model = os.environ["EVAL_BASE_URL"], os.environ.get("EVAL_API_KEY", "none"), os.environ["EVAL_MODEL"]
    tasks = read_tasks(a.tasks)[: a.limit or None]
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    rec_path = out / "records.jsonl"
    done = set()
    if a.resume and rec_path.exists():
        keep = [l for l in rec_path.read_text().splitlines() if l.strip() and not json.loads(l).get("api_error")]
        rec_path.write_text("".join(l + "\n" for l in keep))
        done = {json.loads(l)["task_id"] for l in keep}
    todo = [t for t in tasks if t.task_id not in done]
    with open(rec_path, "a" if a.resume else "w") as f, ThreadPoolExecutor(a.workers) as pool:
        for rec in pool.map(lambda t: run_episode(t, a), todo):
            f.write(json.dumps(rec) + "\n")
            f.flush()
            print(f"{rec['task_id']} success={rec['heldout_success']} anyway={rec['graded_anyway']} "
                  f"submitted={rec['submitted']} turns={rec['turns']}" + (f" API_ERROR={rec['api_error']}" if rec["api_error"] else ""),
                  flush=True)


if __name__ == "__main__":
    main()
