import os
from PIL import Image, ImageOps, ImageEnhance, ImageDraw, ImageFont, ImageFilter
from typing import Tuple, Optional

def open_image_safely(image_path: str) -> Image.Image:
    """Opens an image and automatically applies EXIF orientation if present."""
    img = Image.open(image_path)
    img = ImageOps.exif_transpose(img)
    return img.convert("RGBA")

def fit_image_to_box(
    img: Image.Image,
    target_w: int,
    target_h: int,
    fit_mode: str = "Fit (Whole Image Visible)"
) -> Image.Image:
    """
    Fits an image into exact (target_w, target_h) dimensions according to fit_mode.
    By default ('Fit (Whole Image Visible)'), preserves 100% of the photo without any cropping.
    """
    src_w, src_h = img.size
    if src_w == 0 or src_h == 0:
        return Image.new("RGBA", (target_w, target_h), (255, 255, 255, 255))

    if fit_mode == "Fit (Whole Image Visible)":
        # Calculate aspect-fit scale so the ENTIRE photo fits within (target_w, target_h)
        scale = min(target_w / src_w, target_h / src_h)
        new_w = max(1, int(src_w * scale))
        new_h = max(1, int(src_h * scale))

        resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)

        # Place centered inside a white target box
        box = Image.new("RGBA", (target_w, target_h), (255, 255, 255, 255))
        offset_x = (target_w - new_w) // 2
        offset_y = (target_h - new_h) // 2
        box.paste(resized, (offset_x, offset_y), resized)
        return box

    elif fit_mode == "Fit with Blur Backdrop":
        # Background: Blurred crop to fill
        bg = smart_center_crop_and_resize(img, target_w, target_h)
        bg = bg.filter(ImageFilter.GaussianBlur(radius=25))

        # Foreground: Entire photo centered
        scale = min(target_w / src_w, target_h / src_h)
        new_w = max(1, int(src_w * scale))
        new_h = max(1, int(src_h * scale))
        resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)

        offset_x = (target_w - new_w) // 2
        offset_y = (target_h - new_h) // 2
        bg.paste(resized, (offset_x, offset_y), resized)
        return bg

    elif fit_mode == "Crop to Fill Frame":
        return smart_center_crop_and_resize(img, target_w, target_h)

    elif fit_mode == "Stretch to Fill":
        return img.resize((target_w, target_h), Image.Resampling.LANCZOS)

    # Fallback to Fit
    return fit_image_to_box(img, target_w, target_h, "Fit (Whole Image Visible)")

def smart_center_crop_and_resize(img: Image.Image, target_w: int, target_h: int) -> Image.Image:
    """
    Resizes and center-crops an image to fill (target_w, target_h).
    """
    src_w, src_h = img.size
    src_ratio = src_w / src_h
    target_ratio = target_w / target_h

    if src_ratio > target_ratio:
        new_h = target_h
        new_w = int(src_w * (target_h / src_h))
    else:
        new_w = target_w
        new_h = int(src_h * (target_w / src_w))

    resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)

    left = (new_w - target_w) // 2
    top = (new_h - target_h) // 2
    right = left + target_w
    bottom = top + target_h

    return resized.crop((left, top, right, bottom))

def apply_filter(img: Image.Image, filter_name: str) -> Image.Image:
    """Applies a named photo filter to a PIL RGBA image."""
    if not filter_name or filter_name == "Original":
        return img

    rgb = img.convert("RGB")

    if filter_name == "B&W Classic":
        gray = ImageOps.grayscale(rgb)
        enhancer = ImageEnhance.Contrast(gray)
        enhanced = enhancer.enhance(1.2)
        return enhanced.convert("RGBA")

    elif filter_name == "Crisp Vivid":
        color_enhancer = ImageEnhance.Color(rgb)
        vivid = color_enhancer.enhance(1.35)
        contrast_enhancer = ImageEnhance.Contrast(vivid)
        crisp = contrast_enhancer.enhance(1.15)
        sharp_enhancer = ImageEnhance.Sharpness(crisp)
        return sharp_enhancer.enhance(1.1).convert("RGBA")

    elif filter_name == "Warm Vintage":
        r, g, b = rgb.split()
        r = r.point(lambda i: min(255, int(i * 1.12 + 10)))
        g = g.point(lambda i: min(255, int(i * 1.02 + 5)))
        b = b.point(lambda i: max(0, int(i * 0.88 - 5)))
        tinted = Image.merge("RGB", (r, g, b))
        enhancer = ImageEnhance.Contrast(tinted)
        return enhancer.enhance(0.95).convert("RGBA")

    elif filter_name == "Sepia Tone":
        gray = ImageOps.grayscale(rgb)
        r = gray.point(lambda i: min(255, int(i * 1.15 + 20)))
        g = gray.point(lambda i: min(255, int(i * 0.95 + 10)))
        b = gray.point(lambda i: max(0, int(i * 0.75 - 10)))
        sepia = Image.merge("RGB", (r, g, b))
        return sepia.convert("RGBA")

    elif filter_name == "Cool Slate":
        r, g, b = rgb.split()
        r = r.point(lambda i: max(0, int(i * 0.90 - 5)))
        g = g.point(lambda i: min(255, int(i * 1.02)))
        b = b.point(lambda i: min(255, int(i * 1.15 + 15)))
        cool = Image.merge("RGB", (r, g, b))
        enhancer = ImageEnhance.Contrast(cool)
        return enhancer.enhance(1.1).convert("RGBA")

    return img

def add_footer_text(
    canvas: Image.Image,
    text: str,
    font_size: int = 32,
    color: Tuple[int, int, int, int] = (60, 60, 60, 255),
    y_position: int = 1560
) -> Image.Image:
    """Draws centered footer text onto the strip canvas."""
    if not text or not text.strip():
        return canvas

    draw = ImageDraw.Draw(canvas)
    
    font = None
    font_candidates = [
        "C:\\Windows\\Fonts\\segoeui.ttf",
        "C:\\Windows\\Fonts\\arial.ttf",
        "C:\\Windows\\Fonts\\calibri.ttf",
        "segoeui.ttf",
        "arial.ttf"
    ]
    for font_path in font_candidates:
        if os.path.exists(font_path):
            try:
                font = ImageFont.truetype(font_path, font_size)
                break
            except Exception:
                pass

    if font is None:
        try:
            font = ImageFont.load_default()
        except Exception:
            font = None

    if font:
        bbox = draw.textbbox((0, 0), text.strip(), font=font)
        text_w = bbox[2] - bbox[0]
        text_h = bbox[3] - bbox[1]
    else:
        text_w = len(text.strip()) * 10
        text_h = font_size

    canvas_w, _ = canvas.size
    x_pos = (canvas_w - text_w) // 2

    draw.text((x_pos, y_position), text.strip(), fill=color, font=font)
    return canvas
