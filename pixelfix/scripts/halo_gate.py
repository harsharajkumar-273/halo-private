"""Halo gate: run INSIDE `whitehalo shell` before any GRPO launch. No training, no GPU work, no network.

    cd /opt/pixelfix && PYTHONPATH=/opt/pixelfix python scripts/halo_gate.py --out runs/gate

Answers what the public docs leave open, and checks PixelFix end to end against the real Halo image:
  G0 versions        python / halo / torch / vllm / GPUs
  G1 api             EnvironmentBase, StepOutcome, EpisodeGrade, Message, registry: import paths + signatures,
                     and how a text-protocol reference env appends its "Observation:" turn
  G2 recipes         Gemma 4 environmental-GRPO recipes, the template YAML, LoRA/dataset config field names
  G3 browser         Playwright + Chromium inside the image; ms per layout snapshot
  G4 episode         PixelFixEnvironment reset -> render -> write (oracle repair) -> submit -> grade -> metrics,
                     plus a destructive repair that must be capped; registry contains "pixelfix"
  G5 grading cost    seconds to grade one episode on the fixed / sampled / held-out condition sets
  G6 judge eval      the one-command scorer (scripts/score.py), cold, against a mock model: must pass, timed
Writes <out>/gate_report.json and <out>/gate_report.md. Paste gate_report.md back to Claude.
"""

import argparse
import importlib
import inspect
import json
import os
import platform
import re
import subprocess
import sys
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

REPORT: dict = {}


def src_text(module: str) -> str:
    try:
        return inspect.getsource(importlib.import_module(module))
    except Exception:
        return ""


def section(name):
    def deco(fn):
        def run(*a, **k):
            t0 = time.time()
            try:
                out = fn(*a, **k) or {}
                ok = out.pop("_ok", True)
            except Exception as e:
                out, ok = {"error": f"{type(e).__name__}: {e}", "traceback": traceback.format_exc()[-3000:]}, False
            out["ok"], out["seconds"] = ok, round(time.time() - t0, 2)
            REPORT[name] = out
            print(f"[{'PASS' if ok else 'FAIL'}] {name} ({out['seconds']}s)" + (f": {out.get('error', '')}" if not ok else ""),
                  flush=True)
            return out
        return run
    return deco


def sig(obj):
    try:
        return str(inspect.signature(obj))
    except (TypeError, ValueError):
        return "?"


def src(obj, limit=60):
    try:
        lines = inspect.getsource(obj).splitlines()
        return "\n".join(lines[:limit]) + ("\n..." if len(lines) > limit else "")
    except (OSError, TypeError):
        return "?"


def halo_root():
    import halo
    return Path(halo.__file__).resolve().parent


def repo_root():
    for c in (Path.cwd(), Path("/workspace"), halo_root().parent):
        if (c / "examples").is_dir():
            return c
    return None


@section("G0_versions")
def g0():
    out = {"python": sys.version.split()[0], "platform": platform.platform()}
    for mod in ("halo", "torch", "vllm", "sglang", "transformers", "peft", "ray", "playwright"):
        try:
            m = importlib.import_module(mod)
            out[mod] = getattr(m, "__version__", "installed")
        except Exception as e:
            out[mod] = f"missing ({type(e).__name__})"
    try:
        from importlib.metadata import version
        out["halo_dist"] = version("halo")
    except Exception:
        pass
    try:
        import torch
        out["gpus"] = [torch.cuda.get_device_name(i) for i in range(torch.cuda.device_count())]
    except Exception:
        out["gpus"] = "unknown"
    out["_ok"] = not str(out["halo"]).startswith("missing")
    return out


