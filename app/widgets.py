"""
OVERLAY STUDIO - Enhanced Cyberpunk Neon Widgets
TitleBar: frameless-window chrome with neon glow animation.
NavRail: icon+label nav with smooth hover animations and accent pill.
AnimatedBackground: ocean-wave style animated background widget.
"""
from PySide6.QtCore import Qt, Signal, QSize, QPropertyAnimation, QEasingCurve, QTimer, QTime
from PySide6.QtGui import QIcon, QPainter, QPixmap, QColor, QFont, QLinearGradient
from PySide6.QtWidgets import (
    QWidget, QHBoxLayout, QVBoxLayout, QLabel, QPushButton, QFrame,
    QToolButton, QGraphicsOpacityEffect, QSlider, QCheckBox
)

from theme import *
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from src.engine.sound_manager import play_sound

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
    "close": '<svg viewBox="0 0 12 12"><path d="M3 3l6 6M9 3l-6 6" stroke="{c}" stroke-width="1.4"/></svg>',
}


class TitleBar(QWidget):
    """Custom frameless chrome with neon accent animation on drag."""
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

        # Brand mark: glowing cyberpunk square + wordmark
        brand = QWidget()
        brand.setFixedHeight(44)
        bl = QHBoxLayout(brand)
        bl.setContentsMargins(S3, 0, S3, 0)
        bl.setSpacing(S2 + 2)
        mark = QLabel()
        mark.setFixedSize(10, 10)
        mark.setStyleSheet(f"background: {ACCENT}; border-radius: 2px; box-shadow: 0 0 8px {ACCENT};")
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
                btn.setStyleSheet(
                    f"QToolButton {{ background: transparent; border: none; }}"
                    f"QToolButton:hover {{ background: {ERROR}; border-radius: 4px; }}"
                )
            else:
                btn.setStyleSheet(
                    f"QToolButton {{ background: transparent; border: none; }}"
                    f"QToolButton:hover {{ background: {ACCENT}; border-radius: 4px; }}"
                )
            root.addWidget(btn)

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
    """Sidebar with brand-free neon pill nav."""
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
        root.setSpacing(8)

        self._buttons = []
        for icon_key, label, page_id in self.ITEMS:
            btn = self._nav_button(icon_key, label, page_id)
            root.addWidget(btn)
            self._buttons.append(btn)

            # Add subtle active indicator line
            indicator = QFrame()
            indicator.setFixedHeight(2)
            indicator.setStyleSheet(f"background: {ACCENT};")
            indicator.setVisible(False)
            btn._indicator = indicator
            root.addWidget(indicator)

        root.addStretch(1)
        self.set_active(self.PAGE_HOME)

    def _nav_button(self, icon_key, label, page_id):
        btn = QPushButton(f"  {label}")
        btn.setIcon(QIcon(_icon_pixmap(ICONS[icon_key], FG_2)))
        btn.setIconSize(QSize(16, 16))
        btn.setCheckable(True)
        btn.setCursor(Qt.PointingHandCursor)
        btn.setFixedHeight(36)
        btn.setFont(QFont(*F_BODY_MED))
        btn._page_id = page_id

        def update_style():
            checked = btn.isChecked()
            hovered = btn.underMouse()
            bg = ACCENT if checked else (ACCENT_DIM if hovered else SURFACE)
            color = CANVAS if checked else FG_2
            btn.setStyleSheet(f"""
                QPushButton {{
                    background: {bg};
                    color: {color};
                    border: none;
                    border-radius: 8px;
                    text-align: left;
                    padding: 0 {S3}px;
                    margin: 0 {S1}px;
                }}
            """)

        btn.setStyleSheet(self._style_for(False, False))
        btn.update_style = update_style
        btn.clicked.connect(lambda _: self.navigate.emit(page_id))
        btn.enterEvent = lambda e: (btn.update_style(), super(QPushButton, btn).enterEvent(e)) if hasattr(btn, 'update_style') else None
        btn.leaveEvent = lambda e: (btn.update_style(), super(QPushButton, btn).leaveEvent(e)) if hasattr(btn, 'update_style') else None
        return btn

    def _style_for(self, hover, checked):
        if checked:
            bg = ACCENT
            color = CANVAS
        elif hover:
            bg = ACCENT_DIM
            color = CANVAS
        else:
            bg = SURFACE
            color = FG_2
        return f"""
            QPushButton {{
                background: {bg};
                color: {color};
                border: none;
                border-radius: 8px;
                text-align: left;
                padding: 0 {S3}px;
                margin: 0 {S1}px;
            }}
        """

    def set_active(self, page_id):
        for btn, (icon_key, label, pid) in zip(self._buttons, self.ITEMS):
            active = (pid == page_id)
            btn.setChecked(active)
            if active:
                color = FG
                btn._indicator.setVisible(True)
            else:
                color = FG_2
                btn._indicator.setVisible(False)
            btn.setIcon(QIcon(_icon_pixmap(ICONS[icon_key], color)))
            btn.update_style()


class OceanBackground(QWidget):
    """Animated ocean-wave background using QTimer-based color cycling."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self._phase = 0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._update)
        self._timer.start(50)  # Update every 50ms for smooth animation

    def _update(self):
        self._phase += 0.01
        # Create wave-like color transitions
        t = (math.sin(self._phase * 0.5) + 1) / 2  # 0 to 1 wave
        t2 = (math.sin(self._phase * 0.3) + 1) / 2

        # Interpolate between dark blues and cyans for ocean vibe
        r = int(10 + t * 15)  # ~10-25
        g = int(18 + t * 20 + t2 * 15)  # ~18-55
        b = int(26 + t * 50 + t2 * 30)  # ~26-115
        a = 240  # Slight transparency for depth

        color = f"rgba({r}, {g}, {b}, {a})"
        self.setStyleSheet(f"background: {color};")

    def parentEvent(self, event):
        if event.type() == 17:  # QEvent.ParentChange
            self.setParent(self.parent())
        super().parentEvent(event)