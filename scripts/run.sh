#!/bin/bash
# Example job script submitted via the end-of-turn YAML block.
#
# This runs inside the compute container with:
#   - Your workspace mounted at /home/user
#   - GPU(s) available
#   - No internet access
#
# Make sure all data, code, and dependencies are already in the
# workspace or baked into the container before submitting.

set -euo pipefail

cd /home/user

limit="${LOCAL_LLM_LIMIT:-100}"

bash scripts/reproduce.sh
python -m baseline.standard_llm --limit "$limit" --output-dir outputs/standard_llm
python -m method.coin_llm --limit "$limit" --output-dir outputs/coin_llm
bash scripts/evaluate.sh \
  outputs/random_baseline/predictions.jsonl \
  outputs/coin_executor/predictions.jsonl \
  outputs/standard_llm/predictions.jsonl \
  outputs/coin_llm/predictions.jsonl
python validate.py --compare
