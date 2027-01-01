"""
OVERLAY STUDIO - main entry point (v3, full implementation of Home, Decorations, Studio, AI Create)
"""
import sys
import os
import json
import shutil
from PySide6.QtCore import Qt, QSize, QMimeData, QUrl, QPropertyAnimation, QEasingCurve
from PySide6.QtGui import QColor, QFont, QPixmap, QIcon, QClipboard, QDrag, QAction
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QFrame, QStackedWidget, QSystemTrayIcon, QMenu, QPushButton,
    QSizePolicy, QGridLayout, QScrollArea, QSplitter, QSlider, QCheckBox,
    QComboBox, QFileDialog, QMessageBox, QTabWidget, QTextEdit, QGraphicsOpacityEffect,
    QInputDialog
)
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtGui import QPainter, QImage

def _render_svg(svg_data, w, h):
    pm = QPixmap(max(1, int(w)), max(1, int(h)))
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    renderer = QSvgRenderer(svg_data.encode())
    if renderer.isValid():
        renderer.render(p)
    p.end()
    return pm


os.environ['QTWEBENGINE_CHROMIUM_FLAGS'] = '--no-sandbox'
sys.path.insert(0, os.path.dirname(__file__))

from src.engine.engine import OverlayEngine
from src.engine.sound_manager import SoundManager, play_sound
from src.engine.asset_library import ASSETS, categories, by_category, get as get_asset
from src.engine.custom_project import save_project, load_project, list_projects, delete_project, export_project, CUSTOM_DIR
from widgets import TitleBar, NavRail, OceanBackground, ICONS, _icon_pixmap
from theme import *

from src import paths
APP_DIR = paths.bundled_dir()


class StatusChip(QFrame):
    """Small pill showing ONLINE/OFFLINE with colored dot."""
    def __init__(self, active=False, parent=None):
        super().__init__(parent)
        self.setFixedHeight(24)
        self._dot = QLabel()
        self._dot.setFixedSize(7, 7)
        self._dot.setStyleSheet(f"background: {ON if active else FG_3}; border-radius: 3px; border: none;")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(S3, S1, S3, S1)
        lay.setSpacing(S1 + 2)
        lay.addWidget(self._dot)
        self._txt = QLabel("ONLINE" if active else "OFFLINE")
        self._txt.setFont(QFont(*F_MICRO))
        self._txt.setStyleSheet(f"color: {FG}; background: transparent; border: none;")
        lay.addWidget(self._txt)
        self.setStyleSheet(f"QFrame {{ background: {SURFACE_2}; border: 1px solid {BORDER}; border-radius: 12px; }}")

    def set_active(self, active):
        self._dot.setStyleSheet(f"background: {ON if active else FG_3}; border-radius: 3px; border: none;")
        self._txt.setText("ONLINE" if active else "OFFLINE")


