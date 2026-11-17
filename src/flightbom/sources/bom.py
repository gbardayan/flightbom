"""Bills of materials: CSV exports from PLM/ERP/ECAD tools, and CycloneDX JSON.

Column names vary by tool (Arena, OpenBOM, Altium, KiCad, plain spreadsheets),
so headers are matched by synonym. A BOM fills the gaps a flight log cannot:
motors, batteries, frames, payloads, and the country of origin column most
purchasing systems carry.
"""

from __future__ import annotations

import csv
import json
import os
import re
from typing import Dict, List, Optional

from ..kb import KB
from ..model import Component, Evidence, Inventory

COLUMNS = {
    "manufacturer": [
        "manufacturer",
        "mfr",
        "mfg",
        "manufacturer name",
        "vendor",
        "supplier",
        "maker",
        "brand",
        "company",
        "make",
    ],
    "part": [
        "mpn",
        "manufacturer part number",
        "mfr part number",
        "mfr part",
        "part number",
        "part no",
        "pn",
        "model",
        "sku",
        "part",
    ],
    "description": ["description", "desc", "item description", "item", "name", "component", "title", "comment", "value"],
    "category": ["category", "type", "class", "function", "subsystem", "group"],
    "origin": ["country of origin", "coo", "origin", "country", "made in", "country of manufacture"],
    "quantity": ["qty", "quantity", "count", "units"],
    "refdes": ["designator", "refdes", "reference", "references", "ref des"],
}

CATEGORY_WORDS = [
    (r"\b(flight ?controller|autopilot|fmu|fc)\b", "flight_controller"),
    (r"\b(companion|mission ?computer|jetson|sbc|compute module|voxl)\b", "companion_computer"),
    (r"\b(remote ?id|rid module)\b", "remote_id"),
    (r"\b(ads-?b)\b", "adsb"),
    (r"\b(lte|5g|4g|cellular|modem)\b", "cellular_modem"),
    (r"\b(vtx|video transmitter|video link|hd link|air unit)\b", "video_link"),
    (r"\b(rc receiver|receiver|elrs|crsf|rx module|rc link|transmitter module)\b", "rc_link"),
    (r"\b(radio|telemetry|datalink|data link|mesh|manet|sik)\b", "data_link"),
    (r"\b(gimbal|pod|payload)\b", "gimbal"),
    (r"\b(camera|thermal|eo/ir|eoir|sensor head)\b", "camera"),
    (r"\b(gps|gnss|rtk|compass module)\b", "gnss"),
    (r"\b(lidar|rangefinder|range finder|altimeter|radar)\b", "rangefinder"),
    (r"\b(esc|speed controller)\b", "esc"),
    (r"\b(motor)\b", "motor"),
    (r"\b(battery|batteries|cell|cells|pack|bms)\b", "battery"),
    (r"\b(power module|pdb|power distribution)\b", "power_module"),
    (r"\b(ground ?control|gcs|handheld controller|ground station|remote controller)\b", "ground_control"),
    (r"\b(cloud|data storage|hosting|server)\b", "network_service"),
    (r"\b(airframe|aircraft|uas|drone)\b", "aircraft"),
]

CATEGORY_NAMES = {
    c: c
    for c in [
        "aircraft",
        "flight_controller",
        "companion_computer",
        "operating_software",
        "data_link",
        "rc_link",
        "video_link",
        "cellular_modem",
        "camera",
        "gimbal",
        "gnss",
        "rangefinder",
        "proximity",
        "optical_flow",
        "airspeed",
        "esc",
        "motor",
        "battery",
        "power_module",
        "remote_id",
        "adsb",
        "ground_control",
        "network_service",
        "other",
    ]
}

COUNTRY_NAMES = {
    "china": "CN",
    "prc": "CN",
    "people's republic of china": "CN",
    "hong kong": "HK",
    "taiwan": "TW",
    "united states": "US",
    "usa": "US",
    "u.s.": "US",
    "u.s.a.": "US",
    "us": "US",
    "america": "US",
    "japan": "JP",
    "korea": "KR",
    "south korea": "KR",
    "germany": "DE",
    "france": "FR",
    "switzerland": "CH",
    "united kingdom": "GB",
    "uk": "GB",
    "canada": "CA",
    "mexico": "MX",
    "vietnam": "VN",
    "viet nam": "VN",
    "india": "IN",
    "israel": "IL",
    "australia": "AU",
    "singapore": "SG",
    "malaysia": "MY",
    "thailand": "TH",
    "philippines": "PH",
    "italy": "IT",
    "spain": "ES",
    "netherlands": "NL",
    "belgium": "BE",
    "sweden": "SE",
    "poland": "PL",
    "czech republic": "CZ",
    "czechia": "CZ",
    "south africa": "ZA",
    "russia": "RU",
    "iran": "IR",
    "north korea": "KP",
    "ukraine": "UA",
    "estonia": "EE",
    "latvia": "LV",
    "lithuania": "LT",
    "finland": "FI",
    "denmark": "DK",
    "norway": "NO",
    "austria": "AT",
    "ireland": "IE",
    "turkey": "TR",
    "brazil": "BR",
}


