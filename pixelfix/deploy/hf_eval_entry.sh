set -euo pipefail
# HF Jobs entry for deploy/hf_eval.py inside Halo's vLLM image: install the browser, fetch the runner, run it.
# Arguments after the script are passed through to hf_eval.py.
PY=/usr/bin/python3; [ -x "$PY" ] || PY=$(command -v python3)
$PY -c "import vllm; print('vllm', vllm.__version__)"
nvidia-smi --query-gpu=name,memory.total --format=csv
$PY -m pip install -q "playwright==1.65.0" || $PY -m pip install -q --break-system-packages "playwright==1.65.0"
$PY -m playwright install --with-deps chromium > /tmp/playwright_install.log 2>&1 || { tail -40 /tmp/playwright_install.log; exit 1; }
if [ "${PIXELFIX_LOCAL:-0}" = 1 ]; then  # competition rerun: run hf_eval.py from this checkout
  exec $PY "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/hf_eval.py" "$@"
else
  $PY -c "from huggingface_hub import hf_hub_download as d; import shutil; shutil.copy(d('${PIXELFIX_REPO:-hrajkum/pixelfix-code}', 'deploy/hf_eval.py'), '/tmp/hf_eval.py')"
fi
exec $PY /tmp/hf_eval.py "$@"
