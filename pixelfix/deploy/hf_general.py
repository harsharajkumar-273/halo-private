"""General-capability check, base vs RL adapter (competition judging step 4: instruction following, knowledge,
math, tool use). Runs on one GPU in Halo's vLLM image, reusing deploy/hf_eval.py's server and LoRA merge.

For each model (base, then the merged adapter) it serves the model with the same flags and template as the
PixelFix evals and runs, with low reasoning effort + a 1,536-token thinking cap (the reported inference setting):
  - lm-eval-harness (local-chat-completions against the server): ifeval, gsm8k_cot_llama, mmlu_cot_llama (sampled);
  - PyFix (scripts/eval_pyfix.py): multi-turn tool-use code repair the adapter was never trained on.
Results go to /tmp/general-<label>/ and are uploaded to the code repo under runs/hf/general-<label>/.

    python deploy/hf_general.py --adapter fixed_ckpt25 [--limit-mmlu 20] [--limit-gsm8k 400]

The base pass starts with 3 items per task and stops the job if any of them errors.
"""
import argparse
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hf_eval  # noqa: E402

CAP = {"reasoning_effort": "low", "thinking_token_budget": 1536}


def run(cmd, log, env):
    print("$", " ".join(cmd), flush=True)
    with open(log, "w") as f:
        code = subprocess.run(cmd, cwd=hf_eval.CODE, env=env, stdout=f, stderr=subprocess.STDOUT).returncode
    print(f"exit {code}\n" + open(log).read()[-2500:], flush=True)
    return code


def evaluate(label, model_path, a):
    out = f"/tmp/general-{label}"
    os.makedirs(out, exist_ok=True)
    server = hf_eval.start_vllm(model_path, f"{out}/vllm.log")
    env = {**os.environ, "PYTHONPATH": hf_eval.CODE, "OPENAI_API_KEY": "none",
           "EVAL_BASE_URL": "http://127.0.0.1:8000/v1", "EVAL_MODEL": "pixelfix", "EVAL_API_KEY": "none",
           "EVAL_EXTRA_BODY": json.dumps(CAP)}
    gen = f"max_gen_toks={a.max_tokens},temperature=0," + ",".join(f"{k}={v}" for k, v in CAP.items())
    margs = ("model=pixelfix,base_url=http://127.0.0.1:8000/v1/chat/completions,num_concurrent=32,max_retries=5,"
             "tokenized_requests=False,timeout=600")
    def suite(dst, smoke):
        lim = (lambda n: ["--limit", "3"]) if smoke else (lambda n: ["--limit", str(n)] if n else [])
        codes = []
        for task, n, extra in (("ifeval", 0, []), ("gsm8k_cot_llama", a.limit_gsm8k, ["--fewshot_as_multiturn"]),
                               ("mmlu_cot_llama", a.limit_mmlu, [])):
            codes.append(run([sys.executable, "-m", "lm_eval", "--model", "local-chat-completions", "--model_args", margs,
                              "--tasks", task, "--apply_chat_template", *extra, "--gen_kwargs", gen, *lim(n),
                              "--seed", "0", "--log_samples", "--output_path", f"{dst}/lm_eval"], f"{dst}/{task}.log", env))
        codes.append(run([sys.executable, "scripts/eval_pyfix.py", "--out", f"{dst}/pyfix", "--workers", "16",
                          "--max-turns", "10", "--max-tokens", str(a.max_tokens)] + (["--limit", "3"] if smoke else []),
                         f"{dst}/pyfix.log", env))
        return codes

    try:
        if a.smoke_first:  # 3 items per task before paying for the full pass
            os.makedirs(f"{out}/smoke", exist_ok=True)
            codes = suite(f"{out}/smoke", True)
            if any(codes):
                raise RuntimeError(f"smoke pass failed: exit codes {codes}")
        suite(out, False)
    finally:
        server.terminate()
        server.wait(timeout=120)
        hf_eval.upload(out, f"general-{label}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--adapter", default="fixed_ckpt25")
    ap.add_argument("--adapter-repo", default="hrajkum/pixelfix-adapters")
    ap.add_argument("--max-tokens", type=int, default=4096)
    ap.add_argument("--limit-mmlu", type=int, default=20, help="questions per MMLU subject (57 subjects)")
    ap.add_argument("--limit-gsm8k", type=int, default=400)
    a = ap.parse_args()
    a.smoke_first = True
    evaluate("base", hf_eval.MODEL, a)
    a.smoke_first = False
    from huggingface_hub import snapshot_download
    d = snapshot_download(a.adapter_repo, allow_patterns=[f"{a.adapter}/*"])
    hf_eval.merge_lora(f"{d}/{a.adapter}", "/tmp/merged")
    evaluate(a.adapter, "/tmp/merged", a)


if __name__ == "__main__":
    main()
