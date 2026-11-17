#!/usr/bin/env python3
"""Regenerate flightbom's identification tables from PX4 and ArduPilot source trees.

The tables are facts read out of the autopilot projects' own source files:
board names, board IDs, hardware revision IDs, sensor driver codes and the
DroneCAN node names that ArduPilot peripheral firmware announces. Nothing in
those trees is built or executed; files are only read as text.

Usage:
    python tools/gen_tables.py --px4 ~/src/PX4-Autopilot --ardupilot ~/src/ardupilot

Writes JSON files to src/flightbom/data/generated/. Each file records the
upstream commit it was generated from, so a table can always be traced back.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "src" / "flightbom" / "data" / "generated"


def git_rev(tree: Path) -> dict:
    def run(*args: str) -> str:
        return subprocess.run(["git", "-C", str(tree), *args], capture_output=True, text=True, check=True).stdout.strip()

    return {
        "commit": run("rev-parse", "HEAD"),
        "date": run("log", "-1", "--format=%cs"),
        "remote": run("config", "--get", "remote.origin.url"),
    }


# ---------------------------------------------------------------- PX4 -------


def px4_boards(tree: Path) -> dict:
    """Map the ver_hw string PX4 writes into every ULog to the board folder.

    PX4 sets PX4_BOARD_NAME = upper("<vendor>_<model>") with '-' replaced by
    '_' (cmake/px4_config.cmake), and the logger writes it as ver_hw.
    """
    boards = {}
    for d in sorted((tree / "boards").glob("*/*")):
        if not d.is_dir() or not any(d.glob("*.px4board")):
            continue
        vendor, model = d.parent.name, d.name
        name = f"{vendor}_{model}".upper().replace("-", "_")
        boards[name] = {"dir": f"boards/{vendor}/{model}", "vendor_dir": vendor, "model": model, "subtypes": px4_subtypes(d)}
    return boards


_VER_REV = re.compile(r"#define\s+(\w+)\s+HW_VER_REV\(\s*(0x[0-9a-fA-F]+|\d+)\s*,\s*(0x[0-9a-fA-F]+|\d+)\s*\)\s*(?://\s*(.*))?")
_FMUM = re.compile(r"#define\s+(\w+)\s+HW_FMUM_ID\(\s*(0x[0-9a-fA-F]+|\d+)\s*\)\s*(?://\s*(.*))?")
_PREFIX = re.compile(r'#define\s+HW_INFO_INIT_PREFIX\s+"([^"]+)"')


def px4_subtypes(board_dir: Path) -> dict | None:
    """Hardware version/revision IDs a board can report as ver_hw_subtype.

    Boards with resistor-coded versioning print HW_INFO_INIT_PREFIX followed by
    the version and revision in hex. Boards with split versioning (FMUv5X,
    FMUv6X) print only the FMU-module ID. The comments next to each define in
    board_config.h say which product or manufacturer the ID belongs to.
    """
    cfg = board_dir / "src" / "board_config.h"
    if not cfg.exists():
        return None
    text = cfg.read_text(errors="replace")
    prefix = _PREFIX.search(text)
    if not prefix:
        return None
    split = "BOARD_HAS_HW_SPLIT_VERSIONING" in text
    entries = []
    for m in _VER_REV.finditer(text):
        entries.append(
            {"define": m.group(1), "ver": int(m.group(2), 0), "rev": int(m.group(3), 0), "comment": (m.group(4) or "").strip()}
        )
    for m in _FMUM.finditer(text):
        entries.append({"define": m.group(1), "fmum": int(m.group(2), 0), "comment": (m.group(3) or "").strip()})
    if not entries:
        return None
    return {
        "prefix": prefix.group(1),
        "split": split,
        "ids": entries,
        "source": f"{board_dir.relative_to(board_dir.parents[2])}/src/board_config.h",
    }


_DEVTYPE = re.compile(r"#define\s+DRV_(\w+?)_DEVTYPE_(\w+)\s+(0x[0-9a-fA-F]+|\d+)")


def px4_devtypes(tree: Path) -> dict:
    """Sensor driver codes stored in the devtype byte of PX4 device IDs."""
    out = {}
    for m in _DEVTYPE.finditer((tree / "src" / "drivers" / "drv_sensor.h").read_text()):
        kind, name, code = m.group(1), m.group(2), int(m.group(3), 0)
        out.setdefault(str(code), []).append({"kind": kind, "name": name})
    return out


# ---------------------------------------------------------- ArduPilot -------

_BOARD_ID = re.compile(r"^\s*((?:AP_HW|TARGET_HW|TARGET)_[\w\-\.]+)\s+(\d+)", re.M)


def ardupilot_board_ids(tree: Path) -> dict:
    """APJ board IDs (logged in the VER message) to board names."""
    out: dict[str, list[str]] = {}
    for m in _BOARD_ID.finditer((tree / "Tools" / "AP_Bootloader" / "board_types.txt").read_text()):
        name = re.sub(r"^(AP_HW|TARGET_HW|TARGET)_", "", m.group(1))
        out.setdefault(m.group(2), []).append(name)
    return out


def ardupilot_hwdefs(tree: Path) -> dict:
    """hwdef folders: board ID, declared USB manufacturer, and peripheral node name."""
    root = tree / "libraries" / "AP_HAL_ChibiOS" / "hwdef"
    out = {}
    for d in sorted(root.iterdir()):
        f = d / "hwdef.dat"
        if not f.is_file():
            continue
        t = f.read_text(errors="replace")

        def get(key: str, t: str = t) -> str | None:
            m = re.search(r"^\s*(?:define\s+)?" + key + r"\s+(.+?)\s*$", t, re.M)
            return m.group(1).strip().strip('"') if m else None

        periph = bool(re.search(r"^\s*env\s+AP_PERIPH\s+1", t, re.M)) or "AP_PERIPH" in t
        node = get("CAN_APP_NODE_NAME")
        if periph and not node:
            node = f"org.ardupilot.{d.name}"  # Tools/AP_Periph/AP_Periph.h default
        entry = {
            k: v
            for k, v in {
                "apj_board_id": get("APJ_BOARD_ID"),
                "usb_manufacturer": get("USB_STRING_MANUFACTURER"),
                "usb_vendor": get("USB_VENDOR"),
                "usb_product": get("USB_PRODUCT"),
                "periph_node_name": node,
                "has_readme": (d / "README.md").exists() or None,
            }.items()
            if v
        }
        out[d.name] = entry
    return out


def ardupilot_param_values(tree: Path, wanted: dict[str, tuple[str, str]]) -> dict:
    """@Values tables for driver-selection parameters, straight from the source docs.

    A parameter's comment block may hold one @Values line with a comma list,
    or one @Values line per value (AP_RangeFinder does this).
    """
    out = {}
    for label, (rel, tag) in wanted.items():
        lines = (tree / rel).read_text(errors="replace").splitlines()
        try:
            i = next(n for n, line in enumerate(lines) if re.match(r"\s*//\s*@Param:\s*" + tag + r"\s*$", line))
        except StopIteration:
            raise SystemExit(f"no @Param {tag} in {rel}") from None
        values = {}
        for line in lines[i + 1 :]:
            m = re.match(r"\s*//\s*@(\w+):\s*(.*)", line)
            if not m or m.group(1) == "Param":
                break
            if m.group(1) == "Values":
                for part in m.group(2).split(","):
                    if ":" in part:
                        k, v = part.split(":", 1)
                        values[k.strip()] = v.strip()
        if not values:
            raise SystemExit(f"no @Values for {label} ({tag}) in {rel}")
        out[label] = {"source": rel, "values": values}
    return out


AP_PARAMS = {
    # label: (file, @Param tag as it appears in the source)
    "MNTx_TYPE": ("libraries/AP_Mount/AP_Mount_Params.cpp", "_TYPE"),
    "GPSx_TYPE": ("libraries/AP_GPS/AP_GPS_Params.cpp", "TYPE"),
    "RNGFNDx_TYPE": ("libraries/AP_RangeFinder/AP_RangeFinder_Params.cpp", "TYPE"),
    "CAN_Dx_PROTOCOL": ("libraries/AP_CANManager/AP_CANManager_CANDriver_Params.cpp", "PROTOCOL"),
    "CAMx_TYPE": ("libraries/AP_Camera/AP_Camera_Params.cpp", "_TYPE"),
    "SERIALx_PROTOCOL": ("libraries/AP_SerialManager/AP_SerialManager.cpp", "1_PROTOCOL"),
    "PRXx_TYPE": ("libraries/AP_Proximity/AP_Proximity_Params.cpp", "_TYPE"),
    "EFI_TYPE": ("libraries/AP_EFI/AP_EFI.cpp", "_TYPE"),
    "FLOW_TYPE": ("libraries/AP_OpticalFlow/AP_OpticalFlow.cpp", "_TYPE"),
}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--px4", type=Path, required=True)
    ap.add_argument("--ardupilot", type=Path, required=True)
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)

    px4 = {"upstream": git_rev(args.px4), "boards": px4_boards(args.px4), "devtypes": px4_devtypes(args.px4)}
    (OUT / "px4.json").write_text(json.dumps(px4, indent=1, sort_keys=True) + "\n")

    ardu = {
        "upstream": git_rev(args.ardupilot),
        "board_ids": ardupilot_board_ids(args.ardupilot),
        "hwdefs": ardupilot_hwdefs(args.ardupilot),
        "param_values": ardupilot_param_values(args.ardupilot, AP_PARAMS),
    }
    (OUT / "ardupilot.json").write_text(json.dumps(ardu, indent=1, sort_keys=True) + "\n")
    print(f"px4: {len(px4['boards'])} boards, {len(px4['devtypes'])} devtype codes")
    print(
        f"ardupilot: {len(ardu['board_ids'])} board IDs, {len(ardu['hwdefs'])} hwdefs, "
        f"{len(ardu['param_values'])} parameter value tables"
    )


if __name__ == "__main__":
    main()
