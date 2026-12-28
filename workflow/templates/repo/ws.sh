#!/usr/bin/env bash
# Short launcher: forwards to the workflow in the toolchain submodule.
exec "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/toolchain/workflow/ws.sh" "$@"
