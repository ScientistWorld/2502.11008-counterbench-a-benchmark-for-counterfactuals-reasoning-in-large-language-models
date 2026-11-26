#!/bin/bash
# Download all data and models needed for this environment.
# Run on a node with internet access before submitting compute jobs.
# Idempotent: every file is skipped if it is already present.
#
# Estimated total download size: 15.5 GB (CounterBench ~1.6 MB, Qwen2.5-7B-Instruct ~15.2 GB)

set -euo pipefail

cd "$(dirname "$0")/.."

mkdir -p data/downloads

fetch() {  # fetch <url> <dest>
  local url="$1" dest="$2"
  if [ -s "$dest" ]; then
    return 0
  fi
  curl -L --fail --retry 3 -o "$dest.part" "$url"
  mv "$dest.part" "$dest"
}

# CounterBench (the paper's released benchmark)
cb="https://huggingface.co/datasets/CounterBench/CounterBench/resolve/main"
for f in README.md data_balanced_alpha_V1.json data_balanced_backdoor_V2.json \
         meta_model_alpha_V1.json meta_model_backdoor_V2.json; do
  fetch "$cb/$f" "data/downloads/$f"
done

# Local LLM used by the reference method and the LLM baselines
model_dir="data/downloads/Qwen2.5-7B-Instruct"
if [ -L "$model_dir" ]; then
  rm "$model_dir"
fi
mkdir -p "$model_dir"
qw="https://huggingface.co/Qwen/Qwen2.5-7B-Instruct/resolve/main"
for f in config.json generation_config.json tokenizer.json tokenizer_config.json vocab.json \
         merges.txt LICENSE README.md model.safetensors.index.json \
         model-00001-of-00004.safetensors model-00002-of-00004.safetensors \
         model-00003-of-00004.safetensors model-00004-of-00004.safetensors; do
  fetch "$qw/$f" "$model_dir/$f"
done
