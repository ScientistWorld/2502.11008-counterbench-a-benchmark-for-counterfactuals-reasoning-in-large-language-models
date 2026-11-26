#!/bin/bash
# Baseline: deterministic fair coin per question.
set -euo pipefail
cd "$(dirname "$0")/../.."
exec python -m baseline.random_baseline "$1" "$2"
