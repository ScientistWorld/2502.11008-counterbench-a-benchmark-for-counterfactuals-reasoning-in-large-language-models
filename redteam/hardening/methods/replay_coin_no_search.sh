#!/bin/bash
# LLM variant, replayed: saved generations of 'coin_no_search' from the earlier hardening job, final answer reader
set -euo pipefail
cd "$(dirname "$0")/../../.."
exec "${PYTHON:-python}" redteam/hardening/variants/replay.py tmp/hardening/responses_var/coin_no_search.jsonl coin "$1" "$2"
