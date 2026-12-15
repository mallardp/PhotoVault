"""Reverse geocoding: GPS -> Country / Region / City.

offline (default): GeoNames cities>1000 via `reverse_geocoder` (k-d tree, no internet).
online  (opt-in) : OpenStreetMap Nominatim, 1 req/s, results cached on disk; falls back to offline.
"""
from __future__ import annotations

import json
import math
import re
import threading
import time
import urllib.parse
import urllib.request
from typing import Callable, Optional

from .index import app_cache
from .models import Location

_rg_lock = threading.Lock()
_rg = None
_country_names: dict[str, str] = {}

# Friendlier names than the ISO official ones
_COUNTRY_OVERRIDES = {
    "US": "United States", "GB": "United Kingdom", "RU": "Russia", "KR": "South Korea",
    "KP": "North Korea", "IR": "Iran", "VN": "Vietnam", "TW": "Taiwan", "BO": "Bolivia",
    "VE": "Venezuela", "TZ": "Tanzania", "SY": "Syria", "LA": "Laos", "MD": "Moldova",
    "CZ": "Czechia", "CD": "DR Congo", "PS": "Palestine",
}


def country_name(cc: str) -> str:
    cc = (cc or "").upper()
    if not cc:
        return ""
    if cc in _COUNTRY_OVERRIDES:
        return _COUNTRY_OVERRIDES[cc]
    if cc not in _country_names:
        try:
            import pycountry

            c = pycountry.countries.get(alpha_2=cc)
            _country_names[cc] = getattr(c, "common_name", None) or c.name if c else cc
        except Exception:
            _country_names[cc] = cc
    return _country_names[cc]


def _offline_engine():
    global _rg
    with _rg_lock:
        if _rg is None:
            import reverse_geocoder

            _rg = reverse_geocoder.RGeocoder(mode=1, verbose=False)
        return _rg


def warmup() -> None:
    """Load the k-d tree in the background so the first plan is instant."""
    threading.Thread(target=_offline_engine, daemon=True).start()


# GeoNames still uses France's pre-2016 regions, without accents: map to today's official names.
_FR_REGIONS = {
    "Alsace": "Grand Est", "Champagne-Ardenne": "Grand Est", "Lorraine": "Grand Est",
    "Aquitaine": "Nouvelle-Aquitaine", "Limousin": "Nouvelle-Aquitaine", "Poitou-Charentes": "Nouvelle-Aquitaine",
    "Auvergne": "Auvergne-Rhône-Alpes", "Rhone-Alpes": "Auvergne-Rhône-Alpes",
    "Bourgogne": "Bourgogne-Franche-Comté", "Franche-Comte": "Bourgogne-Franche-Comté",
    "Languedoc-Roussillon": "Occitanie", "Midi-Pyrenees": "Occitanie",
    "Nord-Pas-de-Calais": "Hauts-de-France", "Picardie": "Hauts-de-France",
    "Haute-Normandie": "Normandie", "Lower Normandy": "Normandie", "Basse-Normandie": "Normandie",
    "Centre": "Centre-Val de Loire", "Brittany": "Bretagne", "Corsica": "Corse",
    "Ile-de-France": "Île-de-France", "Provence-Alpes-Cote d'Azur": "Provence-Alpes-Côte d'Azur",
    "Pays de la Loire": "Pays de la Loire",
}
_ARRONDISSEMENT = re.compile(r"^(Paris|Marseille|Lyon)\s+\d{1,2}\b.*$")


def _clean(r: dict) -> Location:
    cc, region, city = r.get("cc", ""), r.get("admin1", ""), r.get("name", "")
    if cc == "FR":
        region = _FR_REGIONS.get(region, region)
    city = _ARRONDISSEMENT.sub(r"\1", city)
    return Location(country=country_name(cc), region=region, city=city)


def offline_many(coords: list[tuple[float, float]]) -> list[Location]:
    if not coords:
        return []
    return [_clean(r) for r in _offline_engine().query(coords)]


def _finite(c) -> bool:
    try:
        return math.isfinite(c[0]) and math.isfinite(c[1])
    except (TypeError, IndexError):
        return False


_city_rows: Optional[list[dict]] = None


def _cities() -> list[dict]:
    """All GeoNames places (pop > 1000) with cleaned names, loaded once."""
    global _city_rows
    with _rg_lock:
        if _city_rows is None:
            import csv
            import os

            import reverse_geocoder

            path = os.path.join(os.path.dirname(reverse_geocoder.__file__), "rg_cities1000.csv")
            with open(path, encoding="utf-8") as f:
                _city_rows = [{"cc": r["cc"], "name": r["name"], "admin1": r["admin1"], "admin2": r["admin2"],
                               "lat": float(r["lat"]), "lon": float(r["lon"])} for r in csv.DictReader(f)]
        return _city_rows


