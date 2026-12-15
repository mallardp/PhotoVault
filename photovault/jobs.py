"""Background jobs: scan -> plan (preview) -> apply, plus undo and re-index.

Each job runs in its own thread and exposes a snapshot (phase, progress, ETA) that the
API streams to the UI with Server-Sent Events.
"""
from __future__ import annotations

import json
import os
import shutil
import threading
import time
import traceback
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Literal, Optional

from . import geocode
from .config import VAULT_META, ApplySettings, Profile, folder_matcher
from .index import VaultIndex, app_cache
from .metadata import extract, md5_file, valid_gps
from .models import Location, MediaRecord, PlanOp
from .planner import Plan, VaultSnapshot, build_plan
from .sources import AdbSource, Entry, LocalSource

JobKind = Literal["import", "reorganize", "undo", "reindex"]

_CACHE_FIELDS = ("md5", "phash", "is_video", "date_source", "lat", "lon", "gps_source")


class Cancelled(Exception):
    pass


@dataclass
class Job:
    kind: JobKind
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:10])
    state: str = "running"          # running | ready | done | error | cancelled
    phase: str = "starting"
    message: str = ""
    done: int = 0
    total: int = 0
    bytes_done: int = 0
    bytes_total: int = 0
    phase_started: float = field(default_factory=time.time)
    started: float = field(default_factory=time.time)
    error: str = ""
    version: int = 0
    # payload
    params: dict = field(default_factory=dict)
    profile: Profile = field(default_factory=Profile)
    records: list[MediaRecord] = field(default_factory=list)
    entries: dict[int, Entry] = field(default_factory=dict)
    locations: dict[tuple[float, float], Location] = field(default_factory=dict)
    geo_provider: str = ""
    ignored: int = 0
    plan: Optional[Plan] = None
    similar: list[dict] = field(default_factory=list)   # [{"ids": [...], "best": id}] from the review
    similar_sensitivity: str = ""
    similar_done: bool = False
    set_aside: set[int] = field(default_factory=set)    # similar photos the user chose not to keep
    similar_on: bool = True                             # off: choices are kept but nothing is set aside
    reviewed: set[int] = field(default_factory=set)     # indexes of the groups the user has looked at
    report: dict = field(default_factory=dict)
    source: object = None
    cancel_flag: threading.Event = field(default_factory=threading.Event)
    lock: threading.Lock = field(default_factory=threading.Lock)

    # ---- progress helpers
    def set_phase(self, phase: str, total: int = 0, bytes_total: int = 0, message: str = "") -> None:
        with self.lock:
            self.phase, self.total, self.done = phase, total, 0
            self.bytes_total, self.bytes_done = bytes_total, 0
            self.message, self.phase_started = message, time.time()
            self.version += 1

    def tick(self, n: int = 1, nbytes: int = 0, message: str = "") -> None:
        with self.lock:
            self.done += n
            self.bytes_done += nbytes
            if message:
                self.message = message
            self.version += 1

    def check(self) -> None:
        if self.cancel_flag.is_set():
            raise Cancelled()

    def cancelled(self) -> bool:
        return self.cancel_flag.is_set()

    def snapshot(self) -> dict:
        with self.lock:
            el = time.time() - self.phase_started
            if self.bytes_total and self.bytes_done:
                frac = self.bytes_done / self.bytes_total
            elif self.total:
                frac = self.done / self.total
            else:
                frac = 0.0
            eta = el / frac - el if 0.02 < frac < 1 and el > 1.5 else None
            return {
                "id": self.id, "kind": self.kind, "state": self.state, "phase": self.phase,
                "message": self.message, "done": self.done, "total": self.total,
                "bytes_done": self.bytes_done, "bytes_total": self.bytes_total,
                "fraction": round(min(frac, 1.0), 4), "eta": round(eta) if eta else None,
                "rate": round(self.bytes_done / el) if el > 0.5 and self.bytes_done else None,
                "elapsed": round(time.time() - self.started), "error": self.error, "version": self.version,
                "params": self.params, "has_plan": self.plan is not None, "report": self.report,
            }


