"""MAVLink: telemetry logs (.tlog) written by QGroundControl and Mission Planner, and live vehicles.

A tlog is a stream of MAVLink packets, each preceded by an 8-byte timestamp.
The same handler serves `flightbom live`, which connects to a vehicle (serial,
UDP or TCP, including SITL) and asks for the identity messages directly.

Identity messages used:
  AUTOPILOT_VERSION             firmware version, board version (ArduPilot: APJ ID << 16),
                                USB vendor/product IDs, hardware UID
  STATUSTEXT                    boot banners and driver announcements
  PARAM_VALUE                   parameters (driver selections)
  CAMERA_INFORMATION            vendor_name / model_name / firmware_version
  GIMBAL_DEVICE_INFORMATION     vendor_name / model_name / firmware / hardware / uid
  COMPONENT_INFORMATION_BASIC   vendor_name / model_name / versions / serial_number
  UAVCAN_NODE_INFO              DroneCAN node name, versions, hardware unique ID
  OPEN_DRONE_ID_BASIC_ID        Remote ID serial number (ANSI/CTA-2063-A)
  HEARTBEAT, RADIO_STATUS       which components are on the link
"""

from __future__ import annotations

import os
from typing import Any, Dict, Optional

from ..identify import (
    ardupilot_board,
    ardupilot_board_from_id,
    ardupilot_params,
    cta2063,
    dronecan_node,
    mavlink_device,
    px4_params,
    text_line,
    version_from_int,
)
from ..kb import KB
from ..model import Component, Evidence, Inventory

AUTOPILOTS = {3: "ArduPilot", 12: "PX4"}
MAV_TYPES = {
    26: ("gimbal", "MAVLink gimbal"),
    30: ("camera", "MAVLink camera"),
    34: ("remote_id", "Open Drone ID module"),
    27: ("adsb", "ADS-B device"),
    18: ("companion_computer", "Onboard controller"),
}
COMPONENT_IDS = {68: "telemetry radio", 100: "camera", 154: "gimbal", 191: "onboard computer", 236: "Remote ID"}


def _text(v: Any) -> str:
    if isinstance(v, (bytes, bytearray)):
        return bytes(v).split(b"\x00")[0].decode(errors="replace").strip()
    if isinstance(v, (list, tuple)):
        return bytes(int(x) & 0xFF for x in v).split(b"\x00")[0].decode(errors="replace").strip()
    return str(v or "").strip("\x00").strip()


