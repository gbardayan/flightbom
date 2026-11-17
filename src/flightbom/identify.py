"""Turn raw log facts into components.

Every function here takes something an autopilot actually wrote (a board
name, a device ID, a parameter, a status line, a DroneCAN node name) and
returns Components with the evidence attached. Lookups go through the KB so
the tables stay reviewable as data.
"""

from __future__ import annotations

import re
from typing import Dict, Iterable, List, Optional, Tuple

from .kb import KB
from .model import Component, Evidence

# ---------------------------------------------------------------- boards ---


def _format(template: Optional[str], groups: Dict[str, Optional[str]]) -> Optional[str]:
    if template is None:
        return None
    safe = {k: (v or "") for k, v in groups.items()}
    return template.format(**safe).strip() or None


def decode_px4_subtype(kb: KB, ver_hw: str, subtype: Optional[str]) -> Optional[Tuple[str, Dict]]:
    """Decode ver_hw_subtype into the matching board_config.h define.

    Resistor-coded boards print PREFIX + version + revision in hex (3+3
    digits in current PX4, 1+1 in older releases). Split-versioned boards
    (FMUv5X, FMUv6X) print PREFIX + the FMU-module ID only.
    """
    board = kb.px4["boards"].get(ver_hw)
    if not board or not board.get("subtypes") or not subtype:
        return None
    st = board["subtypes"]
    prefix = st["prefix"]
    if not subtype.upper().startswith(prefix.upper()):
        return None
    digits = subtype[len(prefix) :]
    try:
        if st["split"]:
            key = f"fmum:{int(digits, 16)}"
        elif len(digits) == 6:
            key = f"{int(digits[:3], 16)},{int(digits[3:], 16)}"
        elif len(digits) == 2:  # older releases: one hex digit each, e.g. V550
            key = f"{int(digits[0], 16)},{int(digits[1], 16)}"
        elif len(digits) == 3:
            key = f"{int(digits[:1], 16)},{int(digits[1:], 16)}"
        else:
            return None
    except ValueError:
        return None
    for entry in st["ids"]:
        ekey = f"fmum:{entry['fmum']}" if "fmum" in entry else f"{entry['ver']},{entry['rev']}"
        if ekey == key:
            return key, entry | {"source": st["source"]}
    return key, {"define": None, "comment": "not listed in board_config.h", "source": st["source"]}


def px4_board(kb: KB, ver_hw: str, subtype: Optional[str], ev: Evidence) -> Component:
    """Flight controller from the PX4 ver_hw / ver_hw_subtype info fields."""
    comp = Component(category="flight_controller", name=ver_hw, confidence="reported", slot="FC", model=ver_hw, evidence=[ev])
    if subtype:
        comp.hw_version = subtype
    legacy = kb.boards["px4_legacy"].get(ver_hw)
    reference = kb.boards["px4_reference"].get(ver_hw)
    generated = kb.px4["boards"].get(ver_hw)
    if legacy:
        comp.name = legacy["product"]
        comp.vendor_id = legacy.get("vendor")
        if legacy.get("note"):
            comp.notes.append(legacy["note"])
        if legacy.get("simulation"):
            comp.notes.append("Simulation build: no flight hardware.")
            comp.confidence = "inferred"
        return comp
    if reference:
        comp.name = reference["product"]
        decoded = decode_px4_subtype(kb, ver_hw, subtype)
        hit = reference.get("subtypes", {}).get(decoded[0]) if decoded else None
        if decoded:
            comment = decoded[1].get("comment") or ""
            comp.evidence.append(
                Evidence(
                    ev.source,
                    "px4.board_config",
                    f"{subtype} -> {decoded[1].get('define')} ({comment}) in PX4 {decoded[1]['source']}",
                )
            )
        if hit:
            comp.name = hit["product"]
            comp.vendor_id = hit.get("vendor")
            if hit.get("confidence") == "inferred":
                comp.confidence = "inferred"
        elif reference.get("default_vendor"):
            comp.vendor_id = reference["default_vendor"]
            comp.confidence = "inferred"
            if reference.get("default_note"):
                comp.notes.append(reference["default_note"])
        if not comp.vendor_id:
            comp.notes.append(
                "Shared Pixhawk reference target: several companies build boards that report this name. "
                "Confirm the maker from the BOM or the board label."
            )
        if reference.get("note"):
            comp.notes.append(reference["note"])
        return comp
    if generated:
        vendor_dir = generated["vendor_dir"]
        comp.vendor_id = kb.boards["px4_vendor_dirs"].get(vendor_dir)
        vend = kb.vendor(comp.vendor_id)
        maker = vend.aliases[0] if vend and vend.aliases else vendor_dir
        comp.name = kb.boards.get("px4_products", {}).get(ver_hw) or f"{maker} {generated['model']}"
        if not comp.vendor_id:
            comp.vendor_name = vendor_dir
        comp.evidence.append(Evidence(ev.source, "px4.boards", f"PX4 board folder {generated['dir']}"))
        decoded = decode_px4_subtype(kb, ver_hw, subtype)
        if decoded and decoded[1].get("comment"):
            comp.notes.append(f"Hardware revision {subtype}: {decoded[1]['comment']}")
        return comp
    # Not an upstream PX4 board name: vendor fork or custom board.
    comp.vendor_name = ver_hw.split("_")[0]
    comp.vendor_id = kb.vendor_by_name(comp.vendor_name, exact=True)
    comp.confidence = "inferred"
    comp.notes.append(
        "Board name is not in upstream PX4; this is a vendor or custom build. The maker was guessed from the name prefix."
    )
    return comp


