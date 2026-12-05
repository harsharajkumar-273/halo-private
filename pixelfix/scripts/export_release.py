"""Assemble a LOCAL release folder for the dataset (nothing is uploaded or published).

    .venv/bin/python scripts/export_release.py --out release/pixelfix-bench

Copies the benchmark files, the locked split, the real-world set (with its provenance manifest),
the dataset card as README.md, and writes checksums. Refuses to run if any file contains something
that looks like a credential or promo code, so private material can't slip into a release.
Uploading (e.g. to Hugging Face) is a separate, manual step that needs the owner's go-ahead.
"""

import argparse
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

FILES = {
    "bench/train.jsonl": "data/bench/train.jsonl",
    "bench/eval.jsonl": "data/bench/eval.jsonl",
    "bench/halo_train.jsonl": "data/bench/halo_train.jsonl",
    "bench/halo_smoke.jsonl": "data/bench/halo_smoke.jsonl",
    "bench/summary.json": "data/bench/summary.json",
    "split.json": "data/split.json",
    "realworld/bench/eval.jsonl": "data/realworld/bench/eval.jsonl",
    "realworld/bench/summary.json": "data/realworld/bench/summary.json",
    "realworld/MANIFEST.json": "data/realworld/MANIFEST.json",
    "README.md": "docs/DATASET_CARD.md",
}
DIRS = {"templates": "data/templates", "realworld/templates": "data/realworld/templates"}
OPTIONAL = {"gen_bench/train.jsonl": "data/gen_bench/train.jsonl", "gen_bench/summary.json": "data/gen_bench/summary.json",
            "train_mix/train.jsonl": "data/train_mix/train.jsonl", "train_mix/halo_train.jsonl": "data/train_mix/halo_train.jsonl",
            "train_mix/summary.json": "data/train_mix/summary.json"}
OPTIONAL_DIRS = {"gen_templates": "data/gen_templates"}  # generated pages + meta.json + _log.jsonl

SECRET = re.compile(r"(sk-[A-Za-z0-9]{20,}|tvly-[A-Za-z0-9_-]{20,}|hf_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|[A-Z]{2,}-HALO-COMPETITION-[A-Z0-9]+"
                    r"|Bearer\s+[A-Za-z0-9._-]{20,}|BEGIN (RSA|OPENSSH) PRIVATE KEY)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "release" / "pixelfix-bench"))
    a = ap.parse_args()
    out = Path(a.out)
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    for dst, src in FILES.items():
        (out / dst).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / src, out / dst)
    for dst, src in DIRS.items():
        shutil.copytree(ROOT / src, out / dst)
    for dst, src in OPTIONAL.items():
        if (ROOT / src).exists():
            (out / dst).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / src, out / dst)
    for dst, src in OPTIONAL_DIRS.items():
        if (ROOT / src).exists():
            shutil.copytree(ROOT / src, out / dst)
    hits, sums = [], {}
    for p in sorted(x for x in out.rglob("*") if x.is_file()):
        data = p.read_bytes()
        if SECRET.search(data.decode("utf-8", "ignore")):
            hits.append(str(p.relative_to(out)))
        sums[str(p.relative_to(out))] = hashlib.sha256(data).hexdigest()
    if hits:
        shutil.rmtree(out)
        sys.exit(f"refusing: possible credential in {hits}")
    (out / "SHA256SUMS.json").write_text(json.dumps(sums, indent=1))
    size = sum(p.stat().st_size for p in out.rglob("*") if p.is_file())
    print(f"wrote {len(sums)} files ({size/1e6:.1f} MB) to {out} -- local only, not uploaded")


if __name__ == "__main__":
    main()
