# 4:5 feed carousel slides (1080x1350) from the EDITED stills, centre crop (checked by eye: no product or sign cut).
import os, sys
from PIL import Image, ImageOps
R = "/Volumes/Extreme SSD/R3 Media/Dayton Market/2026/11.NOV/Visit 2 nov 20/EDITED/"
OUT = os.path.expanduser("~/r3-work/dayton/2026-11-20/carousels")
CAROUSELS = {
    "CP_GIFT_BOXES": ["CHEESEPLACE11.20", "CHEESEPLACE11.20-5", "CHEESEPLACE11.20-2", "CHEESEPLACE11.20-3",
                      "CHEESEPLACE11.20-6"],   # kettle corn slide cut (Avery)
    "STOCKING_STUFFERS": ["LANDSCAPESANDMINI11.20keychainphoto", ("allinspired11.20-15", 0.15), "warfelschocolate11.20",
                          "CHEESEPLACE11.20-16", "GREENHUMMINGBIRD11.20-2", "TIC TAC TOYS/11.20_TTT-23"],  # keychain cover (Avery)
    "SNOWMEN": ["RUSTYWILLOW11.20-7", "ZOLAS/11.6_ZOLAS-3", "warfelschocolate11.20-2", "CHEESEPLACE11.20-17",
                ("RUSTYWILLOW11.20-2", 0.6), "ZOLAS/11.6_ZOLAS"],
    "DECK_THE_HALLS": ["allinspired11.20-8", "ZOLAS/11.20_ZOLAS-8", ("ZOLAS/11.20_ZOLAS", 0.6), "allinspired11.20-4",
                       "RUSTYWILLOW11.20-8", "KITCHENWARES & MORE/11.20_KITCHENWARES", "ZOLAS/11.20_ZOLAS-12"],
}
for name, photos in CAROUSELS.items():
    if sys.argv[1:] and name not in sys.argv[1:]:
        continue
    os.makedirs(f"{OUT}/{name}", exist_ok=True)
    for i, p in enumerate(photos, 1):
        p, cy = p if isinstance(p, tuple) else (p, 0.5)  # cy: vertical crop centre (0.15 keeps the sock's tag)
        im = ImageOps.fit(ImageOps.exif_transpose(Image.open(R + p + ".jpg")).convert("RGB"), (1080, 1350),
                          centering=(0.5, cy))
        im.save(f"{OUT}/{name}/{name}_{i:02d}.jpg", quality=92)
    print(name, len(photos), "slides")