_population: Optional[dict[tuple[str, str], list[tuple[float, float, int]]]] = None


def _pop(cc: str, name: str, lat: float, lon: float) -> int:
    """Population from the bundled GeoNames cities15000 table, matched by name *and* position
    (so the many small "Xi'an" villages don't inherit the big city's population). 0 if unknown."""
    global _population
    if _population is None:
        import os

        _population = {}
        path = os.path.join(os.path.dirname(__file__), "data", "population.tsv")
        try:
            with open(path, encoding="utf-8") as f:
                for line in f:
                    if not line.startswith("#"):
                        c, n, la, lo, p = line.rstrip("\n").split("\t")
                        _population.setdefault((c, n), []).append((float(la), float(lo), int(p)))
        except OSError:
            pass
    for la, lo, p in _population.get((cc, name.lower()), ()):
        if abs(la - lat) < 0.3 and abs(lo - lon) < 0.3:
            return p
    return 0


def countries() -> list[str]:
    return sorted({country_name(r["cc"]) for r in _cities()} - {""})


def search_cities(country: str, query: str, limit: int = 15) -> list[dict]:
    """Find places in a country by name: names starting with the query first, biggest cities first."""
    q = query.strip().lower()
    if not q:
        return []
    out: list[tuple[int, int, int, dict]] = []
    seen: set[tuple[str, str]] = set()
    for i, r in enumerate(_cities()):
        if country_name(r["cc"]) != country:
            continue
        n = r["name"].lower()
        if n == q:
            rank = 0
        elif n.startswith(q):
            rank = 1
        elif any(w.startswith(q) for w in re.split(r"[\s\-']", n)):
            rank = 2
        elif q in n:
            rank = 3
        else:
            continue
        loc = _clean(r)
        if (loc.city, loc.region) in seen:
            continue
        seen.add((loc.city, loc.region))
        pop = _pop(r["cc"], r["name"], r["lat"], r["lon"])
        out.append((0 if rank <= 1 else rank, -pop, len(n),
                    {"name": loc.city, "region": loc.region, "lat": r["lat"], "lon": r["lon"], "population": pop}))
    out.sort(key=lambda t: t[:3])
    return [d for *_, d in out[:limit]]


_last_online = 0.0


def _nominatim(lat: float, lon: float, lang: str) -> Optional[Location]:
    global _last_online
    wait = 1.05 - (time.time() - _last_online)
    if wait > 0:
        time.sleep(wait)
    _last_online = time.time()
    url = "https://nominatim.openstreetmap.org/reverse?" + urllib.parse.urlencode(
        {"format": "jsonv2", "lat": f"{lat:.5f}", "lon": f"{lon:.5f}", "zoom": 10, "accept-language": lang}
    )
    req = urllib.request.Request(url, headers={"User-Agent": "PhotoVault/1.0 (personal desktop photo organizer)"})
    with urllib.request.urlopen(req, timeout=10) as r:
        data = json.loads(r.read().decode("utf-8"))
    a = data.get("address") or {}
    if not a.get("country"):
        return None
    city = a.get("city") or a.get("town") or a.get("village") or a.get("municipality") or a.get("county") or ""
    region = a.get("state") or a.get("region") or a.get("province") or ""
    return Location(country=a["country"], region=region, city=city)


def resolve(
    coords: list[tuple[float, float]],
    provider: str = "offline",
    lang: str = "en",
    progress: Optional[Callable[[int, int, str], None]] = None,
    cancelled: Callable[[], bool] = lambda: False,
) -> dict[tuple[float, float], Location]:
    """Resolve unique coordinates. Returns {(lat, lon): Location}."""
    uniq = list(dict.fromkeys(c for c in coords if _finite(c)))  # the place lookup fails on NaN / inf
    out: dict[tuple[float, float], Location] = {}
    if not uniq:
        return out
    pending = uniq
    if provider == "online":
        cache = app_cache()
        pending = []
        for i, (lat, lon) in enumerate(uniq):
            if cancelled():
                break
            key = f"osm:{lang}:{lat:.2f},{lon:.2f}"
            hit = cache.get_geo(key)
            if hit is None:
                try:
                    loc = _nominatim(lat, lon, lang)
                    hit = loc.__dict__ if loc else {}
                    cache.put_geo(key, hit)
                except Exception:
                    hit = None  # network trouble: fall back to offline for this point
            if hit:
                out[(lat, lon)] = Location(**hit)
            else:
                pending.append((lat, lon))
            if progress:
                progress(i + 1, len(uniq), f"{lat:.3f}, {lon:.3f}")
    for c, loc in zip(pending, offline_many(pending)):
        out[c] = loc
    return out
