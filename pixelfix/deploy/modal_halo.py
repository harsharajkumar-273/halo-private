"""PixelFix GRPO on Modal: Halo's trainer and its vLLM rollout server in ONE container.

Why one container: Halo pushes the (LoRA-merged) policy to vLLM over NCCL, so trainer and server need a
direct GPU link; for vLLM it loads adapters only from a shared directory, and Gemma is pushed as merged
weights anyway. HF Jobs and separate Modal containers give no such link. The image starts from Halo's
trainer image and copies the vLLM server's Python packages and Halo's server patches from Halo's vLLM image
into /opt/vllm_site (both images keep packages at /usr/local/lib/python3.12/dist-packages, with different
torch builds), so only the server process puts that folder first on its path. GPU 0 trains, GPU 1 serves.

    .venv/bin/modal token new                                   # once, in a browser
    .venv/bin/modal secret create pixelfix-hf HF_TOKEN=<token with read+write on hrajkum/pixelfix-code>
    .venv/bin/modal run deploy/modal_halo.py::check_image       # CPU only: build + import checks
    .venv/bin/modal run deploy/modal_halo.py::smoke             # 2x H200: vLLM up + 2 GRPO steps
    .venv/bin/modal run deploy/modal_halo.py::train --config configs/gemma4_sampled_grpo.yaml

Logs and outputs are uploaded to the private code repo under runs/modal/<name>/.
"""

import os
import subprocess
import sys
import time

import modal

TRAINER = "public.ecr.aws/whitecircle/halo:hopper-1.3.0"
VLLM = "public.ecr.aws/whitecircle/halo:vllm-0.32.0-1.3.0"
REPO = os.environ.get("PIXELFIX_REPO", "hrajkum/pixelfix-code")
MODEL = "google/gemma-4-26B-A4B-it"

# The vllm package may not live in dist-packages (an editable/source install leaves only a pointer there,
# which is why copying dist-packages alone lost vllm._C). So the vLLM stage asks Python where the package
# really is (find_spec: no import, works without a GPU), copies that folder with links followed, drops the
# editable pointers, and FAILS THE BUILD if the compiled core is missing -- a CPU build error, not a GPU run.
DOCKERFILE = f"""
FROM {VLLM} AS vllm
RUN mkdir -p /export && cp -a /usr/local/lib/python3.12/dist-packages /export/site \\
 && VDIR=$(python3 -c "import importlib.util,os; print(os.path.dirname(importlib.util.find_spec('vllm').origin))") \\
 && echo "vllm package at $VDIR" && rm -rf /export/site/vllm && cp -aL "$VDIR" /export/site/vllm \\
 && find /export/site -maxdepth 1 -iname '__editable__*vllm*' -exec rm -rf {{}} + \\
 && ls -la /export/site/vllm/_C*.so
FROM {TRAINER}
COPY --from=vllm /export/site /opt/vllm_site
RUN ls /opt/vllm_site/vllm/_C*.so
RUN test -f /opt/vllm_site/nvidia/nccl/lib/libnccl.so.2
# vLLM's OWN interpreter: a venv whose site-packages IS /opt/vllm_site, so the trainer's dist-packages (torch 2.11,
# its flash_attn build) are invisible to the server. Putting /opt/vllm_site first on PYTHONPATH was not enough:
# any module vLLM's image lacks (flash_attn_2_cuda) fell through to the trainer's build and crashed the engine.
RUN python3 -m venv --without-pip /opt/vllm_venv \
 && rm -rf /opt/vllm_venv/lib/python3.12/site-packages && ln -s /opt/vllm_site /opt/vllm_venv/lib/python3.12/site-packages \
 && /opt/vllm_venv/bin/python -c "import sys; bad=[p for p in sys.path if p.startswith('/usr/local/lib/python3.12/dist-packages')]; assert not bad, bad; import importlib.util as u; assert u.find_spec('flash_attn_2_cuda') is None; print('vllm venv isolated')"
COPY --from=vllm /opt/vllm_patches /opt/vllm_patches
COPY --from=vllm /opt/nccl_compat /opt/nccl_compat
RUN pip install -q "playwright==1.65.0" && python -m playwright install --with-deps chromium
"""
_df = os.path.join(os.path.dirname(os.path.abspath(__file__)), "halo_combined.Dockerfile")
if not os.path.exists(_df) or open(_df).read() != DOCKERFILE:
    with open(_df, "w") as f:
        f.write(DOCKERFILE)

