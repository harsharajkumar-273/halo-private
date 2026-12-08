"""Held-out PixelFix eval on Hugging Face Jobs (one GPU), the same procedure as modal_halo.eval_model.

Runs inside Halo's vLLM image (public.ecr.aws/whitecircle/halo:vllm-0.32.0-1.3.0). It fetches this repo,
optionally merges a LoRA adapter from a private HF model repo, serves the model with vLLM using the training chat
template, runs scripts/eval_checkpoint.py on each set, and uploads results after every set to the code repo under
runs/hf/eval-<label>/<set>/ (records.jsonl + summary.json + logs).

Launch (from a machine with the hf CLI; HF_TOKEN needs read+write on the code repo and read on the adapter repo):

    hf jobs run --flavor h200 --timeout 3h --secrets HF_TOKEN public.ecr.aws/whitecircle/halo:vllm-0.32.0-1.3.0 \
      bash -c "$(cat deploy/hf_eval_entry.sh)" run --run-name base-low_cap1536 --extra-body '{"reasoning_effort":"low","thinking_token_budget":1536}'

Arguments (after the placeholder $0 word): --run-name NAME, --sets big,realworld,single, --adapter SUBFOLDER (in --adapter-repo),
--extra-body JSON merged into every request, --max-tokens N (reply budget per turn, default 4096),
--edit-mode write|patch (patch = search/replace edit_file instead of whole-file writes), --limit N, --workers N.
"""

import argparse
import json
import os
import subprocess
import sys
import time
import urllib.request

REPO = os.environ.get("PIXELFIX_REPO", "hrajkum/pixelfix-code")
MODEL = "google/gemma-4-26B-A4B-it"
# PIXELFIX_LOCAL=1 (the competition rerun, deploy/whitehalo/eval.sh): run from the checkout this file is in,
# write results to PIXELFIX_OUT (default /tmp/pixelfix-eval, outside the repository), upload nothing, and download
# only public files (the model, the eval data, a public adapter).
LOCAL = os.environ.get("PIXELFIX_LOCAL") == "1"
CODE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) if LOCAL else "/opt/pixelfix"
TEMPLATE = f"{CODE}/deploy/templates/gemma4-reasoning-effort.jinja"  # the template saved with the training checkpoints
EVAL_SETS = {"big": "data/big_bench/eval.jsonl", "realworld": "data/realworld/hard_bench/eval.jsonl",
             "single": "data/bench/eval.jsonl", "pyfix": "data/pyfix/eval.jsonl",
             "fresh": "data/fresh/seed7/eval.jsonl"}  # fresh: regenerated items, scripts/fresh_items.py --seed 7  # pyfix: scripts/eval_pyfix.py
# Same server env and flags as the Modal eval (modal_halo.VLLM_ENV / SERVE_ARGS), minus weight-sync settings.
VLLM_ENV = {"PYTHONPATH": "/opt/vllm_patches:/opt/nccl_compat", "VLLM_USE_V2_MODEL_RUNNER": "1",
            "VLLM_ENABLE_CUDA_COMPATIBILITY": "0", "VLLM_ENFORCE_STRICT_TOOL_CALLING": "0"}
SERVE_ARGS = ["--host", "127.0.0.1", "--port", "8000", "--served-model-name", "pixelfix", "--moe-backend", "triton",
              "--reasoning-parser", "gemma4", "--chat-template", TEMPLATE, "--dtype", "auto",
              "--enable-prefix-caching", "--max-model-len", "32768", "--gpu-memory-utilization", "0.9"]


def sh(cmd, **kw):
    print("$", " ".join(cmd), flush=True)
    return subprocess.run(cmd, **kw)


def upload(local_dir, label):
    if LOCAL:
        return
    from huggingface_hub import upload_folder
    for i in range(3):
        try:
            upload_folder(repo_id=REPO, folder_path=local_dir, path_in_repo=f"runs/hf/eval-{label}",
                          commit_message=f"hf eval {label}")
            return
        except Exception as e:  # a transient Hub error must not lose a finished set
            print("upload failed, retrying:", e, flush=True)
            time.sleep(20)


