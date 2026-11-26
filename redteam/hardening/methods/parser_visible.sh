#!/bin/bash
# shortcut probe: hand-written parser for every visible wording
set -euo pipefail
cd "$(dirname "$0")/../../.."
exec python redteam/hardening/variants/parser_visible.py "$1" "$2"