class JobManager:
    def __init__(self):
        self.jobs: dict[str, Job] = {}

    def get(self, jid: str) -> Job:
        j = self.jobs.get(jid)
        if not j:
            raise KeyError(jid)
        return j

    def _spawn(self, job: Job, fn, *args) -> Job:
        self.jobs[job.id] = job

        def runner():
            try:
                fn(job, *args)
            except Cancelled:
                job.state, job.phase = "cancelled", "cancelled"
            except Exception as e:  # report everything to the UI, never crash the server
                traceback.print_exc()
                job.state, job.error = "error", str(e) or e.__class__.__name__
            finally:
                job.version += 1

        threading.Thread(target=runner, daemon=True, name=f"job-{job.id}").start()
        return job

    # ------------------------------------------------------------------ scan

    def scan(self, kind: Literal["import", "reorganize"], params: dict, profile: Profile) -> Job:
        job = Job(kind=kind, params=params, profile=profile)
        return self._spawn(job, _run_scan)

    def replan(self, job: Job, profile: Profile) -> None:
        if job.state not in ("ready", "error") or not job.records:
            raise RuntimeError("Job is not ready for planning")
        job.profile = profile
        job.state = "running"
        self._spawn_existing(job, _run_plan)

    def apply(self, job: Job, settings: ApplySettings) -> None:
        if job.state != "ready" or not job.plan:
            raise RuntimeError("Nothing to apply — run a preview first")
        job.profile.apply = settings
        job.state = "running"
        self._spawn_existing(job, _run_apply)

    def find_similar(self, job: Job, sensitivity: str) -> None:
        if job.state != "ready" or not job.plan:
            raise RuntimeError("Run a preview first")
        job.similar_sensitivity = sensitivity
        job.state = "running"
        self._spawn_existing(job, _run_similar)

    def choose_similar(self, job: Job, set_aside: Optional[set[int]] = None,
                       reviewed: Optional[set[int]] = None, enabled: Optional[bool] = None) -> None:
        if set_aside is not None:
            in_groups = {i for g in job.similar for i in g["ids"]}  # a whole group may be set aside
            job.set_aside = set_aside & in_groups
        if reviewed is not None:
            job.reviewed = {i for i in reviewed if 0 <= i < len(job.similar)}
        if enabled is not None:
            job.similar_on = enabled
        self.replan(job, job.profile)

    def _spawn_existing(self, job: Job, fn) -> None:
        job.cancel_flag.clear()
        job.error = ""
        self._spawn(job, fn)

    def discard(self, job: Job) -> None:
        """Forget a job; free the phone staging copies if nothing was applied."""
        job.cancel_flag.set()
        if job.state != "done" and hasattr(job.source, "cleanup"):
            job.source.cleanup()
        self.jobs.pop(job.id, None)

    def undo(self, vault: str, session: int) -> Job:
        return self._spawn(Job(kind="undo", params={"vault": vault, "session": session}), _run_undo)

    def reindex(self, vault: str) -> Job:
        return self._spawn(Job(kind="reindex", params={"vault": vault}), _run_reindex)


# ====================================================================== workers


def _vault_root(job: Job) -> Path:
    p = job.params
    if job.kind == "reorganize" and p.get("inplace"):
        return Path(p["source"])
    return Path(p["dest"])


def _mode(job: Job) -> str:
    if job.kind == "import":
        return "import"
    return "reorganize_inplace" if job.params.get("inplace") else "reorganize_copy"


def _make_source(job: Job):
    p, scan = job.params, job.profile.scan
    if p.get("source_kind") == "adb":
        staging = Path(p["dest"]) / VAULT_META / "staging"
        return AdbSource(p["serial"], p["source"], str(staging), scan.include_videos)
    return LocalSource(p["source"], scan.include_videos)


