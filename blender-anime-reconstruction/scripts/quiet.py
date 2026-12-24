"""Be a quiet guest on a computer that somebody else is using.

  python quiet.py run [--threads 3] [--slots 2] [--free-gb 8] [--wait-min 25] -- program arguments …
  python quiet.py watch load.csv [--every 20] [--minutes 30]

run    starts a program with few threads and low priority. At most `slots` of them work at a time, and none starts while less than `free-gb` of memory is free.
watch  writes processor, memory and graphics card load to a file and prints a line only when things become tight or relax again.
A slot is a locked file, so it is given back even when a program dies. Only the program started here is ever touched. Python standard library only.
Tried on Windows 11. The Linux and macOS branches are untested.
"""
import argparse
import csv
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

WIN = sys.platform == "win32"


def memory():
    """free memory in GB. Windows also limits what programs may promise themselves, the smaller number counts"""
    if WIN:
        import ctypes

        class M(ctypes.Structure):
            _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [(k, ctypes.c_ulonglong) for k in ("tp", "ap", "tc", "ac", "tv", "av", "x")]
        m = M()
        m.length = ctypes.sizeof(M)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
        return min(m.ap, m.ac) / 2 ** 30
    try:
        return next(int(r.split()[1]) for r in open("/proc/meminfo") if r.startswith("MemAvailable")) / 2 ** 20
    except (OSError, StopIteration):
        return float("inf")


def lock(f):
    try:
        if WIN:
            import msvcrt
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except OSError:
        return False


def run(a):
    folder, start, told, held = Path(tempfile.gettempdir()) / "quiet-slots", time.time(), 0., None
    folder.mkdir(exist_ok=True)
    while held is None:
        free = memory()
        for i in range(a.slots if free >= a.free_gb else 0):
            f = open(folder / f"slot{i}", "a+b")
            if lock(f):
                held = f
                break
            f.close()
        if held is None:
            if time.time() - start > a.wait_min * 60:
                raise SystemExit(f"[quiet] waited {a.wait_min} minutes, giving up")
            if time.time() - told > 60:
                told = time.time()
                print(f"[quiet] waiting for a slot or for memory ({free:.0f} GB free)", file=sys.stderr, flush=True)
            time.sleep(.5)
    env = {**os.environ, **{k: str(a.threads) for k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS")}}
    if WIN:
        return subprocess.run(a.command, env=env, creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS).returncode
    return subprocess.run(["nice", "-n", "10", *a.command], env=env).returncode


def busy():
    """idle and total processor time so far"""
    if WIN:
        import ctypes
        i, k, u = ctypes.c_ulonglong(), ctypes.c_ulonglong(), ctypes.c_ulonglong()
        ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(i), ctypes.byref(k), ctypes.byref(u))
        return i.value, k.value + u.value
    try:
        t = [int(q) for q in open("/proc/stat").readline().split()[1:9]]
        return t[3] + t[4], sum(t)
    except OSError:
        return 0, 0


def card():
    """load %, memory used GB, memory share, temperature of the first NVIDIA card, or nothing"""
    try:
        q = subprocess.run(["nvidia-smi", "--query-gpu=utilization.gpu,memory.used,memory.total,temperature.gpu", "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=10,
                           creationflags=subprocess.CREATE_NO_WINDOW if WIN else 0).stdout.splitlines()[0].split(",")
        load, used, total, heat = map(float, q)
        return load, used / 1024, used / total, heat
    except (OSError, ValueError, IndexError, subprocess.TimeoutExpired):
        return None


def watch(a):
    old, tight, hot, end = busy(), False, 0, time.time() + a.minutes * 60
    with open(a.log, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if f.tell() == 0:
            w.writerow(["time", "cpu_percent", "free_gb", "gpu_percent", "gpu_used_gb", "gpu_celsius"])
        while time.time() < end:
            time.sleep(a.every)
            new = busy()
            cpu, old = 100 * (1 - (new[0] - old[0]) / max(1, new[1] - old[1])), new
            free, g = memory(), card()
            w.writerow([time.strftime("%H:%M:%S"), round(cpu), round(free, 1)] + ([round(g[0]), round(g[1], 1), round(g[3])] if g else ["", "", ""]))
            f.flush()
            hot = hot + 1 if cpu > 92 else 0
            now = free < a.free_gb or hot * a.every >= 120 or bool(g and (g[2] > .9 or g[3] > 84))
            if now != tight:
                tight = now
                print(("TIGHT" if now else "relaxed") + f": processor {cpu:.0f} %, {free:.0f} GB free" + (f", graphics memory {g[1]:.0f} GB, {g[3]:.0f} degrees" if g else ""), flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="job", required=True)
    r = s.add_parser("run")
    r.add_argument("--threads", type=int, default=3)
    r.add_argument("--slots", type=int, default=2)
    r.add_argument("--free-gb", type=float, default=8)
    r.add_argument("--wait-min", type=float, default=25)
    r.add_argument("command", nargs=argparse.REMAINDER)
    w = s.add_parser("watch")
    w.add_argument("log")
    w.add_argument("--every", type=float, default=20)
    w.add_argument("--minutes", type=float, default=30)
    w.add_argument("--free-gb", type=float, default=7)
    a = p.parse_args()
    if a.job == "watch":
        return watch(a)
    a.command = a.command[1:] if a.command[:1] == ["--"] else a.command
    if not a.command:
        p.error("name the program after --")
    raise SystemExit(run(a))


if __name__ == "__main__":
    main()
