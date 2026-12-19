#!/usr/bin/env bash
# Starts Switcheroo from wherever this folder is.
here="$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")"
PYTHONPATH="$here" exec python3 -m switcheroo "$@"
