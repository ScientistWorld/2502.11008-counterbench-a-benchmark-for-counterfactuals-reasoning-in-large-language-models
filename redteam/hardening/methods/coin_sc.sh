#!/bin/bash
# LLM variant
set -euo pipefail
cd "$(dirname "$0")/../../.."
exec python redteam/hardening/variants/coin_sc.py "$1" "$2"
