"""Configuration control: freeze an approved parts list, then check later flights against it.

A Blue UAS clearance, an ATO or a customer acceptance applies to one
configuration. Field swaps (a different GPS puck, a replacement gimbal, a
reflashed flight controller) quietly move an aircraft off it. `baseline`
records the approved configuration from a known-good log; `diff` reports what
changed in any later log, down to hardware serials, without storing the
serials themselves (they are kept as hashes).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List

from . import __version__
from .model import Inventory

FIELDS = ("category", "name", "vendor_id", "vendor_name", "model", "hw_version", "fw_version", "units")


def make(inv: Inventory) -> Dict[str, Any]:
    comps = []
    for c in inv.components:
        if c.confidence == "configured":
            continue  # a driver setting is not hardware
        d = {k: getattr(c, k) for k in FIELDS}
        d["key"] = c.key
        d["uid_hashes"] = sorted(c.uid_hashes)
        comps.append({k: v for k, v in d.items() if v not in (None, [], "")})
    return {
        "flightbom": "baseline",
        "version": 1,
        "tool": __version__,
        "created": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "sources": [{k: s.get(k) for k in ("file", "type", "sha256")} for s in inv.sources],
        "components": sorted(comps, key=lambda d: d["key"]),
    }


@dataclass
class Change:
    kind: str  # added | removed | changed
    key: str
    name: str
    details: List[str] = field(default_factory=list)


def diff(baseline: Dict[str, Any], current: Inventory, ignore_firmware: bool = False) -> List[Change]:
    base = {c["key"]: c for c in baseline["components"]}
    now = {c["key"]: c for c in make(current)["components"]}
    out: List[Change] = []
    for key in sorted(set(base) | set(now)):
        b, n = base.get(key), now.get(key)
        if b and not n:
            out.append(Change("removed", key, b["name"]))
        elif n and not b:
            out.append(Change("added", key, n["name"], [f"maker {n.get('vendor_id') or n.get('vendor_name') or 'unknown'}"]))
        else:
            details = []
            for f in ("vendor_id", "vendor_name", "model", "hw_version", "fw_version", "units"):
                if f == "fw_version" and ignore_firmware:
                    continue
                if b.get(f) != n.get(f):
                    details.append(f"{f}: {b.get(f)!r} -> {n.get(f)!r}")
            bu, nu = set(b.get("uid_hashes", [])), set(n.get("uid_hashes", []))
            if bu and nu and bu != nu:
                gone, new = sorted(bu - nu), sorted(nu - bu)
                details.append(f"serials changed: {len(gone)} removed, {len(new)} new ({', '.join(h[:8] for h in new)})")
            if details:
                out.append(Change("changed", key, n["name"], details))
    return out


def load(path: str) -> Dict[str, Any]:
    doc = json.load(open(path, encoding="utf-8"))
    if doc.get("flightbom") != "baseline":
        raise ValueError(f"{path} is not a flightbom baseline")
    return doc


def render(changes: List[Change], fmt: str = "text") -> str:
    if fmt == "json":
        return json.dumps([c.__dict__ for c in changes], indent=2) + "\n"
    if not changes:
        return (
            "No changes from the baseline configuration.\n" if fmt == "text" else "No changes from the baseline configuration.\n"
        )
    if fmt == "md":
        lines = ["## Configuration changes", "", "| Change | Part | Details |", "|---|---|---|"]
        lines += [f"| {c.kind} | {c.name} | {'; '.join(c.details)} |" for c in changes]
        return "\n".join(lines) + "\n"
    lines = [f"{len(changes)} change(s) from the baseline configuration:"]
    for c in changes:
        lines.append(f"  {c.kind:8} {c.name}  [{c.key}]")
        lines += [f"           {d}" for d in c.details]
    return "\n".join(lines) + "\n"
