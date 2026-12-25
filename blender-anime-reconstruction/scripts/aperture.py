"""Opening rings for an existing hole. Inputs x,v,depth. See references/aperture.md."""
import numpy as np


def lips(t, side, skin, *, cx, cv, half, lift, bend, upper, lower, power, retreat):
    """side -1 upper, +1 lower. Positive lift raises the corners."""
    t, side = np.broadcast_arrays(np.asarray(t,float), np.asarray(side,float))
    if not (np.isfinite([cx,cv,half,lift,bend,upper,lower,power,retreat]).all()
            and half>0 and power>1 and bend>0 and min(upper,lower,retreat)>=0
            and (np.abs(t)<=1).all() and (np.abs(side)==1).all()):
        raise ValueError("invalid lip controls")
    x = cx + t*half
    line = cv - lift*np.abs(t)**bend
    q = np.maximum(0.,1-np.abs(t)**power)**(1/power)
    v = line + np.where(side>0,lower,-upper)*q
    d = skin(x,line)-np.where(side>0,lower*retreat*q,0.)
    return np.stack((x,v,d),axis=-1)


def patch(outer, rim, skin, *, steps, walls, poses, lid_power=None):
    """Map one outer loop to corresponding rim samples. Each pose is
    (posed outer XYZ, posed rim XYZ) in x,v,depth. First loop reuses shell vertices.
    Return local vertex arrays, faces, first wall face index.
    """
    outer, rim = np.asarray(outer,float), np.asarray(rim,float)
    steps, walls = np.asarray(steps,float), np.asarray(walls,float)
    if outer.ndim!=2 or outer.shape[1]!=3 or len(outer)<3 or rim.shape!=outer.shape:
        raise ValueError("matching Nx3 loops required")
    if (steps.ndim!=1 or walls.ndim!=1 or not steps.size or not walls.size or steps[-1]!=1
        or any(not np.isfinite(s).all() or not (np.diff(np.r_[0.,s])>0).all() for s in (steps,walls))):
        raise ValueError("need increasing positive steps ending at 1, positive increasing wall depths")
    if lid_power is not None and not (np.isfinite(lid_power) and lid_power>0):
        raise ValueError("invalid lid power")
    if "Basis" in poses:
        raise ValueError("Basis is reserved")
    n = len(outer)
    s = np.r_[0.,steps][:,None,None]
    base = outer + s*(rim-outer)
    def project(a):
        a[1:-1,:,2] = skin(a[1:-1,:,0],a[1:-1,:,1])
    if len(steps)>1:
        project(base)
    base[0], base[-1] = outer,rim
    # Quad order in Blender: screen-clockwise outer ring needs reversed faces.
    def cells(a):
        left,right = a[:-1,:,:2], a[1:,:,:2]
        return np.stack((left,np.roll(left,-1,1),np.roll(right,-1,1),right),2)
    def turns(a):
        c = cells(a)
        d = np.roll(c,-1,2)-c
        e = np.roll(d,-1,2)
        return d[...,0]*e[...,1]-d[...,1]*e[...,0]
    sign = np.sign(turns(base).sum())
    valid = np.ones((len(steps),n,2), bool)
    result = {}
    for key,(a,b) in {"Basis":(outer,rim),**poses}.items():
        a,b = np.asarray(a,float),np.asarray(b,float)
        if a.shape!=outer.shape or b.shape!=rim.shape:
            raise ValueError(f"{key}: pose indexing mismatch")
        q = base + (1-s)*(a-outer) + (s if lid_power is None else s**lid_power)*(b-rim)
        if lid_power is not None and len(steps)>1:
            project(q)
        q[0],q[-1] = a,b
        # At a closed corner three consecutive vertices can be collinear.
        # Use only a diagonal that gives two positive triangles in every pose.
        areas = turns(q)*sign
        tol = 1e-12*np.max(np.abs(areas),axis=2,keepdims=True)
        valid &= ((areas>tol).reshape(len(steps),n,2,2)).all(axis=2)
        if not np.isfinite(q).all() or (areas < -tol).any() or not valid.any(axis=2).all():
            raise ValueError(f"{key}: invalid or folded cells, check loop pairing, spacing or outer extent")
        inside = np.broadcast_to(b,(len(walls),n,3)).copy()
        inside[:,:,2] -= walls[:,None]
        result[key] = np.concatenate((q,inside)).reshape(-1,3)
    faces = []
    for j in range(len(steps)+len(walls)):
        if j==len(steps):
            wall_start = len(faces)
        for i in range(n):
            a,b = j*n+i, j*n+(i+1)%n
            face = (a,b,b+n,a+n)
            cells_out = [face]
            if j<len(steps) and not valid[j,i].all():
                if not valid[j,i,0]:
                    face = face[1:]+face[:1]
                cells_out = [face[:3],(face[0],face[2],face[3])]
            faces.extend(f[::-1] if sign>0 else f for f in cells_out)
    return result, faces, wall_start


def triangles(faces):
    """Split the patch's skin faces consistently before sampling or exporting."""
    return np.asarray([(f[0],f[i],f[i+1]) for f in faces for i in range(1,len(f)-1)],dtype=int)


