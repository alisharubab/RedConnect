"""Build data/areas.json: the neighbourhood list behind the donor "pick your area" control.

    python scripts/build_areas.py

Source: OpenStreetMap place nodes (suburb, neighbourhood, quarter) inside the two-city box, fetched
once from Overpass and cached in data/raw/osm_places.json (ODbL, OpenStreetMap contributors).
Each place is assigned to Islamabad or Rawalpindi with the ICT boundary polygon already used for hospitals.
Islamabad sectors (F-8, G-9 ...) are all kept; other places are kept when on the allow list below.
"""

from __future__ import annotations

import json
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_hospitals as bh  # noqa: E402

RAW = bh.RAW
OUT = bh.ROOT / "data" / "areas.json"
SECTOR = re.compile(r"^[A-I]-\d{1,2}$")
KEEP = {
    "saddar", "satellite town", "committee chowk", "chaklala", "westridge", "raja bazaar", "gulzar-e-quaid",
    "lalazar", "adiala road", "peshawar road", "murree road", "chandni chowk", "scheme 3", "tarnol", "bani gala",
    "gulberg greens", "gulberg", "pwd", "rawat", "blue area", "faizabad", "koral", "golra sharif", "barakahu",
    "tramri", "sihala", "i-8 markaz", "bahria town", "dha", "dha phase 2", "askari", "chak shahzad", "tarlai",
    "shah allah ditta", "mohra noor", "dhoke hassu", "dhok kala khan", "ghauri town", "media town", "cantonment",
    "morgah", "kurri road", "iqbal town", "rehmanabad", "arya mohalla", "waris khan", "pir wadhai", "liaquat bagh",
    "naz cinema", "shamsabad", "shakrial", "gulistan colony", "airport housing society", "bahria enclave",
    "naval anchorage", "pakistan town", "soan garden", "park road", "jinnah garden", "rawalpindi cantt",
    "gor", "e-11", "pind begwal", "jagiot", "g-15", "g-16", "i-16", "i-15", "d-12", "d-13",
}


def fetch() -> dict:
    cache = RAW / "osm_places.json"
    if cache.exists():
        return json.loads(cache.read_text(encoding="utf-8"))
    s, w, n, e = bh.BBOX
    q = f'[out:json][timeout:80];node["place"~"^(suburb|neighbourhood|quarter|town|village)$"]["name"]({s},{w},{n},{e});out tags center;'
    body = urllib.parse.urlencode({"data": q}).encode()
    req = urllib.request.Request("https://overpass-api.de/api/interpreter", data=body,
                                 headers={"User-Agent": "redconnect-area-dataset/0.1"})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=100) as r:
                raw = r.read()
            data = json.loads(raw)
            cache.write_bytes(raw)
            return data
        except Exception as exc:  # noqa: BLE001 - public server, back off
            print(f"overpass attempt {attempt + 1} failed ({exc})")
            time.sleep(10 * 2**attempt)
    raise SystemExit("overpass unavailable; try again later")


def main() -> None:
    rings = bh.load_boundary()
    seen: dict[str, dict] = {}
    for el in fetch()["elements"]:
        tags = el.get("tags", {})
        name = (tags.get("name:en") or tags.get("name") or "").strip()
        if not name or not name.isascii():
            continue
        low = name.lower()
        if not (SECTOR.match(name.upper()) or low in KEEP):
            continue
        lat, lng = el["lat"], el["lon"]
        city = bh.classify_city(lat, lng, rings)
        if city is None:
            continue
        label = name.upper() if SECTOR.match(name.upper()) else name
        key = f"{city}:{label}".lower()
        seen.setdefault(key, {"id": re.sub(r"[^a-z0-9]+", "-", key).strip("-"), "name": label, "city": city,
                              "lat": round(lat, 5), "lng": round(lng, 5)})
    # Neighbourhood labels that hospitals already carry (Nominatim reverse geocode) fill the gaps OSM place nodes leave.
    hospitals = json.loads((bh.ROOT / "data" / "hospitals.json").read_text(encoding="utf-8"))["hospitals"]
    groups: dict[tuple[str, str], list[dict]] = {}
    for h in hospitals:
        if h.get("area"):
            groups.setdefault((h["city"], h["area"]), []).append(h)
    for (city, label), hs in groups.items():
        key = f"{city}:{label}".lower()
        if key in seen or SECTOR.match(label.upper()) or label.lower() in {"islamabad", "rawalpindi"} or label.lower().startswith("sector "):
            continue
        seen[key] = {"id": re.sub(r"[^a-z0-9]+", "-", key).strip("-"), "name": label, "city": city,
                     "lat": round(sum(x["lat"] for x in hs) / len(hs), 5),
                     "lng": round(sum(x["lng"] for x in hs) / len(hs), 5), "from": "hospital_label"}
    areas = sorted(seen.values(), key=lambda a: (a["city"], a["name"]))
    OUT.write_text(json.dumps({"meta": {"source": "OpenStreetMap contributors (ODbL), place nodes",
                                         "note": "Centroids are approximate. Used only to place donors on the map."},
                               "areas": areas}, indent=1, ensure_ascii=False), encoding="utf-8")
    by_city: dict[str, int] = {}
    for a in areas:
        by_city[a["city"]] = by_city.get(a["city"], 0) + 1
    print(f"wrote {OUT}: {len(areas)} areas {by_city}")


if __name__ == "__main__":
    main()
