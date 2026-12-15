"""Metadata extraction: date & GPS with a fallback chain, plus hashing.

Date:  EXIF DateTimeOriginal -> DateTimeDigitized -> DateTime -> video container -> file name
       (the file-mtime fallback is applied later by the planner so it stays a re-plannable option)
GPS:   EXIF GPS IFD -> video ISO-6709 atom (time-neighbour borrowing happens in the planner)
"""
from __future__ import annotations

import hashlib
import math
import re
import struct
from datetime import datetime, timedelta, timezone
from typing import Optional

from PIL import Image

from .models import MediaRecord, PHOTO_EXT, VIDEO_EXT

try:
    import pillow_heif

    pillow_heif.register_heif_opener()
except Exception:  # pragma: no cover - optional
    pass

try:
    import imagehash
except Exception:  # pragma: no cover - optional
    imagehash = None

Image.MAX_IMAGE_PIXELS = None

_EXIF_IFD = 0x8769
_GPS_IFD = 0x8825
_DATE_TAGS_EXIF = (36867, 36868)  # DateTimeOriginal, DateTimeDigitized
_DATE_TAG_BASE = 306              # DateTime

# ---------------------------------------------------------------- dates


def parse_exif_date(value) -> Optional[datetime]:
    if not value:
        return None
    if isinstance(value, bytes):
        value = value.decode("ascii", "ignore")
    value = str(value).strip().replace("\x00", "")
    for fmt in ("%Y:%m:%d %H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y:%m:%d %H:%M", "%Y:%m:%d"):
        try:
            d = datetime.strptime(value[: len(datetime.now().strftime(fmt))], fmt)
            if 1970 <= d.year <= datetime.now().year + 1:
                return d
        except ValueError:
            continue
    return None


_FNAME_DATE = re.compile(
    r"(?<!\d)(19[7-9]\d|20\d\d)[-_.]?(0[1-9]|1[0-2])[-_.]?(0[1-9]|[12]\d|3[01])"
    r"(?:[-_ T.]?([01]\d|2[0-3])[-_.:h]?([0-5]\d)[-_.:m]?([0-5]\d))?"
)
_FNAME_EPOCH_MS = re.compile(r"(?<!\d)(1[1-9]\d{11})(?!\d)")


def date_from_filename(name: str) -> Optional[datetime]:
    m = _FNAME_DATE.search(name)
    if m:
        y, mo, d, hh, mi, ss = m.groups()
        try:
            dt = datetime(int(y), int(mo), int(d), int(hh or 0), int(mi or 0), int(ss or 0))
            if dt <= datetime.now() + timedelta(days=1):
                return dt
        except ValueError:
            pass
    m = _FNAME_EPOCH_MS.search(name)
    if m:
        try:
            dt = datetime.fromtimestamp(int(m.group(1)) / 1000)
            if 2005 <= dt.year <= datetime.now().year:
                return dt
        except (OverflowError, OSError, ValueError):
            pass
    return None


# ---------------------------------------------------------------- EXIF


def _ratio(v) -> Optional[float]:
    """An EXIF rational as a number; None when it is not one (phones without a fix write 0/0, which reads as NaN)."""
    try:
        x = float(v)
    except (TypeError, ValueError, ZeroDivisionError):
        try:
            x = v[0] / v[1]
        except Exception:
            return None
    return x if math.isfinite(x) else None


def valid_gps(lat, lon) -> bool:
    """A real position: finite numbers, on the globe, and not the 0,0 "no fix" placeholder."""
    try:
        lat, lon = float(lat), float(lon)
    except (TypeError, ValueError):
        return False
    return (math.isfinite(lat) and math.isfinite(lon) and abs(lat) <= 90 and abs(lon) <= 180
            and not (abs(lat) < 1e-6 and abs(lon) < 1e-6))


def _dms(values, ref) -> Optional[float]:
    try:
        if isinstance(values, (int, float)):
            deg = float(values)
        else:
            parts = [_ratio(x) for x in values]
            if not parts or parts[0] is None:
                return None  # no degrees: no position
            parts = [x or 0.0 for x in parts] + [0.0] * (3 - len(parts))  # a missing minute / second counts as 0
            deg = parts[0] + parts[1] / 60 + parts[2] / 3600
    except Exception:
        return None
    if isinstance(ref, bytes):
        ref = ref.decode("ascii", "ignore")
    if str(ref).strip().upper() in ("S", "W"):
        deg = -deg
    return deg