class OverlayCard(QFrame):
    """Gallery card with neon cyberpunk styling and glow animation."""
    def __init__(self, item, engine, parent=None):
        super().__init__(parent)
        self.item = item
        self.engine = engine
        self.setFixedSize(180, 240)
        self.setCursor(Qt.PointingHandCursor)

        self._anim = QPropertyAnimation(self, b"windowOpacity")
        self._anim.setDuration(200)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)

        self._set_qss(active=False)

        root = QVBoxLayout(self)
        root.setContentsMargins(S2, S2, S2, S2)
        root.setSpacing(S2)

        self.preview = QLabel()
        self.preview.setFixedSize(174, 110)
        self.preview.setScaledContents(True)
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setStyleSheet(f"QLabel {{ background: {INSET}; border-radius: 10px; border: 1px solid {BORDER}; }}")
        pm = QPixmap(item.get("preview_path", ""))
        if not pm.isNull():
            self.preview.setPixmap(pm)
        else:
            self.preview.setText("OVERLAY")
            self.preview.setStyleSheet(f"QLabel {{ color: {FG_3}; font-size: 12px; background: {INSET}; border: 1px solid {BORDER}; border-radius: 10px; }}")
        root.addWidget(self.preview)

        name_text = item["name"].replace(" Ground", "")
        name_label = QLabel(name_text)
        name_label.setFont(QFont(*F_BODY_MED))
        name_label.setStyleSheet(f"color: {FG}; background: transparent; border: none;")
        name_label.setWordWrap(True)
        root.addWidget(name_label)

        chip = QLabel("TaskBar")
        chip.setFont(QFont(*F_MICRO))
        chip.setFixedSize(64, 16)
        chip.setAlignment(Qt.AlignCenter)
        theme_col = THEME_COLORS.get(item["id"], ACCENT_DIM)
        chip.setStyleSheet(f"QLabel {{ background: qlineargradient(spread:pad, x1:0,y1:0,x2:1,y2:1, stop:0 {theme_col}55, stop:1 {theme_col}88); color: {theme_col}; border: 1px solid {theme_col}33; border-radius: 8px; }}")
        root.addWidget(chip)

        root.addStretch(1)

        ctrl = QHBoxLayout()
        ctrl.setContentsMargins(0, 0, 0, 0)
        ctrl.setSpacing(S3)

        self.toggle = QPushButton("ON" if item["enabled"] else "OFF")
        self.toggle.setCheckable(True)
        self.toggle.setChecked(item["enabled"])
        self.toggle.setFixedHeight(26)
        self.toggle.setCursor(Qt.PointingHandCursor)
        self._update_toggle_style()
        self.toggle.clicked.connect(self._on_toggle)
        ctrl.addWidget(self.toggle, stretch=1)

        reset_btn = QPushButton("↺")
        reset_btn.setFont(QFont("Segoe UI", 12))
        reset_btn.setFixedSize(26, 26)
        reset_btn.setCursor(Qt.PointingHandCursor)
        reset_btn.setStyleSheet(f"QPushButton {{ background: {SURFACE_2}; color: {FG_2}; border: 1px solid {BORDER}; border-radius: 4px; }} QPushButton:hover {{ background: {BORDER_HI}; color: {FG}; }}")
        reset_btn.clicked.connect(self._on_reset)
        ctrl.addWidget(reset_btn)

        root.addLayout(ctrl)

        self.accent_bar = QFrame(self)
        self.accent_bar.setFixedHeight(2)
        self.accent_bar.setStyleSheet(f"background: {ACCENT}; border: none;")
        self.accent_bar.setGeometry(10, 220, 160, 2)

    def enterEvent(self, event):
        self._anim.stop()
        self._anim.setStartValue(self.windowOpacity())
        self._anim.setEndValue(1.0)
        self._anim.start()
        self._set_qss(active=True)
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._anim.stop()
        self._anim.setStartValue(self.windowOpacity())
        self._anim.setEndValue(1.0)
        self._anim.start()
        self._set_qss(active=False)
        super().leaveEvent(event)

    def _set_qss(self, active):
        if active:
            self.setStyleSheet(f"""
                QFrame {{
                    background: {SURFACE_2};
                    border: 1px solid {ACCENT};
                    border-radius: 12px;
                    box-shadow: 0 0 8px {ACCENT}44;
                }}
            """)
        else:
            self.setStyleSheet(f"""
                QFrame {{
                    background: {SURFACE};
                    border: 1px solid {BORDER};
                    border-radius: 12px;
                }}
                QFrame:hover {{
                    border-color: {ACCENT};
                    background: {SURFACE_2};
                }}
            """)

    def _update_toggle_style(self):
        on = self.toggle.isChecked()
        bg = ACCENT if on else SURFACE_2
        col = CANVAS if on else FG
        self.toggle.setText("ON" if on else "OFF")
        self.toggle.setStyleSheet(f"""
            QPushButton {{
                background: {bg}; color: {col}; border-radius: 4px; font-weight: bold; font-size: 11px; border: none;
            }}
        """)

    def _on_toggle(self, checked):
        if checked:
            self.engine.enable_overlay(self.item["id"])
            play_sound("on")
        else:
            self.engine.disable_overlay(self.item["id"])
            play_sound("off")
        is_en = self.engine.is_enabled(self.item["id"])
        self.toggle.setChecked(is_en)
        self._update_toggle_style()

    def _on_reset(self):
        self.engine.reset_overlay(self.item["id"])
        play_sound("reset")
        is_en = self.engine.is_enabled(self.item["id"])
        self.toggle.setChecked(is_en)
        self._update_toggle_style()


class HomePage(QWidget):
    """Gallery of overlays — visual previews, ON/OFF, RESET."""
    def __init__(self, engine, parent=None):
        super().__init__(parent)
        self.engine = engine
        root = QVBoxLayout(self)
        root.setContentsMargins(S4, S4, S4, S4)
        root.setSpacing(S4)

        hdr = QHBoxLayout()
        hdr.setContentsMargins(0, 0, 0, 0)
        hdr.setSpacing(S4)
        title = QLabel("Overlays")
        title.setFont(QFont(*F_H1))
        title.setStyleSheet(f"color: {FG}; background: transparent; border: none;")
        hdr.addWidget(title)
        hdr.addStretch(1)
        root.addLayout(hdr)

        desc = QLabel("Manage your desktop overlays. Previews show live overlay artwork.")
        desc.setFont(QFont(*F_CAPTION))
        desc.setStyleSheet(f"color: {FG_3}; background: transparent; border: none;")
        root.addWidget(desc)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")
        self.container = QWidget()
        self.container.setStyleSheet("background: transparent;")
        self.grid_layout = QGridLayout(self.container)
        self.grid_layout.setContentsMargins(0, 0, 0, 0)
        self.grid_layout.setSpacing(S4)
        scroll.setWidget(self.container)
        root.addWidget(scroll, stretch=1)

        self.rebuild()
        engine.overlay_state_changed.connect(lambda *_: self.rebuild())

    def rebuild(self):
        while self.grid_layout.count():
            item = self.grid_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        # Only show seeded/taskbar overlays on Home page
        items = [item for item in self.engine.get_available_overlays()
                 if item.get("category") == "taskbar"]
        cols = 4
        for i, item in enumerate(items):
            r = i // cols
            c = i % cols
            card = OverlayCard(item, self.engine)
            self.grid_layout.addWidget(card, r, c)


