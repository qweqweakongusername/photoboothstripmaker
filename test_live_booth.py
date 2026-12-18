"""
End-to-End Test for Live Booth Camera, Folder Watcher, and Automated 3-Shot Strip Pipeline.
"""
import os
import sys
import time
from PIL import Image
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QTimer

from config.settings import (
    TEMP_DIR, SAVED_STRIPS_DIR, SAVED_5R_DIR, SAVED_4R_DIR,
    STRIP_WIDTH, STRIP_HEIGHT, FIVE_R_WIDTH, FIVE_R_HEIGHT, FOUR_R_WIDTH, FOUR_R_HEIGHT,
    LAYOUT_STRIP, LAYOUT_5R, LAYOUT_4R
)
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

def test_5r_session_and_template_modes():
    print("\n--- Test 4: 5R Landscape Layout & Session Pipeline ---")
    from core.strip_stitcher import build_5r_layout
    os.makedirs(TEMP_DIR, exist_ok=True)
    os.makedirs(SAVED_5R_DIR, exist_ok=True)

    dummy_photos = []
    colors = [(200, 60, 60), (60, 180, 90), (60, 110, 210)]
    for i in range(1, 4):
        p = os.path.join(TEMP_DIR, f"test_e2e_5r_{i}.jpg")
        img = Image.new("RGB", (1500, 1000), color=colors[i - 1])
        img.save(p, "JPEG")
        dummy_photos.append(p)

    # 4A: Direct 5R build with opaque custom background template + default overlay_5r.png
    from core.strip_stitcher import get_next_incrementing_filename
    opaque_tpl = os.path.join(TEMP_DIR, "test_opaque_5r_bg.jpg")
    Image.new("RGB", (FIVE_R_WIDTH, FIVE_R_HEIGHT), color=(25, 35, 55)).save(opaque_tpl, "JPEG")
    out_opaque = os.path.join(SAVED_5R_DIR, "test_5r_opaque.png")
    build_5r_layout(
        photo_sources=dummy_photos,
        template_path=opaque_tpl,
        output_filename="test_5r_opaque.png",
        output_dir=SAVED_5R_DIR,
    )
    with Image.open(out_opaque) as im:
        assert im.size == (FIVE_R_WIDTH, FIVE_R_HEIGHT), f"Expected 2100x1500, got {im.size}"
        dpi = im.info.get("dpi")
        assert dpi and round(dpi[0]) == 300 and round(dpi[1]) == 300, f"Expected 300 DPI, got {dpi}"
        # Verify slot 1 (32+100, 24+100) has red photo color, right panel (1800, 500) has dark navy background
        assert im.getpixel((132, 124))[:3][0] > 170, "Slot 1 photo should sit on top of opaque background"
        assert im.getpixel((1800, 500))[:3][2] > 40, "Right branding area should preserve custom background"
        # Pixel (780, 910) is inside Slot 1 AND inside cocktail glass sticker in overlay_5r.png
        px_ov = im.getpixel((780, 910))[:3]
        assert px_ov[0] > 220 and px_ov[1] > 130 and px_ov[2] < 70, f"5R overlay sticker should render on top of photo, got {px_ov}"

    # 4A-2: Minimalist White ("") skips overlay AND overlay_path=None skips overlay
    img_minimal = build_5r_layout(photo_sources=dummy_photos, template_path="")
    px_min = img_minimal.getpixel((780, 910))[:3]
    assert px_min[2] < 75 and px_min[1] < 75, f"Minimalist White should skip 5R overlay, got {px_min}"

    img_no_ov = build_5r_layout(photo_sources=dummy_photos, template_path=opaque_tpl, overlay_path=None)
    px_no_ov = img_no_ov.getpixel((780, 910))[:3]
    assert px_no_ov[0] > 170 and px_no_ov[1] < 75, f"Disabling 5R overlay should show underlying photo, got {px_no_ov}"

    # 4A-3: Incrementing filename helper check
    inc_dir = os.path.join(TEMP_DIR, "_inc_test_dir")
    os.makedirs(inc_dir, exist_ok=True)
    assert get_next_incrementing_filename(inc_dir, "5r") == "5r_1.png"
    Image.new("RGB", (10, 10)).save(os.path.join(inc_dir, "5r_1.png"))
    assert get_next_incrementing_filename(inc_dir, "5r") == "5r_2.png"
    assert get_next_incrementing_filename(inc_dir, "4r") == "4r_1.png"
    Image.new("RGB", (10, 10)).save(os.path.join(inc_dir, "4r_1.png"))
    assert get_next_incrementing_filename(inc_dir, "4r") == "4r_2.png"

    # 4B: Session controller switched to 5R mode using default assets/template_5r.png
    ctrl = BoothSessionController()
    ctrl.set_layout_mode(LAYOUT_5R)
    completed_5r = []
    ctrl.stripCompleted.connect(lambda path: completed_5r.append(path))

    for p in dummy_photos:
        ctrl.add_photo(p)

    start = time.time()
    while not completed_5r and (time.time() - start < 25.0):
        QApplication.processEvents()
        time.sleep(0.1)

    assert len(completed_5r) == 1, "5R output must be generated after 3 shots"
    path_5r = completed_5r[0]
    assert os.path.dirname(path_5r) == os.path.abspath(SAVED_5R_DIR), f"Expected save in saved_5r, got {path_5r}"
    assert os.path.basename(path_5r).startswith("5r_") and os.path.basename(path_5r)[3:-4].isdigit(), f"Expected incrementing 5r_<N>.png, got {path_5r}"
    with Image.open(path_5r) as im:
        assert im.size == (FIVE_R_WIDTH, FIVE_R_HEIGHT), f"Expected 2100x1500, got {im.size}"
        print(f"  Generated 5R verified: {os.path.basename(path_5r)} size: {im.size}")

    print("PASS: 5R automated session, overlay, incrementing names & custom template verified.")

    # Cleanup
    import shutil
    shutil.rmtree(inc_dir, ignore_errors=True)
    for p in dummy_photos + [opaque_tpl, out_opaque, path_5r]:
        try:
            if os.path.exists(p):
                os.remove(p)
        except Exception:
            pass

