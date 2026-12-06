"""Copy PixelFix into a checkout of the Halo competition repo (the private repo from Halo's setup script),
within the competition's repository rules. Nothing is committed or pushed; review the diff, then commit yourself.

    python scripts/export_fork.py --dest ~/halo-private            # writes ~/halo-private/pixelfix/
    python scripts/export_fork.py --dest ~/halo-private --check    # report only, copy nothing

Rules enforced ("How to submit"): no file over 10 MB (we stop at 9.5 MB), changed files under 100 MB in total, no
symlinks, no nested .git, no datasets or checkpoints committed, and no credentials. Only files tracked by git are
copied (so .env, runs/, checkpoints/ and .venv/ never leave), with no history. Files too large for the repo
are listed; they are on the dataset repo and scripts/fetch_data.py downloads them when the scorer or the
training recipe needs them.
"""
import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAX_FILE = int(9.5 * 1024 * 1024)
MAX_TOTAL = 95 * 1024 * 1024
SECRET = re.compile(r"(sk-[A-Za-z0-9-]{20,}|tvly-[A-Za-z0-9_-]{20,}|hf_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|"
                    r"gh[pousr]_[A-Za-z0-9]{20,}|v1\.CmQK[A-Za-z0-9._-]{20,}|[A-Z]{2,}-HALO-COMPETITION-[A-Z0-9]+)")
SKIP_PREFIXES = ("release/", "runs/", "checkpoints/", "paper/")  # the paper is under double-blind review: not in the public repo


def tracked():
    out = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True).stdout
    return [f for f in out.decode().split("\0") if f and not f.startswith(SKIP_PREFIXES)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dest", required=True, help="checkout of the private Halo repo")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    dest = Path(a.dest).expanduser().resolve()
    if not a.check and not (dest / ".git").exists():
        sys.exit(f"{dest} is not a git checkout")
    keep, big, problems, total = [], [], [], 0
    for f in tracked():
        p = ROOT / f
        if p.is_symlink():
            problems.append(f"symlink: {f}")
            continue
        if not p.is_file():
            continue
        size = p.stat().st_size
        if size > MAX_FILE:
            big.append((f, size))
            continue
        if p.suffix in {".jsonl", ".json", ".md", ".py", ".yaml", ".yml", ".sh", ".txt", ".html", ".css", ".tex",
                        ".jinja", ".bib", ".js"}:
            for m in SECRET.finditer(p.read_text(errors="ignore")):
                if "FAKE" in m.group(0) or "EXAMPLE" in m.group(0):  # test fixtures for the scanner itself
                    continue
                problems.append(f"credential-like string in {f}: {m.group(0)[:12]}...")
        keep.append((f, size))
        total += size
    print(f"{len(keep)} files, {total / 2**20:.1f} MB to copy (limit {MAX_TOTAL / 2**20:.0f} MB)")
    for f, s in big:
        print(f"  left out (over 9.5 MB, fetched by scripts/fetch_data.py): {f} ({s / 2**20:.1f} MB)")
    if total > MAX_TOTAL:
        problems.append(f"total {total / 2**20:.1f} MB is over the limit")
    if problems:
        print("\n".join("PROBLEM: " + p for p in problems))
        sys.exit(1)
    if a.check:
        return
    target = dest / "pixelfix"
    if target.exists():
        shutil.rmtree(target)
    for f, _ in keep:
        (target / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / f, target / f)
    print(f"copied to {target}. competition/submission.yaml and competition/SUBMISSION.md at the repo root are "
          "left alone: fill them by hand (the template's keys win).")


if __name__ == "__main__":
    main()
