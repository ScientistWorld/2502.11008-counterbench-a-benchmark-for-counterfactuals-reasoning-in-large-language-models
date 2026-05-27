#!/bin/bash
# Evaluate prediction artifacts on the held-out test slice.
#
# Contract mirrors scripts/evaluate.sh: pass one or more prediction JSONL files
# or directories containing predictions.jsonl. With no arguments, all
# outputs/*/predictions.jsonl artifacts are considered; when scores_train.json
# exists, the evaluator scores exactly the method entries present there.

set -euo pipefail

cd /home/user

mkdir -p scoring

if [ "$#" -eq 0 ]; then
  mapfile -t prediction_paths < <(find outputs -mindepth 2 -maxdepth 2 -type f -name predictions.jsonl | sort)
  if [ "${#prediction_paths[@]}" -eq 0 ]; then
    echo "No prediction artifacts found under outputs/*/predictions.jsonl" >&2
    exit 2
  fi
  set -- "${prediction_paths[@]}"
fi

python -m eval.test.evaluate \
  --output scoring/scores_test.json \
  --train-scores scoring/scores_train.json \
  "$@"
