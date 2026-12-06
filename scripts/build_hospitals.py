"""Build data/hospitals.json: hospitals of Islamabad and Rawalpindi with coordinates and aliases.

Pipeline (see also scripts/fetch_hospital_geodata.py for the network step):

    data/raw/osm_hospitals.json       OpenStreetMap, amenity=hospital in the two-city bounding box (ODbL)
    data/raw/ict_boundary.json        Nominatim polygon of the Islamabad Capital Territory
    data/raw/nominatim_extra.json     Nominatim search hits for major hospitals missing from OSM
    data/raw/nominatim_areas.json     Nominatim reverse geocode: neighbourhood label per hospital

    python scripts/build_hospitals.py   ->   data/hospitals.json

Rules:
  * City is decided by geometry. Inside the ICT polygon = Islamabad. Outside it but inside the
    Rawalpindi urban box = Rawalpindi. Anything else is dropped (Taxila, hills, etc.).
    OSM `addr:city` is ignored because it is often wrong or missing.
  * `CURATED` holds the hospitals people actually name in a blood request, with aliases in English,
    Roman Urdu and Urdu script. They get tier "major" and verified=true. "verified" means the name
    and coordinates were checked against map data, not surveyed on the ground.
  * Every other named hospital that passes the filter is kept as tier "minor", verified=false.
  * Dental clinics, labs, dispensaries, vets and similar are dropped.

Coordinates and names come from OpenStreetMap contributors (ODbL). Keep the attribution.
"""

from __future__ import annotations

import json
import re
import sys
from datetime import date
from math import asin, cos, radians, sin, sqrt
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "hospitals.json"

# Rawalpindi urban box (lat_min, lat_max, lon_min, lon_max). Islamabad is decided by the ICT polygon.
RWP_BOX = (33.48, 33.75, 72.95, 73.25)
BBOX = (33.45, 72.80, 33.85, 73.30)  # south, west, north, east (the Overpass query box)

