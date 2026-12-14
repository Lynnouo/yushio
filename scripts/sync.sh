#!/usr/bin/env bash
# Old bidirectional copying could import a private profile or overwrite local edits.
set -eu
root="$(cd "$(dirname "$0")/.." && pwd)"
case "${1:-check}" in
  check|diff) exec python3 -I -B "$root/scripts/build_derived.py" --check ;;
  *) printf '%s\n' 'No private sync. Use install.py for a reviewed, one-way installation.' >&2; exit 2 ;;
esac
