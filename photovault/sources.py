"""Media sources: a local folder, or an Android phone over ADB.

A source lists entries cheaply (name/size/mtime), then `fetch()` makes files readable on
this PC. Local files are read in place; phone files are pulled in batches into a staging
folder *inside the vault* so that importing them later is an instant rename.
"""
from __future__ import annotations

import glob
import os
import re
import shutil
import string
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterator, Optional

from .config import VAULT_META, load_app_settings
from .models import PHOTO_EXT, VIDEO_EXT

_NO_WINDOW = 0x08000000 if os.name == "nt" else 0


@dataclass
class Entry:
    key: str          # stable identity, used by the source cache
    name: str
    size: int
    mtime: float
    rel_dir: str      # folder relative to the source root, "/" separated
    path: str         # absolute path in the source (local path or phone path)
    starred: bool = False  # favorite in Google Photos / the gallery (phone only)


def _media_exts(include_videos: bool) -> set[str]:
    return PHOTO_EXT | VIDEO_EXT if include_videos else set(PHOTO_EXT)


# =================================================================== local


class LocalSource:
    kind = "local"

    def __init__(self, root: str, include_videos: bool = True):
        self.root = Path(root)
        self.exts = _media_exts(include_videos)

    def describe(self) -> str:
        return str(self.root)

    def list(self, cancelled: Callable[[], bool] = lambda: False) -> list[Entry]:
        if not self.root.is_dir():
            raise FileNotFoundError(f"Folder not found: {self.root}")
        out: list[Entry] = []
        for dirpath, dirnames, filenames in os.walk(self.root):
            if cancelled():
                break
            dirnames[:] = sorted(d for d in dirnames if d != VAULT_META and not d.startswith("."))
            rel = Path(dirpath).relative_to(self.root).as_posix()
            rel = "" if rel == "." else rel
            for fn in sorted(filenames):
                if fn.startswith(".") or os.path.splitext(fn)[1].lower() not in self.exts:
                    continue
                p = os.path.join(dirpath, fn)
                try:
                    st = os.stat(p)
                except OSError:
                    continue
                out.append(Entry(f"local:{os.path.normcase(p)}", fn, st.st_size, st.st_mtime, rel, p))
        return out

    def local_path(self, e: Entry) -> Optional[str]:
        return e.path

    def fetch(self, entries: list[Entry], progress=None, cancelled=lambda: False) -> Iterator[tuple[Entry, str]]:
        for e in entries:
            yield e, e.path


# =================================================================== ADB


class AdbError(RuntimeError):
    pass


def find_adb() -> Optional[str]:
    configured = load_app_settings().adb_path.strip().strip('"')
    cands: list[str] = []
    if configured:
        cands += [configured, os.path.join(configured, "adb.exe"), os.path.join(configured, "platform-tools", "adb.exe")]
    w = shutil.which("adb")
    if w:
        cands.append(w)
    home = Path.home()
    la = os.environ.get("LOCALAPPDATA", "")
    cands += [
        os.path.join(la, "Android", "Sdk", "platform-tools", "adb.exe"),
        str(home / "AppData/Local/Android/Sdk/platform-tools/adb.exe"),
        r"C:\platform-tools\adb.exe",
        r"C:\Android\platform-tools\adb.exe",
        str(home / "scoop/apps/adb/current/platform-tools/adb.exe"),
        r"C:\ProgramData\chocolatey\bin\adb.exe",
    ]
    for pattern in ("Downloads/platform-tools*/adb.exe", "Downloads/platform-tools*/platform-tools/adb.exe",
                    "Desktop/platform-tools*/adb.exe", "Desktop/platform-tools*/platform-tools/adb.exe"):
        cands += glob.glob(str(home / pattern))
    for c in cands:
        if c and os.path.isfile(c) and os.path.basename(c).lower().startswith("adb"):
            return os.path.abspath(c)
    return None


def _q(path: str) -> str:
    """Quote for the Android (toybox) shell."""
    return "'" + path.replace("'", "'\\''") + "'"


