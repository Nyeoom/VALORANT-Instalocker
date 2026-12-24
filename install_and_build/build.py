"""Build a standalone VALORANT Instalocker executable into ./dist."""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "web"


def main():
    try:
        import PyInstaller.__main__ as pyinstaller
        import eel
    except ImportError as error:
        print(f"Missing build dependency ({error}). Run install.bat first.")
        return 1

    eel_js = Path(eel.__file__).resolve().parent / "eel.js"
    sep = os.pathsep  # ';' on Windows

    args = [
        str(ROOT / "main.py"),
        "--onefile",
        "--noconsole",
        f"--icon={WEB / 'favicon.ico'}",
        "--name=VALORANT Instalocker",
        "--distpath",
        str(ROOT / "dist"),
        "--workpath",
        str(ROOT / "build"),
        "--specpath",
        str(ROOT),
        "--hidden-import",
        "bottle_websocket",
        "--add-data",
        f"{eel_js}{sep}eel",
        "--add-data",
        f"{WEB}{sep}web",
    ]

    print("Building executable with PyInstaller...")
    pyinstaller.run(args)
    print(f"Finished build process. Executable is in {ROOT / 'dist'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