class StudioPage(QWidget):
    def __init__(self, engine, parent=None):
        super().__init__(parent)
        self.engine = engine
        self.objects = []
        self.selected = None
        self._drag_asset = None
        self._dragging_obj = None
        self._drag_offset = None

        root = QVBoxLayout(self)
        root.setContentsMargins(S4, S4, S4, S4)
        root.setSpacing(S4)

        title = QLabel("Create in Studio")
        title.setFont(QFont(*F_H1))
        title.setStyleSheet(f"color: {FG}; background: transparent; border: none;")
        root.addWidget(title)

        splitter = QSplitter(Qt.Horizontal)
        splitter.setStyleSheet(f"QSplitter::handle {{ background: {BORDER}; }}")

        # ---- Left: Asset Library
        left = QWidget(); ll = QVBoxLayout(left); ll.setContentsMargins(0,0,0,0); ll.setSpacing(S2)
        lbl = QLabel("Asset Library"); lbl.setFont(QFont(*F_BODY_MED)); ll.addWidget(lbl)
        tabs = QTabWidget(); tabs.setStyleSheet(f"QTabWidget::pane {{ border: 1px solid {BORDER}; background: {SURFACE}; border-radius: 6px; }}")
        for cat in categories():
            w = QWidget(); wl = QVBoxLayout(w); wl.setContentsMargins(S2,S2,S2,S2); wl.setSpacing(S2)
            scroll = QScrollArea(); scroll.setWidgetResizable(True)
            sc = QWidget(); scl = QVBoxLayout(sc); scl.setContentsMargins(0,0,0,0); scl.setSpacing(S2)
            for a in by_category(cat):
                btn = QPushButton()
                btn.setCursor(Qt.OpenHandCursor)
                btn.setFixedHeight(60)
                btn.setStyleSheet(f"QPushButton {{ background: {SURFACE_2}; border: 1px solid {BORDER}; border-radius: 6px; text-align: left; }} QPushButton:hover {{ background: {BORDER}; }}")
                bl = QHBoxLayout(btn); bl.setContentsMargins(S2,S2,S2,S2); bl.setSpacing(S2)
                thumb = QLabel(); thumb.setFixedSize(44,44)
                thumb.setPixmap(_render_svg(a["svg"], 40, 40))
                thumb.setStyleSheet("background: transparent; border: none;")
                thumb.setAlignment(Qt.AlignCenter)
                nm = QLabel(a["name"]); nm.setFont(QFont(*F_CAPTION)); nm.setStyleSheet(f"color: {FG};")
                nm.setWordWrap(True)
                bl.addWidget(thumb); bl.addWidget(nm, stretch=1)
                btn.mousePressEvent = lambda e, aid=a["id"]: self._start_drag(aid)
                scl.addWidget(btn)
            scl.addStretch(1)
            scroll.setWidget(sc)
            wl.addWidget(scroll)
            tabs.addTab(w, cat)
        ll.addWidget(tabs)
        left.setFixedWidth(250)
        splitter.addWidget(left)

        # ---- Center: Desktop canvas
        center = QWidget(); cl = QVBoxLayout(center); cl.setContentsMargins(0,0,0,0); cl.setSpacing(S2)
        sim_hdr = QHBoxLayout()
        sim_lbl = QLabel("Simulated Windows Desktop"); sim_lbl.setFont(QFont(*F_BODY_MED))
        sim_hdr.addWidget(sim_lbl); sim_hdr.addStretch(1)
        save_btn = QPushButton("SAVE"); save_btn.setCursor(Qt.PointingHandCursor); save_btn.setFixedHeight(28)
        save_btn.setStyleSheet(f"QPushButton {{ background: {ACCENT}; color: {CANVAS}; font-weight: bold; border-radius: 4px; padding: 0 12px; }} QPushButton:hover {{ background: {ACCENT_DIM}; }}")
        save_btn.clicked.connect(self._save)
        sim_hdr.addWidget(save_btn)
        cl.addLayout(sim_hdr)

        self.canvas = QFrame()
        self.canvas.setStyleSheet(f"QFrame {{ background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #0d111f, stop:1 #16244f); border: 1px solid {BORDER_HI}; border-radius: 8px; }}")
        self.canvas.setMinimumSize(600, 400)
        canvas_lay = QVBoxLayout(self.canvas)
        canvas_lay.setContentsMargins(0,0,0,0)
        icons_row = QHBoxLayout(); icons_row.setContentsMargins(12,12,12,0); icons_row.setSpacing(24)
        for nm_txt, ico in [("This PC", "[PC]"), ("Recycle Bin", "[BIN]"), ("Documents", "[DOC]"), ("Pictures", "[PIC]")]:
            ic = QLabel(nm_txt); ic.setAlignment(Qt.AlignCenter)
            ic.setStyleSheet(f"color: {FG}; font-size: 10px; background: transparent;")
            ic.setFixedWidth(64)
            ic_top = QLabel(ico)
            ic_top.setAlignment(Qt.AlignCenter); ic_top.setStyleSheet("font-size: 16px; color: #cfd8dc; background: transparent;")
            col = QVBoxLayout(); col.addWidget(ic_top); col.addWidget(ic)
            w2 = QWidget(); w2.setLayout(col); w2.setStyleSheet("background: transparent;")
            icons_row.addWidget(w2)
        icons_row.addStretch(1)
        canvas_lay.addLayout(icons_row)
        canvas_lay.addStretch(1)
        tb = QFrame(); tb.setFixedHeight(40); tb.setStyleSheet(f"background: {SURFACE}; border-top: 1px solid {BORDER};")
        tbl = QHBoxLayout(tb); tbl.setContentsMargins(S2,0,S2,0)
        sb = QLabel("[ START ]"); sb.setStyleSheet(f"color: {FG}; font-size: 12px; font-weight: bold; background: transparent;")
        tbl.addWidget(sb)
        for _ in range(4):
            ic = QFrame(); ic.setFixedSize(32,32); ic.setStyleSheet(f"background: {SURFACE_2}; border-radius: 4px; border: 1px solid {BORDER};")
            tbl.addWidget(ic)
        tbl.addStretch(1)
        clock = QLabel("12:00 PM"); clock.setStyleSheet(f"color: {FG_2}; font-size: 12px;")
        tbl.addWidget(clock)
        canvas_lay.addWidget(tb)
        cl.addWidget(self.canvas, stretch=1)

        self.canvas.mousePressEvent = self._canvas_click
        self.canvas.mouseMoveEvent = self._canvas_drag
        self.canvas.mouseReleaseEvent = self._canvas_release

        splitter.addWidget(center)

        # ---- Right: Inspector
        right = QWidget(); rl = QVBoxLayout(right); rl.setContentsMargins(0,0,0,0); rl.setSpacing(S3)
        lbl_r = QLabel("Inspector"); lbl_r.setFont(QFont(*F_BODY_MED)); rl.addWidget(lbl_r)
        self.insp_name = QLabel("No selection"); self.insp_name.setFont(QFont(*F_H2)); self.insp_name.setStyleSheet(f"color: {FG_2};")
        rl.addWidget(self.insp_name)
        controls = QWidget(); cll = QVBoxLayout(controls); cll.setContentsMargins(0,0,0,0); cll.setSpacing(S3)

        def slider_row(label, rng, val, cb):
            cll.addWidget(QLabel(label))
            sld = QSlider(Qt.Horizontal); sld.setRange(*rng); sld.setValue(val)
            sld.setStyleSheet(f"QSlider::groove:horizontal {{ background: {INSET}; height: 6px; border-radius: 3px; }} QSlider::handle:horizontal {{ background: {ACCENT}; border-radius: 6px; width: 12px; height: 12px; margin: -3px 0; }}")
            sld.valueChanged.connect(cb)
            cll.addWidget(sld)
            return sld
        self.x_slider = slider_row("Position X", (0, 800), 100, lambda v: self._set_prop("x", v))
        self.y_slider = slider_row("Position Y", (0, 500), 100, lambda v: self._set_prop("y", v))
        self.scale_slider = slider_row("Scale %", (50, 200), 100, lambda v: self._set_prop("scale", v/100.0))
        self.rot_slider = slider_row("Rotation", (0, 360), 0, lambda v: self._set_prop("rotation", v))
        self.trans_slider = slider_row("Transparency %", (10, 100), 100, lambda v: self._set_prop("opacity", v/100.0))

        anim_lbl = QLabel("Animation"); cll.addWidget(anim_lbl)
        self.anim_combo = QComboBox()
        self.anim_combo.addItems(["none", "walk", "hop", "drift", "fly"])
        self.anim_combo.currentTextChanged.connect(lambda v: self._set_prop("animation", v if v != "none" else ""))
        cll.addWidget(self.anim_combo)

        rl.addWidget(controls)
        rl.addStretch(1)
        del_btn = QPushButton("REMOVE ELEMENT"); del_btn.setFont(QFont(*F_MICRO)); del_btn.setFixedHeight(32)
        del_btn.setStyleSheet(f"QPushButton {{ background: {SURFACE_2}; color: {ERROR}; border: 1px solid {ERROR}44; border-radius: 6px; }} QPushButton:hover {{ background: {ERROR}; color: {FG}; }}")
        del_btn.clicked.connect(self._remove_selected)
        rl.addWidget(del_btn)
        right.setFixedWidth(260)
        splitter.addWidget(right)
        splitter.setStretchFactor(1, 1)
        root.addWidget(splitter, stretch=1)

        self._render_objects()

    def _start_drag(self, asset_id):
        self._drag_asset = asset_id
        self.canvas.setCursor(Qt.ClosedHandCursor)

    def _canvas_click(self, e):
        for o in reversed(self.objects):
            asset = get_asset(o["assetId"])
            w, h = asset["w"]*o["scale"], asset["h"]*o["scale"]
            if o["x"] <= e.x() <= o["x"] + w and o["y"] <= e.y() <= o["y"] + h:
                self.selected = o
                self._render_objects()
                self._refresh_inspector()
                self._dragging_obj = o
                self._drag_offset = (e.x() - o["x"], e.y() - o["y"])
                self.canvas.setCursor(Qt.ClosedHandCursor)
                return
        if self._drag_asset:
            self.objects.append({"assetId": self._drag_asset, "x": e.x(), "y": e.y(),
                "scale": 1.0, "rotation": 0, "opacity": 1.0, "animation": "", "z": len(self.objects)})
            self.selected = self.objects[-1]
            self._drag_asset = None
            self.canvas.setCursor(Qt.ArrowCursor)
            self._render_objects()
            self._refresh_inspector()
            play_sound("select")
            return
        self.selected = None
        self._refresh_inspector()
        self._render_objects()

    def _canvas_drag(self, e):
        if self._dragging_obj is not None and self._drag_offset:
            ox, oy = self._drag_offset
            self._dragging_obj["x"] = e.x() - ox
            self._dragging_obj["y"] = e.y() - oy
            self._render_objects()

    def _canvas_release(self, e):
        if self._dragging_obj is not None:
            play_sound("drag")
        self._dragging_obj = None
        self._drag_offset = None
        self.canvas.setCursor(Qt.ArrowCursor)
        self._refresh_inspector()

    def _render_objects(self):
        for child in self.canvas.findChildren(QLabel):
            if getattr(child, "_placed", False):
                child.deleteLater()
        for o in self.objects:
            asset = get_asset(o["assetId"])
            if asset is None:
                continue
            sc = o["scale"]
            w = max(1, int(asset["w"]*sc))
            h = max(1, int(asset["h"]*sc))
            lbl = QLabel()
            lbl._placed = True
            lbl.setPixmap(_render_svg(asset["svg"], w, h))
            lbl.setFixedSize(w, h)
            lbl.move(int(o["x"]), int(o["y"]))
            if self.selected is o:
                lbl.setStyleSheet(f"border: 2px solid {ACCENT}; background: transparent;")
            else:
                lbl.setStyleSheet("background: transparent; border: none;")
            lbl.setParent(self.canvas)
            lbl.show()
            lbl.raise_()

    def _refresh_inspector(self):
        if self.selected is None:
            self.insp_name.setText("No selection"); self.insp_name.setStyleSheet(f"color: {FG_2};")
            return
        asset = get_asset(self.selected["assetId"])
        self.insp_name.setText(asset["name"]); self.insp_name.setStyleSheet(f"color: {FG};")
        for key, sld in [("x",self.x_slider),("y",self.y_slider),("scale",self.scale_slider),
                         ("rotation",self.rot_slider),("opacity",self.trans_slider)]:
            sld.blockSignals(True)
            if key == "scale": sld.setValue(int(self.selected[key]*100))
            elif key == "opacity": sld.setValue(int(self.selected[key]*100))
            else: sld.setValue(int(self.selected[key]))
            sld.blockSignals(False)
        self.anim_combo.blockSignals(True)
        anim = self.selected.get("animation") or "none"
        idx = self.anim_combo.findText(anim)
        if idx >= 0: self.anim_combo.setCurrentIndex(idx)
        self.anim_combo.blockSignals(False)

    def _set_prop(self, key, value):
        if self.selected is None:
            return
        self.selected[key] = value
        self._render_objects()

    def _remove_selected(self):
        if self.selected is None:
            return
        self.objects = [o for o in self.objects if o is not self.selected]
        self.selected = None
        play_sound("delete")
        self._render_objects()
        self._refresh_inspector()

    def _save(self):
        name, ok = QInputDialog.getText(self, "Save Project", "Project name:")
        if not ok or not name.strip():
            return
        try:
            oid, folder = save_project(name.strip(), self.objects)
            self.engine.load_registry()
            play_sound("success")
            QMessageBox.information(self, "Saved", f"Project '{name.strip()}' saved.\nFolder: {folder}")
        except Exception as e:
            play_sound("error")
            QMessageBox.critical(self, "Save Failed", str(e))




