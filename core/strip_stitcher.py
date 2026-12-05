import os
import glob
from datetime import datetime
from PIL import Image
from typing import List, Optional, Union
from config.settings import (
    STRIP_WIDTH,
    STRIP_HEIGHT,
    PHOTO_WIDTH,
    PHOTO_HEIGHT,
    PHOTO_X_OFFSET,
    PHOTO_Y_POSITIONS,
    DEFAULT_TEMPLATE_PATH,
    SAVED_STRIPS_DIR
)
from core.image_processor import (
    open_image_safely,
    fit_image_to_box,
    apply_filter,
    add_footer_text
)

def build_photo_strip(
    photo_sources: List[Union[str, Image.Image]],
    template_path: Optional[str] = None,
    filter_name: str = "Original",
    fit_mode: str = "Fit (Whole Image Visible)",
    footer_text: Optional[str] = None,
    output_filename: Optional[str] = None,
    output_dir: Optional[str] = None
) -> Image.Image:
    """
    Builds a single vertical photo strip (817x1744) from up to 3 photos.
    Handles background templates (e.g. assets/template.png), overlay frames,
    aspect fit modes (preserving 100% of photo visibility), filters, and footer text.
    """
    active_template = template_path if (template_path and os.path.exists(template_path)) else DEFAULT_TEMPLATE_PATH
    template_img = None
    is_overlay_frame = False

    if active_template and os.path.exists(active_template):
        try:
            loaded_tpl = Image.open(active_template).convert("RGBA")
            if loaded_tpl.size != (STRIP_WIDTH, STRIP_HEIGHT):
                loaded_tpl = loaded_tpl.resize((STRIP_WIDTH, STRIP_HEIGHT), Image.Resampling.LANCZOS)
            
            # Check if template has transparent cutouts (overlay frame) or is opaque background
            alpha_extrema = loaded_tpl.getextrema()[3]
            min_alpha = alpha_extrema[0] if isinstance(alpha_extrema, tuple) else alpha_extrema
            if min_alpha < 250:
                is_overlay_frame = True
                template_img = loaded_tpl
                canvas = Image.new("RGBA", (STRIP_WIDTH, STRIP_HEIGHT), (255, 255, 255, 255))
            else:
                # Opaque background template (like standard photobooth template)
                is_overlay_frame = False
                canvas = loaded_tpl.copy()
        except Exception as e:
            print(f"[StripStitcher] Error loading template: {e}")
            canvas = Image.new("RGBA", (STRIP_WIDTH, STRIP_HEIGHT), (255, 255, 255, 255))
    else:
        canvas = Image.new("RGBA", (STRIP_WIDTH, STRIP_HEIGHT), (255, 255, 255, 255))

    # Paste photos onto the canvas layer
    for idx, source in enumerate(photo_sources[:3]):
        if source is None:
            continue
        try:
            if isinstance(source, str):
                if not os.path.exists(source):
                    continue
                img = open_image_safely(source)
            else:
                img = source.convert("RGBA")

            # Fit according to chosen fit mode (Default: Entire photo visible)
            processed_photo = fit_image_to_box(img, PHOTO_WIDTH, PHOTO_HEIGHT, fit_mode)

            # Apply filter
            if filter_name and filter_name != "Original":
                processed_photo = apply_filter(processed_photo, filter_name)

            # Position
            y_pos = PHOTO_Y_POSITIONS[idx]
            canvas.paste(processed_photo, (PHOTO_X_OFFSET, y_pos), processed_photo)
        except Exception as e:
            print(f"[StripStitcher] Error processing photo slot {idx + 1}: {e}")

    # If the template was a transparent overlay frame, paste it on top of the photos now
    if is_overlay_frame and template_img is not None:
        try:
            canvas.paste(template_img, (0, 0), template_img)
        except Exception as e:
            print(f"[StripStitcher] Error applying overlay frame: {e}")

    # Optional Footer Text
    if footer_text and footer_text.strip():
        canvas = add_footer_text(canvas, footer_text.strip())

    # Save if output path specified
    if output_filename:
        dest_dir = output_dir or SAVED_STRIPS_DIR
        os.makedirs(dest_dir, exist_ok=True)
        save_path = os.path.join(dest_dir, output_filename)
        canvas.save(save_path, "PNG")

    return canvas

def batch_compile_folder(
    folder_path: str,
    output_dir: Optional[str] = None,
    template_path: Optional[str] = None,
    filter_name: str = "Original",
    fit_mode: str = "Fit (Whole Image Visible)",
    footer_text: Optional[str] = None
) -> List[str]:
    """
    Scans a folder for image files, chunks them in groups of 3,
    and compiles them into photo strips saved in output_dir.
    Returns list of saved strip filepaths.
    """
    dest_dir = output_dir or SAVED_STRIPS_DIR
    os.makedirs(dest_dir, exist_ok=True)

    supported_exts = ("*.jpg", "*.jpeg", "*.png", "*.bmp", "*.webp", "*.JPG", "*.JPEG", "*.PNG")
    all_files = []
    for ext in supported_exts:
        all_files.extend(glob.glob(os.path.join(folder_path, ext)))

    all_files = sorted(list(set(all_files)))
    if not all_files:
        return []

    saved_paths = []
    for i in range(0, len(all_files), 3):
        chunk = all_files[i:i + 3]
        while len(chunk) < 3:
            chunk.append(chunk[-1])

        strip_num = len(os.listdir(dest_dir)) + 1
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"strip_batch_{timestamp}_{strip_num}.png"
        
        build_photo_strip(
            photo_sources=chunk,
            template_path=template_path,
            filter_name=filter_name,
            fit_mode=fit_mode,
            footer_text=footer_text,
            output_filename=filename,
            output_dir=dest_dir
        )
        saved_paths.append(os.path.join(dest_dir, filename))

    return saved_paths
