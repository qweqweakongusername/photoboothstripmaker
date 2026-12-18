"""
Folder-Based Photobooth View (Tab 0)
100% focused on Sony Remote USB Tethering / Watch Folder.
No webcam drivers or video feeds required.
Automatically monitors watch folder (temp_captures), captures 3 shots (1/3 -> 2/3 -> 3/3),
displays high-resolution shot previews, compiles vertical 817x1744 photo strips,
and resets continuously for the next group.
"""
import os
import shutil
from datetime import datetime
from PIL import Image

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QComboBox,
    QLineEdit, QGroupBox, QFileDialog, QSplitter, QScrollArea, QFrame,
    QSizePolicy, QCheckBox
)
from PyQt6.QtCore import Qt, pyqtSignal, QTimer
from PyQt6.QtGui import QPixmap, QPainter, QPen, QColor, QFont, QBrush

from config.settings import (
    DEFAULT_WATCH_DIR,
    DEFAULT_TEMPLATE_PATH,
    DEFAULT_5R_TEMPLATE_PATH,
    DEFAULT_5R_OVERLAY_PATH,
    DEFAULT_4R_TEMPLATE_PATH,
    DEFAULT_4R_OVERLAY_PATH,
    SAVED_STRIPS_DIR,
    SAVED_5R_DIR,
    SAVED_4R_DIR,
    AVAILABLE_FILTERS,
    AVAILABLE_FIT_MODES,
    AVAILABLE_LAYOUTS,
    LAYOUT_STRIP,
    LAYOUT_5R,
    LAYOUT_4R,
)
from core.folder_watcher import FolderWatcherThread
from core.booth_session import BoothSessionController

