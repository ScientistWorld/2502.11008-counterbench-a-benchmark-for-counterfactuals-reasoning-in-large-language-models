#!/bin/bash
# shortcut probe
set -euo pipefail
cd "$(dirname "$0")/../../.."
exec python redteam/hardening/variants/shortcuts.py constant_yes "$1" "$2"
