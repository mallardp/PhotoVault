"""SQLite stores.

* VaultIndex  — `<vault>/.photovault/index.db`: every file in the vault (hash, path, meta),
                import sessions and the operation journal used for undo.
* AppCache    — `%LOCALAPPDATA%/PhotoVault/cache.db`: source-file cache (lets re-imports skip
                files without pulling them again) and the reverse-geocoding cache.
"""
from __future__ import annotations

import json
import os
import sqlite3
import threading
import time
from pathlib import Path
from typing import Callable, Iterable, Optional

from .config import CACHE_DIR, VAULT_META


class _DB:
    def __init__(self, path: Path, schema: str):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        self.lock = threading.RLock()
        self.conn = sqlite3.connect(str(path), check_same_thread=False, isolation_level=None)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.execute("PRAGMA synchronous=NORMAL")
        self.conn.executescript(schema)

    def q(self, sql: str, args: Iterable = ()) -> list[sqlite3.Row]:
        with self.lock:
            return self.conn.execute(sql, tuple(args)).fetchall()

    def x(self, sql: str, args: Iterable = ()) -> int:
        with self.lock:
            cur = self.conn.execute(sql, tuple(args))
            return cur.lastrowid

    def many(self, sql: str, rows: list[tuple]) -> None:
        with self.lock:
            self.conn.execute("BEGIN")
            try:
                self.conn.executemany(sql, rows)
                self.conn.execute("COMMIT")
            except Exception:
                self.conn.execute("ROLLBACK")
                raise

    def close(self) -> None:
        with self.lock:
            self.conn.close()


# ===================================================================== vault index

_VAULT_SCHEMA = """
CREATE TABLE IF NOT EXISTS files (
    rel_path TEXT PRIMARY KEY COLLATE NOCASE,
    md5      TEXT NOT NULL,
    size     INTEGER NOT NULL,
    mtime    REAL NOT NULL,
    taken    TEXT,
    lat      REAL, lon REAL,
    country  TEXT, region TEXT, city TEXT,
    session  INTEGER,
    added    REAL
);
CREATE INDEX IF NOT EXISTS files_md5 ON files(md5);
CREATE TABLE IF NOT EXISTS sessions (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    kind     TEXT, source TEXT, started REAL, finished REAL,
    settings TEXT, stats TEXT, undone INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS journal (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    session  INTEGER NOT NULL,
    op       TEXT NOT NULL,     -- copy | move | mkdir
    src      TEXT, dst TEXT, md5 TEXT,
    ts       REAL
);
CREATE INDEX IF NOT EXISTS journal_session ON journal(session);
"""


