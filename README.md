# PhotoVault — Smart Photo Organizer

Local-first Windows desktop app that imports photos from an Android phone (ADB) or any folder, and organizes them into a clean **Year / Country / Region / City** vault — with a live preview, skip-already-imported, duplicate detection and full undo.

---

## Quick start

**Ready-made app:** download `PhotoVault-Setup.exe` from the [latest release](../../releases/latest) and run it
(installs for the current user, no admin rights; Windows may ask to confirm with *More info › Run anyway*).

**From source** (Python 3.11+):

```bash
pip install -r requirements.txt
python run.py              # native window
python run.py --browser    # in your browser
python run.py --serve      # server only, http://127.0.0.1:8765
```

### Connect the phone (Pixel 8 or any Android 8+)

1. Install [SDK Platform-Tools for Windows](https://developer.android.com/tools/releases/platform-tools) (unzip anywhere; PhotoVault auto-detects common locations, or set the folder in **Settings**).
2. Phone: *Settings › About phone* → tap **Build number** 7×, then *System › Developer options* → enable **USB debugging**.
3. Plug the USB cable, unlock the phone, tap **Allow**. The sidebar shows *Pixel 8 · Connected*.

> Why ADB rather than the Windows "Internal shared storage" (MTP) view? MTP is not a real file path (scripts can't read it), is slow, and drops large transfers. ADB is fast and reliable, and the phone's files are never modified.

---

## Features

| | |
|---|---|
| **Import** | From phone (ADB) or any folder / SD card / drive, subfolders included |
| **Preview first** | Nothing is written until you click Apply. Collapsible tree with counts + thumbnails |
| **Live settings** | Options grouped by topic (Folders · Names · Places · Apps & screenshots · Favorites · Duplicates), with picture choices and a live example path. Changes update the tree instantly (no rescan) |
| **Skip existing** | Files already in the vault are skipped (by content hash, or name + size) — even after renames/moves |
| **Reorganize** | Restructure an existing folder in place (move) or into a new vault (copy). Idempotent |
| **Undo** | Every operation is journaled; undo any import/reorganization from the Vault page |
| **Duplicates** | Exact (MD5) duplicates are imported once. Nothing is ever deleted |
| **Similar photos** (optional) | Before applying, **Similar photos…** finds bursts, re-saved copies, crops and light edits (perceptual hashes + colour histogram + capture time, offline). Each group is shown side by side; the sharpest, highest-resolution photo is suggested. Photos you set aside are not imported (or, when reorganizing in place, are moved to `Set_Aside/`). Sensitivity: strict / normal / loose |
| **Photos / Videos split** | Off, in each year (`2024/Photos/…`, `2024/Videos/…`) or at the end (`…/Paris/Videos/`). Media folders always come after the date. Video folders only appear where there are videos |
| **Places** | Offline reverse-geocoding (private, instant) or OpenStreetMap online (opt-in, cached) |
| **Manual city folders** | In the preview, every country found is listed: keep it automatic, or pick its main cities yourself and each photo goes to the **nearest** one (e.g. `2019/China/Chengdu`, `…/Chongqing`, `…/Shanghai`). Per import, never saved. Optional distance limit → `Other` |
| **City merges** | Group a nearby town into a chosen city folder (e.g. Versailles → Paris), saved per profile |
| **Media folder** | WhatsApp, Telegram, WeChat, LINE, Messenger, Instagram, Snapchat, edited/collage exports, AI images, downloads and other app files go to `<year>/Media/Pictures` or `<year>/Media/Videos`, no places. Editable list (folder names, `*` wildcards, target folder) |
| **Screenshots folder** | Screenshots and screen recordings go to their own `<year>/Screenshots` |
| **Favorites** | Extra **copies** in `<year>/Favorites/<album>` for the albums you made on the phone (`DCIM/Chongqing Best`…) and in `<year>/Favorites/Starred` for files starred in Google Photos / the gallery (read from Android's media database, Android 11+). Originals still go to their normal folder. Each album can be switched off in the preview |
| **Ignored folders** | Stickers, caches, thumbnails are never imported (nor copied from the phone). Editable |
| **Easy names** | `2024_08_15_Photo_143012.jpg`, `2024_12_05_Screenshot_125420.png`, `2024_08_15_WhatsApp_093044.jpg`: date, source, time of capture. Sorts chronologically, stable across re-runs |
| **Profiles** | Each phone / vault can keep its own rules |
| **Language** | Interface in English or French (Settings › Language; follows Windows the first time). Vault folder names don't change |
| **Formats** | JPG, HEIC/HEIF, PNG, WEBP, DNG, GIF… + MP4/MOV/3GP videos |

### Vault layout

```
Vault/
├── 2024/
│   ├── France/
│   │   ├── Île-de-France/
│   │   │   ├── Paris/                      ← ≥ min_photos_per_city → own folder
│   │   │   │   └── 2024_08_15_Photo_143012.jpg
│   │   │   └── 2024_08_22_Photo_101500.jpg ← small city (Versailles) stays at region level
│   │   └── Provence-Alpes-Côte d'Azur/Nice/
│   ├── Media/                              ← app files (not camera photos), no places
│   │   ├── Pictures/2024_08_15_WhatsApp_093044.jpg
│   │   └── Videos/2024_08_16_Instagram_201502.mp4
│   ├── Screenshots/2024_12_05_Screenshot_125420.png
│   ├── Favorites/                          ← copies; originals stay in the folders above
│   │   ├── Chongqing Best/2024_12_18_Photo_101158.jpg   ← album made on the phone
│   │   └── Starred/2024_08_23_Photo_114012.jpg          ← starred in Google Photos / Gallery
│   └── Unknown_Location/                   ← no GPS
├── 2023/Japan/Tokyo/                       ← region == city: not "Tokyo/Tokyo"
├── 2019/China/                             ← cities chosen manually in the preview
│   ├── Chengdu/                            ← incl. photos from Leshan, Dujiangyan… (nearest)
│   └── Shanghai/
└── Unknown_Date/                           ← no date at all
```

With the Photos/Videos split in each year, the place folders above sit under `2024/Photos/` and `2024/Videos/`, while
`Media/`, `Screenshots/` and `Favorites/` stay at the top of the year beside them; at the end, a `Videos/` subfolder
appears inside each folder that has videos. `Media/` always keeps its own `Pictures/` and `Videos/` folders.

Layouts: `Year/Country/Region/City` (default) · `Year/Country/City` · `Year/Month/Country/City` · `Year/Month`.
Naming (camera photos): `2024_08_15_Photo_143012` (default) · `15_08_2024_name` · `2024-08-15_name` · `20240815_143012_name` · original name.
Media files are always named `Year_Month_Day_Source_Time`. Same-second files get `_1`, `_2`… Renaming is idempotent:
PhotoVault recognises its own names, so re-running a reorganization changes nothing. Reorganizing a vault leaves
the Favorites copies as they are (a vault made by an older version, with `Favorites/`, `Media/` and `Screenshots/`
at the root, or split as `Photos/2024/…`, has them moved into the years); importing again never re-copies a favorite that is already there.

### Metadata fallback chain

- **Date**: EXIF `DateTimeOriginal` → `DateTimeDigitized` → `DateTime` → video container (`mvhd`) → file name (`PXL_20240815_…`, `IMG-20240815-WA…`, `Screenshot_2024-08-15…`) → file date (optional) → `Unknown_Date`
- **Location**: EXIF GPS → video ISO-6709 → borrowed from the nearest photo taken within N minutes (optional) → `Unknown_Location`

### Safety

- Never overwrites: collisions get `_1`, `_2`… (re-checked at write time); copies go through a temporary `.pvpart` file
- Phone files are only read. Optional checksum verification after each copy
- Undo deletes an imported copy only if it is unchanged; moved files go back only if their original place is free

---

## Architecture

```
 phone (ADB) / folder ─► sources ─► metadata ─► geocode ─► planner ─► preview (UI)
                            │           │                     ▲            │ apply
                            │     app cache (hashes,          │            ▼
                            │      places) — skip re-reads    │        executor ─► vault + journal
                            └── staging in vault/.photovault ─┘    vault index (SQLite) ◄┘
```

The **planner is a pure function** (records + settings + vault snapshot → operations + tree), so preview, dry-run, import, reorganize and the tests all share one code path, and re-planning is instant.

| File | Role |
|---|---|
| [run.py](run.py) | Launcher: native window (pywebview / WebView2), browser or headless |
| [photovault/api.py](photovault/api.py) | FastAPI REST + Server-Sent Events (live progress), serves the UI |
| [photovault/jobs.py](photovault/jobs.py) | Background jobs: scan → plan → apply, undo, re-index |
| [photovault/sources.py](photovault/sources.py) | Local folders and ADB (batched `adb pull` into the vault's staging folder) |
| [photovault/metadata.py](photovault/metadata.py) | EXIF/HEIC/MP4 date & GPS, MD5, pHash |
| [photovault/geocode.py](photovault/geocode.py) | Offline GeoNames k-d tree / online Nominatim |
| [photovault/planner.py](photovault/planner.py) | Folder tree, naming, skip/duplicate/collision rules |
| [photovault/similar.py](photovault/similar.py) | Similar-photo features (pHash, dHash, colour histogram, sharpness) and grouping |
| [photovault/index.py](photovault/index.py) | SQLite: vault index + journal, app cache |
| [photovault/config.py](photovault/config.py) | Settings & profiles (Pydantic + TOML) |
| [web/](web/) | UI — plain HTML/CSS/JS, no build step, works offline |

**Data locations**
- `<vault>\.photovault\` — index, operation journal, phone staging (hidden folder)
- `%APPDATA%\PhotoVault\` — profiles and app settings
- `%LOCALAPPDATA%\PhotoVault\` — cache (hashes, places, thumbnails) and `photovault.log`

**Performance**: an import is bound by USB/disk speed (~30–40 MB/s over ADB). Hashing and image decoding run in C (hashlib, Pillow/libheif) across a thread pool; files seen in earlier scans are not re-read or re-pulled.

---

## Development

```bash
python -m pytest -q                                   # tests
python assets/make_icon.py                            # regenerate the icon
python assets/build_population.py                     # refresh city-search ranking data (GeoNames, CC-BY)
python -m PyInstaller photovault.spec --noconfirm     # build dist/PhotoVault/PhotoVault.exe
iscc /DAppVersion=1.0.0 installer.iss                 # installer: dist/installer/PhotoVault-Setup.exe (Inno Setup 6)
```

### Releasing

Builds run on GitHub Actions ([.github/workflows/release.yml](.github/workflows/release.yml)): tests, app, installer.

1. Set the new version in [photovault/__init__.py](photovault/__init__.py) and commit.
2. `git tag v1.2.3 && git push origin main v1.2.3`. The tag must match `__version__`.
3. The workflow publishes a GitHub Release with `PhotoVault-Setup.exe`. The download page links to the latest one.

To try a build without releasing: *Actions › Release › Run workflow*; the installer is attached to the run.

The website (English at `/`, French at `/fr/`) is generated into [docs/](docs/) from [site/](site/) and served by
GitHub Pages (*Settings › Pages › Deploy from a branch › main, /docs*). After changing a text in
[site/build.py](site/build.py), the template or the version, rebuild it and commit `docs/`:

```bash
python site/build.py --url https://<github-user>.github.io/PhotoVault
```

## License

MIT
