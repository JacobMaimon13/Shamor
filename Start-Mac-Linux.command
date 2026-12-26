#!/bin/sh
set -eu
cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ]; then
  printf 'Run Setup-Mac-Linux.command first.\n'
  exit 1
fi
exec .venv/bin/python app.py
