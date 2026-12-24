"""Optional local orthographic depth correction on a registered, square-spaced grid.
NPZ inputs: base[H,W], normal[H,W,3] signed XYZ, confidence[H,W], optional lock[H,W].
Coordinates: columns right, rows down, depth towards camera. Image normals, not UV normals.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy import ndimage, sparse
from scipy.sparse.linalg import cg


def solve(base, normal, confidence, lock, *, green, step, limit, taper, bend, anchor, z_floor):
    if base.ndim != 2 or min(base.shape) < 3 or normal.shape != base.shape+(3,):
        raise ValueError("expected base[H,W], normal[H,W,3]")
    if confidence.shape != base.shape or lock.shape != base.shape:
        raise ValueError("misaligned confidence or lock")
    if not all(np.isfinite(x).all() for x in (base, normal, confidence, lock)):
        raise ValueError("supply finite values, use confidence=0 to exclude missing data")
    if np.abs(normal).max() > 1.001:
        raise ValueError("decode RGB to signed camera directions before use")
    if np.min(confidence) < 0 or np.max(confidence) > 1 or not np.isin(lock, [0, 1]).all():
        raise ValueError("confidence in [0,1], lock binary")
    if (green not in ("up", "down") or not 0 < z_floor < 1 or
        not np.isfinite([step, limit, taper, bend, anchor, z_floor]).all() or
        min(step, limit, anchor) <= 0 or min(bend, taper) < 0):
        raise ValueError("invalid fit options")
    length = np.linalg.norm(normal, axis=-1)
    nx, ny, nz = np.moveaxis(normal / np.maximum(length[:, :, None], 1e-12), -1, 0)
    valid = (confidence > 0) & (length > .01) & (nz > 0)
    # Pin the rim, landmarks and invalid regions exactly. Near tangencies get little weight.
    free = ndimage.binary_erosion(valid) & ~lock.astype(bool)
    if not free.any():
        raise ValueError("no free interior with positive z")
    cz = np.maximum(z_floor, nz)
    slopes = (-nx/cz, (ny if green == "up" else -ny)/cz)
    trust = confidence * np.maximum(0, nz)**2 * valid
    idx = np.arange(base.size).reshape(base.shape)
    edges = []
    for s, t, slope in [(idx[:, :-1], idx[:, 1:], slopes[0]),
                         (idx[:-1, :], idx[1:, :], slopes[1])]:
        keep = valid.ravel()[s] & valid.ravel()[t] & (free.ravel()[s] | free.ravel()[t])
        i, j = s[keep], t[keep]
        target = step*.5*(slope.ravel()[i]+slope.ravel()[j])
        residual = target - (base.ravel()[j]-base.ravel()[i])
        w = np.minimum(trust.ravel()[i], trust.ravel()[j])
        w /= np.hypot(1, residual / step)
        edges.append((i, j, residual, w))
    i, j, residual, w = (np.concatenate(v) for v in zip(*edges))
    # Solve only for displacement, not absolute surface. Endpoints outside free stay frozen.
    E = sparse.coo_matrix((np.tile([-1., 1.], i.size),
                           (np.repeat(np.arange(i.size), 2), np.column_stack((i, j)).ravel())),
                          shape=(i.size, base.size)).tocsr()[:, free.ravel()]
    L = E.T @ E
    A = E.T @ E.multiply(w[:, None]) + bend*(L.T @ L) + anchor*sparse.eye(L.shape[0])
    b = E.T @ (w*residual)
    correction, code = cg(A.tocsr(), b, rtol=1e-7, atol=0, maxiter=3000,
                          M=sparse.diags(1/A.diagonal()))
    if code or not np.isfinite(correction).all():
        raise ValueError("solver did not converge, try a smaller patch or increase anchor")
    fade = np.clip(ndimage.distance_transform_edt(free)/max(1, taper), 0, 1)
    fade = fade**2*(3-2*fade)
    delta = np.zeros_like(base, dtype=float)
    delta[free] = limit*np.tanh(correction/limit)*fade[free]
    def rms(values):
        return float(np.sqrt(np.average(values**2, weights=w)))
    report = dict(free_samples=int(free.sum()), total_samples=int(base.size),
                  peak_abs_change=float(np.max(np.abs(delta))),
                  weighted_edge_rms_before=rms(residual),
                  weighted_edge_rms_after=rms(residual - E @ delta[free]))
    return dict(delta=delta, fitted=base+delta, free=free, trust=trust), report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--green", choices=["up", "down"], required=True)
    p.add_argument("--step", type=float, required=True, help="grid pitch in depth units")
    p.add_argument("--limit", type=float, required=True, help="absolute displacement cap in those units")
    p.add_argument("--taper", type=float, default=3, help="fade width in cells")
    p.add_argument("--anchor", type=float, default=.002)
    p.add_argument("--bend", type=float, default=.6)
    p.add_argument("--z-floor", type=float, default=.4)
    a = p.parse_args()
    try:
        if a.output.suffix.lower() != ".npz":
            raise ValueError("save to a new .npz file")
        opts = {k:v for k, v in vars(a).items() if k not in ("input", "output")}
        with np.load(a.input, allow_pickle=False) as obj:
            base = obj["base"].astype(float)
            lock = obj["lock"] if "lock" in obj else np.zeros_like(base)
            data, stats = solve(base, obj["normal"].astype(float), obj["confidence"].astype(float),
                                lock, **opts)
        stats.update(settings=opts, source_sha256=hashlib.sha256(a.input.read_bytes()).hexdigest())
        report = json.dumps(stats, indent=2, allow_nan=False)
        with a.output.open("xb") as f:
            np.savez_compressed(f, **data, report=report)
        print(report)
    except (KeyError, ValueError, OSError, TypeError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