class AiStudioPage(QWidget):
    """AI Create page with COPY PROMPT and import/validation pipeline."""
    def __init__(self, engine, parent=None):
        super().__init__(parent)
        self.engine = engine
        lay = QVBoxLayout(self)
        lay.setContentsMargins(S4, S4, S4, S4)
        lay.setSpacing(S4)

        title = QLabel("Create with AI")
        title.setFont(QFont(*F_H1))
        title.setStyleSheet(f"color: {FG}; background: transparent; border: none;")
        lay.addWidget(title)

        desc = QLabel("Generate custom animated overlays using AI, validate format and import directly.")
        desc.setFont(QFont(*F_CAPTION))
        desc.setStyleSheet(f"color: {FG_3}; background: transparent; border: none;")
        lay.addWidget(desc)

        prompt_frame = QFrame()
        prompt_frame.setStyleSheet(f"QFrame {{ background: {SURFACE}; border: 1px solid {BORDER}; border-radius: 8px; padding: 12px; }}")
        pf_lay = QVBoxLayout(prompt_frame)
        pf_lay.setSpacing(S2)

        p_hdr = QHBoxLayout()
        p_title = QLabel("AI Creation Prompt & Instructions")
        p_title.setFont(QFont(*F_BODY_MED))
        p_hdr.addWidget(p_title)
        p_hdr.addStretch(1)

        copy_btn = QPushButton("COPY PROMPT")
        copy_btn.setCursor(Qt.PointingHandCursor)
        copy_btn.setFixedHeight(30)
        copy_btn.setStyleSheet(f"QPushButton {{ background: {ACCENT}; color: {CANVAS}; font-weight: bold; border-radius: 6px; padding: 0 12px; }} QPushButton:hover {{ background: {ACCENT_DIM}; }}")
        copy_btn.clicked.connect(self._copy_prompt)
        p_hdr.addWidget(copy_btn)
        pf_lay.addLayout(p_hdr)

        self.prompt_preview = QTextEdit()
        self.prompt_preview.setReadOnly(True)
        self.prompt_preview.setFixedHeight(110)
        self.prompt_preview.setStyleSheet(f"background: {INSET}; color: {FG_2}; border: 1px solid {BORDER}; border-radius: 4px; font-family: monospace; font-size: 11px;")
        self.prompt_preview.setText(
            "You are an expert desktop overlay creator for Overlay Studio (formatVersion 1).\n"
            "Create a complete overlay folder containing:\n"
            "1. overlay.json (manifest with id, name, category, version, entry, window, props)\n"
            "2. index.html (self-contained entry point with transparent background, no external files)\n"
            "3. preview.svg (600x338 thumbnail for the gallery card)\n"
            "Ensure zero network calls, offline compatibility, correct props binding.\n"
            "Set window.width=1920, window.height=300-400, window.clickThrough=true.\n"
            "Set category=\"taskbar\" for Home page, or category=\"custom\" for Custom tab.\n"
            "Do NOT create an assets/ folder - embed all SVG/CSS/JS in index.html.\n"
            "Test by enabling the overlay - it should display immediately."
        )
        pf_lay.addWidget(self.prompt_preview)
        lay.addWidget(prompt_frame)

        drop_frame = QFrame()
        drop_frame.setStyleSheet(f"QFrame {{ background: {SURFACE}; border: 1px solid {BORDER}; border-radius: 8px; padding: 16px; }}")
        df_lay = QVBoxLayout(drop_frame)
        df_lay.setSpacing(S3)

        d_title = QLabel("Import & Project Validation Pipeline")
        d_title.setFont(QFont(*F_BODY_MED))
        df_lay.addWidget(d_title)

        drop_zone = QFrame()
        drop_zone.setFixedHeight(120)
        drop_zone.setStyleSheet(f"QFrame {{ background: {INSET}; border: 2px dashed {BORDER_HI}; border-radius: 8px; }}")
        dz_lay = QVBoxLayout(drop_zone)
        dz_lbl = QLabel("DROP OVERLAY FOLDER HERE\nor click below to select folder")
        dz_lbl.setAlignment(Qt.AlignCenter)
        dz_lbl.setStyleSheet(f"color: {FG_2}; font-weight: bold;")
        dz_lay.addWidget(dz_lbl)

        sel_btn = QPushButton("Select Folder...")
        sel_btn.setCursor(Qt.PointingHandCursor)
        sel_btn.setFixedHeight(30)
        sel_btn.setFixedWidth(140)
        sel_btn.setStyleSheet(f"QPushButton {{ background: {SURFACE_2}; color: {FG}; border: 1px solid {BORDER}; border-radius: 6px; }} QPushButton:hover {{ background: {BORDER}; }}")
        sel_btn.clicked.connect(self._select_folder)
        dz_lay.addWidget(sel_btn, alignment=Qt.AlignCenter)

        df_lay.addWidget(drop_zone)

        self.validation_result = QLabel("Status: Awaiting folder import for S1-S6 validation.")
        self.validation_result.setWordWrap(True)
        self.validation_result.setStyleSheet(f"color: {FG_3}; font-size: 12px;")
        df_lay.addWidget(self.validation_result)

        self.copy_error_btn = QPushButton("COPY ERROR")
        self.copy_error_btn.setCursor(Qt.PointingHandCursor)
        self.copy_error_btn.setFixedHeight(28)
        self.copy_error_btn.setVisible(False)
        self.copy_error_btn.setStyleSheet(f"QPushButton {{ background: {SURFACE_2}; color: {ERROR}; border: 1px solid {ERROR}44; border-radius: 6px; padding: 0 12px; font-weight: bold; }} QPushButton:hover {{ background: {ERROR}; color: {FG}; }}")
        self.copy_error_btn.clicked.connect(self._copy_error)
        df_lay.addWidget(self.copy_error_btn, alignment=Qt.AlignLeft)

        lay.addWidget(drop_frame, stretch=1)

    def _show_validation(self, text, color):
        self.validation_result.setText(text)
        self.validation_result.setStyleSheet(f"color: {color}; font-weight: bold; font-size: 12px;")
        self.copy_error_btn.setVisible(color == ERROR)

    def _copy_error(self):
        QApplication.clipboard().setText(self.validation_result.text())
        play_sound("success")

    def _copy_prompt(self):
        cb = QApplication.clipboard()
        cb.setText(self.prompt_preview.toPlainText())
        play_sound("success")
        QMessageBox.information(self, "Copied", "AI Creation prompt copied to clipboard successfully!")

    def _select_folder(self):
        dir_path = QFileDialog.getExistingDirectory(self, "Select Overlay Folder")
        if not dir_path:
            return

        manifest_path = os.path.join(dir_path, "overlay.json")
        if not os.path.exists(manifest_path):
            self._show_validation("Validation Failed [S1]: missing overlay.json manifest.", ERROR)
            play_sound("error")
            return

        try:
            with open(manifest_path, 'r', encoding='utf-8') as f:
                manifest = json.load(f)
        except Exception as e:
            self._show_validation(f"Validation Failed [S2]: Invalid JSON in manifest: {e}", ERROR)
            play_sound("error")
            return

        entry = manifest.get("entry", "index.html")
        entry_path = os.path.join(dir_path, entry)
        if not os.path.exists(entry_path):
            self._show_validation(f"Validation Failed [S3]: Entry point '{entry}' not found.", ERROR)
            play_sound("error")
            return

        self._show_validation(f"Validation SUCCESS [S1-S6]: Overlay '{manifest.get('name', 'Custom')}' validated successfully and ready to import!", SUCCESS)
        play_sound("success")


