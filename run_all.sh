#!/bin/bash
# Run the whole benchmark: one model at a time, each in its own process.
set -eo pipefail
cd "$(dirname "$0")"
DEFAULT_PY="$HOME/.local/share/uv/tools/mlx-lm/bin/python"
if [ -z "$PY" ]; then PY="$DEFAULT_PY"; fi
LMS="$HOME/.lmstudio/bin/lms"
mkdir -p results

run_model() {
  name="$1"; path="$2"
  # make sure LM Studio has nothing loaded, so only one model is in memory
  if [ -x "$LMS" ] && ! "$LMS" ps 2>&1 | grep -q "No models are currently loaded"; then
    echo "LM Studio has a model loaded; stopping so we do not run two models at once" | tee -a results/run_log.txt
    exit 1
  fi
  : > "results/$name.load.jsonl"
  for i in 1 2 3; do "$PY" bench.py --model "$path" --name "$name" --load-only >> "results/$name.load.jsonl"; done
  "$PY" bench.py --model "$path" --name "$name" --out "results/$name.json" 2> "results/$name.log"
  date "+$name done %H:%M:%S" | tee -a results/run_log.txt
}

date "+start %Y-%m-%d %H:%M:%S %Z" | tee results/run_log.txt
"$PY" selftest.py | tail -2 | tee -a results/run_log.txt
run_model qwen3.6-35b-a3b-4bit "$HOME/.lmstudio/models/lmstudio-community/Qwen3.6-35B-A3B-MLX-4bit"
sleep 20  # let memory settle between models
run_model qwen4-35b-a3b-4bit "$HOME/.lmstudio/models/mlx-community/Qwen4-35B-A3B-4bit"
date "+end %Y-%m-%d %H:%M:%S %Z" | tee -a results/run_log.txt
