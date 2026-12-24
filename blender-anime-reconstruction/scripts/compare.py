"""Compare registered orthographic projections at native resolution. No fit or resampling."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as ndi


def read(path):
    with Image.open(path) as im:
        if im.getexif().get(274, 1) != 1 or getattr(im, "n_frames", 1) != 1:
            raise ValueError(f"orient and split captures before measuring {path}")
        if im.mode not in ("1", "L", "RGB", "RGBA"):
            raise ValueError(f"supply 8-bit L/RGB/RGBA or binary images: {path}")
        im.load()
        return np.asarray(im)


def rect(arr, box):
    if box is None:
        return arr
    x, y, w, h = box
    if min(x, y) < 0 or min(w, h) < 1 or y + h > arr.shape[0] or x + w > arr.shape[1]:
        raise ValueError("crop or ROI out of bounds")
    return arr[y:y+h, x:x+w]


def load(path, crop, mask_file, black, key, alpha_min, normal):
    arr = read(path)
    rgb = None if arr.ndim == 2 else arr[:, :, :3].astype(float)
    if mask_file:
        raw = read(mask_file)
        if raw.ndim != 2 or raw.shape != arr.shape[:2]:
            raise ValueError("explicit mask must be single-channel, same whole-image dimensions")
        mask = raw if raw.dtype == bool else raw >= 128
    elif black is not None or key is not None:
        if rgb is None:
            raise ValueError("colour selection requires RGB or RGBA")
        if black is not None:
            if not 0 <= black <= 255:
                raise ValueError("invalid background threshold")
            mask = rgb.max(axis=-1) > black
        else:
            if not np.isfinite(key).all() or min(key) < 0 or max(key[:3]) > 255:
                raise ValueError("invalid background key")
            mask = np.linalg.norm(rgb - key[:3], axis=-1) > key[3]
        if arr.shape[2] == 4:
            mask &= arr[:, :, 3] >= alpha_min
    elif arr.ndim == 2:
        mask = arr if arr.dtype == bool else arr >= 128
    elif arr.shape[2] == 4:
        mask = arr[:, :, 3] >= alpha_min
        if np.all(mask):
            raise ValueError("opaque alpha, select background or supply a mask")
    else:
        raise ValueError(f"supply a mask or explicit background for {path}")
    mask = rect(mask, crop)
    if not mask.any():
        raise ValueError("empty foreground")
    if normal and rgb is None:
        raise ValueError("normal comparison needs colour")
    return mask, rect(rgb, crop) if normal else None


def coverage(a, b):
    common = int((a & b).sum())
    na, nb = int(a.sum()), int(b.sum())
    if min(na, nb) == 0:
        raise ValueError("empty region in one or both views")
    return dict(ref_px=na, test_px=nb, common_px=common, iou=common/(na+nb-common),
                ref_covered=common/na, test_covered=common/nb)


def contours(a, b):
    stats = coverage(a, b)
    u, v = [x ^ ndi.binary_erosion(x) for x in (a, b)]
    d1, d2 = ndi.distance_transform_edt(~v)[u], ndi.distance_transform_edt(~u)[v]
    d = np.r_[d1, d2]
    height = int(np.ptp(np.where(a)[0])) + 1
    stats.update(ref_height=height, edge_mean_px=float(d.mean()),
                 edge_median_px=float(np.median(d)), edge95_px=float(np.quantile(d, .95)),
                 edge95_over_ref_height=float(np.quantile(d, .95)/height),
                 ref_to_test95_px=float(np.quantile(d1, .95)),
                 test_to_ref95_px=float(np.quantile(d2, .95)))
    return stats


def unit(rgb, green):
    dat = rgb/127.5 - 1.0
    if green == "down":
        dat[:, :, 1] *= -1
    length = np.linalg.norm(dat, axis=2)
    return dat / np.maximum(length[..., None], 1e-12), length


def directions(a, b, x, y, options):
    gate = np.zeros_like(a)
    rect(gate, options.roi)[:] = True
    stats = coverage(a & gate, b & gate)
    n, ln = unit(x, options.ref_green)
    m, lm = unit(y, options.test_green)
    raw = a & b
    support = ndi.binary_erosion(raw, iterations=options.erode) if options.erode else raw
    usable = gate & support & (ln > .01) & (lm > .01)
    if not usable.any():
        raise ValueError("no usable normals in eroded common area")
    # Keep reversed pixels visible in the error. Silently culling these flatters a bad capture.
    dots = (n[usable]*m[usable]).sum(-1)
    deg = np.degrees(np.arccos(np.clip(dots, -1, 1)))
    stats.update(samples=int(deg.size), sampled_ref_fraction=float(deg.size/stats["ref_px"]),
                 eroded_or_invalid_px=int(stats["common_px"]-deg.size),
                 ref_len_mean=float(ln[usable].mean()), test_len_mean=float(lm[usable].mean()),
                 ref_negative_z=int((n[usable, 2] < 0).sum()),
                 test_negative_z=int((m[usable, 2] < 0).sum()),
                 median_deg=float(np.median(deg)), mean_deg=float(deg.mean()),
                 p95_deg=float(np.quantile(deg, .95)))
    return stats


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=["shape", "normal"])
    for tag in ("ref", "test"):
        p.add_argument(tag, type=Path)
        p.add_argument("--"+tag+"-crop", nargs=4, type=int, metavar=("X", "Y", "W", "H"))
        select = p.add_mutually_exclusive_group()
        select.add_argument("--"+tag+"-mask", type=Path)
        select.add_argument("--"+tag+"-black", type=int, help="retain max(R,G,B) > threshold")
        select.add_argument("--"+tag+"-key", type=float, nargs=4, metavar=("R", "G", "B", "RADIUS"))
        p.add_argument("--"+tag+"-green", choices=["up", "down"])
    p.add_argument("--alpha-min", type=int, default=128)
    p.add_argument("--erode", type=int, default=0)
    p.add_argument("--roi", type=int, nargs=4, metavar=("X", "Y", "W", "H"))
    p.add_argument("--out", type=Path, help="new JSON file, optional")
    p.add_argument("--masks", type=Path, help="picture of both masks: white both, red only reference, blue only test")
    a = p.parse_args()
    normal = a.mode == "normal"
    if normal and (not a.ref_green or not a.test_green):
        p.error("state both green-channel conventions")
    if not normal and (a.roi or a.erode or a.ref_green or a.test_green):
        p.error("ROI, erosion and green settings are only for normals")
    if a.erode < 0 or not 1 <= a.alpha_min <= 255:
        p.error("invalid erosion or alpha setting")
    try:
        args = vars(a)
        result = {"settings": {k: str(v) if isinstance(v, Path) else v for k, v in args.items() if k not in ("out", "masks")},
                  "sha256": {k: hashlib.sha256(v.read_bytes()).hexdigest() for k, v in args.items()
                             if k not in ("out", "masks") and isinstance(v, Path)}}
        values = []
        for k in ("ref", "test"):
            values.append(load(args[k], args[k+"_crop"], args[k+"_mask"], args[k+"_black"],
                               args[k+"_key"], a.alpha_min, normal))
        (u, x), (v, y) = values
        if u.shape != v.shape:
            raise ValueError("registered sizes differ, no implicit alignment")
        if a.masks:
            Image.fromarray(np.stack([u, u & v, v], -1).astype(np.uint8) * 255).save(a.masks)
        result["width_height"] = [u.shape[1], u.shape[0]]
        result["touches_frame"] = [bool(z[[0,-1], :].any() or z[:, [0,-1]].any()) for z in (u, v)]
        if normal:
            result["normal"] = directions(u, v, x, y, a)
        else:
            result["raw"] = contours(u, v)
            result["filled"] = contours(ndi.binary_fill_holes(u), ndi.binary_fill_holes(v))
        data = json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False)
        if a.out:
            with a.out.open("x", encoding="utf-8") as f:
                f.write(data + "\n")
        print(data)
    except (ValueError, OSError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
