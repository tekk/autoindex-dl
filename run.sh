#!/usr/bin/env bash
# Usage: ./run.sh <URL> [--dest ./mirror] [--concurrency auto|N] [other args]
set -euo pipefail

# Choose Python
if command -v python3 >/dev/null 2>&1; then PY=python3
elif command -v python >/dev/null 2>&1; then PY=python
else
  echo "Python not found." >&2
  exit 1
fi

# Create venv if missing
if [ ! -d ".venv" ]; then
  "$PY" -m venv .venv
fi

# Activate venv
# shellcheck disable=SC1091
. ".venv/bin/activate"

# Upgrade pip and install deps
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

# Run
exec python main.py "$@"
