"""Wide, annotated crop of the Pale Blue Dot (NASA/JPL-Caltech, PIA23645, 2020 reprocessing) for /voyager-story.

Crops a 16:8 band around Earth and draws a thin circle so readers can find the one bright pixel.
Only cropping, resizing and the circle are applied; the credit on the page notes the annotation.

    python scripts/make_pale_blue_dot_figure.py  ->  Images/pale_blue_dot_story.jpg (2000x1000)
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
src = Image.open(ROOT / "Images" / "PIA23645.jpg").convert("RGB")
W, H = src.size

# Locate Earth: the brightest small spot inside the sunbeam region (middle band of the frame).
arr = np.asarray(src.convert("L"), dtype=np.float32)
band = arr[int(0.35 * H):int(0.70 * H), int(0.45 * W):int(0.75 * W)]
y, x = np.unravel_index(np.argmax(band), band.shape)
ex, ey = x + int(0.45 * W), y + int(0.35 * H)

crop_w = int(0.80 * W)
crop_h = crop_w // 2
left = min(max(ex - int(0.62 * crop_w), 0), W - crop_w)
top = min(max(ey - crop_h // 2, 0), H - crop_h)
img = src.crop((left, top, left + crop_w, top + crop_h)).resize((2000, 1000), Image.LANCZOS)

scale = 2000 / crop_w
cx, cy = (ex - left) * scale, (ey - top) * scale
d = ImageDraw.Draw(img)
r = 34
d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(128, 229, 220), width=3)

out = ROOT / "Images" / "pale_blue_dot_story.jpg"
img.save(out, quality=86, optimize=True, progressive=True)
print(out, out.stat().st_size // 1024, "KB", "earth at", round(cx), round(cy))
