import os
from datetime import datetime
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QScrollArea,
    QFrame, QMenu, QMessageBox, QSizePolicy
)
from PyQt6.QtGui import QPixmap, QIcon, QAction
from PyQt6.QtCore import Qt, pyqtSignal
from config.settings import SAVED_STRIPS_DIR

class StripItemCard(QFrame):
    """A thumbnail item representing a saved photo strip."""
    selected = pyqtSignal(str)
    assignToSlot = pyqtSignal(str, int)
    duplicateAll = pyqtSignal(str)
    deleted = pyqtSignal(str)

    def __init__(self, file_path: str, is_active: bool = False, parent=None):
        super().__init__(parent)
        self.file_path = file_path
        self.is_active = is_active

        self.setStyleSheet("""
            StripItemCard {
                background-color: #131D31;
                border: 1px solid #1E2E4A;
                border-radius: 8px;
                padding: 6px;
            }
            StripItemCard:hover {
                border-color: #38BDF8;
                background-color: #16243E;
            }
        """)

        self.setup_ui()

    def setup_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(8)

        # Thumbnail
        self.thumb_label = QLabel()
        self.thumb_label.setFixedSize(42, 90)
        self.thumb_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.thumb_label.setStyleSheet("background-color: #0B1120; border-radius: 4px; border: 1px solid #1E293B;")

        pixmap = QPixmap(self.file_path)
        if not pixmap.isNull():
            scaled = pixmap.scaled(42, 90, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            self.thumb_label.setPixmap(scaled)

        layout.addWidget(self.thumb_label)

        # Info Column
        info_layout = QVBoxLayout()
        info_layout.setSpacing(2)

        filename = os.path.basename(self.file_path)
        self.name_label = QLabel(filename)
        self.name_label.setStyleSheet("font-size: 11px; font-weight: 700; color: #F1F5F9;")
        self.name_label.setToolTip(self.file_path)
        info_layout.addWidget(self.name_label)

        try:
            mtime = os.path.getmtime(self.file_path)
            date_str = datetime.fromtimestamp(mtime).strftime("%b %d, %H:%M:%S")
        except Exception:
            date_str = "Saved Strip"

        date_label = QLabel(date_str)
        date_label.setStyleSheet("font-size: 10px; color: #64748B;")
        info_layout.addWidget(date_label)

        info_layout.addStretch()

        # Action Buttons Row
        actions_row = QHBoxLayout()
        actions_row.setSpacing(4)

        self.btn_slot_menu = QPushButton("Slot ▼")
        self.btn_slot_menu.setStyleSheet("font-size: 10px; padding: 2px 6px; background-color: #1E293B; color: #38BDF8;")
        self.btn_slot_menu.clicked.connect(self._show_slot_menu)
        actions_row.addWidget(self.btn_slot_menu)

        self.btn_dup = QPushButton("6x")
        self.btn_dup.setToolTip("Duplicate across all 6 A4 slots")
        self.btn_dup.setStyleSheet("font-size: 10px; padding: 2px 6px; background-color: #059669; color: white;")
        self.btn_dup.clicked.connect(lambda: self.duplicateAll.emit(self.file_path))
        actions_row.addWidget(self.btn_dup)

        self.btn_del = QPushButton("✕")
        self.btn_del.setToolTip("Delete this strip")
        self.btn_del.setStyleSheet("font-size: 10px; padding: 2px 6px; color: #EF4444; background-color: #1E293B;")
        self.btn_del.clicked.connect(self._confirm_delete)
        actions_row.addWidget(self.btn_del)

        info_layout.addLayout(actions_row)
        layout.addLayout(info_layout, stretch=1)

    def mousePressEvent(self, event):
        super().mousePressEvent(event)
        self.selected.emit(self.file_path)

    def _show_slot_menu(self):
        menu = QMenu(self)
        menu.setStyleSheet("""
            QMenu {
                background-color: #0F172A;
                color: #F8FAFC;
                border: 1px solid #334155;
                padding: 4px;
            }
            QMenu::item:selected {
                background-color: #4F46E5;
            }
        """)
        for slot_num in range(1, 7):
            action = menu.addAction(f"Assign to A4 Slot {slot_num}")
            slot_idx = slot_num - 1
            action.triggered.connect(lambda checked, idx=slot_idx: self.assignToSlot.emit(self.file_path, idx))
        menu.exec(self.btn_slot_menu.mapToGlobal(self.btn_slot_menu.rect().bottomLeft()))

    def _confirm_delete(self):
        res = QMessageBox.question(
            self,
            "Delete Photo Strip",
            f"Are you sure you want to delete this saved strip?\n\n{os.path.basename(self.file_path)}",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        if res == QMessageBox.StandardButton.Yes:
            try:
                os.remove(self.file_path)
                self.deleted.emit(self.file_path)
            except Exception as e:
                QMessageBox.warning(self, "Error", f"Could not delete file: {e}")

class StripGallery(QWidget):
    """
    A scrollable visual library of saved strips with one-click batch tiling controls.
    """
    stripSelected = pyqtSignal(str)
    assignToSlotRequested = pyqtSignal(str, int)
    duplicate6xRequested = pyqtSignal(str)
    autoFillRecentRequested = pyqtSignal()
    clearLayoutRequested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.selected_strip_path = None
        self.setup_ui()

    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(8)

        # Header Bar
        header_layout = QHBoxLayout()
        title = QLabel("Saved Strips Gallery")
        title.setStyleSheet("font-size: 13px; font-weight: 700; color: #F1F5F9;")
        header_layout.addWidget(title)

        header_layout.addStretch()

        self.btn_refresh = QPushButton("🔄")
        self.btn_refresh.setToolTip("Refresh strip gallery")
        self.btn_refresh.setFixedSize(28, 24)
        self.btn_refresh.clicked.connect(self.refresh_gallery)
        header_layout.addWidget(self.btn_refresh)

        main_layout.addLayout(header_layout)

        # Quick Batch Actions Toolbar
        batch_layout = QHBoxLayout()
        batch_layout.setSpacing(4)

        self.btn_auto_fill = QPushButton("🚀 Auto-Fill 6")
        self.btn_auto_fill.setToolTip("Fill all 6 A4 slots with the 6 latest saved strips")
        self.btn_auto_fill.setStyleSheet("font-size: 11px; padding: 6px 10px; background-color: #312E81; color: #C7D2FE; font-weight: bold;")
        self.btn_auto_fill.clicked.connect(self.autoFillRecentRequested.emit)
        batch_layout.addWidget(self.btn_auto_fill)

        self.btn_clear_layout = QPushButton("🧹 Clear")
        self.btn_clear_layout.setToolTip("Clear all assigned A4 slots")
        self.btn_clear_layout.setStyleSheet("font-size: 11px; padding: 6px 10px; background-color: #1E293B; color: #EF4444;")
        self.btn_clear_layout.clicked.connect(self.clearLayoutRequested.emit)
        batch_layout.addWidget(self.btn_clear_layout)

        main_layout.addLayout(batch_layout)

        # Scroll Area for Cards
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll_area.setStyleSheet("""
            QScrollArea {
                background-color: #0B0F19;
                border: 1px solid #1E293B;
                border-radius: 8px;
            }
        """)

        self.container_widget = QWidget()
        self.cards_layout = QVBoxLayout(self.container_widget)
        self.cards_layout.setContentsMargins(6, 6, 6, 6)
        self.cards_layout.setSpacing(6)
        self.cards_layout.addStretch()

        self.scroll_area.setWidget(self.container_widget)
        main_layout.addWidget(self.scroll_area)

    def refresh_gallery(self):
        """Reloads all strip files from saved_strips directory."""
        # Clear existing cards
        while self.cards_layout.count() > 1:
            item = self.cards_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        if not os.path.exists(SAVED_STRIPS_DIR):
            os.makedirs(SAVED_STRIPS_DIR, exist_ok=True)

        strips = [
            os.path.join(SAVED_STRIPS_DIR, f)
            for f in os.listdir(SAVED_STRIPS_DIR)
            if f.lower().endswith(('.png', '.jpg', '.jpeg'))
        ]
        # Sort newest first
        strips.sort(key=lambda p: os.path.getmtime(p), reverse=True)

        if not strips:
            empty_lbl = QLabel("No saved strips yet.\nCreate strips in Strip Studio tab!")
            empty_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty_lbl.setStyleSheet("color: #64748B; font-size: 11px; padding: 20px;")
            self.cards_layout.insertWidget(0, empty_lbl)
            return

        for path in strips:
            card = StripItemCard(path)
            card.selected.connect(self._on_card_selected)
            card.assignToSlot.connect(self.assignToSlotRequested.emit)
            card.duplicateAll.connect(self.duplicate6xRequested.emit)
            card.deleted.connect(lambda p: self.refresh_gallery())
            self.cards_layout.insertWidget(self.cards_layout.count() - 1, card)

    def _on_card_selected(self, path: str):
        self.selected_strip_path = path
        self.stripSelected.emit(path)
