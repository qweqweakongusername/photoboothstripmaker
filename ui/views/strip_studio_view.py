import os
from datetime import datetime
from PIL import Image
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QComboBox,
    QLineEdit, QGroupBox, QFileDialog, QSplitter, QScrollArea, QMessageBox,
    QSizePolicy, QCheckBox
)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QDragEnterEvent, QDropEvent

from config.settings import (
    AVAILABLE_FILTERS, AVAILABLE_FIT_MODES, AVAILABLE_LAYOUTS,
    LAYOUT_STRIP, LAYOUT_5R, LAYOUT_4R,
    DEFAULT_TEMPLATE_PATH, DEFAULT_5R_TEMPLATE_PATH, DEFAULT_5R_OVERLAY_PATH,
    DEFAULT_4R_TEMPLATE_PATH, DEFAULT_4R_OVERLAY_PATH,
    SAVED_STRIPS_DIR, SAVED_5R_DIR, SAVED_4R_DIR, STRIP_WIDTH, STRIP_HEIGHT,
    FIVE_R_WIDTH, FIVE_R_HEIGHT, FOUR_R_WIDTH, FOUR_R_HEIGHT, TEMP_DIR
)
from core.strip_stitcher import (
    build_photo_strip, build_5r_layout, build_4r_layout,
    batch_compile_folder, get_next_incrementing_filename
)
from core.image_processor import open_image_safely
from ui.components.photo_slot_card import PhotoSlotCard
from ui.components.photo_gallery import PhotoSourceGallery
from ui.components.zoomable_preview import ZoomablePreview

