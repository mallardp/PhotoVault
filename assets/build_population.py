"""Build photovault/data/population.tsv from GeoNames cities15000 (CC-BY 4.0, geonames.org).

Used only to rank city-search results (big cities first). Run once; the output is committed.
"""
import csv
import io
import urllib.request
import zipfile
from pathlib import Path

URL = "https://download.geonames.org/export/dump/cities15000.zip"
out = Path(__file__).resolve().parents[1] / "photovault" / "data" / "population.tsv"
out.parent.mkdir(exist_ok=True)

req = urllib.request.Request(URL, headers={"User-Agent": "PhotoVault build script"})
data = urllib.request.urlopen(req, timeout=60).read()
rows = []
with zipfile.ZipFile(io.BytesIO(data)) as z:
    with z.open("cities15000.txt") as f:
        for row in csv.reader(io.TextIOWrapper(f, encoding="utf-8"), delimiter="\t", quoting=csv.QUOTE_NONE):
            # 1 name, 2 asciiname, 4 lat, 5 lon, 8 country code, 14 population
            for name in sorted({row[1].lower(), row[2].lower()}):
                rows.append((int(row[14] or 0), row[8], name, round(float(row[4]), 2), round(float(row[5]), 2)))
rows.sort(reverse=True)
with open(out, "w", encoding="utf-8", newline="") as f:
    f.write("# GeoNames cities15000 population (CC-BY 4.0, https://www.geonames.org): cc name lat lon population\n")
    for pop, cc, name, lat, lon in rows:
        f.write(f"{cc}\t{name}\t{lat}\t{lon}\t{pop}\n")
print(f"wrote {len(rows)} rows to {out} ({out.stat().st_size // 1024} KB)")
