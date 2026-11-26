#!/bin/bash
# Run the paper's method (CoIn prompting, scripts/methods/coin.sh) on the
# paper's data and on the train slice.

set -euo pipefail

cd "$(dirname "$0")/.."

bash scripts/evaluate.sh coin
bash scripts/evaluate_train.sh coin
