import os
from datetime import datetime
from PIL import Image, ImageDraw
from typing import List, Optional, Tuple, Union
from config.settings import (
    A4_WIDTH,
    A4_HEIGHT,
    STRIP_WIDTH,
    STRIP_HEIGHT,
    A4_GRID_COORDINATES,
    GUIDELINE_V1,
    GUIDELINE_V2,
    GUIDELINE_H1,
    A4_HISTORY_DIR
)

def draw_guidelines(canvas: Image.Image, style: str = "Solid Gray") -> Image.Image:
    """Draws cutting guidelines or crop marks onto the A4 canvas."""
    if style == "None / Borderless" or not style:
        return canvas

    draw = ImageDraw.Draw(canvas)
    line_color = (210, 215, 220, 255)  # Subtle light gray

    if style == "Solid Gray":
        # Vertical Guidelines
        draw.line([(GUIDELINE_V1, 0), (GUIDELINE_V1, A4_HEIGHT)], fill=line_color, width=2)
        draw.line([(GUIDELINE_V2, 0), (GUIDELINE_V2, A4_HEIGHT)], fill=line_color, width=2)
        # Horizontal Guideline
        draw.line([(0, GUIDELINE_H1), (A4_WIDTH, GUIDELINE_H1)], fill=line_color, width=2)

    elif style == "Dashed Lines":
        dash_len = 15
        gap_len = 10
        # Dashed Vertical 1
        for y in range(0, A4_HEIGHT, dash_len + gap_len):
            draw.line([(GUIDELINE_V1, y), (GUIDELINE_V1, min(y + dash_len, A4_HEIGHT))], fill=line_color, width=2)
        # Dashed Vertical 2
        for y in range(0, A4_HEIGHT, dash_len + gap_len):
            draw.line([(GUIDELINE_V2, y), (GUIDELINE_V2, min(y + dash_len, A4_HEIGHT))], fill=line_color, width=2)
        # Dashed Horizontal
        for x in range(0, A4_WIDTH, dash_len + gap_len):
            draw.line([(x, GUIDELINE_H1), (min(x + dash_len, A4_WIDTH), GUIDELINE_H1)], fill=line_color, width=2)

    elif style == "Corner Marks":
        mark_size = 20
        # Draw L-shaped corner tick marks at grid intersections and edges
        x_points = [0, 817, 831, 1648, 1662, 2480]
        y_points = [0, 1744, 1764, 3508]

        for x in x_points:
            # Top edge ticks
            draw.line([(x, 0), (x, mark_size)], fill=line_color, width=2)
            # Bottom edge ticks
            draw.line([(x, A4_HEIGHT - mark_size), (x, A4_HEIGHT)], fill=line_color, width=2)
            # Horizontal cutline ticks
            draw.line([(x, GUIDELINE_H1 - mark_size // 2), (x, GUIDELINE_H1 + mark_size // 2)], fill=line_color, width=2)

        for y in y_points:
            # Left edge ticks
            draw.line([(0, y), (mark_size, y)], fill=line_color, width=2)
            # Right edge ticks
            draw.line([(A4_WIDTH - mark_size, y), (A4_WIDTH, y)], fill=line_color, width=2)

    return canvas

def compile_a4_sheet(
    strip_sources: List[Optional[Union[str, Image.Image]]],
    guideline_style: str = "Solid Gray",
    output_filename: Optional[str] = None
) -> Tuple[Image.Image, Optional[str]]:
    """
    Compiles up to 6 photo strips into a 2480x3508 A4 Portrait layout.
    Applies cutting guidelines and saves the output to a4_history/.
    Returns (PIL Image, saved_filepath).
    """
    a4_canvas = Image.new("RGBA", (A4_WIDTH, A4_HEIGHT), (255, 255, 255, 255))

    # Paste up to 6 strips onto the 3x2 grid
    for i in range(min(6, len(strip_sources))):
        source = strip_sources[i]
        if source is None:
            continue
        try:
            if isinstance(source, str):
                if not os.path.exists(source):
                    continue
                strip_img = Image.open(source).convert("RGBA")
            else:
                strip_img = source.convert("RGBA")

            # Strict 817x1744 dimension check
            if strip_img.size != (STRIP_WIDTH, STRIP_HEIGHT):
                strip_img = strip_img.resize((STRIP_WIDTH, STRIP_HEIGHT), Image.Resampling.LANCZOS)

            x_pos, y_pos = A4_GRID_COORDINATES[i]
            a4_canvas.paste(strip_img, (x_pos, y_pos), strip_img)
        except Exception as e:
            print(f"[A4Compiler] Error pasting strip slot {i + 1}: {e}")

    # Draw cutting guidelines
    a4_canvas = draw_guidelines(a4_canvas, guideline_style)

    # Save to history
    os.makedirs(A4_HISTORY_DIR, exist_ok=True)
    if not output_filename:
        history_count = len(os.listdir(A4_HISTORY_DIR)) + 1
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_filename = f"print_ready_A4_{timestamp}_{history_count}.png"

    save_path = os.path.join(A4_HISTORY_DIR, output_filename)
    final_rgb = a4_canvas.convert("RGB")
    final_rgb.save(save_path, "JPEG", quality=100)

    return a4_canvas, save_path