image = modal.Image.from_dockerfile(_df).env({"HALO_IN_CONTAINER": "1", "PIXELFIX_REPO": REPO})
hf_cache = modal.Volume.from_name("pixelfix-hf-cache", create_if_missing=True)
ckpts = modal.Volume.from_name("pixelfix-checkpoints", create_if_missing=True)
app = modal.App("pixelfix-halo", image=image)
VOLS = {"/root/.cache/huggingface": hf_cache, "/workspace/checkpoints": ckpts}
# The rollout-optimisation project's training outputs (read-only here), for evaluating its adapters.
opt_ckpts = modal.Volume.from_name("rollout-opt-checkpoints", create_if_missing=True)
EVAL_VOLS = {**VOLS, "/workspace/optckpts": opt_ckpts.read_only()}
SECRETS = [modal.Secret.from_name("pixelfix-hf")]

# The server process only: vLLM's own packages and Halo's patches first (patches load via sitecustomize).
VLLM_PY = "/opt/vllm_venv/bin/python"  # isolated from the trainer packages (see DOCKERFILE)
# NCCL settings both sides share, as in Halo's docker-compose.vllm.yml (trainer and server talk over loopback here).
NCCL_ENV = {"NCCL_DEBUG": "WARN", "NCCL_IB_DISABLE": "1", "NCCL_NET": "Socket", "NCCL_P2P_LEVEL": "NVL",
            "NCCL_SOCKET_IFNAME": "lo"}
# VLLM_SERVER_DEV_MODE=1 turns on the endpoints Halo's weight sync calls (/get_world_size, /is_paused, /server_info);
# without it the trainer fails at its first weight-sync handshake with HTTP 404.
# VLLM_NCCL_SO_PATH: Halo's server image pins pynccl to the NCCL wheel that matches the trainer's; a version
# skew hangs the weight-sync ncclCommInitRank with no error (Halo's Dockerfile.vllm).
VLLM_ENV = {**NCCL_ENV, "VLLM_SERVER_DEV_MODE": "1", "VLLM_NCCL_SO_PATH": "/opt/vllm_site/nvidia/nccl/lib/libnccl.so.2", "PYTHONPATH": "/opt/vllm_patches:/opt/nccl_compat", "VLLM_USE_V2_MODEL_RUNNER": "1",
            "VLLM_ENABLE_CUDA_COMPATIBILITY": "0", "VLLM_ENFORCE_STRICT_TOOL_CALLING": "0"}
# Halo's Gemma 4 recipe flags, minus the tool-call parser: PixelFix reads the action from the turn TEXT
# (pixelfix/protocol.py), and a tool parser would move Gemma's native calls out of the text.
VLLM_ARGS = ["--host", "127.0.0.1", "--port", "8000", "--moe-backend", "triton", "--reasoning-parser", "gemma4",
             "--chat-template", "/workspace/jinja-templates/gemma4/gemma4-reasoning-effort.jinja",
             "--weight-transfer-config", '{"backend": "nccl"}', "--return-tokens-as-token-ids",
             "--logprobs-mode", "processed_logprobs", "--dtype", "auto", "--enable-prefix-caching", "--max-model-len", "32768", "--gpu-memory-utilization", "0.88"]


def _sh(cmd, env=None, log=None):
    print("$", cmd if isinstance(cmd, str) else " ".join(cmd), flush=True)
    return subprocess.run(cmd, shell=isinstance(cmd, str), env={**os.environ, **(env or {})},
                          stdout=log, stderr=subprocess.STDOUT if log else None)


