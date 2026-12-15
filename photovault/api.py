"""FastAPI app: REST endpoints + Server-Sent Events, and serves the web UI."""
from __future__ import annotations

import asyncio
import io
import json
import os
import subprocess
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal, Optional

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import __version__, config, geocode
from .config import RENAME_PRESETS, ApplySettings, Profile
from .index import VaultIndex
from .jobs import JobManager, export_plan
from .sources import Adb, AdbError, find_adb, list_drives, list_local_dirs, quick_places

WEB_DIR = Path(__file__).resolve().parent.parent / "web"
THUMB_DIR = config.CACHE_DIR / "thumbs"

@asynccontextmanager
async def lifespan(_app):
    geocode.warmup()  # load the offline geocoder in the background
    yield


app = FastAPI(title="PhotoVault", version=__version__, lifespan=lifespan)
jobs = JobManager()


@app.middleware("http")
async def local_only(request: Request, call_next):
    # Guard against DNS-rebinding: this API exposes the local filesystem.
    host = (request.headers.get("host") or "").split(":")[0]
    if host not in ("127.0.0.1", "localhost", "testserver"):
        return PlainTextResponse("Forbidden", status_code=403)
    return await call_next(request)


def _job(jid: str):
    try:
        return jobs.get(jid)
    except KeyError:
        raise HTTPException(404, "Job not found (the app may have restarted)")


# ------------------------------------------------------------------ status / settings


@app.get("/api/status")
def status():
    exe = find_adb()
    out = {"version": __version__, "adb": {"path": exe, "ok": False, "version": "", "error": ""},
           "profiles": config.list_profiles(), "app": config.load_app_settings().model_dump(),
           "rename_presets": RENAME_PRESETS}
    if exe:
        try:
            out["adb"]["version"] = Adb(exe).version()
            out["adb"]["ok"] = True
        except AdbError as e:
            out["adb"]["error"] = str(e)
    return out


class LanguageIn(BaseModel):
    language: Literal["en", "fr"]


@app.post("/api/app/language")
def set_language(body: LanguageIn):
    s = config.load_app_settings()
    s.language = body.language
    config.save_app_settings(s)
    return {"language": s.language}


class AdbPathIn(BaseModel):
    path: str


@app.post("/api/adb/path")
def set_adb_path(body: AdbPathIn):
    s = config.load_app_settings()
    s.adb_path = body.path.strip().strip('"')
    config.save_app_settings(s)
    exe = find_adb()
    if not exe:
        raise HTTPException(400, "adb.exe not found at that location")
    return {"path": exe}


@app.get("/api/adb/devices")
def adb_devices():
    try:
        return {"devices": Adb().devices()}
    except AdbError as e:
        raise HTTPException(400, str(e))


@app.get("/api/adb/ls")
def adb_ls(serial: str, path: str = "/sdcard"):
    try:
        return {"path": "/" + path.strip("/"), "dirs": Adb().ls_dirs(serial, path)}
    except AdbError as e:
        raise HTTPException(400, str(e))


@app.get("/api/fs/ls")
def fs_ls(path: str = ""):
    if not path:
        return {"path": "", "dirs": [], "drives": list_drives(), "places": quick_places()}
    p = Path(path)
    if not p.is_dir():
        raise HTTPException(404, "Folder not found")
    parent = str(p.parent) if p.parent != p else ""
    return {"path": str(p), "parent": parent, "dirs": list_local_dirs(str(p)),
            "is_vault": (p / config.VAULT_META).is_dir()}


class MkdirIn(BaseModel):
    path: str


@app.post("/api/fs/mkdir")
def fs_mkdir(body: MkdirIn):
    try:
        Path(body.path).mkdir(parents=True, exist_ok=True)
    except OSError as e:
        raise HTTPException(400, str(e))
    return {"path": body.path}


@app.post("/api/open")
def open_path(body: MkdirIn):
    p = Path(body.path)
    if not p.exists():
        raise HTTPException(404, "Not found")
    if os.name == "nt":
        if p.is_file():
            subprocess.Popen(["explorer", "/select,", str(p)])
        else:
            os.startfile(str(p))  # noqa: S606 - opening a local folder for the user
    return {"ok": True}


