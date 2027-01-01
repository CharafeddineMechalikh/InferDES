#!/usr/bin/env bash
# Run on a rented single-GPU instance, inside tmux, from this folder:
#   GPU_PROVIDER=runpod bash pod_run.sh H100 pilot    harness check: 3 configurations, none held out, never scored
#   GPU_PROVIDER=runpod bash pod_run.sh H100          one full run (blocks A, B and C)
#   GPU_PROVIDER=runpod bash pod_run.sh H100 direct   prefill timed without the extra decode step
#   GPU_PROVIDER=runpod bash pod_run.sh H100 round2   the second round, four stages
# Copy results/<run>.tar.gz back, then DELETE the instance.
set -euo pipefail
DEVICE=${1:?usage: pod_run.sh A100|H100|H200 [pilot|direct|round2]}
MODE=${2:-full}
case $MODE in full|pilot|direct|round2) ;; *) echo "second argument must be full, pilot, direct or round2"; exit 2;; esac
: "${GPU_PROVIDER:?set GPU_PROVIDER to runpod or vast}"
cd "$(dirname "$0")"
# Rental images preset these. hf_transfer is not in the pinned packages, and the weights must land on the disk that preflight checks.
export HF_HUB_ENABLE_HF_TRANSFER=0 HF_HOME="$PWD/.hf" PYTHONUNBUFFERED=1
PY=.venv/bin/python

command -v uv >/dev/null || python3 -m pip install -q uv || python3 -m pip install -q --break-system-packages uv
uv venv -q --allow-existing --python 3.11 .venv
uv pip install -q --python $PY nvidia-ml-py==12.560.30
$PY harness/preflight.py --device "$DEVICE" --disk "$PWD" $([ "$MODE" = direct ] && echo --any-board)

echo "== installing pinned packages and weights"
uv pip install -q --python $PY --no-deps -r harness/requirements.txt
PLANS=grid; [ "$MODE" = round2 ] && PLANS="grid round2"
$PY harness/fetch_weights.py $PLANS || { echo "retrying the download"; sleep 10; $PY harness/fetch_weights.py $PLANS; }
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1

d=$(echo "$DEVICE" | tr '[:upper:]' '[:lower:]')
RUN=$d-$(date -u +%Y%m%dT%H%M%SZ)
[ "$MODE" = full ] || RUN=$MODE-$RUN
mkdir -p "results/$RUN"

# A hung engine must not bill for hours: a plan needs about 35 minutes at most.
limited() { if command -v timeout >/dev/null; then timeout -k 60 ${STAGE_LIMIT:-90m} "$@"; else "$@"; fi; }
measure() {
  local plan=$1; shift
  echo "== measuring $plan"
  limited $PY harness/measure_gpu_energy.py --plan "plans/$plan.json" --device "$DEVICE" \
    --known-boards data/known_boards.json --out "results/$RUN/$plan" "$@" 2>&1 | tee "results/$RUN-$plan.log"
}
STATUS=0
if [ "$MODE" = round2 ]; then
  STAGE_LIMIT=25m
  for stage in short sync long qwen; do
    echo "== measuring $stage"
    limited $PY harness/round2.py --device "$DEVICE" --stage $stage --out "results/$RUN/$stage.jsonl" 2>&1 \
      | tee "results/$RUN-$stage.log" || STATUS=1
    tail -1 "results/$RUN/$stage.jsonl" | grep -q finished || { STATUS=1; break; }
  done
elif [ "$MODE" = direct ]; then
  for engine in async sync; do
    limited $PY harness/direct_prefill.py --device "$DEVICE" --engine $engine --out "results/$RUN/$engine.jsonl" 2>&1 \
      | tee "results/$RUN-$engine.log" || STATUS=1
    tail -1 "results/$RUN/$engine.jsonl" | grep -q finished || STATUS=1
  done
elif [ "$MODE" = pilot ]; then
  measure grid --config "$d-llama31-8b-b1-p128" --config "$d-llama31-8b-b16-p2048" || STATUS=1
  measure long --config "$d-llama31-8b-b16-p8192" || STATUS=1
else
  # Block C is unusable without the grid, so do not pay for it if the grid stopped.
  if measure grid; then measure long || STATUS=1; else STATUS=1; fi
fi
[ "$MODE" = direct ] || [ "$MODE" = round2 ] || $PY harness/check_run.py "results/$RUN" || STATUS=1
tar -czf "results/$RUN.tar.gz" -C results "$RUN" $(cd results && ls "$RUN"-*.log)
if [ $STATUS = 0 ]; then echo "== ALL OK"; else echo "== CHECK FAILED: read the messages above before renting again"; fi
echo "== done. Copy back results/$RUN.tar.gz, then delete this instance."
exit $STATUS
