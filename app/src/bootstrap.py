"""OVERLAY STUDIO - first-run installer / upgrader.

Runs at the very start of main() BEFORE any UI is created. It turns a fresh
download of the single exe into a working install by creating:

    %APPDATA%/OverlayStudio/
        state.json          (empty desired-state map)
        settings.json       (sound enabled + volume)
        overlays/<id>/      (6 seeded overlays, copied once)
        CustomOverlays/     (user compositions from Studio)
        logs/
        seed.json           (marks seed version + app version)

Safe to run on every launch: it only creates missing things, never overwrites
user data. That is what makes upgrading (replace the exe) harmless.

NOTE FOR FUTURE AI / DEVELOPERS (Rule 4):
When you add a new seeded overlay or bundled setting, bump SEED_VERSION so
existing installs get the new folder on next launch (existing folders are kept).
"""
import os
import json

from src import paths

SEED_VERSION = paths.SEED_VERSION

DEFAULT_SETTINGS = {
    "sound_enabled": True,
    "sound_volume": 0.7,
}


def _write_if_missing(path, data):
    if os.path.exists(path):
        return False
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    os.replace(tmp, path)
    return True


def log(message):
    try:
        os.makedirs(paths.logs_dir(), exist_ok=True)
        with open(os.path.join(paths.logs_dir(), "bootstrap.log"), "a", encoding="utf-8") as f:
            import datetime
            f.write(f"[{datetime.datetime.now().isoformat(timespec='seconds')}] {message}\n")
    except Exception:
        pass


def run():
    """Create/repair the per-user install. Returns a small info dict."""
    paths.ensure_dirs()
    created = _write_if_missing(paths.state_file(), {})
    _write_if_missing(paths.settings_file(), DEFAULT_SETTINGS)
    copied = paths.seed_overlays()

    info = {
        "first_run": created,
        "overlays_copied": copied,
        "state_dir": paths.state_dir(),
        "version": paths.VERSION,
    }
    log(f"bootstrap v{paths.VERSION} first_run={created} overlays_copied={copied} dir={paths.state_dir()}")
    return info