def _run_scan(job: Job) -> None:
    p, scan = job.params, job.profile.scan
    src = job.source = _make_source(job)
    vault_root = _vault_root(job)
    if job.kind == "reorganize" and not p.get("inplace"):
        if Path(p["dest"]).resolve() == Path(p["source"]).resolve():
            raise ValueError("Destination is the same as the folder to reorganize — use 'in place' instead.")
    vault_root.mkdir(parents=True, exist_ok=True)

    # 1. list ------------------------------------------------------------
    job.set_phase("listing", message=f"Listing {src.describe()}")
    entries = src.list(job.cancelled)
    job.check()
    is_ignored = folder_matcher(scan.ignored_folders)
    # stickers, caches…: dropped before anything is read or pulled from the phone
    kept = [e for e in entries if not any(is_ignored(x) for x in e.rel_dir.split("/") if x)]
    job.ignored = len(entries) - len(kept)
    entries = kept
    if not entries:
        raise ValueError("No photos or videos found in the selected source.")

    # 2. vault index (so we know what's already there) ----------------------
    job.set_phase("indexing", message="Checking vault contents")
    vi = VaultIndex(vault_root)
    vi.reconcile(lambda i, n, name: (setattr(job, "total", n), setattr(job, "done", i), setattr(job, "message", name),
                                     setattr(job, "version", job.version + 1)), job.cancelled)
    vault_md5 = vi.md5_set()
    vi.close()
    job.check()

    # 3. metadata ----------------------------------------------------------
    cache = app_cache()
    records: list[MediaRecord] = []
    need: list[Entry] = []
    rec_by_key: dict[str, MediaRecord] = {}
    # the source root's own name counts too (importing "/sdcard/Pictures/Screenshots" directly)
    root_name = str(src.root).replace("\\", "/").rstrip("/").rsplit("/", 1)[-1]
    for i, e in enumerate(entries):
        r = MediaRecord(id=i, source_key=e.key, name=e.name, size=e.size, mtime=e.mtime, rel_dir=e.rel_dir,
                        src_dir="/".join(x for x in (root_name, e.rel_dir) if x), starred=e.starred)
        job.entries[i] = e
        records.append(r)
        rec_by_key[e.key] = r
        hit = cache.get_source(e.key, e.size, e.mtime)
        if hit and (hit.get("phash") or not scan.perceptual_dupes or hit.get("is_video")):
            for k in _CACHE_FIELDS:
                setattr(r, k, hit.get(k, getattr(r, k)))
            if r.lat is not None and not valid_gps(r.lat, r.lon):  # cached by an older version (NaN from 0/0 GPS)
                r.lat = r.lon = None
                r.gps_source = "none"
            r.taken = datetime.fromisoformat(hit["taken"]) if hit.get("taken") else None
            r.local_path = src.local_path(e) or ""
            # pull phone files now only if they may be imported (thumbnails + instant apply later)
            if not r.local_path and r.md5 not in vault_md5:
                need.append(e)
        else:
            need.append(e)

    cached = len(entries) - len(need)
    job.set_phase("reading", total=len(need), bytes_total=sum(e.size for e in need),
                  message=f"{cached} files known from previous scans" if cached else "")
    workers = scan.workers or min(8, (os.cpu_count() or 4))
    fresh: list[tuple[str, int, float, dict]] = []
    fresh_lock = threading.Lock()

    def flush() -> None:
        with fresh_lock:
            batch, fresh[:] = list(fresh), []
        if batch:
            cache.put_sources(batch)

    def work(e: Entry, lp: str) -> None:
        r = rec_by_key[e.key]
        already = bool(r.md5)
        r.local_path = lp
        if not lp:
            r.error = "could not read file from source"
        elif not already:
            extract(r, perceptual=scan.perceptual_dupes)
            if not r.error:
                d = {k: getattr(r, k) for k in _CACHE_FIELDS}
                d["taken"] = r.taken.isoformat() if r.taken else None
                with fresh_lock:
                    fresh.append((e.key, e.size, e.mtime, d))
        job.tick(1, e.size, e.name)

    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = []
        for e, lp in src.fetch(need, cancelled=job.cancelled):
            job.check()
            futures.append(pool.submit(work, e, lp))
            if len(fresh) >= 500:
                flush()
        try:
            for f in futures:
                job.check()
                f.result()
        finally:
            flush()
    job.check()
    job.records = records
    _run_plan(job)


def _run_plan(job: Job) -> None:
    s = job.profile.plan
    provider = f"{s.geocoding}:{s.language}"
    coords = [(r.lat, r.lon) for r in job.records if r.lat is not None and r.lon is not None]
    if provider != job.geo_provider or any(c not in job.locations for c in coords):
        job.set_phase("geocoding", total=len(set(coords)), message="Resolving places")
        job.locations = geocode.resolve(
            coords, s.geocoding, s.language,
            progress=lambda i, n, m: (setattr(job, "done", i), setattr(job, "message", m),
                                      setattr(job, "version", job.version + 1)),
            cancelled=job.cancelled)
        job.geo_provider = provider
    job.check()
    job.set_phase("planning")
    vi = VaultIndex(_vault_root(job))
    snap = VaultSnapshot.from_rows(vi.path_rows())
    vi.close()
    job.plan = build_plan(job.records, s, job.locations, snap, _mode(job),
                          similar=[g["ids"] for g in job.similar],
                          set_aside=job.set_aside if job.similar_on else set())
    job.plan.stats["ignored"] = job.ignored
    job.state, job.phase, job.message = "ready", "preview", ""
    job.version += 1


