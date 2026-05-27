#!/bin/bash
# Evaluation script — the standard way to evaluate work in this environment.
#
# This script must be SELF-CONTAINED using only code in eval/.
# Do NOT import from method/ — evaluate.sh must work even when the
# paper's method code is hidden from a scientist agent.
#
# Design it so that anyone following the same output format can run
# this script to evaluate their results.
#
# OUTPUT CONTRACT: This script MUST write scoring/scores.json containing
# a JSON dict nested by experiment, e.g.:
#   {"imagenet_classification": {"top1_accuracy": 82.1, "top5_accuracy": 94.8}}
# Experiment and metric names must match the keys in scoring/reference.json.
# This file is read by the system for automated comparison.
#
# Example usage:
#   ./evaluate.sh                                                   # evaluate discovered reference-method predictions
#   ./evaluate.sh outputs/my_method/predictions.jsonl               # evaluate explicit prediction artifacts
#
# Called from run.sh after training, or independently.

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

python -m eval.evaluate_counterbench "$@"
