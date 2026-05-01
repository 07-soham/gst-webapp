"""
launcher.py — Entry point for the packaged .exe
Opens the Streamlit app in the default browser.
"""

import sys
import os
import threading
import webbrowser
import time


def resource_path(relative_path):
    """Resolve path for both dev and PyInstaller bundle."""
    try:
        base_path = sys._MEIPASS
    except AttributeError:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)


def run_streamlit():
    os.chdir(resource_path("."))
    from streamlit.web import cli as stcli
    sys.argv = [
        "streamlit", "run",
        resource_path("app.py"),
        "--server.headless=true",
        "--server.port=8501",
        "--browser.gatherUsageStats=false",
    ]
    stcli.main()


if __name__ == "__main__":
    t = threading.Thread(target=run_streamlit, daemon=True)
    t.start()
    time.sleep(4)
    webbrowser.open("http://localhost:8501")
    t.join()
