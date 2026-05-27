#!/bin/bash
# Score all available prediction artifacts on the visible train split and
# held-out test split. Prediction artifacts are discovered by the wrappers.

set -euo pipefail

cd /home/user

bash scripts/evaluate_train.sh
bash scripts/evaluate_test.sh