def _fetch_repo():
    from huggingface_hub import snapshot_download
    snapshot_download(REPO, local_dir="/opt/pixelfix",
                      allow_patterns=["pixelfix/*", "scripts/*", "configs/*", "data/bench/*", "data/split.json",
                                      "data/train_mix/*", "data/train_mix_hard/*", "data/big_bench/*", "data/hard_bench/*", "data/templates/*"])


def _upload(local_dir: str, name: str):
    from huggingface_hub import upload_folder
    upload_folder(repo_id=REPO, folder_path=local_dir, path_in_repo=f"runs/modal/{name}",
                  commit_message=f"modal run {name}")


def _start_vllm(model: str, gpu: str, log_path: str, args=None):
    log = open(log_path, "w")
    cmd = [VLLM_PY, "-P", "-c", "import sys; from vllm.entrypoints.cli.main import main; sys.argv[0]='vllm'; main()",
           "serve", model, *(args or VLLM_ARGS)]
    # cwd=/tmp and -P: the server must resolve `halo.weight_sync.transport.nccl_library` to the pickle shim in
    # /opt/nccl_compat (vLLM's own ncclUniqueId), NOT to the real Halo package in /workspace -- two copies of
    # the class fail the weight-sync handshake ("expected ncclUniqueId instance instead of ncclUniqueId").
    proc = subprocess.Popen(cmd, cwd="/tmp", env={**os.environ, **VLLM_ENV, "CUDA_VISIBLE_DEVICES": gpu},
                            stdout=log, stderr=subprocess.STDOUT)
    import urllib.request
    for _ in range(180):  # up to 30 min: weights download on the first run, cached in the volume after
        if proc.poll() is not None:
            log.flush()
            print("---- vllm.log (tail) ----\n" + open(log_path).read()[-6000:], flush=True)
            raise RuntimeError(f"vLLM exited with {proc.returncode}; see the log tail above")
        try:
            urllib.request.urlopen("http://127.0.0.1:8000/health", timeout=5)
            print("vLLM ready", flush=True)
            return proc
        except Exception:
            time.sleep(10)
    raise TimeoutError("vLLM did not become healthy in 30 min")


@app.function(cpu=4, memory=16384, timeout=1800, secrets=SECRETS)
def check_image():
    """No GPU: the merged image builds, both Python worlds import, and Halo's dataset loader is located."""
    out = {}
    r = subprocess.run([VLLM_PY, "-c", "import vllm, torch; print(vllm.__version__, torch.__version__)"],
                       env={**os.environ, **VLLM_ENV}, capture_output=True, text=True)
    out["vllm_side"] = (r.stdout + r.stderr).strip()[-400:]
    shim = ("import halo.weight_sync.transport.nccl_library as m; "
            "from vllm.distributed.device_communicators.pynccl_wrapper import ncclUniqueId as U; "
            "import os; assert m.ncclUniqueId is U, m.__file__; "
            "assert os.path.exists(os.environ['VLLM_NCCL_SO_PATH']); print('shim ok', m.__file__)")
    r = subprocess.run([VLLM_PY, "-P", "-c", shim], cwd="/tmp", env={**os.environ, **VLLM_ENV},
                       capture_output=True, text=True)
    out["nccl_shim"] = (r.stdout + r.stderr).strip()[-600:]
    ver = "from importlib.metadata import version as v; print(v('nvidia-nccl-cu13'))"
    a = subprocess.run([VLLM_PY, "-P", "-c", ver], cwd="/tmp", env={**os.environ, **VLLM_ENV}, capture_output=True, text=True)
    b = subprocess.run(["python", "-c", ver], cwd="/tmp", capture_output=True, text=True)
    out["nccl_versions"] = f"server {a.stdout.strip() or a.stderr.strip()[-200:]} | trainer {b.stdout.strip() or b.stderr.strip()[-200:]}"
    r = subprocess.run(["python", "-c", "import halo, torch, playwright; print(torch.__version__)"],
                       capture_output=True, text=True, cwd="/workspace")
    out["trainer_side"] = (r.stdout + r.stderr).strip()[-400:]
    r = subprocess.run("grep -rn -E 'def load_dataset|\\.jsonl|data_files|load_from_disk' /workspace/halo/data/*.py "
                       "/workspace/halo/data/**/*.py 2>/dev/null | head -25", shell=True, capture_output=True, text=True)
    out["dataset_loader"] = r.stdout[-3000:]
    _fetch_repo()
    r = subprocess.run(["python", "-c", "import pixelfix.halo_env as h; print('registered', h._HALO_AVAILABLE)"],
                       capture_output=True, text=True, cwd="/opt/pixelfix",
                       env={**os.environ, "PYTHONPATH": "/opt/pixelfix:/workspace"})
    out["pixelfix_env"] = (r.stdout + r.stderr).strip()[-600:]
    for k, v in out.items():
        print(f"== {k}\n{v}", flush=True)
    return out


