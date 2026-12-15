"""Settings, profiles and app-level paths."""
from __future__ import annotations

import fnmatch
import os
import re
import tomllib
from pathlib import Path
from typing import Literal

import tomli_w
from pydantic import BaseModel, Field, field_validator

APP_DIR = Path(os.environ.get("APPDATA", Path.home())) / "PhotoVault"
CACHE_DIR = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "PhotoVault"
PROFILES_DIR = APP_DIR / "profiles"
APP_SETTINGS_FILE = APP_DIR / "app.toml"
VAULT_META = ".photovault"  # hidden folder inside every vault

Layout = Literal["year/country/region/city", "year/country/city", "year/month/country/city", "year/month"]

RENAME_PRESETS = {
    "{YYYY}_{MM}_{DD}_{source}_{hh}{mm}{ss}": "2024_08_15_Photo_143012.jpg (date, source, time)",
    "{DD}_{MM}_{YYYY}_{name}": "15_08_2024_IMG_1234.jpg",
    "{YYYY}-{MM}-{DD}_{name}": "2024-08-15_IMG_1234.jpg",
    "{YYYY}{MM}{DD}_{hh}{mm}{ss}_{name}": "20240815_143012_IMG_1234.jpg",
    "{name}": "IMG_1234.jpg (keep original)",
}


class CityAnchor(BaseModel):
    name: str
    lat: float
    lon: float


class CountryRule(BaseModel):
    """Manual city folders for one country: each photo goes to the nearest chosen city."""

    cities: list[CityAnchor] = Field(default_factory=list)
    max_km: int = Field(0, ge=0, le=5000)  # 0 = no limit; farther photos go to "Other"


class SpecialFolder(BaseModel):
    """Files that aren't camera photos (screenshots, messaging apps…), kept apart by date only.
    target "Media" -> <year>/Media/Pictures|Videos/ ; any other target -> <year>/<target>/.
    Named <date>_<name>_<time>, e.g. 2024_08_15_WhatsApp_093044.jpg."""

    name: str                                            # source label used in file names, e.g. "WhatsApp"
    folders: list[str] = Field(default_factory=list)     # folder names that match (case-insensitive, * wildcards)
    name_regex: str = ""                                 # file names that match, wherever they are
    target: str = "Media"                                # top vault folder
    enabled: bool = True


def folder_matcher(patterns: list[str]):
    """Match one folder name against names with optional * / ? wildcards (case-insensitive)."""
    pats = [x.strip() for x in patterns if x.strip()]
    if not pats:
        return lambda seg: False
    rx = re.compile("|".join(fnmatch.translate(x) for x in pats), re.I)
    return lambda seg: bool(rx.match(seg))


SCREENSHOTS = "Screenshots"
DEFAULT_SPECIAL_FOLDERS = [
    SpecialFolder(name="Screenshot", folders=["Screenshots", "Screenshot"], name_regex=r"^screenshot[_\- ]",
                  target=SCREENSHOTS),
    SpecialFolder(name="ScreenRecording", folders=["Screen recordings", "ScreenRecorder", "Screenrecords"],
                  name_regex=r"^screen[_\- ]?record", target=SCREENSHOTS),
    SpecialFolder(name="WhatsApp", folders=["WhatsApp Images", "WhatsApp Video", "WhatsApp Animated Gifs",
                                            "WhatsApp Documents", "WhatsApp Video Notes", "WhatsApp", "com.whatsapp"],
                  name_regex=r"^(img|vid)-\d{8}-wa\d+"),
    SpecialFolder(name="Telegram", folders=["Telegram", "Telegram Images", "Telegram Video", "Telegram Documents",
                                            "Telegram Stories", "org.telegram.messenger"]),
    SpecialFolder(name="WeChat", folders=["WeChat", "Weixin", "WeiXin", "com.tencent.mm", "MicroMsg"],
                  name_regex=r"^(mmexport|wx_camera_)\d+"),
    SpecialFolder(name="LINE", folders=["LINE", "jp.naver.line.android"]),
    SpecialFolder(name="Messenger", folders=["Messenger", "com.facebook.orca"], name_regex=r"^received_\d+"),
    SpecialFolder(name="Instagram", folders=["Instagram", "com.instagram.android"]),
    SpecialFolder(name="Snapchat", folders=["Snapchat", "com.snapchat.android"], name_regex=r"^snapchat-\d+"),
    SpecialFolder(name="Edited", folders=["PhotosEditor", "Markup", "Collages", "Image Compressor", "CapCut",
                                          "Snapseed", "Photo Editor", "PicsArt", "Lightroom"]),
    SpecialFolder(name="AI", folders=["ChatGPT", "Gemini"]),
    SpecialFolder(name="Download", folders=["Download", "Downloads"]),
    # last: anything else stored by apps (first match wins, so the apps above are taken first)
    SpecialFolder(name="App", folders=["Android", "Alipay", "com.*"]),
]