class Adb:
    def __init__(self, exe: Optional[str] = None):
        self.exe = exe or find_adb()
        if not self.exe:
            raise AdbError("adb.exe not found. Install Android platform-tools or set its path in Settings.")

    def run(self, args: list[str], timeout: float = 60, check: bool = True) -> str:
        try:
            p = subprocess.run([self.exe, *args], capture_output=True, timeout=timeout, creationflags=_NO_WINDOW)
        except subprocess.TimeoutExpired:
            raise AdbError(f"adb timed out: {' '.join(args[:3])}")
        out = p.stdout.decode("utf-8", "replace")
        if check and p.returncode != 0:
            err = (p.stderr.decode("utf-8", "replace") or out).strip()
            raise AdbError(err or f"adb exited with {p.returncode}")
        return out

    def version(self) -> str:
        first = self.run(["version"], timeout=10).splitlines()
        return first[0] if first else ""

    def devices(self) -> list[dict]:
        out = self.run(["devices", "-l"], timeout=15)
        devs = []
        for line in out.splitlines()[1:]:
            line = line.strip()
            if not line or line.startswith("*"):
                continue
            parts = line.split()
            d = {"serial": parts[0], "state": parts[1] if len(parts) > 1 else "unknown", "model": "", "product": ""}
            for p in parts[2:]:
                if ":" in p:
                    k, v = p.split(":", 1)
                    if k in ("model", "product", "device"):
                        d[k] = v.replace("_", " ")
            devs.append(d)
        return devs

    def shell(self, serial: str, cmd: str, timeout: float = 120) -> str:
        return self.run(["-s", serial, "shell", cmd], timeout=timeout, check=False)

    def ls_dirs(self, serial: str, path: str) -> list[str]:
        path = "/" + path.strip("/") + "/"
        out = self.shell(serial, f"find {_q(path)} -mindepth 1 -maxdepth 1 -type d 2>/dev/null", timeout=30)
        names = sorted({l.rstrip("/").rsplit("/", 1)[-1] for l in out.splitlines() if l.strip()}, key=str.lower)
        return [n for n in names if n]

    def pull(self, serial: str, remotes: list[str], local_dir: str, timeout: float = 3600) -> None:
        os.makedirs(local_dir, exist_ok=True)
        self.run(["-s", serial, "pull", "-a", *remotes, local_dir], timeout=timeout, check=False)


_STORAGE_PREFIX = re.compile(r"^/(sdcard|storage/emulated/0|storage/self/primary|mnt/sdcard)(/|$)")


def _storage_rel(path: str) -> str:
    """'/storage/emulated/0/DCIM/x.jpg' and '/sdcard/DCIM/x.jpg' -> 'dcim/x.jpg'."""
    return _STORAGE_PREFIX.sub("", re.sub(r"/+", "/", path)).lower()