# Key is either an OSM id ("w22328601") or a Nominatim search slug ("x:bbh").
CURATED: dict[str, dict[str, Any]] = {
    # ---- Islamabad ----
    "w22328601": {
        "id": "pims", "name": "Pakistan Institute of Medical Sciences (PIMS)", "short_name": "PIMS",
        "type": "federal",
        "aliases": ["PIMS", "Pims hospital", "Pims Islamabad", "Pakistan Institute of Medical Sciences",
                    "Pakistan Institute for Medical Sciences", "PIMS G-8", "پمز", "پمز ہسپتال",
                    "پمز اسلام آباد", "پاکستان انسٹی ٹیوٹ آف میڈیکل سائنسز"],
    },
    "w23040333": {
        "id": "shifa", "name": "Shifa International Hospital", "short_name": "Shifa", "type": "private",
        "aliases": ["Shifa", "Shifa International", "Shifa Hospital", "Shifa Islamabad", "Shifa H-8",
                    "شفا", "شفاء", "شفا انٹرنیشنل", "شفاء انٹرنیشنل ہسپتال", "شفا انٹرنیشنل ہسپتال", "شفا ہسپتال"],
    },
    "n240218764": {
        "id": "ali-medical", "name": "Ali Medical Centre", "short_name": "Ali Medical", "type": "private",
        "aliases": ["Ali Medical", "Ali Medical Centre", "Ali Medical Center", "Ali Medical F-8",
                    "علی میڈیکل", "علی میڈیکل سینٹر"],
    },
    "n4954775564": {
        "id": "kulsum", "name": "Kulsum International Hospital", "short_name": "Kulsum", "type": "private",
        "aliases": ["Kulsum", "Kulsoom", "Kulsum International", "Kulsum Hospital", "Kulsoom International",
                    "کلثوم", "کلثوم ہسپتال", "کلثوم انٹرنیشنل ہسپتال"],
    },
    "x:maroof": {
        "id": "maroof", "name": "Maroof International Hospital", "short_name": "Maroof", "type": "private",
        "aliases": ["Maroof", "Marouf", "Maroof International", "Maroof Hospital", "Maroof F-10",
                    "معروف", "معروف ہسپتال", "معروف انٹرنیشنل ہسپتال"],
    },
    "w235084098": {
        "id": "quaid-e-azam-international", "name": "Quaid-e-Azam International Hospital",
        "short_name": "QIH", "type": "private",
        "aliases": ["Quaid e Azam International Hospital", "Quaid-i-Azam International Hospital", "QIH",
                    "Quaid Azam International", "Quaid-e-Azam Hospital", "قائداعظم انٹرنیشنل ہسپتال",
                    "قائد اعظم انٹرنیشنل ہسپتال"],
    },
    "n253018400": {
        "id": "polyclinic", "name": "Federal Government Polyclinic Hospital", "short_name": "Polyclinic",
        "type": "federal",
        "aliases": ["Polyclinic", "Poly Clinic", "Polyclinic Hospital", "Poly Clinic Hospital",
                    "Federal Government Polyclinic", "Federal Polyclinic", "FGPC",
                    "پولی کلینک", "پولی کلینک ہسپتال"],
    },
    "w23635809": {
        "id": "capital-hospital", "name": "Capital Hospital (CDA Hospital)", "short_name": "Capital Hospital",
        "type": "federal",
        "aliases": ["Capital Hospital", "Capital hospital Islamabad", "CDA Hospital", "CDA",
                    "کیپیٹل ہسپتال", "سی ڈی اے ہسپتال"],
    },
    "w22999246": {
        "id": "nori", "name": "Nori Hospital", "short_name": "Nori", "type": "private",
        "aliases": ["Nori", "Nori Hospital", "نوری", "نوری ہسپتال", "نوری ہسپتال اسلام آباد"],
    },
    "n4964168702": {
        "id": "pns-hafeez", "name": "PNS Hafeez Naval Hospital", "short_name": "PNS Hafeez", "type": "military",
        "aliases": ["PNS Hafeez", "Naval Hospital", "Hafeez Naval Hospital", "Naval Hospital Islamabad"],
    },
    "n312719028": {
        "id": "paf-hospital", "name": "PAF Hospital Islamabad", "short_name": "PAF Hospital", "type": "military",
        "aliases": ["PAF Hospital", "PAF Hospital Islamabad", "PAF Hospital E-9"],
    },
    "n4715980289": {
        "id": "paec-general", "name": "PAEC General Hospital", "short_name": "PAEC", "type": "public",
        "aliases": ["PAEC", "PAEC Hospital", "PAEC General Hospital"],
    },
    "n2656259979": {
        "id": "nescom", "name": "NESCOM Hospital", "short_name": "NESCOM", "type": "public",
        "aliases": ["NESCOM", "NESCOM Hospital"],
    },
    "w1472917062": {
        "id": "akbar-niazi", "name": "Dr. Akbar Niazi Teaching Hospital", "short_name": "Niazi Hospital",
        "type": "private",
        "aliases": ["Akbar Niazi", "Niazi Hospital", "Niazi Teaching Hospital", "Akbar Niazi Hospital",
                    "نیازی ہسپتال", "اکبر نیازی ہسپتال"],
    },
    # ---- Rawalpindi ----
    "w23131106": {
        "id": "holy-family", "name": "Holy Family Hospital", "short_name": "Holy Family", "type": "public",
        "aliases": ["Holy Family", "Holy Family Hospital", "HFH", "Holy Family Rawalpindi",
                    "ہولی فیملی", "ہولی فیملی ہسپتال"],
    },
    "x:bbh": {
        "id": "benazir-bhutto", "name": "Benazir Bhutto Hospital", "short_name": "BBH", "type": "public",
        "aliases": ["BBH", "Benazir Bhutto Hospital", "Benazir Hospital", "Benazir Bhutto",
                    "BBH Rawalpindi", "Rawalpindi General Hospital", "RGH", "Murree Road BBH",
                    "بینظیر بھٹو ہسپتال", "بے نظیر بھٹو ہسپتال", "بے نظیر ہسپتال", "بینظیر ہسپتال"],
    },
    "w26270386": {
        "id": "cmh-rawalpindi", "name": "Combined Military Hospital (CMH) Rawalpindi", "short_name": "CMH",
        "type": "military",
        "aliases": ["CMH", "CMH Rawalpindi", "CMH Pindi", "CMH Rwp", "Combined Military Hospital",
                    "Combined Military Hospital Rawalpindi", "سی ایم ایچ", "سی ایم ایچ راولپنڈی",
                    "کمبائنڈ ملٹری ہسپتال"],
    },
    "r3094969": {
        "id": "mh-rawalpindi", "name": "Military Hospital (MH) Rawalpindi", "short_name": "MH", "type": "military",
        "aliases": ["MH", "MH Rawalpindi", "MH Pindi", "Military Hospital", "Military Hospital Rawalpindi",
                    "ایم ایچ", "ملٹری ہسپتال", "ایم ایچ راولپنڈی"],
    },
    "w23615388": {
        "id": "afic", "name": "Armed Forces Institute of Cardiology (AFIC)", "short_name": "AFIC", "type": "military",
        "aliases": ["AFIC", "AFIC NIHD", "AFIC Rawalpindi", "Armed Forces Institute of Cardiology",
                    "Armed Forces Institute of Cardiology Rawalpindi", "آرمڈ فورسز انسٹی ٹیوٹ آف کارڈیالوجی",
                    "اے ایف آئی سی"],
    },
    "w229815093": {
        "id": "ric", "name": "Rawalpindi Institute of Cardiology (RIC)", "short_name": "RIC", "type": "public",
        "aliases": ["RIC", "RIC Rawalpindi", "Rawalpindi Institute of Cardiology",
                    "Rawalpindi Cardiology", "آر آئی سی", "راولپنڈی انسٹی ٹیوٹ آف کارڈیالوجی"],
    },
    "w998136388": {
        "id": "fauji-foundation", "name": "Fauji Foundation Hospital", "short_name": "Fauji Foundation",
        "type": "private",
        "aliases": ["Fauji Foundation", "Fauji Foundation Hospital", "FFH", "Fauji Hospital",
                    "Fauji Foundation Rawalpindi", "فوجی فاؤنڈیشن", "فوجی فاؤنڈیشن ہسپتال"],
    },
    "w23615365": {
        "id": "dhq-rawalpindi", "name": "District Headquarters (DHQ) Hospital Rawalpindi", "short_name": "DHQ",
        "type": "public",
        "aliases": ["DHQ", "DHQ Rawalpindi", "DHQ Hospital", "DHQ Hospital Rawalpindi",
                    "District Headquarters Hospital", "District Headquarters Hospital Rawalpindi",
                    "ڈی ایچ کیو", "ڈی ایچ کیو ہسپتال"],
    },
    "w686205092": {
        "id": "cantonment-general", "name": "Cantonment General Hospital", "short_name": "Cantt General",
        "type": "public",
        "aliases": ["Cantonment General Hospital", "Cantt General Hospital", "Cantt General", "CBGH",
                    "Cantonment Board General Hospital", "کینٹ جنرل ہسپتال"],
    },
    "w996254508": {
        "id": "shafi-international", "name": "Shafi International Hospital", "short_name": "Shafi", "type": "private",
        "aliases": ["Shafi International", "Shafi International Hospital", "Shafi Hospital",
                    "شفیع انٹرنیشنل ہسپتال", "شفیع ہسپتال"],
    },
    "w230405376": {
        "id": "attock-hospital", "name": "Attock Hospital Rawalpindi", "short_name": "Attock Hospital",
        "type": "private", "aliases": ["Attock Hospital", "Attock Hospital Rawalpindi"],
    },
    "n5259747058": {
        "id": "railway-hospital", "name": "Railway Hospital Rawalpindi", "short_name": "Railway Hospital",
        "type": "public", "aliases": ["Railway Hospital", "Railway Hospital Rawalpindi", "ریلوے ہسپتال"],
    },
    "w432916133": {
        "id": "social-security", "name": "Social Security Hospital Rawalpindi", "short_name": "Social Security",
        "type": "public", "aliases": ["Social Security Hospital", "Social Security Hospital Rawalpindi",
                                      "سوشل سیکیورٹی ہسپتال"],
    },
    "n5165252847": {
        "id": "reliance", "name": "Reliance Hospital", "short_name": "Reliance", "type": "private",
        "aliases": ["Reliance", "Reliance Hospital", "ریلائنس ہسپتال"],
    },
    "w263829331": {
        "id": "rawal-hospital", "name": "Rawal Hospital", "short_name": "Rawal Hospital", "type": "private",
        "aliases": ["Rawal Hospital"],
    },
    # ---- Added from Nominatim (missing from the OSM hospital layer) ----
    "x:children-pims": {
        "id": "pims-children", "name": "Children's Hospital PIMS", "short_name": "PIMS Children's",
        "type": "federal",
        "aliases": ["PIMS Children", "PIMS Children's Hospital", "Children Hospital Islamabad",
                    "Children's Hospital Islamabad", "Children Hospital PIMS", "چلڈرن ہسپتال اسلام آباد"],
    },
    "x:rmu": {
        "id": "rmu", "name": "Rawalpindi Medical University", "short_name": "RMU", "type": "public",
        "aliases": ["RMU", "Rawalpindi Medical University", "Rawalpindi Medical College", "RMC"],
    },
}