def merge_lora(adapter_dir, out_dir):
    """W += (alpha/r) * B @ A per LoRA module, shard by shard (same as modal_halo._merge_lora)."""
    import shutil
    import torch  # noqa: F401  (safetensors.torch needs it)
    from huggingface_hub import snapshot_download
    from safetensors.torch import load_file, save_file
    cfg = json.load(open(f"{adapter_dir}/adapter_config.json"))
    scale = cfg["lora_alpha"] / cfg["r"]
    base = snapshot_download(MODEL, revision=cfg.get("revision"),
                             allow_patterns=["*.json", "*.safetensors", "*.jinja", "*.model", "*.txt"])
    lora = load_file(f"{adapter_dir}/adapter_model.safetensors")
    pairs = {k.removeprefix("base_model.model.").split(".lora_A.")[0] + ".weight":
             (lora[k], lora[k.replace(".lora_A.", ".lora_B.")]) for k in lora if ".lora_A." in k}
    index = json.load(open(f"{base}/model.safetensors.index.json"))["weight_map"]
    missing = [w for w in pairs if w not in index]
    if missing:
        raise KeyError(f"{len(missing)} adapter modules have no base weight, e.g. {missing[:3]}")
    os.makedirs(out_dir, exist_ok=True)
    for f in os.listdir(base):
        if not f.endswith(".safetensors") and os.path.isfile(f"{base}/{f}"):
            shutil.copy(f"{base}/{f}", f"{out_dir}/{f}")
    merged = 0
    for shard in sorted(set(index.values())):
        t = load_file(f"{base}/{shard}")
        for name in t:
            if name in pairs:
                a, b = pairs[name]
                t[name] = (t[name].float() + (b.float() @ a.float()) * scale).to(t[name].dtype)
                merged += 1
        save_file(t, f"{out_dir}/{shard}", metadata={"format": "pt"})
    if merged != len(pairs):
        raise RuntimeError(f"merged {merged} of {len(pairs)} modules")
    print(f"merged {merged} LoRA modules (scale {scale})", flush=True)


