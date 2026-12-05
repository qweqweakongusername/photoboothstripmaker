import os
import subprocess
import sys
from datetime import datetime
from PIL import Image
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QComboBox,
    QGroupBox, QFileDialog, QSplitter, QMessageBox, QFrame, QSizePolicy
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QPixmap

from config.settings import (
    A4_WIDTH, A4_HEIGHT, GUIDELINE_STYLES, SAVED_STRIPS_DIR, A4_HISTORY_DIR
)
from core.a4_compiler import compile_a4_sheet
from ui.components.strip_gallery import StripGallery
from ui.components.zoomable_preview import ZoomablePreview

class MiniSlotWidget(QFrame):
    """Miniature visual representation of one A4 grid slot (S1 to S6)."""
    slotClicked = pyqtSignal(int)
    slotCleared = pyqtSignal(int)

    def __init__(self, slot_index: int, parent=None):
        super().__init__(parent)
        self.slot_index = slot_index
        self.strip_path = None

        self.setStyleSheet("""
            MiniSlotWidget {
                background-color: #0F172A;
                border: 1px dashed #334155;
                border-radius: 6px;
            }
            MiniSlotWidget:hover {
                border-color: #38BDF8;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(2)

        self.thumb = QLabel(f"S{slot_index + 1}")
        self.thumb.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.thumb.setFixedSize(38, 76)
        self.thumb.setStyleSheet("color: #64748B; font-size: 10px; font-weight: bold;")
        layout.addWidget(self.thumb, alignment=Qt.AlignmentFlag.AlignCenter)

        self.btn_pick = QPushButton("Pick")
        self.btn_pick.setStyleSheet("font-size: 9px; padding: 2px 4px; background-color: #1E293B;")
        self.btn_pick.clicked.connect(lambda: self.slotClicked.emit(self.slot_index))
        layout.addWidget(self.btn_pick)

    def set_strip(self, file_path: str):
        if not file_path or not os.path.exists(file_path):
            self.clear_slot()
            return
        self.strip_path = file_path
        pixmap = QPixmap(file_path)
        if not pixmap.isNull():
            scaled = pixmap.scaled(38, 76, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            self.thumb.setPixmap(scaled)
            self.thumb.setText("")
            self.setStyleSheet("""
                MiniSlotWidget {
                    background-color: #060913;
                    border: 1px solid #10B981;
                    border-radius: 6px;
                }
            """)
            self.btn_pick.setText("✕")
            self.btn_pick.setStyleSheet("font-size: 9px; padding: 2px 4px; background-color: #450A0A; color: #FCA5A5;")
            try:
                self.btn_pick.clicked.disconnect()
            except Exception:
                pass
            self.btn_pick.clicked.connect(lambda: self.slotCleared.emit(self.slot_index))

    def clear_slot(self):
        self.strip_path = None
        self.thumb.clear()
        self.thumb.setText(f"S{self.slot_index + 1}")
        self.setStyleSheet("""
            MiniSlotWidget {
                background-color: #0F172A;
                border: 1px dashed #334155;
                border-radius: 6px;
            }
        """)
        self.btn_pick.setText("Pick")
        self.btn_pick.setStyleSheet("font-size: 9px; padding: 2px 4px; background-color: #1E293B;")
        try:
            self.btn_pick.clicked.disconnect()
        except Exception:
            pass
        self.btn_pick.clicked.connect(lambda: self.slotClicked.emit(self.slot_index))


class PrintManagerView(QWidget):
    """
    Tab 2: A4 Sheet Batch Layout & Automatic Export Studio
    Provides visual 6-slot A4 portrait grid tiling, live 2480x3508 preview,
    cutting guidelines, and 1-click automatic high-resolution PNG/PDF export.
    """
    statusMessage = pyqtSignal(str, bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.slot_paths = [None] * 6
        self.latest_a4_path = None
        self.setup_ui()

    def setup_ui(self):
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(10)

        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.splitter.setChildrenCollapsible(False)

        # -------------------------------------------------------------
        # LEFT PANEL: Strip Library & 6-Slot Grid
        # -------------------------------------------------------------
        left_widget = QWidget()
        left_widget.setMinimumWidth(360)
        left_widget.setMaximumWidth(480)
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(4, 4, 4, 4)
        left_layout.setSpacing(10)

        # Strip Gallery
        self.gallery = StripGallery()
        self.gallery.stripSelected.connect(self.on_gallery_strip_selected)
        self.gallery.assignToSlotRequested.connect(self.assign_strip_to_slot)
        self.gallery.duplicate6xRequested.connect(self.duplicate_strip_6x)
        self.gallery.autoFillRecentRequested.connect(self.auto_fill_recent_6)
        self.gallery.clearLayoutRequested.connect(self.clear_all_slots)
        left_layout.addWidget(self.gallery, stretch=3)

        # 6-Slot A4 Mini Grid Visualizer
        grid_box = QGroupBox("A4 Sheet Slots (6 Strips Portrait)")
        grid_box_layout = QVBoxLayout(grid_box)
        grid_box_layout.setContentsMargins(8, 14, 8, 8)
        grid_box_layout.setSpacing(6)

        self.mini_slots = []
        # Row 1 (S1, S2, S3)
        row1_layout = QHBoxLayout()
        row1_layout.setSpacing(6)
        for i in range(3):
            slot = MiniSlotWidget(i)
            slot.slotClicked.connect(self.browse_strip_for_slot)
            slot.slotCleared.connect(self.clear_single_slot)
            row1_layout.addWidget(slot)
            self.mini_slots.append(slot)
        grid_box_layout.addLayout(row1_layout)

        # Row 2 (S4, S5, S6)
        row2_layout = QHBoxLayout()
        row2_layout.setSpacing(6)
        for i in range(3, 6):
            slot = MiniSlotWidget(i)
            slot.slotClicked.connect(self.browse_strip_for_slot)
            slot.slotCleared.connect(self.clear_single_slot)
            row2_layout.addWidget(slot)
            self.mini_slots.append(slot)
        grid_box_layout.addLayout(row2_layout)

        left_layout.addWidget(grid_box, stretch=2)

        self.splitter.addWidget(left_widget)

        # -------------------------------------------------------------
        # RIGHT PANEL: High-Res A4 Canvas & Export Controls
        # -------------------------------------------------------------
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(10)

        # A4 Zoomable Preview Canvas
        self.a4_preview = ZoomablePreview(placeholder_text="Assign strips or click Auto-Fill 6 to generate live A4 sheet preview")
        right_layout.addWidget(self.a4_preview, stretch=4)

        # Guidelines & Export Options Card
        controls_box = QGroupBox("A4 Layout Guidelines & 1-Click Export")
        controls_layout = QVBoxLayout(controls_box)
        controls_layout.setContentsMargins(10, 14, 10, 10)
        controls_layout.setSpacing(10)

        # Row 1: Guidelines Selection
        config_row = QHBoxLayout()
        config_row.setSpacing(10)

        guide_lbl = QLabel("Cut Guidelines:")
        guide_lbl.setStyleSheet("font-size: 11px; font-weight: 600; color: #94A3B8; min-width: 95px;")
        self.guideline_dropdown = QComboBox()
        self.guideline_dropdown.addItems(GUIDELINE_STYLES)
        self.guideline_dropdown.currentTextChanged.connect(lambda: self.update_live_preview())
        config_row.addWidget(guide_lbl)
        config_row.addWidget(self.guideline_dropdown, stretch=1)
        config_row.addStretch()

        controls_layout.addLayout(config_row)

        # Row 2: Action Buttons (Automatic High-Res PNG, PDF, History Folder)
        actions_row = QHBoxLayout()
        actions_row.setSpacing(8)

        self.btn_export_png = QPushButton("💾 EXPORT HIGH-RES PNG")
        self.btn_export_png.setToolTip("Automatically compiles and saves full-resolution A4 PNG into a4_history/")
        self.btn_export_png.setStyleSheet("""
            QPushButton {
                background-color: #059669;
                color: white;
                font-size: 12px;
                font-weight: 700;
                padding: 11px 18px;
                border-radius: 6px;
                border: 1px solid #10B981;
            }
            QPushButton:hover { background-color: #047857; }
            QPushButton:disabled { background-color: #1E293B; color: #64748B; border-color: #334155; }
        """)
        self.btn_export_png.setEnabled(False)
        self.btn_export_png.clicked.connect(self.export_high_res_png_auto)
        actions_row.addWidget(self.btn_export_png, stretch=3)

        self.btn_export_pdf = QPushButton("📄 SAVE AS PDF")
        self.btn_export_pdf.setToolTip("Automatically compiles and saves 300 DPI PDF into a4_history/")
        self.btn_export_pdf.setStyleSheet("""
            QPushButton {
                background-color: #4F46E5;
                color: white;
                font-size: 12px;
                font-weight: 700;
                padding: 11px 18px;
                border-radius: 6px;
                border: 1px solid #6366F1;
            }
            QPushButton:hover { background-color: #4338CA; }
            QPushButton:disabled { background-color: #1E293B; color: #64748B; border-color: #334155; }
        """)
        self.btn_export_pdf.setEnabled(False)
        self.btn_export_pdf.clicked.connect(self.export_pdf_auto)
        actions_row.addWidget(self.btn_export_pdf, stretch=2)

        self.btn_open_history = QPushButton("📁 History Folder")
        self.btn_open_history.setStyleSheet("font-size: 12px; font-weight: 600; padding: 11px 14px; background-color: #1E293B;")
        self.btn_open_history.clicked.connect(self.open_history_folder)
        actions_row.addWidget(self.btn_open_history, stretch=1)

        controls_layout.addLayout(actions_row)
        right_layout.addWidget(controls_box, stretch=1)

        self.splitter.addWidget(right_widget)
        self.splitter.setSizes([400, 920])

        main_layout.addWidget(self.splitter)

    # -------------------------------------------------------------
    # LOGIC & ACTIONS
    # -------------------------------------------------------------
    def refresh_gallery(self):
        self.gallery.refresh_gallery()

    def on_gallery_strip_selected(self, path: str):
        empty_idx = next((i for i, p in enumerate(self.slot_paths) if p is None), None)
        if empty_idx is not None:
            self.assign_strip_to_slot(path, empty_idx)
        else:
            self.assign_strip_to_slot(path, 0)

    def assign_strip_to_slot(self, file_path: str, slot_index: int):
        if 0 <= slot_index < 6:
            self.slot_paths[slot_index] = file_path
            self.mini_slots[slot_index].set_strip(file_path)
            self.update_live_preview()

    def clear_single_slot(self, slot_index: int):
        if 0 <= slot_index < 6:
            self.slot_paths[slot_index] = None
            self.mini_slots[slot_index].clear_slot()
            self.update_live_preview()

    def browse_strip_for_slot(self, slot_index: int):
        file_path, _ = QFileDialog.getOpenFileName(
            self, f"Select Strip for A4 Slot {slot_index + 1}",
            SAVED_STRIPS_DIR, "Strips (*.png *.jpg *.jpeg)"
        )
        if file_path:
            self.assign_strip_to_slot(file_path, slot_index)

    def auto_fill_recent_6(self):
        if not os.path.exists(SAVED_STRIPS_DIR):
            return
        all_strips = [
            os.path.join(SAVED_STRIPS_DIR, f)
            for f in os.listdir(SAVED_STRIPS_DIR)
            if f.lower().endswith(('.png', '.jpg', '.jpeg'))
        ]
        all_strips.sort(key=lambda p: os.path.getmtime(p), reverse=True)

        if not all_strips:
            self.statusMessage.emit("No saved strips found in saved_strips/ to auto-fill.", True)
            return

        for i in range(6):
            if i < len(all_strips):
                self.slot_paths[i] = all_strips[i]
                self.mini_slots[i].set_strip(all_strips[i])
            else:
                self.slot_paths[i] = all_strips[i % len(all_strips)]
                self.mini_slots[i].set_strip(all_strips[i % len(all_strips)])

        self.update_live_preview()
        self.statusMessage.emit("Auto-filled A4 layout with recent strips.", False)

    def duplicate_strip_6x(self, file_path: str):
        if not file_path or not os.path.exists(file_path):
            return
        for i in range(6):
            self.slot_paths[i] = file_path
            self.mini_slots[i].set_strip(file_path)

        self.update_live_preview()
        self.statusMessage.emit(f"Duplicated {os.path.basename(file_path)} across all 6 slots.", False)

    def clear_all_slots(self):
        self.slot_paths = [None] * 6
        for slot in self.mini_slots:
            slot.clear_slot()
        self.a4_preview.clear()
        self.btn_export_png.setEnabled(False)
        self.btn_export_pdf.setEnabled(False)
        self.latest_a4_path = None
        self.statusMessage.emit("A4 layout cleared.", False)

    def _get_filled_slots(self):
        valid_paths = [p for p in self.slot_paths if p is not None and os.path.exists(p)]
        if not valid_paths:
            return []
        filled = []
        for i in range(6):
            if self.slot_paths[i] and os.path.exists(self.slot_paths[i]):
                filled.append(self.slot_paths[i])
            else:
                filled.append(valid_paths[i % len(valid_paths)])
        return filled

    def update_live_preview(self):
        """Updates the high-res on-screen preview automatically without creating a new file."""
        filled_slots = self._get_filled_slots()
        if not filled_slots:
            self.a4_preview.clear()
            self.btn_export_png.setEnabled(False)
            self.btn_export_pdf.setEnabled(False)
            return

        guideline_style = self.guideline_dropdown.currentText()
        try:
            # Compile in memory for preview
            a4_img, saved_path = compile_a4_sheet(filled_slots, guideline_style)
            self.latest_a4_path = saved_path
            self.a4_preview.set_pil_image(a4_img, f"Live A4 Preview: {A4_WIDTH}×{A4_HEIGHT} px (300 DPI)")
            self.btn_export_png.setEnabled(True)
            self.btn_export_pdf.setEnabled(True)
        except Exception as e:
            print(f"[PrintManagerView] Preview error: {e}")

    def export_high_res_png_auto(self):
        """
        1-Click Export: Automatically compiles the A4 sheet and saves it
        directly to a4_history/ with a timestamp without asking the user to browse.
        """
        filled_slots = self._get_filled_slots()
        if not filled_slots:
            QMessageBox.warning(self, "Export Warning", "Please add at least 1 strip to the A4 layout before exporting.")
            return

        guideline_style = self.guideline_dropdown.currentText()
        os.makedirs(A4_HISTORY_DIR, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"print_ready_A4_{timestamp}.png"

        try:
            a4_img, saved_path = compile_a4_sheet(
                strip_sources=filled_slots,
                guideline_style=guideline_style,
                output_filename=filename
            )
            self.latest_a4_path = saved_path
            self.a4_preview.set_pil_image(a4_img, f"Saved A4: {A4_WIDTH}×{A4_HEIGHT} px (300 DPI)")
            
            self.statusMessage.emit(f"Saved A4 Sheet to: {filename}", False)
        except Exception as e:
            QMessageBox.warning(self, "Export Error", f"Failed to export A4 sheet: {e}")

    def export_pdf_auto(self):
        """
        1-Click PDF Export: Automatically compiles and saves a 300 DPI PDF directly to a4_history/.
        """
        filled_slots = self._get_filled_slots()
        if not filled_slots:
            QMessageBox.warning(self, "Export Warning", "Please add at least 1 strip to the A4 layout before exporting.")
            return

        guideline_style = self.guideline_dropdown.currentText()
        os.makedirs(A4_HISTORY_DIR, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        pdf_filename = f"print_ready_A4_{timestamp}.pdf"
        pdf_path = os.path.join(A4_HISTORY_DIR, pdf_filename)

        try:
            a4_img, _ = compile_a4_sheet(filled_slots, guideline_style)
            rgb_img = a4_img.convert("RGB")
            rgb_img.save(pdf_path, "PDF", resolution=300.0)
            self.statusMessage.emit(f"Saved PDF to: {pdf_filename}", False)
        except Exception as e:
            QMessageBox.warning(self, "Export Error", f"Failed to export PDF: {e}")

    def open_history_folder(self):
        os.makedirs(A4_HISTORY_DIR, exist_ok=True)
        if sys.platform == "win32":
            os.startfile(A4_HISTORY_DIR)
        else:
            subprocess.Popen(["explorer", A4_HISTORY_DIR])
