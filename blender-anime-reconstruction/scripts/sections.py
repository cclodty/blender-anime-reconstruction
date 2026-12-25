"""Fit symmetric face sections and tilted eye planes. See references/sections.md.
Coordinates x right, v down, depth toward front. All lengths in one unit.
"""
import argparse
import json
from pathlib import Path
import numpy as np

FIELDS = "v half center front back ridge radius p".split()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def finite(*a):
    require(np.isfinite(a).all(), "expected finite values")


def depth(x, v, w, c, f, ridge, radius, p, fields):
    a = np.abs(x)
    t = np.minimum(a / w, 1.)
    base = c + (f - c) * np.maximum(0., 1 - t**p)**(1 / p)
    # Keep both centre and temple fixed under local offsets.
    extra = ridge * np.exp(-(a / radius)**2)
    for q in fields:
        u, rx = q["x"], q["rx"]
        weight = q["amp"] * np.exp(-((v - q["v"]) / q["rv"])**2)
        extra = extra + weight * (np.exp(-((a-u)/rx)**2) + np.exp(-((a+u)/rx)**2)
                                  - 2*np.exp(-(u/rx)**2) * np.exp(-(a/rx)**2))
    return base + extra * (1-t*t)**2


def surface(fit, x, v, *, rear=False):
    """Scalar or broadcast input. Deliberately refuse silent extrapolation."""
    x, v = np.broadcast_arrays(np.asarray(x, float), np.asarray(v, float))
    rows = fit["rows"]
    levels = [r["v"] for r in rows]
    require(((v >= levels[0]) & (v <= levels[-1])).all(), "v outside sections")
    w, c, f, b, h, radius, p = [np.interp(v, levels, [r[k] for r in rows]) for k in FIELDS[1:]]
    require((np.abs(x) <= w*(1+1e-12)).all(), "x outside skin")
    if rear:
        return c - (c-b)*np.sqrt(np.maximum(0., 1-(x/w)**2))
    return depth(x, v, w, c, f, h, radius, p, fit["fields"])


def basis(view):
    deg, scale, u = (float(view[k]) for k in ("yaw", "scale", "u0"))
    finite(deg, scale, u)
    require(0 < abs(deg) <= 90 and scale > 0, "need non-front yaw up to 90 and positive scale")
    a = np.radians(deg)
    return u, scale*np.cos(a), -scale*np.sin(a)


def loss(pred, targets):
    require(targets.keys() <= pred.keys(), "unknown view")
    cost = np.zeros_like(next(iter(pred.values())))
    for key, val in targets.items():
        finite(val)
        cost += (pred[key]-val)**2
    return cost


def report(pred, k, targets, check):
    require(not targets.keys() & check.keys(), "same observation used for fit and check")
    loss(pred, check)
    out = {}
    for name, a in pred.items():
        val = float(a[k])
        out[name] = dict(px=val, span_px=float(np.ptp(a)))
        for mode, obs in (("fit", targets), ("check", check)):
            if name in obs:
                out[name].update(mode=mode, error_px=val-obs[name])
    return out


def plane(eye, x, v):
    return eye["intercept"] - eye["slope"] * (np.abs(x)-abs(eye["cx"])) + eye["tilt"]*(np.asarray(v)-eye["cv"])


def eye_fit(fit, e, views):
    a = np.asarray(e["opening"], float)
    require(a.ndim == 2 and a.shape[1] == 3 and len(a) >= 2 and np.isfinite(a).all(), "opening needs x,upper,lower")
    cx, cv, gap, width, tilt = (e[k] for k in ("cx", "cv", "gap", "diameter", "tilt"))
    finite(cx, cv, gap, width, tilt)
    require(width > 0 and gap > 0 and abs(cx) > width/2, "invalid eye dimensions")
    require((np.diff(a[:,0]) > 0).all() and (a[:,0]*cx > 0).all()
            and (a[:,1] <= a[:,2]).all() and (a[:,1] < a[:,2]).any(), "check eye side or opening order")
    slopes = np.asarray(e["slopes"], float)
    require(slopes.ndim == 1 and slopes.size and np.isfinite(slopes).all()
            and (np.diff(slopes)>0).all(), "give increasing slopes")
    pred = {key: width*np.abs(b + d*(-np.sign(cx))*slopes) for key, (_,b,d) in views.items()}
    obs = e.get("width_px", {})
    require(len(slopes)==1 or obs, "supply observed widths or a single assumed slope")
    costs = loss(pred, obs)
    k = int(np.argmin(costs))
    x = np.unique(np.r_[a[:,0], np.linspace(a[0,0], a[-1,0], 161)])[:,None]
    top, bottom = (np.interp(x, a[:,0], col) for col in a.T[1:])
    v = top + (bottom-top)*np.linspace(0, 1, 33)
    eye = dict(cx=cx, cv=cv, tilt=tilt, slope=float(slopes[k]), intercept=0., diameter=width)
    delta = surface(fit, x, v) - plane(eye, x, v)
    eye.update(intercept=float(delta.min()-gap), min_gap=gap, max_gap=float(np.ptp(delta)+gap),
               assumed=len(slopes)==1, edge=len(slopes)>1 and k in (0,len(slopes)-1),
               tied=int(np.isclose(costs,costs[k]).sum())>1,
               widths=report(pred, k, obs, e.get("check_px", {})))
    return eye