DEFAULT_IGNORED_FOLDERS = ["WhatsApp Stickers", "WhatsApp Backup Excluded Stickers", "Stickers", "cache",
                           "gif_preview_cache", ".thumbnails", ".trash", ".Trashes", "_.gs*", "tmp", "temp"]

FAVORITES = "Favorites"
STARRED = "Starred"
# folders directly under DCIM / Pictures / Movies that are cameras, not albums you made
DEFAULT_NOT_ALBUMS = ["Camera", "100ANDRO", "100MEDIA", "OpenCamera", "DJI*", "XPERIA", "BURST*", "Restored", "Private"]


class FavoriteSettings(BaseModel):
    """Extra COPIES in Vault/<year>/Favorites/: your phone albums (DCIM/<album>) and files starred in
    Google Photos / the gallery. The original still goes to its normal folder."""

    enabled: bool = True
    starred: bool = True        # Favorites/Starred/
    albums: bool = True         # Favorites/<album>/
    not_albums: list[str] = Field(default_factory=lambda: list(DEFAULT_NOT_ALBUMS))


class PlanSettings(BaseModel):
    """Everything that shapes the vault tree. Changing these only needs a re-plan, never a re-scan."""

    layout: Layout = "year/country/region/city"
    # videos: "off" = with the photos, "year" = 2024/Photos/… and 2024/Videos/…, "end" = …/Paris/Videos/
    # (media folders always come after the date; the old "root" split, Photos/2024/…, now means "year")
    video_split: Literal["off", "year", "end"] = "off"

    @field_validator("video_split", mode="before")
    @classmethod
    def _no_media_before_date(cls, v):
        return "year" if v == "root" else v
    min_photos_per_city: int = Field(3, ge=1, le=1000)
    rename_pattern: str = "{YYYY}_{MM}_{DD}_{source}_{hh}{mm}{ss}"
    skip_existing: Literal["hash", "name+size", "off"] = "hash"
    skip_batch_duplicates: bool = True
    geocoding: Literal["offline", "online"] = "offline"
    language: str = "en"
    gps_borrow_minutes: int = Field(30, ge=0, le=24 * 60)
    use_mtime_fallback: bool = True
    # manual "nearby city" merges: "Country/Region/City" -> "TargetCity"
    city_merges: dict[str, str] = Field(default_factory=dict)
    # WhatsApp, downloads… -> Vault/<year>/Media/Pictures|Videos/ ; screenshots -> Vault/<year>/Screenshots/
    separate_special: bool = True
    special_folders: list[SpecialFolder] = Field(default_factory=lambda: [f.model_copy() for f in DEFAULT_SPECIAL_FOLDERS])
    # manual city folders per country: "China" -> nearest of Chengdu / Chongqing / Shanghai
    country_rules: dict[str, CountryRule] = Field(default_factory=dict)
    favorites: FavoriteSettings = Field(default_factory=FavoriteSettings)


class ScanSettings(BaseModel):
    include_videos: bool = True
    perceptual_dupes: bool = False
    phash_threshold: int = Field(6, ge=0, le=20)
    workers: int = Field(0, ge=0, le=32)  # 0 = auto
    # folders never imported (and never pulled from the phone): stickers, caches…
    ignored_folders: list[str] = Field(default_factory=lambda: list(DEFAULT_IGNORED_FOLDERS))


