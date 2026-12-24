"""Copy only named inputs or deliverables. Check a separate receipt before unblinding."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import tempfile

SCHEMA = "reconstruction-snapshot/1"


def digest(path):
    with path.open("rb") as stream:
        h = hashlib.sha256()
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def filename(role, ext):
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,55}", role):
        raise ValueError("use a short lowercase role, digits, - or _")
    if re.fullmatch(r"manifest|aux|prn|con|nul|(?:com|lpt)\d", role):
        raise ValueError(f"reserved role: {role}")
    if not re.fullmatch(r"\.[a-z0-9]{1,12}", ext):
        raise ValueError("simple file extension required")
    return role + ext


def describe(path, role, kind):
    if path.is_symlink() or not path.is_file() or not path.stat().st_size:
        raise ValueError(f"expected a nonempty regular file: {path}")
    record = dict(role=role, file=filename(role, path.suffix.lower()),
                  bytes=path.stat().st_size, sha256=digest(path))
    if kind == "refs":
        from PIL import Image
        with Image.open(path) as im:
            if getattr(im, "n_frames", 1) != 1:
                raise ValueError("supply individual reference frames")
            im.load()
            record.update(size=list(im.size), format=im.format, mode=im.mode,
                          exif_orientation=im.getexif().get(274, 1))
    return record


def check(folder, expect=None):
    mf = folder / "manifest.json"
    if folder.is_symlink() or mf.is_symlink() or not mf.is_file():
        raise ValueError("missing or linked snapshot")
    receipt = digest(mf)
    if expect and receipt != expect.lower():
        raise ValueError("manifest differs from saved receipt")
    m = json.loads(mf.read_text("utf-8"))
    if m["schema"] != SCHEMA or m["kind"] not in ("refs", "files", "submission") or not m["files"]:
        raise ValueError("unexpected manifest")
    roles, names = set(), {mf.name}
    for item in m["files"]:
        role, name = item["role"], item["file"]
        if role in roles or name != filename(role, Path(name).suffix):
            raise ValueError("duplicate role or invalid path")
        if describe(folder / name, role, m["kind"]) != item:
            raise ValueError(f"file changed: {name}")
        roles.add(role)
        names.add(name)
    if names != {p.name for p in folder.iterdir()}:
        raise ValueError("unexpected files in snapshot")
    return dict(kind=m["kind"], count=len(roles), manifest_sha256=receipt)


def make(folder, entries, kind):
    if folder.exists() or folder.is_symlink():
        raise FileExistsError(f"choose a new directory: {folder}")
    if not entries or len({e[0] for e in entries}) != len(entries):
        raise ValueError("provide unique roles")
    items = [(describe(Path(p), k, kind), Path(p)) for k, p in sorted(entries)]
    folder.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=folder.parent) as tmp:
        staged = Path(tmp) / "staged"
        staged.mkdir()
        for rec, p in items:
            shutil.copyfile(p, staged / rec["file"])
        data = dict(schema=SCHEMA, kind=kind, files=[r for r, _ in items])
        (staged / "manifest.json").write_bytes(
            (json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode())
        result = check(staged)
        if folder.exists() or folder.is_symlink():
            raise FileExistsError(folder)
        staged.rename(folder)
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    modes = p.add_subparsers(dest="action", required=True)
    create = modes.add_parser("make")
    create.add_argument("directory", type=Path)
    create.add_argument("--kind", choices=("refs", "files", "submission"), required=True,
                        help="refs for still images, files for mixed input data, submission for deliverables")
    create.add_argument("--item", nargs=2, action="append", metavar=("ROLE", "FILE"), required=True)
    verify = modes.add_parser("check")
    verify.add_argument("directory", type=Path)
    verify.add_argument("--expect", help="manifest SHA-256 previously recorded outside the folder")
    a = p.parse_args()
    try:
        result = make(a.directory, a.item, a.kind) if a.action == "make" else check(a.directory, a.expect)
    except (ValueError, OSError, KeyError, TypeError, ImportError) as exc:
        p.error(str(exc))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
