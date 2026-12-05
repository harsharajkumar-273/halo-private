"""PixelFix render server on Modal: scales browser work out of the GPU job. NOT DEPLOYED, NOT TESTED.

Written against Modal's documented API (App, Image, web_server, Secret, concurrent); check the
decorator names against the installed `modal` version before the first deploy. Deploying spends
Modal credits; the owner runs it:

    pip install modal && modal setup                     # owner's account
    modal secret create pixelfix-render PIXELFIX_RENDER_TOKEN=<random string>
    modal deploy deploy/modal_render.py                  # prints the https URL
    export PIXELFIX_RENDER_URL=<that URL> PIXELFIX_RENDER_TOKEN=<same string>

Each container runs `pixelfix.render_server` with BROWSERS Chromium instances; Modal adds containers
as concurrent requests grow (up to MAX_CONTAINERS). Measure with scripts/bench_render.py against the URL.
Pin PW to the Playwright version the bench was built with, so layouts match to the pixel.
"""

import subprocess
from pathlib import Path

import modal

PW = "1.65.0"
BROWSERS = 4
MAX_CONTAINERS = 16
PORT = 8790
SRC = Path(__file__).resolve().parents[1] / "pixelfix"

image = (
    modal.Image.from_registry(f"mcr.microsoft.com/playwright/python:v{PW}-noble", add_python=None)
    .pip_install(f"playwright=={PW}")
    .add_local_dir(str(SRC), remote_path="/opt/pixelfix/pixelfix")
    .env({"PYTHONPATH": "/opt/pixelfix"})
)
app = modal.App("pixelfix-render", image=image)


@app.function(cpu=BROWSERS * 1.0, memory=BROWSERS * 1024, max_containers=MAX_CONTAINERS,
              secrets=[modal.Secret.from_name("pixelfix-render")], timeout=24 * 3600)
@modal.concurrent(max_inputs=BROWSERS * 4)
@modal.web_server(PORT, startup_timeout=120)
def serve():
    # the server refuses requests without the bearer token (PIXELFIX_RENDER_TOKEN from the secret)
    subprocess.Popen(["python", "-m", "pixelfix.render_server", "--host", "0.0.0.0",
                      "--port", str(PORT), "--workers", str(BROWSERS)], cwd="/opt/pixelfix")
