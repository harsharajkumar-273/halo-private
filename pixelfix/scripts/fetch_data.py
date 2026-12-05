"""Fetch PixelFix data files that are too large for git (eval sets, training mix) from the public dataset repo.

    python scripts/fetch_data.py                      # everything the scorer and the training recipe need
    python scripts/fetch_data.py data/big_bench/eval.jsonl

Files already present are left alone. The dataset repo defaults to PIXELFIX_DATA_REPO (hrajkum/pixelfix-data);
paths inside it mirror the paths in this checkout.
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_REPO = os.environ.get("PIXELFIX_DATA_REPO", "hrajkum/pixelfix-data")
DEFAULT = ["data/big_bench/eval.jsonl", "data/realworld/hard_bench/eval.jsonl", "data/bench/eval.jsonl",
           "data/fresh/seed7/eval.jsonl", "data/train_mix_hard/halo_train.jsonl"]


def ensure(path) -> Path:
    """Return the absolute path of a data file, downloading it from DATA_REPO if it is missing."""
    p = Path(path)
    if not p.is_absolute():
        p = ROOT / p
    if p.exists() and p.stat().st_size > 0:
        return p
    rel = p.relative_to(ROOT).as_posix()
    from huggingface_hub import hf_hub_download
    print(f"fetching {rel} from {DATA_REPO}", flush=True)
    hf_hub_download(DATA_REPO, rel, repo_type="dataset", local_dir=str(ROOT))
    return p


if __name__ == "__main__":
    for f in sys.argv[1:] or DEFAULT:
        print(ensure(f))