class AdbSource:
    kind = "adb"

    def __init__(self, serial: str, root: str, staging: str, include_videos: bool = True):
        self.adb = Adb()
        self.serial = serial
        self.root = "/" + root.strip().strip("/")
        self.staging = Path(staging) / re.sub(r"[^A-Za-z0-9_-]", "_", serial)
        self.exts = _media_exts(include_videos)

    def describe(self) -> str:
        return f"{self.serial}:{self.root}"

    def list(self, cancelled: Callable[[], bool] = lambda: False) -> list[Entry]:
        devs = {d["serial"]: d["state"] for d in self.adb.devices()}
        state = devs.get(self.serial)
        if state is None:
            raise AdbError("Phone not connected. Plug it in with USB debugging enabled.")
        if state == "unauthorized":
            raise AdbError("Phone is locked or not authorized: unlock it and accept the 'Allow USB debugging' prompt.")
        if state != "device":
            raise AdbError(f"Phone state is '{state}'.")
        name_filter = " -o ".join(f"-iname '*{e}'" for e in sorted(self.exts))
        cmd = (f"find {_q(self.root + '/')} -type f -not -path '*/.*' \\( {name_filter} \\) "
               f"-exec stat -c '%s|%Y|%n' {{}} + 2>/dev/null")
        out = self.adb.shell(self.serial, cmd, timeout=600)
        entries: list[Entry] = []
        for line in out.splitlines():
            parts = line.rstrip("\r").split("|", 2)
            if len(parts) != 3 or not parts[0].isdigit():
                continue
            size, mtime, path = int(parts[0]), float(parts[1] or 0), re.sub(r"/+", "/", parts[2])
            if size == 0:
                continue
            rel = path[len(self.root):].lstrip("/") if path.startswith(self.root + "/") else path.lstrip("/")
            rel_dir, _, name = rel.rpartition("/")
            entries.append(Entry(f"adb:{self.serial}:{path}", name, size, mtime, rel_dir, path))
        starred = self.starred()
        for e in entries:
            e.starred = _storage_rel(e.path) in starred
        entries.sort(key=lambda e: (e.rel_dir.lower(), e.name.lower()))
        return entries

    def starred(self) -> set[str]:
        """Files marked favorite in Google Photos / the gallery, read from Android's media database
        (Android 11+). Read-only; an older phone simply returns nothing."""
        out = self.adb.shell(self.serial, "content query --uri content://media/external/file "
                                          "--projection _data --where 'is_favorite=1'", timeout=60)
        found = set()
        for line in out.splitlines():
            i = line.find("_data=")
            if line.startswith("Row:") and i >= 0:
                found.add(_storage_rel(line[i + 6:].rstrip("\r")))
        return found

    def _staged(self, e: Entry) -> Path:
        return self.staging / (e.rel_dir.replace("/", os.sep) if e.rel_dir else "") / e.name

    def local_path(self, e: Entry) -> Optional[str]:
        p = self._staged(e)
        try:
            if p.stat().st_size == e.size:
                return str(p)
        except OSError:
            pass
        return None

    def fetch(self, entries: list[Entry], progress: Optional[Callable[[int, str], None]] = None,
              cancelled: Callable[[], bool] = lambda: False) -> Iterator[tuple[Entry, str]]:
        """Pull files in batches (grouped by folder). Yields (entry, local_path or '') as they land."""
        todo: list[Entry] = []
        for e in entries:
            lp = self.local_path(e)
            if lp:
                yield e, lp
            else:
                todo.append(e)
        by_dir: dict[str, list[Entry]] = {}
        for e in todo:
            by_dir.setdefault(e.rel_dir, []).append(e)
        for rel_dir, group in by_dir.items():
            i = 0
            while i < len(group):
                if cancelled():
                    return
                batch, length, nbytes = [], 0, 0
                while i < len(group) and len(batch) < 64 and length < 20000 and (nbytes < 512 << 20 or not batch):
                    batch.append(group[i])
                    length += len(group[i].path) + 3
                    nbytes += group[i].size
                    i += 1
                local_dir = self.staging / (rel_dir.replace("/", os.sep) if rel_dir else "")
                local_dir.mkdir(parents=True, exist_ok=True)
                self.adb.pull(self.serial, [b.path for b in batch], str(local_dir))
                for b in batch:
                    if progress:
                        progress(b.size, b.name)
                    yield b, self.local_path(b) or ""

    def cleanup(self) -> None:
        shutil.rmtree(self.staging, ignore_errors=True)
        try:
            self.staging.parent.rmdir()
        except OSError:
            pass


# =================================================================== filesystem browsing


def list_drives() -> list[dict]:
    out = []
    if os.name == "nt":
        for letter in string.ascii_uppercase:
            root = f"{letter}:\\"
            if os.path.exists(root):
                try:
                    total, _, free = shutil.disk_usage(root)
                except OSError:
                    total = free = 0
                out.append({"name": f"{letter}:", "path": root, "total": total, "free": free})
    else:
        out.append({"name": "/", "path": "/", "total": 0, "free": 0})
    return out


def quick_places() -> list[dict]:
    home = Path.home()
    places = [("Home", home), ("Pictures", home / "Pictures"), ("Desktop", home / "Desktop"),
              ("Downloads", home / "Downloads"), ("OneDrive Pictures", home / "OneDrive" / "Pictures")]
    return [{"name": n, "path": str(p)} for n, p in places if p.is_dir()]


def list_local_dirs(path: str) -> list[str]:
    try:
        with os.scandir(path) as it:
            names = [e.name for e in it if e.is_dir(follow_symlinks=False) and not e.name.startswith(("$", "."))]
    except OSError:
        return []
    return sorted(names, key=str.lower)
