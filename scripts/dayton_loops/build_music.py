# Beat-timed 4:5 feed loops with holiday music. Frames change on the track's beats; exported at -14 LUFS.
import json, subprocess, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
exec(open(Path(__file__).with_name("build_gifs.py")).read().split("for name, (frames")[0])  # R, GIFS, frame()
from palefire import social
from nljbs import media
social.SPEC.update(width=1080, height=1350)  # feed 4:5, not the 9:16 Reels default
REPO = Path(__file__).resolve().parents[2] / "music"
LIB = Path("/Volumes/Extreme SSD/MUSIC LIBRARY/holiday")
DECK, GIFT = "Deck the Halls (Instrumental Version) - Jordin Sparks", "Gift-Wrapping Workshop - Arthur Benson"
LIST, HOME = ("Nothing on My Christmas List but You (Instrumental Version) - Mindme",
              "Everyone Wants Home For Christmas (Instrumental Version) - The Snowy Hill Singers")
PLAN = {  # name: (track, start s (snapped to a downbeat), beats per frame, total beats)
  "AI_SOCK_SWAP": (GIFT, 6.0, 1, 16),
  "GH_HATS":      (DECK, 16.0, 1, 16),
  "NRL_MERRY":    (LIST, 19.2, 1, 16),
  "WARFELS_BAG":  (HOME, 10.1, 2, 24),
  "TTT_MOWER":    (GIFT, 22.0, 1, 16),
  "KK_ORNAMENT":  (LIST, 34.6, 1, 16),
}
out = Path(OUT)  # the r3-work gifs folder, set in build_gifs.py
for name, (track, start, per, total) in PLAN.items():
    if sys.argv[1:] and name not in sys.argv[1:]:
        continue
    bj = json.load(open(REPO / f"beats/ES_{track}.beats.json"))
    t0 = min(bj["downbeats"], key=lambda d: abs(d - start))
    # fixed grid from the downbeat: the tracker adds false beats 0.08 s off the real ones (NRL hitch);
    # shortcut: assumes a steady tempo, fine for these library tracks, re-check if a track drifts
    beats = [t0 + k * 60 / bj["bpm"] for k in range(total + 1)]
    frames = GIFS[name][0]
    cy = GIFS[name][2:] if len(GIFS[name]) > 2 else ()
    with tempfile.TemporaryDirectory() as t:
        pngs = []
        for i, p in enumerate(frames):
            pngs.append(f"{t}/{i}.png"); frame(p, *cy).save(pngs[-1])
        with open(f"{t}/list.txt", "w") as fh:
            k = 0
            for j in range(0, total, per):
                fh.write(f"file '{pngs[k % len(pngs)]}'\nduration {beats[j + per] - beats[j]:.4f}\n"); k += 1
            fh.write(f"file '{pngs[(k - 1) % len(pngs)]}'\n")
        dur = beats[total] - beats[0]
        raw = f"{t}/raw.mp4"
        subprocess.run([media.FFMPEG, "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{t}/list.txt",
                        "-ss", f"{beats[0]:.3f}", "-t", f"{dur:.3f}", "-i", str(LIB / f"ES_{track}.mp3"),
                        "-map", "0:v", "-map", "1:a", "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-crf", "16",
                        "-af", f"afade=in:d=0.03,afade=out:st={dur - 0.6:.3f}:d=0.6", "-c:a", "pcm_s16le",
                        "-t", f"{dur:.3f}", "-f", "mov", raw], check=True)
        social._report(Path(raw), out / f"{name}_MUSIC.mp4")
    subprocess.run([media.FFMPEG, "-v", "error", "-y", "-i", str(out / f"{name}_MUSIC.mp4"), "-vf",
                    "scale=540:-2", "-c:v", "libx264", "-crf", "26", "-c:a", "aac", "-b:a", "96k",
                    str(out / f"{name}_MUSIC_preview.mp4")], check=True)
