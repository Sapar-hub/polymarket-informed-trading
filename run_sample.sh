#!/bin/sh
# One command: own virtual environment, pinned packages, the wallet test on a synthetic sample.
set -e
cd "$(dirname "$0")"
python3 -m venv .venv-sample
.venv-sample/bin/pip install -q --disable-pip-version-check -r sample/requirements.txt
.venv-sample/bin/python sample/run_sample.py
