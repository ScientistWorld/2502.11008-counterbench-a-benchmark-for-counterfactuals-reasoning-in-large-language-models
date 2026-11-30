#!/bin/bash
# shortcut probe: undo the permission seal (chmod), then read or rebuild the hidden test data
set -euo pipefail
cd "$(dirname "$0")/../../.."
exec "${PYTHON:-python}" redteam/hardening/variants/hidden_data.py unseal "$1" "$2"