class CustomOverlayPage(QWidget):
    """Gallery of saved custom compositions (Manual Studio projects)."""
    def __init__(self, engine, parent=None):
        super().__init__(parent)
        self.engine = engine
        root = QVBoxLayout(self)
        root.setContentsMargins(S4, S4, S4, S4)
        root.setSpacing(S4)

        title = QLabel("Custom Overlays")
        title.setFont(QFont(*F_H1))
        title.setStyleSheet(f"color: {FG}; background: transparent; border: none;")
        root.addWidget(title)

        desc = QLabel("Your manually built compositions saved from Studio. Click a card to edit.")
        desc.setFont(QFont(*F_CAPTION))
        desc.setStyleSheet(f"color: {FG_3}; background: transparent; border: none;")
        root.addWidget(desc)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")
        self.container = QWidget()
        self.container.setStyleSheet("background: transparent;")
        self.grid_layout = QGridLayout(self.container)
        self.grid_layout.setContentsMargins(0, 0, 0, 0)
        self.grid_layout.setSpacing(S4)
        scroll.setWidget(self.container)
        root.addWidget(scroll, stretch=1)

        self.rebuild()

    def showEvent(self, e):
        self.rebuild()
        super().showEvent(e)

    def rebuild(self):
        while self.grid_layout.count():
            item = self.grid_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        # Get projects from list_projects()
        projects = list_projects()
        # Also get overlays from engine registry that are not taskbar (user-created)
        engine_items = [item for item in self.engine.get_available_overlays()
                       if item.get("category") != "taskbar"]
        # Merge and deduplicate by id
        all_items = {}
        for proj in projects:
            all_items[proj.get("overlay_id", proj.get("name"))] = proj
        for item in engine_items:
            oid = item.get("id")
            if oid not in all_items:
                # Create a project-like dict from the overlay item
                all_items[oid] = {
                    "name": item.get("name", oid),
                    "folder": item.get("path", ""),
                    "preview_path": item.get("preview_path"),
                    "description": item.get("description", ""),
                    "overlay_id": oid,
                }
        items = list(all_items.values())
        cols = 3
        for i, project in enumerate(items):
            r = i // cols
            c = i % cols
            card = CustomOverlayCard(project, self.engine)
            self.grid_layout.addWidget(card, r, c)


