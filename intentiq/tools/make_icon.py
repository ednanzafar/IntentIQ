"""Draws the IntentIQ icon (charcoal rounded tile + white diamond) into a multi-resolution .ico."""
from pathlib import Path
from PIL import Image, ImageDraw

S = 1024
img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.rounded_rectangle((0, 0, S - 1, S - 1), radius=int(S * 0.26), fill="#202329")
c, h = S / 2, S * 0.24
d.polygon([(c, c - h), (c + h, c), (c, c + h), (c - h, c)], fill="#FFFFFF")
out = Path(__file__).resolve().parents[1] / "build_windows" / "intentiq.ico"
img.save(out, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
print("wrote", out)
