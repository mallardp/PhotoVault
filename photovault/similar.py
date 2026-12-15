"""Visually similar photos — not exact copies: bursts, near-identical shots, resized / re-saved /
lightly edited versions. Classical computer vision, fully offline and fast:

* pHash (DCT of the image) + dHash (gradients) of the upright picture -> overall structure
* colour histogram (HSV 8x4x4) intersection   -> rejects "same layout, different scene"
* capture time: shots taken seconds apart (bursts) are compared with looser structure limits
* a quality score (resolution, sharpness, file size) suggests which one of each group to keep

Nothing is ever deleted: photos you don't keep are simply not imported (or set aside).
"""
from __future__ import annotations

import math
import re
from typing import Optional

import numpy as np
from PIL import Image, ImageOps

try:
    import imagehash
except ImportError:  # pragma: no cover
    imagehash = None

FEATURE_VERSION = 2
SENSITIVITY = {"strict": 6, "normal": 10, "loose": 14}  # max pHash distance (of 64 bits)
BURST_SECONDS = 20
MAX_GROUP = 40
_COPY = re.compile(r"\(\d+\)$|(^|[ _-])(copy|copie|kopie)( ?\d+)?$|~\d+$", re.I)


def features(path: str) -> Optional[dict]:
    """Compact visual fingerprint of one photo (~0.4 KB, cached between runs)."""
    if imagehash is None:
        return None
    with Image.open(path) as img:
        w, h = img.size
        try:
            if img.getexif().get(0x0112, 1) in (5, 6, 7, 8):  # rotated 90°: real width / height swap
                w, h = h, w
        except Exception:
            pass
        img = ImageOps.exif_transpose(img).convert("RGB")
        # sharpness = focus: measured on a full-resolution crop of the centre (thumbnails hide blur)
        cw, ch = img.size
        c = min(768, cw, ch)
        crop = img.crop(((cw - c) // 2, (ch - c) // 2, (cw + c) // 2, (ch + c) // 2)).convert("L")
        g = np.asarray(crop, dtype=np.float32)
        lap = g[:-2, 1:-1] + g[2:, 1:-1] + g[1:-1, :-2] + g[1:-1, 2:] - 4 * g[1:-1, 1:-1]
        sharp = float(lap.var())
        img.thumbnail((256, 256))
        ph, dh = imagehash.phash(img), imagehash.dhash(img)
        hsv = np.asarray(img.convert("HSV"), dtype=np.uint16)
        idx = (hsv[..., 0] >> 5) * 16 + (hsv[..., 1] >> 6) * 4 + (hsv[..., 2] >> 6)
        hist = np.bincount(idx.ravel(), minlength=128).astype(np.float64)
        hist = np.round(hist / hist.sum() * 255 * 4).clip(0, 255).astype(np.uint8)  # 4x: more precision in small bins
    return {"v": FEATURE_VERSION, "ph": str(ph), "dh": str(dh), "hist": hist.tobytes().hex(),
            "sharp": round(sharp, 1), "w": w, "h": h}


def _hist(hexs: str) -> np.ndarray:
    a = np.frombuffer(bytes.fromhex(hexs), dtype=np.uint8).astype(np.float32)
    s = a.sum()
    return a / s if s else a


def quality(f: dict, size: int, name: str) -> float:
    """Higher is better: resolution first, then sharpness, then file size (less compression)."""
    px = max(1, f["w"] * f["h"])
    return (math.log2(px) + 0.8 * math.log1p(f["sharp"]) + 0.15 * math.log2(max(size, 1))
            - (1.0 if _COPY.search(name.rsplit(".", 1)[0]) else 0.0))


def find_groups(items: list[tuple[int, dict, Optional[float]]], sensitivity: str = "normal",
                burst_seconds: int = BURST_SECONDS) -> list[list[int]]:
    """items: (record id, features, capture timestamp or None) -> groups of record ids (2+ each)."""
    items = [it for it in items if it[1]]
    n = len(items)
    if n < 2:
        return []
    T = SENSITIVITY.get(sensitivity, 10)
    ids = [it[0] for it in items]
    ph = np.array([int(it[1]["ph"], 16) for it in items], dtype=np.uint64)
    dh = np.array([int(it[1]["dh"], 16) for it in items], dtype=np.uint64)
    hist = np.stack([_hist(it[1]["hist"]) for it in items])
    ts = np.array([it[2] if it[2] is not None else np.nan for it in items], dtype=np.float64)

    parent = list(range(n))
    size = [1] * n

    def find(a: int) -> int:
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for i in range(n - 1):
        dp = np.bitwise_count(ph[i + 1:] ^ ph[i])
        dd = np.bitwise_count(dh[i + 1:] ^ dh[i])
        inter = np.minimum(hist[i + 1:], hist[i]).sum(axis=1)
        with np.errstate(invalid="ignore"):
            burst = np.abs(ts[i + 1:] - ts[i]) <= burst_seconds
        close = ((dp <= T) & (dd <= T + 6) & (inter >= 0.70)) | (burst & (dp <= 2 * T) & (inter >= 0.80))
        for j in np.nonzero(close)[0]:
            a, b = find(i), find(i + 1 + int(j))
            if a != b and size[a] + size[b] <= MAX_GROUP:
                parent[b] = a
                size[a] += size[b]
    groups: dict[int, list[int]] = {}
    for k in range(n):
        groups.setdefault(find(k), []).append(ids[k])
    return [g for g in groups.values() if len(g) > 1]