class VaultIndex(_DB):
    def __init__(self, vault_root: str | Path):
        self.root = Path(vault_root)
        meta = self.root / VAULT_META
        meta.mkdir(parents=True, exist_ok=True)
        if os.name == "nt":
            try:  # hide the meta folder in Explorer
                import ctypes

                ctypes.windll.kernel32.SetFileAttributesW(str(meta), 0x02)
            except Exception:
                pass
        super().__init__(meta / "index.db", _VAULT_SCHEMA)

    # ---- queries
    def md5_set(self) -> set[str]:
        return {r[0] for r in self.q("SELECT md5 FROM files")}

    def path_rows(self) -> list[tuple[str, str, int]]:
        return [(r[0], r[1], r[2]) for r in self.q("SELECT rel_path, md5, size FROM files")]

    def path_sizes(self) -> dict[str, int]:
        return {r[0].lower(): r[1] for r in self.q("SELECT rel_path, size FROM files")}

    def stats(self) -> dict:
        r = self.q("SELECT COUNT(*), COALESCE(SUM(size),0), MIN(taken), MAX(taken) FROM files")[0]
        return {"files": r[0], "bytes": r[1], "first": r[2], "last": r[3]}

    def sessions(self) -> list[dict]:
        rows = self.q("SELECT * FROM sessions ORDER BY id DESC LIMIT 100")
        out = []
        for r in rows:
            d = dict(r)
            d["stats"] = json.loads(d["stats"] or "{}")
            d["settings"] = json.loads(d["settings"] or "{}")
            out.append(d)
        return out

    # ---- writes
    def upsert_files(self, rows: list[tuple]) -> None:
        """rows: (rel_path, md5, size, mtime, taken, lat, lon, country, region, city, session)"""
        now = time.time()
        self.many(
            "INSERT OR REPLACE INTO files VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            [r + (now,) for r in rows],
        )

    def remove_paths(self, paths: list[str]) -> None:
        self.many("DELETE FROM files WHERE rel_path = ?", [(p,) for p in paths])

    def start_session(self, kind: str, source: str, settings: dict) -> int:
        return self.x(
            "INSERT INTO sessions(kind, source, started, settings) VALUES (?,?,?,?)",
            (kind, source, time.time(), json.dumps(settings)),
        )

    def finish_session(self, sid: int, stats: dict) -> None:
        self.x("UPDATE sessions SET finished=?, stats=? WHERE id=?", (time.time(), json.dumps(stats), sid))

    def journal(self, sid: int, op: str, src: str, dst: str, md5: str = "") -> None:
        self.x("INSERT INTO journal(session, op, src, dst, md5, ts) VALUES (?,?,?,?,?,?)",
               (sid, op, src, dst, md5, time.time()))

    def journal_entries(self, sid: int) -> list[sqlite3.Row]:
        return self.q("SELECT * FROM journal WHERE session=? ORDER BY id DESC", (sid,))

    # ---- reconcile with disk
    def reconcile(self, progress: Optional[Callable[[int, int, str], None]] = None,
                  cancelled: Callable[[], bool] = lambda: False) -> dict:
        """Make the index match the files on disk: hash new/changed files, drop vanished ones."""
        from .metadata import is_media, md5_file

        known = {r["rel_path"].lower(): (r["size"], r["mtime"]) for r in self.q("SELECT rel_path, size, mtime FROM files")}
        seen: set[str] = set()
        todo: list[tuple[str, Path, os.stat_result]] = []
        for dirpath, dirnames, filenames in os.walk(self.root):
            dirnames[:] = [d for d in dirnames if d != VAULT_META]
            for fn in filenames:
                if not is_media(fn):
                    continue
                p = Path(dirpath) / fn
                rel = p.relative_to(self.root).as_posix()
                seen.add(rel.lower())
                try:
                    st = p.stat()
                except OSError:
                    continue
                k = known.get(rel.lower())
                if not k or k[0] != st.st_size or abs(k[1] - st.st_mtime) > 1:
                    todo.append((rel, p, st))
        rows = []
        for i, (rel, p, st) in enumerate(todo):
            if cancelled():
                break
            if progress:
                progress(i, len(todo), rel)
            try:
                rows.append((rel, md5_file(str(p)), st.st_size, st.st_mtime, None, None, None, None, None, None, None))
            except OSError:
                continue
            if len(rows) >= 200:
                self.upsert_files(rows)
                rows = []
        if rows:
            self.upsert_files(rows)
        gone = [k for k in known if k not in seen]
        if gone:
            self.remove_paths(gone)
        return {"hashed": len(todo), "removed": len(gone), "total": len(seen)}


# ===================================================================== app cache

_CACHE_SCHEMA = """
CREATE TABLE IF NOT EXISTS source_cache (
    key   TEXT PRIMARY KEY,
    size  INTEGER, mtime REAL,
    data  TEXT
);
CREATE TABLE IF NOT EXISTS geocache (
    key   TEXT PRIMARY KEY,
    data  TEXT
);
"""

_cache: Optional["AppCache"] = None
_cache_lock = threading.Lock()


class AppCache(_DB):
    def __init__(self, path: Optional[Path] = None):
        super().__init__(path or (CACHE_DIR / "cache.db"), _CACHE_SCHEMA)

    def get_source(self, key: str, size: int, mtime: float) -> Optional[dict]:
        rows = self.q("SELECT size, mtime, data FROM source_cache WHERE key=?", (key,))
        if rows and rows[0]["size"] == size and abs(rows[0]["mtime"] - mtime) <= 2:
            return json.loads(rows[0]["data"])
        return None

    def put_sources(self, rows: list[tuple[str, int, float, dict]]) -> None:
        self.many("INSERT OR REPLACE INTO source_cache VALUES (?,?,?,?)",
                  [(k, s, m, json.dumps(d)) for k, s, m, d in rows])

    def get_geo(self, key: str) -> Optional[dict]:
        rows = self.q("SELECT data FROM geocache WHERE key=?", (key,))
        return json.loads(rows[0]["data"]) if rows else None

    def put_geo(self, key: str, data: dict) -> None:
        self.x("INSERT OR REPLACE INTO geocache VALUES (?,?)", (key, json.dumps(data)))


def app_cache() -> AppCache:
    global _cache
    with _cache_lock:
        if _cache is None:
            _cache = AppCache()
        return _cache