def ardupilot_board(kb: KB, board: str, ev: Evidence, uid: Optional[str] = None) -> Component:
    comp = Component(category="flight_controller", name=board, model=board, confidence="reported", slot="FC", evidence=[ev])
    if uid:
        comp.uids.append(uid)
    for pat in kb.boards["ardupilot_patterns"]:
        if re.search(pat["match"], board, re.I):
            comp.vendor_id = pat.get("vendor")
            if pat.get("product"):
                comp.name = f"{board} ({pat['product']})"
            if pat.get("simulation"):
                comp.notes.append("Simulation build: no flight hardware.")
            break
    if not comp.vendor_id:
        hw = kb.ardupilot["hwdefs"].get(board)
        if hw and hw.get("usb_manufacturer"):
            comp.vendor_name = hw["usb_manufacturer"]
            comp.vendor_id = kb.vendor_by_name(hw["usb_manufacturer"])
            comp.evidence.append(
                Evidence(ev.source, "ardupilot.hwdef", f'hwdef {board}: USB_STRING_MANUFACTURER "{hw["usb_manufacturer"]}"')
            )
    return comp


def ardupilot_board_from_id(kb: KB, apj_id: int) -> Optional[str]:
    """Board (hwdef folder) name for an APJ board ID from the VER message or AUTOPILOT_VERSION."""
    names = kb.ardupilot["board_ids"].get(str(apj_id))
    if not names:
        return None
    if len(set(names)) > 1:  # e.g. 9 is shared by FMUv2, FMUv3 and Cube F4 boards
        return f"{'/'.join(names)} (shared board ID {apj_id})"
    wanted = {n.upper() for n in names}
    matches = []
    for folder, hw in kb.ardupilot["hwdefs"].items():
        sym = hw.get("apj_board_id") or ""
        sym = re.sub(r"^(AP_HW|TARGET_HW|TARGET)_", "", sym).upper()
        if (sym and (sym in wanted or (sym.isdigit() and int(sym) == apj_id))) or folder.upper() in wanted:
            matches.append(folder)
    if matches:
        return min(matches, key=len)  # "CubeOrange" over "CubeOrange-bdshot"
    return names[0]


# -------------------------------------------------------- PX4 device IDs ---

BUS_TYPES = {0: "unknown", 1: "I2C", 2: "SPI", 3: "DroneCAN", 4: "simulation", 5: "serial", 6: "MAVLink"}