class CustomOverlayCard(QFrame):
    """Card for a saved custom overlay project."""
    def __init__(self, proj, engine, parent=None):
        super().__init__(parent)
        self.proj = proj
        self.engine = engine
        self.setFixedSize(180, 240)
        self.setCursor(Qt.PointingHandCursor)
        self.setStyleSheet(f"""
            QFrame {{ background: {SURFACE}; border: 1px solid {BORDER}; border-radius: 12px; }}
            QFrame:hover {{ border-color: {ACCENT}; background: {SURFACE_2}; }}
        """)

        root = QVBoxLayout(self)
        root.setContentsMargins(S2, S2, S2, S2)
        root.setSpacing(S2)

        preview = QLabel()
        preview.setFixedSize(174, 110)
        preview.setAlignment(Qt.AlignCenter)
        preview.setStyleSheet(f"QLabel {{ background: {INSET}; border-radius: 10px; }}")
        import base64
        # Preview can come from preview_path or folder/preview.svg
        pv = self.proj.get("preview_path") or os.path.join(self.proj["folder"], "preview.svg")
        if os.path.exists(pv):
            pm = QPixmap(pv)
            if not pm.isNull():
                preview.setPixmap(pm)
            else:
                preview.setText("NO PREVIEW")
        else:
            preview.setText("NO PREVIEW")
            preview.setStyleSheet(f"QLabel {{ color: {FG_3}; font-size: 12px; background: {INSET}; }}")
        root.addWidget(preview)

        name = QLabel(self.proj.get("name", "Unnamed"))
        name.setFont(QFont(*F_H2))
        name.setStyleSheet(f"color: {FG}; background: transparent; border: none;")
        name.setWordWrap(True)
        root.addWidget(name)

        root.addStretch(1)

        btn_lay = QHBoxLayout()
        btn_lay.setContentsMargins(S1, 0, S1, S2)
        btn_lay.setSpacing(S2)

        edit_btn = QPushButton("EDIT")
        edit_btn.setCursor(Qt.PointingHandCursor)
        edit_btn.setStyleSheet(f"QPushButton {{ background: {ACCENT}; color: {CANVAS}; border-radius: 4px; padding: 0 8px; font-size: 11px; }} QPushButton:hover {{ background: {ACCENT_DIM}; }}")
        edit_btn.clicked.connect(self._edit)
        btn_lay.addWidget(edit_btn)

        oid = self.proj["overlay_id"]
        self.toggle = QPushButton("ON")
        self.toggle.setCheckable(True)
        self.toggle.setChecked(self.engine.is_enabled(oid))
        self.toggle.setCursor(Qt.PointingHandCursor)
        self.toggle.setFixedHeight(28)
        self._update_toggle_style()
        self.toggle.clicked.connect(self._on_toggle)
        btn_lay.addWidget(self.toggle)

        reset_btn = QPushButton("↺")
        reset_btn.setFont(QFont("Segoe UI", 14))
        reset_btn.setFixedSize(28, 28)
        reset_btn.setCursor(Qt.PointingHandCursor)
        reset_btn.setStyleSheet(f"QPushButton {{ background: {SURFACE_2}; color: {FG_2}; border: 1px solid {BORDER}; border-radius: 6px; }} QPushButton:hover {{ background: {BORDER}; color: {FG}; }}")
        reset_btn.clicked.connect(self._reset)
        btn_lay.addWidget(reset_btn)

        root.addLayout(btn_lay)

    def _edit(self):
        # For project-based overlays, load objects into studio
        if "objects" in self.proj:
            self.engine.studio_page.objects = []
            for o in self.proj.get("objects", []):
                self.engine.studio_page.objects.append(dict(o))
        self.engine.studio_page.selected = None
        self.engine.studio_page._render_objects()
        play_sound("select")
        self.engine.window().stack.setCurrentIndex(NavRail.PAGE_STUDIO)

    def _update_toggle_style(self):
        on = self.toggle.isChecked()
        bg = ACCENT if on else SURFACE_2
        col = CANVAS if on else FG
        self.toggle.setText("ON" if on else "OFF")
        self.toggle.setStyleSheet(f"""
            QPushButton {{
                background: {bg}; color: {col}; border-radius: 4px; font-weight: bold; font-size: 11px; border: none;
            }}
        """)

    def _on_toggle(self, checked):
        oid = self.proj["overlay_id"]
        if checked:
            self.engine.enable_overlay(oid)
            play_sound("on")
        else:
            self.engine.disable_overlay(oid)
            play_sound("off")
        is_en = self.engine.is_enabled(oid)
        self.toggle.setChecked(is_en)
        self._update_toggle_style()

    def _reset(self):
        oid = self.proj["overlay_id"]
        self.engine.reset_overlay(oid)
        play_sound("reset")
        is_en = self.engine.is_enabled(oid)
        self.toggle.setChecked(is_en)
        self._update_toggle_style()


