"""
Camera Stream Engine using OpenCV DirectShow backend and PyQt6 QThread.
Provides high-performance, non-blocking live preview for Sony A6400 / Imaging Edge Webcam.
"""
import sys
import time
import cv2
import numpy as np

# Suppress verbose directshow probe warnings in console if supported
try:
    if hasattr(cv2, 'utils') and hasattr(cv2.utils, 'logging'):
        cv2.utils.logging.setLogLevel(cv2.utils.logging.LOG_LEVEL_ERROR)
except Exception:
    pass
from typing import List, Tuple
from PyQt6.QtCore import QThread, pyqtSignal, Qt
from PyQt6.QtGui import QImage
from PyQt6.QtMultimedia import QMediaDevices

def get_available_cameras() -> List[Tuple[int, str]]:
    """
    Returns a list of tuples: (device_index, device_description).
    Uses QMediaDevices if available to retrieve friendly names (e.g. 'Sony Camera (Imaging Edge)').
    Falls back to index scanning if needed.
    """
    cameras = []
    try:
        devices = QMediaDevices.videoInputs()
        for i, dev in enumerate(devices):
            name = dev.description() or f"Camera {i}"
            cameras.append((i, name))
    except Exception:
        pass

    # If no devices found via Qt or fallback scan is needed
    if not cameras:
        for idx in range(4):
            cap = cv2.VideoCapture(idx, cv2.CAP_DSHOW)
            if cap.isOpened():
                cameras.append((idx, f"Camera #{idx} (DirectShow)"))
                cap.release()

    return cameras

class CameraCaptureThread(QThread):
    """
    Worker thread that reads video frames continuously from OpenCV VideoCapture
    and converts them to QImage for display in PyQt6.
    """
    frameReady = pyqtSignal(QImage)
    statusChanged = pyqtSignal(str, bool)  # (message, is_connected)

    def __init__(self, device_index: int = 0, target_fps: int = 30, parent=None):
        super().__init__(parent)
        self.device_index = device_index
        self.target_fps = target_fps
        self._running = False
        self._cap = None

    def set_device(self, index: int):
        if self._running:
            self.stop()
            self.device_index = index
            self.start()
        else:
            self.device_index = index

    def stop(self):
        self._running = False
        self.wait(1500)

    def run(self):
        self._running = True
        interval = 1.0 / max(1, self.target_fps)

        # Open video capture with DirectShow backend for Windows
        backend = cv2.CAP_DSHOW if sys.platform.startswith("win") else cv2.CAP_ANY
        self._cap = cv2.VideoCapture(self.device_index, backend)

        if not self._cap.isOpened():
            self.statusChanged.emit(f"Failed to open camera #{self.device_index}", False)
            self._running = False
            return

        # Attempt to request standard 1280x720 or 1920x1080 resolution
        self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

        self.statusChanged.emit("Live View Connected", True)

        try:
            while self._running:
                start_time = time.time()
                ret, frame = self._cap.read()

                if ret and frame is not None:
                    # Convert BGR (OpenCV) to RGB for QImage
                    h, w, ch = frame.shape
                    bytes_per_line = ch * w
                    # Format_BGR888 avoids copying/converting RGB channels in memory
                    q_img = QImage(frame.data, w, h, bytes_per_line, QImage.Format.Format_BGR888).copy()
                    self.frameReady.emit(q_img)
                else:
                    time.sleep(0.05)

                elapsed = time.time() - start_time
                sleep_time = interval - elapsed
                if sleep_time > 0:
                    time.sleep(sleep_time)

        finally:
            if self._cap is not None and self._cap.isOpened():
                self._cap.release()
            self._cap = None
            self.statusChanged.emit("Live View Stopped", False)