# Nominatim searches for hospitals missing from the OSM hospital layer (restricted to BBOX).
EXTRA_QUERIES: dict[str, list[str]] = {
    "x:maroof": ["Maroof International Hospital Islamabad"],
    "x:bbh": ["Benazir Bhutto Hospital Rawalpindi"],
    "x:children-pims": ["Children Hospital Islamabad", "Children's Hospital PIMS", "PIMS Children Hospital"],
    "x:rmu": ["Rawalpindi Medical University", "Rawalpindi Medical College", "RMU Rawalpindi"],
}

# OSM ids to drop even though they pass the name filter (duplicates, annexes, wrong place).
DROP_OSM = {
    "n4666195507",  # "Emergency Holy Family Hospital", annex of Holy Family
    "n255764767",  # "CMH" point inside the CMH campus
    "n5617897022", "n7015066185", "n13539483302", "n13539488601", "n5007417222",  # CMH wards and labs
    "n6265094288",  # duplicate of Nori Hospital
    "n11268713199",  # PAF Hospital parking
    "n1531420543", "w498929197",  # isolation hospitals
    "w260274365",  # National Institute of Health (labs)
    "w230098290",  # AFPGMI, inside CMH campus
    "n12215025180",  # medical store
    "w1476955088",  # veterinary
}

