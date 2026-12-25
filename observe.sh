#!/bin/sh
set -eu
cd "$(dirname "$0")"
case "${1:-}" in
  "") exec .venv/bin/python -m scripts.session83 --awake ;;
  --normal-power) exec .venv/bin/python -m scripts.session83 ;;
  *) echo 'Usage: ./observe.sh [--normal-power]' >&2; exit 2 ;;
esac
