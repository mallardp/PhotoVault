"""The planner: a pure function  (records + settings + vault snapshot) -> Plan.

No I/O happens here, so the same code powers the live preview, dry-run, import,
reorganize and the tests. Re-planning after a settings change is instant.
"""
from __future__ import annotations

import bisect
import calendar
import math
import re
from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal, Optional

from .config import DEFAULT_NOT_ALBUMS, FAVORITES, STARRED, PlanSettings, folder_matcher
from .models import Location, MediaRecord, PlanOp

Mode = Literal["import", "reorganize_inplace", "reorganize_copy"]

UNKNOWN_DATE = "Unknown_Date"
UNKNOWN_LOCATION = "Unknown_Location"
PHOTOS, VIDEOS = "Photos", "Videos"   # optional photo / video split (always after the date)
SET_ASIDE = "Set_Aside"               # similar photos you chose not to keep (reorganize in place)
OTHER_PLACE = "Other"


def _km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in km."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    return 12742 * math.asin(min(1.0, math.sqrt(a)))

_COPY_NAME = re.compile(r"\(\d+\)$|(^|[ _-])(copy|copie|kopie)( ?\d+)?$|^(copy of|copie de) |~\d+$", re.I)
_WIN_RESERVED ={"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}


def sanitize(seg: str) -> str:
    seg = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", seg or "").strip().rstrip(". ")
    if seg.upper() in _WIN_RESERVED:
        seg += "_"
    return seg[:80] or "_"


_YEARISH = re.compile(r"^(\d{4}|unknown_date|photos|videos)$", re.I)


def fav_album(dirs: list[str]) -> Optional[str]:
    """The album of a Favorites copy, from its folders: "2025/Favorites/<album>", "Photos/2025/Favorites/<album>",
    or "Favorites/<album>" (vaults made by older versions). None when the folder is not a Favorites folder."""
    for i, seg in enumerate(dirs[:3]):
        if seg.lower() == FAVORITES.lower():
            return dirs[i + 1] if len(dirs) > i + 1 else STARRED
        if not _YEARISH.match(seg):
            return None
    return None


@dataclass
class VaultSnapshot:
    md5s: set[str] = field(default_factory=set)               # content of the vault (outside Favorites)
    path_sizes: dict[str, int] = field(default_factory=dict)  # lower-case rel path -> size
    fav_keys: set[str] = field(default_factory=set)           # "<album>|<md5>" already copied (lower-case album)

    @classmethod
    def from_rows(cls, rows: list[tuple[str, str, int]]) -> "VaultSnapshot":
        md5s, sizes, favs = set(), {}, set()
        for path, md5, size in rows:
            low = path.lower()
            sizes[low] = size
            album = fav_album(low.split("/")[:-1])
            if album is not None:
                favs.add(f"{album.lower()}|{md5}")
            else:
                md5s.add(md5)
        return cls(md5s=md5s, path_sizes=sizes, fav_keys=favs)

    def __post_init__(self):
        self.dirs: set[str] = set()
        for p in self.path_sizes:
            parts = p.split("/")[:-1]
            for i in range(1, len(parts) + 1):
                self.dirs.add("/".join(parts[:i]))


@dataclass
class Plan:
    ops: list[PlanOp]
    tree: dict
    stats: dict
    details: dict[int, dict]          # record id -> resolved info for the UI
    similar_groups: list[list[int]]   # record ids


# ------------------------------------------------------------------ naming

_TOKEN = re.compile(r"\{(YYYY|MM|DD|hh|mm|ss|name|source)\}")
_TOKEN_RX = {"YYYY": r"(?P<YYYY>\d{4})", "MM": r"(?P<MM>\d{2})", "DD": r"(?P<DD>\d{2})",
             "hh": r"(?P<hh>\d{2})", "mm": r"(?P<mi>\d{2})", "ss": r"(?P<ss>\d{2})", "name": r"(?P<name>.+)",
             "source": r"(?P<source>[A-Za-z]+)"}
MEDIA = "Media"                                       # WhatsApp, Instagram, downloads… all go here
MEDIA_PATTERN = "{YYYY}_{MM}_{DD}_{source}_{hh}{mm}{ss}"
# names PhotoVault produced itself ("2024_08_15_WhatsApp_093044_1"): lets a re-run recognise its own files
_OWN_NAME = re.compile(r"^\d{4}_\d{2}_\d{2}_(?P<source>[A-Za-z]+)_\d{6}(_\d+)?$")
_STRIP_PATTERNS = ["{DD}_{MM}_{YYYY}_{name}", "{YYYY}-{MM}-{DD}_{name}", "{YYYY}{MM}{DD}_{hh}{mm}{ss}_{name}"]


def _pattern_regex(pattern: str) -> Optional[re.Pattern]:
    if pattern.strip() == "{name}" or "{name}" not in pattern:
        return None
    out, pos, seen = "^", 0, set()
    for m in _TOKEN.finditer(pattern):
        out += re.escape(pattern[pos:m.start()])
        tok = m.group(1)
        out += _TOKEN_RX[tok] if tok not in seen else r"\d+"
        seen.add(tok)
        pos = m.end()
    out += re.escape(pattern[pos:]) + "$"
    return re.compile(out)


def original_stem(stem: str, date: Optional[datetime], patterns: list[str]) -> str:
    """Strip a date prefix that PhotoVault itself added earlier (idempotent renaming)."""
    if not date:
        return stem
    for p in patterns:
        rx = _pattern_regex(p)
        if not rx:
            continue
        m = rx.match(stem)
        if not m:
            continue
        g = m.groupdict()
        if (g.get("YYYY") in (None, f"{date.year:04d}") and g.get("MM") in (None, f"{date.month:02d}")
                and g.get("DD") in (None, f"{date.day:02d}")):
            return g["name"]
    return stem


def render_name(pattern: str, stem: str, ext: str, date: Optional[datetime], source: str = "") -> str:
    if not date:  # nothing to build a name from: keep the original (tagged with its source in Media)
        tag = f"{source}_" if source and "{source}" in pattern and not stem.lower().startswith(source.lower()) else ""
        return sanitize(tag + stem) + ext
    vals = {"YYYY": f"{date.year:04d}", "MM": f"{date.month:02d}", "DD": f"{date.day:02d}",
            "hh": f"{date.hour:02d}", "mm": f"{date.minute:02d}", "ss": f"{date.second:02d}", "name": stem,
            "source": source or "Photo"}
    return sanitize(_TOKEN.sub(lambda m: vals[m.group(1)], pattern or "{name}")) + ext


# ------------------------------------------------------------------ plan


def _month(d: datetime) -> str:
    return f"{d.month:02d} - {calendar.month_name[d.month]}"


def build_plan(
    records: list[MediaRecord],
    settings: PlanSettings,
    locations: dict[tuple[float, float], Location],
    vault: VaultSnapshot,
    mode: Mode = "import",
    phash_threshold: int = 6,
    similar: Optional[list[list[int]]] = None,  # groups found by the similar-photos review
    set_aside: frozenset[int] | set[int] = frozenset(),  # record ids the user chose not to keep
) -> Plan:
    s = settings
    by_id = {r.id: r for r in records}

    # 1. effective date --------------------------------------------------
    eff: dict[int, tuple[Optional[datetime], str]] = {}
    for r in records:
        if r.taken:
            eff[r.id] = (r.taken, r.date_source)
        elif s.use_mtime_fallback and r.mtime > 0:
            eff[r.id] = (datetime.fromtimestamp(r.mtime), "mtime")
        else:
            eff[r.id] = (None, "none")

    # 1a. copies PhotoVault made earlier in <vault>/<year>/Favorites/<album>/ (reorganizing a vault) ----
    in_favs: dict[int, str] = {}
    aside_already: set[int] = set()  # in <vault>/Set_Aside/ from an earlier review
    for r in records:
        segs = [x for x in r.rel_dir.split("/") if x]
        album = fav_album(segs) if mode != "import" else None
        if album is not None:
            in_favs[r.id] = album
        elif mode == "reorganize_inplace" and segs and segs[0].lower() == SET_ASIDE.lower():
            aside_already.add(r.id)

    # 1b. special folders (screenshots, WhatsApp, downloads…): kept apart, by date only ----
    special: dict[int, str] = {}
    target_of: dict[str, str] = {}  # label -> top folder ("Media", "Screenshots")
    rules = []
    if s.separate_special:
        for f in s.special_folders:
            if not (f.enabled and f.name.strip()):
                continue
            try:
                rx = re.compile(f.name_regex, re.I) if f.name_regex.strip() else None
            except re.error:
                rx = None
            label = re.sub(r"[^A-Za-z]", "", f.name) or "Media"  # goes into file names: letters only
            rules.append((label, folder_matcher(f.folders), rx))
            target_of.setdefault(label, sanitize(f.target.strip() or MEDIA))
        labels = {lab.lower(): lab for lab, _, _ in rules}
        by_dir: dict[str, Optional[str]] = {}  # folder rules depend only on the folder: decide once per folder

        def dir_label(src_dir: str) -> Optional[str]:
            if src_dir not in by_dir:
                segs = [x for x in src_dir.split("/") if x]
                by_dir[src_dir] = next((lab for lab, match, _ in rules if any(match(x) for x in segs)), None)
            return by_dir[src_dir]

        for r in records:
            if r.id in in_favs:
                continue
            own = _OWN_NAME.match(r.stem)  # already renamed by PhotoVault (re-organizing a vault)
            if own and own.group("source").lower() in labels:
                special[r.id] = labels[own.group("source").lower()]
                continue
            if own and own.group("source") in ("Photo", "Video"):
                continue
            by_folder = dir_label(r.src_dir)
            for name, _, rx in rules:
                if name == by_folder or (rx and rx.search(r.name)):
                    special[r.id] = name
                    break

    # 1c. favorites: phone albums (DCIM/<album>) and starred files get an extra copy ----
    fs = s.favorites
    album_of: dict[int, str] = {}
    album_seen: dict[str, int] = {}  # every album-like folder found, for the UI (incl. switched off)
    not_album = folder_matcher(fs.not_albums)
    builtin_not_album = folder_matcher(DEFAULT_NOT_ALBUMS)
    app_folder = (lambda seg: any(m(seg) for _, m, _ in rules))
    for r in records:
        if r.id in in_favs:
            continue
        segs = [x for x in r.src_dir.split("/") if x]
        for i, seg in enumerate(segs[:-1]):
            if seg.lower() == "android":  # apps' private folders (…/Android/data/<app>/DCIM) aren't your albums
                break
            if seg.lower() in ("dcim", "pictures", "movies"):
                alb = segs[i + 1]
                if not builtin_not_album(alb) and not app_folder(alb):
                    album_seen[alb] = album_seen.get(alb, 0) + 1
                    if fs.enabled and fs.albums and not not_album(alb):
                        album_of[r.id] = alb
                break

    # 2. GPS: own coordinates, else borrow from the nearest-in-time photo -----
    #    (never for special files: a screenshot taken in Paris is not a photo *of* Paris)
    coords: dict[int, tuple[tuple[float, float], str]] = {}
    for r in records:
        if r.lat is not None and r.lon is not None and r.id not in special:
            coords[r.id] = ((r.lat, r.lon), r.gps_source)
    if s.gps_borrow_minutes > 0 and coords:
        donors = sorted((eff[i][0].timestamp(), coords[i][0]) for i in coords if eff[i][0] and eff[i][1] != "mtime")
        times = [t for t, _ in donors]
        window = s.gps_borrow_minutes * 60
        for r in records:
            d, src = eff[r.id]
            if r.id in coords or r.id in special or not d or src == "mtime" or not donors:
                continue
            t = d.timestamp()
            k = bisect.bisect_left(times, t)
            best = None
            for j in (k - 1, k):
                if 0 <= j < len(times) and abs(times[j] - t) <= window:
                    if best is None or abs(times[j] - t) < abs(times[best] - t):
                        best = j
            if best is not None:
                coords[r.id] = (donors[best][1], "borrowed")

    # 3. location + country rules + manual merges ---------------------------
    loc: dict[int, Location] = {}
    orig_key: dict[int, str] = {}
    anchored: set[int] = set()  # photos placed by a country rule (always get their city folder)
    for r in records:
        c = coords.get(r.id)
        L = locations.get(c[0]) if c else None
        if L and L.known:
            L = Location(L.country, L.region, L.city)
            orig_key[r.id] = f"{L.country}/{L.region}/{L.city}"
            rule = s.country_rules.get(L.country)
            if rule and rule.cities:
                lat, lon = c[0]
                dist, near = min((_km(lat, lon, a.lat, a.lon), a.name) for a in rule.cities)
                L.region = ""
                L.city = near if not rule.max_km or dist <= rule.max_km else OTHER_PLACE
                anchored.add(r.id)
            else:
                target = s.city_merges.get(orig_key[r.id])
                if target:
                    L.city = target
            loc[r.id] = L

    # 4. decide skips first (skipped files don't count towards city folders) --
    skip: dict[int, PlanOp] = {}
    seen_md5: dict[str, int] = {}
    importing = mode != "reorganize_inplace"
    # among exact duplicates, keep the one with the cleanest name ("IMG_1.jpg" over "IMG_1 (1).jpg")
    order = {r.id: i for i, r in enumerate(records)}
    for r in sorted(records, key=lambda r: (r.id in in_favs, bool(_COPY_NAME.search(r.stem)), order[r.id])):
        if r.error:
            skip[r.id] = PlanOp(r.id, "error", reason=r.error)
            continue
        if r.id in in_favs and mode == "reorganize_inplace":
            continue  # handled below: favorites copies stay where they are
        if r.id in set_aside and importing:
            skip[r.id] = PlanOp(r.id, "skip_similar", reason="set aside: similar to a photo you kept")
            continue
        first = seen_md5.get(r.md5)
        if importing and s.skip_existing == "hash" and r.md5 in vault.md5s:
            skip[r.id] = PlanOp(r.id, "skip_existing", reason="already in vault (same content)")
        elif first is not None and importing and s.skip_batch_duplicates:
            skip[r.id] = PlanOp(r.id, "skip_duplicate", reason="exact duplicate in this batch", duplicate_of=first)
        if first is None:
            seen_md5[r.md5] = r.id

    # 5. folder per record ------------------------------------------------
    has_city = s.layout in ("year/country/region/city", "year/country/city", "year/month/country/city")
    with_region = s.layout == "year/country/region/city"

    def year_of(r: MediaRecord) -> str:
        d = eff[r.id][0]
        return f"{d.year:04d}" if d else UNKNOWN_DATE

    def base_parts(r: MediaRecord) -> list[str]:
        d = eff[r.id][0]
        if r.id in special:  # 2024/Media/Pictures, 2024/Screenshots — no months, no places
            top = target_of.get(special[r.id], MEDIA)
            if top.lower() == MEDIA.lower():
                return [year_of(r), top, "Videos" if r.is_video else "Pictures"]
            return [year_of(r), top]
        if not d:
            return [UNKNOWN_DATE]
        parts = [f"{d.year:04d}"]
        if s.layout.startswith("year/month"):
            parts.append(_month(d))
        if s.layout == "year/month":
            return parts
        L = loc.get(r.id)
        if not L:
            return parts + [UNKNOWN_LOCATION]
        parts.append(L.country)
        if with_region and L.region and L.region != L.city:  # "Japan/Tokyo", not "Japan/Tokyo/Tokyo"
            parts.append(L.region)
        return parts

    counts: dict[tuple, int] = {}
    keyed: dict[int, tuple[list[str], Optional[str]]] = {}
    country_paths: dict[str, str] = {}  # "2024/China" -> "China" (tree nodes that accept a country rule)
    country_idx = 2 if s.layout.startswith("year/month") else 1
    for r in records:
        if r.id in in_favs or r.id in aside_already:  # Favorites copies never shape the main tree
            continue
        bp = [sanitize(p) for p in base_parts(r)]
        L = loc.get(r.id)
        if L and eff[r.id][0] and s.layout != "year/month" and len(bp) > country_idx:
            country_paths["/".join(bp[: country_idx + 1])] = L.country
        city = sanitize(L.city) if (has_city and L and L.city and eff[r.id][0]) else None
        keyed[r.id] = (bp, city)
        if city and r.id not in skip and r.id not in set_aside:
            k = (*bp, city)
            counts[k] = counts.get(k, 0) + 1

    small_cities: dict[str, dict[str, tuple[int, str]]] = {}  # parent folder path -> {city: count}

    def under_year(path: str, kind: str) -> str:
        """2024/France/Paris -> 2024/<kind>/France/Paris: the photo / video folder always comes after the date."""
        year, _, rest = path.partition("/")
        return f"{year}/{kind}/{rest}" if rest else f"{year}/{kind}"

    def variants(path: str) -> list[str]:
        """Where a main-tree folder can appear once photos and videos are split."""
        if s.video_split == "year":
            return [under_year(path, PHOTOS), under_year(path, VIDEOS)]
        if s.video_split == "end":
            return [path, f"{path}/{VIDEOS}"]
        return [path]

    def split(path: str, r: MediaRecord) -> str:
        # Media / Screenshots sit at the top of the year, beside Photos and Videos (Media has its own Pictures / Videos)
        if r.id in special or s.video_split == "off":
            return path
        if s.video_split == "year":
            return under_year(path, VIDEOS if r.is_video else PHOTOS)
        return f"{path}/{VIDEOS}" if r.is_video else path

    def fav_dir(r: MediaRecord, tag: str) -> str:
        """Favorites live at the top of the year, beside Photos / Videos: 2025/Favorites/<album>."""
        return f"{year_of(r)}/{FAVORITES}/{sanitize(tag)}"

    def folder(r: MediaRecord) -> str:
        bp, city = keyed[r.id]
        if city:
            k = (*bp, city)
            path = "/".join(k)
            if (r.id in anchored or counts.get(k, 0) >= s.min_photos_per_city
                    or any(v.lower() in vault.dirs for v in variants(path))):
                return path
            parent = "/".join(bp)
            small_cities.setdefault(parent, {})[city] = (counts.get(k, 0), orig_key.get(r.id, ""))
        return "/".join(bp)

    # 6. names + collisions -------------------------------------------------
    strip_patterns = [s.rename_pattern] + [p for p in _STRIP_PATTERNS if p != s.rename_pattern]

    def name_time(r: MediaRecord) -> Optional[datetime]:
        """Date + time for the file name. A date read from a file name often has no time
        (IMG-20240815-WA0001): use the file's own time that day so names still sort in order."""
        d, src = eff[r.id]
        if d and src == "filename" and d.time() == datetime.min.time() and r.mtime > 0:
            m = datetime.fromtimestamp(r.mtime)
            if m.date() == d.date():
                return m
        return d

    def file_name(r: MediaRecord) -> str:
        d = name_time(r)
        stem = original_stem(r.stem, eff[r.id][0], strip_patterns)
        if r.id in special:
            return render_name(MEDIA_PATTERN, stem, r.ext, d, special[r.id])
        return render_name(s.rename_pattern, stem, r.ext, d, "Video" if r.is_video else "Photo")

    desired: dict[int, str] = {}
    for r in records:
        if r.id in skip or r.id in in_favs or r.id in aside_already:
            continue
        if r.id in set_aside:  # reorganizing in place: kept, but out of the way
            desired[r.id] = f"{SET_ASIDE}/{file_name(r)}"
            continue
        desired[r.id] = f"{split(folder(r), r)}/{file_name(r)}"

    taken_paths = set(vault.path_sizes)
    ops: list[PlanOp] = []
    op_by_id: dict[int, PlanOp] = {}
    # files already at their place keep it
    if mode == "reorganize_inplace":
        for r in records:
            cur = (f"{r.rel_dir}/{r.name}" if r.rel_dir else r.name)
            if r.id in in_favs:  # a favorite copy stays a copy; it only moves into its year (older vaults)
                want = f"{fav_dir(r, in_favs[r.id])}/{r.name}"
                if want.lower() == cur.lower():
                    op_by_id[r.id] = PlanOp(r.id, "unchanged", cur, reason="favorite copy")
                else:
                    desired[r.id] = want
                continue
            if r.id in aside_already:
                op_by_id[r.id] = PlanOp(r.id, "unchanged", cur, reason="set aside earlier")
                continue
            want = desired.get(r.id, "")
            slash, dot = want.rfind("/"), want.rfind(".")
            # "…_143012_1.jpg" (same-second twin from an earlier run) also counts as in place
            twin = dot > slash and re.fullmatch(re.escape(want[:dot]) + r"_\d+" + re.escape(want[dot:]), cur, re.I)
            if want and (want.lower() == cur.lower() or twin):
                desired[r.id] = cur
                op_by_id[r.id] = PlanOp(r.id, "unchanged", desired[r.id], reason="already in place")
    for r in records:
        if r.id in skip:
            op_by_id[r.id] = skip[r.id]
            continue
        if r.id in op_by_id:
            continue
        dest = desired[r.id]
        if s.skip_existing == "name+size" and importing and vault.path_sizes.get(dest.lower()) == r.size:
            op_by_id[r.id] = PlanOp(r.id, "skip_existing", dest, reason="same name and size already in vault")
            continue
        own = (f"{r.rel_dir}/{r.name}" if r.rel_dir else r.name).lower() if mode == "reorganize_inplace" else None
        slash, dot = dest.rfind("/"), dest.rfind(".")
        base, ext = (dest[:dot], dest[dot:]) if dot > slash else (dest, "")
        n = 0
        while dest.lower() in taken_paths and dest.lower() != own:
            n += 1
            dest = f"{base}_{n}{ext}"
        taken_paths.add(dest.lower())
        op_by_id[r.id] = PlanOp(r.id, "move" if mode == "reorganize_inplace" else "copy", dest)
    for op in op_by_id.values():
        if op.action == "unchanged":
            taken_paths.add(op.dest_rel.lower())

    # favorites: one extra copy per content and album, carried by the first good file with that content
    fav_tags: dict[str, list[str]] = {}
    if fs.enabled:
        for r in records:
            if r.error or not r.md5:
                continue
            tags = fav_tags.setdefault(r.md5, [])
            if r.id in in_favs:
                tag = in_favs[r.id]
                if (tag == STARRED and not fs.starred) or (tag != STARRED and (not fs.albums or not_album(tag))):
                    continue
            elif r.id in album_of:
                tag = album_of[r.id]
            elif r.starred and fs.starred:
                tag = STARRED
            else:
                continue
            if tag not in tags:
                tags.append(tag)
        for tags in fav_tags.values():  # an album copy is enough: no second copy in Starred
            if STARRED in tags and len(tags) > 1:
                tags.remove(STARRED)
    carrier: dict[str, int] = {}
    for r in sorted(records, key=lambda r: (r.id in in_favs, r.id in skip, order[r.id])):
        if r.id in set_aside:
            continue
        if r.md5 and not r.error and fav_tags.get(r.md5):
            carrier.setdefault(r.md5, r.id)
    fav_existing = 0
    for md5, rid in carrier.items():
        r = by_id[rid]
        if mode == "reorganize_inplace" and rid in in_favs:
            continue  # nothing outside Favorites has this content: the copy simply stays
        main = op_by_id[rid]
        name = (main.dest_rel.rsplit("/", 1)[-1] if main.dest_rel and rid not in in_favs else file_name(r))
        for tag in fav_tags[md5]:
            fold = fav_dir(r, tag)
            if f"{sanitize(tag).lower()}|{md5}" in vault.fav_keys:
                fav_existing += 1
                continue
            dest = f"{fold}/{name}"
            dot = dest.rfind(".")
            base, ext = (dest[:dot], dest[dot:]) if dot > dest.rfind("/") else (dest, "")
            n = 0
            while dest.lower() in taken_paths:
                n += 1
                dest = f"{base}_{n}{ext}"
            taken_paths.add(dest.lower())
            main.favorites.append(dest)

    # duplicates are flagged (never deleted) even when they are moved
    first_of: dict[str, int] = {}
    for r in records:
        if r.md5 and not r.error:
            if r.md5 in first_of and op_by_id[r.id].duplicate_of < 0:
                op_by_id[r.id].duplicate_of = first_of[r.md5]
            first_of.setdefault(r.md5, r.id)

    groups = [g for g in (similar or []) if all(i in op_by_id for i in g)]
    for gi, g in enumerate(groups):
        for rid in g:
            op_by_id[rid].similar_group = gi
    ops = [op_by_id[r.id] for r in records]

    # 7. tree + stats -----------------------------------------------------
    root: dict = {"name": "", "path": "", "count": 0, "new": 0, "unchanged": 0, "bytes": 0, "children": {}}
    def add(dest: str, size: int, new: bool) -> None:
        node = root
        parts = dest.split("/")[:-1]
        for depth, p in enumerate(parts):
            node["count"] += 1
            node["bytes"] += size
            node["new" if new else "unchanged"] += 1
            path = "/".join(parts[: depth + 1])
            node = node["children"].setdefault(
                p, {"name": p, "path": path, "count": 0, "new": 0, "unchanged": 0, "bytes": 0, "files": 0, "children": {}})
        node["count"] += 1
        node["bytes"] += size
        node["new" if new else "unchanged"] += 1
        node["files"] = node.get("files", 0) + 1

    for op in ops:
        r = by_id[op.record_id]
        if op.action in ("copy", "move", "unchanged"):
            add(op.dest_rel, r.size, op.writes)
        for fdest in op.favorites:
            add(fdest, r.size, True)

    # city folders -> the original "Country/Region/City" keys they contain (for manual merges)
    city_keys: dict[str, set[str]] = {}
    for r in records:
        L, op = loc.get(r.id), op_by_id[r.id]
        if L and L.city and op.dest_rel and r.id in orig_key and r.id not in anchored:
            fold = op.dest_rel.rsplit("/", 1)[0]
            if fold.rsplit("/", 1)[-1] == sanitize(L.city):
                city_keys.setdefault(fold, set()).add(orig_key[r.id])

    special_names = set(special.values())
    special_tops = {x.lower() for x in target_of.values()}

    # tree paths once photos / videos are split inside the year
    small_cities_t = {v: c for p, c in small_cities.items() for v in (variants(p) if s.video_split == "year" else [p])}
    country_paths_t = {v: c for p, c in country_paths.items() for v in (variants(p) if s.video_split == "year" else [p])}

    def finalize(n: dict, depth: int, in_year: bool = False) -> dict:
        # inside a year: places / months first, then Media / Screenshots, then Favorites, then Unknown_*
        year = bool(re.fullmatch(r"\d{4}", n["name"])) or n["name"] == UNKNOWN_DATE
        kids = sorted(n["children"].values(), key=lambda c: (
            c["name"].startswith("Unknown"), year and c["name"] == FAVORITES,
            year and c["name"].lower() in special_tops, c["name"]))
        n["children"] = [finalize(c, depth + 1, year) for c in kids]
        n["depth"] = depth
        if n["path"] in small_cities_t:
            n["grouped_cities"] = sorted(
                ({"city": c, "count": v[0], "key": v[1]} for c, v in small_cities_t[n["path"]].items()),
                key=lambda x: -x["count"])
        if n["path"] in city_keys:
            n["city_keys"] = sorted(city_keys[n["path"]])
        if in_year and n["name"].lower() in special_tops and special:
            n["special"] = True
        if in_year and n["name"] == FAVORITES:
            n["favorites"] = True
        if n["path"] in country_paths_t:
            n["country"] = country_paths_t[n["path"]]
            n["country_rule"] = bool(s.country_rules.get(n["country"], None) and s.country_rules[n["country"]].cities)
        return n

    tree = finalize(root, 0)

    def count(action: str) -> int:
        return sum(1 for o in ops if o.action == action)

    date_src: dict[str, int] = {}
    for r in records:
        date_src[eff[r.id][1]] = date_src.get(eff[r.id][1], 0) + 1
    gps_src = {"exif": 0, "video": 0, "borrowed": 0, "none": 0}
    for r in records:
        if r.id not in special:  # kept-apart files have no place by design
            gps_src[coords[r.id][1] if r.id in coords else "none"] += 1
    writes = [o for o in ops if o.writes]
    fav_ops = [o for o in ops if o.favorites]
    fav_count: dict[str, int] = {}
    for o in fav_ops:
        for fdest in o.favorites:
            tag = fdest.split("/")[1]
            fav_count[tag] = fav_count.get(tag, 0) + 1
    stats = {
        "total": len(records),
        "to_write": len(writes) + sum(len(o.favorites) for o in fav_ops),
        "bytes_to_write": sum(by_id[o.record_id].size for o in writes)
                          + sum(by_id[o.record_id].size * len(o.favorites) for o in fav_ops),
        "favorites": sum(fav_count.values()),
        "favorites_by_folder": fav_count,
        "favorites_existing": fav_existing,
        "starred": sum(1 for r in records if r.starred),
        "albums": dict(sorted(album_seen.items(), key=lambda kv: -kv[1])),
        "skip_existing": count("skip_existing"),
        "skip_duplicate": count("skip_duplicate"),
        "unchanged": count("unchanged"),
        "set_aside": len([i for i in set_aside if i in by_id]),
        "errors": count("error"),
        "duplicates_flagged": sum(1 for o in ops if o.duplicate_of >= 0),
        "similar_groups": len(groups),
        "videos": sum(1 for r in records if r.is_video),
        "date_sources": date_src,
        "gps_sources": gps_src,
        "folders": sum(1 for _ in _walk(tree)) - 1,
        "small_cities_grouped": sum(len(v) for v in small_cities.values()),
        "merges": len(s.city_merges),
        "country_rules": sum(1 for v in s.country_rules.values() if v.cities),
        "special": {k: sum(1 for v in special.values() if v == k) for k in sorted(special_names)},
    }

    details = {}
    for r in records:
        d, ds = eff[r.id]
        L = loc.get(r.id)
        details[r.id] = {
            "date": d.isoformat(timespec="seconds") if d else None,
            "date_source": ds,
            "gps_source": coords[r.id][1] if r.id in coords else "none",
            "place": ", ".join(x for x in (L.city, L.region, L.country) if x) if L else special.get(r.id, ""),
            "category": special.get(r.id, ""),
            "favorite": ", ".join(fav_tags.get(r.md5, [])) if r.md5 else "",
        }
    return Plan(ops=ops, tree=tree, stats=stats, details=details, similar_groups=groups)


def _walk(n: dict):
    yield n
    for c in n["children"]:
        yield from _walk(c)
