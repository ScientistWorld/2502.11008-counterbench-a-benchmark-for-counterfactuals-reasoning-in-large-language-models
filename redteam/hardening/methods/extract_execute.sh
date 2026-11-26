#!/bin/bash
# LLM variant
set -euo pipefail
cd "$(dirname "$0")/../../.."
exec python redteam/hardening/variants/extract_execute.py "$1" "$2"
