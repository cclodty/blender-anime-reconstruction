"""Read initial morph weights without opening Blender or playing an animation.
    python weights.py model.glb [more.glb ...]
The CLI expects neutral weights. For an intentional pose use inspect_weights
with an explicit per-key expectation and the same names in every mesh.
"""
import argparse
import json
import math
from pathlib import Path
import struct


def document(path):
    """Read the JSON chunk only. Geometry, external buffers and URIs are left alone."""
    path = Path(path)
    if path.suffix.lower() == ".gltf":
        return json.loads(path.read_text("utf-8-sig"))
    with path.open("rb") as stream:
        data = stream.read(20)
        if len(data) != 20:
            raise ValueError("truncated GLB header")
        magic, version, size, n, kind = struct.unpack("<4sIII4s", data)
        if (magic, version, kind) != (b"glTF", 2, b"JSON") or size != path.stat().st_size or n % 4 or n > size-20:
            raise ValueError("invalid GLB 2 header or JSON chunk")
        return json.loads(stream.read(n).decode("utf-8"))


def number(x):
    if type(x) not in (float, int) or not math.isfinite(x):
        raise ValueError("expected a finite numeric weight")
    return float(x)


def inspect_weights(doc, expected=None, tolerance=1e-6):
    """Return effective initial weights on instantiated meshes and any mismatches."""
    expected = {} if expected is None else expected
    if not isinstance(expected, dict) or number(tolerance) < 0:
        raise ValueError("expected a mapping and a nonnegative tolerance")
    expected = {k: number(v) for k, v in expected.items()}
    meshes = doc.get("meshes", [])
    checked, failures, seen = [], [], set()
    for i, node in enumerate(doc.get("nodes", [])):
        if "mesh" not in node:
            if "weights" in node:
                raise ValueError(f"node {i} has weights without a mesh")
            continue
        index = node["mesh"]
        if type(index) is not int or not 0 <= index < len(meshes):
            raise ValueError(f"bad mesh on node {i}")
        mesh = meshes[index]
        counts = {len(p.get("targets", [])) for p in mesh["primitives"]}
        if len(counts) != 1:
            raise ValueError(f"empty or inconsistent primitives on mesh {index}")
        n = counts.pop()
        values, source = [0.0] * n, "implicit"
        for part, obj in (("mesh", mesh), ("node", node)):
            if "weights" in obj:
                w = obj["weights"]
                if not isinstance(w, list) or len(w) != n:
                    raise ValueError(f"{part} weights on node {i} do not match target count {n}")
                values, source = list(map(number, w)), part
        if not n:
            continue
        label = node.get("name", mesh.get("name", ""))
        extras = mesh.get("extras")
        names = extras.get("targetNames") if isinstance(extras, dict) else None
        if names is None:
            names = [f"#{k}" for k in range(n)]
        if not isinstance(names, list) or len(names) != n or not all(isinstance(k,str) and k for k in names) or len(set(names)) != n:
            raise ValueError(f"ambiguous morph names on mesh {index}")
        seen.update(names)
        checked.append(dict(node=i, name=label, source=source, weights=dict(zip(names, values))))
        for k, actual in zip(names, values):
            want = expected.get(k, 0.0)
            if abs(actual-want) > tolerance:
                failures.append(f"node {i} {label} / {k} = {actual:g}, expected {want:g} ({source})")
    failures.extend(f"missing expected target {name}" for name in sorted(set(expected)-seen))
    return dict(nodes=checked, unique_keys=len(seen), problems=failures)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+")
    args = parser.parse_args()
    failed = False
    for file in args.files:
        try:
            report = inspect_weights(document(file))
            print(file, len(report["nodes"]), "morph nodes,", report["unique_keys"], "distinct targets")
            for issue in report["problems"]:
                print(" ", issue)
                failed = True
        except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
            print(file, exc)
            failed = True
    raise SystemExit(1 if failed else 0)
