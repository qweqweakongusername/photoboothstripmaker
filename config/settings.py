import os
import sys

def resource_path(relative_path: str) -> str:
    """Get absolute path to resource, works for dev and for PyInstaller bundle."""
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

# -------------------------------------------------------------
# DIRECTORY PATHS
# -------------------------------------------------------------
APP_DIR = os.path.abspath(".")
ASSETS_DIR = resource_path("assets")
SAVED_STRIPS_DIR = os.path.join(APP_DIR, "saved_strips")
A4_HISTORY_DIR = os.path.join(APP_DIR, "a4_history")
TEMP_DIR = os.path.join(APP_DIR, "temp_captures")

DEFAULT_TEMPLATE_PATH = os.path.join(ASSETS_DIR, "template.png")

# Ensure all runtime folders exist
for folder in [SAVED_STRIPS_DIR, A4_HISTORY_DIR, TEMP_DIR]:
    os.makedirs(folder, exist_ok=True)

# -------------------------------------------------------------
# STRIP SPECIFICATIONS (817 x 1744 Canvas)
# -------------------------------------------------------------
STRIP_WIDTH = 817
STRIP_HEIGHT = 1744

PHOTO_WIDTH = 660
PHOTO_HEIGHT = 440

# (817 - 660) // 2 = 78px horizontal padding for centered placement
PHOTO_X_OFFSET = 78
PHOTO_Y_POSITIONS = [60, 540, 1020]

# -------------------------------------------------------------
# A4 SHEET SPECIFICATIONS (2480 x 3508 @ 300 DPI)
# -------------------------------------------------------------
A4_WIDTH = 2480
A4_HEIGHT = 3508

# 3 Columns x 2 Rows = 6 Strips Grid Coordinates
# Col 1: X=0, Col 2: X=831 (817 + 14px gap), Col 3: X=1662 (817*2 + 14*2 gap)
# Row 1: Y=0, Row 2: Y=1764 (1744 + 20px gap)
A4_GRID_COORDINATES = [
    (0, 0),        (831, 0),        (1662, 0),        # Top Row: Strips 1, 2, 3
    (0, 1764),     (831, 1764),     (1662, 1764)      # Bottom Row: Strips 4, 5, 6
]

# Guideline center positions
GUIDELINE_V1 = 824    # Middle of 14px gap between col 1 and 2
GUIDELINE_V2 = 1655   # Middle of 14px gap between col 2 and 3
GUIDELINE_H1 = 1754   # Middle of 20px gap between row 1 and 2

# -------------------------------------------------------------
# FILTER & STYLE PRESETS
# -------------------------------------------------------------
AVAILABLE_FILTERS = [
    "Original",
    "B&W Classic",
    "Warm Vintage",
    "Crisp Vivid",
    "Sepia Tone",
    "Cool Slate"
]

AVAILABLE_FIT_MODES = [
    "Fit (Whole Image Visible)",
    "Fit with Blur Backdrop",
    "Crop to Fill Frame",
    "Stretch to Fill"
]

GUIDELINE_STYLES = [
    "Solid Gray",
    "Dashed Lines",
    "Corner Marks",
    "None / Borderless"
]

# -------------------------------------------------------------
# LIVE BOOTH CONFIGURATION
# -------------------------------------------------------------
DEFAULT_WATCH_DIR = TEMP_DIR
LIVE_FEED_FPS = 30
AUTO_RESET_DELAY_SECONDS = 4
REQUIRED_PHOTOS_PER_STRIP = 3
SUPPORTED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp"}

