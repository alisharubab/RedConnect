"""Fetch raw geodata for the hospital list. Network step; results are cached in data/raw/.

    python scripts/fetch_hospital_geodata.py            # fetch only what is missing
    python scripts/fetch_hospital_geodata.py --refresh  # refetch everything
    python scripts/fetch_hospital_geodata.py --refresh-areas  # only the neighbourhood labels

Sources (OpenStreetMap contributors, ODbL):
  * Overpass: amenity=hospital inside the two-city bounding box
  * Nominatim search: the Islamabad Capital Territory polygon, and hospitals missing from OSM
  * Nominatim reverse: a neighbourhood label for each hospital we keep

Nominatim's usage policy allows at most one request per second and requires an identifying
User-Agent. This script sleeps between calls and sends a generic client name.
"""

from __future__ import annotations

import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_hospitals as bh  # noqa: E402

UA = "redconnect-hospital-dataset/0.1"
RAW = bh.RAW
RAW.mkdir(parents=True, exist_ok=True)
REFRESH = "--refresh" in sys.argv
REFRESH_AREAS = REFRESH or "--refresh-areas" in sys.argv


def http_get(url: str, data: bytes | None = None, timeout: int = 90) -> bytes:
    req = urllib.request.Request(url, data=data, headers={"User-Agent": UA, "Accept": "application/json"})
    last: Exception | None = None
    for attempt in range(4):  # flaky connections: retry with backoff
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except Exception as exc:  # noqa: BLE001
            last = exc
            time.sleep(3 * 2**attempt)
    raise RuntimeError(f"request failed after retries: {url}") from last


def fetch_overpass() -> None:
    out = RAW / "osm_hospitals.json"
    if out.exists() and not REFRESH:
        return
    s, w, n, e = bh.BBOX
    q = f'[out:json][timeout:80];nwr["amenity"="hospital"]({s},{w},{n},{e});out center tags;'
    body = urllib.parse.urlencode({"data": q}).encode()
    for attempt in range(5):
        try:
            raw = http_get("https://overpass-api.de/api/interpreter", body, 100)
            json.loads(raw)  # validate
            out.write_bytes(raw)
            print("overpass: ok")
            return
        except Exception as exc:  # noqa: BLE001 - busy public server, back off and retry
            wait = 10 * 2**attempt
            print(f"overpass attempt {attempt + 1} failed ({exc}); retrying in {wait}s")
            time.sleep(wait)
    raise SystemExit("overpass unavailable; try again later")


def nominatim(path: str, **params: str) -> list | dict:
    time.sleep(1.1)
    url = f"https://nominatim.openstreetmap.org/{path}?" + urllib.parse.urlencode({"format": "jsonv2", **params})
    return json.loads(http_get(url, timeout=60))


def fetch_boundary() -> None:
    out = RAW / "ict_boundary.json"
    if out.exists() and not REFRESH:
        return
    res = nominatim("search", q="Islamabad Capital Territory", polygon_geojson="1", limit="1",
                    countrycodes="pk", polygon_threshold="0.001")
    assert isinstance(res, list) and res and res[0]["geojson"]["type"] in ("Polygon", "MultiPolygon")
    out.write_text(json.dumps({"osm_id": res[0]["osm_id"], "geojson": res[0]["geojson"]}), encoding="utf-8")
    print("boundary: ok")


def fetch_extras() -> None:
    out = RAW / "nominatim_extra.json"
    cache = json.loads(out.read_text(encoding="utf-8")) if out.exists() and not REFRESH else {}
    s, w, n, e = bh.BBOX
    for slug, queries in bh.EXTRA_QUERIES.items():
        if slug in cache:
            continue
        for query in queries:
            res = nominatim("search", q=query, limit="1", viewbox=f"{w},{n},{e},{s}", bounded="1")
            if isinstance(res, list) and res:
                r = res[0]
                cache[slug] = {k: r.get(k) for k in ("lat", "lon", "osm_type", "osm_id", "display_name")}
                print(f"extra {slug}: {r['lat']}, {r['lon']} via {query!r}", flush=True)
                break
        else:
            print(f"extra {slug}: no result for any query", flush=True)
        out.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")


def area_label(addr: dict[str, str]) -> str | None:
    for k in ("neighbourhood", "suburb", "quarter", "city_district", "village", "hamlet"):
        if addr.get(k):
            return addr[k]
    return None


def fetch_areas() -> None:
    out = RAW / "nominatim_areas.json"
    cache = json.loads(out.read_text(encoding="utf-8")) if out.exists() and not REFRESH_AREAS else {}
    extra = json.loads((RAW / "nominatim_extra.json").read_text(encoding="utf-8"))
    targets: dict[str, tuple[float, float]] = {}
    for el in bh.select_osm_records():
        targets[bh.osm_key(el)] = bh.osm_point(el)
    for slug, hit in extra.items():
        targets[slug] = (float(hit["lat"]), float(hit["lon"]))
    for key, (lat, lon) in targets.items():
        if key in cache:
            continue
        res = nominatim("reverse", lat=f"{lat}", lon=f"{lon}", zoom="16", addressdetails="1", **{"accept-language": "en"})
        label = area_label(res.get("address", {})) if isinstance(res, dict) else None
        cache[key] = label
        out.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"areas: {sum(1 for v in cache.values() if v)} of {len(cache)} labelled", flush=True)


if __name__ == "__main__":
    fetch_overpass()
    fetch_boundary()
    fetch_extras()
    fetch_areas()
    print("done. Now run: python scripts/build_hospitals.py")