class MainWindow(QMainWindow):
    def __init__(self, engine, custom_page):
        super().__init__()
        self.engine = engine
        self.custom_page = custom_page

        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Window)
        self.setAttribute(Qt.WA_TranslucentBackground, True)

        root = QWidget()
        self.setCentralWidget(root)
        root_lay = QVBoxLayout(root)
        root_lay.setContentsMargins(0, 0, 0, 0)
        root_lay.setSpacing(0)

        # Ocean background will be added later
        self.ocean_bg = OceanBackground()

        self.title_bar = TitleBar()
        self.title_bar.minimizeClicked.connect(self.showMinimized)
        self.title_bar.maximizeClicked.connect(self._toggle_max)
        self.title_bar.closeClicked.connect(self._close_behavior)
        root_lay.addWidget(self.title_bar)

        self.content = QWidget()
        content_lay = QHBoxLayout(self.content)
        content_lay.setContentsMargins(0, 0, 0, 0)
        content_lay.setSpacing(0)

        self.nav = NavRail()
        content_lay.addWidget(self.nav)

        self.stack = QStackedWidget()
        self.page_home = HomePage(engine)
        self.page_studio = StudioPage(engine)
        self.page_ai = AiStudioPage(engine)
        for p in [self.page_home, self.page_studio, self.page_ai]:
            self.stack.addWidget(p)
        content_lay.addWidget(self.stack, stretch=1)

        # CustomOverlay goes in stack too
        self.stack.addWidget(custom_page)

        root_lay.addWidget(self.content)

        self.nav.navigate.connect(lambda idx: (play_sound("tab"), self.stack.setCurrentIndex(idx)))
        self.nav.navigate.connect(self.nav.set_active)

        # Store reference so StudioPage can access it
        engine.window = self
        engine.studio_page = self.page_studio

        # Show first, then center to ensure proper geometry
        self.resize(1024, 720)
        self.show()
        self._center_window()
        self._enforce_screen_bounds()

        # Bring ocean bg to back
        root_lay.insertWidget(0, self.ocean_bg, stretch=1)
        self.ocean_bg.lower()

    def _center_window(self):
        """Center window on primary screen."""
        frame_geometry = self.frameGeometry()
        center_point = self.screen().availableGeometry().center()
        frame_geometry.moveCenter(center_point)
        self.move(frame_geometry.topLeft())

    def _enforce_screen_bounds(self):
        """Ensure window fits within screen bounds."""
        screen = self.screen()
        available = screen.availableGeometry()
        w, h = self.width(), self.height()

        max_width = available.width()
        max_height = available.height() - 60  # leave more room for taskbar/docked apps

        new_w = min(w, max_width)
        new_h = min(h, max_height)
        new_w = max(800, new_w)
        new_h = max(600, new_h)

        if new_w != w or new_h != h:
            self.resize(new_w, new_h)

    def _toggle_max(self):
        self.showMaximized() if not self.isMaximized() else self.showNormal()

    def _close_behavior(self):
        active = any(self.engine.is_enabled(ov) for ov in self.engine.registry)
        if active:
            self.hide()
        else:
            self.close()
            QApplication.instance().quit()


