"""ArduPilot DataFlash (.bin) logs, read with pymavlink's DFReader.

What ArduPilot records about hardware:

* VER: board type, APJ board ID, firmware version and git hash (4.3+)
* MSG: boot banners ("ArduCopter V4.6.2 (abcdef12)", board name with MCU
  unique ID, "u-blox 1 HW: 00190000 SW: EXT CORE 1.00", "Mount: Siyi ZT30")
* PARM: every parameter, including driver selections (MNT1_TYPE, GPS1_TYPE,
  RNGFND1_TYPE, CAN_D1_PROTOCOL, SERIALn_PROTOCOL)
* CAND: DroneCAN GetNodeInfo replies: node name, hardware ID, versions
"""

from __future__ import annotations

import os
from typing import Optional

from ..identify import ardupilot_board, ardupilot_board_from_id, ardupilot_params, dronecan_node, text_line, version_from_int
from ..kb import KB
from ..model import Component, Evidence, Inventory

TYPES = ["VER", "MSG", "PARM", "CAND"]


def read(path: str, kb: KB, inv: Optional[Inventory] = None) -> Inventory:
    from pymavlink import DFReader

    inv = inv or Inventory()
    src = os.path.basename(path)
    inv.autopilot = "ArduPilot"
    log = DFReader.DFReader_binary(path, zero_time_base=True)
    params = {}
    t_first = None
    while True:
        m = log.recv_match(type=TYPES)
        if m is None:
            break
        t = getattr(m, "TimeUS", None)
        if t is not None and t_first is None:
            t_first = t
        time_s = (t - t_first) / 1e6 if (t is not None and t_first is not None) else None
        mtype = m.get_type()
        if mtype == "PARM":
            params[m.Name] = float(m.Value)
        elif mtype == "MSG":
            for comp in text_line(kb, m.Message, src, "dataflash.MSG", time_s):
                inv.add(comp)
        elif mtype == "VER":
            apj = int(getattr(m, "APJ", 0) or 0)
            board = ardupilot_board_from_id(kb, apj) if apj else None
            fws = getattr(m, "FWS", "") or ""
            detail = f"APJ={apj} BT={getattr(m, 'BT', '?')} FWS='{fws}'"
            if board:
                inv.add(ardupilot_board(kb, board, Evidence(src, "dataflash.VER", detail, time_s)))
            if fws:
                ver = f"v{m.Maj}.{m.Min}.{m.Pat}" if hasattr(m, "Maj") else fws
                gh = getattr(m, "GH", None)
                inv.add(
                    Component(
                        category="operating_software",
                        name=fws.split(" (")[0] or f"ArduPilot {ver}",
                        confidence="reported",
                        vendor_id="ardupilot",
                        slot="FW",
                        fw_version=f"{ver}" + (f" ({gh:08x})" if isinstance(gh, int) else ""),
                        evidence=[Evidence(src, "dataflash.VER", detail, time_s)],
                    )
                )
        elif mtype == "CAND":
            name = (m.Name or "").strip("\x00").strip()
            if not name:
                continue
            uid = f"{int(m.UID1):016X}{int(m.UID2):016X}"
            hw = f"{m.Major}.{m.Minor}"
            sw = f"{int(m.Version):08x}" if getattr(m, "Version", None) else None
            comp = dronecan_node(
                kb,
                name,
                Evidence(src, "dataflash.CAND", f"node {m.NodeId} '{name}' hw {hw} sw {sw}", time_s),
                hw=hw,
                sw=sw,
                uid=uid,
            )
            inv.add(comp)
    inv.params.update(params)
    for comp in ardupilot_params(kb, params, src):
        inv.add(comp)
    _frame_and_vehicle(inv, params)
    return inv


FRAME_CLASS = {
    1: "multirotor",
    2: "multirotor",
    3: "multirotor",
    4: "multirotor",
    5: "multirotor",
    6: "helicopter",
    7: "multirotor",
    10: "multirotor",
    13: "helicopter",
    14: "multirotor",
    15: "multirotor",
}


def _frame_and_vehicle(inv: Inventory, params: dict) -> None:
    if "FRAME_CLASS" in params:
        inv.vehicle_type = inv.vehicle_type or FRAME_CLASS.get(int(params["FRAME_CLASS"]), "multirotor")
    elif "Q_ENABLE" in params and int(params["Q_ENABLE"]):
        inv.vehicle_type = inv.vehicle_type or "VTOL"
    elif "TECS_CLMB_MAX" in params:
        inv.vehicle_type = inv.vehicle_type or "fixed wing"


__all__ = ["read", "version_from_int"]