def start_vllm(model, log_path):
    log = open(log_path, "w")
    proc = subprocess.Popen([sys.executable, "-c", "import sys; from vllm.entrypoints.cli.main import main; sys.argv[0]='vllm'; main()",
                             "serve", model, *SERVE_ARGS],
                            cwd="/tmp", env={**os.environ, **VLLM_ENV}, stdout=log, stderr=subprocess.STDOUT)
    for _ in range(240):  # up to 40 min (first weight download)
        if proc.poll() is not None:
            log.flush()
            print(open(log_path).read()[-6000:], flush=True)
            raise RuntimeError(f"vLLM exited with {proc.returncode}")
        try:
            urllib.request.urlopen("http://127.0.0.1:8000/health", timeout=5)
            print("vLLM ready", flush=True)
            return proc
        except Exception:
            time.sleep(10)
    raise TimeoutError("vLLM did not become healthy")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-name", dest="label", required=True)  # not --label: `hf jobs run` takes that as its own option
    ap.add_argument("--sets", default="big,realworld,single")
    ap.add_argument("--adapter", default="", help="subfolder of --adapter-repo holding adapter_model.safetensors")
    ap.add_argument("--adapter-repo", default="hrajkum/pixelfix-adapters")
    ap.add_argument("--adapter-path", default="", help="local adapter folder (relative to the checkout or absolute)")
    ap.add_argument("--extra-body", default="{}")
    ap.add_argument("--max-tokens", type=int, default=4096)
    ap.add_argument("--max-turns", type=int, default=10)
    ap.add_argument("--also", action="append", default=[],
                    help="NAME[@TURNS]=JSON: run another arm (its own --extra-body, optionally its own --max-turns) "
                         "concurrently against the same server")
    ap.add_argument("--edit-mode", default="write", choices=["write", "patch"])
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--score", action="store_true",
                    help="run scripts/score.py (the judged protocol: 3 seeds x 3 sets) instead of one pass per set")
    ap.add_argument("--reasoning", default="low-cap", choices=["low-cap", "default"], help="with --score")
    ap.add_argument("--baseline", default="", help="with --score: an earlier score dir to compare against")
    a = ap.parse_args()
    from huggingface_hub import snapshot_download
    if not LOCAL and os.environ.get("PIXELFIX_SKIP_FETCH") != "1":  # 1 = code already in CODE (job overlay)
        snapshot_download(REPO, local_dir=CODE, allow_patterns=[
            "pixelfix/*", "scripts/*", "deploy/templates/*", "data/split.json", "data/bench/*", "data/big_bench/*",
            "data/realworld/hard_bench/*", "data/templates/*", "data/big_templates/*"])
    model = MODEL
    if a.adapter_path:
        merge_lora(os.path.join(CODE, a.adapter_path), "/tmp/merged")
        model = "/tmp/merged"
    elif a.adapter:
        d = snapshot_download(a.adapter_repo, allow_patterns=[f"{a.adapter}/*"])
        merge_lora(f"{d}/{a.adapter}", "/tmp/merged")
        model = "/tmp/merged"
    out = os.path.join(os.environ.get("PIXELFIX_OUT", "/tmp/pixelfix-eval"), f"eval-{a.label}") if LOCAL else f"/tmp/eval-{a.label}"
    os.makedirs(out, exist_ok=True)
    json.dump(vars(a), open(f"{out}/job_args.json", "w"), indent=1)
    server = start_vllm(model, f"{out}/vllm.log")
    env = {**os.environ, "EVAL_BASE_URL": "http://127.0.0.1:8000/v1", "EVAL_MODEL": "pixelfix", "EVAL_API_KEY": "none",
           "PYTHONPATH": CODE, "EVAL_EXTRA_BODY": a.extra_body, "PIXELFIX_EDIT_MODE": a.edit_mode}
    try:
        if a.score:
            cmd = [sys.executable, "scripts/score.py", "--base-url", env["EVAL_BASE_URL"], "--model", "pixelfix",
                   "--sets", a.sets, "--reasoning", a.reasoning, "--out", f"{out}/score", "--workers", str(a.workers)]
            cmd += ["--baseline", a.baseline] if a.baseline else []
            cmd += ["--limit", str(a.limit)] if a.limit else []
            code = sh(cmd, cwd=CODE, env=env).returncode
            print(f"score: exit {code}; results in {out}/score/summary.md", flush=True)
            return
        arms = [(a.label, out, a.extra_body, a.max_turns)]
        for spec in a.also:
            name, body = spec.split("=", 1)
            name, _, turns = name.partition("@")
            arms.append((name, out.replace(f"eval-{a.label}", f"eval-{name}"), body, int(turns or a.max_turns)))
        for s in a.sets.split(","):
            procs = []
            for label, o, body, turns in arms:
                os.makedirs(o, exist_ok=True)
                if s == "pyfix":
                    cmd = [sys.executable, "scripts/eval_pyfix.py", "--tasks", EVAL_SETS[s], "--out", f"{o}/{s}",
                           "--workers", str(a.workers), "--max-turns", str(turns), "--max-tokens", str(a.max_tokens),
                           "--temperature", "0", "--resume"]
                else:
                    cmd = [sys.executable, "scripts/eval_checkpoint.py", "--tasks", EVAL_SETS[s], "--out", f"{o}/{s}",
                           "--workers", str(a.workers), "--modes", "render", "--max-turns", str(turns),
                           "--max-renders", "8", "--max-tokens", str(a.max_tokens), "--temperature", "0", "--resume"]
                if a.limit:
                    cmd += ["--limit", str(a.limit)]
                log = open(f"{o}/{s}.log", "w")
                print("$", " ".join(cmd), flush=True)
                procs.append((label, o, log, subprocess.Popen(cmd, cwd=CODE, env={**env, "EVAL_EXTRA_BODY": body},
                                                              stdout=log, stderr=subprocess.STDOUT)))
            pending = list(procs)
            while pending:  # upload each arm as soon as it finishes, not in launch order
                for item in list(pending):
                    label, o, log, p = item
                    if p.poll() is None:
                        continue
                    pending.remove(item)
                    log.close()
                    print(f"{label} {s}: exit {p.returncode}\n" + open(f"{o}/{s}.log").read()[-1500:], flush=True)
                    upload(o, label)
                time.sleep(15)
    finally:
        server.terminate()
        upload(out, a.label)
        for spec in a.also:
            name = spec.split("=", 1)[0].partition("@")[0]
            o = out.replace(f"eval-{a.label}", f"eval-{name}")
            if os.path.isdir(o):
                upload(o, name)


if __name__ == "__main__":
    main()
