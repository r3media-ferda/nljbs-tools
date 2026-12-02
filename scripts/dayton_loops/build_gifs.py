# Builds 4:5 looping feed MP4s (+ GIF previews) from still sequences.
import os, subprocess, tempfile, static_ffmpeg
from PIL import Image, ImageOps
static_ffmpeg.add_paths(weak=True)
R = "/Volumes/Extreme SSD/R3 Media/Dayton Market/2026/11.NOV/Visit 2 nov 20/EDITED/"
OUT = os.path.expanduser("~/r3-work/dayton/2026-11-20/gifs")
W, H = 1080, 1350
GIFS = {  # name: (frames, seconds per frame)
  "AI_SOCK_SWAP": (["allinspired11.20-13", "allinspired11.20-14", "allinspired11.20-15"], 0.5, 0.15),
  "GH_HATS": (["GREENHUMMINGBIRD11.20-10", "GREENHUMMINGBIRD11.20-11", "GREENHUMMINGBIRD11.20-7"], 0.5),
  "NRL_MERRY": (["nrloft11.20-8", "nrloft11.20-9", "nrloft11.20-10", "nrloft11.20-7", "nrloft11.20-15",
                 "nrloft11.20-17", "nrloft11.20-18"], 0.5),
  "WARFELS_BAG": (["warfelschocolate11.20-4", "warfelschocolate11.20-5"], 0.6),
  "TTT_MOWER": (["TICTAC11.20", "TICTAC11.20-2", "TICTAC11.20-3"], 0.5),
  "KK_ORNAMENT": (["KAFFEE KLATSCH/11.20_KAFFEE-11", "KAFFEE KLATSCH/11.20_KAFFEE-12", "KAFFEE KLATSCH/11.20_KAFFEE-14"], 0.5),
}
def frame(p, cy=0.5):
    im = ImageOps.exif_transpose(Image.open(R + p + ".jpg")).convert("RGB")
    if im.width > im.height:  # landscape: fit on a blurred fill, never crop the product
        bg = ImageOps.fit(im, (W, H)).resize((W // 20, H // 20)).resize((W, H))
        fg = ImageOps.contain(im, (W, H)); bg.paste(fg, (0, (H - fg.height) // 2)); return bg
    return ImageOps.fit(im, (W, H), centering=(0.5, cy))
for name, (frames, dur, *cy) in GIFS.items():
    with tempfile.TemporaryDirectory() as t:
        lst = []
        for i, p in enumerate(frames):
            f = f"{t}/{i}.png"; frame(p, *cy).save(f); lst.append(f)
        loops = max(1, round(5 / (dur * len(lst))))  # about 5 s; IG loops it anyway
        with open(f"{t}/list.txt", "w") as fh:
            for _ in range(loops):
                for f in lst: fh.write(f"file '{f}'\nduration {dur}\n")
            fh.write(f"file '{lst[-1]}'\n")
        mp4 = f"{OUT}/{name}.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", f"{t}/list.txt",
                        "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-crf", "18", "-movflags", "+faststart", mp4], check=True)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mp4, "-vf",
                        "fps=10,scale=432:-1:flags=lanczos,split[a][b];[a]palettegen[p];[b][p]paletteuse",
                        f"{OUT}/{name}_preview.gif"], check=True)
        print(name, len(frames), "frames x", loops)
