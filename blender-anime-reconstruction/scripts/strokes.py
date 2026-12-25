"""Face strokes from the current drawing. NumPy only. See references/strokes.md.

Guides (x right, v down) and depth (toward camera) share a unit and origin.
Grids have shape (along, across, 2). Keep their direction and sides across poses.
"""
import numpy as np


def _count(n):
    if not isinstance(n, (int, np.integer)) or n < 2:
        raise ValueError("need at least two samples per dimension")
    return int(n)


def sample(points, n):
    """Interpolate a smooth open guide, then invert its arc-length table."""
    n = _count(n)
    p = np.asarray(points, float)
    if p.ndim != 2 or p.shape[1] != 2 or len(p) < 2 or not np.isfinite(p).all():
        raise ValueError("expected two or more finite (x, v) points")
    diff = np.diff(p, axis=0)
    length = np.linalg.norm(diff, axis=1, keepdims=True)
    if np.any(length == 0):
        raise ValueError("consecutive guide points coincide")
    d = diff / length
    if np.any((d[:-1] * d[1:]).sum(axis=1) < -.96):
        raise ValueError("split at a reversal or add guide points")
    tangent = np.vstack((d[0], (d[:-1] + d[1:]) / 2, d[-1]))
    # Cubic Hermite interpolation with chord-length parameters.
    u = np.linspace(0, 1, max(16, 4*n // len(diff)), endpoint=False)[None, :, None]
    q = p[:-1, None] + diff[:, None] * (3 - 2*u) * u**2
    q += length[:, None] * u * (1-u) * (
        (1-u) * tangent[:-1, None] - u * tangent[1:, None])
    line = np.vstack((q.reshape(-1, 2), p[-1]))
    s = np.r_[0., np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    t = np.linspace(0, s[-1], n)
    return np.column_stack([np.interp(t, s, a) for a in line.T])


def band(edge_a, edge_b, *, n, m=3):
    """Two traced edges, both drawn in the same direction. Shared tips allowed."""
    a, b = sample(edge_a, n), sample(edge_b, n)
    u = np.linspace(0, 1, _count(m))[None, :, None]
    g = a[:, None] + u * (b - a)[:, None]
    g[:, -1] = b
    return g


def ribbon(line, width, *, n, m=3, anchor=.5):
    """Full width, scalar or values evenly spaced along arc length.

    anchor is the transverse fraction at which the guide sits, from edge A
    to B. B lies in direction (-dv, dx). Zero width is allowed at the tips.
    """
    p = sample(line, n)
    w = np.atleast_1d(np.asarray(width, float))
    if w.ndim != 1 or not len(w) or not np.isfinite(w).all() or np.any(w < 0):
        raise ValueError("expected finite nonnegative full widths")
    if np.any(w[1:-1] == 0) or not w.any() or not 0 <= anchor <= 1:
        raise ValueError("pinch only at endpoints and keep anchor in [0,1]")
    w = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(w)), w)
    d = np.gradient(p, axis=0)
    lengths = np.linalg.norm(d, axis=1, keepdims=True)
    if np.any(lengths == 0):
        raise ValueError("undefined tangent")
    normal = np.column_stack((-d[:, 1], d[:, 0])) / lengths
    u = np.linspace(0, 1, _count(m)) - anchor
    return p[:, None] + (normal * w[:, None])[:, None] * u[None, :, None]


def _grid(grid):
    g = np.asarray(grid, float)
    if g.ndim != 3 or g.shape[2] != 2 or min(g.shape[:2]) < 2 or not np.isfinite(g).all():
        raise ValueError("expected finite (n, m, 2) grid")
    return g


def at(grid, t, across):
    """Bilinear attachment on the logical grid, including collapsed tips."""
    g = _grid(grid)
    if not (0 <= t <= 1 and 0 <= across <= 1):
        raise ValueError("attachment coordinates must be in [0,1]")
    n, m = g.shape[:2]
    a, b = t*(n-1), across*(m-1)
    i, j = min(int(a), n-2), min(int(b), m-2)
    pair = g[i, j:j+2] * (1-(a-i)) + g[i+1, j:j+2] * (a-i)
    return pair[0] + (b-j) * (pair[1]-pair[0])


def mesh(grid, depth, *, offset=0):
    """Return Blender XYZ vertices and viewer-facing faces. Camera at -Y.

    depth(x, v) receives 1D arrays and returns one depth per vertex or a
    scalar. offset is a scalar toward the camera. A pinched row becomes one
    vertex and a fan of triangles. All other cells must be convex on screen.
    """
    g = _grid(grid)
    n, m = g.shape[:2]
    tips = (g == g[:, :1]).all(axis=(1, 2))
    if tips[1:-1].any() or tips.all():
        raise ValueError("split at an interior pinch or increase resolution")
    keep = np.ones((n, m), dtype=bool)
    keep[tips, 1:] = False
    ids = (keep.ravel().cumsum() - 1).reshape(n, m)
    xy = g[keep]
    faces = []
    orientation = None
    for i in range(n-1):
        for j in range(m-1):
            cell = (ids[i,j], ids[i+1,j], ids[i+1,j+1], ids[i,j+1])
            face = tuple(dict.fromkeys(map(int, cell)))
            p = xy[list(face)]
            d = np.roll(p, -1, axis=0) - p
            e = np.roll(d, -1, axis=0)
            area = d[:, 0]*e[:, 1] - d[:, 1]*e[:, 0]
            if orientation is None:
                orientation = np.sign(area[0])
            if not np.all(orientation * area > 0):
                raise ValueError(f"folded or degenerate stroke cell at row {i}, column {j}")
            faces.append(face if orientation < 0 else face[::-1])
    x, v = xy.T
    z = np.asarray(depth(x, v), float)
    if z.shape not in ((), x.shape) or np.ndim(offset) != 0:
        raise ValueError("expected scalar offset and scalar or per-vertex depth")
    z = np.broadcast_to(z + float(offset), x.shape)
    if not np.isfinite(z).all():
        raise ValueError("missing or invalid surface depth")
    return np.column_stack((x, -z, -v)), faces


def poses(grids, depths, *, offset=0):
    """Return key -> XYZ arrays and one shared face list for one stroke."""
    if not grids or grids.keys() != depths.keys():
        raise ValueError("supply a depth function for every pose")
    vertices = {}
    faces = None
    for key, grid in grids.items():
        g = _grid(grid)
        v, f = mesh(g, depths[key], offset=offset)
        if faces is None:
            shape, faces = g.shape, f
        if g.shape != shape or f != faces:
            raise ValueError(f"{key}: check resolution, winding and pinched ends")
        vertices[key] = v
    return vertices, faces
