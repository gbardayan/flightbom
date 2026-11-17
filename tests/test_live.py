"""`flightbom live` against a small simulated vehicle on UDP loopback.

The fake vehicle answers the same requests an ArduPilot autopilot answers:
MAV_CMD_REQUEST_MESSAGE for AUTOPILOT_VERSION and GIMBAL_DEVICE_INFORMATION,
and PARAM_REQUEST_LIST.
"""

import socket
import threading
import time

from flightbom.live import query


def _free_port():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


class FakeVehicle(threading.Thread):
    def __init__(self, port):
        super().__init__(daemon=True)
        from pymavlink import mavutil

        self.conn = mavutil.mavlink_connection(
            f"udpout:127.0.0.1:{port}", source_system=1, source_component=1, dialect="ardupilotmega"
        )
        from pymavlink.dialects.v20 import ardupilotmega as v2

        self.mav = v2.MAVLink(self.conn, srcSystem=1, srcComponent=1)  # MAVLink 2, as modern autopilots send
        self.stop = threading.Event()

    def run(self):
        from pymavlink.dialects.v20 import ardupilotmega as m

        params = [("MNT1_TYPE", 8.0), ("GPS1_TYPE", 1.0), ("RNGFND1_TYPE", 8.0)]
        last_hb = 0.0
        while not self.stop.is_set():
            if time.time() - last_hb > 0.2:
                self.mav.heartbeat_send(m.MAV_TYPE_QUADROTOR, m.MAV_AUTOPILOT_ARDUPILOTMEGA, 81, 0, 3)
                last_hb = time.time()
            msg = self.conn.recv_match(blocking=True, timeout=0.05)
            if msg is None:
                continue
            t = msg.get_type()
            if t == "COMMAND_LONG" and msg.command == 512:
                if int(msg.param1) == 148:
                    self.mav.autopilot_version_send(
                        0,
                        (4 << 24) | (6 << 16) | (2 << 8) | 255,
                        0,
                        0,
                        57 << 16,
                        bytes(8),
                        bytes(8),
                        bytes(8),
                        0x3643,
                        0x0039,
                        0xABCDEF,
                        bytes(18),
                    )
                elif int(msg.param1) == 283:
                    self.mav.gimbal_device_information_send(
                        0, b"Siyi".ljust(32, b"\0"), b"A8".ljust(32, b"\0"), bytes(32), 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
                    )
            elif t == "PARAM_REQUEST_LIST":
                for i, (name, value) in enumerate(params):
                    self.mav.param_value_send(name.encode(), value, m.MAV_PARAM_TYPE_INT8, len(params), i)


def test_live_query(kb):
    port = _free_port()
    vehicle = FakeVehicle(port)
    vehicle.start()
    try:
        inv = query(f"udpin:127.0.0.1:{port}", kb, timeout=8)
    finally:
        vehicle.stop.set()
    by_slot = {c.slot: c for c in inv.components}
    assert inv.autopilot == "ArduPilot"
    assert by_slot["FC"].name == "ARKV6X" and by_slot["FC"].vendor_id == "ark"  # APJ 57 from board_version
    assert by_slot["MNT1"].vendor_id == "siyi"
    assert inv.params["RNGFND1_TYPE"] == 8.0
    assert any(c.vendor_id == "lightware" for c in inv.components)  # from RNGFND1_TYPE=8
