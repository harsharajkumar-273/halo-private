"""Halo launch wrapper: registers the "pixelfix" environment on every rank/Ray actor, then runs Halo's
environmental GRPO entrypoint (pattern from Halo's Custom Environments docs).

Inside the Halo container, with pixelfix importable (PYTHONPATH=/opt/pixelfix):
    torchrun --nproc_per_node=N /opt/pixelfix/scripts/train_pixelfix.py /opt/pixelfix/configs/<config>.yaml

PIXELFIX_INSTALL_BROWSER=1 installs Playwright 1.65.0 + Chromium at startup if they are missing, so training runs
on the public Halo image with no rebuild (deploy/whitehalo/train.sh sets it). It runs before Ray starts, so every
actor in the container sees the browser. A file lock keeps concurrent ranks from installing twice.
"""
import os
import subprocess
import sys

PLAYWRIGHT = "playwright==1.65.0"  # the version every PixelFix number was graded with


def _browser_works() -> bool:
    probe = ("from playwright.sync_api import sync_playwright\n"
             "p = sync_playwright().start(); b = p.chromium.launch(); b.close(); p.stop()")
    return subprocess.run([sys.executable, "-c", probe], capture_output=True).returncode == 0


def ensure_browser() -> None:
    if os.environ.get("PIXELFIX_INSTALL_BROWSER") != "1":
        return
    import fcntl
    with open("/tmp/pixelfix_browser.lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if _browser_works():
            return
        print(f"pixelfix: installing {PLAYWRIGHT} and Chromium", flush=True)
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", PLAYWRIGHT], check=True)
        subprocess.run([sys.executable, "-m", "playwright", "install", "--with-deps", "chromium"], check=True)
        if not _browser_works():
            raise RuntimeError("Chromium still does not launch after installing Playwright")


ensure_browser()

import pixelfix.halo_env  # noqa: F401,E402  (side effect: register_environment("pixelfix", ...))
from halo.entrypoints.script import with_distributed_teardown  # noqa: E402
from scripts.training.grpo.environmental import main  # noqa: E402

if __name__ == "__main__":
    with_distributed_teardown(main)()
