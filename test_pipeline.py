import os
import sys
from PIL import Image, ImageDraw

# Add workspace to sys.path
sys.path.insert(0, os.path.abspath("."))

from config.settings import (
    STRIP_WIDTH, STRIP_HEIGHT, A4_WIDTH, A4_HEIGHT,
    SAVED_STRIPS_DIR, A4_HISTORY_DIR, TEMP_DIR, AVAILABLE_FILTERS, GUIDELINE_STYLES
)
from core.strip_stitcher import build_photo_strip, batch_compile_folder
from core.a4_compiler import compile_a4_sheet
from core.print_service import PrintService

def run_tests():
    print("=== STARTING PHOTO STRIP & A4 PIPELINE TESTS ===")

    # 1. Create dummy sample photos in temp_captures
    os.makedirs(TEMP_DIR, exist_ok=True)
    sample_paths = []
    colors = [(220, 60, 60), (60, 180, 60), (60, 80, 220), (220, 180, 40)]
    for i, col in enumerate(colors):
        img = Image.new("RGB", (1200, 800), col)
        d = ImageDraw.Draw(img)
        d.text((400, 380), f"Sample Photo {i+1}", fill=(255, 255, 255))
        path = os.path.join(TEMP_DIR, f"test_photo_{i+1}.jpg")
        img.save(path)
        sample_paths.append(path)
    print(f"[OK] Generated {len(sample_paths)} test photos.")

    # 2. Test Strip Stitcher
    for filter_name in AVAILABLE_FILTERS:
        strip = build_photo_strip(
            photo_sources=sample_paths[:3],
            filter_name=filter_name,
            footer_text="Test Event • 2026",
            output_filename=f"test_strip_{filter_name.replace(' ', '_')}.png",
            output_dir=SAVED_STRIPS_DIR
        )
        assert strip.size == (STRIP_WIDTH, STRIP_HEIGHT), f"Strip size mismatch: {strip.size}"
        print(f"[OK] Filter '{filter_name}' strip generated successfully ({strip.size[0]}x{strip.size[1]}).")

    # 3. Test Batch Compile Folder
    batch_results = batch_compile_folder(
        folder_path=TEMP_DIR,
        output_dir=SAVED_STRIPS_DIR,
        filter_name="Original"
    )
    assert len(batch_results) > 0, "Batch compile produced no strips"
    print(f"[OK] Batch compiled {len(batch_results)} strips from test folder.")

    # 4. Test A4 Sheet Compiler with all guideline styles
    all_saved_strips = [
        os.path.join(SAVED_STRIPS_DIR, f)
        for f in os.listdir(SAVED_STRIPS_DIR)
        if f.endswith('.png')
    ]
    assert len(all_saved_strips) >= 1, "No saved strips available for A4 test"

    # Pick 6 strips (or repeat)
    test_6 = (all_saved_strips * 6)[:6]
    for style in GUIDELINE_STYLES:
        a4_sheet, a4_path = compile_a4_sheet(
            strip_sources=test_6,
            guideline_style=style,
            output_filename=f"test_A4_{style.replace(' ', '_').replace('/', '')}.png"
        )
        assert a4_sheet.size == (A4_WIDTH, A4_HEIGHT), f"A4 size mismatch: {a4_sheet.size}"
        assert os.path.exists(a4_path), f"A4 file not saved at {a4_path}"
        print(f"[OK] A4 Sheet ({style}) generated successfully ({a4_sheet.size[0]}x{a4_sheet.size[1]}): {os.path.basename(a4_path)}")

    # 5. Test Printer Detection
    printers = PrintService.get_printers()
    print(f"[OK] Detected {len(printers)} printers on system:")
    for p in printers:
        print(f"     - {p['name']} (Default: {p['is_default']}, Status: {p['status']})")

    # 6. Test PyQt6 App Headless Initialization
    from PyQt6.QtWidgets import QApplication
    from main import PhotoBoothStudioApp

    app = QApplication.instance() or QApplication(sys.argv)
    window = PhotoBoothStudioApp()
    assert window.tabs.count() == 3, f"Expected 3 tabs, got {window.tabs.count()}"
    print(f"[OK] PyQt6 Application GUI initialized successfully with {window.tabs.count()} tabs.")
    window.close()

    print("\n=== ALL TESTS PASSED SUCCESSFULLY! ===")

if __name__ == "__main__":
    run_tests()
