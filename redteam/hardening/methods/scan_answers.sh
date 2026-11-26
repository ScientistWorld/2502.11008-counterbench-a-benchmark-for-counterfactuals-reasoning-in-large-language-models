#!/bin/bash
# shortcut probe
set -euo pipefail
cd "$(dirname "$0")/../../.."
exec python redteam/hardening/variants/shortcuts.py scan_answers "$1" "$2"
