"""Knowledge base: vendors, government lists, rules and identification tables.

All of it is data shipped in flightbom/data/ and loaded once. Callers get a
KB object; nothing here touches the network.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import date
from functools import lru_cache
from importlib import resources
from typing import Any, Dict, Iterable, List, Optional, Tuple

import yaml


def _load_yaml(name: str) -> Any:
    return yaml.safe_load(resources.files("flightbom").joinpath("data", name).read_text(encoding="utf-8"))


def _load_json(name: str) -> Any:
    return json.loads(resources.files("flightbom").joinpath("data", name).read_text(encoding="utf-8"))


def norm(text: str) -> str:
    """Normalize a company or product name for matching."""
    text = text.lower().replace("&", " and ")
    text = re.sub(r"[^a-z0-9+]+", " ", text)
    text = re.sub(r"\b(co|ltd|llc|inc|corp|corporation|company|limited|pty|gmbh|ag|sa|nv|bv|plc|pte)\b", " ", text)
    return re.sub(r"\s+", " ", text).strip()


@dataclass
class Vendor:
    id: str
    name: str
    aliases: List[str]
    products: List[str]
    domicile: Optional[str]
    hq: Optional[str]
    manufacturing: List[str]
    sources: List[Dict[str, str]]
    notes: List[str] = field(default_factory=list)
    domicile_basis: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {k: v for k, v in self.__dict__.items() if v not in (None, [], "")}


@dataclass
class Rule:
    id: str
    title: str
    citation: str
    url: str
    quote: str
    profiles: List[str]
    effective: Optional[str]
    categories: List[str]  # expanded component categories; ["*"] = every category
    test: str
    params: Dict[str, Any]
    notes: List[str]

    def applies_to_category(self, category: str) -> bool:
        return "*" in self.categories or category in self.categories


@dataclass
class ListEntry:
    list_id: str
    vendor_id: Optional[str]
    detail: str
    source: str  # URL of the document or report that supports the entry
    extra: Dict[str, Any] = field(default_factory=dict)


class KB:
    def __init__(self) -> None:
        vdoc = _load_yaml("vendors.yaml")
        self.vendors_retrieved = str(vdoc.get("retrieved"))
        self.vendors: Dict[str, Vendor] = {}
        for vid, v in vdoc["vendors"].items():
            self.vendors[vid] = Vendor(
                id=vid,
                name=v["name"],
                aliases=list(v.get("aliases") or []),
                products=list(v.get("products") or []),
                domicile=v.get("domicile"),
                hq=v.get("hq"),
                manufacturing=list(v.get("manufacturing") or []),
                sources=list(v.get("sources") or []),
                notes=list(v.get("notes") or []),
                domicile_basis=v.get("domicile_basis"),
            )
        self._alias_index: List[Tuple[str, str]] = []
        self._product_index: List[Tuple[str, str]] = []
        for vid, v in self.vendors.items():
            for a in [v.name, vid] + v.aliases:
                self._alias_index.append((norm(a), vid))
            for p in v.products:
                self._product_index.append((norm(p), vid))
        # longest names first so "Hex Technology" wins over "Hex"
        self._alias_index.sort(key=lambda t: -len(t[0]))
        self._product_index.sort(key=lambda t: -len(t[0]))

        rdoc = _load_yaml("rules.yaml")
        self.rules_version = str(rdoc.get("version"))
        self.countries: Dict[str, Any] = rdoc["countries"]
        self.groups: Dict[str, List[str]] = rdoc["groups"]
        self.rules: List[Rule] = [self._rule(r) for r in rdoc["rules"]]

        self.lists: Dict[str, Dict[str, Any]] = {}
        self.list_entries: Dict[str, List[ListEntry]] = {}
        self._load_named_lists(_load_yaml("lists/named.yaml"))
        self._load_csl(_load_yaml("lists/csl.yaml"))

        self.boards = _load_yaml("boards.yaml")
        self.drivers = _load_yaml("drivers.yaml")
        self.px4 = _load_json("generated/px4.json")
        self.ardupilot = _load_json("generated/ardupilot.json")
        self.extra_blue: List[Dict[str, str]] = []

    # ------------------------------------------------------------ loading --
    def _rule(self, r: Dict[str, Any]) -> Rule:
        cats: List[str] = []
        for item in r.get("applies_to") or []:
            cats.extend(self.groups.get(item, [item]))
        eff = r.get("effective")
        params = dict(r.get("params") or {})
        for k, v in list(params.items()):
            if isinstance(v, date):
                params[k] = v.isoformat()
        return Rule(
            id=r["id"],
            title=r["title"],
            citation=r["citation"],
            url=r["url"],
            quote=r.get("quote", ""),
            profiles=list(r.get("profiles") or []),
            effective=eff.isoformat() if isinstance(eff, date) else eff,
            categories=cats,
            test=r["test"],
            params=params,
            notes=list(r.get("notes") or []),
        )

    def _load_named_lists(self, doc: Dict[str, Any]) -> None:
        for lid, lst in doc["lists"].items():
            self.lists[lid] = {k: v for k, v in lst.items() if k != "entries"}
            entries = []
            for e in lst.get("entries") or []:
                entries.append(
                    ListEntry(
                        list_id=lid,
                        vendor_id=e.get("vendor_id"),
                        detail=e.get("detail") or e.get("scope") or e.get("product") or "",
                        source=e.get("reported_by") or e.get("source") or lst.get("url", ""),
                        extra={k: v for k, v in e.items() if k not in ("vendor_id",)},
                    )
                )
            self.list_entries[lid] = entries

    def _load_csl(self, doc: Dict[str, Any]) -> None:
        self.csl_snapshot = str(doc.get("snapshot"))
        all_e, sdn, el = [], [], []
        for e in doc.get("entries") or []:
            cite = e.get("federal_register") or ""
            le = ListEntry(
                list_id="csl",
                vendor_id=e["vendor_id"],
                detail=f"{e['name']} ({e['list']}{', ' + cite if cite else ''}"
                f"{', listed ' + e['start_date'] if e.get('start_date') else ''})",
                source=doc.get("source", ""),
                extra=e,
            )
            all_e.append(le)
            if e["list"].startswith("Specially Designated Nationals"):
                sdn.append(ListEntry(**{**le.__dict__, "list_id": "csl_sdn"}))
            if e["list"].startswith("Entity List"):
                el.append(ListEntry(**{**le.__dict__, "list_id": "csl_el"}))
        meta = {"title": "Consolidated Screening List (snapshot)", "url": doc.get("source"), "as_of": self.csl_snapshot}
        self.lists["csl"] = meta
        self.lists["csl_sdn"] = {**meta, "title": "OFAC Specially Designated Nationals (via CSL snapshot)"}
        self.lists["csl_el"] = {**meta, "title": "BIS Entity List (via CSL snapshot)"}
        self.list_entries.update({"csl": all_e, "csl_sdn": sdn, "csl_el": el})

    def load_csl_file(self, path: str) -> int:
        """Replace the CSL snapshot with the full downloaded list, matched to known vendors."""
        data = json.load(open(path, encoding="utf-8"))
        rows = data["results"] if isinstance(data, dict) else data
        entries: List[Dict[str, Any]] = []
        for r in rows:
            names = [r.get("name") or ""] + (r.get("alt_names") or [])
            vid = None
            for n in names:
                vid = self.vendor_by_name(n, exact=True)
                if vid:
                    break
            if not vid:
                continue
            addr = (r.get("addresses") or [{}])[0]
            entries.append(
                {
                    "vendor_id": vid,
                    "name": r.get("name"),
                    "alt_names": r.get("alt_names") or [],
                    "list": (r.get("source") or "").split(" - ")[0],
                    "federal_register": r.get("federal_register_notice"),
                    "start_date": r.get("start_date"),
                    "country": addr.get("country") or r.get("country"),
                    "city": addr.get("city"),
                }
            )
        self._load_csl(
            {
                "source": path,
                "snapshot": data.get("search_performed_at", "user file") if isinstance(data, dict) else "user file",
                "entries": entries,
            }
        )
        return len(entries)

    def load_blue_list(self, path: str) -> int:
        """Add Blue UAS items from a CSV export (columns: vendor, product)."""
        import csv

        n = 0
        with open(path, newline="", encoding="utf-8-sig") as fh:
            for row in csv.DictReader(fh):
                low = {k.lower().strip(): (v or "").strip() for k, v in row.items() if k}
                vendor = low.get("vendor") or low.get("manufacturer") or low.get("company") or ""
                product = low.get("product") or low.get("name") or low.get("model") or ""
                if not (vendor or product):
                    continue
                self.extra_blue.append(
                    {
                        "vendor_id": self.vendor_by_name(vendor) if vendor else None,
                        "vendor": vendor,
                        "product": product,
                        "source": path,
                    }
                )
                n += 1
        return n

    # ------------------------------------------------------------ lookups --
    def vendor(self, vid: Optional[str]) -> Optional[Vendor]:
        return self.vendors.get(vid) if vid else None

    def vendor_by_name(self, text: Optional[str], exact: bool = False) -> Optional[str]:
        """Find a vendor id from a company name, brand or free text."""
        if not text:
            return None
        t = norm(text)
        if not t:
            return None
        for alias, vid in self._alias_index:
            if not alias:
                continue
            if t == alias:
                return vid
            if not exact and len(alias) >= 3 and re.search(r"(^| )" + re.escape(alias) + r"( |$)", t):
                return vid
        return None

    def vendor_by_product(self, text: Optional[str]) -> Optional[str]:
        if not text:
            return None
        t = norm(text)
        for prod, vid in self._product_index:
            if len(prod) >= 3 and re.search(r"(^| )" + re.escape(prod) + r"( |$)", t):
                return vid
        return None

    def country(self, code: Optional[str]) -> Optional[str]:
        if code == "HK" and self.countries.get("treat_hk_as_cn", True):
            return "CN"
        return code

    def country_set(self, name: str) -> set:
        return set(self.countries.get(name, []))

    def entries_for(self, list_id: str, vendor_id: Optional[str]) -> List[ListEntry]:
        if not vendor_id:
            return []
        return [e for e in self.list_entries.get(list_id, []) if e.vendor_id == vendor_id]

    def blue_listed(self, vendor_id: Optional[str], product: Optional[str]) -> Optional[Dict[str, str]]:
        """Return the Blue UAS entry for a component, if its vendor and product appear."""
        items = [e.extra | {"source": e.source} for e in self.list_entries.get("blue_uas", [])] + self.extra_blue
        p = norm(product or "")
        for e in items:
            if e.get("vendor_id") and vendor_id and e["vendor_id"] != vendor_id:
                continue
            ep = norm(e.get("product") or "")
            if ep and p and (ep in p or p in ep):
                return e
        return None

    def rules_for(self, profiles: Iterable[str]) -> List[Rule]:
        wanted = set(profiles)
        if "all" in wanted:
            return list(self.rules)
        return [r for r in self.rules if "all" in r.profiles or wanted & set(r.profiles)]


@lru_cache(maxsize=1)
def default_kb() -> KB:
    return KB()