# ------------------------------------------------------------------ profiles


@app.get("/api/profiles/{name}")
def get_profile(name: str):
    if name == "__defaults__":
        return Profile().model_dump()
    return config.load_profile(name).model_dump()


@app.put("/api/profiles/{name}")
def put_profile(name: str, profile: Profile):
    profile.name = name
    profile.plan.country_rules = {}  # manual city folders are chosen per import, never saved
    config.save_profile(profile)
    s = config.load_app_settings()
    s.last_profile = name
    config.save_app_settings(s)
    return {"ok": True, "profiles": config.list_profiles()}


@app.delete("/api/profiles/{name}")
def del_profile(name: str):
    config.delete_profile(name)
    return {"profiles": config.list_profiles()}


# ------------------------------------------------------------------ jobs


class ScanIn(BaseModel):
    kind: Literal["import", "reorganize"] = "import"
    source_kind: Literal["adb", "local"] = "local"
    source: str
    serial: str = ""
    dest: str = ""
    inplace: bool = False
    profile: Profile = Profile()


@app.post("/api/jobs/scan")
def start_scan(body: ScanIn):
    if body.kind == "import" and not body.dest:
        raise HTTPException(400, "Choose a destination vault folder")
    if body.kind == "reorganize":
        body.source_kind = "local"
        if not body.inplace and not body.dest:
            raise HTTPException(400, "Choose where the reorganized vault should go")
    if body.source_kind == "adb" and not body.serial:
        raise HTTPException(400, "No phone selected")
    if body.source_kind == "local" and not Path(body.source).is_dir():
        raise HTTPException(400, "Source folder not found")
    params = body.model_dump(exclude={"profile"})
    body.profile.plan.country_rules = {}  # a new scan always starts with automatic city folders
    job = jobs.scan(body.kind, params, body.profile)
    return job.snapshot()


@app.get("/api/jobs/{jid}")
def job_status(jid: str):
    return _job(jid).snapshot()