def _train(config: str, name: str, max_minutes: int):
    _fetch_repo()
    os.makedirs(f"/tmp/{name}", exist_ok=True)
    server = _start_vllm(MODEL, "1", f"/tmp/{name}/vllm.log")
    try:
        env = {**NCCL_ENV, "CUDA_VISIBLE_DEVICES": "0", "DIST_NCCL_TIMEOUT_MINUTES": "60",
               "PYTHONPATH": "/opt/pixelfix:/workspace"}
        with open(f"/tmp/{name}/train.log", "w") as log:
            p = subprocess.Popen(["torchrun", "--nproc_per_node=1", "/opt/pixelfix/scripts/train_pixelfix.py",
                                  f"/opt/pixelfix/{config}",
                                  # a fresh folder per launch: checkpoints/ is a persistent volume and Halo refuses a
                                  # non-empty output_dir (a failed attempt leaves completions/ behind)
                                  f"--output_dir=checkpoints/{name}-{time.strftime('%m%d-%H%M%S')}"], env={**os.environ, **env}, cwd="/workspace",
                                 stdout=log, stderr=subprocess.STDOUT)
            try:
                code = p.wait(timeout=max_minutes * 60)
            except subprocess.TimeoutExpired:
                p.terminate()
                code = "timeout"
        print(f"trainer exit: {code}", flush=True)
    finally:
        server.terminate()
        _sh(f"tail -60 /tmp/{name}/train.log; echo ...; tail -30 /tmp/{name}/vllm.log")
        _upload(f"/tmp/{name}", name)
    return code


@app.function(cpu=4, memory=32768, timeout=1800, volumes=VOLS, secrets=SECRETS)
def diag_vllm():
    """No GPU: run the vLLM server's CLI import and argument parsing exactly as _start_vllm does, to catch
    import or flag errors before paying for GPUs."""
    cmd = [VLLM_PY, "-P", "-c", "import sys; from vllm.entrypoints.cli.main import main; sys.argv[0]='vllm'; main()",
           "serve", "--help"]
    r = subprocess.run(cmd, env={**os.environ, **VLLM_ENV}, capture_output=True, text=True)
    print("exit", r.returncode, "\n", (r.stdout + r.stderr)[-5000:], flush=True)
    for flag in ("--moe-backend", "--reasoning-parser", "--weight-transfer-config", "--return-tokens-as-token-ids",
                 "--logprobs-mode", "--chat-template"):
        print(flag, "known" if flag in r.stdout + r.stderr else "NOT IN HELP", flush=True)


@app.function(gpu="H200:2", timeout=2 * 3600, volumes=VOLS, secrets=SECRETS)
def smoke():
    return _train("configs/smoke_grpo.yaml", "smoke", max_minutes=90)


@app.function(gpu="H200:2", timeout=24 * 3600, volumes=VOLS, secrets=SECRETS)
def train(config: str = "configs/gemma4_sampled_grpo.yaml", max_minutes: int = 600):
    name = os.path.splitext(os.path.basename(config))[0]
    return _train(config, name, max_minutes)