@section("G1_api")
def g1():
    out = {}
    paths = {"EnvironmentBase": "halo.environments.environment_base",
             "StepOutcome": "halo.environments.episodes.messages",
             "Message": "halo.environments.episodes.messages",
             "EpisodeGrade": "halo.environments.episodes.episode_scoring",
             "register_environment": "halo.environments.registry"}
    objs = {}
    for name, mod in paths.items():
        try:
            objs[name] = getattr(importlib.import_module(mod), name)
            out[f"import:{name}"] = f"ok from {mod}"
        except Exception as e:
            out[f"import:{name}"] = f"FAILED: {type(e).__name__}: {e}"
    eb = objs.get("EnvironmentBase")
    if eb is not None:
        for m in ("__init__", "_init_trajectory", "reset", "step", "_reset_single", "_step_single",
                  "_grade_episode", "rollout_metrics", "_release_episode", "observation_view"):
            if hasattr(eb, m):
                out[f"sig:EnvironmentBase.{m}"] = sig(getattr(eb, m))
        out["src:EnvironmentBase._init_trajectory"] = src(getattr(eb, "_init_trajectory", None), 80)
        out["src:EnvironmentBase.step"] = src(getattr(eb, "step", None), 80)
    for name in ("StepOutcome", "EpisodeGrade", "Message"):
        o = objs.get(name)
        if o is not None:
            out[f"sig:{name}"] = sig(o)
            out[f"members:{name}"] = [m for m in dir(o) if not m.startswith("__")][:60]
    # how do Halo's own text-protocol environments append the observation turn?
    hits = []
    for p in (halo_root() / "environments").rglob("*.py"):
        t = p.read_text(errors="ignore")
        for m in re.finditer(r"Observation", t):
            line = t.count("\n", 0, m.start())
            lines = t.splitlines()
            hits.append(f"--- {p.relative_to(halo_root().parent)}:{line + 1}\n" + "\n".join(lines[max(0, line - 6): line + 8]))
            break
        if len(hits) >= 4:
            break
    out["observation_append_examples"] = hits
    # which keys does Halo put in / read from the per-episode `context`? (sampled-reward group seed)
    keys = {}
    for p in halo_root().rglob("*.py"):
        t = p.read_text(errors="ignore")
        for k in re.findall(r"context(?:\[|\.get\()\s*[\"'](\w+)[\"']", t):
            keys.setdefault(k, set()).add(str(p.relative_to(halo_root().parent)))
    out["context_keys"] = {k: sorted(v)[:3] for k, v in sorted(keys.items())}
    # The sampled reward's draw index travels in the dataset (pf_draw); check that Halo still passes the row's
    # columns as the episode context, and that our Halo dataset rows carry pf_draw.
    from pixelfix.halo_env import GROUP_KEYS
    out["group_keys_found"] = [k for k in GROUP_KEYS if k in keys]
    trainer_src = ""
    try:
        tr = importlib.import_module("halo.trainers.grpo.environmental.trainer")
        trainer_src = inspect.getsource(tr)
    except Exception as e:
        out["trainer_source_error"] = repr(e)
    out["context_is_row_columns"] = 'k != "prompt"' in trainer_src
    rows = []
    for cand in ("data/train_mix/halo_train.jsonl", "data/bench/halo_smoke.jsonl", "data/bench/halo_train.jsonl"):
        p = ROOT / cand
        if p.exists():
            rows = [json.loads(l) for l in p.read_text().splitlines()[:50] if l.strip()]
            out["dataset_checked"] = cand
            break
    out["dataset_has_pf_draw"] = bool(rows) and all("pf_draw" in r for r in rows)
    # Halo's process_dataset keeps only prompt, answer and context_fields; every other column is dropped
    # before the trainer builds contexts. So pf_draw reaches the env only if each config lists it.
    import yaml
    cfgs = sorted((ROOT / "configs").glob("*.yaml"))
    out["configs_carry_pf_draw"] = {c.name: "pf_draw" in (yaml.safe_load(c.read_text()).get("context_fields") or [])
                                    for c in cfgs}
    out["context_fields_supported"] = "context_fields" in src_text("scripts.training.grpo.environmental")
    carried = bool(cfgs) and all(out["configs_carry_pf_draw"].values()) and out["context_fields_supported"]
    if not (out["context_is_row_columns"] and out["dataset_has_pf_draw"] and carried):
        out["error"] = ("sampled-reward draw index unavailable: Halo no longer passes row columns as context, or the "
                        "Halo dataset rows lack pf_draw (rebuild with scripts/make_train_mix.py), or a config does not list "
                        "pf_draw in context_fields (Halo drops unlisted columns).")
    if eb is not None:
        out["src:EnvironmentBase.reset"] = src(getattr(eb, "reset", None), 80)
    reg = importlib.import_module("halo.environments.registry")
    out["registry_members"] = [m for m in dir(reg) if not m.startswith("__")]
    out["_ok"] = (all(str(v).startswith("ok") for k, v in out.items() if k.startswith("import:"))
                  and out["context_is_row_columns"] and out["dataset_has_pf_draw"] and carried)
    return out