class StripStudioView(QWidget):
    """
    Tab 1: Interactive Photo Strip Studio
    Features:
    - Photo Library Gallery (left): Visual thumbnail browser for any selected folder,
      with directory picker, Auto-Fill 3 (Latest), and 1-click slot assignment.
    - Active Strip Builder (middle): 3 drag-and-drop slots, swap, rotate, sizing,
      filters, overlay frame, footer text, and 1-click "Save Strip".
    - Live Real-Time Canvas (right): Instant 817×1744 vertical preview.
    """
    stripCreated = pyqtSignal(str)   # Emits path of newly created strip
    fiveRCreated = pyqtSignal(str)   # Emits path of newly created 5R photo
    fourRCreated = pyqtSignal(str)   # Emits path of newly created 4R photo

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        
        self.photo_paths = [None, None, None]
        self.photo_rotations = [0, 0, 0]
        self.active_layout = LAYOUT_STRIP
        self._custom_templates = {LAYOUT_STRIP: None, LAYOUT_5R: None, LAYOUT_4R: None}
        self._custom_overlays = {LAYOUT_5R: None, LAYOUT_4R: None}
        self.custom_template_path = DEFAULT_TEMPLATE_PATH
        self.custom_card_overlay_path = None
        
        # Debounce timer for smooth live rendering
        self.render_timer = QTimer(self)
        self.render_timer.setSingleShot(True)
        self.render_timer.setInterval(80)
        self.render_timer.timeout.connect(self.update_live_preview)

        self.setup_ui()

    def setup_ui(self):
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(10)

        # 3-Panel Splitter: [ Photo Library ] | [ Strip Slots & Controls ] | [ Live Preview ]
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.splitter.setChildrenCollapsible(False)

        # =============================================================
        # PANEL 1 (LEFT): Photo Library / Directory Browser
        # =============================================================
        left_container = QWidget()
        left_container.setMinimumWidth(260)
        left_container.setMaximumWidth(360)
        left_layout = QVBoxLayout(left_container)
        left_layout.setContentsMargins(2, 2, 4, 2)
        left_layout.setSpacing(8)

        self.photo_gallery = PhotoSourceGallery(default_dir=TEMP_DIR)
        self.photo_gallery.photoSelected.connect(self.on_gallery_photo_clicked)
        self.photo_gallery.assignToSlotRequested.connect(self.assign_photo_to_slot)
        self.photo_gallery.autoFill3Requested.connect(self.auto_fill_3_recent)
        left_layout.addWidget(self.photo_gallery)

        self.splitter.addWidget(left_container)

        # =============================================================
        # PANEL 2 (MIDDLE): 3 Photo Slots & Customization
        # =============================================================
        middle_scroll = QScrollArea()
        middle_scroll.setWidgetResizable(True)
        middle_scroll.setMinimumWidth(320)
        middle_scroll.setMaximumWidth(460)
        middle_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        middle_scroll.setStyleSheet("""
            QScrollArea {
                background-color: transparent;
                border: none;
            }
        """)

        middle_widget = QWidget()
        middle_layout = QVBoxLayout(middle_widget)
        middle_layout.setContentsMargins(4, 2, 8, 2)
        middle_layout.setSpacing(8)

        # Top Action Bar
        top_bar = QHBoxLayout()
        top_bar.setSpacing(6)

        title_lbl = QLabel("Strip Builder")
        title_lbl.setStyleSheet("font-size: 14px; font-weight: 800; color: #F8FAFC;")
        top_bar.addWidget(title_lbl)

        top_bar.addStretch()

        self.btn_clear_all = QPushButton("🧹 Clear All")
        self.btn_clear_all.setToolTip("Clear all 3 photo slots")
        self.btn_clear_all.setStyleSheet("font-size: 11px; padding: 5px 10px; background-color: #1E293B; color: #EF4444; font-weight: bold;")
        self.btn_clear_all.clicked.connect(self.clear_all_slots)
        top_bar.addWidget(self.btn_clear_all)

        middle_layout.addLayout(top_bar)

        # 3 Photo Slot Cards
        self.slot_cards = []
        slot_titles = ["SLOT 1 • TOP", "SLOT 2 • MIDDLE", "SLOT 3 • BOTTOM"]
        for i in range(3):
            card = PhotoSlotCard(slot_index=i, slot_title=slot_titles[i])
            card.photoChanged.connect(self.on_photo_changed)
            card.swapRequested.connect(self.swap_slots)
            card.cleared.connect(self.on_slot_cleared)
            card.rotateRequested.connect(self.rotate_slot)
            middle_layout.addWidget(card)
            self.slot_cards.append(card)

        # Customization Box
        style_box = QGroupBox("Layout Customization & Branding")
        style_layout = QVBoxLayout(style_box)
        style_layout.setContentsMargins(10, 14, 10, 10)
        style_layout.setSpacing(8)

        # Row 0: Output Layout
        layout_row = QHBoxLayout()
        layout_lbl = QLabel("Layout Size:")
        layout_lbl.setStyleSheet("font-size: 11px; font-weight: 600; color: #94A3B8; min-width: 80px;")
        self.layout_dropdown = QComboBox()
        self.layout_dropdown.addItems(AVAILABLE_LAYOUTS)
        self.layout_dropdown.currentTextChanged.connect(self.on_layout_changed)
        layout_row.addWidget(layout_lbl)
        layout_row.addWidget(self.layout_dropdown, stretch=1)
        style_layout.addLayout(layout_row)

        # Row 1: Fit Mode
        fit_row = QHBoxLayout()
        fit_lbl = QLabel("Photo Sizing:")
        fit_lbl.setStyleSheet("font-size: 11px; font-weight: 600; color: #94A3B8; min-width: 80px;")
        self.fit_dropdown = QComboBox()
        self.fit_dropdown.addItems(AVAILABLE_FIT_MODES)
        self.fit_dropdown.currentTextChanged.connect(self.schedule_render)
        fit_row.addWidget(fit_lbl)
        fit_row.addWidget(self.fit_dropdown, stretch=1)
        style_layout.addLayout(fit_row)

        # Row 2: Filter Preset
        filter_row = QHBoxLayout()
        filter_lbl = QLabel("Color Preset:")
        filter_lbl.setStyleSheet("font-size: 11px; font-weight: 600; color: #94A3B8; min-width: 80px;")
        self.filter_dropdown = QComboBox()
        self.filter_dropdown.addItems(AVAILABLE_FILTERS)
        self.filter_dropdown.currentTextChanged.connect(self.schedule_render)
        filter_row.addWidget(filter_lbl)
        filter_row.addWidget(self.filter_dropdown, stretch=1)
        style_layout.addLayout(filter_row)

        # Row 3: Template Selection
        template_row = QHBoxLayout()
        template_lbl = QLabel("Overlay Frame:")
        template_lbl.setStyleSheet("font-size: 11px; font-weight: 600; color: #94A3B8; min-width: 80px;")
        self.template_dropdown = QComboBox()
        self._populate_template_dropdown(LAYOUT_STRIP)
        self.template_dropdown.currentIndexChanged.connect(self.on_template_changed)
        template_row.addWidget(template_lbl)
        template_row.addWidget(self.template_dropdown, stretch=1)
        style_layout.addLayout(template_row)

        # Row 3b: Foreground Design Overlay (5R & 4R)
        self.overlay_card_container = QWidget()
        ov_row = QHBoxLayout(self.overlay_card_container)
        ov_row.setContentsMargins(0, 0, 0, 0)
        ov_row.setSpacing(6)
        self.chk_card_overlay = QCheckBox("Overlay:")
        self.chk_card_overlay.setChecked(True)
        self.chk_card_overlay.setStyleSheet("font-size: 11px; font-weight: 600; color: #94A3B8; min-width: 80px;")
        self.chk_card_overlay.toggled.connect(self.on_card_overlay_toggled)
        self.overlay_card_dropdown = QComboBox()
        self.overlay_card_dropdown.currentIndexChanged.connect(self.on_card_overlay_changed)
        ov_row.addWidget(self.chk_card_overlay)
        ov_row.addWidget(self.overlay_card_dropdown, stretch=1)
        self.overlay_card_container.setVisible(False)
        style_layout.addWidget(self.overlay_card_container)

        # Row 4: Footer Text
        text_row = QHBoxLayout()
        text_lbl = QLabel("Footer Text:")
        text_lbl.setStyleSheet("font-size: 11px; font-weight: 600; color: #94A3B8; min-width: 80px;")
        self.footer_input = QLineEdit()
        self.footer_input.setPlaceholderText("Optional event title or date")
        self.footer_input.textChanged.connect(self.schedule_render)
        text_row.addWidget(text_lbl)
        text_row.addWidget(self.footer_input, stretch=1)
        style_layout.addLayout(text_row)

        middle_layout.addWidget(style_box)

        # Main Action Button: SAVE STRIP
        self.btn_save_strip = QPushButton("💾 SAVE STRIP")
        self.btn_save_strip.setStyleSheet("""
            QPushButton {
                background-color: #059669;
                color: white;
                font-size: 13px;
                font-weight: 700;
                padding: 12px 18px;
                border-radius: 6px;
                border: 1px solid #10B981;
            }
            QPushButton:hover { background-color: #047857; }
            QPushButton:disabled { background-color: #1E293B; color: #64748B; border-color: #334155; }
        """)
        self.btn_save_strip.setEnabled(False)
        self.btn_save_strip.clicked.connect(self.save_current_strip)
        middle_layout.addWidget(self.btn_save_strip)
        middle_layout.addStretch()

        middle_scroll.setWidget(middle_widget)
        self.splitter.addWidget(middle_scroll)

        # =============================================================
        # PANEL 3 (RIGHT): Live Real-Time Preview Canvas
        # =============================================================
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(6)

        self.preview_canvas = ZoomablePreview(placeholder_text="Pick photos from library or drop files to see live 817×1744 strip preview")
        right_layout.addWidget(self.preview_canvas)

        self.splitter.addWidget(right_widget)
        
        # Initial splitter proportioning: [ Library 280px | Builder 360px | Preview 720px ]
        self.splitter.setSizes([290, 370, 720])

        main_layout.addWidget(self.splitter)

    # -------------------------------------------------------------
    # GALLERY SELECTION & AUTO-FILL
    # -------------------------------------------------------------
    def on_gallery_photo_clicked(self, file_path: str):
        """When user clicks a photo in the left library, assign to first empty slot or Slot 1."""
        empty_idx = next((i for i, p in enumerate(self.photo_paths) if p is None), 0)
        self.assign_photo_to_slot(file_path, empty_idx)

    def assign_photo_to_slot(self, file_path: str, slot_index: int):
        if 0 <= slot_index < 3:
            self.slot_cards[slot_index].set_image(file_path)

    def auto_fill_3_recent(self):
        """Fills slots 1, 2, 3 with the 3 newest photos in the active directory."""
        photos = self.photo_gallery.get_photo_files()
        if not photos:
            return
        for i in range(3):
            if i < len(photos):
                self.slot_cards[i].set_image(photos[i])
            else:
                self.slot_cards[i].set_image(photos[i % len(photos)])

    # -------------------------------------------------------------
    # EVENT HANDLERS & RENDERING
    # -------------------------------------------------------------
    def on_photo_changed(self, slot_index: int, file_path: str):
        self.photo_paths[slot_index] = file_path
        self.photo_rotations[slot_index] = 0
        self._update_button_states()
        self.schedule_render()

    def on_slot_cleared(self, slot_index: int):
        self.photo_paths[slot_index] = None
        self.photo_rotations[slot_index] = 0
        self._update_button_states()
        self.schedule_render()

    def clear_all_slots(self):
        for card in self.slot_cards:
            card.clear_slot()
        self.photo_paths = [None, None, None]
        self.photo_rotations = [0, 0, 0]
        self._update_button_states()
        self.preview_canvas.clear()

    def swap_slots(self, from_idx: int, to_idx: int):
        if 0 <= from_idx < 3 and 0 <= to_idx < 3:
            path_a = self.photo_paths[from_idx]
            path_b = self.photo_paths[to_idx]
            rot_a = self.photo_rotations[from_idx]
            rot_b = self.photo_rotations[to_idx]

            self.photo_paths[from_idx] = path_b
            self.photo_paths[to_idx] = path_a
            self.photo_rotations[from_idx] = rot_b
            self.photo_rotations[to_idx] = rot_a

            if path_b:
                self.slot_cards[from_idx].set_image(path_b)
            else:
                self.slot_cards[from_idx].clear_slot()

            if path_a:
                self.slot_cards[to_idx].set_image(path_a)
            else:
                self.slot_cards[to_idx].clear_slot()

            self._update_button_states()
            self.schedule_render()

    def rotate_slot(self, slot_index: int):
        if self.photo_paths[slot_index]:
            self.photo_rotations[slot_index] = (self.photo_rotations[slot_index] + 90) % 360
            self.schedule_render()

    def _populate_template_dropdown(self, layout_mode: str):
        self.template_dropdown.blockSignals(True)
        self.template_dropdown.clear()
        if layout_mode == LAYOUT_5R:
            self.template_dropdown.addItem("Default (assets/template_5r.png)", DEFAULT_5R_TEMPLATE_PATH)
        elif layout_mode == LAYOUT_4R:
            self.template_dropdown.addItem("Default (assets/template_4r.png)", DEFAULT_4R_TEMPLATE_PATH)
        else:
            self.template_dropdown.addItem("Default (assets/template.png)", DEFAULT_TEMPLATE_PATH)
        self.template_dropdown.addItem("Minimalist White (No Frame)", "")

        custom_path = self._custom_templates.get(layout_mode)
        if custom_path and os.path.exists(custom_path):
            self.template_dropdown.addItem(f"Custom ({os.path.basename(custom_path)})", custom_path)
            self.template_dropdown.setCurrentIndex(2)
        else:
            self.template_dropdown.addItem("Browse Custom Template...", "browse")
            self.template_dropdown.setCurrentIndex(0)
        self.custom_template_path = self.template_dropdown.currentData()
        self.template_dropdown.blockSignals(False)

    def _populate_overlay_dropdown(self, layout_mode: str):
        self.overlay_card_dropdown.blockSignals(True)
        self.overlay_card_dropdown.clear()
        if layout_mode == LAYOUT_5R:
            self.overlay_card_dropdown.addItem("Default (assets/overlay_5r.png)", DEFAULT_5R_OVERLAY_PATH)
        elif layout_mode == LAYOUT_4R:
            self.overlay_card_dropdown.addItem("Default (assets/overlay_4r.png)", DEFAULT_4R_OVERLAY_PATH)

        custom_path = self._custom_overlays.get(layout_mode)
        if custom_path and os.path.exists(custom_path):
            self.overlay_card_dropdown.addItem(f"Custom ({os.path.basename(custom_path)})", custom_path)
            self.overlay_card_dropdown.setCurrentIndex(1)
        else:
            self.overlay_card_dropdown.addItem("Browse Custom Overlay...", "browse")
            self.overlay_card_dropdown.setCurrentIndex(0)
        self.custom_card_overlay_path = self.overlay_card_dropdown.currentData()
        self.overlay_card_dropdown.blockSignals(False)

    def on_layout_changed(self, layout_mode: str):
        self.active_layout = layout_mode
        is_card = layout_mode in (LAYOUT_5R, LAYOUT_4R)
        card_tag = "5R" if layout_mode == LAYOUT_5R else "4R"

        slot_titles = (
            ["SLOT 1 • TOP LARGE", "SLOT 2 • BOTTOM-LEFT", "SLOT 3 • BOTTOM-RIGHT"]
            if is_card else
            ["SLOT 1 • TOP", "SLOT 2 • MIDDLE", "SLOT 3 • BOTTOM"]
        )
        for card, title in zip(self.slot_cards, slot_titles):
            card.set_slot_title(title)

        self._populate_template_dropdown(layout_mode)

        self.footer_input.setEnabled(not is_card)
        self.footer_input.setPlaceholderText(f"Disabled on {card_tag} (uses template artwork)" if is_card else "Optional event title or date")
        self.overlay_card_container.setVisible(is_card)
        if is_card:
            self.chk_card_overlay.setText(f"{card_tag} Overlay:")
            self._populate_overlay_dropdown(layout_mode)
        self._sync_card_overlay_ui()
        self.btn_save_strip.setText(f"💾 SAVE {card_tag} PHOTO" if is_card else "💾 SAVE STRIP")
        self.schedule_render()

    def _sync_card_overlay_ui(self):
        is_card = self.active_layout in (LAYOUT_5R, LAYOUT_4R)
        is_minimalist = (self.custom_template_path == "")
        self.chk_card_overlay.setEnabled(is_card and not is_minimalist)
        self.overlay_card_dropdown.setEnabled(is_card and (not is_minimalist) and self.chk_card_overlay.isChecked())

    def _get_active_card_overlay(self) -> str:
        if self.active_layout not in (LAYOUT_5R, LAYOUT_4R):
            return None
        if self.custom_template_path == "" or not self.chk_card_overlay.isChecked():
            return None
        return self.custom_card_overlay_path

    def on_card_overlay_toggled(self, _checked: bool):
        self._sync_card_overlay_ui()
        self.schedule_render()

    def on_card_overlay_changed(self, index: int):
        selected_data = self.overlay_card_dropdown.currentData()
        if selected_data == "browse":
            file_path, _ = QFileDialog.getOpenFileName(
                self, "Select Foreground Design PNG", "", "PNG Images (*.png);;Images (*.png *.jpg *.jpeg)"
            )
            if file_path:
                self.custom_card_overlay_path = file_path
                self._custom_overlays[self.active_layout] = file_path
                self.overlay_card_dropdown.blockSignals(True)
                self.overlay_card_dropdown.setItemText(index, f"Custom ({os.path.basename(file_path)})")
                self.overlay_card_dropdown.setItemData(index, file_path)
                self.overlay_card_dropdown.blockSignals(False)
            else:
                self.overlay_card_dropdown.blockSignals(True)
                self.overlay_card_dropdown.setCurrentIndex(0)
                self.overlay_card_dropdown.blockSignals(False)
                self.custom_card_overlay_path = self.overlay_card_dropdown.currentData()
        else:
            self.custom_card_overlay_path = selected_data
        self.schedule_render()

    def on_template_changed(self, index: int):
        selected_data = self.template_dropdown.currentData()
        if selected_data == "browse":
            file_path, _ = QFileDialog.getOpenFileName(
                self, "Select Layout Background / Overlay Template", "", "Images (*.png *.jpg *.jpeg)"
            )
            if file_path:
                self.custom_template_path = file_path
                self._custom_templates[self.active_layout] = file_path
                self.template_dropdown.setItemText(index, f"Custom ({os.path.basename(file_path)})")
                self.template_dropdown.setItemData(index, file_path)
            else:
                self.template_dropdown.setCurrentIndex(0)
                self.custom_template_path = self.template_dropdown.currentData()
        else:
            self.custom_template_path = selected_data
        self._sync_card_overlay_ui()
        self.schedule_render()

    def _update_button_states(self):
        has_any_photo = any(p is not None for p in self.photo_paths)
        self.btn_save_strip.setEnabled(has_any_photo)

    def schedule_render(self):
        self.render_timer.start()

    def _get_processed_sources(self):
        sources = []
        for idx, path in enumerate(self.photo_paths):
            if path and os.path.exists(path):
                img = open_image_safely(path)
                rot = self.photo_rotations[idx]
                if rot != 0:
                    img = img.rotate(-rot, expand=True)
                sources.append(img)
            else:
                sources.append(None)
        return sources

    def update_live_preview(self):
        sources = self._get_processed_sources()
        if not any(s is not None for s in sources):
            self.preview_canvas.clear()
            return

        template = self.custom_template_path
        filter_name = self.filter_dropdown.currentText()
        fit_mode = self.fit_dropdown.currentText()
        footer_text = self.footer_input.text()

        try:
            if self.active_layout == LAYOUT_5R:
                rendered = build_5r_layout(
                    photo_sources=sources,
                    template_path=template,
                    filter_name=filter_name,
                    fit_mode=fit_mode,
                    overlay_path=self._get_active_card_overlay(),
                )
                self.preview_canvas.set_pil_image(rendered, f"Live Render: {FIVE_R_WIDTH}×{FIVE_R_HEIGHT} px (5R @ 300 DPI)")
            elif self.active_layout == LAYOUT_4R:
                rendered = build_4r_layout(
                    photo_sources=sources,
                    template_path=template,
                    filter_name=filter_name,
                    fit_mode=fit_mode,
                    overlay_path=self._get_active_card_overlay(),
                )
                self.preview_canvas.set_pil_image(rendered, f"Live Render: {FOUR_R_WIDTH}×{FOUR_R_HEIGHT} px (4R @ 300 DPI)")
            else:
                rendered_strip = build_photo_strip(
                    photo_sources=sources,
                    template_path=template,
                    filter_name=filter_name,
                    fit_mode=fit_mode,
                    footer_text=footer_text
                )
                self.preview_canvas.set_pil_image(rendered_strip, f"Live Render: {STRIP_WIDTH}×{STRIP_HEIGHT} px")
        except Exception as e:
            print(f"[StripStudioView] Live render error: {e}")

    def save_current_strip(self) -> str:
        sources = self._get_processed_sources()
        if not any(s is not None for s in sources):
            return None

        valid_sources = [s for s in sources if s is not None]
        while len(valid_sources) < 3:
            valid_sources.append(valid_sources[-1])

        template = self.custom_template_path
        filter_name = self.filter_dropdown.currentText()
        fit_mode = self.fit_dropdown.currentText()
        footer_text = self.footer_input.text()
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        try:
            if self.active_layout == LAYOUT_5R:
                os.makedirs(SAVED_5R_DIR, exist_ok=True)
                filename = get_next_incrementing_filename(SAVED_5R_DIR, "5r")
                build_5r_layout(
                    photo_sources=valid_sources,
                    template_path=template,
                    filter_name=filter_name,
                    fit_mode=fit_mode,
                    output_filename=filename,
                    output_dir=SAVED_5R_DIR,
                    overlay_path=self._get_active_card_overlay(),
                )
                saved_path = os.path.join(SAVED_5R_DIR, filename)
                self.fiveRCreated.emit(saved_path)
                return saved_path
            elif self.active_layout == LAYOUT_4R:
                os.makedirs(SAVED_4R_DIR, exist_ok=True)
                filename = get_next_incrementing_filename(SAVED_4R_DIR, "4r")
                build_4r_layout(
                    photo_sources=valid_sources,
                    template_path=template,
                    filter_name=filter_name,
                    fit_mode=fit_mode,
                    output_filename=filename,
                    output_dir=SAVED_4R_DIR,
                    overlay_path=self._get_active_card_overlay(),
                )
                saved_path = os.path.join(SAVED_4R_DIR, filename)
                self.fourRCreated.emit(saved_path)
                return saved_path
            else:
                os.makedirs(SAVED_STRIPS_DIR, exist_ok=True)
                count = len(os.listdir(SAVED_STRIPS_DIR)) + 1
                filename = f"strip_studio_{timestamp}_{count}.png"
                build_photo_strip(
                    photo_sources=valid_sources,
                    template_path=template,
                    filter_name=filter_name,
                    fit_mode=fit_mode,
                    footer_text=footer_text,
                    output_filename=filename,
                    output_dir=SAVED_STRIPS_DIR
                )
                saved_path = os.path.join(SAVED_STRIPS_DIR, filename)
                self.stripCreated.emit(saved_path)
                return saved_path
        except Exception as e:
            QMessageBox.warning(self, "Save Error", f"Failed to save output: {e}")
            return None

    # -------------------------------------------------------------
    # MULTI-FILE DRAG & DROP
    # -------------------------------------------------------------
    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            urls = event.mimeData().urls()
            valid = [u.toLocalFile() for u in urls if u.toLocalFile().lower().endswith(('.jpg', '.png', '.jpeg', '.webp', '.bmp'))]
            if valid:
                event.acceptProposedAction()
                return
        event.ignore()

    def dropEvent(self, event: QDropEvent):
        if event.mimeData().hasUrls():
            urls = event.mimeData().urls()
            valid = [u.toLocalFile() for u in urls if u.toLocalFile().lower().endswith(('.jpg', '.png', '.jpeg', '.webp', '.bmp'))]
            if valid:
                event.acceptProposedAction()
                for idx, path in enumerate(valid[:3]):
                    self.slot_cards[idx].set_image(path)
