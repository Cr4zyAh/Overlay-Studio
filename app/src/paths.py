"""OVERLAY STUDIO - single source of truth for paths and app version.

Two locations matter:
  * BUNDLED   - read-only data shipped inside the exe (one-file PyInstaller
                unpacks it to sys._MEIPASS) or inside app/ when running from source.
  * STATE_DIR - the writable "installed" folder in %APPDATA%/OverlayStudio.
                Created on first launch by bootstrap.py; user data lives here so
                upgrading the exe never touches it.

NOTE FOR FUTURE AI / DEVELOPERS (Rule 4):
Never build paths by hand elsewhere - import from here. Adding a new seeded
resource? Put it under app/resources/ and bump SEED_VERSION in bootstrap.py.
"""
import os
import sys
import shutil

APP_NAME = "Overlay Studio"
APP_ID = "OverlayStudio"
VERSION = "1.0.1"
SEED_VERSION = 1  # bump when bundled seed overlays change


def is_frozen():
    return getattr(sys, "frozen", False)


def bundled_dir():
    """Folder containing the read-only resources (exe bundle or app/ source)."""
    if is_frozen():
        return getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
    return os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def resource_path(*parts):
    return os.path.join(bundled_dir(), "resources", *parts)


def state_dir():
    """%APPDATA%/OverlayStudio - the writable per-user folder."""
    appdata = os.environ.get("APPDATA") or os.path.join(os.path.expanduser("~"), "AppData", "Roaming")
    return os.path.join(appdata, APP_ID)


def state_file():
    return os.path.join(state_dir(), "state.json")


def runtime_file():
    return os.path.join(state_dir(), "daemon.json")


def settings_file():
    return os.path.join(state_dir(), "settings.json")


def overlays_dir():
    return os.path.join(state_dir(), "overlays")


def custom_dir():
    return os.path.join(state_dir(), "CustomOverlays")


def logs_dir():
    return os.path.join(state_dir(), "logs")


def icon_file():
    for name in ("icon.ico", "icon.png"):
        p = resource_path(name)
        if os.path.isfile(p):
            return p
    return ""


def ensure_dirs():
    for d in (state_dir(), overlays_dir(), custom_dir(), logs_dir()):
        os.makedirs(d, exist_ok=True)


def seed_overlays(force=False):
    """Copy bundled seed overlays into %APPDATA% once per seed version.

    Existing user overlays are never overwritten - only missing folders are
    copied, so a new exe upgrade can add new bundled overlays safely.
    Returns the number of folders copied.
    """
    import json
    src_root = resource_path("overlays")
    dst_root = overlays_dir()
    marker = os.path.join(state_dir(), "seed.json")
    if not os.path.isdir(src_root):
        return 0

    current = {}
    if os.path.isfile(marker):
        try:
            with open(marker, "r", encoding="utf-8") as f:
                current = json.load(f)
        except Exception:
            current = {}

    if not force and current.get("seedVersion") == SEED_VERSION:
        return 0

    copied = 0
    for folder in os.listdir(src_root):
        src = os.path.join(src_root, folder)
        if not os.path.isdir(src):
            continue
        dst = os.path.join(dst_root, folder)
        if os.path.exists(dst):
            continue  # keep the user's copy / edits
        try:
            shutil.copytree(src, dst)
            copied += 1
        except Exception as e:
            print(f"[seed] failed to copy {folder}: {e}")

    try:
        current["seedVersion"] = SEED_VERSION
        current["appVersion"] = VERSION
        with open(marker, "w", encoding="utf-8") as f:
            json.dump(current, f, indent=2)
    except Exception as e:
        print(f"[seed] failed to write marker: {e}")
    return copied
