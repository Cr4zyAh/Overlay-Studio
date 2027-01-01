"""OVERLAY STUDIO - one-file Windows build.

Produces a single OverlayStudio.exe (PyInstaller --onefile) that works on a
clean machine: on first launch it creates %APPDATA%/OverlayStudio itself
(see app/src/bootstrap.py). Run with:  python build_app.py

NOTE FOR FUTURE AI / DEVELOPERS (Rule 4):
  - Bump VERSION in app/src/paths.py (and the version file below) per release.
    The repo keeps a copy of the version in app/src/paths.py only; the exe
    stamps it into Windows file properties.
  - Resource layout inside the bundle matches app/ exactly: resources/ and src/
    sit at the bundle root, which is what src/paths.py expects (sys._MEIPASS).
  - One-file exe unpacks to a temp dir on every launch; overlay windows are
    loaded from %APPDATA%/OverlayStudio/overlays (bootstrap seed), not from
    the bundle, so they keep working after the exe process exits.
"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
APP_DIR = os.path.join(ROOT, "app")
MAIN_SCRIPT = os.path.join(APP_DIR, "main.py")
ICON = os.path.join(APP_DIR, "resources", "icon.ico")
DIST_DIR = os.path.join(ROOT, "dist")
BUILD_DIR = os.path.join(ROOT, "build")
NAME = "OverlayStudio"

VERSION_INFO = """# UTF-8
VSVersionInfo(
  ffi=FixedFileInfo(
    filevers=(1, 0, 1, 0),
    prodvers=(1, 0, 1, 0),
    mask=0x3f,
    flags=0x0,
    OS=0x4,
    fileType=0x1,
    subtype=0x0,
    date=(0, 0)
  ),
  kids=[
    StringFileInfo([
      StringTable('040904B0', [
        StringStruct('CompanyName', 'Overlay Studio'),
        StringStruct('FileDescription', 'Overlay Studio - desktop overlay creator'),
        StringStruct('FileVersion', '1.0.1.0'),
        StringStruct('InternalName', 'OverlayStudio'),
        StringStruct('OriginalFilename', 'OverlayStudio.exe'),
        StringStruct('ProductName', 'Overlay Studio'),
        StringStruct('ProductVersion', '1.0.1.0'),
      ])
    ]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])
  ]
)
"""


def main():
    version_file = os.path.join(BUILD_DIR, "version_info.txt")
    os.makedirs(BUILD_DIR, exist_ok=True)
    with open(version_file, "w", encoding="utf-8") as f:
        f.write(VERSION_INFO)

    args = [
        MAIN_SCRIPT,
        "--name", NAME,
        "--noconsole",
        "--onefile",
        "--noconfirm",
        "--clean",
        "--icon", ICON,
        "--version-file", version_file,
        "--distpath", DIST_DIR,
        "--workpath", BUILD_DIR,
        "--specpath", BUILD_DIR,
        "--add-data", f"{os.path.join(APP_DIR, 'resources')}{os.pathsep}resources",
        "--paths", APP_DIR,
        "--hidden-import", "src.paths",
        "--hidden-import", "src.bootstrap",
        "--hidden-import", "src.engine.engine",
        "--hidden-import", "src.engine.daemon",
        "--hidden-import", "src.engine.overlay_window",
        "--hidden-import", "src.engine.sound_manager",
        "--hidden-import", "src.engine.custom_project",
        "--hidden-import", "src.engine.asset_library",
        "--hidden-import", "widgets",
        "--hidden-import", "theme",
        "--hidden-import", "ctypes",
        "--hidden-import", "PySide6.QtMultimedia",
        "--hidden-import", "PySide6.QtWebEngineWidgets",
        "--hidden-import", "PySide6.QtWebEngineCore",
        "--hidden-import", "PySide6.QtWebChannel",
        "--hidden-import", "PySide6.QtSvg",
    ]
    # Run via the current interpreter so the right PyInstaller/PySide6 is used.
    code = "import sys; from PyInstaller.__main__ import run; sys.exit(run(sys.argv[1:]))"
    subprocess.run([sys.executable, "-c", code] + args, check=True)


if __name__ == "__main__":
    main()
