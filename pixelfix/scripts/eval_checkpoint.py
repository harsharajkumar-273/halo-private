"""Evaluate a model (any OpenAI-compatible endpoint: vLLM, OpenRouter, Nebius) on PixelFix tasks.

Milestone 1 (before any RL): compare observation modes on the base model.
    PIXELFIX_CHANNEL=chrome EVAL_BASE_URL=... EVAL_API_KEY=... EVAL_MODEL=... \
        .venv/bin/python scripts/eval_checkpoint.py --tasks data/bench/eval.jsonl --modes source render

Modes: source (no rendering), render (structured layout text, the training observation),
screenshot (render returns a PNG; inference-only study, needs a vision model).
--limit N takes N tasks round-robin across templates; --resume skips (mode, task) pairs already in
records.jsonl, so a long run that dies can be restarted without paying for finished episodes.

Success is graded on the HELD-OUT conditions (main metric: fix AND preservation); train-condition
success is reported too, so the train-minus-held-out gap is visible. CIs bootstrap over templates.
"""

import argparse
import base64
import json
import os
import random
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
import urllib.error
import urllib.request
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from pixelfix.audit import audit  # noqa: E402
from pixelfix.protocol import apply_action, system_prompt, task_prompt  # noqa: E402
from pixelfix.render_server import make_renderer  # noqa: E402
from pixelfix.tasks import read_jsonl  # noqa: E402
from pixelfix.workspace import HELDOUT_AXES, Workspace, axis_success, grade  # noqa: E402


def message_text(msg: dict) -> str:
    """Reply text the environment parses. Some servers (gpt-oss on Nebius) return the model's tool call in
    the structured `tool_calls` field with empty content, sometimes namespaced ("repo_browser.list_files");
    the first such call is rewritten as the <tool>{...}</tool> text every other model writes."""
    text = msg.get("content") or ""
    calls = msg.get("tool_calls") or []
    if calls and "<tool>" not in text:
        fn = calls[0].get("function") or {}
        name = str(fn.get("name") or "").rsplit(".", 1)[-1]
        raw = fn.get("arguments")
        try:
            args = json.loads(raw) if isinstance(raw, str) and raw.strip() else (raw or {})
        except json.JSONDecodeError:
            args = {}
        text += "<tool>" + json.dumps({"name": name, "args": args if isinstance(args, dict) else {}}) + "</tool>"
    return text


