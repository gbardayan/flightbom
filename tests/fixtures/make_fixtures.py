#!/usr/bin/env python3
"""Generate the synthetic test fixtures in this folder.

These files are made up. They use the exact binary formats and message texts
ArduPilot and MAVLink use (formats copied from ArduPilot's LogStructure.h and
the MAVLink common/ardupilotmega dialects, status strings copied from the
driver sources cited below) so the readers are tested against what real
firmware writes. Serial numbers and hashes in them are invented.

    python tests/fixtures/make_fixtures.py

Writes:
  ardupilot_siyi.bin    ArduCopter on a Cube Orange with a SIYI ZT30 gimbal, a Unicore GPS
                        selected, a Benewake rangefinder and a DJI FPV air unit port
  ardupilot_clean.bin   ArduCopter on an ARKV6X with a u-blox F9P, a LightWare rangefinder,
                        a MAVLink gimbal and ARK CAN GPS
  ardupilot_swapped.bin the clean aircraft after a field swap: different GPS node and gimbal
  copter_siyi.tlog      MAVLink telemetry log: AUTOPILOT_VERSION, CAMERA_INFORMATION,
                        GIMBAL_DEVICE_INFORMATION, UAVCAN_NODE_INFO, Remote ID
  bom_example.csv       purchasing BOM for motors, ESCs, batteries, radio and modem
"""

from __future__ import annotations

import csv
import os
import struct

HERE = os.path.dirname(os.path.abspath(__file__))

# ------------------------------------------------------------ DataFlash ---
# Type codes and formats as in ArduPilot libraries/AP_Logger/LogStructure.h
FORMATS = {
    "PARM": (64, "QNff", "TimeUS,Name,Value,Default"),
    "MSG": (91, "QBHZ", "TimeUS,ID,Seq,Message"),
    "VER": (176, "QBHBBBBIZHBBII", "TimeUS,BT,BST,Maj,Min,Pat,FWT,GH,FWS,APJ,BU,FV,IMI,ICI"),
    "CAND": (205, "QBBQQZBBI", "TimeUS,Driver,NodeId,UID1,UID2,Name,Major,Minor,Version"),
}
STRUCT = {
    "Q": "Q",
    "q": "q",
    "B": "B",
    "b": "b",
    "H": "H",
    "h": "h",
    "I": "I",
    "i": "i",
    "f": "f",
    "d": "d",
    "n": "4s",
    "N": "16s",
    "Z": "64s",
}


def _pack(fmt: str, values) -> bytes:
    out = []
    for f, v in zip(fmt, values):
        if f in "nNZ":
            v = v.encode() if isinstance(v, str) else v
        out.append(v)
    return struct.pack("<" + "".join(STRUCT[f] for f in fmt), *out)


class DataFlash:
    def __init__(self):
        self.buf = bytearray()
        self.t = 1_000_000
        self.seq = 0
        # FMT describes itself first (type 128)
        self._fmt(128, 89, "FMT", "BBnNZ", "Type,Length,Name,Format,Columns")
        for name, (tid, fmt, cols) in FORMATS.items():
            length = 3 + struct.calcsize("<" + "".join(STRUCT[f] for f in fmt))
            self._fmt(tid, length, name, fmt, cols)

    def _fmt(self, tid, length, name, fmt, cols):
        self.buf += b"\xa3\x95\x80" + _pack("BBnNZ", [tid, length, name, fmt, cols])

    def write(self, name, *values):
        tid, fmt, _ = FORMATS[name]
        self.t += 20_000
        self.buf += b"\xa3\x95" + bytes([tid]) + _pack(fmt, [self.t, *values])

    def msg(self, text):
        self.seq += 1
        self.write("MSG", 0, self.seq, text)

    def parm(self, name, value, default=0.0):
        self.write("PARM", name, float(value), float(default))

    def save(self, path):
        with open(path, "wb") as fh:
            fh.write(self.buf)