# ---------------------------------------------------------------- held-out eval of base / trained checkpoints
# Base and every adapter are served the SAME way (merged bf16 weights, plain vLLM, the training chat template and
# reasoning parser) and graded by the same scripts/eval_checkpoint.py settings as the OpenRouter base run, so the
# only difference between rows of the results table is the weights.
EVAL_SETS = {"big": "data/big_bench/eval.jsonl", "realworld": "data/realworld/hard_bench/eval.jsonl",
             "single": "data/bench/eval.jsonl"}
EVAL_ARGS = ["--modes", "render", "--max-turns", "10", "--max-renders", "8", "--max-tokens", "4096",
             "--temperature", "0", "--resume"]
SERVE_ARGS = ["--host", "127.0.0.1", "--port", "8000", "--served-model-name", "pixelfix", "--moe-backend", "triton",
              "--reasoning-parser", "gemma4",
              "--chat-template", "/workspace/jinja-templates/gemma4/gemma4-reasoning-effort.jinja",
              "--dtype", "auto", "--enable-prefix-caching", "--max-model-len", "32768", "--gpu-memory-utilization", "0.9"]


def _find_checkpoint(run: str, checkpoint: str, root: str = "/workspace/checkpoints") -> str:
    """run = a run folder on the checkpoints volume or a prefix of one (latest folder wins);
    checkpoint = "checkpoint-25" etc., or "" for the highest step that has an adapter."""
    if root == "/workspace/checkpoints":
        ckpts.reload()  # see checkpoints written by a training container that is still running
    runs = sorted(d for d in os.listdir(root) if d == run or d.startswith(run + "-"))
    for d in reversed(runs):
        cps = sorted((c for c in os.listdir(f"{root}/{d}") if c.startswith("checkpoint-")
                      and os.path.exists(f"{root}/{d}/{c}/adapter_model.safetensors")),
                     key=lambda c: int(c.split("-")[1]))
        if checkpoint:
            cps = [c for c in cps if c == checkpoint]
        if cps:
            return f"{root}/{d}/{cps[-1]}"
    raise FileNotFoundError(f"no adapter for run={run!r} checkpoint={checkpoint!r}; runs: {sorted(os.listdir(root))}")


def _merge_lora(adapter_dir: str, out_dir: str, dry_run: bool = False) -> dict:
    """W += (alpha/r) * B @ A for every LoRA module, shard by shard on CPU (no model class needed, so Gemma 4's
    multimodal wrapper and MoE layout don't matter). Fails loudly if any adapter module has no base weight."""
    import json, shutil, torch
    from huggingface_hub import snapshot_download
    from safetensors.torch import load_file, save_file
    cfg = json.load(open(f"{adapter_dir}/adapter_config.json"))
    scale = cfg["lora_alpha"] / cfg["r"]
    base = snapshot_download(MODEL, revision=cfg.get("revision"), allow_patterns=["*.json", "*.safetensors", "*.jinja", "*.model", "*.txt"])
    lora = load_file(f"{adapter_dir}/adapter_model.safetensors")
    pairs = {}
    for k in lora:
        if ".lora_A." in k:
            mod = k.removeprefix("base_model.model.").split(".lora_A.")[0]
            pairs[mod + ".weight"] = (lora[k], lora[k.replace(".lora_A.", ".lora_B.")])
    index = json.load(open(f"{base}/model.safetensors.index.json"))["weight_map"]
    missing = [w for w in pairs if w not in index]
    report = {"lora_modules": len(pairs), "missing_in_base": len(missing), "missing_examples": missing[:5],
              "scale": scale, "base_keys_example": next(iter(index))}
    if missing:
        raise KeyError(f"adapter modules with no base weight: {report}")
    if dry_run:
        return report
    os.makedirs(out_dir, exist_ok=True)
    for f in os.listdir(base):
        if not f.endswith(".safetensors") and os.path.isfile(f"{base}/{f}"):
            shutil.copy(f"{base}/{f}", f"{out_dir}/{f}")
    merged, max_delta = 0, 0.0
    for shard in sorted(set(index.values())):
        t = load_file(f"{base}/{shard}")
        for name in t:
            if name in pairs:
                a, b = pairs[name]
                delta = (b.float() @ a.float()) * scale
                t[name] = (t[name].float() + delta).to(t[name].dtype)
                merged += 1
                max_delta = max(max_delta, delta.abs().max().item())
        save_file(t, f"{out_dir}/{shard}", metadata={"format": "pt"})
    report.update(merged=merged, max_abs_delta=max_delta)
    if merged != len(pairs):
        raise RuntimeError(f"merged {merged} of {len(pairs)} modules: {report}")
    return report


