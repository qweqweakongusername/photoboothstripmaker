import sys
import os
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QTabWidget, QWidget, QVBoxLayout,
    QHBoxLayout, QLabel, QPushButton, QStatusBar
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QIcon, QKeySequence, QShortcut

from config.settings import SAVED_STRIPS_DIR, SAVED_5R_DIR, SAVED_4R_DIR, A4_HISTORY_DIR, ASSETS_DIR, TEMP_DIR
from ui.styles import DARK_THEME_QSS
from ui.views.live_booth_view import LiveBoothView
from ui.views.strip_studio_view import StripStudioView
from ui.views.print_manager_view import PrintManagerView
from ui.components.toast import ToastNotification

class PhotoBoothStudioApp(QMainWindow):
    """
    Photo Strip Studio & A4 Export Suite
    A professional, high-performance desktop suite for assembling 3-photo vertical
    strips and compiling batch A4 sheets (6 portrait strips with cut guidelines).
    """
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Photo Strip Studio & A4 Export Suite")
        self.setMinimumSize(1180, 720)
        self.resize(1440, 860)

        # Setup runtime folders
        for folder in [SAVED_STRIPS_DIR, SAVED_5R_DIR, SAVED_4R_DIR, A4_HISTORY_DIR, TEMP_DIR, ASSETS_DIR]:
            os.makedirs(folder, exist_ok=True)

        self.setup_ui()
        self.setup_shortcuts()

    def setup_ui(self):
        # Central Widget & Tabs
        self.central_container = QWidget()
        self.setCentralWidget(self.central_container)

        container_layout = QVBoxLayout(self.central_container)
        container_layout.setContentsMargins(10, 10, 10, 6)
        container_layout.setSpacing(6)

        # Tabs Navigation
        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)

        self.tab_live = LiveBoothView()
        self.tab_studio = StripStudioView()
        self.tab_print = PrintManagerView()

        self.tabs.addTab(self.tab_live, "  📸  Photobooth Studio (Sony A6400)  ")
        self.tabs.addTab(self.tab_studio, "  ✨  Strip Studio (Photo Builder)  ")
        self.tabs.addTab(self.tab_print, "  📄  A4 Sheet & Export Studio  ")

        container_layout.addWidget(self.tabs)

        # Status Bar
        self.status_bar = QStatusBar()
        self.status_bar.setStyleSheet("""
            QStatusBar {
                background-color: #0B0F19;
                color: #64748B;
                font-size: 11px;
                border-top: 1px solid #1E293B;
                padding: 2px 8px;
            }
        """)
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Ready • Sony A6400 Booth | Strip: 817×1744 | 5R: 2100×1500 | 4R: 1800×1200 | A4: 2480×3508 px")

        # Floating Toast Notification
        self.toast = ToastNotification(self)

        # Connect inter-tab signals
        self.tab_live.stripCreated.connect(self._on_strip_created)
        self.tab_live.fiveRCreated.connect(self._on_5r_created)
        self.tab_live.fourRCreated.connect(self._on_4r_created)
        self.tab_studio.stripCreated.connect(self._on_strip_created)
        self.tab_studio.fiveRCreated.connect(self._on_5r_created)
        self.tab_studio.fourRCreated.connect(self._on_4r_created)
        self.tab_print.statusMessage.connect(self._show_toast_message)
        self.tabs.currentChanged.connect(self._on_tab_switched)

    def setup_shortcuts(self):
        # F11: Fullscreen Toggle
        self.shortcut_f11 = QShortcut(QKeySequence("F11"), self)
        self.shortcut_f11.activated.connect(self.toggle_fullscreen)

        # Ctrl+R: Refresh All Galleries
        self.shortcut_refresh = QShortcut(QKeySequence("Ctrl+R"), self)
        self.shortcut_refresh.activated.connect(self.refresh_all)

    def toggle_fullscreen(self):
        if self.isFullScreen():
            self.showNormal()
        else:
            self.showFullScreen()

    def refresh_all(self):
        self.tab_studio.photo_gallery.refresh_photos()
        self.tab_print.refresh_gallery()
        self.toast.show_message("Refreshed Photo & Strip Galleries", False, 1500)

    def _on_strip_created(self, file_path: str):
        filename = os.path.basename(file_path)
        self.toast.show_message(f"Strip saved: {filename}", False, 2500)
        self.status_bar.showMessage(f"Saved: {file_path}", 5000)
        self.tab_print.refresh_gallery()

    def _on_5r_created(self, file_path: str):
        filename = os.path.basename(file_path)
        self.toast.show_message(f"5R Photo saved: {filename}", False, 2500)
        self.status_bar.showMessage(f"Saved 5R: {file_path}", 5000)

    def _on_4r_created(self, file_path: str):
        filename = os.path.basename(file_path)
        self.toast.show_message(f"4R Photo saved: {filename}", False, 2500)
        self.status_bar.showMessage(f"Saved 4R: {file_path}", 5000)

    def _show_toast_message(self, message: str, is_error: bool):
        self.toast.show_message(message, is_error)
        self.status_bar.showMessage(message, 5000)

    def _on_tab_switched(self, index: int):
        if index == 1:
            self.tab_studio.photo_gallery.refresh_photos()
        elif index == 2:
            self.tab_print.refresh_gallery()

    def closeEvent(self, event):
        # Gracefully stop background folder watcher thread
        if hasattr(self, 'tab_live') and hasattr(self.tab_live, 'folder_watcher') and self.tab_live.folder_watcher:
            self.tab_live.folder_watcher.stop()
        super().closeEvent(event)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, 'toast') and self.toast.isVisible():
            parent_rect = self.rect()
            x = (parent_rect.width() - self.toast.width()) // 2
            y = parent_rect.height() - self.toast.height() - 40
            self.toast.move(x, y)

def main():
    os.environ["QT_AUTO_SCREEN_SCALE_FACTOR"] = "1"
    
    app = QApplication(sys.argv)
    app.setStyleSheet(DARK_THEME_QSS)

    window = PhotoBoothStudioApp()
    window.show()

    sys.exit(app.exec())

if __name__ == "__main__":
    main()