def ardupilot_siyi(path):
    log = DataFlash()
    # VER: BT 3 = HAL_BOARD_CHIBIOS, APJ 140 = CUBEORANGE (Tools/AP_Bootloader/board_types.txt)
    log.write("VER", 3, 0, 4, 6, 2, 255, 0xA1B2C3D4, "ArduCopter V4.6.2 (a1b2c3d4)", 140, 2, 8, 0, 0)
    log.msg("ArduCopter V4.6.2 (a1b2c3d4)")  # banner, AP_Vehicle
    log.msg("ChibiOS: 5a2b3c4d")
    log.msg("CubeOrange 003A002E 31315113 35353931")  # board name + MCU UID
    log.msg("Mount: Siyi ZT30")  # AP_Mount_Siyi.cpp, HARDWARE_ID reply
    log.msg("Mount: Siyi gimbal fw v0.3.4")
    for name, value in [
        ("MNT1_TYPE", 8),
        ("SERIAL2_PROTOCOL", 8),
        ("GPS1_TYPE", 24),
        ("RNGFND1_TYPE", 20),
        ("SERIAL6_PROTOCOL", 33),
        ("CAN_D1_PROTOCOL", 1),
        ("FRAME_CLASS", 1),
        ("CAM1_TYPE", 4),
    ]:
        log.parm(name, value)
    log.write("CAND", 0, 125, 0x0123456789ABCDEF, 0x1111222233334444, "org.ardupilot.MatekL431-Periph", 1, 0, 0x2E4C1A9F)
    log.save(path)


def ardupilot_clean(path, swapped=False):
    log = DataFlash()
    log.write("VER", 3, 0, 4, 6, 2, 255, 0xA1B2C3D4, "ArduCopter V4.6.2 (a1b2c3d4)", 57, 2, 8, 0, 0)
    log.msg("ArduCopter V4.6.2 (a1b2c3d4)")
    log.msg("ChibiOS: 5a2b3c4d")
    log.msg("ARKV6X 001A0029 32315117 37373430")
    if swapped:
        log.msg("Mount: Viewpro Q30TIR fw:1.0.2.0")
    else:
        log.msg("Mount: Gremsy T7 fw:7.8.1.0")  # AP_Mount_MAVLink.cpp: "Mount: %s %s fw:%u.%u.%u.%u"
    log.msg("u-blox ZED-F9P 1 HW: 00190000 SW: EXT CORE 1.00 (e2b374)")
    for name, value in [("MNT1_TYPE", 6), ("GPS1_TYPE", 9), ("RNGFND1_TYPE", 8), ("CAN_D1_PROTOCOL", 1), ("FRAME_CLASS", 1)]:
        log.parm(name, value)
    if swapped:
        log.write("CAND", 0, 124, 0x0FEDCBA987654321, 0x5555666677778888, "org.ardupilot.MatekL431-GPS", 1, 0, 0x1C2D3E4F)
    else:
        log.write("CAND", 0, 124, 0x0A0B0C0D0E0F1011, 0x1213141516171819, "org.ardupilot.ARK_GPS", 1, 0, 0x7A6B5C4D)
    log.save(path)


# ------------------------------------------------------------------ tlog ---