def solve(data):
    views = {k:basis(v) for k,v in data["views"].items()}
    require(views and data["rows"], "empty views or rows")
    fields = data.get("fields", [])
    for q in fields:
        finite(*(q[k] for k in ("x","v","rx","rv","amp")))
        require(q["x"] > 0 and min(q["rx"],q["rv"]) > 0, "invalid local field")
    lo, hi, count = data["grid"]
    smooth = data.get("smooth", 0.)
    finite(lo,hi,smooth)
    require(1 < lo < hi and isinstance(count,int) and 2 <= count <= 1001 and smooth>=0, "invalid grid or smooth")
    grid = np.linspace(lo, hi, count)
    states, previous, last_v = [], None, -np.inf
    for r in data["rows"]:
        v,w,c,f,b = (r[k] for k in FIELDS[:5])
        h = r.get("ridge", 0.)
        radius = r["radius"] if h else w
        finite(v,w,c,f,b,h,radius)
        require(v>last_v and w>0 and b<c<f and radius>0, "check row order, half, back < center < front, radius")
        last_v = v
        obs = r.get("far_px", {})
        require(("p" in r) != bool(obs), "give measured far_px or a fixed p for each row")
        require(all(abs(data["views"][k]["yaw"])<90 for k in obs), "profile cannot constrain fullness")
        g = np.array([float(r["p"])]) if not obs else grid
        require(np.isfinite(g).all() and (g>1).all(), "p must exceed 1")
        x = w*np.sin(np.linspace(0, np.pi/2, 1025))
        z = depth(x, v, w,c,f,h,radius,g[:,None],fields)
        pred = {k:u+np.sign(d)*np.max(x*b1+z*abs(d),axis=1) for k,(u,b1,d) in views.items()}
        cost = loss(pred, obs)
        parent = None
        if previous is not None:
            trans = previous[None,:] + smooth*(g[:,None]-states[-1][0])**2
            parent = trans.argmin(1)
            cost += trans.min(1)
        previous = cost
        row = dict(zip(FIELDS[:-1], [v,w,c,f,b,h,radius]))
        rear = c - (c-b)*np.sqrt(np.maximum(0., 1-(x/w)**2))
        clearance = (z[:,:-1]-rear[:-1]).min(1)
        states.append((g,parent,row,pred,obs,r.get("check_px", {}),z.max(1)-(f+h),clearance))
    k = int(previous.argmin())
    rows = []
    for g,parent,row,pred,obs,check,overshoot,clear in reversed(states):
        require(clear[k]>0, "front crosses rear depth, inspect fields")
        row.update(p=float(g[k]), fixed=not bool(obs), edge=bool(obs) and k in (0,count-1),
                   profile_excess=float(overshoot[k]), columns=report(pred,k,obs,check))
        rows.append(row)
        if parent is not None:
            k = int(parent[k])
    fit = dict(rows=rows[::-1], fields=fields)
    fit["eyes"] = {name:eye_fit(fit,e,views) for name,e in data.get("eyes",{}).items()}
    return fit


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("plan", type=Path)
    cli.add_argument("out", type=Path)
    args = cli.parse_args()
    try:
        require(args.plan.resolve()!=args.out.resolve(), "choose a separate output")
        result = solve(json.loads(args.plan.read_text("utf-8-sig")))
        encoded = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)
        with args.out.open("x", encoding="utf-8") as stream:
            stream.write(encoded)
    except (KeyError, TypeError, ValueError, OSError) as exc:
        cli.error(str(exc))
