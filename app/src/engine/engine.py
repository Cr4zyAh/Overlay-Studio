"""
OVERLAY STUDIO - engine (UI-side controller).

The UI does NOT own overlay windows anymore. All it does is:
  1. write the desired state to %APPDATA%/OverlayStudio/state.json
  2. make sure the background daemon (daemon.py) is running

The daemon shows/hides the overlays itself, survives the UI closing, and exits
when no overlay is enabled. State lives in the same file on both sides, so the
UI always shows the truth after a restart.
"""
import os
import sys
import json
import ctypes
from PySide6.QtCore import QObject, Signal

from src import paths

STATE_DIR = paths.state_dir()
STATE_FILE = paths.state_file()
RUNTIME_FILE = paths.runtime_file()
RESOURCES_DIR = paths.overlays_dir()
DAEMON_SCRIPT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "engine", "daemon.py")


def _pid_alive(pid):
    if not pid:
        return False
    try:
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.OpenProcess(0x1000, False, int(pid))
        if not handle:
            return False
        code = ctypes.c_ulong()
        kernel32.GetExitCodeProcess(handle, ctypes.byref(code))
        kernel32.CloseHandle(handle)
        return code.value == 259
    except Exception:
        return False


class OverlayEngine(QObject):
    overlay_state_changed = Signal(str, bool)
    registry_updated = Signal()

    def __init__(self, resources_path=None):
        super().__init__()
        self.registry = {}
        self.state = {}

        self.resources_path = resources_path or RESOURCES_DIR
        self.state_file = STATE_FILE

        os.makedirs(os.path.dirname(self.state_file), exist_ok=True)
        self.load_registry()
        self.load_state()

    # ------------------------------------------------------------ registry
    def load_registry(self):
        if not os.path.isdir(self.resources_path):
            return
        scan_dirs = [self.resources_path]
        custom_dir = os.path.join(STATE_DIR, "CustomOverlays")
        if os.path.isdir(custom_dir):
            scan_dirs.append(custom_dir)
        for sd in scan_dirs:
            if not os.path.isdir(sd):
                continue
            for folder in os.listdir(sd):
                folder_path = os.path.join(sd, folder)
                manifest_path = os.path.join(folder_path, "overlay.json")
                if os.path.isdir(folder_path) and os.path.exists(manifest_path):
                    try:
                        with open(manifest_path, "r", encoding="utf-8") as f:
                            data = json.load(f)
                        oid = data.get("id", folder)
                        self.registry[oid] = {
                            "id": oid,
                            "name": data.get("name", folder),
                            "category": data.get("category", "misc"),
                            "description": data.get("description", ""),
                            "path": folder_path,
                            "preview_path": os.path.join(folder_path, "preview.svg"),
                            "manifest": data,
                        }
                    except Exception as e:
                        print(f"Error loading {manifest_path}: {e}")

    # ------------------------------------------------------------ state file
    def load_state(self):
        self.state = {}
        if os.path.exists(self.state_file):
            try:
                with open(self.state_file, "r", encoding="utf-8") as f:
                    self.state = json.load(f)
            except Exception as e:
                print(f"Error loading state: {e}")
                self.state = {}

    def save_state(self):
        try:
            tmp = self.state_file + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self.state, f, indent=2)
            os.replace(tmp, self.state_file)
        except Exception as e:
            print(f"Error saving state: {e}")

    # ------------------------------------------------------------ daemon
    def _daemon_alive(self):
        try:
            with open(RUNTIME_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            return _pid_alive(data.get("pid"))
        except Exception:
            return False

    def _ensure_daemon(self):
        """Start the daemon detached if it isn't already running."""
        if self._daemon_alive():
            return
        try:
            import subprocess

            if getattr(sys, "frozen", False):
                # One-file exe: relaunch ourselves with the daemon flag
                exe = sys.executable
                args = [exe, "--overlay-daemon"]
            else:
                python = sys.executable
                # pythonw.exe = no console window for the background process
                pythonw = python.replace("python.exe", "pythonw.exe")
                if os.path.exists(pythonw):
                    python = pythonw
                args = [python, DAEMON_SCRIPT]

            CREATE_NO_WINDOW = 0x08000000
            DETACHED_PROCESS = 0x00000008
            subprocess.Popen(
                args,
                shell=False,
                creationflags=DETACHED_PROCESS | CREATE_NO_WINDOW,
                close_fds=True,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except Exception as e:
            print(f"Failed to start overlay daemon: {e}")

    # ------------------------------------------------------------ public API
    def enable_overlay(self, overlay_id):
        if overlay_id not in self.registry:
            print(f"Overlay {overlay_id} not found in registry")
            return False

        item = self.registry[overlay_id]
        entry_path = os.path.join(item["path"], item["manifest"].get("entry", "index.html"))
        if not os.path.exists(entry_path):
            print(f"Entry {entry_path} not found")
            return False

        self.state[overlay_id] = {"enabled": True, "reset": self.state.get(overlay_id, {}).get("reset", 0)}
        self.save_state()
        self._ensure_daemon()
        self.overlay_state_changed.emit(overlay_id, True)
        return True

    def disable_overlay(self, overlay_id):
        if overlay_id in self.state:
            self.state[overlay_id]["enabled"] = False
            self.save_state()
        self.overlay_state_changed.emit(overlay_id, False)
        return True

    def reset_overlay(self, overlay_id):
        if overlay_id not in self.registry:
            return False
        token = self.state.get(overlay_id, {}).get("reset", 0) + 1
        self.state[overlay_id] = {"enabled": True, "reset": token}
        self.save_state()
        self._ensure_daemon()
        self.overlay_state_changed.emit(overlay_id, True)
        return True

    def is_enabled(self, overlay_id):
        entry = self.state.get(overlay_id)
        if isinstance(entry, dict):
            if entry.get("enabled"):
                return True
            if entry.get("enabled") is False:
                return False
        return bool(entry)

    def get_available_overlays(self):
        result = []
        for oid, item in self.registry.items():
            result.append({
                "id": oid,
                "name": item["name"],
                "category": item["category"],
                "description": item["description"],
                "preview_path": item.get("preview_path"),
                "enabled": self.is_enabled(oid),
            })
        return result
