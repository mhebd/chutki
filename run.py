"""Start Chutki from anywhere: .venv/bin/python run.py [--background]"""
import sys

from chutki.ui import ChutkiApp

sys.exit(ChutkiApp().run(sys.argv))