def read_image_meta(path: str) -> tuple[Optional[datetime], Optional[float], Optional[float]]:
    with Image.open(path) as img:
        exif = img.getexif()
        if not exif:
            return None, None, None
        sub = exif.get_ifd(_EXIF_IFD) or {}
        taken = None
        for tag in _DATE_TAGS_EXIF:
            taken = parse_exif_date(sub.get(tag))
            if taken:
                break
        if not taken:
            taken = parse_exif_date(exif.get(_DATE_TAG_BASE))
        lat = lon = None
        gps = exif.get_ifd(_GPS_IFD) or {}
        if 2 in gps and 4 in gps:
            lat = _dms(gps[2], gps.get(1, "N"))
            lon = _dms(gps[4], gps.get(3, "E"))
            if not valid_gps(lat, lon):
                lat = lon = None
        return taken, lat, lon


# ---------------------------------------------------------------- video (ISO-BMFF: mp4 / mov / 3gp)

_MP4_EPOCH = datetime(1904, 1, 1, tzinfo=timezone.utc)
_ISO6709 = re.compile(rb"([+-]\d{1,2}(?:\.\d+)?)([+-]\d{1,3}(?:\.\d+)?)")


def _iter_boxes(f, start: int, end: int):
    pos = start
    while pos + 8 <= end:
        f.seek(pos)
        hdr = f.read(8)
        if len(hdr) < 8:
            return
        size, typ = struct.unpack(">I4s", hdr)
        hlen = 8
        if size == 1:
            size = struct.unpack(">Q", f.read(8))[0]
            hlen = 16
        elif size == 0:
            size = end - pos
        if size < hlen:
            return
        yield typ, pos + hlen, pos + size
        pos += size


def read_video_meta(path: str) -> tuple[Optional[datetime], Optional[float], Optional[float]]:
    with open(path, "rb") as f:
        f.seek(0, 2)
        end = f.tell()
        for typ, start, stop in _iter_boxes(f, 0, end):
            if typ != b"moov":
                continue
            if stop - start > 64 * 1024 * 1024:
                return None, None, None
            f.seek(start)
            moov = f.read(stop - start)
            taken = None
            i = moov.find(b"mvhd")
            if i >= 0:
                version = moov[i + 4]
                if version == 1:
                    secs = struct.unpack(">Q", moov[i + 8 : i + 16])[0]
                else:
                    secs = struct.unpack(">I", moov[i + 8 : i + 12])[0]
                if secs > 0:
                    try:
                        utc = _MP4_EPOCH + timedelta(seconds=secs)
                        if 1971 <= utc.year <= datetime.now().year + 1:
                            taken = utc.astimezone().replace(tzinfo=None)
                    except OverflowError:
                        pass
            lat = lon = None
            for marker in (b"\xa9xyz", b"ISO6709"):
                j = moov.find(marker)
                if j >= 0:
                    m = _ISO6709.search(moov, j, j + 200)
                    if m:
                        lat, lon = float(m.group(1)), float(m.group(2))
                        if not valid_gps(lat, lon):
                            lat = lon = None
                        break
            return taken, lat, lon
    return None, None, None


# ---------------------------------------------------------------- hashing


def md5_file(path: str, chunk: int = 1 << 20) -> str:
    h = hashlib.md5()
    with open(path, "rb") as f:
        while True:
            b = f.read(chunk)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def phash_file(path: str) -> str:
    if imagehash is None:
        return ""
    with Image.open(path) as img:
        img.draft("RGB", (256, 256))
        return str(imagehash.phash(img.convert("RGB")))


# ---------------------------------------------------------------- main entry


def is_media(name: str, include_videos: bool = True) -> bool:
    i = name.rfind(".")
    ext = name[i:].lower() if i >= 0 else ""
    return ext in PHOTO_EXT or (include_videos and ext in VIDEO_EXT)


def extract(rec: MediaRecord, perceptual: bool = False) -> MediaRecord:
    """Fill md5, date, GPS (and pHash) for a record whose file is readable at rec.local_path."""
    ext = rec.ext
    rec.is_video = ext in VIDEO_EXT
    try:
        rec.md5 = md5_file(rec.local_path)
    except OSError as e:
        rec.error = f"read failed: {e}"
        return rec

    taken = lat = lon = None
    try:
        if rec.is_video:
            if ext in (".mp4", ".mov", ".m4v", ".3gp"):
                taken, lat, lon = read_video_meta(rec.local_path)
                if taken:
                    rec.date_source = "video"
        else:
            taken, lat, lon = read_image_meta(rec.local_path)
            if taken:
                rec.date_source = "exif"
    except Exception:
        pass  # unreadable metadata is not fatal: fall through to the next fallback

    if lat is not None and lon is not None:
        rec.lat, rec.lon = round(lat, 6), round(lon, 6)
        rec.gps_source = "video" if rec.is_video else "exif"

    if not taken:
        taken = date_from_filename(rec.name)
        if taken:
            rec.date_source = "filename"
    rec.taken = taken

    if perceptual and not rec.is_video:
        try:
            rec.phash = phash_file(rec.local_path)
        except Exception:
            pass
    return rec
