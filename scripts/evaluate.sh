#!/bin/bash
# Paper-data check: runs registered methods (scripts/methods/<name>.sh) on the
# released CounterBench alpha benchmark (1,000 questions, the paper's own data
# and wording) and writes scoring/scores.json. Not the ranked test.
#
#   bash scripts/evaluate.sh                 # every registered method
#   bash scripts/evaluate.sh coin standard   # only these (merged into the file)
#
# Self-contained: uses only eval/ and data/ (never method/).

set -euo pipefail

cd "$(dirname "$0")/.."

mkdir -p scoring
python -m eval.evaluate_counterbench "$@"
