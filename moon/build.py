import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
W, H, D = 1280, 520, 400
BG = (0, 0, 0)
src = sorted(Path("src").glob("*.jpg"), key=lambda p: int(p.stem))
font = ImageFont.truetype("isans.ttf", 34); font.set_variation_by_axes([500, 100])
small = ImageFont.truetype("isans.ttf", 21); small.set_variation_by_axes([400, 100])
def frame(p):
    m = np.asarray(Image.open(p).convert("L"), "f4")
    m = np.clip((m - 5) / 250, 0, 1) ** .92
    m = Image.fromarray((m * 255).astype("u1")).resize((D, D), Image.LANCZOS)
    im = Image.new("RGB", (W, H), BG)
    im.paste(Image.merge("RGB", (m, m, m)), (W - D - 96, (H - D) // 2))
    d = ImageDraw.Draw(im)
    d.text((72, H - 104), "afk.lua", (242, 242, 240), font, anchor="ls")
    d.text((72, H - 70), "Scripts and interfaces for roleplay servers", (138, 138, 138), small, anchor="ls")
    return im
if sys.argv[1] == "test":
    s = Image.new("RGB", (W * 2 + 20, H * 3 + 40), "#555")
    for k, i in enumerate((0, 40, 62, 90, 119, 190)): s.paste(frame(src[i]), (k % 2 * (W + 20), k // 2 * (H + 20)))
    s.resize((s.width * 3 // 4, s.height * 3 // 4)).save("sheet.png")
else:
    f = [frame(p) for p in src]
    n = 14
    for i in range(n): f[-n + i] = Image.blend(f[-n + i], f[0], (i + 1) / (n + 1))
    f = f[42:] + f[:42]
    f[0].save("lua.webp", save_all=True, append_images=f[1:], duration=60, loop=0, quality=82, method=6)
