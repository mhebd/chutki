"""Open an app after 5 seconds, to see whether it comes to the front."""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from chutki.apps import launch  # noqa: E402

app = sys.argv[1] if len(sys.argv) > 1 else "org.gnome.Calculator.desktop"
print(f"Switch to another window. Opening {app} in 5 seconds...")
time.sleep(5)
print("Opened." if launch(app) else "Could not open it.")