def test_4r_session_and_template_modes():
    print("\n--- Test 5: 4R Landscape Layout & Session Pipeline ---")
    from core.strip_stitcher import build_4r_layout
    os.makedirs(TEMP_DIR, exist_ok=True)
    os.makedirs(SAVED_4R_DIR, exist_ok=True)

    dummy_photos = []
    colors = [(200, 60, 60), (60, 180, 90), (60, 110, 210)]
    for i in range(1, 4):
        p = os.path.join(TEMP_DIR, f"test_e2e_4r_{i}.jpg")
        img = Image.new("RGB", (1500, 1000), color=colors[i - 1])
        img.save(p, "JPEG")
        dummy_photos.append(p)

    # 5A: Direct 4R build with opaque custom background template + default overlay_4r.png
    opaque_tpl = os.path.join(TEMP_DIR, "test_opaque_4r_bg.jpg")
    Image.new("RGB", (FOUR_R_WIDTH, FOUR_R_HEIGHT), color=(25, 35, 55)).save(opaque_tpl, "JPEG")
    out_opaque = os.path.join(SAVED_4R_DIR, "test_4r_opaque.png")
    build_4r_layout(
        photo_sources=dummy_photos,
        template_path=opaque_tpl,
        output_filename="test_4r_opaque.png",
        output_dir=SAVED_4R_DIR,
    )
    with Image.open(out_opaque) as im:
        assert im.size == (FOUR_R_WIDTH, FOUR_R_HEIGHT), f"Expected 1800x1200, got {im.size}"
        dpi = im.info.get("dpi")
        assert dpi and round(dpi[0]) == 300 and round(dpi[1]) == 300, f"Expected 300 DPI, got {dpi}"
        assert im.getpixel((160, 124))[:3][0] > 170, "Slot 1 photo should sit on top of opaque background"
        assert im.getpixel((1500, 400))[:3][2] > 40, "Right branding area should preserve custom background"
        # Pixel (655, 760) is inside Slot 1 AND inside cocktail glass sticker in overlay_4r.png
        px_ov = im.getpixel((655, 760))[:3]
        assert px_ov[0] > 220 and px_ov[2] < 25, f"4R overlay sticker should render on top of photo, got {px_ov}"

    # 5A-2: Verify Minimalist White ("") skips overlay AND overlay_path=None skips overlay
    img_minimal = build_4r_layout(photo_sources=dummy_photos, template_path="")
    px_min = img_minimal.getpixel((655, 760))[:3]
    assert px_min[2] > 40, f"Minimalist White should skip 4R overlay, got {px_min}"

    img_no_ov = build_4r_layout(photo_sources=dummy_photos, template_path=opaque_tpl, overlay_path=None)
    px_no_ov = img_no_ov.getpixel((655, 760))[:3]
    assert px_no_ov[2] > 40, f"Disabling overlay should show underlying photo, got {px_no_ov}"

    # 5B: Session controller switched to 4R mode using default assets/template_4r.png
    ctrl = BoothSessionController()
    ctrl.set_layout_mode(LAYOUT_4R)
    completed_4r = []
    ctrl.stripCompleted.connect(lambda path: completed_4r.append(path))

    for p in dummy_photos:
        ctrl.add_photo(p)

    start = time.time()
    while not completed_4r and (time.time() - start < 25.0):
        QApplication.processEvents()
        time.sleep(0.1)

    assert len(completed_4r) == 1, "4R output must be generated after 3 shots"
    path_4r = completed_4r[0]
    assert os.path.dirname(path_4r) == os.path.abspath(SAVED_4R_DIR), f"Expected save in saved_4r, got {path_4r}"
    assert os.path.basename(path_4r).startswith("4r_") and os.path.basename(path_4r)[3:-4].isdigit(), f"Expected incrementing 4r_<N>.png, got {path_4r}"
    with Image.open(path_4r) as im:
        assert im.size == (FOUR_R_WIDTH, FOUR_R_HEIGHT), f"Expected 1800x1200, got {im.size}"
        print(f"  Generated 4R verified: {os.path.basename(path_4r)} size: {im.size}")

    print("PASS: 4R automated session & custom template replacement verified.")

    for p in dummy_photos + [opaque_tpl, out_opaque, path_4r]:
        try:
            if os.path.exists(p):
                os.remove(p)
        except Exception:
            pass

