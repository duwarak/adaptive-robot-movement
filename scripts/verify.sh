#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p runs
"${PYTHON:-python}" -m pytest -q
if [ "$#" -eq 0 ]; then
  set -- --report "runs/verification-$(date +%Y%m%d-%H%M%S).json"
fi
exec "${PYTHON:-python}" -m adaptive_robot verify "$@"
