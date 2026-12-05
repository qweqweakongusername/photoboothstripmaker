from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QScrollArea, QSizePolicy
)
from PyQt6.QtGui import QPixmap, QImage
from PyQt6.QtCore import Qt
from PIL import Image
from typing import Optional, Union

class ZoomablePreview(QWidget):
    """
    A zoomable, scrollable image canvas with toolbar controls
    (Zoom In, Zoom Out, Fit to Window, 100% Actual Size).
    """
    def __init__(self, placeholder_text: str = "No Preview Available", parent=None):
        super().__init__(parent)
        self.placeholder_text = placeholder_text
        self.original_pixmap: Optional[QPixmap] = None
        self.current_scale = 1.0
        self.is_fit_mode = True

        self.setup_ui()

    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(6)

        # Toolbar
        self.toolbar = QHBoxLayout()
        self.toolbar.setSpacing(6)

        self.info_label = QLabel(self.placeholder_text)
        self.info_label.setStyleSheet("color: #94A3B8; font-size: 11px; font-weight: 600;")
        self.toolbar.addWidget(self.info_label)

        self.toolbar.addStretch()

        self.btn_zoom_out = QPushButton("−")
        self.btn_zoom_out.setToolTip("Zoom Out")
        self.btn_zoom_out.setFixedSize(28, 24)
        self.btn_zoom_out.clicked.connect(self.zoom_out)
        self.toolbar.addWidget(self.btn_zoom_out)

        self.zoom_label = QLabel("Fit")
        self.zoom_label.setStyleSheet("color: #38BDF8; font-size: 11px; font-weight: bold; min-width: 40px;")
        self.zoom_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.toolbar.addWidget(self.zoom_label)

        self.btn_zoom_in = QPushButton("+")
        self.btn_zoom_in.setToolTip("Zoom In")
        self.btn_zoom_in.setFixedSize(28, 24)
        self.btn_zoom_in.clicked.connect(self.zoom_in)
        self.toolbar.addWidget(self.btn_zoom_in)

        self.btn_fit = QPushButton("Fit")
        self.btn_fit.setToolTip("Fit to Window")
        self.btn_fit.setFixedSize(36, 24)
        self.btn_fit.clicked.connect(self.fit_to_window)
        self.toolbar.addWidget(self.btn_fit)

        self.btn_100 = QPushButton("1:1")
        self.btn_100.setToolTip("Actual Size (100%)")
        self.btn_100.setFixedSize(36, 24)
        self.btn_100.clicked.connect(self.actual_size)
        self.toolbar.addWidget(self.btn_100)

        main_layout.addLayout(self.toolbar)

        # Scroll Area
        self.scroll_area = QScrollArea()
        self.scroll_area.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setStyleSheet("""
            QScrollArea {
                background-color: #060913;
                border: 1px solid #1E293B;
                border-radius: 8px;
            }
        """)

        self.canvas_label = QLabel(self.placeholder_text)
        self.canvas_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.canvas_label.setStyleSheet("color: #475569; font-size: 13px; font-weight: 500;")
        self.scroll_area.setWidget(self.canvas_label)

        main_layout.addWidget(self.scroll_area)

    def set_pil_image(self, pil_img: Image.Image, subtitle: str = ""):
        """Converts a PIL Image to QPixmap and displays it."""
        if pil_img is None:
            self.clear()
            return
        
        rgb_img = pil_img.convert("RGBA")
        data = rgb_img.tobytes("raw", "RGBA")
        qimg = QImage(data, rgb_img.width, rgb_img.height, QImage.Format.Format_RGBA8888)
        pixmap = QPixmap.fromImage(qimg)
        self.set_pixmap(pixmap, subtitle or f"{rgb_img.width}×{rgb_img.height} px")

    def set_image_path(self, file_path: str, subtitle: str = ""):
        """Loads an image file and displays it."""
        pixmap = QPixmap(file_path)
        if not pixmap.isNull():
            self.set_pixmap(pixmap, subtitle or f"{pixmap.width()}×{pixmap.height()} px")

    def set_pixmap(self, pixmap: QPixmap, subtitle: str = ""):
        self.original_pixmap = pixmap
        if subtitle:
            self.info_label.setText(subtitle)
        if self.is_fit_mode:
            self.fit_to_window()
        else:
            self._apply_scale()

    def fit_to_window(self):
        self.is_fit_mode = True
        self.zoom_label.setText("Fit")
        if not self.original_pixmap or self.original_pixmap.isNull():
            return

        viewport_size = self.scroll_area.viewport().size()
        available_w = max(100, viewport_size.width() - 20)
        available_h = max(100, viewport_size.height() - 20)

        scaled = self.original_pixmap.scaled(
            available_w,
            available_h,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        )
        self.canvas_label.setPixmap(scaled)

    def actual_size(self):
        self.is_fit_mode = False
        self.current_scale = 1.0
        self.zoom_label.setText("100%")
        if self.original_pixmap and not self.original_pixmap.isNull():
            self.canvas_label.setPixmap(self.original_pixmap)

    def zoom_in(self):
        self.is_fit_mode = False
        self.current_scale = min(4.0, self.current_scale * 1.25)
        self.zoom_label.setText(f"{int(self.current_scale * 100)}%")
        self._apply_scale()

    def zoom_out(self):
        self.is_fit_mode = False
        self.current_scale = max(0.15, self.current_scale / 1.25)
        self.zoom_label.setText(f"{int(self.current_scale * 100)}%")
        self._apply_scale()

    def _apply_scale(self):
        if not self.original_pixmap or self.original_pixmap.isNull():
            return
        new_w = int(self.original_pixmap.width() * self.current_scale)
        new_h = int(self.original_pixmap.height() * self.current_scale)
        scaled = self.original_pixmap.scaled(
            new_w, new_h,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        )
        self.canvas_label.setPixmap(scaled)

    def clear(self):
        self.original_pixmap = None
        self.canvas_label.clear()
        self.canvas_label.setText(self.placeholder_text)
        self.info_label.setText(self.placeholder_text)
        self.zoom_label.setText("Fit")

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.is_fit_mode and self.original_pixmap:
            self.fit_to_window()