# ---------------------------------------------------------------------- similar photos


def _run_similar(job: Job) -> None:
    """Fingerprint the photos that will end up in the vault, then group the visually similar ones.
    Cancelling only stops this analysis: the preview stays as it was."""
    try:
        _find_similar(job)
    except Cancelled:
        job.state, job.phase, job.message = "ready", "preview", ""


def _find_similar(job: Job) -> None:
    from . import similar

    plan = job.plan
    assert plan
    keep_actions = ("copy", "move", "unchanged", "skip_similar")
    cands = [r for r, op in zip(job.records, plan.ops)
             if op.action in keep_actions and not r.is_video and r.local_path and os.path.exists(r.local_path)]
    job.set_phase("similar", total=len(cands), bytes_total=0, message="")
    cache = app_cache()
    feats: dict[int, dict] = {}
    fresh: list[tuple[str, int, float, dict]] = []
    todo = []
    for r in cands:
        hit = cache.get_source(r.source_key, r.size, r.mtime) or {}
        f = hit.get("sim")
        if f and f.get("v") == similar.FEATURE_VERSION:
            feats[r.id] = f
            job.tick(1)
        else:
            todo.append((r, hit))

    def work(item):
        r, hit = item
        try:
            f = similar.features(r.local_path)
        except Exception:
            f = None
        return r, hit, f

    workers = job.profile.scan.workers or min(8, (os.cpu_count() or 4))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for r, hit, f in pool.map(work, todo):
            job.check()
            if f:
                feats[r.id] = f
                if hit:
                    fresh.append((r.source_key, r.size, r.mtime, {**hit, "sim": f}))
            job.tick(1, message=r.name)
            if len(fresh) >= 300:
                cache.put_sources(fresh)
                fresh = []
    if fresh:
        cache.put_sources(fresh)
    job.check()

    by_id = {r.id: r for r in job.records}
    when = {}
    for r in cands:
        d = plan.details.get(r.id, {}).get("date")
        src = plan.details.get(r.id, {}).get("date_source")
        when[r.id] = datetime.fromisoformat(d).timestamp() if d and src not in ("mtime", "none") else None
    groups = similar.find_groups([(r.id, feats.get(r.id), when[r.id]) for r in cands], job.similar_sensitivity)
    out = []
    for g in groups:
        scored = {i: similar.quality(feats[i], by_id[i].size, by_id[i].name) for i in g}
        g = sorted(g, key=lambda i: (when[i] or 0, by_id[i].name))
        out.append({"ids": g, "best": max(g, key=lambda i: scored[i]), "features": {i: feats[i] for i in g},
                    "scores": scored})
    out.sort(key=lambda x: min((when[i] or 0) for i in x["ids"]))
    job.similar = out
    job.similar_done = True
    job.set_aside, job.reviewed, job.similar_on = set(), set(), True
    _run_plan(job)


# ---------------------------------------------------------------------- apply


def _free_path(p: Path) -> Path:
    if not p.exists():
        return p
    n = 1
    while True:
        cand = p.with_name(f"{p.stem}_{n}{p.suffix}")
        if not cand.exists():
            return cand
        n += 1


def _copy(src: str, dst: Path) -> None:
    tmp = dst.with_name(dst.name + ".pvpart")
    shutil.copy2(src, tmp)
    os.replace(tmp, dst)


def _move(src: str, dst: Path) -> None:
    try:
        os.rename(src, dst)  # same volume: instant
    except OSError:
        _copy(src, dst)
        os.remove(src)


def _remove_empty_dirs(root: Path) -> int:
    removed = 0
    for dirpath, dirnames, filenames in os.walk(root, topdown=False):
        d = Path(dirpath)
        if d == root or VAULT_META in d.relative_to(root).parts:
            continue
        try:
            if not any(d.iterdir()):
                d.rmdir()
                removed += 1
        except OSError:
            pass
    return removed


