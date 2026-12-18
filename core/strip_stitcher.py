import os
import re
import glob
from datetime import datetime
from PIL import Image
from typing import List, Optional, Tuple, Union
from config.settings import (
    STRIP_WIDTH,
    STRIP_HEIGHT,
    PHOTO_WIDTH,
    PHOTO_HEIGHT,
    PHOTO_X_OFFSET,
    PHOTO_Y_POSITIONS,
    DEFAULT_TEMPLATE_PATH,
    SAVED_STRIPS_DIR,
    FIVE_R_WIDTH,
    FIVE_R_HEIGHT,
    FIVE_R_PHOTO_SLOTS,
    DEFAULT_5R_TEMPLATE_PATH,
    DEFAULT_5R_OVERLAY_PATH,
    SAVED_5R_DIR,
    FOUR_R_WIDTH,
    FOUR_R_HEIGHT,
    FOUR_R_PHOTO_SLOTS,
    DEFAULT_4R_TEMPLATE_PATH,
    DEFAULT_4R_OVERLAY_PATH,
    SAVED_4R_DIR,
)

def get_next_incrementing_filename(output_dir: str, prefix: str, ext: str = ".png") -> str:
    """Return the next unused incrementing filename like '4r_1.png' or '5r_1.png' in output_dir."""
    os.makedirs(output_dir, exist_ok=True)
    pattern = re.compile(rf"^{re.escape(prefix)}_(\d+){re.escape(ext)}$", re.IGNORECASE)
    max_idx = 0
    try:
        for name in os.listdir(output_dir):
            match = pattern.match(name)
            if match:
                max_idx = max(max_idx, int(match.group(1)))
    except OSError:
        pass

    next_idx = max_idx + 1
    while os.path.exists(os.path.join(output_dir, f"{prefix}_{next_idx}{ext}")):
        next_idx += 1
    return f"{prefix}_{next_idx}{ext}"
from core.image_processor import (
    open_image_safely,
    fit_image_to_box,
    apply_filter,
    add_footer_text
)

def _load_template_layer(
    template_path: Optional[str],
    default_path: str,
    target_w: int,
    target_h: int
) -> Tuple[Image.Image, Optional[Image.Image], bool]:
    """
    Loads a template (supporting both opaque backgrounds and transparent PNG cutouts).
    If template_path == "", returns a clean white canvas with no template.
    Returns (base_canvas, overlay_img, is_overlay_frame).
    """
    if template_path == "":
        return Image.new("RGBA", (target_w, target_h), (255, 255, 255, 255)), None, False

    active_template = template_path if (template_path and os.path.exists(template_path)) else default_path
    if active_template and os.path.exists(active_template):
        try:
            loaded_tpl = Image.open(active_template).convert("RGBA")
            if loaded_tpl.size != (target_w, target_h):
                loaded_tpl = loaded_tpl.resize((target_w, target_h), Image.Resampling.LANCZOS)

            alpha_extrema = loaded_tpl.getextrema()[3]
            min_alpha = alpha_extrema[0] if isinstance(alpha_extrema, tuple) else alpha_extrema
            if min_alpha < 250:
                return Image.new("RGBA", (target_w, target_h), (255, 255, 255, 255)), loaded_tpl, True
            else:
                return loaded_tpl.copy(), None, False
        except Exception as e:
            print(f"[StripStitcher] Error loading template: {e}")

    return Image.new("RGBA", (target_w, target_h), (255, 255, 255, 255)), None, False

