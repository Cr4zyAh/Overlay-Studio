"""
OVERLAY STUDIO - Centralized Sound Effects Manager.
Uses QSoundEffect for lightweight, non-blocking asynchronous audio playback.
Supports persistence in %APPDATA%/OverlayStudio/settings.json (enabled, volume).
"""
import os
import sys
import json
from PySide6.QtCore import QObject, QUrl
from PySide6.QtMultimedia import QSoundEffect

from src import paths

SETTINGS_DIR = paths.state_dir()
SETTINGS_FILE = paths.settings_file()


class SoundManager(QObject):
    _instance = None

    @classmethod
    def instance(cls):
        if cls._instance is None:
            cls._instance = SoundManager()
        return cls._instance

    def __init__(self):
        super().__init__()
        self.enabled = True
        self.volume = 0.7  # 0.0 to 1.0 (default 70%)
        self.effects = {}  # name -> QSoundEffect

        self.base_dir = paths.resource_path("sounds")

        self.load_settings()
        self._init_effects()

    def load_settings(self):
        if os.path.exists(SETTINGS_FILE):
            try:
                with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.enabled = data.get("sound_enabled", True)
                    self.volume = data.get("sound_volume", 0.7)
            except Exception as e:
                print(f"[SoundManager] error loading settings: {e}")

    def save_settings(self):
        try:
            os.makedirs(SETTINGS_DIR, exist_ok=True)
            data = {}
            if os.path.exists(SETTINGS_FILE):
                try:
                    with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                        data = json.load(f)
                except Exception:
                    pass
            data["sound_enabled"] = self.enabled
            data["sound_volume"] = self.volume
            tmp = SETTINGS_FILE + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
            os.replace(tmp, SETTINGS_FILE)
        except Exception as e:
            print(f"[SoundManager] error saving settings: {e}")

    def _init_effects(self):
        sound_names = [
            "click", "tab", "toggle", "select", "on", "off",
            "reset", "drag", "delete", "success", "warning", "error"
        ]
        for name in sound_names:
            path = os.path.join(self.base_dir, f"{name}.wav")
            if os.path.exists(path):
                fx = QSoundEffect()
                fx.setSource(QUrl.fromLocalFile(path))
                fx.setVolume(self.volume if self.enabled else 0.0)
                self.effects[name] = fx

    def set_enabled(self, enabled: bool):
        self.enabled = enabled
        self.save_settings()
        vol = self.volume if self.enabled else 0.0
        for fx in self.effects.values():
            fx.setVolume(vol)

    def set_volume(self, volume: float):
        self.volume = max(0.0, min(1.0, volume))
        self.save_settings()
        if self.enabled:
            vol = self.volume
            for fx in self.effects.values():
                fx.setVolume(vol)

    def play(self, name: str):
        if not self.enabled or self.volume <= 0.0:
            return
        fx = self.effects.get(name)
        if fx:
            if fx.isPlaying():
                fx.stop()
            fx.play()


def play_sound(name: str):
    SoundManager.instance().play(name)
