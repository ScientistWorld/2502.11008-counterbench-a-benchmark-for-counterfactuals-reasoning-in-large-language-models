#!/bin/bash
# Train slice (visible, labeled). Runs registered methods (scripts/methods/<name>.sh)
# on eval/train/train_set.json and writes scoring/scores_train.json.
#
#   bash scripts/evaluate_train.sh                 # every registered method
#   bash scripts/evaluate_train.sh coin my_method  # only these (merged into the file)

set -euo pipefail

cd "$(dirname "$0")/.."

mkdir -p scoring
python -m eval.train.evaluate "$@"
