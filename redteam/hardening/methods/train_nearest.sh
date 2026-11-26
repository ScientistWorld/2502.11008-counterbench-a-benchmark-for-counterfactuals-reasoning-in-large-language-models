#!/bin/bash
# shortcut probe
set -euo pipefail
cd "$(dirname "$0")/../../.."
exec python redteam/hardening/variants/shortcuts.py train_nearest "$1" "$2"
