"""
OVERLAY STUDIO - shared widgets (TitleBar, Sidebar, controls)
NOTE FOR FUTURE AI / DEVELOPERS (Rule 4):
TitleBar: frameless-window chrome. Drag = mousePress/mouseMove on this widget.
Window buttons emit signals the MainWindow wires to showMinimize/toggle max/
close-to-tray. Sidebar: nav rail with accent pill on the active item.
"""
from PySide6.QtCore import Qt, Signal, QSize
from PySide6.QtGui import QIcon, QPainter, QPixmap, QColor, QFont
from PySide6.QtWidgets import (
    QWidget, QHBoxLayout, QVBoxLayout, QLabel, QPushButton, QFrame,
    QToolButton, QGraphicsOpacityEffect, QSlider, QCheckBox
)

from theme import *
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from src.engine.sound_manager import SoundManager, play_sound


# ---------------------------------------------------------------- icons (authored SVG, one stroke style)
def _icon_pixmap(svg, color, size=16):
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    svg_colored = svg.replace("{c}", color)
    from PySide6.QtSvg import QSvgRenderer
    r = QSvgRenderer(svg_colored.encode())
    r.render(p)
    p.end()
    return pm

ICONS = {
    "home": '<svg viewBox="0 0 16 16" xmlns="http://www.w3.org/2000/svg"><path d="M2.5 7.5 8 2.5l5.5 5V13a1 1 0 0 1-1 1h-3v-4h-3v4h-3a1 1 0 0 1-1-1Z" fill="none" stroke="{c}" stroke-width="1.5" stroke-linejoin="round"/></svg>',
    "studio": '<svg viewBox="0 0 16 16" xmlns="http://www.w3.org/2000/svg"><rect x="1.5" y="2.5" width="13" height="9" rx="1.5" fill="none" stroke="{c}" stroke-width="1.5"/><path d="M5 14h6" stroke="{c}" stroke-width="1.5" stroke-linecap="round"/></svg>',
    "ai": '<svg viewBox="0 0 16 16" xmlns="http://www.w3.org/2000/svg"><path d="M8 1.5 9.6 6l4.4.3-3.4 2.9 1.1 4.3L8 11l-3.7 2.5 1.1-4.3L2 6.3 6.4 6Z" fill="none" stroke="{c}" stroke-width="1.4" stroke-linejoin="round"/></svg>',
    "decor": '<svg viewBox="0 0 16 16" xmlns="http://www.w3.org/2000/svg"><path d="M8 1.5v13M3 4.5l10 7M13 4.5l-10 7" stroke="{c}" stroke-width="1.4" stroke-linecap="round"/><circle cx="8" cy="8" r="1.6" fill="{c}"/></svg>',
}

WIN_ICONS = {
    "min": '<svg viewBox="0 0 12 12"><path d="M2 6h8" stroke="{c}" stroke-width="1.4" stroke-linecap="round"/></svg>',
    "max": '<svg viewBox="0 0 12 12"><rect x="2.5" y="2.5" width="7" height="7" rx="1" fill="none" stroke="{c}" stroke-width="1.4"/></svg>',
    "close": '<svg viewBox="0 0 12 12"><path d="M3 3l6 6M9 3l-6 6" stroke="{c}" stroke-width="1.4" stroke-linecap="round"/></svg>',
}


class TitleBar(QWidget):
    """Custom frameless chrome: brand left, window controls right."""
    minimizeClicked = Signal()
    maximizeClicked = Signal()
    closeClicked = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(44)
        self._drag = None
        root = QHBoxLayout(self)
        root.setContentsMargins(S4, 0, 0, 0)
        root.setSpacing(0)

        # Brand mark: small amber square + wordmark
        brand = QWidget()
        brand.setFixedHeight(44)
        bl = QHBoxLayout(brand)
        bl.setContentsMargins(S3, 0, S3, 0)
        bl.setSpacing(S2 + 2)
        mark = QLabel()
        mark.setFixedSize(10, 10)
        mark.setStyleSheet(f"background: {ACCENT}; border-radius: 2px;")
        bl.addWidget(mark)
        word = QLabel("Overlay Studio")
        word.setFont(QFont(*F_BODY_MED))
        word.setStyleSheet(f"color: {FG}; letter-spacing: 0.4px; background: transparent;")
        bl.addWidget(word)
        root.addWidget(brand)
        root.addStretch(1)

        # Window controls
        for key, sig in (("min", self.minimizeClicked), ("max", self.maximizeClicked), ("close", self.closeClicked)):
            btn = QToolButton()
            btn.setFixedSize(40, 44)
            btn.setIcon(QIcon(_icon_pixmap(WIN_ICONS[key], FG_2)))
            btn.setAutoRaise(True)
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(sig.emit)
            if key == "close":
                btn.setStyleSheet("QToolButton:hover { background: #c0392b; }"
                                  "QToolButton:hover { }"
                                  f"QToolButton {{ border: none; }}"
                                  "QToolButton::hover { background: #d64545; }")
            else:
                btn.setStyleSheet(f"QToolButton {{ border: none; }} QToolButton:hover {{ background: {SURFACE_2}; }}")
            root.addWidget(btn)

    # ---- frameless drag
    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self._drag = e.globalPosition().toPoint() - self.window().frameGeometry().topLeft()
            e.accept()

    def mouseMoveEvent(self, e):
        if self._drag is not None and e.buttons() & Qt.LeftButton:
            self.window().move(e.globalPosition().toPoint() - self._drag)
            e.accept()

    def mouseReleaseEvent(self, e):
        self._drag = None

    def mouseDoubleClickEvent(self, e):
        self.maximizeClicked.emit()


