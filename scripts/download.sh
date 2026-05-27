#!/bin/bash
# Download all data and models needed for this environment.
#
# Run on a node with internet access BEFORE building the container
# or submitting compute jobs.
#
# This script should be idempotent — safe to run multiple times.
# It should skip files that already exist.
#
# Update the storage estimate below as you add downloads.
#
# Estimated total download size: 3.0 GB
# Estimated disk usage after extraction: 3.0 GB
#
# This script writes to workspace-local paths so a fresh clone can be restored
# without relying on machine-specific caches.

set -euo pipefail

cd "$(dirname "$0")/.."

mkdir -p data/downloads

base="https://huggingface.co/datasets/CounterBench/CounterBench/resolve/main"
for f in \
  README.md \
  data_balanced_alpha_V1.json \
  data_balanced_backdoor_V2.json \
  meta_model_alpha_V1.json \
  meta_model_backdoor_V2.json
do
  [ -e "data/downloads/$f" ] || curl -L --fail -o "data/downloads/$f" "$base/$f"
done

model_dir="data/downloads/Qwen2.5-1.5B-Instruct"
if [ -L "$model_dir" ]; then
  rm "$model_dir"
fi

[ -f "$model_dir/config.json" ] || \
  huggingface-cli download Qwen/Qwen2.5-1.5B-Instruct \
    --local-dir "$model_dir"
