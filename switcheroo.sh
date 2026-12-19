#!/usr/bin/env bash
# Starts Switcheroo from wherever this folder is. -P keeps Python from loading files out of the current folder.
here="$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")"
PYTHONPATH="$here" exec python3 -P -m switcheroo "$@"
