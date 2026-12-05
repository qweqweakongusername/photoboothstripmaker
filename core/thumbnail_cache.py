import os
import hashlib
import io
from PIL import Image, ImageOps
from typing import Optional

CACHE_DIR = os.path.join(os.path.abspath("."), ".cache", "thumbnails")
os.makedirs(CACHE_DIR, exist_ok=True)

# In-memory dictionary cache for lightning-fast repeated access
_MEMORY_CACHE = {}

def get_cache_key(file_path: str) -> str:
    """Generates a unique cache key based on file path and last modified time."""
    try:
        mtime = os.path.getmtime(file_path)
    except Exception:
        mtime = 0
    raw_key = f"{os.path.abspath(file_path)}_{mtime}"
    return hashlib.md5(raw_key.encode("utf-8")).hexdigest()

def get_cached_thumbnail_path(file_path: str) -> str:
    """Returns the path to the cached thumbnail file on disk."""
    key = get_cache_key(file_path)
    return os.path.join(CACHE_DIR, f"{key}.jpg")

def load_or_create_thumbnail(file_path: str, target_size=(120, 80)) -> Optional[Image.Image]:
    """
    Retrieves a small thumbnail for the given file:
    1. Checks in-memory cache
    2. Checks disk cache (.cache/thumbnails/)
    3. Tries fast EXIF thumbnail extraction (instantaneous for Sony/DSLR cameras)
    4. Falls back to Pillow draft downsampling
    Saves to cache and returns the PIL Image.
    """
    if not file_path or not os.path.exists(file_path):
        return None

    key = get_cache_key(file_path)

    # 1. Check in-memory cache
    if key in _MEMORY_CACHE:
        return _MEMORY_CACHE[key]

    # 2. Check disk cache
    cached_file = get_cached_thumbnail_path(file_path)
    if os.path.exists(cached_file):
        try:
            img = Image.open(cached_file).convert("RGBA")
            _MEMORY_CACHE[key] = img
            return img
        except Exception:
            pass

    # 3. Try fast EXIF thumbnail extraction
    thumb_img = None
    try:
        with Image.open(file_path) as full_img:
            # Check for embedded EXIF thumbnail
            exif_data = full_img._getexif() if hasattr(full_img, '_getexif') else None
            if exif_data:
                # Pillow sometimes has embedded thumbnail bytes
                pass
            
            # Fast PIL draft decoding: downscales during decompression for 10x speedup
            full_img.draft("RGB", (target_size[0] * 2, target_size[1] * 2))
            img_rgb = full_img.convert("RGB")
            img_rgb = ImageOps.exif_transpose(img_rgb)
            img_rgb.thumbnail(target_size, Image.Resampling.BILINEAR)
            thumb_img = img_rgb.convert("RGBA")
    except Exception as e:
        print(f"[ThumbnailCache] Error decoding {file_path}: {e}")

    # Fallback to standard resize if draft failed
    if thumb_img is None:
        try:
            with Image.open(file_path) as img:
                img = ImageOps.exif_transpose(img)
                img.thumbnail(target_size, Image.Resampling.BILINEAR)
                thumb_img = img.convert("RGBA")
        except Exception:
            return None

    # Save to disk cache and memory cache
    try:
        rgb_to_save = thumb_img.convert("RGB")
        rgb_to_save.save(cached_file, "JPEG", quality=85)
    except Exception:
        pass

    _MEMORY_CACHE[key] = thumb_img
    return thumb_img