def copter_tlog(path):
    from pymavlink.dialects.v20 import ardupilotmega as mav

    class Sink:
        def __init__(self):
            self.data = bytearray()
            self.t = 1_700_000_000_000_000

        def write(self, buf):
            self.t += 50_000
            self.data += struct.pack(">Q", self.t) + buf

    sink = Sink()
    ap = mav.MAVLink(sink, srcSystem=1, srcComponent=1)
    cam = mav.MAVLink(sink, srcSystem=1, srcComponent=100)
    gim = mav.MAVLink(sink, srcSystem=1, srcComponent=154)
    rid = mav.MAVLink(sink, srcSystem=1, srcComponent=236)
    ap.heartbeat_send(mav.MAV_TYPE_QUADROTOR, mav.MAV_AUTOPILOT_ARDUPILOTMEGA, 81, 0, 3)
    flight_sw = (4 << 24) | (6 << 16) | (2 << 8) | 255
    ap.autopilot_version_send(
        capabilities=0,
        flight_sw_version=flight_sw,
        middleware_sw_version=0,
        os_sw_version=0,
        board_version=140 << 16,
        flight_custom_version=bytes.fromhex("a1b2c3d400000000"),
        middleware_custom_version=bytes(8),
        os_custom_version=bytes(8),
        vendor_id=0x2DAE,
        product_id=0x1016,
        uid=0x0123456789ABCDEF,
        uid2=bytes(18),
    )
    ap.statustext_send(6, b"ArduCopter V4.6.2 (a1b2c3d4)")
    ap.statustext_send(6, b"CubeOrange 003A002E 31315113 35353931")
    ap.statustext_send(6, b"Mount: Siyi ZT30")
    for i, (name, value) in enumerate([("MNT1_TYPE", 8), ("GPS1_TYPE", 2), ("SERIAL2_PROTOCOL", 8)]):
        ap.param_value_send(name.encode(), float(value), mav.MAV_PARAM_TYPE_INT8, 3, i)
    cam.heartbeat_send(mav.MAV_TYPE_CAMERA, mav.MAV_AUTOPILOT_INVALID, 0, 0, 4)
    cam.camera_information_send(0, b"Siyi".ljust(32, b"\0"), b"ZT30".ljust(32, b"\0"), 0x00040300, 0, 0, 0, 0, 0, 0, 0, 0, b"")
    gim.heartbeat_send(mav.MAV_TYPE_GIMBAL, mav.MAV_AUTOPILOT_INVALID, 0, 0, 4)
    gim.gimbal_device_information_send(
        0,
        b"Siyi".ljust(32, b"\0"),
        b"ZT30".ljust(32, b"\0"),
        b"".ljust(32, b"\0"),
        0x00040300,
        0x00010000,
        0x5A5A5A5A12345678,
        0,
        0,
        0,
        0,
        0,
        0,
        0,
        0,
    )
    ap.uavcan_node_info_send(0, 120, b"org.ardupilot.HolybroG4_GPS".ljust(80, b"\0"), 1, 0, bytes(16), 1, 6, 0x1A2B3C4D)
    rid.heartbeat_send(mav.MAV_TYPE_ODID, mav.MAV_AUTOPILOT_INVALID, 0, 0, 4)
    rid.open_drone_id_basic_id_send(
        0,
        0,
        bytes(20),
        mav.MAV_ODID_ID_TYPE_SERIAL_NUMBER,
        mav.MAV_ODID_UA_TYPE_HELICOPTER_OR_MULTIROTOR,
        b"1596FZ0000012345".ljust(20, b"\0"),
    )
    with open(path, "wb") as fh:
        fh.write(sink.data)


# ------------------------------------------------------------------- BOM ---

BOM = [
    ["Item", "Description", "Manufacturer", "MPN", "Qty", "Country of Origin"],
    ["1", "Brushless motor 340KV", "T-MOTOR", "MN501-S KV340", "4", "China"],
    ["2", "ESC 40A, CAN", "Hobbywing", "XRotor X8 FOC", "4", "China"],
    ["3", "Battery pack 12S 22Ah (cells: EVE INR21700-50E)", "EVE Energy", "INR21700-50E", "1", "China"],
    ["4", "Mesh radio, 2.4 GHz", "Doodle Labs", "Helix Mesh Rider", "1", "Singapore"],
    ["5", "LTE modem", "Quectel", "EG25-G", "1", "China"],
    ["6", "Thermal camera core", "Teledyne FLIR", "Boson 640", "1", "United States"],
    ["7", "Propeller 18x6.1 CF", "Generic", "P18x6.1", "4", ""],
]


def bom(path):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerows(BOM)


if __name__ == "__main__":
    ardupilot_siyi(os.path.join(HERE, "ardupilot_siyi.bin"))
    ardupilot_clean(os.path.join(HERE, "ardupilot_clean.bin"))
    ardupilot_clean(os.path.join(HERE, "ardupilot_swapped.bin"), swapped=True)
    copter_tlog(os.path.join(HERE, "copter_siyi.tlog"))
    bom(os.path.join(HERE, "bom_example.csv"))
    print("fixtures written to", HERE)
