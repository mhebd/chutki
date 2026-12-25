#!/bin/sh
# Create .venv (keeps system GTK bindings visible) and install dependencies.
set -e
cd "$(dirname "$0")/.."
python3 -m venv --system-site-packages .venv
.venv/bin/pip install -r requirements.txt
