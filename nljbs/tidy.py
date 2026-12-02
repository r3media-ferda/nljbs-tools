"""`nljbs tidy <edit.yaml> [--apply] [--purge]`: one obvious file per job in the recording folder.

Recording folder after tidy:
  camera / OBS / mic / .band originals        untouched (Premiere links to them)
  ShopTalk_..._R<NN>_SWITCHER_vN.xml           the ONLY switcher XML: open this one
  ShopTalk_..._R<NN>_SYNCED.xml                sync-only reference
  R<NN>_AUDIO/  R<NN>_PLATES/                  media the XML points at: never move or rename
  R<NN>_POST/                                  titles, description, thumbnails, reels, captions, schedule
  _to_delete/                                  superseded versions, emptied by --purge

Default prints the plan. --apply makes the moves (nothing deleted). --purge, run once the episode is edited AND
posted, permanently deletes _to_delete/ on the drive and the rebuildable caches in ~/nljbs-work/<rec>/.
"""
import os
import re
import shutil
from pathlib import Path

import yaml

LOCAL_CACHES = ["audio", "levels", "reels_tmp", "thumb", "frames", "obsck", "graded", "who"]   # all rebuildable


def _pair(p):
    """The file plus its macOS ._ sidecar, if any."""
    side = p.with_name("._" + p.name)
    return [p] + ([side] if side.exists() else [])


def _ver(p):
    m = re.search(r"_v(\d+)\.xml$", p.name)
    return int(m.group(1)) if m else 1


def plan(rec, rel):
    moves = []                                    # (src, dst)
    sw = sorted((p for p in rec.glob(f"*_R{rel}_SWITCHER*.xml") if not p.name.startswith("._")), key=_ver)
    for p in sw[:-1]:                             # keep the highest version only
        moves += [(q, rec / "_to_delete" / q.name) for q in _pair(p)]
    post = rec / f"R{rel}_POST"
    for pat in (f"R{rel}_THUMBNAIL*", f"R{rel}_TITLES*", f"R{rel}_YT_DESCRIPTION*", f"R{rel}_REELS"):
        for p in rec.glob(pat):
            moves += [(q, post / q.name) for q in _pair(p)]
    return (sw[-1] if sw else None), moves


def supersede(rec, rel):
    """Called after a switcher delivery: older switcher versions go to _to_delete so only the new one shows."""
    _, moves = plan(rec, rel)
    for src, dst in moves:
        if dst.parent.name != "_to_delete": continue
        if not src.exists(): continue
        dst.parent.mkdir(exist_ok=True)
        if dst.exists(): raise SystemExit(f"{dst} exists (never overwrite)")
        shutil.move(src, dst); print(f"  superseded -> _to_delete/{src.name}")


def size(p):
    if p.is_file(): return p.stat().st_size
    return sum(f.stat().st_size for f in p.rglob("*") if f.is_file())


def run(edit_yaml, apply=False, purge=False):
    E = yaml.safe_load(Path(edit_yaml).read_text())
    ep = yaml.safe_load(Path(os.path.expanduser(E["episode"])).read_text())
    rec, work, rel = Path(ep["recording_folder"]), Path(ep["work_dir"]), E["release"]
    current, moves = plan(rec, rel)
    print(f"R{rel}  {rec}")
    print(f"  current switcher: {current.name if current else 'none'}")
    for src, dst in moves:
        if not src.name.startswith("._"): print(f"  move  {src.name}  ->  {dst.parent.name}/")
    if not moves: print("  nothing to move")
    if apply:
        for src, dst in moves:
            if not src.exists(): continue          # a ._ sidecar macOS already carried along with its file
            dst.parent.mkdir(exist_ok=True)
            if dst.exists(): raise SystemExit(f"{dst} exists (never overwrite)")
            shutil.move(src, dst)
        print("  moves done")
    td = rec / "_to_delete"
    gone = [p for p in (td.iterdir() if td.exists() else []) if not p.name.startswith("._")]
    caches = [work / d for d in LOCAL_CACHES if (work / d).exists()]
    keep = {current.name} if current else set()
    caches += [p for p in work.glob(f"*_R{rel}_SWITCHER*.xml") if p.name not in keep]   # local drafts; drive has the current one
    caches += [p for p in work.glob("chk*") if p.is_dir()]
    caches += [p for p in (work / f"R{rel}_REELS", work / f"R{rel}_PLATES") if p.exists()]   # copies of what's on the drive
    print(f"  --purge would permanently delete ({sum(size(p) for p in gone + caches) / 1e9:.1f} GB):")
    for p in gone: print(f"    drive  _to_delete/{p.name}")
    for p in caches: print(f"    local  {p.relative_to(work.parent)}")
    if purge:
        for p in [q for p in gone for q in _pair(p)] + caches:
            shutil.rmtree(p) if p.is_dir() else p.unlink()
        print("  purged")
