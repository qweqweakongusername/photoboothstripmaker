import os
from datetime import datetime
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QScrollArea,
    QFrame, QFileDialog, QSizePolicy
)
from PyQt6.QtGui import QPixmap, QDrag, QMouseEvent
from PyQt6.QtCore import Qt, pyqtSignal, QMimeData, QUrl
from config.settings import TEMP_DIR, APP_DIR
from core.async_thumbnail_loader import AsyncThumbnailManager

class PhotoSourceCard(QFrame):
    """
    A thumbnail item representing a source photo from the selected directory.
    Loads its thumbnail asynchronously in the background so the GUI never freezes.
    """
    photoSelected = pyqtSignal(str)          # Clicked / selected
    assignToSlot = pyqtSignal(str, int)      # (file_path, slot_index)

    def __init__(self, file_path: str, parent=None):
        super().__init__(parent)
        self.file_path = file_path
        self.drag_start_pos = None

        self.setStyleSheet("""
            PhotoSourceCard {
                background-color: #131D31;
                border: 1px solid #1E2E4A;
                border-radius: 6px;
                padding: 4px;
            }
            PhotoSourceCard:hover {
                border-color: #38BDF8;
                background-color: #16243E;
            }
        """)

        self.setup_ui()

    def setup_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(8)

        # Thumbnail (60x42 px 3:2 ratio)
        self.thumb_label = QLabel()
        self.thumb_label.setFixedSize(60, 42)
        self.thumb_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.thumb_label.setStyleSheet("""
            QLabel {
                background-color: #0B1120;
                border-radius: 4px;
                border: 1px solid #1E293B;
                color: #475569;
                font-size: 9px;
            }
        """)
        self.thumb_label.setText("...")

        layout.addWidget(self.thumb_label)

        # Info Column
        info_layout = QVBoxLayout()
        info_layout.setSpacing(2)

        filename = os.path.basename(self.file_path)
        name_short = filename if len(filename) < 18 else filename[:15] + "..."
        self.name_label = QLabel(name_short)
        self.name_label.setStyleSheet("font-size: 11px; font-weight: 700; color: #F1F5F9;")
        self.name_label.setToolTip(self.file_path)
        info_layout.addWidget(self.name_label)

        try:
            mtime = os.path.getmtime(self.file_path)
            date_str = datetime.fromtimestamp(mtime).strftime("%b %d, %H:%M:%S")
        except Exception:
            date_str = "Photo"

        date_label = QLabel(date_str)
        date_label.setStyleSheet("font-size: 10px; color: #64748B;")
        info_layout.addWidget(date_label)

        info_layout.addStretch()

        # Slot Quick Assign Buttons (S1, S2, S3)
        btn_row = QHBoxLayout()
        btn_row.setSpacing(2)

        for slot_num in range(1, 4):
            btn = QPushButton(f"S{slot_num}")
            btn.setToolTip(f"Assign to Slot {slot_num}")
            btn.setFixedSize(24, 20)
            btn.setStyleSheet("font-size: 9px; padding: 0; background-color: #1E293B; color: #38BDF8; font-weight: bold;")
            slot_idx = slot_num - 1
            btn.clicked.connect(lambda checked, idx=slot_idx: self.assignToSlot.emit(self.file_path, idx))
            btn_row.addWidget(btn)

        info_layout.addLayout(btn_row)
        layout.addLayout(info_layout, stretch=1)

    def set_thumbnail(self, pixmap: QPixmap):
        """Called when background worker finishes decoding the thumbnail."""
        if not pixmap.isNull():
            scaled = pixmap.scaled(60, 42, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            self.thumb_label.setText("")
            self.thumb_label.setPixmap(scaled)

    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_start_pos = event.pos()
            self.photoSelected.emit(self.file_path)
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent):
        if event.buttons() & Qt.MouseButton.LeftButton and self.drag_start_pos:
            distance = (event.pos() - self.drag_start_pos).manhattanLength()
            if distance > 8:
                drag = QDrag(self)
                mime = QMimeData()
                mime.setUrls([QUrl.fromLocalFile(self.file_path)])
                drag.setMimeData(mime)
                if self.thumb_label.pixmap():
                    drag.setPixmap(self.thumb_label.pixmap())
                drag.exec(Qt.DropAction.CopyAction)
        super().mouseMoveEvent(event)


