#!/bin/bash
# Run a baseline method from the paper.
#
# Baselines are simple reference methods the paper compares against. 
# Implement this only if applicable, i.e. the paper has baselines.
# You do not need to implement all baselines to begin — 
# just enough to validate that the evaluation pipeline works 
# and provide a reference point. You can decide to expand more baselines later.
# Each baseline must be actually run and scored through evaluate.sh
# so the numbers are verified, not self-reported.
# You can decide what this baseline script should do yourself.
#
# Usage:
#   bash scripts/baseline.sh <name>

set -euo pipefail

cd /home/user

name="${1:-random}"
case "$name" in
  random)
    output_dir="outputs/random_baseline"
    python -m baseline.random_baseline --output-dir "$output_dir"
    ;;
  standard_llm)
    limit="${2:-100}"
    output_dir="outputs/standard_llm"
    python -m baseline.standard_llm --limit "$limit" --output-dir "$output_dir"
    ;;
  *)
    echo "Unknown baseline: $name" >&2
    exit 2
    ;;
esac

bash scripts/evaluate.sh "$output_dir/predictions.jsonl"
