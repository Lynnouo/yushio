#!/bin/sh
# Read-only staged comparison. Call from an existing workflow using a trusted copy.
set -eu
if [ "$#" -ne 2 ] || [ -z "$1" ] || [ -z "$2" ]; then
    printf '%s\n' 'Usage: sh _pre-commit-hook.sh MANIFEST.json REPORT.json' >&2
    exit 2
fi
case "$1" in -*) exit 2 ;; esac
case "$2" in -*) exit 2 ;; esac
here=$(CDPATH= cd -P "$(dirname "$0")" && pwd -P)
exec python3 -I -B "$here/_build-script-templates/build_audit_data.py" "$1" --staged "$2"
