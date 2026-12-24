"""Install the Python dependencies needed to run and build VALORANT Instalocker."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REQUIREMENTS = ROOT / "requirements.txt"


def main():
    if sys.version_info[:3] == (3, 10, 0):
        raise SystemExit(
            "Python 3.10.0 has known issues with PyInstaller "
            "(https://github.com/pyinstaller/pyinstaller/issues/6301). "
            "Use another Python version."
        )

    print(f"Installing dependencies from {REQUIREMENTS}")
    subprocess.check_call(
        [sys.executable, "-m", "pip", "install", "-r", str(REQUIREMENTS)]
    )
    print("Installed!")


if __name__ == "__main__":
    main()