def _render_layout(
    photo_sources: List[Union[str, Image.Image]],
    slots: List[Tuple[int, int, int, int]],
    canvas_w: int,
    canvas_h: int,
    template_path: Optional[str],
    default_template_path: str,
    filter_name: str,
    fit_mode: str,
    footer_text: Optional[str] = None,
    output_filename: Optional[str] = None,
    output_dir: Optional[str] = None,
    default_output_dir: str = SAVED_STRIPS_DIR,
    dpi: Optional[Tuple[int, int]] = None,
    foreground_overlay_path: Optional[str] = None
) -> Image.Image:
    """Shared layout renderer for vertical strips, 5R, and 4R landscape templates."""
    canvas, template_img, is_overlay_frame = _load_template_layer(
        template_path, default_template_path, canvas_w, canvas_h
    )

    for idx, source in enumerate(photo_sources[:len(slots)]):
        if source is None:
            continue
        try:
            if isinstance(source, str):
                if not os.path.exists(source):
                    continue
                img = open_image_safely(source)
            else:
                img = source.convert("RGBA")

            x_pos, y_pos, box_w, box_h = slots[idx]
            processed_photo = fit_image_to_box(img, box_w, box_h, fit_mode)

            if filter_name and filter_name != "Original":
                processed_photo = apply_filter(processed_photo, filter_name)

            canvas.paste(processed_photo, (x_pos, y_pos), processed_photo)
        except Exception as e:
            print(f"[StripStitcher] Error processing photo slot {idx + 1}: {e}")

    if is_overlay_frame and template_img is not None:
        try:
            canvas.paste(template_img, (0, 0), template_img)
        except Exception as e:
            print(f"[StripStitcher] Error applying overlay frame: {e}")

    # Apply optional foreground sticker/design overlay (skipped on Minimalist White template_path == "")
    if template_path != "" and foreground_overlay_path and os.path.exists(foreground_overlay_path):
        try:
            fg_img = Image.open(foreground_overlay_path).convert("RGBA")
            if fg_img.size != (canvas_w, canvas_h):
                fg_img = fg_img.resize((canvas_w, canvas_h), Image.Resampling.LANCZOS)
            canvas.paste(fg_img, (0, 0), fg_img)
        except Exception as e:
            print(f"[StripStitcher] Error applying foreground overlay: {e}")

    if footer_text and footer_text.strip():
        canvas = add_footer_text(canvas, footer_text.strip())

    if output_filename:
        dest_dir = output_dir or default_output_dir
        os.makedirs(dest_dir, exist_ok=True)
        save_path = os.path.join(dest_dir, output_filename)
        export_img = canvas.convert("RGB")
        if dpi:
            export_img.save(save_path, "PNG", dpi=dpi, compress_level=2)
        else:
            export_img.save(save_path, "PNG", compress_level=2)

    return canvas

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
    strip_slots = [(PHOTO_X_OFFSET, y_pos, PHOTO_WIDTH, PHOTO_HEIGHT) for y_pos in PHOTO_Y_POSITIONS]
    return _render_layout(
        photo_sources=photo_sources,
        slots=strip_slots,
        canvas_w=STRIP_WIDTH,
        canvas_h=STRIP_HEIGHT,
        template_path=template_path,
        default_template_path=DEFAULT_TEMPLATE_PATH,
        filter_name=filter_name,
        fit_mode=fit_mode,
        footer_text=footer_text,
        output_filename=output_filename,
        output_dir=output_dir,
        default_output_dir=SAVED_STRIPS_DIR,
    )

def build_5r_layout(
    photo_sources: List[Union[str, Image.Image]],
    template_path: Optional[str] = None,
    filter_name: str = "Original",
    fit_mode: str = "Fit (Whole Image Visible)",
    output_filename: Optional[str] = None,
    output_dir: Optional[str] = None,
    overlay_path: Optional[str] = DEFAULT_5R_OVERLAY_PATH
) -> Image.Image:
    """
    Builds a standalone 5R landscape layout (2100x1500 @ 300 DPI) from up to 3 photos.
    Uses 3 strictly 3:2 slots (Top Large, Bottom-Left, Bottom-Right) and supports
    both opaque background templates and transparent PNG overlays (e.g. assets/template_5r.png),
    plus an optional 5R foreground design overlay (e.g. assets/overlay_5r.png).
    """
    return _render_layout(
        photo_sources=photo_sources,
        slots=FIVE_R_PHOTO_SLOTS,
        canvas_w=FIVE_R_WIDTH,
        canvas_h=FIVE_R_HEIGHT,
        template_path=template_path,
        default_template_path=DEFAULT_5R_TEMPLATE_PATH,
        filter_name=filter_name,
        fit_mode=fit_mode,
        footer_text=None,
        output_filename=output_filename,
        output_dir=output_dir,
        default_output_dir=SAVED_5R_DIR,
        dpi=(300, 300),
        foreground_overlay_path=overlay_path,
    )

def build_4r_layout(
    photo_sources: List[Union[str, Image.Image]],
    template_path: Optional[str] = None,
    filter_name: str = "Original",
    fit_mode: str = "Fit (Whole Image Visible)",
    output_filename: Optional[str] = None,
    output_dir: Optional[str] = None,
    overlay_path: Optional[str] = DEFAULT_4R_OVERLAY_PATH
) -> Image.Image:
    """
    Builds a standalone 4R landscape layout (1800x1200 @ 300 DPI) from up to 3 photos.
    Uses 3 strictly 3:2 slots (Top Large, Bottom-Left, Bottom-Right) and supports
    both opaque background templates and transparent PNG overlays (e.g. assets/template_4r.png),
    plus an optional 4R foreground design overlay (e.g. assets/overlay_4r.png).
    """
    return _render_layout(
        photo_sources=photo_sources,
        slots=FOUR_R_PHOTO_SLOTS,
        canvas_w=FOUR_R_WIDTH,
        canvas_h=FOUR_R_HEIGHT,
        template_path=template_path,
        default_template_path=DEFAULT_4R_TEMPLATE_PATH,
        filter_name=filter_name,
        fit_mode=fit_mode,
        footer_text=None,
        output_filename=output_filename,
        output_dir=output_dir,
        default_output_dir=SAVED_4R_DIR,
        dpi=(300, 300),
        foreground_overlay_path=overlay_path,
    )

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
