# 4:5 feed carousel slides (1080x1350) from the EDITED stills, centre crop (checked by eye: no product or sign cut).
import os, sys
from PIL import Image, ImageOps
R = "/Volumes/Extreme SSD/R3 Media/Dayton Market/2026/11.NOV/Visit 2 nov 20/EDITED/"
OUT = os.path.expanduser("~/r3-work/dayton/2026-11-20/carousels")
CAROUSELS = {
    "CP_GIFT_BOXES": ["CHEESEPLACE11.20", "CHEESEPLACE11.20-5", "CHEESEPLACE11.20-2", "CHEESEPLACE11.20-3",
                      "CHEESEPLACE11.20-6", "CHEESEPLACE11.20-8"],
}
for name, photos in CAROUSELS.items():
    if sys.argv[1:] and name not in sys.argv[1:]:
        continue
    os.makedirs(f"{OUT}/{name}", exist_ok=True)
    for i, p in enumerate(photos, 1):
        im = ImageOps.fit(ImageOps.exif_transpose(Image.open(R + p + ".jpg")).convert("RGB"), (1080, 1350))
        im.save(f"{OUT}/{name}/{name}_{i:02d}.jpg", quality=92)
    print(name, len(photos), "slides")