@section("G2_recipes")
def g2():
    out = {}
    root = repo_root()
    out["repo_root"] = str(root)
    if root is None:
        out["_ok"] = False
        out["error"] = "examples/ not found (run from the Halo checkout / /workspace)"
        return out
    env_dir = root / "examples" / "grpo" / "environmental"
    out["environmental_recipe_dirs"] = sorted(str(p.relative_to(env_dir)) for p in env_dir.glob("*/*") if p.is_dir())
    out["gemma_recipes"] = sorted(str(p.relative_to(root)) for p in env_dir.rglob("*.yaml") if "gemma" in str(p).lower())
    out["all_gemma_yaml"] = sorted(str(p.relative_to(root)) for p in (root / "examples").rglob("*.yaml")
                                   if "gemma" in str(p).lower())[:40]
    tpl = env_dir / "environmental-grpo-template.yaml"
    out["template_yaml"] = tpl.read_text()[:12000] if tpl.exists() else "missing"
    if out["gemma_recipes"]:
        out["first_gemma_recipe"] = (root / out["gemma_recipes"][0]).read_text()[:8000]
    # config field names (LoRA / dataset) from Halo's argument dataclasses
    fields = set()
    for p in halo_root().rglob("*.py"):
        t = p.read_text(errors="ignore")
        if "dataclass" in t and ("lora" in t.lower() or "prompt_field" in t):
            fields.update(re.findall(r"^\s+((?:use_)?(?:lora|peft)\w*|prompt_field|answer_field|context_fields|dataset\w*)\s*:",
                                     t, flags=re.M | re.I))
    out["config_fields_lora_dataset"] = sorted(fields)
    out["_ok"] = bool(out["gemma_recipes"] or out["all_gemma_yaml"])
    return out


@section("G3_browser")
def g3(n=20):
    from pixelfix.render_server import make_renderer
    from pixelfix.tasks import read_jsonl
    from pixelfix import conditions as C
    task = read_jsonl(ROOT / "data" / "bench" / "train.jsonl")[0]
    out = {"channel": os.environ.get("PIXELFIX_CHANNEL", "bundled chromium"),
           "backend": "remote " + os.environ["PIXELFIX_RENDER_URL"] if os.environ.get("PIXELFIX_RENDER_URL") else "local"}
    with make_renderer() as r:
        t0 = time.time()
        for i in range(n):
            r.snapshot(task.files, C.Condition(375 + 10 * i), task.long_text, task.toggles)
        out["ms_per_snapshot"] = round(1000 * (time.time() - t0) / n, 1)
        png = r.screenshot(task.files, C.Condition(375), task.long_text, task.toggles)
        out["screenshot_bytes"] = len(png)
    return out


@section("G4_episode")
def g4():
    from pixelfix import halo_env
    from pixelfix.tasks import read_jsonl
    out = {"halo_available": halo_env._HALO_AVAILABLE}
    task = read_jsonl(ROOT / "data" / "bench" / "train.jsonl")[0]
    row = json.dumps(task.to_row())
    env = halo_env.PixelFixEnvironment(reward_regime="fixed", allow_render=True, max_renders=8, log_heldout=True)

    def call(name, **args):
        return f"<tool>{json.dumps({'name': name, 'args': args})}</tool>"

    def episode(actions):
        traj = env._reset_single(task.prompt, {"answer": row, "prompt": task.prompt})
        steps = []
        for a in actions:
            so = env._step_single(traj, a, {"answer": row})
            traj = so.trajectory
            steps.append({"done": so.done, "reward": so.reward})
            if so.done:
                break
        g = env._grade_episode(traj, {"answer": row})
        metrics = env.rollout_metrics(traj)
        msgs = getattr(traj, "messages", [])
        return {"grade": repr(g), "steps": steps, "n_messages": len(msgs),
                "last_message": repr(msgs[-1])[:300] if msgs else None,
                "first_messages_roles": [getattr(m, "role", "?") for m in msgs[:4]],
                "metrics_keys": sorted(metrics)[:40], "train_reward": metrics.get("train/reward"),
                "heldout_success": metrics.get("heldout/success")}

    out["oracle"] = episode([call("render", width=375), call("run_checks"),
                             call("write_file", path="styles.css", content=task.original_files["styles.css"]),
                             call("submit", message="restored")])
    out["destructive"] = episode([call("write_file", path="styles.css",
                                       content=task.files["styles.css"] + "\n[data-pf-id]{display:none}\n"),
                                  call("submit", message="hid it")])
    try:
        reg = importlib.import_module("halo.environments.registry")
        names = [n for n in dir(reg) if "regist" in n.lower() or "env" in n.lower()]
        found = None
        for n in names:
            v = getattr(reg, n)
            if isinstance(v, dict) and "pixelfix" in v:
                found = n
        out["registry_has_pixelfix"] = found or f"not found in dicts of {names}"
    except Exception as e:
        out["registry_has_pixelfix"] = f"error: {e}"
    out["_ok"] = (out["oracle"]["train_reward"] == 1.0 and out["oracle"]["heldout_success"] == 1.0
                  and (out["destructive"]["train_reward"] or 0) <= 0.2)
    return out