NAME_BLOCK = re.compile(
    r"dental|dispensary|clinic|diagnostic|laborator|lboratory|parking|eidhi|\bpets?\b|vetnaria|skin|aesthetic|"
    r"testing|store|\bopd\b|\bward\b|ot complex|toothwise|surgical centre|medicsi|\bidc\b|hakim|"
    r"handicapped|ultrasound|altrsound|nghat|healthways|\bchinese\b|college of",
    re.IGNORECASE,
)
NAME_ALLOW = re.compile(r"hospital|medical|health|institute|memorial|general|cardiology|centre|center|complex", re.IGNORECASE)
LATIN = re.compile(r"[A-Za-z]")


def point_in_ring(x: float, y: float, ring: list[list[float]]) -> bool:
    inside = False
    j = len(ring) - 1
    for i in range(len(ring)):
        xi, yi = ring[i][0], ring[i][1]
        xj, yj = ring[j][0], ring[j][1]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            inside = not inside
        j = i
    return inside


def load_boundary() -> list[list[list[float]]]:
    gj = json.loads((RAW / "ict_boundary.json").read_text(encoding="utf-8"))
    geom = gj["geojson"] if "geojson" in gj else gj
    if geom["type"] == "Polygon":
        return [geom["coordinates"][0]]
    return [poly[0] for poly in geom["coordinates"]]


def classify_city(lat: float, lng: float, rings: list[list[list[float]]]) -> str | None:
    if any(point_in_ring(lng, lat, r) for r in rings):
        return "Islamabad"
    s, n, w, e = RWP_BOX
    if s <= lat <= n and w <= lng <= e:
        return "Rawalpindi"
    return None


def osm_key(el: dict[str, Any]) -> str:
    return el["type"][0] + str(el["id"])


def osm_point(el: dict[str, Any]) -> tuple[float, float]:
    if "lat" in el:
        return el["lat"], el["lon"]
    c = el["center"]
    return c["lat"], c["lon"]


def haversine_m(a: tuple[float, float], b: tuple[float, float]) -> float:
    la1, lo1, la2, lo2 = map(radians, (a[0], a[1], b[0], b[1]))
    h = sin((la2 - la1) / 2) ** 2 + cos(la1) * cos(la2) * sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371000 * asin(sqrt(h))


def select_osm_records() -> list[dict[str, Any]]:
    """OSM elements worth keeping: curated ones plus named hospitals passing the filter."""
    raw = json.loads((RAW / "osm_hospitals.json").read_text(encoding="utf-8"))
    out = []
    for el in raw["elements"]:
        key = osm_key(el)
        if key in DROP_OSM:
            continue
        name = el.get("tags", {}).get("name", "")
        if key in CURATED:
            out.append(el)
            continue
        if not name or not LATIN.search(name):
            continue  # unnamed, or Urdu-only and not curated
        if NAME_BLOCK.search(name) or not NAME_ALLOW.search(name):
            continue
        out.append(el)
    return out