def country_code(text: str) -> Optional[str]:
    t = text.strip()
    if not t:
        return None
    if re.fullmatch(r"[A-Za-z]{2}", t):
        return t.upper()
    return COUNTRY_NAMES.get(t.lower().strip(" ."))


def _map_headers(headers: List[str]) -> Dict[str, str]:
    norm = {h: re.sub(r"[^a-z0-9/ ]+", " ", (h or "").lower()).strip() for h in headers}
    found: Dict[str, str] = {}
    for field, names in COLUMNS.items():
        for name in names:
            hit = next((h for h, n in norm.items() if n == name and h not in found.values()), None)
            if hit:
                found[field] = hit
                break
    return found


def infer_category(*texts: str) -> str:
    blob = " ".join(t for t in texts if t).lower()
    for rx, cat in CATEGORY_WORDS:
        if re.search(rx, blob):
            return cat
    return "other"


def read_csv(path: str, kb: KB, inv: Optional[Inventory] = None) -> Inventory:
    inv = inv or Inventory()
    src = os.path.basename(path)
    with open(path, newline="", encoding="utf-8-sig") as fh:
        sample = fh.read(4096)
        fh.seek(0)
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
        except csv.Error:
            dialect = csv.excel
        reader = csv.DictReader(fh, dialect=dialect)
        cols = _map_headers(reader.fieldnames or [])
        if "manufacturer" not in cols and "description" not in cols and "part" not in cols:
            raise ValueError(f"{src}: no manufacturer, part or description column found in {reader.fieldnames}")
        for lineno, row in enumerate(reader, start=2):

            def get(f: str, row=row) -> str:
                return (row.get(cols[f]) or "").strip() if f in cols else ""

            mfr, part, desc = get("manufacturer"), get("part"), get("description")
            if not (mfr or part or desc):
                continue
            cat_text = get("category").lower().replace(" ", "_")
            category = CATEGORY_NAMES.get(cat_text) or infer_category(get("category"), desc, part)
            vendor = kb.vendor_by_name(mfr) if mfr else None
            how = "manufacturer column"
            if not vendor:
                vendor = kb.vendor_by_product(" ".join([part, desc]))
                how = "product name"
            qty = get("quantity")
            comp = Component(
                category=category,
                name=" ".join(x for x in [mfr, part or desc] if x) or desc,
                confidence="declared",
                vendor_id=vendor,
                vendor_name=mfr or None,
                model=part or None,
                country_of_origin=country_code(get("origin")) if get("origin") else None,
                quantity=int(float(qty)) if re.fullmatch(r"\d+(\.0+)?", qty or "") else None,
                slot=f"BOM:{get('refdes') or part or desc}"[:80],
                evidence=[Evidence(src, "bom.row", "; ".join(f"{k}={v}" for k, v in row.items() if v), line=lineno)],
            )
            if vendor and how == "product name" and mfr:
                comp.notes.append(f"Maker matched from the product name; the BOM says manufacturer '{mfr}'.")
            if get("origin") and not comp.country_of_origin:
                comp.notes.append(f"Could not read country of origin '{get('origin')}'.")
            inv.add(comp)
    inv.sources.append({"file": src, "type": "bom-csv"})
    return inv


def read_cyclonedx(path: str, kb: KB, inv: Optional[Inventory] = None) -> Inventory:
    inv = inv or Inventory()
    src = os.path.basename(path)
    doc = json.load(open(path, encoding="utf-8"))
    for c in doc.get("components", []):
        mfr = (c.get("manufacturer") or {}).get("name") or (c.get("supplier") or {}).get("name") or c.get("publisher") or ""
        props = {p.get("name"): p.get("value") for p in c.get("properties", []) if isinstance(p, dict)}
        category = props.get("flightbom:category") or infer_category(c.get("description", ""), c.get("name", ""))
        vendor = kb.vendor_by_name(mfr) or kb.vendor_by_product(c.get("name", ""))
        origin = props.get("flightbom:country_of_origin")
        inv.add(
            Component(
                category=category,
                name=" ".join(x for x in [mfr, c.get("name")] if x),
                confidence="declared",
                vendor_id=vendor,
                vendor_name=mfr or None,
                model=c.get("name"),
                fw_version=c.get("version"),
                country_of_origin=origin,
                slot=f"BOM:{c.get('bom-ref') or c.get('name')}"[:80],
                evidence=[Evidence(src, "cyclonedx.component", f"{c.get('type')} {mfr} {c.get('name')}")],
            )
        )
    inv.sources.append({"file": src, "type": "cyclonedx"})
    return inv
