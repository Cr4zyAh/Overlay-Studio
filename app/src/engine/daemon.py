"""
OVERLAY STUDIO - background overlay daemon.

Why this exists: overlays must survive the UI closing (and the console closing).
The UI never owns overlay windows. It only writes the desired state to
%APPDATA%/OverlayStudio/state.json. This daemon runs detached, watches that file
and shows/hides the overlay windows on its own. When nothing is enabled it exits.

State file shape (written by the UI, read here):
    { "<overlay-id>": { "enabled": true, "reset": 0 }, ... }

Runtime file (written here, read by the UI):
    %APPDATA%/OverlayStudio/daemon.json -> { "pid": 1234, "overlays": ["<id>", ...] }
"""
import os
import sys
import json
import time
import atexit
import ctypes

os.environ.setdefault("QTWEBENGINE_CHROMIUM_FLAGS", "--no-sandbox")

HERE = os.path.dirname(os.path.abspath(__file__))
APP_DIR = getattr(sys, "_MEIPASS", None) or os.path.abspath(os.path.join(HERE, "..", ".."))
if APP_DIR not in sys.path:
    sys.path.insert(0, APP_DIR)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from PySide6.QtCore import QObject, QTimer, Qt
from PySide6.QtWidgets import QApplication
from overlay_window import OverlayWindow

from src import paths

STATE_DIR = paths.state_dir()
STATE_FILE = paths.state_file()
RUNTIME_FILE = paths.runtime_file()
RESOURCES_DIR = paths.overlays_dir()
CUSTOM_DIR = paths.custom_dir()


FULLSCREEN_POLL_MS = 400

# Shell / desktop classes that must never count as "fullscreen"
SHELL_CLASSES = {
    "Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd",
    "Windows.UI.Core.CoreWindow", "ApplicationFrameWindow", "MultitaskingView",
    "TaskSwitcherWnd", "XamlExplorerHostIslandWindow",
}


class _RECT(ctypes.Structure):
    _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                ("right", ctypes.c_long), ("bottom", ctypes.c_long)]


class _MONITORINFO(ctypes.Structure):
    _fields_ = [("cbSize", ctypes.c_ulong), ("rcMonitor", _RECT),
                ("rcWork", _RECT), ("dwFlags", ctypes.c_ulong)]


def _window_fullscreen_on_monitor(hwnd, monitor_rect):
    """True if hwnd covers the given monitor rect (a real fullscreen app)."""
    user32 = ctypes.windll.user32
    if not hwnd or not user32.IsWindowVisible(hwnd) or user32.IsIconic(hwnd):
        return False
    cls = ctypes.create_unicode_buffer(256)
    user32.GetClassNameW(hwnd, cls, 256)
    if cls.value in SHELL_CLASSES:
        return False

    rect = _RECT()
    if not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
        return False
    tol = 2
    return (rect.left <= monitor_rect.left + tol and rect.top <= monitor_rect.top + tol
            and rect.right >= monitor_rect.right - tol and rect.bottom >= monitor_rect.bottom - tol)


def _primary_monitor_rect():
    user32 = ctypes.windll.user32
    hmon = user32.MonitorFromPoint(0, 0, 2)  # MONITOR_DEFAULTTONEAREST at origin
    info = _MONITORINFO()
    info.cbSize = ctypes.sizeof(_MONITORINFO)
    user32.GetMonitorInfoW(hmon, ctypes.byref(info))
    return info.rcMonitor


def pid_alive(pid):
    if not pid:
        return False
    try:
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.OpenProcess(0x1000, False, int(pid))  # QUERY_LIMITED_INFORMATION
        if not handle:
            return False
        code = ctypes.c_ulong()
        kernel32.GetExitCodeProcess(handle, ctypes.byref(code))
        kernel32.CloseHandle(handle)
        return code.value == 259  # STILL_ACTIVE
    except Exception:
        return False


