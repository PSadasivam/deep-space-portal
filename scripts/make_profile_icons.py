"""Generate the header avatar and favicon set from the profile portrait.

Crops a tight head-and-shoulders square around the face, then writes:
  avatar-96.jpg          header bar icon (2x for a 36-48px circle)
  favicon.ico            16/32/48 px, circular with transparent corners
  favicon-32.png         modern browsers
  apple-touch-icon.png   180 px, full square (iOS applies its own mask)

Run from the repository root:  python scripts/make_profile_icons.py
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

IMAGES = Path(__file__).resolve().parents[1] / "Images"
src = ImageOps.exif_transpose(Image.open(IMAGES / "al-0135.JPG")).convert("RGB")
# Face center is ~(735, 640) in the 1680x2520 original; keep hair to collar.
size, cx, cy = 1000, 745, 700
face = src.crop((cx - size // 2, cy - size // 2, cx + size // 2, cy + size // 2))


def circle(img, px):
    img = img.resize((px * 4, px * 4), Image.LANCZOS)
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).ellipse((0, 0, img.width - 1, img.height - 1), fill=255)
    out = Image.new("RGBA", img.size, (0, 0, 0, 0))
    out.paste(img, (0, 0), mask)
    return out.resize((px, px), Image.LANCZOS)


face.resize((96, 96), Image.LANCZOS).save(IMAGES / "avatar-96.jpg", quality=88, optimize=True)
circle(face, 48).save(IMAGES / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48)])
circle(face, 32).save(IMAGES / "favicon-32.png", optimize=True)
face.resize((180, 180), Image.LANCZOS).save(IMAGES / "apple-touch-icon.png", optimize=True)
for name in ("avatar-96.jpg", "favicon.ico", "favicon-32.png", "apple-touch-icon.png"):
    print(name, (IMAGES / name).stat().st_size, "bytes")
