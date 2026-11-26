#!/bin/bash
# Run a baseline (standard | random) on the paper's data and on the train slice.
#
#   bash scripts/baseline.sh standard
#   bash scripts/baseline.sh random

set -euo pipefail

cd "$(dirname "$0")/.."

name="${1:-random}"
case "$name" in
  standard|random) ;;
  *) echo "Unknown baseline: $name (expected standard or random)" >&2; exit 2 ;;
esac
bash scripts/evaluate.sh "$name"
bash scripts/evaluate_train.sh "$name"
