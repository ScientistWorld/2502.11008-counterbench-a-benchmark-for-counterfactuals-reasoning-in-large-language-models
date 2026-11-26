#!/bin/bash
# Baseline: standard prompting (answer directly) on the same LLM, greedy.
set -euo pipefail
cd "$(dirname "$0")/../.."
exec python -m baseline.standard_llm "$1" "$2"
