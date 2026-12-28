#!/usr/bin/env bash
# Launcher for ws.py on Linux. Uses the Python installed by toolchain/linux/install.sh.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TC="$(cd "$HERE/.." && pwd)"
export WS_REPO_ROOT="${WS_REPO_ROOT:-$(cd "$TC/.." && pwd)}"

PY="$TC/linux/tools/python/bin/python3"
if [ ! -x "$PY" ]; then
    if command -v python3 >/dev/null 2>&1; then
        echo "[WARN] $PY not found, using system python3 (run $(basename "$TC")/linux/install.sh to install the toolchain)" >&2
        PY="$(command -v python3)"
    else
        echo "[ERROR] Toolchain not installed. Run: $(basename "$TC")/linux/install.sh" >&2
        exit 1
    fi
fi

exec "$PY" "$HERE/ws.py" "$@"