def tidy_name(name: str) -> str:
    name = name.replace("َ", "").strip()  # stray Arabic fatha seen in one OSM name
    return re.sub(r"\s+", " ", name).rstrip(",")


def slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:48]


def build() -> dict[str, Any]:
    rings = load_boundary()
    areas: dict[str, str] = {}
    areas_path = RAW / "nominatim_areas.json"
    if areas_path.exists():
        areas = json.loads(areas_path.read_text(encoding="utf-8"))
    extra: dict[str, Any] = {}
    extra_path = RAW / "nominatim_extra.json"
    if extra_path.exists():
        extra = json.loads(extra_path.read_text(encoding="utf-8"))

    items: list[dict[str, Any]] = []

    for el in select_osm_records():
        key = osm_key(el)
        lat, lng = osm_point(el)
        city = classify_city(lat, lng, rings)
        if city is None:
            continue
        tags = el.get("tags", {})
        cur = CURATED.get(key)
        name = cur["name"] if cur else tidy_name(tags["name"])
        aliases = list(cur["aliases"]) if cur else []
        if tags.get("name:ur"):
            aliases.append(tags["name:ur"])
        if tags.get("alt_name") and LATIN.search(tags["alt_name"]):
            aliases.append(tags["alt_name"])
        if tags.get("short_name"):
            aliases.append(tags["short_name"])
        items.append({
            "id": cur["id"] if cur else slugify(name) + "-" + key,
            "name": name,
            "short_name": cur["short_name"] if cur else None,
            "aliases": sorted({a.strip() for a in aliases if a and a.strip()}),
            "city": city,
            "area": areas.get(key),
            "lat": round(lat, 6),
            "lng": round(lng, 6),
            "type": cur["type"] if cur else "private",
            "tier": "major" if cur else "minor",
            "replacement_policy": "any_donor",
            "verified": bool(cur),
            "source": {"provider": "openstreetmap", "id": key},
        })

    for slug, cur in ((k, v) for k, v in CURATED.items() if k.startswith("x:")):
        hit = extra.get(slug)
        if not hit:
            print(f"warning: no Nominatim hit cached for {slug}", file=sys.stderr)
            continue
        lat, lng = float(hit["lat"]), float(hit["lon"])
        city = classify_city(lat, lng, rings)
        if city is None:
            print(f"warning: {slug} is outside the service area ({lat}, {lng})", file=sys.stderr)
            continue
        items.append({
            "id": cur["id"], "name": cur["name"], "short_name": cur["short_name"],
            "aliases": sorted({a.strip() for a in cur["aliases"]}),
            "city": city, "area": areas.get(slug),
            "lat": round(lat, 6), "lng": round(lng, 6),
            "type": cur["type"], "tier": "major", "replacement_policy": "any_donor", "verified": True,
            "source": {"provider": "nominatim", "id": f'{hit.get("osm_type", "?")}/{hit.get("osm_id", "?")}'},
        })

    # Drop near-duplicates: same name within 200 m (majors first so they win).
    items.sort(key=lambda h: (h["tier"] != "major", h["name"].lower()))
    kept: list[dict[str, Any]] = []
    for h in items:
        dup = any(
            k["name"].lower() == h["name"].lower()
            and haversine_m((k["lat"], k["lng"]), (h["lat"], h["lng"])) < 200
            for k in kept
        )
        if not dup:
            kept.append(h)

    ids = [h["id"] for h in kept]
    assert len(ids) == len(set(ids)), "duplicate hospital ids"

    kept.sort(key=lambda h: (h["city"], h["tier"] != "major", h["name"].lower()))
    return {
        "meta": {
            "generated": date.today().isoformat(),
            "service_area": "Islamabad Capital Territory and Rawalpindi urban area",
            "city_rule": "Islamabad = inside the ICT boundary polygon; Rawalpindi = outside it but inside the Rawalpindi urban box",
            "verified_means": "name and coordinates checked against map data; not surveyed on the ground",
            "source": "OpenStreetMap contributors (ODbL) via Overpass and Nominatim",
            "license": "ODbL 1.0, https://www.openstreetmap.org/copyright",
            "count": len(kept),
        },
        "hospitals": kept,
    }


if __name__ == "__main__":
    data = build()
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    h = data["hospitals"]
    by_city = {c: sum(1 for x in h if x["city"] == c) for c in ("Islamabad", "Rawalpindi")}
    majors = sum(1 for x in h if x["tier"] == "major")
    print(f"wrote {OUT}: {len(h)} hospitals {by_city}, {majors} major")
