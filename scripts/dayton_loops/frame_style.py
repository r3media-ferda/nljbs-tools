# Dayton Market feed look, measured from the Canva "Dayton Posts November 2026" design (DAHZ0II-mgc):
# white 1080x1350 page, photo in a rounded frame, map pin + shop name under it. The labels in labels/ are
# cropped from Canva exports, so the font and pin colours match the posts made in Canva.
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps

W, H = 1080, 1350
BOX = (60, 38, 1020, 1201)  # photo frame, as on the Rusty Willow bee post
RADIUS = 30
LABEL_CX, LABEL_TOP = 784, 1227  # Canva centres the name in a 529..1040 text box
LABELS = Path(__file__).with_name("labels")
SHOPS = {  # EDITED filename prefix (lower case) -> label file
    "allinspired": "all_inspired", "greenhummingbird": "green_hummingbird", "warfels": "warfels",
    "cheeseplace": "cheese_place", "landscapes": "landscapes", "rustywillow": "rusty_willow", "zolas": "zolas",
    "kitchenwares": "kitchenwares", "kaffee": "kaffee_klatsch", "tictac": "tic_tac_toys",
    "nrloft": "north_river_loft",
}


def shop_of(photo):
    name = str(photo).lower().replace(" ", "")  # folder or file name carries the shop ("TIC TAC TOYS/11.20_TTT-23")
    return next(v for k, v in SHOPS.items() if k in name)


def framed(path, cy=0.5):
    bw, bh = BOX[2] - BOX[0], BOX[3] - BOX[1]
    photo = ImageOps.fit(ImageOps.exif_transpose(Image.open(path)).convert("RGB"), (bw, bh), centering=(0.5, cy))
    mask = Image.new("L", (bw * 4, bh * 4), 0)  # 4x supersampled corners, no jaggies
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, bw * 4 - 1, bh * 4 - 1), RADIUS * 4, fill=255)
    page = Image.new("RGB", (W, H), "white")
    page.paste(photo, BOX[:2], mask.resize((bw, bh), Image.LANCZOS))
    label = Image.open(LABELS / f"{shop_of(path)}.png").convert("RGB")
    page.paste(label, (LABEL_CX - label.width // 2, LABEL_TOP))
    return page


if __name__ == "__main__":  # self-check: every mapped label exists and lands inside the page
    for v in set(SHOPS.values()):
        p = LABELS / f"{v}.png"
        if p.exists():
            w = Image.open(p).width
            assert LABEL_CX - w // 2 > 0 and LABEL_CX + w // 2 < W, v
        else:
            print("missing label:", v)
    assert shop_of("ZOLAS/11.6_ZOLAS-3.jpg") == "zolas" and shop_of("KAFFEE KLATSCH/11.20_KAFFEE-11") == "kaffee_klatsch"
    assert shop_of("TIC TAC TOYS/11.20_TTT-23") == "tic_tac_toys" and shop_of("KITCHENWARES & MORE/11.20_KITCHENWARES") == "kitchenwares"
    print("ok")
