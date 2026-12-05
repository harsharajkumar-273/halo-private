# Halo gate: run before any GRPO compute

This gate checks that PixelFix works inside the real Halo 1.3.0 image. It does no training and loads no models. It needs about 20–30 minutes on one rented GPU machine, mostly spent pulling the image.

## Where to run it

`whitehalo` needs a GPU machine with these properties:
- x86_64 Linux;
- Docker installed;
- a Hopper or Blackwell GPU (H100, H200 or B200).

It won't run on a Mac. Rent the smallest such VM (1× H100) from a provider that gives you a VM with Docker. Check whether your NVIDIA or Nebius *compute* credits cover that. The Nebius Token Factory code is for inference only, not VMs. Hugging Face Jobs run serverless containers, so they suit later training or eval runs, not `whitehalo shell`.

## 1. Copy PixelFix to the VM (from your Mac)

```bash
rsync -av --exclude .venv --exclude data/realworld/src --exclude runs path/to/pixelfix/ USER@VM:~/pixelfix/
```

## 2. On the VM: install the launcher and the image

```bash
pip install whitehalo==1.3.0
```

```bash
whitehalo doctor
```

```bash
whitehalo setup --with-vllm
```

## 3. Open a shell in the Halo container with PixelFix mounted

```bash
whitehalo shell --mount $HOME/pixelfix:/opt/pixelfix
```

If `shell` rejects `--mount`, run `whitehalo shell --help` and paste the output back. The docs only show `--mount` on `launch`.

## 4. Inside the container: install a browser and run the gate

```bash
pip install playwright==1.* && python -m playwright install --with-deps chromium
```

```bash
cd /opt/pixelfix && PYTHONPATH=/opt/pixelfix python scripts/halo_gate.py --out runs/gate
```

Run the gate from the Halo checkout if `examples/` isn't found. In that case use `cd /workspace` and pass the full path to the script, keeping `PYTHONPATH=/opt/pixelfix`.

Optional: measure browser throughput on the VM, which sets whether rendering needs its own machines during RL:

```bash
cd /opt/pixelfix && PYTHONPATH=/opt/pixelfix python scripts/bench_render.py --browsers 1 4 8 16
```

## 5. Send back

Paste back `~/pixelfix/runs/gate/gate_report.md`, plus the `bench_render.py` output if you ran it. The gate report contains:

| Section | Answers |
|---|---|
| G0 versions | Halo / torch / vLLM versions, GPUs |
| G1 api | real import paths and signatures, how Halo's own environments append the `Observation:` turn, and which keys Halo puts in an episode's `context` (the sampled reward needs a per-group, per-step ID so its conditions change between epochs) |
| G2 recipes | which Gemma 4 environmental-GRPO recipes exist (does a small one like E4B exist?), the template YAML, LoRA and dataset key names |
| G3 browser | whether Chromium runs in the image, and ms per render |
| G4 episode | a full PixelFix episode through Halo's classes: oracle repair = 1.0, destructive repair ≤ 0.2, registered as `pixelfix` |
| G5 grading cost | seconds per reward computation |
| G6 judge eval | the one-command scorer, run cold inside the image against a mock model; must reach 100% and is timed against the judges' 30-minute setup limit |

If the browser install fails (no root or no network in the container), use the remote render server instead. It runs Chromium in its own container next to Halo's.

On the VM, outside the Halo shell:

```bash
cd ~/pixelfix && docker build -f docker/render.Dockerfile -t pixelfix-render .
```

```bash
docker run -d --name pixelfix-render -p 127.0.0.1:8790:8790 pixelfix-render
```

Then, inside the Halo shell, rerun the gate pointed at it:

```bash
cd /opt/pixelfix && PIXELFIX_RENDER_URL=http://127.0.0.1:8790 PYTHONPATH=/opt/pixelfix python scripts/halo_gate.py --out runs/gate
```

If `127.0.0.1` isn't reachable from inside the container, use the VM's Docker bridge address (usually `172.17.0.1`). The G3 line in the report shows which backend was used.

## What happens after the gate passes

I patch `halo_env.py` and the configs to the real API and key names. You then run a **2-step GRPO smoke test** on the smallest Gemma 4 recipe:
1. Start the rollout server, as in the docs: `docker compose -f docker-compose.vllm.yml up -d vllm-server`.
2. Run `torchrun --nproc_per_node=1 /opt/pixelfix/scripts/train_pixelfix.py /opt/pixelfix/configs/smoke_grpo.yaml`. The config is already written (2 steps, 16 tasks from `data/bench/halo_smoke.jsonl`); I'll fill in its VERIFY keys from your gate report.

That smoke test checks that reward flows and gives the time per step, which sets how many real RL steps fit in your GPU budget.
