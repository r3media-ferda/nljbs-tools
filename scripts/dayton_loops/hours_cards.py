# Holiday-hours story cards (1080x1920) in Oz's Canva card style: blurred shoot photo under a green tint,
# Rockwell Bold in red with a white edge, white Pacifico script, ornaments at the top, text 23-85% down.
import os
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps, ImageEnhance
R = "/Volumes/Extreme SSD/R3 Media/Dayton Market/2026/11.NOV/Visit 2 nov 20/EDITED/"
OUT = os.path.expanduser("~/r3-work/dayton/2026-11-20/stories")
W, H = 1080, 1920
SLAB = "/System/Library/Fonts/Supplemental/Rockwell.ttc"
SCRIPT = os.path.expanduser("~/Library/Fonts/Pacifico-Regular.ttf")
RED, GOLD, WHITE, GREEN = "#B3202A", "#D9A441", "#FFFFFF", (12, 52, 34)
CARDS = {  # date: (background photo, top script line)
    "2026-12-08": ("ZOLAS/11.20_ZOLAS-8.jpg", "Shop local this Christmas"),
    "2026-12-15": ("allinspired11.20-7.jpg", "Still shopping?"),
    "2026-12-22": ("KAFFEE KLATSCH/11.20_KAFFEE-13.jpg", "Last-minute gifts?"),
}

def slab(n): return ImageFont.truetype(SLAB, n, index=2)  # Rockwell Bold
def script(n): return ImageFont.truetype(SCRIPT, n)

def centered(d, y, text, font, fill, edge=None, ew=0):
    x = (W - d.textlength(text, font=font)) / 2
    d.text((x, y), text, font=font, fill=fill, stroke_width=ew, stroke_fill=edge)

def ornaments(d):
    for x, y, r, c in ((300, 300, 58, RED), (540, 380, 72, GOLD), (780, 300, 58, WHITE)):
        d.line((x, 0, x, y - r - 18), fill=GOLD, width=4)
        d.rectangle((x - 16, y - r - 22, x + 16, y - r + 4), fill="#C9C9C9")
        d.ellipse((x - r, y - r, x + r, y + r), fill=c)
        d.ellipse((x - r * 0.55, y - r * 0.6, x - r * 0.2, y - r * 0.25), fill=(255, 255, 255, 140))

for date, (photo, top) in CARDS.items():
    bg = ImageOps.fit(ImageOps.exif_transpose(Image.open(R + photo)).convert("RGB"), (W, H))
    bg = ImageEnhance.Brightness(bg.filter(ImageFilter.GaussianBlur(12))).enhance(0.62)
    im = Image.blend(bg, Image.new("RGB", (W, H), GREEN), 0.38).convert("RGBA")
    layer = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(layer)
    ornaments(d)
    centered(d, 455, top, script(80), WHITE, (0, 0, 0), 2)
    centered(d, 610, "HOLIDAY", slab(176), RED, WHITE, 8)
    centered(d, 800, "HOURS", slab(176), RED, WHITE, 8)
    centered(d, 1060, "TUESDAY–SATURDAY", slab(86), WHITE)
    centered(d, 1190, "9AM–6PM", slab(156), RED, WHITE, 8)
    centered(d, 1450, "at The Dayton Market", script(80), WHITE)
    im = Image.alpha_composite(im, layer).convert("RGB")
    im.save(f"{OUT}/HOURS_CARD_{date}.jpg", quality=92)
    print(date, photo)