def chat(messages, model, base_url, api_key, max_tokens, temperature, retries=5, top_p=None, seed=None):
    payload = {"model": model, "messages": messages, "max_tokens": max_tokens, "temperature": temperature}
    if top_p is not None:
        payload["top_p"] = top_p
    if seed is not None:
        payload["seed"] = seed
    # EVAL_EXTRA_BODY: JSON merged into every request, e.g. OpenRouter provider pinning so all runs hit
    # the same backend: {"provider": {"order": ["<provider>"], "allow_fallbacks": false}}
    payload.update(json.loads(os.environ.get("EVAL_EXTRA_BODY") or "{}"))
    body = json.dumps(payload).encode()
    req = urllib.request.Request(base_url.rstrip("/") + "/chat/completions", data=body,
                                 headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"})
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                data = json.loads(r.read())
                return message_text(data["choices"][0]["message"]), data.get("usage") or {}
        except urllib.error.HTTPError as e:
            if e.code not in (408, 409, 429, 500, 502, 503, 504) or attempt == retries - 1:
                raise
        except (urllib.error.URLError, TimeoutError):
            if attempt == retries - 1:
                raise
        time.sleep(min(60, 2 ** attempt * 3))
    raise RuntimeError("unreachable")


def _user_message(text: str, images: list[bytes]) -> dict:
    if not images:
        return {"role": "user", "content": text}
    parts = [{"type": "text", "text": text}]
    parts += [{"type": "image_url", "image_url": {"url": "data:image/png;base64," + base64.b64encode(b).decode()}}
              for b in images]
    return {"role": "user", "content": parts}


def run_episode(task, renderer, mode, args):
    ws = Workspace.create(task, renderer, max_renders=args.max_renders, allow_render=(mode != "source"),
                          render_mode="image" if mode == "screenshot" else "text")
    msgs = [{"role": "system", "content": system_prompt(ws)}, {"role": "user", "content": task_prompt(ws)}]
    transcript, error = [], None
    usage = {"prompt_tokens": 0, "completion_tokens": 0}
    cost = 0.0
    for _ in range(args.max_turns):
        try:
            reply, u = chat(msgs, args.model, args.base_url, args.api_key, args.max_tokens, args.temperature,
                            top_p=args.top_p, seed=None if args.seed is None else args.seed * 100003 + len(transcript))
            for k in usage:
                usage[k] += int(u.get(k) or 0)
            cost += float(u.get("cost") or 0)  # OpenRouter reports $ per call
        except Exception as e:  # API failure: record it, grade what exists (unsubmitted = failure)
            error = f"{type(e).__name__}: {e}"[:300]
            break
        obs, done = apply_action(ws, reply)
        images, ws.pending_images = ws.pending_images, []
        transcript.append({"action": reply, "observation": obs, "images": len(images)})
        msgs += [{"role": "assistant", "content": reply}, _user_message("Observation:\n" + obs, images)]
        if done:
            break
    train = grade(ws, task.conditions["fixed"])
    held = grade(ws, task.conditions["eval"], by_condition=True)
    pool = grade(ws, task.conditions["pool"]) if args.grade_pool else {}
    axes = axis_success(task, held.pop("by_condition"))
    return {"task_id": task.task_id, "template_id": task.template_id, "bug_class": task.bug_class, "mode": mode,
            "mutation": task.mutation, "report": task.report, "report_condition": task.report_condition,
            "train_success": train["success"], "heldout_success": held["success"],
            "pool_success": pool.get("success"),  # the sampled reward's pool (None unless --grade-pool)
            **{f"heldout_{a}": axes.get(a) for a in HELDOUT_AXES},  # None = axis not probed for this task
            "train_fix": train.get("fix_pass", False), "heldout_fix": held.get("fix_pass", False),
            "heldout_preservation": held.get("preservation_pass", False),
            "heldout_reward": held.get("reward", 0.0), "essential_fail": held.get("essential_fail", False),
            "audit": audit(task.original_files, ws.files, task.report_condition),
            "renders_used": ws.renders_used, "submitted": ws.submitted, "turns": len(transcript),
            "api_error": error, "usage": usage, "cost_usd": cost, "transcript": transcript, "final_files": ws.files,
            "original_files": task.original_files, "mutated_files": task.files}


def stratified(tasks, limit):
    """Round-robin across templates so a small --limit still covers many source pages."""
    if not limit:
        return tasks
    by_t = defaultdict(list)
    for t in tasks:
        by_t[t.template_id].append(t)
    out, i = [], 0
    while len(out) < limit and any(i < len(v) for v in by_t.values()):
        out += [v[i] for _, v in sorted(by_t.items()) if i < len(v)]
        i += 1
    return out[:limit]


def bootstrap_by_template(records, key, n=2000, seed=0):
    by_t = defaultdict(list)
    for r in records:
        if r.get(key) is not None:  # skip tasks where this quantity is undefined (e.g. no toggle -> no state axis)
            by_t[r["template_id"]].append(float(r[key]))
    temps = sorted(by_t)
    if not temps:
        return {"mean": 0.0, "lo": 0.0, "hi": 0.0, "templates": 0}
    mean = sum(sum(v) for v in by_t.values()) / sum(len(v) for v in by_t.values())
    rng, stats = random.Random(seed), []
    for _ in range(n):
        pick = [by_t[rng.choice(temps)] for _ in temps]
        vals = [x for v in pick for x in v]
        stats.append(sum(vals) / len(vals))
    stats.sort()
    return {"mean": mean, "lo": stats[int(0.025 * n)], "hi": stats[int(0.975 * n)], "templates": len(temps),
            "tasks": len(records)}


def summarize(records):
    keys = ("heldout_success", "train_success", "heldout_fix", "heldout_preservation", "essential_fail")
    out = {}
    for mode in sorted({r["mode"] for r in records}):
        rs = [r for r in records if r["mode"] == mode]
        m = {k: bootstrap_by_template(rs, k) for k in keys}
        m["train_minus_heldout"] = m["train_success"]["mean"] - m["heldout_success"]["mean"]
        m["heldout_by_axis"] = {a: bootstrap_by_template(rs, f"heldout_{a}") for a in HELDOUT_AXES}
        if any(r.get("pool_success") is not None for r in rs):
            m["pool_success"] = bootstrap_by_template(rs, "pool_success")
        m["by_class"] = {c: bootstrap_by_template([r for r in rs if r["bug_class"] == c], "heldout_success")
                         for c in sorted({r["bug_class"] for r in rs})}
        m["audit_flags"] = {f: sum(bool(r["audit"].get(f)) for r in rs) for f in sorted({f for r in rs for f in r["audit"]})}
        m["api_errors"] = sum(bool(r.get("api_error")) for r in rs)
        m["submitted"] = sum(bool(r["submitted"]) for r in rs)
        m["tokens"] = {k: sum((r.get("usage") or {}).get(k, 0) for r in rs) for k in ("prompt_tokens", "completion_tokens")}
        m["cost_usd"] = sum(r.get("cost_usd") or 0 for r in rs)
        m["tokens_per_episode"] = {k: v / max(1, len(rs)) for k, v in m["tokens"].items()}
        out[mode] = m
    if "source" in out and "render" in out:  # Milestone 1 gate: paired difference, bootstrapped by template
        out["render_minus_source"] = paired_diff(records, "render", "source")
    return out


def paired_diff(records, a, b, key="heldout_success", n=2000, seed=0):
    pa = {r["task_id"]: (r["template_id"], float(r[key])) for r in records if r["mode"] == a}
    pb = {r["task_id"]: float(r[key]) for r in records if r["mode"] == b}
    by_t = defaultdict(list)
    for tid, (tmpl, v) in pa.items():
        if tid in pb:
            by_t[tmpl].append(v - pb[tid])
    temps = sorted(by_t)
    if not temps:
        return {}
    allv = [x for v in by_t.values() for x in v]
    rng, stats = random.Random(seed), []
    for _ in range(n):
        vals = [x for t in (rng.choice(temps) for _ in temps) for x in by_t[t]]
        stats.append(sum(vals) / len(vals))
    stats.sort()
    return {"mean": sum(allv) / len(allv), "lo": stats[int(0.025 * n)], "hi": stats[int(0.975 * n)],
            "templates": len(temps), "pairs": len(allv)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tasks", default=str(ROOT / "data" / "bench" / "eval.jsonl"))
    ap.add_argument("--modes", nargs="+", default=["source", "render"], choices=["source", "render", "screenshot"])
    ap.add_argument("--out", default=str(ROOT / "runs" / "eval"))
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--max-turns", type=int, default=12)
    ap.add_argument("--max-renders", type=int, default=8)
    ap.add_argument("--max-tokens", type=int, default=4096)
    ap.add_argument("--temperature", type=float, default=0.0)
    ap.add_argument("--top-p", type=float, default=None)
    ap.add_argument("--seed", type=int, default=None, help="sampling seed sent to the server (per run; varied per turn)")
    ap.add_argument("--workers", type=int, default=1, help="parallel episodes (one browser each)")
    ap.add_argument("--grade-pool", action="store_true",
                    help="also grade on the sampled reward's pool conditions (for RL-sampled checkpoints)")
    a = ap.parse_args()
    a.base_url, a.api_key, a.model = os.environ["EVAL_BASE_URL"], os.environ.get("EVAL_API_KEY", "none"), os.environ["EVAL_MODEL"]
    tasks = stratified(read_jsonl(Path(a.tasks)), a.limit)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    rec_path = out / "records.jsonl"
    records = []
    if a.resume and rec_path.exists():
        records = [json.loads(l) for l in rec_path.read_text().splitlines() if l.strip()]
        records = [r for r in records if not r.get("api_error")]  # retry episodes the API broke
        rec_path.write_text("".join(json.dumps(r) + "\n" for r in records))
    done = {(r["mode"], r["task_id"]) for r in records}
    todo = [(mode, t) for mode in a.modes for t in tasks if (mode, t.task_id) not in done]
    local, renderers, lock = threading.local(), [], threading.Lock()

    def worker(job):
        mode, t = job
        if not hasattr(local, "r"):  # one browser per worker thread (renders are serialised per browser)
            local.r = make_renderer()
            with lock:
                renderers.append(local.r)
        try:
            return run_episode(t, local.r, mode, a)
        except Exception as e:  # infrastructure failure (browser): record it, keep the run going; --resume retries it
            try:
                local.r.close()
            except Exception:
                pass
            local.r = make_renderer()
            with lock:
                renderers.append(local.r)
            return {"task_id": t.task_id, "template_id": t.template_id, "bug_class": t.bug_class, "mode": mode,
                    "train_success": False, "heldout_success": False, "api_error": f"infra: {type(e).__name__}: {e}"[:300],
                    "usage": {}, "cost_usd": 0.0, "transcript": [], "renders_used": 0}

    with open(rec_path, "a" if a.resume else "w") as f, ThreadPoolExecutor(max_workers=a.workers) as pool:
        try:
            for rec in pool.map(worker, todo):
                records.append(rec)
                f.write(json.dumps(rec) + "\n")
                f.flush()
                print(f"{rec['mode']} {rec['task_id']} train={rec['train_success']} heldout={rec['heldout_success']}"
                      + (f" API_ERROR={rec['api_error']}" if rec["api_error"] else ""), flush=True)
        finally:
            for r in renderers:
                r.close()
    summary = {"model": a.model, "extra_body": json.loads(os.environ.get("EVAL_EXTRA_BODY") or "{}"),
               "sampling": {"temperature": a.temperature, "top_p": a.top_p, "seed": a.seed, "max_tokens": a.max_tokens}, "tasks_file": a.tasks, "n_tasks": len(tasks), "by_mode": summarize(records)}
    (out / "summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
