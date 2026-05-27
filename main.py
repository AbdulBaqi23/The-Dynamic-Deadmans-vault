import sys
from services.daemon import run
from gui.app import start_gui

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "daemon":
        # Run daemon only (no GUI) — foreground blocking mode
        run()
    else:
        # Default: launch GUI (daemon can be toggled from sidebar)
        start_gui()