@app.get("/api/jobs/{jid}/events")
async def job_events(jid: str, request: Request):
    job = _job(jid)

    async def stream():
        last = -1
        idle = 0
        while True:
            if await request.is_disconnected():
                return
            if job.version != last:
                last = job.version
                idle = 0
                yield f"data: {json.dumps(job.snapshot())}\n\n"
            else:
                idle += 1
                if idle % 60 == 0:
                    yield ": keep-alive\n\n"
            await asyncio.sleep(0.25)

    return StreamingResponse(stream(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.post("/api/jobs/{jid}/cancel")
def job_cancel(jid: str):
    _job(jid).cancel_flag.set()
    return {"ok": True}


@app.delete("/api/jobs/{jid}")
def job_discard(jid: str):
    jobs.discard(_job(jid))
    return {"ok": True}


class PlanIn(BaseModel):
    profile: Profile


@app.post("/api/jobs/{jid}/plan")
def job_replan(jid: str, body: PlanIn):
    job = _job(jid)
    try:
        jobs.replan(job, body.profile)
    except RuntimeError as e:
        raise HTTPException(409, str(e))
    return job.snapshot()


@app.get("/api/jobs/{jid}/plan")
def job_plan(jid: str):
    job = _job(jid)
    if not job.plan:
        raise HTTPException(409, "No plan yet")
    return {"tree": job.plan.tree, "stats": job.plan.stats, "settings": job.profile.plan.model_dump(),
            "similar_done": job.similar_done, "similar_on": job.similar_on,
            "vault": str(Path(job.params["source"] if job.params.get("inplace") else job.params["dest"]))}


_FILTERS = {
    "skipped": lambda op: op.action == "skip_existing",
    "duplicates": lambda op: op.action == "skip_duplicate" or op.duplicate_of >= 0,
    "errors": lambda op: op.action == "error",
    "similar": lambda op: op.similar_group >= 0,
    "set_aside": lambda op: op.action == "skip_similar" or op.dest_rel.startswith("Set_Aside/"),
    "no_date": None, "no_gps": None,
}


@app.get("/api/jobs/{jid}/files")
def job_files(jid: str, path: Optional[str] = None, filter: Optional[str] = None, limit: int = 600):
    job = _job(jid)
    if not job.plan:
        raise HTTPException(409, "No plan yet")
    plan = job.plan
    by_id = {r.id: r for r in job.records}
    out = []
    for op in plan.ops:
        d = plan.details[op.record_id]
        dest, action = op.dest_rel, op.action
        if path is not None:
            want = path.strip("/").lower()
            fav = next((f for f in op.favorites if not want or f.lower().startswith(want + "/")), None)
            if op.action in ("copy", "move", "unchanged") and (not want or op.dest_rel.lower().startswith(want + "/")):
                pass
            elif fav:  # shown inside Favorites/<album>/ as the extra copy it is
                dest, action = fav, "copy"
            else:
                continue
        elif filter == "favorites":
            if not op.favorites:
                continue
            dest = op.favorites[0]
        elif filter:
            if filter == "no_date":
                if d["date_source"] not in ("none", "mtime"):
                    continue
            elif filter == "no_gps":
                if d["gps_source"] != "none" or d.get("category"):
                    continue
            elif filter == "special":
                if not d.get("category"):
                    continue
            elif not _FILTERS.get(filter, lambda o: True)(op):
                continue
        r = by_id[op.record_id]
        out.append({"id": r.id, "name": r.name, "dest": dest, "action": action, "reason": op.reason,
                    "favorites": op.favorites,
                    "size": r.size, "video": r.is_video, "source": job.entries[r.id].path,
                    "duplicate_of": by_id[op.duplicate_of].name if op.duplicate_of >= 0 else None,
                    "similar_group": op.similar_group, **d})
    if filter == "similar":
        out.sort(key=lambda f: f["similar_group"])
    else:
        out.sort(key=lambda f: (f["date"] or "", f["name"]))
    return {"files": out[:limit], "total": len(out)}


@app.get("/api/jobs/{jid}/thumb/{rid}")
def job_thumb(jid: str, rid: int, s: int = 320):
    job = _job(jid)
    r = next((x for x in job.records if x.id == rid), None)
    if not r or not r.local_path or r.is_video or not os.path.exists(r.local_path):
        raise HTTPException(404)
    THUMB_DIR.mkdir(parents=True, exist_ok=True)
    s = 1600 if s > 640 else 640 if s > 320 else 320
    cached = THUMB_DIR / f"{r.md5 or rid}{'' if s == 320 else f'_{s}'}.jpg"
    if not cached.exists():
        from PIL import Image, ImageOps

        try:
            with Image.open(r.local_path) as img:
                img.draft("RGB", (s + 80, s + 80))
                img = ImageOps.exif_transpose(img).convert("RGB")
                img.thumbnail((s, s))
                buf = io.BytesIO()
                img.save(buf, "JPEG", quality=78)
            cached.write_bytes(buf.getvalue())
        except Exception:
            raise HTTPException(415)
    return FileResponse(cached, media_type="image/jpeg", headers={"Cache-Control": "max-age=86400"})


class SimilarIn(BaseModel):
    sensitivity: Literal["strict", "normal", "loose"] = "normal"


@app.post("/api/jobs/{jid}/similar")
def job_similar_start(jid: str, body: SimilarIn):
    job = _job(jid)
    try:
        jobs.find_similar(job, body.sensitivity)
    except RuntimeError as e:
        raise HTTPException(409, str(e))
    return job.snapshot()


@app.get("/api/jobs/{jid}/similar")
def job_similar(jid: str):
    job = _job(jid)
    if not job.plan:
        raise HTTPException(409, "No plan yet")
    by_id = {r.id: r for r in job.records}
    ops = {op.record_id: op for op in job.plan.ops}
    groups = []
    for g in job.similar:
        top_sharp = max(g["features"][i]["sharp"] for i in g["ids"]) or 1
        items = []
        for i in g["ids"]:
            r, f, d = by_id[i], g["features"][i], job.plan.details.get(i, {})
            items.append({"id": i, "name": r.name, "size": r.size, "w": f["w"], "h": f["h"],
                          "sharpness": round(100 * f["sharp"] / top_sharp), "date": d.get("date"),
                          "place": d.get("place", ""), "dest": ops[i].dest_rel, "best": i == g["best"],
                          "set_aside": i in job.set_aside})
        groups.append({"ids": g["ids"], "best": g["best"], "items": items})
    return {"groups": groups, "sensitivity": job.similar_sensitivity, "set_aside": sorted(job.set_aside),
            "reviewed": sorted(job.reviewed), "enabled": job.similar_on,
            "photos": sum(len(g["ids"]) for g in groups)}


class SimilarChoiceIn(BaseModel):
    set_aside: Optional[list[int]] = None   # omitted: keep the current choices
    reviewed: Optional[list[int]] = None    # group indexes the user has looked at
    enabled: Optional[bool] = None          # False: keep every photo, choices are remembered


@app.post("/api/jobs/{jid}/similar/choice")
def job_similar_choice(jid: str, body: SimilarChoiceIn):
    job = _job(jid)
    try:
        jobs.choose_similar(job, None if body.set_aside is None else set(body.set_aside),
                            None if body.reviewed is None else set(body.reviewed), body.enabled)
    except RuntimeError as e:
        raise HTTPException(409, str(e))
    return job.snapshot()


@app.get("/api/jobs/{jid}/export")
def job_export(jid: str, fmt: Literal["json", "txt"] = "json"):
    job = _job(jid)
    if not job.plan:
        raise HTTPException(409, "No plan yet")
    body = export_plan(job, fmt)
    return Response(body, media_type="application/json" if fmt == "json" else "text/plain",
                    headers={"Content-Disposition": f'attachment; filename="photovault-plan.{fmt}"'})


class ApplyIn(BaseModel):
    apply: ApplySettings = ApplySettings()


@app.post("/api/jobs/{jid}/apply")
def job_apply(jid: str, body: ApplyIn):
    job = _job(jid)
    try:
        jobs.apply(job, body.apply)
    except RuntimeError as e:
        raise HTTPException(409, str(e))
    return job.snapshot()


@app.get("/api/jobs/{jid}/places")
def job_places(jid: str, country: str):
    """Cities detected in this scan for one country (to pick manual city folders from)."""
    job = _job(jid)
    found: dict[str, dict] = {}
    for r in job.records:
        if r.lat is None:
            continue
        L = job.locations.get((r.lat, r.lon))
        if not L or L.country != country or not L.city:
            continue
        f = found.setdefault(L.city, {"name": L.city, "region": L.region, "count": 0, "lat": 0.0, "lon": 0.0})
        f["count"] += 1
        f["lat"] += r.lat
        f["lon"] += r.lon
    for f in found.values():
        f["lat"], f["lon"] = round(f["lat"] / f["count"], 5), round(f["lon"] / f["count"], 5)
    return {"places": sorted(found.values(), key=lambda f: -f["count"])}


# ------------------------------------------------------------------ geo lookup


@app.get("/api/geo/countries")
def geo_countries():
    return {"countries": geocode.countries()}


@app.get("/api/geo/cities")
def geo_cities(country: str, q: str = ""):
    return {"cities": geocode.search_cities(country, q)}


# ------------------------------------------------------------------ vault


@app.get("/api/vault")
def vault_info(path: str):
    p = Path(path)
    if not p.is_dir():
        return {"exists": False, "missing": True, "stats": None, "sessions": []}
    if not (p / config.VAULT_META / "index.db").exists():
        return {"exists": False, "missing": False, "stats": None, "sessions": []}
    vi = VaultIndex(p)
    try:
        return {"exists": True, "stats": vi.stats(), "sessions": vi.sessions()}
    finally:
        vi.close()


class VaultOpIn(BaseModel):
    path: str
    session: int = 0


@app.post("/api/vault/undo")
def vault_undo(body: VaultOpIn):
    return jobs.undo(body.path, body.session).snapshot()


@app.post("/api/vault/reindex")
def vault_reindex(body: VaultOpIn):
    return jobs.reindex(body.path).snapshot()


# ------------------------------------------------------------------ static UI


@app.get("/")
def index():
    return FileResponse(WEB_DIR / "index.html", headers={"Cache-Control": "no-cache"})


app.mount("/", StaticFiles(directory=str(WEB_DIR)), name="web")


@app.exception_handler(Exception)
async def _err(request: Request, exc: Exception):
    return JSONResponse({"detail": str(exc)}, status_code=500)
