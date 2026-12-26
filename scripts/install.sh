#!/bin/sh
# Add Chutki to the app menu.
set -e
cd "$(dirname "$0")/.."
.venv/bin/python -c "from chutki import autostart as a; a.write(a.MENU, a.entry()); print('Added', a.MENU)"
