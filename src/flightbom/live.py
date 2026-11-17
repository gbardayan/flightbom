"""Query a live vehicle (or SITL) over MAVLink for its parts list.

    flightbom live udpin:0.0.0.0:14550
    flightbom live /dev/ttyACM0 --baud 115200
    flightbom live tcp:127.0.0.1:5760

Asks the autopilot for AUTOPILOT_VERSION, every camera and gimbal for their
information messages, DroneCAN nodes for node info, and downloads the
parameter list, then runs the same identification as for a tlog. Nothing is
written to the vehicle except standard request commands.
"""

from __future__ import annotations

import time
from typing import Optional

from .kb import KB
from .model import Inventory
from .sources.mavlink import MavlinkCollector

MSG_IDS = {
    "AUTOPILOT_VERSION": 148,
    "CAMERA_INFORMATION": 259,
    "GIMBAL_DEVICE_INFORMATION": 283,
    "COMPONENT_INFORMATION_BASIC": 396,
}
MAV_CMD_REQUEST_MESSAGE = 512
MAV_CMD_UAVCAN_GET_NODE_INFO = 5200


def query(connection: str, kb: KB, timeout: float = 30.0, baud: int = 115200, inv: Optional[Inventory] = None) -> Inventory:
    from pymavlink import mavutil

    conn = mavutil.mavlink_connection(connection, baud=baud, source_system=245, source_component=190, dialect="ardupilotmega")
    hb = conn.wait_heartbeat(timeout=min(timeout, 15))
    if hb is None:
        raise TimeoutError(f"no heartbeat on {connection}")
    col = MavlinkCollector(kb, f"live:{connection}", inv)
    col.handle(hb)
    target_sys, target_comp = conn.target_system, conn.target_component

    def request(msg_id: int, comp: int = 0) -> None:
        conn.mav.command_long_send(target_sys, comp, MAV_CMD_REQUEST_MESSAGE, 0, msg_id, 0, 0, 0, 0, 0, 0)

    request(MSG_IDS["AUTOPILOT_VERSION"], target_comp)
    for name in ("CAMERA_INFORMATION", "GIMBAL_DEVICE_INFORMATION", "COMPONENT_INFORMATION_BASIC"):
        request(MSG_IDS[name], 0)  # broadcast to every component
    conn.mav.command_long_send(target_sys, target_comp, MAV_CMD_UAVCAN_GET_NODE_INFO, 0, 0, 0, 0, 0, 0, 0, 0)
    conn.mav.param_request_list_send(target_sys, target_comp)

    start = time.time()
    deadline = start + timeout
    expected_params = None
    while time.time() < deadline:
        m = conn.recv_match(blocking=True, timeout=0.5)
        if m is not None:
            if m.get_type() == "PARAM_VALUE":
                expected_params = int(m.param_count)
            col.handle(m)
        params_done = expected_params is not None and len(col.params) >= expected_params
        if params_done and time.time() - start > 3:
            break  # parameters downloaded and identity replies have had time to arrive
    conn.close()
    inv = col.finish()
    inv.sources.append({"file": f"live:{connection}", "type": "mavlink-live"})
    return inv