class NavRail(QFrame):
    """Sidebar: brand-free (title bar owns brand), icon+label nav, active pill."""
    PAGE_HOME, PAGE_STUDIO, PAGE_AI, PAGE_CUSTOM = range(4)

    navigate = Signal(int)

    ITEMS = [
        ("home", "Home", PAGE_HOME),
        ("studio", "Studio", PAGE_STUDIO),
        ("ai", "AI Create", PAGE_AI),
        ("decor", "Custom Overlay", PAGE_CUSTOM),
    ]

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedWidth(216)
        self.setStyleSheet(f"QFrame {{ background: {SURFACE}; border-right: 1px solid {BORDER}; }}")
        root = QVBoxLayout(self)
        root.setContentsMargins(S3, S5 + S2, S3, S4)
        root.setSpacing(2)

        self._buttons = []
        for icon_key, label, page_id in self.ITEMS:
            btn = self._nav_button(icon_key, label, page_id)
            root.addWidget(btn)
            self._buttons.append(btn)

        root.addStretch(1)

        # Minimal sound settings block (matches existing design)
        sound_frame = QFrame()
        sound_frame.setStyleSheet(f"QFrame {{ background: {SURFACE_2}; border: 1px solid {BORDER}; border-radius: 6px; }}")
        sf = QVBoxLayout(sound_frame)
        sf.setContentsMargins(S2, S2, S2, S2)
        sf.setSpacing(S2)
        s_hdr = QHBoxLayout()
        s_lbl = QLabel("Sound Effects")
        s_lbl.setFont(QFont(*F_CAPTION))
        s_lbl.setStyleSheet(f"color: {FG};")
        s_hdr.addWidget(s_lbl)
        s_hdr.addStretch(1)
        self.sound_chk = QCheckBox()
        self.sound_chk.setChecked(True)
        self.sound_chk.setStyleSheet(f"QCheckBox::indicator {{ width:14px;height:14px; border-radius:3px; border:1px solid {BORDER}; background:{INSET}; }} QCheckBox::indicator:checked {{ background:{ACCENT}; border-color:{ACCENT}; }}")
        self.sound_chk.toggled.connect(lambda v: (SoundManager.instance().set_enabled(v), play_sound("toggle") if v else None))
        s_hdr.addWidget(self.sound_chk)
        sf.addLayout(s_hdr)

        self.vol_slider = QSlider(Qt.Horizontal)
        self.vol_slider.setRange(0, 100)
        self.vol_slider.setValue(70)
        self.vol_slider.setStyleSheet(f"QSlider::groove:horizontal {{ background:{INSET}; height:4px; border-radius:2px; }} QSlider::handle:horizontal {{ background:{ACCENT}; border-radius:5px; width:10px; height:10px; margin:-3px 0; }}")
        self.vol_slider.valueChanged.connect(lambda v: SoundManager.instance().set_volume(v / 100.0))
        sf.addWidget(self.vol_slider)

        prev_btn = QPushButton("Preview")
        prev_btn.setCursor(Qt.PointingHandCursor)
        prev_btn.setFixedHeight(24)
        prev_btn.setStyleSheet(f"QPushButton {{ background:{SURFACE}; color:{FG_2}; border:1px solid {BORDER}; border-radius:4px; font-size:11px; }} QPushButton:hover {{ background:{BORDER}; color:{FG}; }}")
        prev_btn.clicked.connect(lambda: play_sound("click"))
        sf.addWidget(prev_btn)

        root.addWidget(sound_frame)

        # Bottom decorative icon pattern (no text)
        foot = QHBoxLayout()
        foot.setContentsMargins(S2, S3, S2, 0)
        decor = QLabel("◈  ◇  ◈")
        decor.setAlignment(Qt.AlignCenter)
        decor.setStyleSheet(f"color: {FG_3}; font-size: 11px;")
        foot.addWidget(decor)
        root.addLayout(foot)

        self.set_active(self.PAGE_HOME)

    def _nav_button(self, icon_key, label, page_id):
        btn = QPushButton(f"  {label}")
        btn.setIcon(QIcon(_icon_pixmap(ICONS[icon_key], FG_2)))
        btn.setIconSize(QSize(16, 16))
        btn.setCheckable(True)
        btn.setCursor(Qt.PointingHandCursor)
        btn.setFixedHeight(36)
        btn.setFont(QFont(*F_BODY_MED))
        btn.setStyleSheet(self._qss(active=False))
        btn.clicked.connect(lambda _=False, pid=page_id: self.navigate.emit(pid))
        return btn

    def _qss(self, active):
        if active:
            return f"""
                QPushButton {{
                    background: {SURFACE_2}; color: {FG};
                    border: none; border-radius: 6px; text-align: left;
                    padding: 0 {S3}px; margin: 0 {S1}px;
                }}
                QPushButton::icon {{ }}
            """
        return f"""
            QPushButton {{
                background: transparent; color: {FG_2};
                border: none; border-radius: 6px; text-align: left;
                padding: 0 {S3}px; margin: 0 {S1}px;
            }}
            QPushButton:hover {{ background: {SURFACE_2}; color: {FG}; }}
        """

    def set_active(self, page_id):
        for btn, (icon_key, label, pid) in zip(self._buttons, self.ITEMS):
            active = (pid == page_id)
            btn.setChecked(active)
            color = FG if active else FG_2
            btn.setIcon(QIcon(_icon_pixmap(ICONS[icon_key], color)))
            btn.setStyleSheet(self._qss(active))
