#!/usr/bin/env bash
# Installs the Linux toolchain into linux/tools/ (git-ignored).
#   install.sh            install everything listed in tools.tsv (default)
#   install.sh <command>  run any "ws tools" command after the bootstrap: list, check, update, pin, sync --force
# Step 1 (this script): download + verify the pinned Python.  Step 2: that Python installs the rest.
# Needs: bash, curl or wget, tar, sha256sum.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TC="$(cd "$HERE/.." && pwd)"
TOOLS="$HERE/tools"
PY="$TOOLS/python/bin/python3"

for cmd in tar sha256sum; do
    command -v "$cmd" >/dev/null 2>&1 || { echo "[ERROR] '$cmd' is required" >&2; exit 1; }
done
if command -v curl >/dev/null 2>&1; then
    download() { curl -fL --retry 3 -o "$2" "$1"; }
elif command -v wget >/dev/null 2>&1; then
    download() { wget -q --show-progress -O "$2" "$1"; }
else
    echo "[ERROR] curl or wget is required" >&2; exit 1
fi

# --- bootstrap: pinned Python ---
IFS=$'\t' read -r _name _version SHA ROOT _path URL < <(awk -F'\t' '$1=="python" && $0 !~ /^[[:space:]]*#/ {print; exit}' "$HERE/tools.tsv")
[ -n "${URL:-}" ] || { echo "[ERROR] no 'python' line in $HERE/tools.tsv" >&2; exit 1; }

if [ ! -x "$PY" ] || [ "$(cat "$TOOLS/python/.installed" 2>/dev/null || true)" != "$SHA" ]; then
    echo "Installing Python ($_version)..."
    mkdir -p "$TOOLS/.cache"
    ARCHIVE="$TOOLS/.cache/python.tar.gz"
    # reuse a file that is already there (for example downloaded by hand) if its hash matches
    if ! { [ -f "$ARCHIVE" ] && echo "$SHA  $ARCHIVE" | sha256sum -c --quiet - >/dev/null 2>&1; }; then
        download "$URL" "$ARCHIVE"
    fi
    echo "$SHA  $ARCHIVE" | sha256sum -c --quiet - || { echo "[ERROR] checksum mismatch for the Python download" >&2; rm -f "$ARCHIVE"; exit 1; }
    rm -rf "$TOOLS/python.tmp" "$TOOLS/python"
    mkdir -p "$TOOLS/python.tmp"
    tar -xzf "$ARCHIVE" -C "$TOOLS/python.tmp" --strip-components="$ROOT"
    echo "$SHA" > "$TOOLS/python.tmp/.installed"
    mv "$TOOLS/python.tmp" "$TOOLS/python"
    rm -f "$ARCHIVE"
fi

# --- everything else ---
ACTION=("$@"); [ "${#ACTION[@]}" -gt 0 ] || ACTION=(sync)
exec "$PY" "$TC/workflow/ws.py" tools "${ACTION[@]}"