def px4_device_id(kb: KB, devid: int) -> Dict[str, object]:
    """Split a PX4 device_id into bus type, bus, address and driver type."""
    bus_type = devid & 0x7
    devtype = (devid >> 16) & 0xFF
    hits = kb.px4["devtypes"].get(str(devtype), [])
    return {
        "bus_type": BUS_TYPES.get(bus_type, str(bus_type)),
        "bus": (devid >> 3) & 0x1F,
        "address": (devid >> 8) & 0xFF,
        "devtype": devtype,
        "drivers": [f"{h['kind']}:{h['name']}" for h in hits],
    }


def chip_maker(kb: KB, chip: str) -> Optional[str]:
    for pattern, maker in kb.drivers["chip_makers"].items():
        if re.search(pattern, chip, re.I):
            return maker
    return None


UBLOX_GENERATIONS = {
    "00040005": "u-blox 5",
    "00040006": "u-blox 6",
    "00040007": "u-blox 7",
    "00070000": "u-blox 7",
    "00080000": "u-blox M8",
    "000A0000": "u-blox M10",
}


def ublox_generation(hw: str, sw: str = "") -> str:
    hw = hw.upper()
    if hw == "00190000":
        if sw.startswith("EXT CORE 4"):
            return "u-blox M9"
        return "u-blox F9"
    return UBLOX_GENERATIONS.get(hw, f"u-blox (hardware {hw})")


# ------------------------------------------------------------ parameters ---

NOUNS = {
    "gimbal": "gimbal",
    "gnss": "GNSS receiver",
    "rangefinder": "rangefinder",
    "can_node": "CAN device",
    "video_link": "video link",
    "camera": "camera",
    "esc": "ESC",
    "proximity": "proximity sensor",
}


def ardupilot_params(kb: KB, params: Dict[str, float], source: str) -> List[Component]:
    out: List[Component] = []
    tables = kb.ardupilot["param_values"]
    for rule in kb.drivers["ardupilot_params"]:
        rx = re.compile("^" + rule["param"] + "$")
        labels = tables.get(rule["table"], {}).get("values", {})
        for name, value in params.items():
            m = rx.match(name)
            if not m:
                continue
            v = str(int(value)) if float(value).is_integer() else str(value)
            if v in ("0", "-1") or v in rule.get("ignore", []):
                continue
            if rule.get("only") and v not in rule["only"]:
                continue
            vendor = rule.get("vendors", {}).get(v)
            named = rule.get("named", {}).get(v)
            if not vendor and not named:
                continue
            if v in rule.get("weak", []):
                continue
            label = labels.get(v, named or v)
            groups = {k: (g or "1") for k, g in m.groupdict().items()}
            groups = {k: ("" if k == "j" and g == "1" else g) for k, g in groups.items()}
            vend = kb.vendor(vendor)
            category = rule.get("categories", {}).get(v, rule["category"])
            short = vend.aliases[0] if vend and vend.aliases else (vend.name if vend else named)
            comp = Component(
                category=category,
                name=f"{short} {NOUNS.get(category, category)} ({label} driver)" if vendor else f"{named}",
                confidence="configured",
                vendor_id=vendor,
                vendor_name=None if vendor else named,
                slot=_format(rule.get("slot"), groups),
                evidence=[Evidence(source, "param", f"{name} = {v} ({label})")],
            )
            comp.notes.append("Selected by a parameter; the log does not prove the device is connected.")
            out.append(comp)
    return out


def px4_params(kb: KB, params: Dict[str, float], source: str) -> List[Component]:
    out: List[Component] = []
    for rule in kb.drivers["px4_params"]:
        rx = re.compile("^" + rule["param"] + "$")
        for name, value in params.items():
            m = rx.match(name)
            if not m or not value:
                continue
            v = str(int(value)) if float(value).is_integer() else str(value)
            if "values" in rule:
                hit = rule["values"].get(v)
                if not hit:
                    continue
                cname, vendor = hit["name"], hit.get("vendor")
            else:
                cname, vendor = rule["name"], rule.get("vendor")
            groups = m.groupdict()
            comp = Component(
                category=rule["category"],
                name=cname,
                confidence="configured",
                vendor_id=vendor,
                vendor_name=None if vendor else cname,
                slot=_format(rule.get("slot"), groups),
                evidence=[Evidence(source, "param", f"{name} = {v}")],
            )
            comp.notes.append("Selected by a parameter; the log does not prove the device is connected.")
            out.append(comp)
    return out