class PhotoSourceGallery(QWidget):
    """
    A visual folder photo browser displaying all photos in the directory
    with asynchronous background decoding so the computer never slows down.
    """
    photoSelected = pyqtSignal(str)          # Emits file path when clicked
    assignToSlotRequested = pyqtSignal(str, int) # (file_path, slot_index)
    autoFill3Requested = pyqtSignal()

    def __init__(self, default_dir: str = None, parent=None):
        super().__init__(parent)
        self.current_directory = default_dir or TEMP_DIR
        if not os.path.exists(self.current_directory):
            os.makedirs(self.current_directory, exist_ok=True)

        self.cards_by_path = {}
        
        # Connect to background thumbnail loader manager
        self.thumb_mgr = AsyncThumbnailManager.instance()
        self.thumb_mgr.thumbnailReady.connect(self._on_thumbnail_loaded)

        self.setup_ui()
        self.refresh_photos()

    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(6)

        # Header Bar: Title + Change Folder + Refresh
        header_layout = QHBoxLayout()
        header_layout.setSpacing(4)

        title = QLabel("Photo Library")
        title.setStyleSheet("font-size: 13px; font-weight: 700; color: #F1F5F9;")
        header_layout.addWidget(title)

        header_layout.addStretch()

        self.btn_change_dir = QPushButton("📁 Change")
        self.btn_change_dir.setToolTip("Change source photo directory")
        self.btn_change_dir.setStyleSheet("font-size: 10px; padding: 4px 8px; background-color: #1E293B; color: #38BDF8;")
        self.btn_change_dir.clicked.connect(self.browse_directory)
        header_layout.addWidget(self.btn_change_dir)

        self.btn_refresh = QPushButton("🔄")
        self.btn_refresh.setToolTip("Refresh photos from directory")
        self.btn_refresh.setFixedSize(26, 24)
        self.btn_refresh.clicked.connect(self.refresh_photos)
        header_layout.addWidget(self.btn_refresh)

        main_layout.addLayout(header_layout)

        # Current Directory & Count Label
        self.dir_label = QLabel()
        self.dir_label.setStyleSheet("color: #64748B; font-size: 10px; font-style: italic;")
        self._update_dir_label()
        main_layout.addWidget(self.dir_label)

        # Quick Action: Auto-Fill 3 Recent
        self.btn_auto_fill = QPushButton("🚀 Auto-Fill 3 (Latest)")
        self.btn_auto_fill.setToolTip("Fill Slots 1, 2, 3 with the 3 latest photos from this folder")
        self.btn_auto_fill.setStyleSheet("font-size: 11px; font-weight: bold; background-color: #312E81; color: #C7D2FE; padding: 6px;")
        self.btn_auto_fill.clicked.connect(self.autoFill3Requested.emit)
        main_layout.addWidget(self.btn_auto_fill)

        # Scrollable Photo Cards Area
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll_area.setStyleSheet("""
            QScrollArea {
                background-color: #0B0F19;
                border: 1px solid #1E293B;
                border-radius: 6px;
            }
        """)

        self.container_widget = QWidget()
        self.cards_layout = QVBoxLayout(self.container_widget)
        self.cards_layout.setContentsMargins(4, 4, 4, 4)
        self.cards_layout.setSpacing(4)
        self.cards_layout.addStretch()

        self.scroll_area.setWidget(self.container_widget)
        main_layout.addWidget(self.scroll_area)

    def _update_dir_label(self, count: int = 0):
        folder_name = os.path.basename(os.path.abspath(self.current_directory)) or self.current_directory
        count_text = f" ({count} photos)" if count > 0 else ""
        self.dir_label.setText(f"Folder: {folder_name}{count_text}")
        self.dir_label.setToolTip(self.current_directory)

    def browse_directory(self):
        folder = QFileDialog.getExistingDirectory(
            self, "Select Folder Containing Photos", self.current_directory
        )
        if folder and os.path.exists(folder):
            self.current_directory = folder
            self._update_dir_label()
            self.refresh_photos()

    def get_photo_files(self):
        if not os.path.exists(self.current_directory):
            return []
        supported_exts = ('.png', '.jpg', '.jpeg', '.bmp', '.webp', '.PNG', '.JPG', '.JPEG')
        files = [
            os.path.join(self.current_directory, f)
            for f in os.listdir(self.current_directory)
            if f.endswith(supported_exts)
        ]
        files.sort(key=lambda p: os.path.getmtime(p), reverse=True)
        return files

    def refresh_photos(self):
        # Clear existing cards
        self.cards_by_path.clear()
        while self.cards_layout.count() > 1:
            item = self.cards_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        photos = self.get_photo_files()
        self._update_dir_label(len(photos))

        if not photos:
            empty_lbl = QLabel("No photos found.\nClick Change to select a folder!")
            empty_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty_lbl.setStyleSheet("color: #64748B; font-size: 11px; padding: 20px;")
            self.cards_layout.insertWidget(0, empty_lbl)
            return

        # 1. Instantly create all cards on GUI thread (takes < 5 milliseconds)
        for path in photos:
            card = PhotoSourceCard(path)
            card.photoSelected.connect(self.photoSelected.emit)
            card.assignToSlot.connect(self.assignToSlotRequested.emit)
            self.cards_layout.insertWidget(self.cards_layout.count() - 1, card)
            self.cards_by_path[os.path.abspath(path)] = card

            # 2. Dispatch non-blocking thumbnail request to background thread pool
            self.thumb_mgr.request_thumbnail(path, target_size=(120, 84))

    def _on_thumbnail_loaded(self, file_path: str, pixmap: QPixmap):
        """Updates the specific card when its background worker completes."""
        abs_path = os.path.abspath(file_path)
        card = self.cards_by_path.get(abs_path)
        if card:
            card.set_thumbnail(pixmap)
