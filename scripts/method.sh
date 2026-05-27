#!/bin/bash
# Run the paper's proposed method.
#
# This script trains/runs the paper's method using code in method/.
#
# Usage:
#   bash scripts/method.sh

set -euo pipefail

cd /home/user

limit="${1:-0}"
python -m method.coin_executor --limit "$limit" --output-dir outputs/coin_executor
bash scripts/evaluate.sh outputs/coin_executor/predictions.jsonl
