import os
from PyQt6.QtWidgets import (
    QFrame, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QSizePolicy, QWidget
)
from PyQt6.QtGui import QPixmap, QDragEnterEvent, QDropEvent
from PyQt6.QtCore import Qt, pyqtSignal

class PhotoSlotCard(QFrame):
    """
    An elegant, space-efficient drag-and-drop card representing one photo slot.
    Features a proportional 3:2 thumbnail drop area on the left and organized
    controls on the right (Swap, Rotate, Clear).
    """
    photoChanged = pyqtSignal(int, str)       # (slot_index, file_path)
    swapRequested = pyqtSignal(int, int)      # (from_index, to_index)
    cleared = pyqtSignal(int)                 # (slot_index)
    rotateRequested = pyqtSignal(int)         # (slot_index)

    def __init__(self, slot_index: int, slot_title: str, parent=None):
        super().__init__(parent)
        self.slot_index = slot_index
        self.slot_title = slot_title
        self.current_path = None
        self.setAcceptDrops(True)

        self.setStyleSheet("""
            PhotoSlotCard {
                background-color: #131D31;
                border: 1px solid #1E2E4A;
                border-radius: 8px;
            }
            PhotoSlotCard:hover {
                border-color: #2D3D58;
            }
        """)

        self.setup_ui()

    def setup_ui(self):
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(8, 8, 8, 8)
        main_layout.setSpacing(10)

        # ---------------------------------------------------------
        # LEFT: Proportional 3:2 Thumbnail / Drop Zone (120x80 px)
        # ---------------------------------------------------------
        self.drop_target = QLabel()
        self.drop_target.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.drop_target.setFixedSize(120, 80)
        self.drop_target.setStyleSheet("""
            QLabel {
                background-color: #0B1120;
                border: 2px dashed #28354D;
                border-radius: 6px;
                color: #64748B;
                font-size: 10px;
                font-weight: 500;
                text-align: center;
            }
        """)
        self.drop_target.setText("Drop Photo\nHere")
        main_layout.addWidget(self.drop_target)

        # ---------------------------------------------------------
        # RIGHT: Slot Info & Action Buttons
        # ---------------------------------------------------------
        right_container = QVBoxLayout()
        right_container.setSpacing(6)

        # Top row: Slot Badge & Swap/Rotate/Clear buttons
        top_row = QHBoxLayout()
        top_row.setSpacing(4)

        self.badge_label = QLabel(self.slot_title)
        self.badge_label.setStyleSheet("""
            QLabel {
                font-size: 11px;
                font-weight: 700;
                color: #38BDF8;
                background-color: #0F172A;
                padding: 2px 6px;
                border-radius: 4px;
                border: 1px solid #1E293B;
            }
        """)
        top_row.addWidget(self.badge_label)
        top_row.addStretch()

        # Swap Buttons
        if self.slot_index > 0:
            self.btn_up = QPushButton("▲")
            self.btn_up.setToolTip("Swap with slot above")
            self.btn_up.setFixedSize(24, 22)
            self.btn_up.setStyleSheet("font-size: 10px; padding: 0;")
            self.btn_up.clicked.connect(lambda: self.swapRequested.emit(self.slot_index, self.slot_index - 1))
            top_row.addWidget(self.btn_up)

        if self.slot_index < 2:
            self.btn_down = QPushButton("▼")
            self.btn_down.setToolTip("Swap with slot below")
            self.btn_down.setFixedSize(24, 22)
            self.btn_down.setStyleSheet("font-size: 10px; padding: 0;")
            self.btn_down.clicked.connect(lambda: self.swapRequested.emit(self.slot_index, self.slot_index + 1))
            top_row.addWidget(self.btn_down)

        self.btn_rotate = QPushButton("⟳")
        self.btn_rotate.setToolTip("Rotate 90°")
        self.btn_rotate.setFixedSize(24, 22)
        self.btn_rotate.setStyleSheet("font-size: 11px; padding: 0;")
        self.btn_rotate.clicked.connect(lambda: self.rotateRequested.emit(self.slot_index))
        top_row.addWidget(self.btn_rotate)

        self.btn_clear = QPushButton("✕")
        self.btn_clear.setToolTip("Clear photo")
        self.btn_clear.setFixedSize(24, 22)
        self.btn_clear.setStyleSheet("color: #EF4444; font-weight: bold; font-size: 11px; padding: 0;")
        self.btn_clear.clicked.connect(self.clear_slot)
        top_row.addWidget(self.btn_clear)

        right_container.addLayout(top_row)

        # Middle: Filename status label
        self.path_label = QLabel("No photo selected")
        self.path_label.setStyleSheet("color: #64748B; font-size: 11px;")
        right_container.addWidget(self.path_label)
        right_container.addStretch()

        main_layout.addLayout(right_container, stretch=1)

    def set_slot_title(self, title: str):
        self.slot_title = title
        self.badge_label.setText(title)

    def set_image(self, file_path: str):
        if not file_path or not os.path.exists(file_path):
            self.clear_slot()
            return

        self.current_path = file_path
        pixmap = QPixmap(file_path)
        if not pixmap.isNull():
            scaled = pixmap.scaled(
                120, 80,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )
            self.drop_target.setPixmap(scaled)
            self.drop_target.setStyleSheet("""
                QLabel {
                    background-color: #060913;
                    border: 1px solid #38BDF8;
                    border-radius: 6px;
                }
            """)
            filename = os.path.basename(file_path)
            self.path_label.setText(filename if len(filename) < 22 else filename[:19] + "...")
            self.path_label.setStyleSheet("color: #34D399; font-size: 11px; font-weight: 600;")
            self.path_label.setToolTip(file_path)
            self.photoChanged.emit(self.slot_index, file_path)

    def clear_slot(self):
        self.current_path = None
        self.drop_target.clear()
        self.drop_target.setText("Drop Photo\nHere")
        self.drop_target.setStyleSheet("""
            QLabel {
                background-color: #0B1120;
                border: 2px dashed #28354D;
                border-radius: 6px;
                color: #64748B;
                font-size: 10px;
                font-weight: 500;
            }
        """)
        self.path_label.setText("No photo selected")
        self.path_label.setStyleSheet("color: #64748B; font-size: 11px;")
        self.path_label.setToolTip("")
        self.cleared.emit(self.slot_index)

    # -------------------------------------------------------------
    # DRAG & DROP HANDLING
    # -------------------------------------------------------------
    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            urls = event.mimeData().urls()
            if urls and any(urls[0].toLocalFile().lower().endswith(('.png', '.jpg', '.jpeg', '.bmp', '.webp')) for _ in [0]):
                event.acceptProposedAction()
                self.drop_target.setStyleSheet("""
                    QLabel {
                        background-color: #0E1E38;
                        border: 2px dashed #38BDF8;
                        border-radius: 6px;
                        color: #38BDF8;
                        font-weight: bold;
                    }
                """)
                return
        event.ignore()

    def dragLeaveEvent(self, event):
        if not self.current_path:
            self.drop_target.setStyleSheet("""
                QLabel {
                    background-color: #0B1120;
                    border: 2px dashed #28354D;
                    border-radius: 6px;
                    color: #64748B;
                    font-size: 10px;
                }
            """)
        else:
            self.drop_target.setStyleSheet("""
                QLabel {
                    background-color: #060913;
                    border: 1px solid #38BDF8;
                    border-radius: 6px;
                }
            """)
        super().dragLeaveEvent(event)

    def dropEvent(self, event: QDropEvent):
        if event.mimeData().hasUrls():
            urls = event.mimeData().urls()
            if urls:
                file_path = urls[0].toLocalFile()
                if file_path.lower().endswith(('.png', '.jpg', '.jpeg', '.bmp', '.webp')):
                    event.acceptProposedAction()
                    self.set_image(file_path)
                    return
        event.ignore()
