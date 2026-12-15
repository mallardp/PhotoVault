import os
import sys
from datetime import datetime
from pathlib import Path

import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

PLACES = {
    "paris": (48.8566, 2.3522),
    "versailles": (48.8049, 2.1204),
    "nice": (43.7031, 7.2661),
    "tokyo": (35.6895, 139.6917),
}


def _dms(v: float):
    v = abs(v)
    d = int(v)
    m = int((v - d) * 60)
    s = round(((v - d) * 60 - m) * 60, 4)
    return (float(d), float(m), float(s))


def make_photo(path: Path, when: datetime | None = None, place: str | None = None, color=(120, 80, 200), seed=0):
    img = Image.new("RGB", (64, 48), color)
    for i in range(0, 64, 8):  # some structure so pHash is meaningful
        img.paste(((seed * 37 + i * 11) % 255, (seed * 91) % 255, i * 3), (i, 0, i + 4, 48))
    exif = Image.Exif()
    if when:
        exif.get_ifd(0x8769)[36867] = when.strftime("%Y:%m:%d %H:%M:%S")
    if place:
        lat, lon = PLACES[place]
        gps = exif.get_ifd(0x8825)
        gps[1] = "N" if lat >= 0 else "S"
        gps[2] = _dms(lat)
        gps[3] = "E" if lon >= 0 else "W"
        gps[4] = _dms(lon)
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path, "JPEG", exif=exif, quality=90)
    return path


@pytest.fixture
def isolated_cache(tmp_path, monkeypatch):
    """Keep the app cache (source cache / geocache) out of the user's real profile."""
    from photovault import index

    monkeypatch.setattr(index, "_cache", index.AppCache(tmp_path / "cache.db"))
    yield
