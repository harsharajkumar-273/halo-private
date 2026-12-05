"""Serve a model (base or trained checkpoint) with vLLM on Modal for eval_checkpoint.py. NOT DEPLOYED.

Written against Modal's documented API; check names against the installed `modal` version first.
Deploying spends Modal credits; the owner runs it:

    modal secret create pixelfix-vllm VLLM_API_KEY=<random string> [HF_TOKEN=<token for gated models>]
    MODEL=google/gemma-4-26B-A4B-it modal deploy deploy/modal_vllm.py
    # a trained LoRA: MODEL=<base> LORA=<hf repo or volume path of the adapter> modal deploy ...
    EVAL_BASE_URL=<printed URL>/v1 EVAL_API_KEY=<same string> EVAL_MODEL=<MODEL or "pixelfix-lora"> \
        .venv/bin/python scripts/eval_checkpoint.py --tasks data/bench/eval.jsonl --modes render --workers 8

The model name, GPU type and vLLM flags (e.g. max model length, tool parser) must match what the gate
report shows works for Gemma 4 in Halo's own vLLM recipe; treat the values below as placeholders.
"""

import os
import subprocess

import modal

MODEL = os.environ.get("MODEL", "google/gemma-4-26B-A4B-it")   # VERIFY against gate_report G2
LORA = os.environ.get("LORA", "")
GPU = os.environ.get("GPU", "H100")
PORT = 8000

image = modal.Image.debian_slim(python_version="3.12").pip_install("vllm", "huggingface_hub[hf_transfer]") \
    .env({"HF_HUB_ENABLE_HF_TRANSFER": "1", "MODEL": MODEL, "LORA": LORA})
weights = modal.Volume.from_name("pixelfix-hf-cache", create_if_missing=True)
app = modal.App("pixelfix-vllm", image=image)


@app.function(gpu=GPU, timeout=24 * 3600, scaledown_window=300,
              volumes={"/root/.cache/huggingface": weights},
              secrets=[modal.Secret.from_name("pixelfix-vllm")])
@modal.concurrent(max_inputs=32)
@modal.web_server(PORT, startup_timeout=30 * 60)
def serve():
    cmd = ["vllm", "serve", MODEL, "--host", "0.0.0.0", "--port", str(PORT),
           "--api-key", os.environ["VLLM_API_KEY"], "--max-model-len", "32768"]
    if LORA:
        cmd += ["--enable-lora", "--lora-modules", f"pixelfix-lora={LORA}"]
    subprocess.Popen(cmd)
