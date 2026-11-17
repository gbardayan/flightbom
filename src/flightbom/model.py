"""Core data model.

An Inventory is what we could establish about one aircraft from one or more
evidence files. Each Component carries the Evidence that put it there, so a
reviewer can always trace a finding back to a log line, a parameter or a BOM
row. Findings are produced later by the rules engine; nothing in this module
makes a legal judgment.
"""

from __future__ import annotations

import hashlib
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional

# Component categories. The names are ours; the mapping to the categories each
# law uses ("flight controllers, radios, data transmission devices, cameras, or
# gimbals" for section 848, the eight FCC critical-component groups, ...) lives
# in data/rules.yaml so it can be reviewed next to the statutory text.
CATEGORIES = {
    "aircraft": "Complete aircraft / airframe",
    "flight_controller": "Flight controller (autopilot)",
    "companion_computer": "Companion / mission computer",
    "operating_software": "Autopilot firmware / operating software",
    "data_link": "Telemetry or data radio",
    "rc_link": "RC control link (receiver / transmitter)",
    "video_link": "Video transmitter / video link",
    "cellular_modem": "Cellular modem",
    "camera": "Camera",
    "gimbal": "Gimbal",
    "gnss": "GNSS receiver (navigation)",
    "rangefinder": "Rangefinder / lidar / radar altimeter",
    "proximity": "Proximity / obstacle sensor",
    "optical_flow": "Optical flow sensor",
    "airspeed": "Airspeed sensor",
    "esc": "Electronic speed controller",
    "motor": "Motor",
    "battery": "Battery / battery management",
    "power_module": "Power module / PDB",
    "remote_id": "Remote ID module",
    "adsb": "ADS-B receiver / transponder",
    "ground_control": "Ground control station / UAS controller",
    "network_service": "Network connectivity or data storage service",
    "can_node": "CAN peripheral (function not yet resolved)",
    "sensor_chip": "Sensor chip inside another component",
    "efi": "Engine control (EFI)",
    "other": "Other",
}

# How sure we are that a component is physically present.
#   reported   - the device identified itself (DroneCAN node info, MAVLink
#                CAMERA_INFORMATION, u-blox MON-VER, board ID in the log header)
#   configured - only a driver setting says so (e.g. MNT1_TYPE=8 selects the
#                SIYI driver); the device may not be connected
#   declared   - stated in a bill of materials or supplied by the user
#   inferred   - a heuristic match (name patterns, defaults)
CONFIDENCE = ("reported", "configured", "declared", "inferred")


@dataclass
class Evidence:
    source: str  # evidence file name (no directories)
    kind: str  # e.g. "ulog.info", "dataflash.MSG", "mavlink.CAMERA_INFORMATION", "bom.row"
    detail: str  # human-readable excerpt, e.g. 'ver_hw = CUAV_X7PRO'
    time_s: Optional[float] = None  # seconds since boot, when the source has it
    line: Optional[int] = None  # line number for text sources such as BOM CSVs

    def to_dict(self) -> Dict[str, Any]:
        return {k: v for k, v in asdict(self).items() if v is not None}


def short_hash(value: str) -> str:
    """Stable, non-reversible tag for hardware serials and MCU unique IDs.

    Reports default to hashed IDs so they can be shared without disclosing
    airframe serial numbers, while still letting two reports be compared.
    """
    return hashlib.sha256(value.strip().upper().encode()).hexdigest()[:16]