@section("G5_grading_cost")
def g5():
    from pixelfix.render_server import make_renderer
    from pixelfix.tasks import read_jsonl
    from pixelfix.workspace import Workspace, grade, reward_keys
    task = read_jsonl(ROOT / "data" / "bench" / "train.jsonl")[0]
    out = {}
    with make_renderer() as r:
        ws = Workspace.create(task, r)
        ws.files = dict(task.original_files)
        ws.submitted = True
        for name, keys in (("fixed", task.conditions["fixed"]), ("sampled", reward_keys(task, "sampled", 0)),
                           ("heldout", task.conditions["eval"])):
            t0 = time.time()
            grade(ws, keys)
            out[f"{name}_conditions"] = len(keys)
            out[f"{name}_seconds"] = round(time.time() - t0, 2)
    return out


def write_md(path: Path):
    lines = ["# PixelFix Halo gate report", ""]
    for name, res in REPORT.items():
        lines.append(f"## {name}: {'PASS' if res.get('ok') else 'FAIL'} ({res.get('seconds')}s)")
        for k, v in res.items():
            if k in ("ok", "seconds"):
                continue
            if isinstance(v, (dict, list)):
                v = json.dumps(v, indent=1)
            v = str(v)
            lines.append(f"- **{k}**:" + (f"\n```\n{v}\n```" if "\n" in v or len(v) > 120 else f" {v}"))
        lines.append("")
    path.write_text("\n".join(lines))


@section("G6_judge_eval")
def g6():
    """The judges' one-command eval, cold, inside this image: mock oracle server + scripts/score.py on 6
    tasks x 3 seeds. Must reach 100% held-out and finish well inside the 30-minute setup limit."""
    import socket
    import tempfile
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    mock = subprocess.Popen([sys.executable, str(ROOT / "scripts" / "mock_model.py"), "--policy", "oracle",
                             "--port", str(port)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    t0 = time.time()
    try:
        time.sleep(3)
        outdir = Path(tempfile.mkdtemp()) / "score"
        r = subprocess.run([sys.executable, str(ROOT / "scripts" / "score.py"), "--base-url", f"http://127.0.0.1:{port}/v1",
                            "--model", "mock-oracle", "--out", str(outdir), "--limit", "6", "--workers", "3", "--quiet"],
                           capture_output=True, text=True, timeout=1800)
        res = json.loads((outdir / "score.json").read_text()) if (outdir / "score.json").exists() else {}
    finally:
        mock.terminate()
    out = {"seconds_for_6_tasks_x_3_seeds": round(time.time() - t0, 1), "heldout_success": res.get("heldout_success"),
           "stderr_tail": r.stderr[-1500:]}
    out["_ok"] = r.returncode == 0 and res.get("heldout_success") == 1.0
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "runs" / "gate"))
    ap.add_argument("--skip", nargs="*", default=[], help="e.g. G3_browser G4_episode")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for fn, name in ((g0, "G0_versions"), (g1, "G1_api"), (g2, "G2_recipes"), (g3, "G3_browser"),
                     (g4, "G4_episode"), (g5, "G5_grading_cost"), (g6, "G6_judge_eval")):
        if name not in a.skip:
            fn()
    try:
        REPORT["nvidia_smi"] = {"ok": True, "seconds": 0,
                                "out": subprocess.run(["nvidia-smi", "-L"], capture_output=True, text=True).stdout}
    except Exception:
        pass
    (out / "gate_report.json").write_text(json.dumps(REPORT, indent=2))
    write_md(out / "gate_report.md")
    print(f"\nwrote {out / 'gate_report.md'} -- paste it back to Claude")
    sys.exit(0 if all(r.get("ok") for r in REPORT.values()) else 1)


if __name__ == "__main__":
    main()