def morph_minimum(start, end, triangles):
    """Worst signed (x,v) area relative to each triangle's own starting area.

    Vertices travel linearly over 0 <= t <= 1. A ratio <= 1e-12 fails.
    Invalid input or zero starting area raises ValueError.
    """
    if np.iscomplexobj(start) or np.iscomplexobj(end):
        raise ValueError("real coordinates required")
    start, end = np.asarray(start, float), np.asarray(end, float)
    tri = np.asarray(triangles)
    if (start.ndim != 2 or start.shape[1] != 3 or end.shape != start.shape
            or not np.isfinite(start).all() or not np.isfinite(end).all()):
        raise ValueError("matching finite Nx3 poses required")
    if (tri.ndim != 2 or tri.shape[1] != 3 or not len(tri) or tri.dtype.kind not in 'iu'
            or tri.min() < 0 or tri.max() >= len(start)):
        raise ValueError("supply nonempty local integer triangles")

    def det(u, v):
        return u[:,0]*v[:,1] - u[:,1]*v[:,0]

    # Scale each edge by the same power of two in both poses. This cancels
    # in the ratio and keeps tiny or large meshes in range for determinants.
    with np.errstate(over="ignore", invalid="ignore"):
        p = np.stack((start[tri,:2], end[tri,:2]))
        edges = p[:,:,1:] - p[:,:,:1]
    if not np.isfinite(edges).all():
        raise ValueError("edge coordinates out of range")
    exponent = np.frexp(np.max(np.abs(edges), axis=(0,3), keepdims=True))[1]
    (u,v), (w,z) = np.ldexp(edges, -exponent).transpose(0,2,1,3)
    initial = det(u,v)
    if (initial == 0).any():
        i = np.flatnonzero(initial == 0)[0]
        raise ValueError(f"triangle {i}: degenerate starting projection")

    # After correcting for winding, A(t) = |initial| + b*t + c*t*t.
    # Only a convex quadratic can have a strict interior minimum.
    sign = np.sign(initial)
    du, dv = w-u, z-v
    b = sign * (det(du,v) + det(u,dv))
    c = sign * det(du,dv)
    inside = (b < 0) & (b > -2*c)
    t = np.divide(-b, 2*c, out=np.zeros_like(b), where=inside)
    # Evaluate determinants directly, including the end pose, to avoid
    # subtracting nearly equal polynomial terms at a collapse.
    s = t[:,None]
    middle = sign * det((1-s)*u + s*w, (1-s)*v + s*z)
    last = sign * det(w,z)
    at_end = last < middle
    with np.errstate(over="ignore"):
        ratio = np.minimum(middle, last) / np.abs(initial)
    if not np.isfinite(ratio).all():
        raise ValueError("area ratio out of range")
    i = int(np.argmin(ratio))
    return dict(ok=bool(ratio[i] > 1e-12), triangle=i, indices=tri[i].tolist(),
                t=1.0 if at_end[i] else float(t[i]), min_ratio=float(ratio[i]))


def morph_transitions(poses, triangles, pairs=None):
    """Check every unordered pair of absolute poses, or only specified routes.

    Include the reference pose in poses. The worst area ratio depends on which
    endpoint comes first. This checks linear interpolation, not additive mixing.
    """
    from itertools import combinations

    if (not isinstance(poses, dict) or len(poses) < 2
            or not all(isinstance(k, str) and k for k in poses)):
        raise ValueError("provide at least two named absolute poses")
    if pairs is None:
        pairs = combinations(poses, 2)
    result = []
    for pair in pairs:
        if (not isinstance(pair, (list, tuple)) or len(pair) != 2
                or not all(isinstance(k, str) and k in poses for k in pair)
                or pair[0] == pair[1]):
            raise ValueError(f"invalid transition {pair!r}")
        a, b = pair
        try:
            row = morph_minimum(poses[a], poses[b], triangles)
        except ValueError as exc:
            raise ValueError(f"{a} -> {b}: {exc}") from exc
        result.append(dict(start=a, end=b, **row))
    if not result:
        raise ValueError("supply at least one transition")
    return result


def on_skin(vertices, triangles):
    """Return depth(x,v) on deformed front skin. Do not include walls or rear faces."""
    tri = np.asarray(triangles)
    verts = np.asarray(vertices,float)
    if (tri.ndim!=2 or tri.shape[1]!=3 or not len(tri) or tri.dtype.kind not in 'iu'
        or verts.ndim!=2 or verts.shape[1]!=3 or not np.isfinite(verts).all()
        or tri.min()<0 or tri.max()>=len(verts)):
        raise ValueError("supply local triangles on Nx3 skin")
    a,b,c = verts[tri].transpose(1,2,0)
    u,v = b-a,c-a
    det = u[0]*v[1]-u[1]*v[0]
    if (det==0).any():
        raise ValueError("edge-on or degenerate skin triangle")
    def sample(x,y):
        x,y = np.broadcast_arrays(np.asarray(x,float), np.asarray(y,float))
        out = np.empty(x.size)
        for start in range(0,x.size,128):
            k = slice(start,start+128)
            dx,dy = x.ravel()[k,None]-a[0], y.ravel()[k,None]-a[1]
            r,t = (dx*v[1]-dy*v[0])/det, (dy*u[0]-dx*u[1])/det
            z = np.where((r>=-1e-9)&(t>=-1e-9)&(r+t<=1+1e-9), a[2]+r*u[2]+t*v[2], -np.inf)
            out[k] = z.max(1)
        if not np.isfinite(out).all():
            raise ValueError("stroke leaves supplied skin, split it or use rim depth")
        return out.reshape(x.shape)
    return sample