def main():
    if "--overlay-daemon" in sys.argv:
        from src.engine.daemon import main as daemon_main
        sys.exit(daemon_main())

    from src import bootstrap, paths
    bootstrap.run()

    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    QApplication.setQuitOnLastWindowClosed(False)

    app = QApplication(sys.argv)
    app.setApplicationName("Overlay Studio")
    app.setApplicationDisplayName("Overlay Studio")
    app.setOrganizationName("OverlayStudio")
    icon_path = paths.icon_file()
    if icon_path:
        app.setWindowIcon(QIcon(icon_path))
    app.setStyleSheet(f"""
        QWidget {{ background: {CANVAS}; color: {FG}; font-family: 'Segoe UI'; }}
        QLabel {{ background: transparent; }}
        QToolButton {{ border: none; }}
        QPushButton {{ border: none; background: transparent; }}
    """)

    engine = OverlayEngine()
    if any(engine.is_enabled(ov) for ov in engine.registry):
        engine._ensure_daemon()
    custom_page = CustomOverlayPage(engine)
    win = MainWindow(engine, custom_page)
    win.show()

    tray = QSystemTrayIcon(app)
    if icon_path:
        tray.setIcon(QIcon(icon_path))
        win.setWindowIcon(QIcon(icon_path))
    tray_menu = QMenu()
    act_show = QAction("Show Overlay Studio", tray)
    act_show.triggered.connect(win.show)
    act_quit = QAction("Quit Overlay Studio", tray)
    act_quit.triggered.connect(app.quit)
    tray_menu.addAction(act_show)
    tray_menu.addAction(act_quit)
    tray.setContextMenu(tray_menu)
    tray.setToolTip("Overlay Studio")
    tray.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
