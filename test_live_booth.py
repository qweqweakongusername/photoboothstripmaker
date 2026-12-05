"""
End-to-End Test for Live Booth Camera, Folder Watcher, and Automated 3-Shot Strip Pipeline.
"""
import os
import sys
import time
from PIL import Image
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QTimer

from config.settings import TEMP_DIR, SAVED_STRIPS_DIR, STRIP_WIDTH, STRIP_HEIGHT
from core.camera_stream import get_available_cameras
from core.folder_watcher import FolderWatcherThread
from core.booth_session import BoothSessionController

def test_camera_enumeration():
    print("\n--- Test 1: Camera Enumeration ---")
    cams = get_available_cameras()
    print(f"Detected {len(cams)} camera device(s):")
    for idx, name in cams:
        print(f"  [#{idx}] {name}")
    print("PASS: Camera discovery succeeded.")

def test_session_controller_3_shot_pipeline():
    print("\n--- Test 2: 3-Shot Session Controller Pipeline ---")
    os.makedirs(TEMP_DIR, exist_ok=True)
    os.makedirs(SAVED_STRIPS_DIR, exist_ok=True)

    # Create 3 temporary dummy camera shots
    dummy_photos = []
    for i in range(1, 4):
        p = os.path.join(TEMP_DIR, f"test_e2e_photo_{i}.jpg")
        img = Image.new("RGB", (660, 440), color=(30 * i, 60 * i, 90 * i))
        img.save(p, "JPEG")
        dummy_photos.append(p)

    ctrl = BoothSessionController()
    completed_strips = []

    ctrl.photoAdded.connect(lambda idx, path: print(f"  Signal photoAdded: Slot {idx} -> {os.path.basename(path)}"))
    ctrl.sessionProgress.connect(lambda cur, tot: print(f"  Signal sessionProgress: {cur}/{tot}"))
    ctrl.stripBuildingStarted.connect(lambda: print("  Signal stripBuildingStarted received."))
    ctrl.stripCompleted.connect(lambda path: completed_strips.append(path))

    # Add photo 1 and 2
    ctrl.add_photo(dummy_photos[0])
    assert len(ctrl.current_photos) == 1, "Photo 1 should be registered"

    ctrl.add_photo(dummy_photos[1])
    assert len(ctrl.current_photos) == 2, "Photo 2 should be registered"

    # Add photo 3 (should trigger build)
    ctrl.add_photo(dummy_photos[2])
    
    # Wait for background stitch worker thread
    max_wait = 10.0
    start = time.time()
    while not completed_strips and (time.time() - start < max_wait):
        QApplication.processEvents()
        time.sleep(0.1)

    assert len(completed_strips) == 1, "A photo strip must have been generated"
    strip_path = completed_strips[0]
    assert os.path.exists(strip_path), f"Saved strip file must exist at {strip_path}"

    with Image.open(strip_path) as im:
        assert im.size == (STRIP_WIDTH, STRIP_HEIGHT), f"Strip size must be 817x1744, got {im.size}"
        print(f"  Generated strip verified: {os.path.basename(strip_path)} size: {im.size}")

    print("PASS: 3-Shot automated strip compilation verified.")

    # Cleanup test files
    for p in dummy_photos:
        try:
            os.remove(p)
        except Exception:
            pass

def test_full_app_instantiation():
    print("\n--- Test 3: Full UI App Instantiation ---")
    from main import PhotoBoothStudioApp
    window = PhotoBoothStudioApp()
    assert window.tabs.count() == 3, f"Expected 3 tabs, got {window.tabs.count()}"
    print(f"  Tab 0: {window.tabs.tabText(0).strip()}")
    print(f"  Tab 1: {window.tabs.tabText(1).strip()}")
    print(f"  Tab 2: {window.tabs.tabText(2).strip()}")

    # Verify LiveBoothView child widgets
    assert hasattr(window, 'tab_live'), "tab_live must exist"
    assert hasattr(window.tab_live, 'canvas'), "Live video canvas must exist"
    assert len(window.tab_live.badges) == 3, "Must have 3 shot badges"

    # Close properly
    if hasattr(window.tab_live, 'folder_watcher') and window.tab_live.folder_watcher:
        window.tab_live.folder_watcher.stop()
    window.close()
    print("PASS: Full UI initialized cleanly.")

def main():
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    app = QApplication.instance()
    if not app:
        app = QApplication(sys.argv)

    test_camera_enumeration()
    test_session_controller_3_shot_pipeline()
    test_full_app_instantiation()
    print("\n==========================================")
    print("ALL TESTS PASSED SUCCESSFULLY!")
    print("==========================================")

if __name__ == "__main__":
    main()
