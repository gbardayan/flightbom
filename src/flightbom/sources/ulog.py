"""PX4 ULog (.ulg) flight logs.

Reads only the topics that identify hardware, so multi-hundred-megabyte logs
parse quickly. What PX4 records about hardware:

* info fields: ver_hw (board target), ver_hw_subtype (hardware revision
  resistors), sys_mcu, sys_uuid, ver_sw / ver_sw_release, vendor and OEM
  version strings
* device_id on every sensor topic: bus type, address and the driver that
  produced the data (drv_sensor.h devtype codes)
* device_information (PX4 v1.16+): DroneCAN node names, firmware and hardware
  versions and serial numbers of external devices
* telemetry_status: which MAVLink component types (camera, gimbal, Remote ID,
  companion computer) were heard on each link
* parameters: driver selections such as SENS_TFMINI_CFG
"""

from __future__ import annotations

import os
from typing import Dict, Optional

from ..identify import chip_maker, dronecan_node, px4_board, px4_device_id, px4_params, text_line, version_from_int
from ..kb import KB
from ..model import Component, Evidence, Inventory

TOPICS = [
    "device_information",
    "sensor_gps",
    "sensor_accel",
    "sensor_gyro",
    "sensor_mag",
    "sensor_baro",
    "distance_sensor",
    "esc_status",
    "vehicle_status",
    "telemetry_status",
    "radio_status",
    "differential_pressure",
    "airspeed",
    "sensor_optical_flow",
    "gimbal_device_information",
]

DEVICE_TYPES = {  # device_information.device_type -> category
    0: "can_node",
    1: "airspeed",
    2: "esc",
    3: "other",
    4: "gnss",
    5: "can_node",
    6: "other",
    7: "rangefinder",
    8: "other",
    9: "can_node",
    10: "optical_flow",
    11: "can_node",
    12: "can_node",
    13: "airspeed",
    14: "battery",
    15: "other",
    16: "adsb",
    17: "companion_computer",
    18: "rangefinder",
    19: "camera",
}

VEHICLE_TYPES = {1: "multirotor", 2: "fixed wing", 3: "rover", 4: "airship", 5: "boat"}

HEARTBEAT_FIELDS = {  # telemetry_status heartbeat_type_* -> category
    "heartbeat_type_camera": ("camera", "MAVLink camera"),
    "heartbeat_type_gimbal": ("gimbal", "MAVLink gimbal"),
    "heartbeat_type_odid": ("remote_id", "Open Drone ID / Remote ID module"),
    "heartbeat_type_adsb": ("adsb", "ADS-B receiver"),
    "heartbeat_type_onboard_controller": ("companion_computer", "Companion computer (MAVLink)"),
    "heartbeat_type_parachute": ("other", "Parachute (MAVLink)"),
}


def _chars(fd: Dict, prefix: str, i: int) -> str:
    if prefix in fd:  # some pyulog versions decode char arrays directly
        v = fd[prefix][i]
        return v.decode(errors="replace") if isinstance(v, bytes) else str(v)
    keys = sorted((k for k in fd if k.startswith(prefix + "[")), key=lambda k: int(k[len(prefix) + 1 : -1]))
    return "".join(chr(int(fd[k][i])) for k in keys if 0 < int(fd[k][i]) < 256).strip()


