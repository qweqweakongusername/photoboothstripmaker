"""
Hot Folder Watcher Service for Photobooth App.
Monitors a folder (e.g. temp_captures) for incoming camera photos transferred via Sony Imaging Edge.
Features file write completion checking (waits until file is completely written before notifying).
"""
import os
import time
from typing import Set
from PyQt6.QtCore import QThread, pyqtSignal
from config.settings import SUPPORTED_IMAGE_EXTENSIONS

class FolderWatcherThread(QThread):
    """
    Watches watch_dir in a background thread for newly created or modified photo files.
    Ensures files are completely transferred by Sony Imaging Edge before emitting photoDetected.
    """
    photoDetected = pyqtSignal(str)   # Absolute file path of newly arrived complete photo
    statusChanged = pyqtSignal(str)

    def __init__(self, watch_dir: str, poll_interval: float = 0.5, parent=None):
        super().__init__(parent)
        self.watch_dir = os.path.abspath(watch_dir)
        self.poll_interval = poll_interval
        self._running = False
        self._known_files: Set[str] = set()
        self._scan_existing_files()

    def set_watch_dir(self, new_dir: str):
        self.watch_dir = os.path.abspath(new_dir)
        self._scan_existing_files()
        self.statusChanged.emit(f"Watching: {self.watch_dir}")

    def _scan_existing_files(self):
        """Pre-populate known files so existing photos aren't re-triggered on startup."""
        self._known_files.clear()
        if os.path.isdir(self.watch_dir):
            try:
                for entry in os.scandir(self.watch_dir):
                    if entry.is_file():
                        ext = os.path.splitext(entry.name)[1].lower()
                        if ext in SUPPORTED_IMAGE_EXTENSIONS:
                            self._known_files.add(os.path.abspath(entry.path))
            except Exception:
                pass

    def _wait_for_file_complete(self, file_path: str, max_wait: float = 8.0) -> bool:
        """
        Ensures the camera software has finished writing the photo to disk.
        Checks:
        1. File size is greater than 0
        2. File size remains stable across consecutive checks
        3. File can be opened in read mode without Windows sharing violation
        """
        start = time.time()
        last_size = -1

        while time.time() - start < max_wait:
            if not os.path.exists(file_path):
                return False

            try:
                current_size = os.path.getsize(file_path)
                if current_size > 0 and current_size == last_size:
                    # Attempt exclusive read check
                    with open(file_path, "rb") as f:
                        f.seek(0, os.SEEK_END)
                        if f.tell() == current_size:
                            return True
                last_size = current_size
            except (OSError, PermissionError):
                # File is still locked by Sony Remote writing to disk
                pass

            time.sleep(0.3)

        return False

    def stop(self):
        self._running = False
        self.wait(1500)

    def run(self):
        self._running = True
        self.statusChanged.emit(f"Folder Watcher Active: {self.watch_dir}")

        while self._running:
            if os.path.isdir(self.watch_dir):
                try:
                    for entry in os.scandir(self.watch_dir):
                        if not self._running:
                            break
                        if entry.is_file():
                            ext = os.path.splitext(entry.name)[1].lower()
                            if ext in SUPPORTED_IMAGE_EXTENSIONS:
                                abs_path = os.path.abspath(entry.path)
                                if abs_path not in self._known_files:
                                    # New file found! Wait until writing finishes
                                    if self._wait_for_file_complete(abs_path):
                                        self._known_files.add(abs_path)
                                        self.photoDetected.emit(abs_path)
                except Exception as e:
                    self.statusChanged.emit(f"Watcher error: {e}")

            time.sleep(self.poll_interval)
