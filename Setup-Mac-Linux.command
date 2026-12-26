#!/bin/sh
set -eu
cd "$(dirname "$0")"
PYTHON="${SHAMOR_PYTHON:-python3}"
"$PYTHON" -c 'import sys; assert (3,10) <= sys.version_info[:2] <= (3,12), "Install Python 3.10-3.12 first"'
"$PYTHON" -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
printf '\nReady. Run Start-Mac-Linux.command and install a model in the app.\n'
printf 'Optional terminal fallback: .venv/bin/python setup_model.py\n'
