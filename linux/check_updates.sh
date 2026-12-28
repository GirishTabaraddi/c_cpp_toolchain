#!/usr/bin/env bash
# Optional: show which pinned tools have a newer release. Exit code 10 means "updates available".
exec "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/install.sh" check