def test_full_app_instantiation():
    print("\n--- Test 3: Full UI App Instantiation & Layout Switching ---")
    from main import PhotoBoothStudioApp
    window = PhotoBoothStudioApp()
    assert window.tabs.count() == 3, f"Expected 3 tabs, got {window.tabs.count()}"
    print(f"  Tab 0: {window.tabs.tabText(0).strip()}")
    print(f"  Tab 1: {window.tabs.tabText(1).strip()}")
    print(f"  Tab 2: {window.tabs.tabText(2).strip()}")

    # Verify LiveBoothView child widgets & layout switch
    assert hasattr(window, 'tab_live'), "tab_live must exist"
    assert hasattr(window.tab_live, 'canvas'), "Live video canvas must exist"
    assert len(window.tab_live.badges) == 3, "Must have 3 shot badges"
    window.tab_live.style_layout_mode.setCurrentText(LAYOUT_5R)
    assert window.tab_live.session_ctrl.layout_mode == LAYOUT_5R
    assert not window.tab_live.style_footer.isEnabled(), "Footer should be disabled on 5R in LiveBoothView"
    assert window.tab_live.chk_card_overlay.isChecked() and window.tab_live.chk_card_overlay.isEnabled()
    window.tab_live.style_layout_mode.setCurrentText(LAYOUT_4R)
    assert window.tab_live.session_ctrl.layout_mode == LAYOUT_4R
    assert not window.tab_live.style_footer.isEnabled(), "Footer should be disabled on 4R in LiveBoothView"
    assert window.tab_live.chk_card_overlay.isChecked() and window.tab_live.chk_card_overlay.isEnabled()
    window.tab_live.style_template.setCurrentIndex(1)  # Minimalist White
    assert not window.tab_live.chk_card_overlay.isEnabled(), "Minimalist White should disable overlay in LiveBoothView"
    window.tab_live.style_template.setCurrentIndex(0)
    assert window.tab_live.chk_card_overlay.isEnabled()

    # Verify StripStudioView layout switch
    window.tab_studio.layout_dropdown.setCurrentText(LAYOUT_5R)
    assert window.tab_studio.active_layout == LAYOUT_5R
    assert not window.tab_studio.footer_input.isEnabled(), "Footer should be disabled on 5R in StripStudioView"
    assert window.tab_studio.chk_card_overlay.isChecked() and window.tab_studio.chk_card_overlay.isEnabled()
    window.tab_studio.layout_dropdown.setCurrentText(LAYOUT_4R)
    assert window.tab_studio.active_layout == LAYOUT_4R
    assert not window.tab_studio.footer_input.isEnabled(), "Footer should be disabled on 4R in StripStudioView"
    assert window.tab_studio.chk_card_overlay.isChecked() and window.tab_studio.chk_card_overlay.isEnabled()
    window.tab_studio.template_dropdown.setCurrentIndex(1)  # Minimalist White
    assert not window.tab_studio.chk_card_overlay.isEnabled(), "Minimalist White should disable overlay in StripStudioView"
    window.tab_studio.template_dropdown.setCurrentIndex(0)
    assert window.tab_studio.slot_cards[0].slot_title == "SLOT 1 • TOP LARGE"
    assert window.tab_studio.slot_cards[1].slot_title == "SLOT 2 • BOTTOM-LEFT"
    assert window.tab_studio.slot_cards[2].slot_title == "SLOT 3 • BOTTOM-RIGHT"

    # Close properly
    if hasattr(window.tab_live, 'folder_watcher') and window.tab_live.folder_watcher:
        window.tab_live.folder_watcher.stop()
    window.close()
    print("PASS: Full UI initialized & layout switching verified.")

def main():
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    app = QApplication.instance()
    if not app:
        app = QApplication(sys.argv)

    test_camera_enumeration()
    test_session_controller_3_shot_pipeline()
    test_full_app_instantiation()
    test_5r_session_and_template_modes()
    test_4r_session_and_template_modes()
    print("\n==========================================")
    print("ALL TESTS PASSED SUCCESSFULLY!")
    print("==========================================")

if __name__ == "__main__":
    main()
