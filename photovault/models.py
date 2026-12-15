"""Core data structures shared by scanner, planner and executor."""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Optional

PHOTO_EXT = {".jpg", ".jpeg", ".png", ".heic", ".heif", ".webp", ".gif", ".bmp", ".tif", ".tiff", ".dng", ".avif"}
VIDEO_EXT = {".mp4", ".mov", ".m4v", ".3gp", ".mkv", ".webm", ".avi"}


@dataclass
class Location:
    country: str = ""
    region: str = ""
    city: str = ""

    @property
    def known(self) -> bool:
        return bool(self.country)


@dataclass
class MediaRecord:
    """One media file discovered in a source, enriched with metadata."""

    id: int
    source_key: str            # stable identity in the source ("local:C:/x.jpg", "adb:SERIAL:/sdcard/x.jpg")
    name: str                  # file name incl. extension
    size: int
    mtime: float
    local_path: str = ""       # readable path on this PC (original file or ADB staging copy)
    rel_dir: str = ""          # path of the containing folder relative to the source root ("" = root)
    src_dir: str = ""          # source root's own folder name + rel_dir, used to spot "Screenshots", "WhatsApp Images"…
    md5: str = ""
    phash: str = ""
    is_video: bool = False
    taken: Optional[datetime] = None
    date_source: str = "none"  # exif | video | filename | mtime | none
    lat: Optional[float] = None
    lon: Optional[float] = None
    gps_source: str = "none"   # exif | video | borrowed | none
    location: Location = field(default_factory=Location)
    starred: bool = False      # favorite in Google Photos / the phone gallery
    error: str = ""

    @property
    def ext(self) -> str:
        i = self.name.rfind(".")
        return self.name[i:].lower() if i >= 0 else ""

    @property
    def stem(self) -> str:
        i = self.name.rfind(".")
        return self.name[:i] if i > 0 else self.name

    def to_json(self) -> dict:
        d = asdict(self)
        d["taken"] = self.taken.isoformat() if self.taken else None
        return d


@dataclass
class PlanOp:
    record_id: int
    action: str                # copy | move | skip_existing | skip_duplicate | unchanged | error
    dest_rel: str = ""         # destination path relative to vault root ("/" separated)
    reason: str = ""
    similar_group: int = -1    # perceptual-duplicate group id, -1 if none
    duplicate_of: int = -1     # record id this is an exact duplicate of
    favorites: list[str] = field(default_factory=list)  # extra copies: "Favorites/<album>/<name>"

    @property
    def writes(self) -> bool:
        return self.action in ("copy", "move")
