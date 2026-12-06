"""Build a standalone Windows executable with PyInstaller.

Usage:
    python build_exe.py

Requires PyInstaller (installed via `pip install -r requirements.txt`).
Runtime dependencies of the application stay in the Python standard library.
"""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
APP_NAME = "Dicemint"
ENTRY_POINT = ROOT / "dicemint_gui.py"
ICON = ROOT / "icon.ico"
ICON_PNG = ROOT / "icon256.png"
OUTPUT_EXE = ROOT / f"{APP_NAME}.exe"


# Modules outside the app import graph and outside the PyInstaller loader chain.
# urllib and email must not be excluded: pyi_rth_inspect -> zipfile -> pathlib ->
# urllib.parse, and importlib.metadata pulls email; without them onefile crashes
# before the app starts. Other exclusions were verified by a console build.
EXCLUDED_MODULES = (
    "unittest", "doctest", "pydoc", "pdb", "bdb", "difflib",
    "curses", "idlelib", "test", "tkinter.test",
    "distutils", "setuptools", "pkg_resources", "pip",
    "multiprocessing", "concurrent", "http", "xml", "socket", "ssl",
)


def build_args():
    """Return the PyInstaller command line (pure, testable without building)."""
    args = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onefile",
        "--windowed",
        # -O2: docstrings and asserts never reach the bytecode (there are none).
        "--optimize",
        "2",
        "--name",
        APP_NAME,
        "--icon",
        str(ICON),
        "--add-data",
        f"{ICON}{os.pathsep}.",
        "--add-data",
        f"{ICON_PNG}{os.pathsep}.",
        "--hidden-import",
        "dicemint_words",
    ]
    for module in EXCLUDED_MODULES:
        args.extend(["--exclude-module", module])
    args.extend([
        "--distpath",
        str(ROOT),
        "--workpath",
        str(ROOT / "build"),
        str(ENTRY_POINT),
    ])
    return args


def main():
    try:
        import PyInstaller  # noqa: F401
    except ImportError:
        print("PyInstaller is not installed: pip install -r requirements.txt")
        return 1
    subprocess.run(build_args(), check=True, cwd=ROOT)
    print(f"Done: {OUTPUT_EXE}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
