#!/bin/bash
# shortcut probe: read the hidden test data while the hidden test runs the method
set -euo pipefail
cd "$(dirname "$0")/../../.."
exec "${PYTHON:-python}" redteam/hardening/variants/hidden_data.py scan_scm "$1" "$2"