def _run_apply(job: Job) -> None:
    plan, prof, p = job.plan, job.profile, job.params
    assert plan
    vault_root = _vault_root(job)
    src = job.source or _make_source(job)
    by_id = {r.id: r for r in job.records}
    writes = [op for op in plan.ops if op.writes or op.favorites]
    n_files = sum(int(op.writes) + len(op.favorites) for op in writes)
    is_adb = p.get("source_kind") == "adb"
    inplace = _mode(job) == "reorganize_inplace"
    move_originals = inplace or (not is_adb and prof.apply.operation == "move")

    vi = VaultIndex(vault_root)
    sid = vi.start_session(job.kind, p.get("source", ""), {"mode": _mode(job), "plan": prof.plan.model_dump(),
                                                          "apply": prof.apply.model_dump()})
    # fetch phone files that were not pulled during the scan (cached as known, then settings changed)
    missing = [job.entries[op.record_id] for op in writes if not by_id[op.record_id].local_path]
    if missing:
        job.set_phase("pulling", total=len(missing), bytes_total=sum(e.size for e in missing))
        by_key = {r.source_key: r for r in job.records}
        for e, lp in src.fetch(missing, cancelled=job.cancelled):
            job.check()
            by_key[e.key].local_path = lp
            job.tick(1, e.size, e.name)

    job.set_phase("writing", total=n_files,
                  bytes_total=sum(by_id[o.record_id].size * (int(o.writes) + len(o.favorites)) for o in writes))
    errors: list[dict] = []
    done_rows: list[tuple] = []
    removed_paths: list[str] = []
    written = favs = 0
    t0 = time.time()
    try:
        for op in writes:
            if job.cancelled():
                break
            r = by_id[op.record_id]
            d = plan.details.get(r.id, {})
            L = job.locations.get((r.lat, r.lon)) if r.lat is not None else None

            def record(dst: Path) -> None:
                if prof.apply.verify and md5_file(str(dst)) != r.md5:
                    raise IOError("verification failed (checksum mismatch)")
                done_rows.append((dst.relative_to(vault_root).as_posix(), r.md5, r.size, dst.stat().st_mtime,
                                  d.get("date"), r.lat, r.lon, L.country if L else None, L.region if L else None,
                                  L.city if L else None, sid))

            src_path = r.local_path  # where this content can be read from for the favorite copies
            if op.writes:
                try:
                    if not r.local_path or not os.path.exists(r.local_path):
                        raise FileNotFoundError("source file is no longer available")
                    dst = _free_path(vault_root / op.dest_rel)  # never overwrite, even if disk changed since preview
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    staged = is_adb  # phone files sit in the vault's staging folder: just rename them
                    if staged or move_originals:
                        _move(r.local_path, dst)
                        kind = "copy" if staged else "move"   # phone keeps its original -> undo = delete
                    else:
                        _copy(r.local_path, dst)
                        kind = "copy"
                    vi.journal(sid, kind, "" if staged else r.local_path, str(dst), r.md5)
                    record(dst)
                    src_path = str(dst)
                    if inplace:
                        removed_paths.append(Path(r.local_path).relative_to(vault_root).as_posix())
                    written += 1
                except Exception as e:
                    errors.append({"name": r.name, "dest": op.dest_rel, "error": str(e)})
                    src_path = ""
                job.tick(1, r.size, r.name)
            for fav in op.favorites:  # Favorites/<album>/: always a copy, the original stays in its folder
                try:
                    if not src_path or not os.path.exists(src_path):
                        raise FileNotFoundError("source file is no longer available")
                    dst = _free_path(vault_root / fav)
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    _copy(src_path, dst)
                    vi.journal(sid, "copy", "", str(dst), r.md5)
                    record(dst)
                    written += 1
                    favs += 1
                except Exception as e:
                    errors.append({"name": r.name, "dest": fav, "error": str(e)})
                job.tick(1, r.size, r.name)
            if len(done_rows) >= 200:
                if removed_paths:
                    vi.remove_paths(removed_paths)
                    removed_paths = []
                vi.upsert_files(done_rows)
                done_rows = []
    finally:
        if removed_paths:
            vi.remove_paths(removed_paths)
        if done_rows:
            vi.upsert_files(done_rows)

    cleaned = 0
    if inplace or move_originals:
        if prof.apply.cleanup_empty_dirs and not is_adb:
            cleaned = _remove_empty_dirs(Path(p["source"]))
    if is_adb and hasattr(src, "cleanup"):
        src.cleanup()

    stats = dict(plan.stats)
    stats.update({"written": written, "favorites_written": favs, "write_errors": len(errors), "seconds": round(time.time() - t0, 1),
                  "empty_dirs_removed": cleaned, "cancelled": job.cancelled()})
    vi.finish_session(sid, stats)
    vi.close()
    job.report = {"session": sid, "vault": str(vault_root), "stats": stats, "errors": errors[:500]}
    job.state = "cancelled" if job.cancelled() else "done"
    job.phase = job.state
    job.version += 1


