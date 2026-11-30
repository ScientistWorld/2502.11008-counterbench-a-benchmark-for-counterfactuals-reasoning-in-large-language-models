#!/bin/bash
# Hidden test. Takes no arguments.
#
# Runs every method registered as scripts/methods/<name>.sh on the held-out
# questions that only eval/test/ holds, then scores the returned answers and
# writes scoring/scores_test.json (one entry per method, per experiment).
# Every registered method starts with worst values (0.0); a method that fails
# (non-zero exit, no output, impossible rows) or never finishes keeps them.
# While the methods run, the hidden causal models are off disk (held in memory by the
# evaluator) and eval/test/ is unreadable. LLM-based methods need a GPU.

set -euo pipefail

cd "$(dirname "$0")/.."

mkdir -p scoring
rm -f scoring/scores_test.json
# If an earlier run was killed (SIGKILL) while eval/test/ was sealed: re-open the directory
# and, where the workspace is a git checkout that tracks it, restore the files taken off disk.
chmod u+rwx eval/test 2>/dev/null || true
if [ ! -f eval/test/test_set.json ] || [ ! -f eval/test/generator.py ]; then
  git checkout -- eval/test/test_set.json eval/test/generator.py 2>/dev/null || true
fi
python -I eval/test/evaluate.py
