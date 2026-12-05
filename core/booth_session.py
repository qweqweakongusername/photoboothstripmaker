"""
Booth Session Controller for automated continuous photobooth operation.
Coordinates incoming camera photos, manages the 3-shot session state machine,
triggers strip compilation, and manages the auto-reset loop.
"""
import os
from datetime import datetime
from typing import List, Optional
from PyQt6.QtCore import QObject, QTimer, pyqtSignal, QThread

from config.settings import (
    SAVED_STRIPS_DIR,
    DEFAULT_TEMPLATE_PATH,
    REQUIRED_PHOTOS_PER_STRIP,
    AUTO_RESET_DELAY_SECONDS
)
from core.strip_stitcher import build_photo_strip

class StripWorkerThread(QThread):
    """Worker thread that executes strip stitching in the background to keep UI 60fps responsive."""
    stripFinished = pyqtSignal(str)   # returns absolute path to saved strip
    stripFailed = pyqtSignal(str)     # error message

    def __init__(
        self,
        photo_paths: List[str],
        template_path: Optional[str],
        filter_name: str,
        fit_mode: str,
        footer_text: Optional[str],
        output_dir: str,
        parent=None
    ):
        super().__init__(parent)
        self.photo_paths = list(photo_paths)
        self.template_path = template_path
        self.filter_name = filter_name
        self.fit_mode = fit_mode
        self.footer_text = footer_text
        self.output_dir = output_dir

    def run(self):
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"strip_camera_{timestamp}.png"
            os.makedirs(self.output_dir, exist_ok=True)
            saved_path = os.path.join(self.output_dir, filename)

            build_photo_strip(
                photo_sources=self.photo_paths,
                template_path=self.template_path,
                filter_name=self.filter_name,
                fit_mode=self.fit_mode,
                footer_text=self.footer_text,
                output_filename=filename,
                output_dir=self.output_dir
            )
            self.stripFinished.emit(os.path.abspath(saved_path))
        except Exception as e:
            self.stripFailed.emit(str(e))

class BoothSessionController(QObject):
    """
    Manages continuous 3-shot sessions:
    Shot 1/3 -> Shot 2/3 -> Shot 3/3 -> Build Strip -> Preview -> Auto-Reset to 0/3.
    """
    photoAdded = pyqtSignal(int, str)                # (slot_index 0..2, photo_path)
    sessionProgress = pyqtSignal(int, int)           # (current_count, total_count)
    stripBuildingStarted = pyqtSignal()
    stripCompleted = pyqtSignal(str)                 # (saved_strip_path)
    sessionReset = pyqtSignal()
    countdownTick = pyqtSignal(int)                  # seconds remaining until auto-reset
    statusMessage = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.current_photos: List[str] = []
        self.required_photos = REQUIRED_PHOTOS_PER_STRIP
        self.auto_reset_delay = AUTO_RESET_DELAY_SECONDS

        # Active styling options for auto-generated strips
        self.template_path = DEFAULT_TEMPLATE_PATH
        self.filter_name = "Original"
        self.fit_mode = "Fit (Whole Image Visible)"
        self.footer_text = ""
        self.output_dir = SAVED_STRIPS_DIR

        self._is_stitching = False
        self._stitch_worker: Optional[StripWorkerThread] = None

        # Countdown & reset timer
        self._countdown_seconds = 0
        self._reset_timer = QTimer(self)
        self._reset_timer.setInterval(1000)
        self._reset_timer.timeout.connect(self._on_countdown_tick)

    def set_template(self, path: Optional[str]):
        self.template_path = path

    def set_filter(self, filter_name: str):
        self.filter_name = filter_name

    def set_fit_mode(self, fit_mode: str):
        self.fit_mode = fit_mode

    def set_footer_text(self, text: str):
        self.footer_text = text

    def add_photo(self, photo_path: str):
        """
        Receives an incoming photo (e.g. from FolderWatcherThread).
        If session is in progress, adds to current session.
        If already stitching or previewing reset, queue can handle or reset immediately.
        """
        if self._is_stitching:
            # Drop or ignore while actively rendering
            return

        # If previous completed strip was showing and new photo arrives, reset immediately
        if self._reset_timer.isActive():
            self._reset_timer.stop()
            self.reset_session()

        slot_idx = len(self.current_photos)
        self.current_photos.append(photo_path)
        self.photoAdded.emit(slot_idx, photo_path)
        self.sessionProgress.emit(len(self.current_photos), self.required_photos)
        self.statusMessage.emit(f"Photo {len(self.current_photos)} of {self.required_photos} captured!")

        if len(self.current_photos) >= self.required_photos:
            self._trigger_strip_build()

    def _trigger_strip_build(self):
        self._is_stitching = True
        self.stripBuildingStarted.emit()
        self.statusMessage.emit("✨ Creating photo strip...")

        # Run compilation in worker thread
        self._stitch_worker = StripWorkerThread(
            photo_paths=self.current_photos,
            template_path=self.template_path,
            filter_name=self.filter_name,
            fit_mode=self.fit_mode,
            footer_text=self.footer_text,
            output_dir=self.output_dir,
            parent=self
        )
        self._stitch_worker.stripFinished.connect(self._on_strip_finished)
        self._stitch_worker.stripFailed.connect(self._on_strip_failed)
        self._stitch_worker.start()

    def _on_strip_finished(self, saved_strip_path: str):
        self._is_stitching = False
        self.stripCompleted.emit(saved_strip_path)
        self.statusMessage.emit(f"Strip saved! Ready for next session in {self.auto_reset_delay}s")

        # Start countdown for continuous auto-reset
        self._countdown_seconds = self.auto_reset_delay
        self.countdownTick.emit(self._countdown_seconds)
        self._reset_timer.start()

    def _on_strip_failed(self, error_msg: str):
        self._is_stitching = False
        self.statusMessage.emit(f"Error compiling strip: {error_msg}")
        # Reset after error so booth does not stay stuck
        self.reset_session()

    def _on_countdown_tick(self):
        self._countdown_seconds -= 1
        self.countdownTick.emit(self._countdown_seconds)
        if self._countdown_seconds <= 0:
            self._reset_timer.stop()
            self.reset_session()

    def reset_session(self):
        """Resets slot counter back to 0/3 for next group."""
        self._reset_timer.stop()
        self.current_photos.clear()
        self._is_stitching = False
        self.sessionReset.emit()
        self.sessionProgress.emit(0, self.required_photos)
        self.statusMessage.emit(f"Ready for Photo 1 of {self.required_photos}")
