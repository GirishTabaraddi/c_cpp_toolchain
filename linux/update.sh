#!/usr/bin/env bash
# Optional: move the pins to the latest releases (all tools, or the ones named) and install them.
#   update.sh            update everything that has a newer release
#   update.sh gcc cmake  update only these
# Updates linux/tools.tsv AND windows/tools.tsv; commit both inside the toolchain repo afterwards.
exec "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/install.sh" update "$@"
