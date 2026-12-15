import shutil
import struct
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from conftest import make_photo
from PIL import Image

from photovault.metadata import extract, read_video_meta
from photovault.models import MediaRecord
from photovault import sources


def test_heic_exif(tmp_path):
    pillow_heif = pytest.importorskip("pillow_heif")
    jpg = make_photo(tmp_path / "a.jpg", datetime(2024, 5, 6, 7, 8, 9), "tokyo")
    with Image.open(jpg) as im:
        exif = im.info["exif"]
        heif = pillow_heif.from_pillow(im)
        heif.save(tmp_path / "PXL_x.heic", exif=exif)
    p = tmp_path / "PXL_x.heic"
    r = extract(MediaRecord(0, "k", p.name, p.stat().st_size, 0, local_path=str(p)))
    assert r.taken == datetime(2024, 5, 6, 7, 8, 9) and r.date_source == "exif"
    assert abs(r.lat - 35.6895) < 1e-3


def _box(typ: bytes, payload: bytes) -> bytes:
    return struct.pack(">I", 8 + len(payload)) + typ + payload


def test_mp4_creation_time_and_location(tmp_path):
    utc = datetime(2024, 8, 15, 12, 0, 0, tzinfo=timezone.utc)
    secs = int((utc - datetime(1904, 1, 1, tzinfo=timezone.utc)).total_seconds())
    mvhd = _box(b"mvhd", b"\x00\x00\x00\x00" + struct.pack(">II", secs, secs) + b"\x00" * 88)
    xyz = _box(b"\xa9xyz", struct.pack(">HH", 18, 0x15c7) + b"+48.8566+002.3522/")
    moov = _box(b"moov", mvhd + _box(b"udta", xyz))
    p = tmp_path / "VID_1.mp4"
    p.write_bytes(_box(b"ftyp", b"isom\x00\x00\x02\x00") + _box(b"mdat", b"\x00" * 64) + moov)
    taken, lat, lon = read_video_meta(str(p))
    assert taken == utc.astimezone().replace(tzinfo=None)
    assert (lat, lon) == (48.8566, 2.3522)


class FakeAdb:
    """Mimics adb.exe against a fake phone folder."""

    def __init__(self, phone_root: Path, state="device"):
        self.root, self.state = phone_root, state
        self.pulled: list[str] = []
        self.starred: list[str] = []

    def devices(self):
        return [{"serial": "38XYZ", "state": self.state, "model": "Pixel 8", "product": "shiba"}]

    def shell(self, serial, cmd, timeout=0):
        if cmd.startswith("content query"):  # Android media database: starred files
            assert "is_favorite=1" in cmd
            return "".join(f"Row: {i} _data=/storage/emulated/0/{p}\r\n" for i, p in enumerate(self.starred))
        assert "find '/sdcard/DCIM/'" in cmd and "-exec stat -c '%s|%Y|%n'" in cmd
        lines = []
        for f in sorted(self.root.rglob("*")):
            if f.is_file() and not any(part.startswith(".") for part in f.relative_to(self.root).parts):
                st = f.stat()
                lines.append(f"{st.st_size}|{int(st.st_mtime)}|/sdcard//{f.relative_to(self.root).as_posix()}")
        return "\r\n".join(lines) + "\r\n"

    def pull(self, serial, remotes, local_dir, timeout=0):
        for r in remotes:
            self.pulled.append(r)
            rel = r.replace("/sdcard/", "", 1)
            dst = Path(local_dir) / Path(rel).name
            shutil.copy2(self.root / rel, dst)


def test_adb_source_list_and_fetch(tmp_path, monkeypatch):
    phone = tmp_path / "phone"
    make_photo(phone / "DCIM" / "Camera" / "PXL_20240815_101010123.jpg", datetime(2024, 8, 15), "paris")
    make_photo(phone / "DCIM" / "Camera" / "PXL 2.jpg", datetime(2024, 8, 16), None)
    make_photo(phone / "DCIM" / ".thumbnails" / "t.jpg", None, None)  # hidden: must be ignored
    fake = FakeAdb(phone)
    fake.starred = ["DCIM/Camera/PXL_20240815_101010123.jpg", "Pictures/elsewhere.jpg"]
    monkeypatch.setattr(sources, "Adb", lambda *a, **k: fake)

    src = sources.AdbSource("38XYZ", "/sdcard/DCIM", str(tmp_path / "staging"))
    entries = src.list()
    assert [(e.rel_dir, e.name) for e in entries] == [("Camera", "PXL 2.jpg"), ("Camera", "PXL_20240815_101010123.jpg")]
    assert [e.starred for e in entries] == [False, True]
    assert entries[0].path == "/sdcard/DCIM/Camera/PXL 2.jpg"

    got = dict((e.name, lp) for e, lp in src.fetch(entries))
    assert all(Path(p).exists() for p in got.values())
    assert len(fake.pulled) == 2
    # already staged files are not pulled again
    list(src.fetch(entries))
    assert len(fake.pulled) == 2
    src.cleanup()
    assert not (tmp_path / "staging" / "38XYZ").exists()


def test_adb_unauthorized_message(tmp_path, monkeypatch):
    fake = FakeAdb(tmp_path, state="unauthorized")
    monkeypatch.setattr(sources, "Adb", lambda *a, **k: fake)
    with pytest.raises(sources.AdbError, match="Allow USB debugging"):
        sources.AdbSource("38XYZ", "/sdcard/DCIM", str(tmp_path / "s")).list()
