import os
import sys

def get_app_dir() -> str:
    """Return executable directory when frozen, or current working directory in dev."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.abspath(".")

# -------------------------------------------------------------
# DIRECTORY PATHS
# -------------------------------------------------------------
APP_DIR = get_app_dir()

def resource_path(relative_path: str) -> str:
    """Get absolute path to resource, preferring external file next to .exe if present."""
    external = os.path.join(APP_DIR, relative_path)
    if os.path.exists(external):
        return external
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = APP_DIR
    return os.path.join(base_path, relative_path)

ASSETS_DIR = resource_path("assets")
SAVED_STRIPS_DIR = os.path.join(APP_DIR, "saved_strips")
SAVED_5R_DIR = os.path.join(APP_DIR, "saved_5r")
SAVED_4R_DIR = os.path.join(APP_DIR, "saved_4r")
A4_HISTORY_DIR = os.path.join(APP_DIR, "a4_history")
TEMP_DIR = os.path.join(APP_DIR, "temp_captures")

DEFAULT_TEMPLATE_PATH = resource_path(os.path.join("assets", "template.png"))
DEFAULT_5R_TEMPLATE_PATH = resource_path(os.path.join("assets", "template_5r.png"))
DEFAULT_5R_OVERLAY_PATH = resource_path(os.path.join("assets", "overlay_5r.png"))
DEFAULT_4R_TEMPLATE_PATH = resource_path(os.path.join("assets", "template_4r.png"))
DEFAULT_4R_OVERLAY_PATH = resource_path(os.path.join("assets", "overlay_4r.png"))

# Ensure all runtime folders exist
for folder in [SAVED_STRIPS_DIR, SAVED_5R_DIR, SAVED_4R_DIR, A4_HISTORY_DIR, TEMP_DIR]:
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
# 5R LANDSCAPE SPECIFICATIONS (2100 x 1500 @ 300 DPI, 7x5 in)
# -------------------------------------------------------------
FIVE_R_WIDTH = 2100
FIVE_R_HEIGHT = 1500

# 3 slots strictly 3:2 aspect ratio:
# Slot 1 (Top Large): 1440x960, Slot 2 (Bottom-Left): 708x472, Slot 3 (Bottom-Right): 708x472
FIVE_R_PHOTO_SLOTS = [
    (32, 24, 1440, 960),
    (32, 1006, 708, 472),
    (764, 1006, 708, 472),
]

# -------------------------------------------------------------
# 4R LANDSCAPE SPECIFICATIONS (1800 x 1200 @ 300 DPI, 6x4 in)
# -------------------------------------------------------------
FOUR_R_WIDTH = 1800
FOUR_R_HEIGHT = 1200

# 3 slots strictly 3:2 aspect ratio:
# Slot 1 (Top Large): 1140x760, Slot 2 (Bottom-Left): 558x372, Slot 3 (Bottom-Right): 558x372
FOUR_R_PHOTO_SLOTS = [
    (60, 24, 1140, 760),
    (60, 806, 558, 372),
    (642, 806, 558, 372),
]

LAYOUT_STRIP = "3-Photo Strip (817×1744)"
LAYOUT_5R = "5R Landscape (2100×1500)"
LAYOUT_4R = "4R Landscape (1800×1200)"
AVAILABLE_LAYOUTS = [
    LAYOUT_STRIP,
    LAYOUT_5R,
    LAYOUT_4R,
]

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