@app.function(cpu=8, memory=65536, timeout=3600, volumes=EVAL_VOLS, secrets=SECRETS)
def check_merge(run: str = "pilot_sampled_grpo", checkpoint: str = "", opt_volume: bool = False):
    """No GPU: locate an adapter and check every LoRA module maps onto a base weight (dry run)."""
    path = _find_checkpoint(run, checkpoint, "/workspace/optckpts" if opt_volume else "/workspace/checkpoints")
    rep = _merge_lora(path, "/tmp/merged", dry_run=True)
    print(path, rep, flush=True)
    return rep


@app.function(gpu="H200:1", cpu=16, memory=131072, ephemeral_disk=512 * 1024, timeout=6 * 3600, volumes=EVAL_VOLS, secrets=SECRETS)
def eval_model(run: str = "", checkpoint: str = "", sets: str = "big,realworld,single", limit: int = 0,
               workers: int = 16, low_effort: bool = False, opt_volume: bool = False):
    """Held-out eval. run="" evaluates the base model; otherwise the adapter is merged and served.
    Results go to the code repo under runs/modal/eval-<label>/<set>/ (records.jsonl + summary.json).
    low_effort: every request carries reasoning_effort=low and thinking_token_budget=1536 (the rollout-optimisation
    project's low_cap1536 setting; total reply budget stays 4096). opt_volume: find `run` on that project's volume."""
    import json
    from huggingface_hub import snapshot_download
    _fetch_repo()
    snapshot_download(REPO, local_dir="/opt/pixelfix", allow_patterns=[f"{p.rsplit('/', 1)[0]}/*" for p in EVAL_SETS.values()])
    if run:
        path = _find_checkpoint(run, checkpoint, "/workspace/optckpts" if opt_volume else "/workspace/checkpoints")
        label = f"{path.split('/')[-2]}-{path.split('/')[-1]}"
        print("adapter:", path, _merge_lora(path, "/tmp/merged"), flush=True)
        model = "/tmp/merged"
    else:
        label, model = "base", MODEL
    if low_effort:
        label += "-low_cap1536"
    out = f"/tmp/eval-{label}"
    os.makedirs(out, exist_ok=True)
    server = _start_vllm(model, "0", f"{out}/vllm.log", SERVE_ARGS)  # no weight-transfer endpoints needed here
    try:
        env = {**os.environ, "EVAL_BASE_URL": "http://127.0.0.1:8000/v1", "EVAL_MODEL": "pixelfix",
               "EVAL_API_KEY": "none", "PYTHONPATH": "/opt/pixelfix"}
        if low_effort:
            env["EVAL_EXTRA_BODY"] = json.dumps({"reasoning_effort": "low", "thinking_token_budget": 1536})
        for s in sets.split(","):
            cmd = ["python", "scripts/eval_checkpoint.py", "--tasks", EVAL_SETS[s], "--out", f"{out}/{s}",
                   "--workers", str(workers), *EVAL_ARGS] + (["--limit", str(limit)] if limit else [])
            with open(f"{out}/{s}.log", "w") as log:
                code = subprocess.run(cmd, cwd="/opt/pixelfix", env=env, stdout=log, stderr=subprocess.STDOUT).returncode
            print(f"{s}: exit {code}", open(f"{out}/{s}.log").read()[-1500:], flush=True)
            _upload(out, f"eval-{label}")  # after each set, so a crash keeps the finished ones
    finally:
        server.terminate()
        _upload(out, f"eval-{label}")
    return label
