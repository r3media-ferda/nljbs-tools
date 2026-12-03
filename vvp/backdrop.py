"""Match the backdrop across cameras in a VVP school job, leaving the person untouched.

    python -m vvp.backdrop <cropped_dir> <out_dir> [--reference FILE_OR_DIR ...]

Cameras are grouped by the 4-character file prefix. Each photo's backdrop (Apple Vision person
mask, inverted) is measured near the head, then corrected in linear light: one color fix per camera
(its median backdrop -> the reference color) and one brightness fix per photo (-> reference
brightness). Without --reference the target is the median backdrop of the whole job. Writes
matched JPEGs (EXIF kept, so the barcode in Copyright survives) and backdrop_report.csv.
"""
import argparse, collections, csv, os, subprocess, sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

HERE = Path(__file__).parent
BIN = Path.home() / 'r3-work' / 'vvp-bin' / 'personmask'
REC = np.array([0.2126, 0.7152, 0.0722])   # linear-light luminance weights
EXP_LIMIT = (0.6, 1.6)                     # per-photo brightness fix allowed range
BIG_COLOR = 0.25                           # camera color fix this far from 1.0 on any channel gets flagged


def to_lin(a):
    a = a / 255.0
    return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)


def to_srgb(a):
    a = np.clip(a, 0, 1)
    return np.where(a <= 0.0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - 0.055) * 255.0


def personmask(paths, mask_dir):
    """Write <mask_dir>/<stem>.png for each path (skips ones already there)."""
    src = HERE / 'personmask.swift'
    if not BIN.exists() or BIN.stat().st_mtime < src.stat().st_mtime:
        BIN.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(['swiftc', '-O', '-o', str(BIN), str(src)], check=True)
    mask_dir.mkdir(parents=True, exist_ok=True)
    todo = [str(p) for p in paths if not (mask_dir / (p.stem + '.png')).exists()]
    for i in range(0, len(todo), 100):
        subprocess.run([str(BIN), str(mask_dir), *todo[i:i + 100]])  # failures are reported per file and handled below


def load(path, mask_dir):
    """Image (linear float), soft backdrop weight (1 = backdrop), and the measuring region."""
    im = Image.open(path)
    img = to_lin(np.asarray(im.convert('RGB'), np.float32))
    h, w, _ = img.shape
    mp = mask_dir / (path.stem + '.png')
    person = cv2.resize(np.asarray(Image.open(mp), np.float32) / 255, (w, h)) if mp.exists() else None
    if person is None:
        return im, img, None, None
    k = max(3, (w // 200) | 1)
    bg = 1 - cv2.GaussianBlur(person, (k, k), 0)                       # feathered edge for applying
    solid = cv2.erode((person < 0.05).astype(np.uint8), np.ones((k * 3, k * 3), np.uint8)) > 0  # clear of hair
    solid[int(h * 0.55):] = False                                      # judge the backdrop near the head
    return im, img, bg, solid


def measure(path, mask_dir):
    _, img, _, solid = load(path, mask_dir)
    if solid is None or solid.mean() < 0.02:
        return None
    return np.median(img[solid], axis=0)


def apply(img, bg, gain):
    return img * (1 + bg[..., None] * (gain - 1))


def lum(c):
    return float(c @ REC)


def pct(c):
    return np.round(to_srgb(np.asarray(c)) / 2.55, 1)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('src', type=Path)
    ap.add_argument('out', type=Path)
    ap.add_argument('--reference', type=Path, nargs='+', help='reference photo(s) or folder(s): the look to match')
    ap.add_argument('--work', type=Path, help='mask cache (default <out>/_masks)')
    ap.add_argument('--selftest', action='store_true')
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    # skip macOS "._" sidecar files that exFAT drives get next to every photo
    jpgs = lambda d: sorted(p for p in (d.iterdir() if d.is_dir() else [d])
                            if p.suffix.lower() in ('.jpg', '.jpeg') and not p.name.startswith('._'))
    photos = jpgs(a.src)
    refs = [p for r in a.reference or [] for p in jpgs(r)]
    mask_dir = a.work or a.out / '_masks'
    print(f'{len(photos)} photos, {len(refs)} reference(s); person masks -> {mask_dir}', flush=True)
    personmask(photos + refs, mask_dir)

    meds = {p: measure(p, mask_dir) for p in photos}
    ref_meds = [m for m in (measure(p, mask_dir) for p in refs) if m is not None]
    found = [m for m in meds.values() if m is not None]
    if not found:
        sys.exit('no backdrop found in any photo')
    target = np.median(ref_meds if ref_meds else found, axis=0)
    print(f'target backdrop RGB% {pct(target)}', flush=True)

    cams = collections.defaultdict(list)
    for p, m in meds.items():
        if m is not None:
            cams[p.name[:4]].append(m)
    color = {}
    for cam, ms in sorted(cams.items()):
        cm = np.median(ms, axis=0)
        color[cam] = (target / lum(target)) / (cm / lum(cm))
        flag = '  <- big color change, check this camera' if np.abs(color[cam] - 1).max() > BIG_COLOR else ''
        print(f'  {cam}: {len(ms)} photos, backdrop RGB% {pct(cm)}, color fix {np.round(color[cam], 3)}{flag}')

    a.out.mkdir(parents=True, exist_ok=True)
    rows = []
    for i, p in enumerate(photos, 1):
        im, img, bg, _ = load(p, mask_dir)
        m, note = meds[p], ''
        if m is None:
            gain, note = np.ones(3), 'no person or backdrop found: copied unchanged'
        else:
            exp = lum(target) / lum(m * color[p.name[:4]])
            if not EXP_LIMIT[0] <= exp <= EXP_LIMIT[1]:
                note = f'brightness fix {exp:.2f} clamped'
            gain = color[p.name[:4]] * float(np.clip(exp, *EXP_LIMIT))
            img = apply(img, bg, gain)
        out = Image.fromarray(np.round(to_srgb(img)).astype(np.uint8))
        out.save(a.out / p.name, quality=97, subsampling=0,
                 exif=im.info.get('exif', b''), icc_profile=im.info.get('icc_profile'), xmp=im.info.get('xmp', b''))
        rows.append(dict(file=p.name, camera=p.name[:4], before_rgb_pct=' '.join(map(str, pct(m))) if m is not None else '',
                         gain=' '.join(f'{g:.3f}' for g in gain), note=note))
        if i % 100 == 0:
            print(f'  {i}/{len(photos)}', flush=True)
    with open(a.out / 'backdrop_report.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    flagged = [r for r in rows if r['note']]
    print(f'done: {len(rows)} written to {a.out}, {len(flagged)} flagged in backdrop_report.csv')


def selftest():
    img = np.full((40, 40, 3), [0.02, 0.05, 0.20], np.float32)   # blue backdrop
    img[10:30, 10:30] = [0.30, 0.20, 0.15]                         # "person"
    bg = np.ones((40, 40), np.float32)
    bg[10:30, 10:30] = 0
    target = np.array([0.03, 0.06, 0.22])
    m = img[0, 0]
    color = (target / lum(target)) / (m / lum(m))
    gain = color * lum(target) / lum(m * color)
    out = apply(img, bg, gain)
    assert np.allclose(out[0, 0], target, atol=1e-4), out[0, 0]
    assert np.allclose(out[20, 20], img[20, 20]), 'person must stay untouched'
    assert np.allclose(to_lin(to_srgb(np.array([0.0, 0.1, 0.5, 1.0]))), [0.0, 0.1, 0.5, 1.0], atol=1e-6)
    print('selftest ok')


if __name__ == '__main__':
    main()
