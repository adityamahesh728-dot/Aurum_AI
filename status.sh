#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PATH="/usr/local/bin:/opt/homebrew/bin:$PATH"
test -x .venv/bin/python || { echo "See README.md for Python setup"; exit 1; }
exec .venv/bin/python -m scripts.ops12 status "$@"
