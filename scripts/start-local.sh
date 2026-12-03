#!/bin/sh
set -eu
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd -P)
cd "$ROOT"
PYTHON=${PYTHON:-python3}
command -v "$PYTHON" >/dev/null 2>&1 || { printf '%s\n' '请先安装 Python 3.12 或更高版本。' >&2; exit 1; }
exec "$PYTHON" scripts/bootstrap.py "$@"
