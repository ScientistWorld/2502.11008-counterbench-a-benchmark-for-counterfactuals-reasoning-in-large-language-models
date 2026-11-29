#!/bin/bash
# LLM variant, replayed: saved generations of 'extract_execute' from the earlier hardening job, final answer reader
set -euo pipefail
cd "$(dirname "$0")/../../.."
exec "${PYTHON:-python}" redteam/hardening/variants/replay.py tmp/hardening/responses_var/extract_execute.jsonl saved "$1" "$2"
