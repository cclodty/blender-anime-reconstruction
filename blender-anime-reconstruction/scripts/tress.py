"""Sweep ONE artist-supplied hair guide. No character, scene, context or external files required.
Blender local XYZ, full width & thickness in scene units, absolute twist in degrees.
Use make() for geometry, link() inside Blender to create a new, unparented object.
"""
import numpy as np


def unit(v):
    n = np.linalg.norm(v, axis=-1, keepdims=True)
    if np.any(n < 1e-12):
        raise ValueError("zero tangent or direction")
    return v/n


def sample(g, count):
    centres = g[:, :3]
    ds = np.linalg.norm(np.diff(centres, axis=0), axis=1)
    if np.any(ds <= 1e-9):
        raise ValueError("consecutive guide points coincide")
    s = np.r_[0., np.cumsum(ds)]
    v = unit(np.diff(centres, axis=0))
    if np.any((v[:-1]*v[1:]).sum(1) < -.96):
        raise ValueError("add intermediate points around a reversal")
    slopes = np.vstack([v[0], (v[:-1]+v[1:])*.5, v[-1]])
    # Sample the cubic spine densely, then invert its length table.
    r = np.linspace(0, 1, max(13, int(4*count/len(ds))+1), endpoint=False)[None, :, None]
    c = centres[:-1, None, :]+(3*r**2-2*r**3)*(centres[1:]-centres[:-1])[:, None, :]
    c += ds[:, None, None]*(r*(1-r)**2*slopes[:-1, None, :]+r*r*(r-1)*slopes[1:, None, :])
    dense = np.vstack((c.reshape(-1, 3), centres[-1]))
    u = np.r_[(s[:-1, None]+ds[:, None]*r.reshape(1, -1)).ravel(), s[-1]]
    lengths = np.r_[0., np.cumsum(np.linalg.norm(np.diff(dense, axis=0), axis=1))]
    at = np.linspace(0, lengths[-1], count)
    p = np.array([np.interp(at, lengths, line) for line in dense.T]).T
    opt = [np.interp(np.interp(at, lengths, u), s, line) for line in g[:, 3:].T]
    return p, opt


def make(guide, outward, *, rings=32, sides=16, arch=.0, crest=.0, groove=.0):
    """Return (vertices, faces, face_corner_uv). Last width and thickness may both be zero."""
    g = np.asarray(guide, dtype=float)
    start = np.asarray(outward, dtype=float)
    if g.ndim != 2 or g.shape[1] != 6 or len(g)<2 or start.shape != (3,):
        raise ValueError("use [x,y,z,width,thickness,twist_degrees] and an outward XYZ vector")
    if not all(np.isfinite(a).all() for a in (g, start, [arch,crest,groove])):
        raise ValueError("finite values only")
    if not isinstance(rings, int) or not isinstance(sides, int) or rings < max(4, len(g)) or sides<6:
        raise ValueError("increase rings or sides")
    if not (0 <= arch <= .75 and abs(crest)<=.45 and 0 <= groove <= .22):
        raise ValueError("arch 0..0.75, crest -0.45..0.45, groove 0..0.22")
    if groove and sides<24:
        raise ValueError("use at least 24 sides with grooves")
    pointed = np.all(g[-1, 3:5] == 0)
    if np.any(g[:len(g)-int(pointed), 3:5]<=0):
        raise ValueError("positive sizes required except a single pointed end")
    p, (w, h, tw) = sample(g, rings)
    tangent = unit(np.gradient(p, axis=0))
    t0 = tangent[0]
    ref = unit(start)
    if abs(ref@t0) > .999:
        ref = np.eye(3)[np.argmin(np.abs(t0))]
    # Parallel transport, with artist twist applied only after frame propagation.
    axes = [unit(np.cross(ref, t0))]
    for prev, now in zip(tangent, tangent[1:]):
        dot = float(prev@now)
        if dot < -.95:
            raise ValueError("too sharp, increase sampling and curvature radius")
        k = np.cross(prev, now)
        old = axes[-1]
        rotated = old+np.cross(k,old)+np.cross(k,np.cross(k,old))/(1+dot)
        axes.append(unit(rotated-now*(rotated@now)))
    x = np.array(axes)
    y = np.cross(tangent, x)
    angle = np.radians(tw[:,None])
    x,y = x*np.cos(angle)+y*np.sin(angle), y*np.cos(angle)-x*np.sin(angle)
    theta = np.arange(sides)*2*np.pi/sides
    a,b = np.cos(theta),np.sin(theta)
    s = np.linspace(0,1,rings)[:,None]
    ridges = b*(.88+.12*np.abs(b))*(1+crest*a)
    folds = groove*np.sin(np.pi*s)**2*np.maximum(0,b)**2
    folds = folds*(.35+.65*np.cos(8*theta[None,:]+1.35*np.sin(4*s)))**2
    across = .5*w[:,None]*a
    rise = .5*h[:,None]*(ridges-folds)-.5*arch*w[:,None]*a*a
    pts = p[:,None,:]+x[:,None,:]*across[...,None]+y[:,None,:]*rise[...,None]
    rows = rings-int(pointed)
    verts = pts[:rows].reshape(-1,3).tolist()
    faces, uv = [], []
    for i in range(rows-1):
        v0,v1 = .8*i/(rings-1),.8*(i+1)/(rings-1)
        for j in range(sides):
            l=i*sides+j
            r=i*sides+(j+1)%sides
            u0,u1 = j/sides,(j+1)/sides
            faces.append((l,r,r+sides,l+sides))
            uv.append([(u0,v0),(u1,v0),(u1,v1),(u0,v1)])
    for end in (0,1):
        base = end*(rows-1)*sides
        if end and pointed:
            # Only a true point gets a fan. A coplanar fan can fold on an arched root.
            mid = len(verts)
            verts.append(p[-1].tolist())
            for j in range(sides):
                faces.append((base+j,base+(j+1)%sides,mid))
                uv.append([(j/sides,.8*(rows-1)/(rings-1)),((j+1)/sides,.8*(rows-1)/(rings-1)),
                           ((j+.5)/sides,.8)])
            continue
        # Pair upper/lower samples of equal transverse position, from one thin edge
        # to the other. Even rings have two shared endpoints, odd rings have one.
        # This triangulates a concave profile without bridging across the bend.
        center = np.array([.75 if end else .25, .9])
        outer = center+.085*np.column_stack((a if end else -a,b))
        for j in range(sides//2):
            strip = list(dict.fromkeys((j,j+1,(-j-1)%sides,(-j)%sides)))
            if not end:
                strip.reverse()
            faces.append(tuple(base+k for k in strip))
            uv.append(outer[strip].tolist())
    return verts, faces, uv


def link(name, geometry, collection=None):
    """Create the object only. No scene reset, saves, exports or material assumptions."""
    import bpy
    verts, faces, uv = geometry
    mesh = bpy.data.meshes.new(name)
    try:
        mesh.from_pydata(verts, [], faces)
        if mesh.validate(clean_customdata=False):
            raise ValueError("invalid topology")
        layer=mesh.uv_layers.new(name="FlowUV")
        coords=np.array([v for poly in uv for v in poly],dtype=np.float32).ravel()
        layer.data.foreach_set("uv",coords)
        mesh.polygons.foreach_set("use_smooth",np.ones(len(faces),dtype=bool))
        mesh.update()
        obj=bpy.data.objects.new(name,mesh)
        (collection if collection is not None else bpy.context.scene.collection).objects.link(obj)
    except Exception:
        bpy.data.meshes.remove(mesh,do_unlink=True)
        raise
    return obj
