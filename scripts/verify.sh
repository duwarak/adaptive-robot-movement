#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
"${PYTHON:-python}" -m pytest -q
exec "${PYTHON:-python}" -m adaptive_robot verify "$@"