class ApplySettings(BaseModel):
    operation: Literal["copy", "move"] = "copy"
    verify: bool = False
    cleanup_empty_dirs: bool = True


PROFILE_VERSION = 4
_OLD_LABELS = {"Screenshots": "Screenshot", "Screen recordings": "ScreenRecording", "Downloads": "Download",
               "Other apps": "App"}


class Profile(BaseModel):
    version: int = PROFILE_VERSION
    name: str = "default"
    scan: ScanSettings = Field(default_factory=ScanSettings)
    plan: PlanSettings = Field(default_factory=PlanSettings)
    apply: ApplySettings = Field(default_factory=ApplySettings)
    last_source: str = ""
    last_source_kind: Literal["adb", "local"] = "adb"
    last_destination: str = ""


class AppSettings(BaseModel):
    adb_path: str = ""
    last_profile: str = "default"
    language: Literal["", "en", "fr"] = ""  # interface language; "" = follow Windows


def _safe_name(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9_\- ]", "_", name).strip() or "default"


def load_app_settings() -> AppSettings:
    if APP_SETTINGS_FILE.exists():
        try:
            return AppSettings.model_validate(tomllib.loads(APP_SETTINGS_FILE.read_text("utf-8")))
        except Exception:
            pass
    return AppSettings()


def save_app_settings(s: AppSettings) -> None:
    APP_DIR.mkdir(parents=True, exist_ok=True)
    APP_SETTINGS_FILE.write_text(tomli_w.dumps(s.model_dump()), "utf-8")


def list_profiles() -> list[str]:
    PROFILES_DIR.mkdir(parents=True, exist_ok=True)
    names = sorted(p.stem for p in PROFILES_DIR.glob("*.toml"))
    return names or ["default"]


def _migrate(data: dict) -> dict:
    """Bring profiles saved by older versions up to date (their own choices are kept)."""
    version = data.get("version", 1)
    if version >= PROFILE_VERSION:
        return data
    plan = data.setdefault("plan", {})
    if version < 2:  # day-first names, per-app folders
        if plan.get("rename_pattern") in (None, "{DD}_{MM}_{YYYY}_{name}"):
            plan["rename_pattern"] = PlanSettings().rename_pattern
        for f in plan.get("special_folders", []):
            f["name"] = _OLD_LABELS.get(f.get("name"), f.get("name"))
    if version < 3:  # Screenshots folder, more known app folders, new sources
        if "special_folders" in plan:
            have = {f.get("name", "").lower(): f for f in plan["special_folders"]}
            for d in DEFAULT_SPECIAL_FOLDERS:
                f = have.get(d.name.lower())
                if f is None:
                    insert_at = len(plan["special_folders"]) - (1 if "app" in have else 0)
                    plan["special_folders"].insert(insert_at, d.model_dump())
                    continue
                f.setdefault("target", d.target)
                f["folders"] = f.get("folders", []) + [x for x in d.folders if x.lower() not in
                                                       {y.lower() for y in f.get("folders", [])}]
                if not f.get("name_regex"):
                    f["name_regex"] = d.name_regex
        scan = data.get("scan", {})
        if "ignored_folders" in scan:
            scan["ignored_folders"] += [x for x in DEFAULT_IGNORED_FOLDERS if x not in scan["ignored_folders"]]
    if version < 4:  # media folders after the date: Photos/2024/… -> 2024/Photos/…
        if plan.get("video_split") == "root":
            plan["video_split"] = "year"
    data["version"] = PROFILE_VERSION
    return data


def load_profile(name: str) -> Profile:
    f = PROFILES_DIR / f"{_safe_name(name)}.toml"
    if f.exists():
        try:
            return Profile.model_validate(_migrate(tomllib.loads(f.read_text("utf-8"))))
        except Exception:
            pass
    return Profile(name=name)


def save_profile(p: Profile) -> None:
    PROFILES_DIR.mkdir(parents=True, exist_ok=True)
    (PROFILES_DIR / f"{_safe_name(p.name)}.toml").write_text(tomli_w.dumps(p.model_dump()), "utf-8")


def delete_profile(name: str) -> None:
    f = PROFILES_DIR / f"{_safe_name(name)}.toml"
    if f.exists():
        f.unlink()
