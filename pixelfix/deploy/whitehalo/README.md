# PixelFix with whitehalo 1.3.0

The judges' rerun recipe. Everything runs in Halo's published 1.3.0 images. Halo itself is not modified, and the public images are used as published. PixelFix adds a custom method that registers its environment and then calls Halo's own environmental GRPO entrypoint.

## Needs

- x86_64 Linux with Docker and the NVIDIA container toolkit.
- Hopper or Blackwell GPUs: 2 for training, 1 for evaluation.
- About 200 GB of scratch disk, set with `HALO_SCRATCH` (default `~/halo-scratch`).
- `HF_TOKEN` with read access to `google/gemma-4-26B-A4B-it` and to the PixelFix dataset repo.

```bash
pip install whitehalo==1.3.0
```

```bash
whitehalo doctor
```

```bash
whitehalo setup --with-vllm
```

## Evaluate (one GPU, about 55 min for all three sets)

The submission's recommended setting is the base model with low reasoning effort and a 1,536-token thinking cap:

```bash
deploy/whitehalo/eval.sh base-low --extra-body '{"reasoning_effort":"low","thinking_token_budget":1536}'
```

The released adapter (RL fixed, step 25) at the same setting. Put the adapter folder (`adapter_model.safetensors` and `adapter_config.json`) anywhere under the checkout:

```bash
deploy/whitehalo/eval.sh fixed25-low --adapter-path checkpoints/fixed_ckpt25 --extra-body '{"reasoning_effort":"low","thinking_token_budget":1536}'
```

Default effort, which reproduces the rows without the cap: drop `--extra-body`. Add `--limit 4` for a 10-minute smoke test. Results go to `runs/whitehalo/eval-<name>/<set>/summary.json`. Compare two runs with paired template-bootstrap intervals:

```bash
python scripts/compare_evals.py base=runs/whitehalo/eval-base-low fixed=runs/whitehalo/eval-fixed25-low
```

## Train (two GPUs)

```bash
HF_TOKEN=... deploy/whitehalo/train.sh configs/gemma4_fixed_grpo.yaml 25
```

The final argument caps the steps. Our reported adapters are step 25 of a 60-step schedule; leave it off to run all 60. Use `configs/gemma4_sampled_grpo.yaml` for the sampled-conditions regime. GPU 1 runs Halo's vLLM 0.32 rollout server; GPU 0 runs the trainer through `whitehalo launch`. Checkpoints go to `checkpoints/<config>-<time>/checkpoint-N`. On 2× H200, a step took about 9–10 minutes.

To see every command without running anything, use `DRY_RUN=1`. It also prints whitehalo's own `--dry-run` container plan:

```bash
DRY_RUN=1 HF_TOKEN=x deploy/whitehalo/train.sh configs/gemma4_fixed_grpo.yaml 25
```

## What differs from our original runs

Our runs used Modal (`deploy/modal_halo.py`) and Hugging Face Jobs (`deploy/hf_eval.py`). Both used the same images, flags, chat template and eval settings. This recipe runs the same steps as separate Docker containers on one host.

Two settings are inferred from those runs and have not yet been checked on a whitehalo host:
- the rollout server's `VLLM_NCCL_SO_PATH`;
- the custom-method mount point `scripts/training/pixelfix_grpo/environmental.py`.

Both steps use the public Halo 1.3.0 images unchanged. Neither Halo image ships the browser PixelFix grades in, so it is installed at startup without a rebuild: eval through `deploy/hf_eval_entry.sh`, training through `scripts/train_pixelfix.py` (`PIXELFIX_INSTALL_BROWSER=1`). Each takes about 2–3 minutes, well inside the 30-minute setup limit.

Evaluation at T=0 is not bit-for-bit repeatable. Identical reruns of one configuration varied by up to 12 points on big pages (see `runs/hf_repeats.txt`), so compare means over repeats.
