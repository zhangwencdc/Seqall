#!/usr/bin/env bash
# Seqall installer for Linux / macOS
set -euo pipefail

echo "==> Seqall installer"

PYTHON="${PYTHON:-python3}"
if ! command -v "$PYTHON" >/dev/null 2>&1; then
  echo "ERROR: python3 not found. Install Python >= 3.7 first." >&2
  exit 1
fi

echo "==> Installing seqall (editable)"
"$PYTHON" -m pip install --upgrade pip
"$PYTHON" -m pip install -e .

echo "==> Checking / installing bioinformatics dependencies"
# Best effort; uses conda > apt > direct as implemented in 'seqall env --install'
seqall env --install || echo "WARN: some dependencies could not be installed automatically; see README."

echo "==> Done. Try: seqall env"