def load_registry():
    registry = {}
    scan_dirs = [RESOURCES_DIR]
    if os.path.isdir(CUSTOM_DIR):
        scan_dirs.append(CUSTOM_DIR)
    for sd in scan_dirs:
        if not os.path.isdir(sd):
            continue
        for folder in os.listdir(sd):
            folder_path = os.path.join(sd, folder)
            manifest_path = os.path.join(folder_path, "overlay.json")
            if not os.path.isfile(manifest_path):
                continue
            try:
                with open(manifest_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                oid = data.get("id", folder)
                registry[oid] = {
                    "path": folder_path,
                    "entry": data.get("entry", "index.html"),
                    "height": data.get("window", {}).get("height", 65),
                }
            except Exception as e:
                print(f"[daemon] manifest error {manifest_path}: {e}", flush=True)
    return registry


class OverlayDaemon(QObject):
    def __init__(self):
        super().__init__()
        self.registry = load_registry()
        self.windows = {}        # id -> OverlayWindow
        self.reset_seen = {}     # id -> reset token
        self._last_mtime = None
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.poll)
        self.timer.start(200)    # 5 checks/sec, one stat() call each: effectively free
        self._hidden_for_fullscreen = False
        self.fs_timer = QTimer(self)
        self.fs_timer.timeout.connect(self._check_fullscreen)
        self.fs_timer.start(FULLSCREEN_POLL_MS)

    # ------------------------------------------------------------ state
    def read_state(self):
        try:
            with open(STATE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}

    def _enabled_ids(self, state):
        return [oid for oid, v in state.items() if isinstance(v, dict) and v.get("enabled")]

    def write_runtime(self):
        try:
            os.makedirs(STATE_DIR, exist_ok=True)
            tmp = RUNTIME_FILE + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump({"pid": os.getpid(), "overlays": sorted(self.windows.keys())}, f)
            os.replace(tmp, RUNTIME_FILE)
        except Exception as e:
            print(f"[daemon] runtime write failed: {e}", flush=True)

    # ------------------------------------------------------------ fullscreen hide
    def _check_fullscreen(self):
        if not self.windows:
            return
        try:
            hwnd = ctypes.windll.user32.GetForegroundWindow()
            fullscreen = _window_fullscreen_on_monitor(hwnd, _primary_monitor_rect())
        except Exception:
            fullscreen = False

        if fullscreen and not self._hidden_for_fullscreen:
            for w in self.windows.values():
                w.hide()
            self._hidden_for_fullscreen = True
        elif not fullscreen and self._hidden_for_fullscreen:
            for w in self.windows.values():
                w.show()
            self._hidden_for_fullscreen = False

    # ------------------------------------------------------------ window control
    def _spawn(self, oid):
        item = self.registry.get(oid)
        if not item:
            return
        entry_path = os.path.join(item["path"], item["entry"])
        if not os.path.isfile(entry_path):
            return

        window = OverlayWindow(entry_path)
        screen = QApplication.primaryScreen().availableGeometry()
        height = item["height"]
        window.set_position(screen.x(), screen.y() + screen.height() - height, screen.width(), height)
        if not self._hidden_for_fullscreen:
            window.show()
        self.windows[oid] = window

    def _kill(self, oid):
        window = self.windows.pop(oid, None)
        if window is not None:
            try:
                window.hide()
                window.close()
                window.deleteLater()
            except Exception:
                pass
        self.reset_seen.pop(oid, None)

    def poll(self):
        try:
            mtime = os.path.getmtime(STATE_FILE)
        except OSError:
            mtime = None

        if mtime != self._last_mtime:
            self._last_mtime = mtime
            state = self.read_state()
            enabled = self._enabled_ids(state)

            # Stop anything no longer enabled
            for oid in list(self.windows.keys()):
                if oid not in enabled:
                    self._kill(oid)

            # Start anything newly enabled / restart on reset token change
            for oid in enabled:
                token = state.get(oid, {}).get("reset", 0)
                if oid not in self.windows:
                    self._spawn(oid)
                    self.reset_seen[oid] = token
                elif self.reset_seen.get(oid) != token:
                    self._kill(oid)
                    self._spawn(oid)
                    self.reset_seen[oid] = token

            self.write_runtime()

            if not self.windows:
                # Nothing left to show: exit so no background process lingers
                QTimer.singleShot(0, QApplication.instance().quit)
                return

        self.write_runtime()


def _cleanup_runtime():
    try:
        if os.path.exists(RUNTIME_FILE):
            with open(RUNTIME_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if data.get("pid") == os.getpid():
                os.remove(RUNTIME_FILE)
    except Exception:
        pass


def main():
    # Single instance: if another daemon is alive, just exit
    try:
        if os.path.exists(RUNTIME_FILE):
            with open(RUNTIME_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            other = data.get("pid")
            if other and other != os.getpid() and pid_alive(other):
                return 0
    except Exception:
        pass

    atexit.register(_cleanup_runtime)

    QApplication.setQuitOnLastWindowClosed(False)
    app = QApplication(sys.argv)
    daemon = OverlayDaemon()
    daemon.poll()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
