#!/bin/bash
# Reference method: CoIn prompting (the paper's method) on Qwen2.5-7B-Instruct, greedy.
# Contract: bash scripts/methods/<name>.sh <input.jsonl> <output.jsonl>
set -euo pipefail
cd "$(dirname "$0")/../.."
exec python -m method.coin "$1" "$2"
