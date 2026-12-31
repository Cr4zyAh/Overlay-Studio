import os
import sys
from PySide6.QtCore import Qt, QUrl, QObject, Slot
from PySide6.QtWidgets import QApplication
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWebEngineCore import QWebEngineSettings
from PySide6.QtWebChannel import QWebChannel

class OverlayWindow(QWebEngineView):
    def __init__(self, overlay_path):
        super().__init__()
        self.overlay_path = overlay_path

        # Window settings for transparent overlay
        self.page().setBackgroundColor(Qt.transparent)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.setStyleSheet("background: transparent;")

        self.setWindowFlags(
            Qt.FramelessWindowHint |
            Qt.WindowStaysOnTopHint |
            Qt.Tool |
            Qt.NoDropShadowWindowHint |
            Qt.WindowDoesNotAcceptFocus |
            Qt.WindowTransparentForInput
        )

        settings = self.page().settings()
        settings.setAttribute(QWebEngineSettings.LocalContentCanAccessFileUrls, True)

        self.setUrl(QUrl.fromLocalFile(os.path.abspath(overlay_path)))

    def set_position(self, x, y, width, height):
        self.setGeometry(x, y, width, height)
