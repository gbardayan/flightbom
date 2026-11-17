from flightbom.identify import (
    ardupilot_board_from_id,
    cta2063,
    decode_px4_subtype,
    dronecan_vendor,
    px4_board,
    px4_device_id,
    text_line,
    ublox_generation,
    version_from_int,
)
from flightbom.model import Evidence

EV = Evidence("test", "unit", "x")


def test_px4_subtype_split_versioning(kb):
    # FMUv6X prints the FMU-module ID only; 8 is a Holybro sensor set in board_config.h
    key, entry = decode_px4_subtype(kb, "PX4_FMU_V6X", "V6X008")
    assert key == "fmum:8"
    assert "HB" in entry["comment"]
    comp = px4_board(kb, "PX4_FMU_V6X", "V6X008", EV)
    assert comp.vendor_id == "holybro"
    assert comp.slot == "FC"


def test_px4_subtype_cuav_and_ambiguous(kb):
    assert px4_board(kb, "PX4_FMU_V6X", "V6X001", EV).vendor_id == "cuav"
    shared = px4_board(kb, "PX4_FMU_V6X", "V6X000", EV)
    assert shared.vendor_id is None
    assert any("Confirm the maker" in n for n in shared.notes)


def test_px4_subtype_resistor_versioning_old_and_new_formats(kb):
    # FMUv5 "V550" (1+2 digit) and "V5005000" (3+3 digit) both mean CUAV V5+
    assert px4_board(kb, "PX4_FMU_V5", "V550", EV).vendor_id == "cuav"
    assert px4_board(kb, "PX4_FMU_V5", "V5005000", EV).vendor_id == "cuav"


def test_px4_board_from_folder_and_legacy(kb):
    assert px4_board(kb, "CUAV_X7PRO", None, EV).vendor_id == "cuav"
    assert px4_board(kb, "MODALAI_VOXL2", None, EV).name == "ModalAI VOXL 2"
    assert px4_board(kb, "PX4FMU_V4PRO", None, EV).vendor_id == "drotek"
    sim = px4_board(kb, "PX4_SITL", None, EV)
    assert any("Simulation" in n for n in sim.notes)


def test_unknown_board_is_marked_as_guess(kb):
    comp = px4_board(kb, "SOMEVENDOR_XYZ_V1", None, EV)
    assert comp.confidence == "inferred"
    assert any("not in upstream PX4" in n for n in comp.notes)


def test_device_id_decoding(kb):
    # 0x340022: SPI (2), bus 4, address 0x00, devtype 0x34 = ICM45686 in drv_sensor.h
    d = px4_device_id(kb, 0x340022)
    assert d["bus_type"] == "SPI"
    assert d["devtype"] == 0x34
    assert "IMU:ICM45686" in d["drivers"]
    assert px4_device_id(kb, 0x857C03)["bus_type"] == "DroneCAN"


def test_ublox_generations():
    assert ublox_generation("00190000", "EXT CORE 1.00 (61b2dd)") == "u-blox F9"
    assert ublox_generation("00190000", "EXT CORE 4.04 (7f89f7)") == "u-blox M9"
    assert ublox_generation("000A0000") == "u-blox M10"
    assert ublox_generation("00040007") == "u-blox 7"


def test_version_decoding():
    assert version_from_int(17891583) == "v1.17.0"  # 0x011100FF, release
    assert version_from_int(17891392) == "v1.17.0 alpha"  # type 64
    assert version_from_int(17956864) == "v1.18.0 dev"


def test_ardupilot_board_ids(kb):
    assert ardupilot_board_from_id(kb, 140) == "CubeOrange"
    assert ardupilot_board_from_id(kb, 53) == "Pixhawk6X"
    assert "shared board ID" in ardupilot_board_from_id(kb, 9)


def test_status_lines(kb):
    [g] = text_line(kb, "Mount: Siyi ZT30", "t", "MSG")
    assert (g.category, g.vendor_id, g.model) == ("gimbal", "siyi", "ZT30")
    [u] = text_line(kb, "u-blox ZED-F9P 1 HW: 00190000 SW: EXT CORE 1.00 (e2b374)", "t", "MSG")
    assert u.vendor_id == "ublox" and u.slot == "GPS1" and "ZED-F9P" in u.name
    [fc] = text_line(kb, "CubeOrange 003A002E 31315113 35353931", "t", "MSG")
    assert fc.vendor_id == "cubepilot" and fc.uids == ["003A002E3131511335353931"]
    [m] = text_line(kb, "Mount: Gremsy T7 fw:7.8.1.0", "t", "MSG")
    assert m.vendor_id == "gremsy" and m.fw_version == "7.8.1.0"
    assert text_line(kb, "EKF3 IMU0 is using GPS", "t", "MSG") == []


def test_dronecan_names(kb):
    assert dronecan_vendor(kb, "org.ardupilot.ARK_GPS") == ("ark", None)
    assert dronecan_vendor(kb, "org.ardupilot.MatekL431-GPS")[0] == "matek"
    assert dronecan_vendor(kb, "com.cubepilot.here4fc") == ("cubepilot", None)
    assert dronecan_vendor(kb, "SIYI ESC")[0] == "siyi"


def test_cta2063_serial():
    parts = cta2063("1596FZ0000012345")
    assert parts["mfr_code"] == "1596"
    assert cta2063("short") is None