class PhotoboothStageCanvas(QLabel):
    """
    Large center stage canvas:
    - Idle: Sleek welcome kiosk display.
    - Shots 1, 2, 3: Full-resolution photo preview with progress banner.
    - Completion: Prominently showcases the finished vertical photo strip.
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMinimumSize(540, 440)
        self.setStyleSheet("""
            QLabel {
                background-color: #06090F;
                border: 2px solid #1E293B;
                border-radius: 12px;
            }
        """)

        # Modes: 'idle', 'photo', 'stitching', 'strip_ready'
        self.display_mode = 'idle'
        self.active_layout = LAYOUT_STRIP
        self.status_title = "READY FOR PHOTO 1 OF 3"
        self.status_subtitle = "Press camera shutter on your Sony A6400 to begin"
        self._current_pixmap: QPixmap = None

    def set_layout_mode(self, layout_mode: str):
        self.active_layout = layout_mode
        if self.display_mode == 'idle':
            self.update()

    def _layout_labels(self):
        if self.active_layout == LAYOUT_5R:
            return "5R photo", "saved_5r/", "5R PHOTO COMPLETE!"
        if self.active_layout == LAYOUT_4R:
            return "4R photo", "saved_4r/", "4R PHOTO COMPLETE!"
        return "photo strip", "saved_strips/", "PHOTO STRIP COMPLETE!"

    def show_photo_preview(self, photo_path: str, shot_index: int, total_shots: int = 3):
        self.display_mode = 'photo'
        layout_noun, _, _ = self._layout_labels()
        self.status_title = f"PHOTO {shot_index + 1} OF {total_shots} CAPTURED!"
        self.status_subtitle = "Get ready for the next shot..." if (shot_index + 1 < total_shots) else f"✨ All 3 captured! Compiling your {layout_noun}..."
        pix = QPixmap(photo_path)
        if not pix.isNull():
            self._current_pixmap = pix
        self.update()

    def show_stitching(self):
        self.display_mode = 'stitching'
        layout_noun, _, _ = self._layout_labels()
        self.status_title = f"✨ CREATING YOUR {layout_noun.upper()}..."
        self.status_subtitle = "Assembling 3 photos and applying template..."
        self.update()

    def show_completed_strip(self, strip_path: str, countdown_sec: int = 4):
        self.display_mode = 'strip_ready'
        _, folder_lbl, done_title = self._layout_labels()
        self.status_title = f"🎉 {done_title}"
        self.status_subtitle = f"Saved to {folder_lbl} • Next group in {countdown_sec}s..."
        pix = QPixmap(strip_path)
        if not pix.isNull():
            self._current_pixmap = pix
        self.update()

    def update_countdown(self, seconds_left: int):
        if self.display_mode == 'strip_ready':
            _, folder_lbl, _ = self._layout_labels()
            self.status_subtitle = f"Saved to {folder_lbl} • Next group in {seconds_left}s..."
            self.update()

    def reset_to_idle(self):
        self.display_mode = 'idle'
        self.status_title = "READY FOR PHOTO 1 OF 3"
        self.status_subtitle = "Press camera shutter on your Sony A6400 to begin"
        self._current_pixmap = None
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        w, h = self.width(), self.height()

        if self.display_mode in ('photo', 'strip_ready') and self._current_pixmap:
            # Draw Photo or Completed Strip centered
            padding_top = 64
            avail_h = h - padding_top - 20
            scaled = self._current_pixmap.scaled(
                w - 40,
                avail_h,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )
            x = (w - scaled.width()) // 2
            y = padding_top + (avail_h - scaled.height()) // 2
            painter.drawPixmap(x, y, scaled)

            # Top Floating Header Ribbon
            painter.setBrush(QBrush(QColor(15, 23, 42, 230)))
            painter.setPen(QPen(QColor(30, 46, 74), 1))
            painter.drawRoundedRect(16, 12, w - 32, 46, 8, 8)

            # Title
            is_strip = (self.display_mode == 'strip_ready')
            painter.setPen(QColor(52, 211, 153) if is_strip else QColor(56, 189, 248))
            font = QFont("Segoe UI", 12, QFont.Weight.Bold)
            painter.setFont(font)
            painter.drawText(30, 31, self.status_title)

            # Subtitle
            font_sub = QFont("Segoe UI", 9, QFont.Weight.Normal)
            painter.setFont(font_sub)
            painter.setPen(QColor(148, 163, 184))
            painter.drawText(30, 50, self.status_subtitle)

        else:
            # Idle Welcome Kiosk
            center_card_w = min(580, w - 40)
            center_card_h = 240
            cx = (w - center_card_w) // 2
            cy = (h - center_card_h) // 2

            painter.setBrush(QBrush(QColor(15, 23, 42)))
            painter.setPen(QPen(QColor(30, 46, 74), 2))
            painter.drawRoundedRect(cx, cy, center_card_w, center_card_h, 16, 16)

            # 📸 Icon
            painter.setPen(QColor(56, 189, 248))
            font_icon = QFont("Segoe UI", 34)
            painter.setFont(font_icon)
            painter.drawText(cx, cy + 30, center_card_w, 50, Qt.AlignmentFlag.AlignCenter, "📸")

            # Title
            font_title = QFont("Segoe UI", 16, QFont.Weight.ExtraBold)
            painter.setFont(font_title)
            painter.setPen(QColor(248, 250, 252))
            painter.drawText(cx, cy + 85, center_card_w, 35, Qt.AlignmentFlag.AlignCenter, self.status_title)

            # Subtitle
            font_sub = QFont("Segoe UI", 11, QFont.Weight.Medium)
            painter.setFont(font_sub)
            painter.setPen(QColor(148, 163, 184))
            painter.drawText(cx + 20, cy + 125, center_card_w - 40, 30, Qt.AlignmentFlag.AlignCenter, self.status_subtitle)

            # Status pill
            pill_w = 340
            pill_h = 32
            px = (w - pill_w) // 2
            py = cy + 175
            painter.setBrush(QBrush(QColor(6, 78, 59, 180)))
            painter.setPen(QPen(QColor(16, 185, 129), 1))
            painter.drawRoundedRect(px, py, pill_w, pill_h, 16, 16)

            font_pill = QFont("Segoe UI", 10, QFont.Weight.Bold)
            painter.setFont(font_pill)
            painter.setPen(QColor(52, 211, 153))
            painter.drawText(px, py, pill_w, pill_h, Qt.AlignmentFlag.AlignCenter, "🟢 Folder Receiver Active (temp_captures)")

        painter.end()


class ShotBadge(QFrame):
    """Badge representing one of the 3 photos in the current session."""
    def __init__(self, shot_num: int, parent=None):
        super().__init__(parent)
        self.shot_num = shot_num
        self.setFixedSize(110, 114)
        self.setStyleSheet("""
            ShotBadge {
                background-color: #0F172A;
                border: 2px dashed #334155;
                border-radius: 8px;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(4)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.thumb_lbl = QLabel()
        self.thumb_lbl.setFixedSize(98, 68)
        self.thumb_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.thumb_lbl.setStyleSheet("background-color: #090D16; border-radius: 4px; font-size: 10px; color: #475569;")
        self.thumb_lbl.setText(f"Shot {shot_num}")
        layout.addWidget(self.thumb_lbl)

        self.label = QLabel(f"Photo {shot_num}/3")
        self.label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.label.setStyleSheet("font-size: 11px; font-weight: 700; color: #64748B;")
        layout.addWidget(self.label)

    def set_captured(self, photo_path: str):
        self.setStyleSheet("""
            ShotBadge {
                background-color: #064E3B;
                border: 2px solid #10B981;
                border-radius: 8px;
            }
        """)
        self.label.setText(f"✓ Photo {self.shot_num}/3")
        self.label.setStyleSheet("font-size: 11px; font-weight: 800; color: #34D399;")

        pix = QPixmap(photo_path)
        if not pix.isNull():
            self.thumb_lbl.setPixmap(
                pix.scaled(98, 68, Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation)
            )

    def reset(self):
        self.setStyleSheet("""
            ShotBadge {
                background-color: #0F172A;
                border: 2px dashed #334155;
                border-radius: 8px;
            }
        """)
        self.thumb_lbl.clear()
        self.thumb_lbl.setText(f"Shot {self.shot_num}")
        self.label.setText(f"Photo {self.shot_num}/3")
        self.label.setStyleSheet("font-size: 11px; font-weight: 700; color: #64748B;")


class LiveBoothView(QWidget):
    """
    Tab 0: Folder-Based Photobooth Studio
    Monitors Sony Remote destination folder, tracks shots (1/3 -> 2/3 -> 3/3),
    renders real-time previews, and automatically compiles 817x1744 strips or 2100x1500 5R layouts.
    """
    stripCreated = pyqtSignal(str)
    fiveRCreated = pyqtSignal(str)
    fourRCreated = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)

        self.session_ctrl = BoothSessionController(self)
        self.folder_watcher = FolderWatcherThread(watch_dir=DEFAULT_WATCH_DIR, parent=self)
        self._custom_templates = {LAYOUT_STRIP: None, LAYOUT_5R: None, LAYOUT_4R: None}
        self._custom_overlays = {LAYOUT_5R: None, LAYOUT_4R: None}

        self.setup_ui()
        self.connect_signals()

        # Start background folder watcher
        self.folder_watcher.start()

    def setup_ui(self):
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(12)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)

        # =============================================================
        # LEFT / CENTER: Main Showcase Stage & Session Progress
        # =============================================================
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(10)

        # Top Session Progress Ribbon
        status_card = QFrame()
        status_card.setStyleSheet("""
            QFrame {
                background-color: #131D31;
                border: 1px solid #1E2E4A;
                border-radius: 10px;
                padding: 6px;
            }
        """)
        status_layout = QHBoxLayout(status_card)
        status_layout.setContentsMargins(14, 8, 14, 8)
        status_layout.setSpacing(16)

        text_col = QVBoxLayout()
        text_col.setSpacing(2)
        self.session_title = QLabel("📸 SONY A6400 PHOTOBOOTH • CONTINUOUS 3-SHOT STUDIO")
        self.session_title.setStyleSheet("font-size: 14px; font-weight: 800; color: #F8FAFC; letter-spacing: 0.5px;")
        self.session_subtitle = QLabel("Ready for Photo 1 of 3 (Press Camera Shutter)")
        self.session_subtitle.setStyleSheet("font-size: 12px; font-weight: 600; color: #38BDF8;")
        text_col.addWidget(self.session_title)
        text_col.addWidget(self.session_subtitle)
        status_layout.addLayout(text_col, stretch=1)

        # 3 Shot Badges
        self.badges = [ShotBadge(i + 1) for i in range(3)]
        for b in self.badges:
            status_layout.addWidget(b)

        # Manual Reset Button
        self.btn_manual_reset = QPushButton("↺ Reset")
        self.btn_manual_reset.setToolTip("Reset session to 0/3")
        self.btn_manual_reset.setStyleSheet("""
            QPushButton {
                background-color: #1E293B;
                color: #94A3B8;
                border: 1px solid #334155;
                font-size: 11px;
                font-weight: 700;
                padding: 8px 14px;
                border-radius: 6px;
            }
            QPushButton:hover { background-color: #334155; color: #F1F5F9; }
        """)
        self.btn_manual_reset.clicked.connect(self.session_ctrl.reset_session)
        status_layout.addWidget(self.btn_manual_reset)

        left_layout.addWidget(status_card)

        # Main Stage Canvas
        self.canvas = PhotoboothStageCanvas()
        left_layout.addWidget(self.canvas, stretch=1)

        # Bottom Status Bar
        bottom_bar = QHBoxLayout()
        bottom_bar.setSpacing(8)

        self.lbl_folder_indicator = QLabel("Watching Folder: temp_captures/ (Ready for camera shots)")
        self.lbl_folder_indicator.setStyleSheet("font-size: 11px; color: #34D399; font-weight: 700;")
        bottom_bar.addWidget(self.lbl_folder_indicator)

        bottom_bar.addStretch()

        btn_refresh_folder = QPushButton("↻ Rescan Folder")
        btn_refresh_folder.setStyleSheet("font-size: 11px; padding: 4px 10px;")
        btn_refresh_folder.clicked.connect(self.folder_watcher._scan_existing_files)
        bottom_bar.addWidget(btn_refresh_folder)

        left_layout.addLayout(bottom_bar)
        splitter.addWidget(left_widget)

        # =============================================================
        # RIGHT PANEL: Watch Folder, Styling & Latest Strip Preview
        # =============================================================
        right_scroll = QScrollArea()
        right_scroll.setWidgetResizable(True)
        right_scroll.setMinimumWidth(320)
        right_scroll.setMaximumWidth(420)
        right_scroll.setStyleSheet("background-color: transparent; border: none;")

        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(6, 0, 4, 0)
        right_layout.setSpacing(10)

        # Group 1: Photo Watch Folder (Sony Remote)
        folder_box = QGroupBox("Camera Watch Folder")
        folder_layout = QVBoxLayout(folder_box)
        folder_layout.setContentsMargins(10, 14, 10, 10)
        folder_layout.setSpacing(8)

        folder_desc = QLabel("Sony Imaging Edge Remote save destination:")
        folder_desc.setStyleSheet("font-size: 10px; color: #64748B;")
        folder_layout.addWidget(folder_desc)

        f_row = QHBoxLayout()
        self.lbl_folder_path = QLabel(DEFAULT_WATCH_DIR)
        self.lbl_folder_path.setStyleSheet("font-size: 11px; color: #E2E8F0; font-family: monospace; background-color: #0B1120; padding: 5px; border-radius: 4px;")
        f_row.addWidget(self.lbl_folder_path, stretch=1)

        self.btn_browse_folder = QPushButton("📁")
        self.btn_browse_folder.setToolTip("Change watch directory")
        self.btn_browse_folder.setFixedWidth(36)
        self.btn_browse_folder.clicked.connect(self.choose_watch_folder)
        f_row.addWidget(self.btn_browse_folder)
        folder_layout.addLayout(f_row)

        # 1-Click Test Button
        self.btn_test_shot = QPushButton("📸 Simulate Camera Shot (Test)")
        self.btn_test_shot.setToolTip("Simulate pressing camera shutter")
        self.btn_test_shot.setStyleSheet("""
            QPushButton {
                background-color: #1E293B;
                color: #CBD5E1;
                font-size: 11px;
                padding: 8px 12px;
                border: 1px dashed #475569;
            }
            QPushButton:hover { background-color: #334155; color: #F8FAFC; border-color: #94A3B8; }
        """)
        self.btn_test_shot.clicked.connect(self.simulate_camera_shot)
        folder_layout.addWidget(self.btn_test_shot)

        right_layout.addWidget(folder_box)

        # Group 2: Auto-Layout, Template & Styling
        style_box = QGroupBox("Auto-Layout & Styling")
        style_layout = QVBoxLayout(style_box)
        style_layout.setContentsMargins(10, 14, 10, 10)
        style_layout.setSpacing(8)

        # Layout Mode
        layout_row = QHBoxLayout()
        l_lbl = QLabel("Layout:")
        l_lbl.setStyleSheet("font-size: 11px; color: #94A3B8; min-width: 60px;")
        self.style_layout_mode = QComboBox()
        self.style_layout_mode.addItems(AVAILABLE_LAYOUTS)
        self.style_layout_mode.currentTextChanged.connect(self.on_layout_mode_changed)
        layout_row.addWidget(l_lbl)
        layout_row.addWidget(self.style_layout_mode, stretch=1)
        style_layout.addLayout(layout_row)

        # Template
        tpl_row = QHBoxLayout()
        tpl_lbl = QLabel("Template:")
        tpl_lbl.setStyleSheet("font-size: 11px; color: #94A3B8; min-width: 60px;")
        self.style_template = QComboBox()
        self._populate_template_dropdown(LAYOUT_STRIP)
        self.style_template.currentIndexChanged.connect(self.on_template_changed)
        tpl_row.addWidget(tpl_lbl)
        tpl_row.addWidget(self.style_template, stretch=1)
        style_layout.addLayout(tpl_row)

        # Foreground Design Overlay (5R & 4R)
        self.overlay_card_container = QWidget()
        ov_row = QHBoxLayout(self.overlay_card_container)
        ov_row.setContentsMargins(0, 0, 0, 0)
        ov_row.setSpacing(6)
        self.chk_card_overlay = QCheckBox("Design:")
        self.chk_card_overlay.setChecked(True)
        self.chk_card_overlay.setStyleSheet("font-size: 11px; color: #94A3B8; min-width: 60px;")
        self.chk_card_overlay.toggled.connect(self.on_card_overlay_changed)
        self.style_card_overlay = QComboBox()
        self.style_card_overlay.currentIndexChanged.connect(self.on_card_overlay_dropdown_changed)
        ov_row.addWidget(self.chk_card_overlay)
        ov_row.addWidget(self.style_card_overlay, stretch=1)
        self.overlay_card_container.setVisible(False)
        style_layout.addWidget(self.overlay_card_container)

        # Filter
        f_row = QHBoxLayout()
        f_lbl = QLabel("Filter:")
        f_lbl.setStyleSheet("font-size: 11px; color: #94A3B8; min-width: 60px;")
        self.style_filter = QComboBox()
        self.style_filter.addItems(AVAILABLE_FILTERS)
        self.style_filter.currentTextChanged.connect(self.session_ctrl.set_filter)
        f_row.addWidget(f_lbl)
        f_row.addWidget(self.style_filter, stretch=1)
        style_layout.addLayout(f_row)

        # Fit Mode
        fit_row = QHBoxLayout()
        fit_lbl = QLabel("Fit Mode:")
        fit_lbl.setStyleSheet("font-size: 11px; color: #94A3B8; min-width: 60px;")
        self.style_fit = QComboBox()
        self.style_fit.addItems(AVAILABLE_FIT_MODES)
        self.style_fit.currentTextChanged.connect(self.session_ctrl.set_fit_mode)
        fit_row.addWidget(fit_lbl)
        fit_row.addWidget(self.style_fit, stretch=1)
        style_layout.addLayout(fit_row)

        # Footer Text (Strip only)
        txt_row = QHBoxLayout()
        txt_lbl = QLabel("Footer:")
        txt_lbl.setStyleSheet("font-size: 11px; color: #94A3B8; min-width: 60px;")
        self.style_footer = QLineEdit()
        self.style_footer.setPlaceholderText("Event Name / Date")
        self.style_footer.textChanged.connect(self.session_ctrl.set_footer_text)
        txt_row.addWidget(txt_lbl)
        txt_row.addWidget(self.style_footer, stretch=1)
        style_layout.addLayout(txt_row)

        right_layout.addWidget(style_box)

        # Group 3: Latest Output Preview
        self.preview_box = QGroupBox("Latest Created Output")
        preview_layout = QVBoxLayout(self.preview_box)
        preview_layout.setContentsMargins(10, 14, 10, 10)
        preview_layout.setSpacing(8)

        self.latest_strip_thumb = QLabel()
        self.latest_strip_thumb.setFixedHeight(220)
        self.latest_strip_thumb.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.latest_strip_thumb.setStyleSheet("""
            QLabel {
                background-color: #06090F;
                border: 1px solid #1E293B;
                border-radius: 6px;
                color: #475569;
                font-size: 11px;
            }
        """)
        self.latest_strip_thumb.setText("No output generated yet\nShoot 3 photos to build layout")
        preview_layout.addWidget(self.latest_strip_thumb)

        self.lbl_latest_name = QLabel("")
        self.lbl_latest_name.setStyleSheet("font-size: 10px; color: #34D399; font-weight: 700;")
        self.lbl_latest_name.setAlignment(Qt.AlignmentFlag.AlignCenter)
        preview_layout.addWidget(self.lbl_latest_name)

        right_layout.addWidget(self.preview_box)
        right_layout.addStretch()

        right_scroll.setWidget(right_widget)
        splitter.addWidget(right_scroll)

        splitter.setSizes([880, 360])
        main_layout.addWidget(splitter)

    def connect_signals(self):
        # Folder watcher -> Session controller
        self.folder_watcher.photoDetected.connect(self.session_ctrl.add_photo)

        # Session controller -> UI
        self.session_ctrl.photoAdded.connect(self.on_photo_added)
        self.session_ctrl.sessionProgress.connect(self.on_session_progress)
        self.session_ctrl.stripBuildingStarted.connect(self.canvas.show_stitching)
        self.session_ctrl.stripCompleted.connect(self.on_strip_completed)
        self.session_ctrl.sessionReset.connect(self.on_session_reset)
        self.session_ctrl.countdownTick.connect(self.on_countdown_tick)
        self.session_ctrl.statusMessage.connect(self.session_subtitle.setText)

    def _populate_template_dropdown(self, layout_mode: str):
        self.style_template.blockSignals(True)
        self.style_template.clear()
        if layout_mode == LAYOUT_5R:
            self.style_template.addItem("Default (assets/template_5r.png)", DEFAULT_5R_TEMPLATE_PATH)
        elif layout_mode == LAYOUT_4R:
            self.style_template.addItem("Default (assets/template_4r.png)", DEFAULT_4R_TEMPLATE_PATH)
        else:
            self.style_template.addItem("Default (assets/template.png)", DEFAULT_TEMPLATE_PATH)
        self.style_template.addItem("Minimalist White (No Frame)", "")

        custom_path = self._custom_templates.get(layout_mode)
        if custom_path and os.path.exists(custom_path):
            self.style_template.addItem(f"Custom ({os.path.basename(custom_path)})", custom_path)
            self.style_template.setCurrentIndex(2)
        else:
            self.style_template.addItem("Browse Custom Template...", "browse")
            self.style_template.setCurrentIndex(0)
        self.style_template.blockSignals(False)

    def _populate_overlay_dropdown(self, layout_mode: str):
        self.style_card_overlay.blockSignals(True)
        self.style_card_overlay.clear()
        if layout_mode == LAYOUT_5R:
            self.style_card_overlay.addItem("Default (assets/overlay_5r.png)", DEFAULT_5R_OVERLAY_PATH)
        elif layout_mode == LAYOUT_4R:
            self.style_card_overlay.addItem("Default (assets/overlay_4r.png)", DEFAULT_4R_OVERLAY_PATH)

        custom_path = self._custom_overlays.get(layout_mode)
        if custom_path and os.path.exists(custom_path):
            self.style_card_overlay.addItem(f"Custom ({os.path.basename(custom_path)})", custom_path)
            self.style_card_overlay.setCurrentIndex(1)
        else:
            self.style_card_overlay.addItem("Browse Custom Overlay...", "browse")
            self.style_card_overlay.setCurrentIndex(0)
        self.style_card_overlay.blockSignals(False)

    def on_layout_mode_changed(self, layout_mode: str):
        self.session_ctrl.set_layout_mode(layout_mode)
        self.canvas.set_layout_mode(layout_mode)
        self._populate_template_dropdown(layout_mode)
        self.session_ctrl.set_template(self.style_template.currentData())

        is_card = layout_mode in (LAYOUT_5R, LAYOUT_4R)
        card_tag = "5R" if layout_mode == LAYOUT_5R else "4R"
        self.style_footer.setEnabled(not is_card)
        self.style_footer.setPlaceholderText(f"Disabled on {card_tag} (uses template artwork)" if is_card else "Event Name / Date")
        self.overlay_card_container.setVisible(is_card)
        if is_card:
            self.chk_card_overlay.setText(f"{card_tag} Design:")
            self._populate_overlay_dropdown(layout_mode)
        self._sync_card_overlay_state()

        badge_tips = (
            ["Shot 1 • Top Large", "Shot 2 • Bottom-Left", "Shot 3 • Bottom-Right"]
            if is_card else
            ["Shot 1 • Top", "Shot 2 • Middle", "Shot 3 • Bottom"]
        )
        for badge, tip in zip(self.badges, badge_tips):
            badge.setToolTip(tip)

    def _sync_card_overlay_state(self):
        layout_mode = self.style_layout_mode.currentText()
        is_card = layout_mode in (LAYOUT_5R, LAYOUT_4R)
        is_minimalist = (self.style_template.currentData() == "")
        self.chk_card_overlay.setEnabled(is_card and not is_minimalist)
        self.style_card_overlay.setEnabled(is_card and (not is_minimalist) and self.chk_card_overlay.isChecked())
        default_ov = DEFAULT_5R_OVERLAY_PATH if layout_mode == LAYOUT_5R else DEFAULT_4R_OVERLAY_PATH
        ov_path = self.style_card_overlay.currentData()
        if not ov_path or ov_path == "browse":
            ov_path = default_ov
        self.session_ctrl.set_card_overlay(is_card and (not is_minimalist) and self.chk_card_overlay.isChecked(), ov_path)

    def on_card_overlay_changed(self, _checked: bool):
        self._sync_card_overlay_state()

    def on_card_overlay_dropdown_changed(self, index: int):
        selected_data = self.style_card_overlay.currentData()
        layout_mode = self.style_layout_mode.currentText()
        if selected_data == "browse":
            file_path, _ = QFileDialog.getOpenFileName(
                self, "Select Foreground Design PNG", "", "PNG Images (*.png);;Images (*.png *.jpg *.jpeg)"
            )
            if file_path:
                self._custom_overlays[layout_mode] = file_path
                self.style_card_overlay.blockSignals(True)
                self.style_card_overlay.setItemText(index, f"Custom ({os.path.basename(file_path)})")
                self.style_card_overlay.setItemData(index, file_path)
                self.style_card_overlay.blockSignals(False)
            else:
                self.style_card_overlay.blockSignals(True)
                self.style_card_overlay.setCurrentIndex(0)
                self.style_card_overlay.blockSignals(False)
        self._sync_card_overlay_state()

    def on_template_changed(self, index: int):
        selected_data = self.style_template.currentData()
        layout_mode = self.style_layout_mode.currentText()
        if selected_data == "browse":
            file_path, _ = QFileDialog.getOpenFileName(
                self, "Select Layout Background / Overlay Template", "", "Images (*.png *.jpg *.jpeg)"
            )
            if file_path:
                self._custom_templates[layout_mode] = file_path
                self.style_template.setItemText(index, f"Custom ({os.path.basename(file_path)})")
                self.style_template.setItemData(index, file_path)
                self.session_ctrl.set_template(file_path)
            else:
                self.style_template.setCurrentIndex(0)
                self.session_ctrl.set_template(self.style_template.currentData())
        else:
            self.session_ctrl.set_template(selected_data)
        self._sync_card_overlay_state()

    def choose_watch_folder(self):
        new_dir = QFileDialog.getExistingDirectory(self, "Select Sony Remote Save Destination", self.folder_watcher.watch_dir)
        if new_dir:
            self.folder_watcher.set_watch_dir(new_dir)
            self.lbl_folder_path.setText(new_dir)
            self.lbl_folder_indicator.setText(f"Watching Folder: {os.path.basename(new_dir)}/ (Ready for camera shots)")

    def on_photo_added(self, slot_idx: int, photo_path: str):
        if 0 <= slot_idx < 3:
            self.badges[slot_idx].set_captured(photo_path)
            self.canvas.show_photo_preview(photo_path, slot_idx, 3)

    def on_session_progress(self, current: int, total: int):
        target_name = self.session_ctrl._layout_display_name()
        if current == 0:
            self.session_subtitle.setText(f"Ready for Photo 1 of {total} (Press Camera Shutter)")
            self.session_subtitle.setStyleSheet("font-size: 12px; font-weight: 600; color: #38BDF8;")
        elif current < total:
            self.session_subtitle.setText(f"Captured {current} of {total}! Shoot next photo...")
            self.session_subtitle.setStyleSheet("font-size: 12px; font-weight: 700; color: #F59E0B;")
        else:
            self.session_subtitle.setText(f"All 3 photos captured! Compiling {target_name}...")
            self.session_subtitle.setStyleSheet("font-size: 12px; font-weight: 800; color: #10B981;")

    def on_strip_completed(self, output_path: str):
        pix = QPixmap(output_path)
        if not pix.isNull():
            self.latest_strip_thumb.setPixmap(
                pix.scaled(
                    self.latest_strip_thumb.size(),
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation
                )
            )
        self.lbl_latest_name.setText(os.path.basename(output_path))
        self.canvas.show_completed_strip(output_path, 4)
        if self.session_ctrl.layout_mode == LAYOUT_5R:
            self.fiveRCreated.emit(output_path)
        elif self.session_ctrl.layout_mode == LAYOUT_4R:
            self.fourRCreated.emit(output_path)
        else:
            self.stripCreated.emit(output_path)

    def on_countdown_tick(self, seconds_left: int):
        if seconds_left > 0:
            if self.session_ctrl.layout_mode == LAYOUT_5R:
                done_lbl = "5R complete"
            elif self.session_ctrl.layout_mode == LAYOUT_4R:
                done_lbl = "4R complete"
            else:
                done_lbl = "Strip complete"
            self.session_subtitle.setText(f"✓ {done_lbl}! Next session starts in {seconds_left}s...")
            self.session_subtitle.setStyleSheet("font-size: 12px; font-weight: 800; color: #10B981;")
            self.canvas.update_countdown(seconds_left)

    def on_session_reset(self):
        for b in self.badges:
            b.reset()
        self.canvas.reset_to_idle()
        self.session_subtitle.setText("Ready for Photo 1 of 3 (Press Camera Shutter)")
        self.session_subtitle.setStyleSheet("font-size: 12px; font-weight: 600; color: #38BDF8;")

    def simulate_camera_shot(self):
        watch_dir = self.folder_watcher.watch_dir
        os.makedirs(watch_dir, exist_ok=True)

        test_source = None
        for candidate in [
            os.path.join(watch_dir, "test_photo_1.jpg"),
            os.path.join(watch_dir, "test_photo_2.jpg"),
            os.path.join(watch_dir, "test_photo_3.jpg"),
            os.path.join(DEFAULT_TEMPLATE_PATH)
        ]:
            if os.path.exists(candidate):
                test_source = candidate
                break

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        dest_filename = f"simulated_shot_{timestamp}.jpg"
        dest_path = os.path.join(watch_dir, dest_filename)

        if test_source and os.path.exists(test_source):
            shutil.copyfile(test_source, dest_path)
        else:
            dummy = Image.new("RGB", (660, 440), color=(50, 100, 150))
            dummy.save(dest_path, "JPEG")

    def closeEvent(self, event):
        if self.folder_watcher:
            self.folder_watcher.stop()
        super().closeEvent(event)