def read(path: str, kb: KB, inv: Optional[Inventory] = None) -> Inventory:
    from pyulog import ULog

    inv = inv or Inventory()
    src = os.path.basename(path)
    log = ULog(path, message_name_filter_list=TOPICS, disable_str_exceptions=True)
    info = log.msg_info_dict
    inv.autopilot = "PX4"

    def ev(kind: str, detail: str, t_us: Optional[int] = None) -> Evidence:
        return Evidence(src, kind, detail, time_s=(t_us - log.start_timestamp) / 1e6 if t_us else None)

    # ---------------------------------------------------------- the board --
    ver_hw = info.get("ver_hw")
    fc: Optional[Component] = None
    if ver_hw:
        subtype = info.get("ver_hw_subtype")
        detail = f"ver_hw = {ver_hw}" + (f", ver_hw_subtype = {subtype}" if subtype else "")
        fc = inv.add(px4_board(kb, ver_hw, subtype, ev("ulog.info", detail)))
        if info.get("sys_mcu"):
            fc.notes.append(f"MCU: {info['sys_mcu']}")
        if info.get("sys_uuid"):
            fc.uids.append(str(info["sys_uuid"]))
            inv.vehicle_uid = inv.vehicle_uid or str(info["sys_uuid"])

    # ------------------------------------------------------ the firmware --
    rel = info.get("ver_sw_release")
    version = version_from_int(int(rel)) if isinstance(rel, int) and rel else None
    git = info.get("ver_sw")
    fw = Component(
        category="operating_software",
        name=f"PX4 {version}" if version else "PX4",
        confidence="reported",
        vendor_id="px4",
        slot="FW",
        fw_version=" ".join(x for x in [version, f"({git[:12]})" if git else None] if x),
        evidence=[ev("ulog.info", f"ver_sw_release = {rel}, ver_sw = {git}")],
    )
    if info.get("ver_sw_branch"):
        fw.notes.append(f"Built from branch {info['ver_sw_branch']}.")
    vendor_rel = info.get("ver_vendor_sw_release")
    if isinstance(vendor_rel, int) and vendor_rel not in (0, 255):
        fw.notes.append(f"Vendor firmware version {version_from_int(vendor_rel)} is set: this is a vendor build, not stock PX4.")
        fw.evidence.append(ev("ulog.info", f"ver_vendor_sw_release = {vendor_rel}"))
    if info.get("ver_oem"):
        fw.notes.append(f"OEM version string '{info['ver_oem']}' is set: this is an OEM build.")
        fw.evidence.append(ev("ulog.info", f"ver_oem = {info['ver_oem']}"))
    if info.get("sys_os_name"):
        fw.notes.append(f"Runs on {info['sys_os_name']}.")
    inv.add(fw)

    # ------------------------------------------------------------ topics --
    fc_key = fc.key if fc else None
    for d in log.data_list:
        fd = d.data
        n = len(fd.get("timestamp", []))
        if n == 0:
            continue
        t0 = int(fd["timestamp"][0])
        if d.name == "device_information":
            seen: Dict[tuple, Component] = {}
            unit_ids: Dict[tuple, set] = {}
            for i in range(n):
                name = _chars(fd, "name", i)
                if not name:
                    continue
                dtype = int(fd["device_type"][i])
                hw = _chars(fd, "hardware_version", i) or None
                sw = _chars(fd, "firmware_version", i) or None
                serial = _chars(fd, "serial_number", i) or None
                devid = int(fd["device_id"][i]) if "device_id" in fd else 0
                key = (dtype, name, hw)
                if key not in seen:
                    detail = f"device_type={dtype} name='{name}' fw={sw} hw={hw}"
                    comp = dronecan_node(
                        kb,
                        name,
                        ev("ulog.device_information", detail, int(fd["timestamp"][i])),
                        hw=hw,
                        sw=sw,
                        category=DEVICE_TYPES.get(dtype),
                    )
                    comp.slot = f"DEV:{name}"
                    seen[key], unit_ids[key] = comp, set()
                comp = seen[key]
                if serial and serial not in comp.uids:
                    comp.uids.append(serial)
                unit_ids[key].add(devid or serial)
            for key, comp in seen.items():
                comp.quantity = len(unit_ids[key]) if len(unit_ids[key]) > 1 else None
                inv.add(comp)
        elif d.name in ("sensor_accel", "sensor_gyro", "sensor_mag", "sensor_baro"):
            devid = int(fd["device_id"][0])
            dec = px4_device_id(kb, devid)
            drivers = dec["drivers"]
            chip = drivers[0].split(":", 1)[1] if drivers else f"devtype 0x{dec['devtype']:02x}"
            external = bool(fd["is_external"][0]) if "is_external" in fd else dec["bus_type"] == "DroneCAN"
            detail = (
                f"{d.name}[{d.multi_id}] device_id=0x{devid:06x}: {dec['bus_type']} bus {dec['bus']}, "
                f"address 0x{dec['address']:02x}, driver {', '.join(drivers) or '?'}"
            )
            if dec["bus_type"] == "DroneCAN":
                continue  # identified through device_information instead
            comp = Component(
                category="sensor_chip",
                name=chip,
                model=chip,
                confidence="reported",
                vendor_name=chip_maker(kb, chip),
                parent=None if external else fc_key,
                slot=f"{d.name.replace('sensor_', '')}{d.multi_id}",
                evidence=[ev("ulog.device_id", detail, t0)],
            )
            if external:
                comp.notes.append("External sensor (outside the flight controller).")
            if comp.vendor_name:
                comp.notes.append(f"Chip maker from part number: {comp.vendor_name}.")
            inv.add(comp)
        elif d.name == "sensor_gps":
            devid = int(fd["device_id"][0])
            dec = px4_device_id(kb, devid)
            drv = dec["drivers"][0].split(":", 1)[1] if dec["drivers"] else None
            table = kb.drivers["px4_devtypes"]["GPS"]
            vendor = table["vendors"].get(drv or "")
            name = table["named"].get(drv or "") or (
                f"{kb.vendor(vendor).name.split(' ')[0]} {drv.replace('UBX_', 'M').replace('UBX', 'receiver')} receiver"
                if vendor
                else f"GNSS ({drv})"
            )
            if drv and drv.startswith("UBX"):
                gen = {
                    "UBX_6": "u-blox 6",
                    "UBX_7": "u-blox 7",
                    "UBX_8": "u-blox M8",
                    "UBX_9": "u-blox M9",
                    "UBX_F9P": "u-blox F9P",
                    "UBX_10": "u-blox M10",
                    "UBX_20": "u-blox X20",
                }.get(drv, "u-blox")
                name = f"{gen} receiver"
            comp = Component(
                category="gnss",
                name=name,
                confidence="reported",
                vendor_id=vendor,
                slot=f"GPS{d.multi_id + 1}",
                model=drv,
                evidence=[
                    ev("ulog.device_id", f"sensor_gps[{d.multi_id}] device_id=0x{devid:06x}: {dec['bus_type']}, driver {drv}", t0)
                ],
            )
            if vendor == "ublox":
                comp.notes.append("Identifies the u-blox receiver chip; the module around it may be built by another company.")
            if dec["bus_type"] == "DroneCAN":
                comp.notes.append("Connected over DroneCAN; see the CAN device entries for the module maker.")
            inv.add(comp)
        elif d.name == "distance_sensor":
            devid = int(fd["device_id"][0])
            dec = px4_device_id(kb, devid)
            drv = dec["drivers"][0].split(":", 1)[1] if dec["drivers"] else None
            table = kb.drivers["px4_devtypes"]["DIST"]
            vendor = table["vendors"].get(drv or "")
            name = table["named"].get(drv or "") or (
                f"{kb.vendor(vendor).name.split(' ')[0]} rangefinder ({drv})" if vendor else f"Rangefinder ({drv})"
            )
            inv.add(
                Component(
                    category="rangefinder",
                    name=name,
                    confidence="reported",
                    vendor_id=vendor,
                    model=drv,
                    slot=f"DIST{d.multi_id + 1}",
                    evidence=[
                        ev(
                            "ulog.device_id",
                            f"distance_sensor[{d.multi_id}] device_id=0x{devid:06x}: {dec['bus_type']}, driver {drv}",
                            t0,
                        )
                    ],
                )
            )
        elif d.name == "esc_status":
            count = int(fd["esc_count"][0]) if "esc_count" in fd else 0
            ctype = int(fd["esc_connectiontype"][0]) if "esc_connectiontype" in fd else -1
            proto = {0: "PPM", 1: "serial", 2: "OneShot", 3: "I2C", 4: "DroneCAN", 5: "DShot", 6: "UAVCAN"}.get(ctype, "?")
            if count and not inv.by_category("esc"):
                inv.add(
                    Component(
                        category="esc",
                        name=f"ESCs ({proto})",
                        confidence="reported",
                        quantity=count,
                        slot="ESC",
                        evidence=[ev("ulog.esc_status", f"esc_count={count}, connection={proto}", t0)],
                        notes=["ESC maker is not reported over this protocol."],
                    )
                )
        elif d.name == "vehicle_status":
            vt = int(fd["vehicle_type"][0]) if "vehicle_type" in fd else 0
            inv.vehicle_type = inv.vehicle_type or VEHICLE_TYPES.get(vt)
            if "is_vtol" in fd and int(fd["is_vtol"][0]):
                inv.vehicle_type = "VTOL"
        elif d.name == "telemetry_status":
            for field_name, (cat, label) in HEARTBEAT_FIELDS.items():
                if field_name in fd and any(int(x) for x in fd[field_name]):
                    inv.add(
                        Component(
                            category=cat,
                            name=label,
                            confidence="reported",
                            slot=f"MAV:{cat}",
                            evidence=[ev("ulog.telemetry_status", f"{field_name} seen on link {d.multi_id}", t0)],
                            notes=["Heard on MAVLink; the log does not name the maker."],
                        )
                    )
        elif d.name == "radio_status":
            if any(int(x) for x in fd.get("rssi", [])):
                inv.add(
                    Component(
                        category="data_link",
                        name="Telemetry radio (RADIO_STATUS)",
                        confidence="reported",
                        slot="RADIO",
                        evidence=[ev("ulog.radio_status", "radio_status messages with RSSI", t0)],
                        notes=["SiK-style radios report link quality but not their maker."],
                    )
                )
        elif d.name in ("differential_pressure", "airspeed"):
            if "device_id" in fd and int(fd["device_id"][0]):
                devid = int(fd["device_id"][0])
                dec = px4_device_id(kb, devid)
                drv = dec["drivers"][0].split(":", 1)[1] if dec["drivers"] else "?"
                inv.add(
                    Component(
                        category="airspeed",
                        name=f"Airspeed sensor ({drv})",
                        model=drv,
                        confidence="reported",
                        vendor_name=chip_maker(kb, drv),
                        slot="ASPD1",
                        evidence=[ev("ulog.device_id", f"{d.name} device_id=0x{devid:06x}, driver {drv}", t0)],
                    )
                )
        elif d.name == "gimbal_device_information":
            vendor = _chars(fd, "vendor_name", 0)
            model = _chars(fd, "model_name", 0)
            from ..identify import mavlink_device

            inv.add(
                mavlink_device(
                    kb,
                    "gimbal",
                    vendor,
                    model,
                    ev("ulog.gimbal_device_information", f"vendor_name='{vendor}' model_name='{model}'", t0),
                    fw=str(int(fd["firmware_version"][0])) if "firmware_version" in fd else None,
                    uid=str(int(fd["uid"][0])) if "uid" in fd else None,
                    slot="MNT1",
                )
            )

    # ------------------------------------------------- params and text --
    params = dict(log.initial_parameters)
    inv.params.update(params)
    for comp in px4_params(kb, params, src):
        inv.add(comp)
    for msg in log.logged_messages:
        for comp in text_line(kb, msg.message, src, "ulog.message", (msg.timestamp - log.start_timestamp) / 1e6):
            inv.add(comp)
    if log.dropouts:
        inv.warnings.append(f"{src}: {len(log.dropouts)} logging dropouts.")
    return inv
