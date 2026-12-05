import os
from PIL import Image
from PyQt6.QtCore import QObject, QRunnable, QThreadPool, pyqtSignal, pyqtSlot
from PyQt6.QtGui import QPixmap, QImage
from core.thumbnail_cache import load_or_create_thumbnail

class ThumbnailSignals(QObject):
    thumbnailReady = pyqtSignal(str, QPixmap) # (file_path, pixmap)

class ThumbnailTask(QRunnable):
    """Background worker task that generates/retrieves a thumbnail and signals the GUI."""
    def __init__(self, file_path: str, target_size=(120, 80)):
        super().__init__()
        self.file_path = file_path
        self.target_size = target_size
        self.signals = ThumbnailSignals()

    @pyqtSlot()
    def run(self):
        try:
            pil_img = load_or_create_thumbnail(self.file_path, self.target_size)
            if pil_img is not None:
                # Convert PIL RGBA to QImage -> QPixmap
                rgb_img = pil_img.convert("RGBA")
                data = rgb_img.tobytes("raw", "RGBA")
                qimg = QImage(data, rgb_img.width, rgb_img.height, QImage.Format.Format_RGBA8888)
                pixmap = QPixmap.fromImage(qimg)
                self.signals.thumbnailReady.emit(self.file_path, pixmap)
        except Exception as e:
            print(f"[ThumbnailTask] Error loading {self.file_path}: {e}")

class AsyncThumbnailManager(QObject):
    """Global manager for loading thumbnails asynchronously using QThreadPool."""
    _instance = None
    thumbnailReady = pyqtSignal(str, QPixmap)

    @classmethod
    def instance(cls):
        if cls._instance is None:
            cls._instance = AsyncThumbnailManager()
        return cls._instance

    def __init__(self, parent=None):
        super().__init__(parent)
        self.thread_pool = QThreadPool()
        # Allocate up to 4 concurrent worker threads
        self.thread_pool.setMaxThreadCount(4)
        self.pending_requests = set()

    def request_thumbnail(self, file_path: str, target_size=(120, 80)):
        if not file_path or not os.path.exists(file_path):
            return

        task = ThumbnailTask(file_path, target_size)
        task.signals.thumbnailReady.connect(self._on_thumbnail_ready)
        self.thread_pool.start(task)

    def _on_thumbnail_ready(self, file_path: str, pixmap: QPixmap):
        self.thumbnailReady.emit(file_path, pixmap)