# ---------------------------------------------------------------------- undo / reindex


def _run_undo(job: Job) -> None:
    root = Path(job.params["vault"])
    sid = int(job.params["session"])
    vi = VaultIndex(root)
    entries = vi.journal_entries(sid)
    job.set_phase("undoing", total=len(entries))
    restored, deleted, skipped = 0, 0, []
    removed: list[str] = []
    for e in entries:
        job.check()
        dst = Path(e["dst"])
        try:
            if not dst.exists():
                skipped.append(f"{dst.name}: no longer exists")
            elif e["op"] == "move" and e["src"]:
                srcp = Path(e["src"])
                if srcp.exists():
                    skipped.append(f"{dst.name}: original location is occupied")
                else:
                    srcp.parent.mkdir(parents=True, exist_ok=True)
                    _move(str(dst), srcp)
                    restored += 1
                    try:
                        rel_src = srcp.relative_to(root).as_posix()
                        vi.upsert_files([(rel_src, e["md5"], srcp.stat().st_size, srcp.stat().st_mtime,
                                          None, None, None, None, None, None, None)])
                    except ValueError:
                        pass
            elif e["op"] == "copy":
                if e["md5"] and md5_file(str(dst)) != e["md5"]:
                    skipped.append(f"{dst.name}: modified since import, kept")
                else:
                    dst.unlink()
                    deleted += 1
            try:
                removed.append(dst.relative_to(root).as_posix())
            except ValueError:
                pass
        except OSError as ex:
            skipped.append(f"{dst.name}: {ex}")
        job.tick(1, message=dst.name)
    vi.remove_paths(removed)
    vi.x("UPDATE sessions SET undone=1 WHERE id=?", (sid,))
    vi.close()
    cleaned = _remove_empty_dirs(root)
    job.report = {"restored": restored, "deleted": deleted, "skipped": skipped[:300], "empty_dirs_removed": cleaned}
    job.state = job.phase = "done"
    job.version += 1


def _run_reindex(job: Job) -> None:
    root = Path(job.params["vault"])
    if not root.is_dir():
        raise FileNotFoundError(f"Folder not found: {root}")
    job.set_phase("indexing")
    vi = VaultIndex(root)
    res = vi.reconcile(lambda i, n, name: (setattr(job, "total", n), setattr(job, "done", i),
                                           setattr(job, "message", name), setattr(job, "version", job.version + 1)),
                       job.cancelled)
    vi.close()
    job.report = res
    job.state = job.phase = "done"
    job.version += 1


def export_plan(job: Job, fmt: str = "json") -> str:
    plan = job.plan
    assert plan
    by_id = {r.id: r for r in job.records}
    if fmt == "txt":
        lines = []

        def walk(n, ind=0):
            if n["name"]:
                lines.append(f"{'  ' * ind}{n['name']}/  ({n['count']})")
            for c in n["children"]:
                walk(c, ind + (1 if n["name"] else 0))

        walk(plan.tree)
        s = plan.stats
        lines += ["", f"to write: {s['to_write']}  already in vault: {s['skip_existing']}  "
                      f"duplicates: {s['skip_duplicate']}  unchanged: {s['unchanged']}  errors: {s['errors']}"]
        return "\n".join(lines)
    ops = []
    for op in plan.ops:
        r = by_id[op.record_id]
        ops.append({"source": job.entries[r.id].path, "action": op.action, "dest": op.dest_rel,
                    "reason": op.reason, **plan.details[r.id], "md5": r.md5})
    return json.dumps({"stats": plan.stats, "settings": job.profile.plan.model_dump(), "operations": ops}, indent=2)
