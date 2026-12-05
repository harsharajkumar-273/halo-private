#!/bin/sh
# Halo gate on Hugging Face Jobs, inside the public Halo trainer image (no Docker-in-Docker needed:
# whitehalo detects the Halo container and runs in-container).
#
#   hf jobs run --flavor h200 --timeout 45m --secrets HF_TOKEN \
#     public.ecr.aws/whitecircle/halo:hopper-1.3.0 /bin/sh -lc "$(cat scripts/hf_gate_job.sh)"
#
# Needs: HF_TOKEN (read/write on the private code repo). Prints gate_report.md to the job log and
# uploads runs/gate/ back to the repo.
set -u
REPO="${PIXELFIX_REPO:-hrajkum/pixelfix-code}"
export HALO_IN_CONTAINER=1
echo "== env"; nvidia-smi -L || true; python --version; df -h / | tail -1
python - <<'EOF'
import os
from huggingface_hub import snapshot_download
snapshot_download(os.environ.get("PIXELFIX_REPO", "hrajkum/pixelfix-code"), local_dir="/opt/pixelfix",
                  allow_patterns=["pixelfix/*", "scripts/*", "configs/*", "tests/*", "data/bench/*", "data/split.json",
                                  "data/templates/*", "requirements*.txt", "*.md", "reproduce.sh"])
print("downloaded")
EOF
echo "== playwright"
pip install -q "playwright==1.65.0" 2>&1 | tail -2
python -m playwright install --with-deps chromium > /tmp/pw.log 2>&1 && echo "chromium ok" || tail -20 /tmp/pw.log
cd /opt/pixelfix
echo "== gate"
PYTHONPATH="/opt/pixelfix:/workspace:${PYTHONPATH:-}" python scripts/halo_gate.py --out runs/gate
code=$?
echo "== gate_report.md (exit $code)"
cat runs/gate/gate_report.md
python - <<'EOF'
import os
from huggingface_hub import upload_folder
upload_folder(repo_id=os.environ.get("PIXELFIX_REPO", "hrajkum/pixelfix-code"), folder_path="/opt/pixelfix/runs/gate",
              path_in_repo="runs/gate", commit_message="gate report from HF Jobs H200")
print("uploaded runs/gate")
EOF
exit $code