@dataclass
class Component:
    category: str
    name: str
    confidence: str
    vendor_id: Optional[str] = None  # key into data/vendors.yaml
    vendor_name: Optional[str] = None  # as observed, before resolution
    model: Optional[str] = None
    hw_version: Optional[str] = None
    fw_version: Optional[str] = None
    uids: List[str] = field(default_factory=list)  # raw serials / unique IDs (never printed by default)
    quantity: Optional[int] = None  # identical units seen (e.g. four ESCs on CAN)
    slot: Optional[str] = None  # where it sits, e.g. "FC", "GPS1", "MNT1", "CAN:org.ardupilot.ARK_GPS"
    parent: Optional[str] = None  # key of the component this one lives inside
    country_of_origin: Optional[str] = None  # only when a source (usually a BOM) states it
    notes: List[str] = field(default_factory=list)
    evidence: List[Evidence] = field(default_factory=list)

    @property
    def key(self) -> str:
        """Identity used to merge sightings and to diff two inventories.

        A component with a slot (FC, GPS1, MNT1, a CAN node name) is keyed by
        category and slot, so a part swapped in the same slot shows up as a
        change rather than as one removal plus one addition.
        """
        if self.slot:
            return f"{self.category}:{self.slot}".lower()
        ident = self.model or self.name
        return f"{self.category}:{(self.vendor_id or self.vendor_name or '?')}:{ident}".lower()

    @property
    def uid_hashes(self) -> List[str]:
        return [short_hash(u) for u in self.uids]

    @property
    def units(self) -> int:
        return self.quantity or max(len(self.uids), 1)

    def merge(self, other: Component) -> None:
        """Fold a second sighting of the same part into this one."""
        order = {c: i for i, c in enumerate(CONFIDENCE)}
        if order[other.confidence] < order[self.confidence]:
            self.confidence = other.confidence
        if self.vendor_id and other.vendor_id and self.vendor_id != other.vendor_id:
            note = f"Conflicting maker evidence: {self.vendor_id} vs {other.vendor_id}."
            if note not in self.notes:
                self.notes.append(note)
        # a reported, more specific name beats a generic one
        if other.name and (
            (other.confidence == "reported" and self.confidence != "reported")
            or (other.model and not self.model)
            or (other.hw_version and not self.hw_version)
        ):
            self.name = other.name
        for attr in ("vendor_id", "vendor_name", "model", "hw_version", "fw_version", "country_of_origin", "parent"):
            if getattr(self, attr) is None and getattr(other, attr) is not None:
                setattr(self, attr, getattr(other, attr))
        for u in other.uids:
            if u not in self.uids:
                self.uids.append(u)
        if other.quantity and (self.quantity or 0) < other.quantity:
            self.quantity = other.quantity
        for n in other.notes:
            if n not in self.notes:
                self.notes.append(n)
        seen = {(e.source, e.kind, e.detail) for e in self.evidence}
        self.evidence.extend(e for e in other.evidence if (e.source, e.kind, e.detail) not in seen)

    def to_dict(self, show_uids: bool = False) -> Dict[str, Any]:
        d = {
            "key": self.key,
            "category": self.category,
            "name": self.name,
            "confidence": self.confidence,
            "vendor_id": self.vendor_id,
            "vendor_name": self.vendor_name,
            "model": self.model,
            "hw_version": self.hw_version,
            "fw_version": self.fw_version,
            "slot": self.slot,
            "parent": self.parent,
            "country_of_origin": self.country_of_origin,
            "units": self.units if self.units > 1 else None,
            "uid_hashes": self.uid_hashes,
            "notes": self.notes,
            "evidence": [e.to_dict() for e in self.evidence],
        }
        if show_uids:
            d["uids"] = self.uids
        return {k: v for k, v in d.items() if v not in (None, [], "")}


@dataclass
class Inventory:
    """Everything established about one aircraft."""

    sources: List[Dict[str, Any]] = field(default_factory=list)  # file name, type, sha256, size
    autopilot: Optional[str] = None  # "PX4", "ArduPilot", or None
    vehicle_type: Optional[str] = None
    vehicle_uid: Optional[str] = None  # raw; hashed on output
    components: List[Component] = field(default_factory=list)
    params: Dict[str, float] = field(default_factory=dict)
    warnings: List[str] = field(default_factory=list)

    def add(self, comp: Component) -> Component:
        for existing in self.components:
            if existing.key == comp.key:
                existing.merge(comp)
                return existing
        self.components.append(comp)
        return comp

    def by_category(self, *cats: str) -> List[Component]:
        return [c for c in self.components if c.category in cats]

    def absorb(self, other: Inventory) -> None:
        self.sources.extend(other.sources)
        self.autopilot = self.autopilot or other.autopilot
        self.vehicle_type = self.vehicle_type or other.vehicle_type
        self.vehicle_uid = self.vehicle_uid or other.vehicle_uid
        for c in other.components:
            self.add(c)
        for k, v in other.params.items():
            self.params.setdefault(k, v)
        self.warnings.extend(other.warnings)

    def to_dict(self, show_uids: bool = False) -> Dict[str, Any]:
        return {
            "sources": self.sources,
            "autopilot": self.autopilot,
            "vehicle_type": self.vehicle_type,
            "vehicle_uid_hash": short_hash(self.vehicle_uid) if self.vehicle_uid else None,
            "components": [c.to_dict(show_uids) for c in self.components],
            "warnings": self.warnings,
        }


SEVERITIES = ("blocked", "upcoming", "review", "info")


@dataclass
class Finding:
    rule_id: str
    severity: str  # one of SEVERITIES
    title: str
    message: str  # plain-language explanation for this component
    component_key: Optional[str]
    profiles: List[str]
    citation: str
    url: str
    effective: Optional[str] = None  # ISO date the obligation starts (or started)
    until: Optional[str] = None  # ISO date an exemption or rule ends, when known

    def to_dict(self) -> Dict[str, Any]:
        return {k: v for k, v in asdict(self).items() if v not in (None, [], "")}
