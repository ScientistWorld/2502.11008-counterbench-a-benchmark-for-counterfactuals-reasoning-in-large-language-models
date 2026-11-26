#!/bin/bash
# Hidden test. Takes no arguments.
#
# Runs every method registered as scripts/methods/<name>.sh on the held-out
# questions that only eval/test/ holds, then scores the returned answers and
# writes scoring/scores_test.json (one entry per method, per experiment).
# A method that fails (non-zero exit, no output, impossible rows) is scored 0.0
# on every metric. LLM-based methods need a GPU.

set -euo pipefail

cd "$(dirname "$0")/.."

mkdir -p scoring
rm -f scoring/scores_test.json
python -I eval/test/evaluate.py