# ------------------------------------------------------------ text lines ---


def text_line(kb: KB, text: str, source: str, kind: str, time_s: Optional[float] = None) -> List[Component]:
    """Match one status / boot line against the text patterns."""
    text = text.strip().strip("\x00")
    out: List[Component] = []
    for pat in kb.drivers["text_patterns"]:
        m = re.match(pat["match"], text)
        if not m:
            continue
        g = m.groupdict()
        ev = Evidence(source, kind, f'"{text}"', time_s=time_s)
        if pat["id"] == "board_uid":
            board = g["board"]
            # avoid catching firmware banners such as "ChibiOS: 1234abcd ..."
            if board.endswith(":"):
                continue
            out.append(ardupilot_board(kb, board, ev, uid=g["uid"].replace(" ", "")))
            break
        if pat["id"] == "ublox_version":
            gen = ublox_generation(g["hw"], g["sw"])
            module = g.get("module")
            comp = Component(
                category="gnss",
                name=f"{gen} receiver" + (f" ({module})" if module else ""),
                confidence="reported",
                vendor_id="ublox",
                model=module or gen,
                hw_version=g["hw"],
                fw_version=g["sw"],
                slot=f"GPS{g['inst']}",
                evidence=[ev],
            )
            comp.notes.append("Identifies the u-blox receiver chip; the module around it may be built by another company.")
            out.append(comp)
            break
        if pat["id"] == "gps_detected":
            driver = g["driver"]
            vendor = kb.vendor_by_name(driver)
            comp = Component(
                category="gnss",
                name=f"{driver} GNSS receiver",
                confidence="reported",
                vendor_id=vendor,
                vendor_name=None if vendor else driver,
                slot=f"GPS{g['inst']}",
                evidence=[ev],
            )
            out.append(comp)
            break
        vendor_name = _format(pat.get("vendor_name"), g)
        vendor = pat.get("vendor") or kb.vendor_by_name(vendor_name)
        name = (
            _format(pat.get("name"), g)
            or ("ArduPilot" if pat["category"] == "operating_software" else None)
            or (kb.vendor(vendor).name if kb.vendor(vendor) else vendor_name)
            or pat["id"]
        )
        comp = Component(
            category=pat["category"],
            name=name,
            confidence="reported",
            vendor_id=vendor,
            vendor_name=None if vendor else vendor_name,
            model=_format(pat.get("model"), g),
            fw_version=_format(pat.get("fw_version"), g),
            slot=_format(pat.get("slot"), g),
            evidence=[ev],
        )
        if pat["category"] == "gimbal" and not comp.slot:
            comp.slot = "MNT1"
        if pat["category"] == "operating_software":
            comp.slot = "FW"
        if pat.get("note"):
            comp.notes.append(_format(pat["note"], g))
        out.append(comp)
        break
    return out


# --------------------------------------------------- DroneCAN / MAVLink ---

_CAN_CATEGORY = [
    (r"gps|gnss|rtk|f9p|m9n|m10|here[34]|neo", "gnss"),
    (r"esc", "esc"),
    (r"airspeed|aspd", "airspeed"),
    (r"flow", "optical_flow"),
    (r"rangefinder|dist|lidar|tfmini|radar", "rangefinder"),
    (r"bms|batt|battery|smartbat|batterytag", "battery"),
    (r"pmu|power|pdb|currmon", "power_module"),
    (r"adsb", "adsb"),
    (r"remote.?id|odid|rid", "remote_id"),
    (r"servo|pwm", "other"),
    (r"mag|compass", "can_node"),
]


def can_category(name: str) -> str:
    low = name.lower()
    for rx, cat in _CAN_CATEGORY:
        if re.search(rx, low):
            return cat
    return "can_node"


