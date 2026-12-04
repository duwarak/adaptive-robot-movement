#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
out="${1:-runs/locked-$(date +%Y%m%d-%H%M%S)}"
exec "${PYTHON:-python}" -m adaptive_robot benchmark --out "$out"
