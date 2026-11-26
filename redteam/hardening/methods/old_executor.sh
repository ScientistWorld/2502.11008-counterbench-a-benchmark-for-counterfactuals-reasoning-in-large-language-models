#!/bin/bash
# shortcut probe: the previous gym reference (CounterBench regex parser + forward chaining)
set -euo pipefail
cd "$(dirname "$0")/../../.."
exec python redteam/hardening/old_executor/run.py "$1" "$2"
