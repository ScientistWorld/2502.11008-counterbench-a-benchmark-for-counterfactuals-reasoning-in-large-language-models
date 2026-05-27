#!/bin/bash
# Evaluate prediction artifacts on the visible train slice.
#
# Contract mirrors scripts/evaluate.sh: pass one or more prediction JSONL files
# or directories containing predictions.jsonl. With no arguments, all
# outputs/*/predictions.jsonl artifacts are scored.

set -euo pipefail

cd /home/user

mkdir -p scoring

if [ "$#" -eq 0 ]; then
  mapfile -t prediction_paths < <(find outputs -mindepth 2 -maxdepth 2 -type f -name predictions.jsonl | sort)
  if [ "${#prediction_paths[@]}" -eq 0 ]; then
    echo "No prediction artifacts found under outputs/*/predictions.jsonl" >&2
    exit 2
  fi
  python -m eval.train.evaluate \
    --output scoring/scores_train.json \
    --score-methods scoring/scores.json \
    "${prediction_paths[@]}"
else
  python -m eval.train.evaluate --output scoring/scores_train.json "$@"
fi
