"""Starts Postly. Run `python start.py` (or `python3 start.py` on a Mac).

To choose the admin: `python start.py admin NAME`, with the name you signed up with.

The first time, it makes a private Python folder (.venv) and installs what's
needed. After that it just starts the app.
"""
import os
import subprocess
import sys
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PYTHON = ROOT / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
DONE = ROOT / ".venv" / "installed.txt"
NEEDED = ROOT / "backend" / "requirements.txt"


def main():
    if sys.version_info < (3, 11):
        sys.exit("Postly needs Python 3.11 or newer. Get it from https://www.python.org/downloads/")

    # Install again only if requirements.txt has changed.
    if not DONE.exists() or DONE.read_text() != NEEDED.read_text():
        print("First start: installing what Postly needs. This can take a minute.")
        venv.create(ROOT / ".venv", with_pip=True)
        subprocess.run([PYTHON, "-m", "pip", "install", "-q", "-r", NEEDED], check=True)
        DONE.write_text(NEEDED.read_text())

    if len(sys.argv) > 1:
        if len(sys.argv) != 3 or sys.argv[1] != "admin":
            sys.exit("To start Postly: python start.py\nTo choose the admin: python start.py admin NAME")
        sys.exit(subprocess.run([PYTHON, "-m", "backend.choose_admin", sys.argv[2].lower()], cwd=ROOT).returncode)

    print("\nPostly opens at http://127.0.0.1:5004  (press Ctrl+C here to stop it)\n")
    try:
        sys.exit(subprocess.run([PYTHON, "-m", "uvicorn", "backend.main:app", "--port", "5004", "--log-level", "warning"], cwd=ROOT).returncode)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError:
        sys.exit("Installing didn't work. Check your internet connection and run this again.")