def dronecan_vendor(kb: KB, node_name: str) -> Tuple[Optional[str], Optional[str]]:
    """Vendor id (or plain name) for a DroneCAN node name."""
    if node_name.startswith("org.ardupilot."):
        board = re.sub(r"\(\d+\)$", "", node_name[len("org.ardupilot.") :])
        for pat in kb.boards["ardupilot_patterns"]:
            if re.search(pat["match"], board, re.I) and pat.get("vendor"):
                return pat["vendor"], None
        vid = kb.vendor_by_name(re.split(r"[-_]", board)[0])
        return vid, None if vid else board
    for prefix, target in kb.drivers["dronecan_prefixes"].items():
        if node_name.startswith(prefix):
            if isinstance(target, dict):
                return None, target.get("name")
            return target, None
    vid = kb.vendor_by_name(node_name)
    return vid, None


def dronecan_node(
    kb: KB,
    name: str,
    ev: Evidence,
    hw: Optional[str] = None,
    sw: Optional[str] = None,
    uid: Optional[str] = None,
    category: Optional[str] = None,
) -> Component:
    vendor, vendor_name = dronecan_vendor(kb, name)
    comp = Component(
        category=category or can_category(name),
        name=name,
        confidence="reported",
        vendor_id=vendor,
        vendor_name=vendor_name,
        model=name,
        hw_version=hw,
        fw_version=sw,
        slot=f"CAN:{name}",
        evidence=[ev],
    )
    if uid:
        comp.uids.append(uid)
    if name.startswith("org.ardupilot."):
        comp.notes.append("ArduPilot peripheral firmware (AP_Periph); the node name is the hwdef board it was built for.")
    return comp


def mavlink_device(
    kb: KB,
    category: str,
    vendor_name: str,
    model: str,
    ev: Evidence,
    fw: Optional[str] = None,
    hw: Optional[str] = None,
    uid: Optional[str] = None,
    slot: Optional[str] = None,
) -> Component:
    vendor_name = vendor_name.strip().strip("\x00")
    model = model.strip().strip("\x00")
    vid = kb.vendor_by_name(vendor_name) or kb.vendor_by_product(model)
    comp = Component(
        category=category,
        name=f"{vendor_name} {model}".strip() or "unnamed device",
        confidence="reported",
        vendor_id=vid,
        vendor_name=None if vid else (vendor_name or None),
        model=model or None,
        fw_version=fw,
        hw_version=hw,
        slot=slot,
        evidence=[ev],
    )
    if uid and uid not in ("0", ""):
        comp.uids.append(uid)
    return comp


def version_from_int(v: int) -> str:
    """PX4/ArduPilot packed versions: 0xMMmmppTT."""
    major, minor, patch, kind = (v >> 24) & 0xFF, (v >> 16) & 0xFF, (v >> 8) & 0xFF, v & 0xFF
    label = {0: "dev", 64: "alpha", 128: "beta", 192: "rc", 255: ""}.get(kind, f"type {kind}")
    return f"v{major}.{minor}.{patch}" + (f" {label}" if label else "")


def cta2063(uas_id: str) -> Optional[Dict[str, str]]:
    """Split an ANSI/CTA-2063-A serial number (Remote ID basic ID type 1).

    Format: 4-character manufacturer code, 1 length character, then the
    manufacturer's serial. The manufacturer code is assigned by ICAO; this
    returns it as observed and does not resolve it to a company.
    """
    uas_id = uas_id.strip().strip("\x00")
    if len(uas_id) < 6 or not re.match(r"^[0-9A-HJ-NP-Z]{4}[1-9A-F]", uas_id):
        return None
    return {"mfr_code": uas_id[:4], "length_code": uas_id[4], "serial": uas_id[5:]}


def unique(components: Iterable[Component]) -> List[Component]:
    by_key: Dict[str, Component] = {}
    for c in components:
        if c.key in by_key:
            by_key[c.key].merge(c)
        else:
            by_key[c.key] = c
    return list(by_key.values())
