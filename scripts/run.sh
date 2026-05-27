#!/bin/bash
# Re-run the packaged reproduction and validators in the compute container.

set -euo pipefail

cd /home/user

bash scripts/reproduce.sh
python validate.py --compare
bash scripts/evaluate_train.sh
bash scripts/evaluate_test.sh
python validate.py --compare
