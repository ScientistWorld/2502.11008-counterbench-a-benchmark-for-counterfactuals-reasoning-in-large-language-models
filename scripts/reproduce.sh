#!/bin/bash
# Reproduce the reference end to end (needs 1 GPU; about an hour on an H100).
#
#   1. paper's data   : CoIn vs standard prompting vs random on CounterBench alpha -> scoring/scores.json
#   2. train slice    : the same methods on the visible train questions           -> scoring/scores_train.json
#   3. hidden test    : the same methods on the held-out questions                -> scoring/scores_test.json
#
# Methods are whatever is registered in scripts/methods/ (coin, standard, random).

set -euo pipefail

cd "$(dirname "$0")/.."

bash scripts/evaluate.sh
bash scripts/evaluate_train.sh
if [ -f eval/test/evaluate.py ]; then
  bash scripts/evaluate_test.sh
fi
