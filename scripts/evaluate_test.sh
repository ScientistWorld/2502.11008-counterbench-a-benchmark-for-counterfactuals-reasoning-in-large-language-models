#!/bin/bash
# Hidden test. Takes no arguments.
#
# Runs every method registered as scripts/methods/<name>.sh on the held-out
# questions that only eval/test/ holds, then scores the returned answers and
# writes scoring/scores_test.json (one entry per method, per experiment).
# Every registered method starts with worst values (0.0); a method that fails
# (non-zero exit, no output, impossible rows) or never finishes keeps them.
# eval/test/ is unreadable while the methods run. LLM-based methods need a GPU.

set -euo pipefail

cd "$(dirname "$0")/.."

mkdir -p scoring
rm -f scoring/scores_test.json
chmod u+rwx eval/test 2>/dev/null || true   # re-open the directory if an earlier run was killed while sealed
python -I eval/test/evaluate.py