class MavlinkCollector:
    """Feed MAVLink messages in; read an Inventory out."""

    def __init__(self, kb: KB, source: str, inv: Optional[Inventory] = None):
        self.kb, self.src = kb, source
        self.inv = inv or Inventory()
        self.params: Dict[str, float] = {}
        self.autopilot_sys: Optional[int] = None

    def ev(self, kind: str, detail: str, msg: Any = None) -> Evidence:
        t = getattr(msg, "_timestamp", None) if msg is not None else None
        return Evidence(self.src, f"mavlink.{kind}", detail, time_s=None if t is None else round(t, 3))

    def handle(self, msg: Any) -> None:
        mtype = msg.get_type()
        sysid, compid = msg.get_srcSystem(), msg.get_srcComponent()
        h = getattr(self, f"on_{mtype}", None)
        if h:
            h(msg, sysid, compid)

    # ---------------------------------------------------------- handlers --
    def on_HEARTBEAT(self, m, sysid, compid):
        if m.autopilot in AUTOPILOTS and compid == 1:
            self.inv.autopilot = self.inv.autopilot or AUTOPILOTS[m.autopilot]
            self.autopilot_sys = self.autopilot_sys or sysid
        if m.type in MAV_TYPES and m.autopilot == 8:  # MAV_AUTOPILOT_INVALID: a peripheral
            cat, label = MAV_TYPES[m.type]
            slot = {"gimbal": "MNT1", "remote_id": "RID"}.get(cat, f"MAV:{sysid}/{compid}")
            self.inv.add(
                Component(
                    category=cat,
                    name=label,
                    confidence="reported",
                    slot=slot,
                    evidence=[self.ev("HEARTBEAT", f"type={m.type} from {sysid}/{compid}", m)],
                    notes=["Heard on MAVLink; identity message not seen yet."],
                )
            )

    def on_AUTOPILOT_VERSION(self, m, sysid, compid):
        ver = version_from_int(int(m.flight_sw_version)) if m.flight_sw_version else None
        detail = (
            f"flight_sw_version={ver} board_version=0x{int(m.board_version):08x} "
            f"vendor_id=0x{int(m.vendor_id):04x} product_id=0x{int(m.product_id):04x}"
        )
        ap = self.inv.autopilot
        fw = Component(
            category="operating_software",
            name=f"{ap or 'Autopilot'} {ver or ''}".strip(),
            confidence="reported",
            vendor_id={"PX4": "px4", "ArduPilot": "ardupilot"}.get(ap or ""),
            slot="FW",
            fw_version=ver,
            evidence=[self.ev("AUTOPILOT_VERSION", detail, m)],
        )
        if m.flight_custom_version and any(m.flight_custom_version):
            fw.fw_version = f"{ver} ({bytes(m.flight_custom_version).hex()[:8]})"
        self.inv.add(fw)
        uid = int(getattr(m, "uid", 0) or 0)
        if ap == "ArduPilot" and m.board_version:
            apj = int(m.board_version) >> 16
            board = ardupilot_board_from_id(self.kb, apj)
            if board:
                comp = ardupilot_board(self.kb, board, self.ev("AUTOPILOT_VERSION", f"board_version APJ id {apj}", m))
                if uid:
                    comp.uids.append(f"{uid:016X}")
                self.inv.add(comp)
        if m.vendor_id or m.product_id:
            fc = next((c for c in self.inv.components if c.slot == "FC"), None)
            note = f"USB vendor/product ID {int(m.vendor_id):04x}:{int(m.product_id):04x}."
            if fc and note not in fc.notes:
                fc.notes.append(note)

    def on_STATUSTEXT(self, m, sysid, compid):
        for comp in text_line(self.kb, _text(m.text), self.src, "mavlink.STATUSTEXT"):
            self.inv.add(comp)

    def on_PARAM_VALUE(self, m, sysid, compid):
        if compid in (1, 0) or sysid == self.autopilot_sys:
            self.params[_text(m.param_id)] = float(m.param_value)

    def on_CAMERA_INFORMATION(self, m, sysid, compid):
        vendor, model = _text(m.vendor_name), _text(m.model_name)
        fw = int(m.firmware_version)
        fwv = f"{fw & 0xFF}.{(fw >> 8) & 0xFF}.{(fw >> 16) & 0xFF}.{(fw >> 24) & 0xFF}" if fw else None
        self.inv.add(
            mavlink_device(
                self.kb,
                "camera",
                vendor,
                model,
                self.ev("CAMERA_INFORMATION", f"vendor_name='{vendor}' model_name='{model}' from {sysid}/{compid}", m),
                fw=fwv,
                slot=f"MAV:{sysid}/{compid}",
            )
        )

    def on_GIMBAL_DEVICE_INFORMATION(self, m, sysid, compid):
        vendor, model = _text(m.vendor_name), _text(m.model_name)
        fw = int(m.firmware_version)
        fwv = f"{fw & 0xFF}.{(fw >> 8) & 0xFF}.{(fw >> 16) & 0xFF}.{(fw >> 24) & 0xFF}" if fw else None
        self.inv.add(
            mavlink_device(
                self.kb,
                "gimbal",
                vendor,
                model,
                self.ev(
                    "GIMBAL_DEVICE_INFORMATION",
                    f"vendor_name='{vendor}' model_name='{model}' custom_name='{_text(m.custom_name)}'",
                    m,
                ),
                fw=fwv,
                uid=str(int(m.uid)) if getattr(m, "uid", 0) else None,
                slot="MNT1",
            )
        )

    def on_COMPONENT_INFORMATION_BASIC(self, m, sysid, compid):
        vendor, model = _text(m.vendor_name), _text(m.model_name)
        cat = {100: "camera", 154: "gimbal", 236: "remote_id", 191: "companion_computer", 68: "data_link"}.get(compid, "other")
        self.inv.add(
            mavlink_device(
                self.kb,
                cat,
                vendor,
                model,
                self.ev("COMPONENT_INFORMATION_BASIC", f"vendor_name='{vendor}' model_name='{model}' from {sysid}/{compid}", m),
                fw=_text(m.software_version) or None,
                hw=_text(m.hardware_version) or None,
                uid=_text(m.serial_number) or None,
                slot=f"MAV:{sysid}/{compid}",
            )
        )

    def on_UAVCAN_NODE_INFO(self, m, sysid, compid):
        name = _text(m.name)
        if not name:
            return
        hwuid = bytes(m.hw_unique_id).hex().upper() if getattr(m, "hw_unique_id", None) else None
        self.inv.add(
            dronecan_node(
                self.kb,
                name,
                self.ev(
                    "UAVCAN_NODE_INFO",
                    f"name='{name}' hw {m.hw_version_major}.{m.hw_version_minor} sw {m.sw_version_major}.{m.sw_version_minor}",
                    m,
                ),
                hw=f"{m.hw_version_major}.{m.hw_version_minor}",
                sw=f"{m.sw_version_major}.{m.sw_version_minor} ({int(m.sw_vcs_commit):08x})",
                uid=hwuid if hwuid and hwuid.strip("0") else None,
            )
        )

    def on_OPEN_DRONE_ID_BASIC_ID(self, m, sysid, compid):
        uas_id = _text(m.uas_id)
        comp = Component(
            category="remote_id",
            name="Remote ID broadcast module",
            confidence="reported",
            slot="RID",
            evidence=[self.ev("OPEN_DRONE_ID_BASIC_ID", f"id_type={m.id_type}", m)],
        )
        if m.id_type == 1:  # MAV_ODID_ID_TYPE_SERIAL_NUMBER
            parts = cta2063(uas_id)
            if parts:
                comp.uids.append(uas_id)
                comp.notes.append(f"ANSI/CTA-2063-A serial number with manufacturer code {parts['mfr_code']}.")
        self.inv.add(comp)

    def on_RADIO_STATUS(self, m, sysid, compid):
        if compid == 68 or sysid == 51:
            self.inv.add(
                Component(
                    category="data_link",
                    name="Telemetry radio (RADIO_STATUS)",
                    confidence="reported",
                    slot="RADIO",
                    evidence=[self.ev("RADIO_STATUS", f"from {sysid}/{compid}", m)],
                    notes=["SiK-style radios report link quality but not their maker."],
                )
            )

    on_RADIO = on_RADIO_STATUS

    # ------------------------------------------------------------ finish --
    def finish(self) -> Inventory:
        self.inv.params.update(self.params)
        if self.inv.autopilot == "ArduPilot":
            comps = ardupilot_params(self.kb, self.params, self.src)
        elif self.inv.autopilot == "PX4":
            comps = px4_params(self.kb, self.params, self.src)
        else:
            comps = []
        for c in comps:
            self.inv.add(c)
        return self.inv


def read(path: str, kb: KB, inv: Optional[Inventory] = None) -> Inventory:
    from pymavlink import mavutil

    conn = mavutil.mavlink_connection(path, dialect="ardupilotmega", robust_parsing=True)
    col = MavlinkCollector(kb, os.path.basename(path), inv)
    while True:
        m = conn.recv_match()
        if m is None:
            break
        if m.get_type() == "BAD_DATA":
            continue
        col.handle(m)
    return col.finish()
