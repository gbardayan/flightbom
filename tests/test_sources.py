import pytest

from flightbom.sources import load, sniff


def test_sniff(fixture):
    assert sniff(fixture("px4/cubeorange_vtol.ulg")) == "ulog"
    assert sniff(fixture("ardupilot_siyi.bin")) == "dataflash"
    assert sniff(fixture("copter_siyi.tlog")) == "tlog"
    assert sniff(fixture("bom_example.csv")) == "csv"


def test_px4_ulog_real_log(kb, fixture):
    # Real PX4 v1.11 log from a Cube Orange (pyulog test data)
    inv = load(fixture("px4/cubeorange_vtol.ulg"), kb)
    assert inv.autopilot == "PX4"
    fc = next(c for c in inv.components if c.slot == "FC")
    assert fc.vendor_id == "cubepilot" and fc.name == "Cube Orange"
    assert fc.uids, "sys_uuid should be kept as the board's unique ID"
    fw = next(c for c in inv.components if c.slot == "FW")
    assert fw.name.startswith("PX4 v1.11.2")
    chips = {c.name for c in inv.components if c.category == "sensor_chip"}
    assert chips, "sensor drivers should be decoded from device IDs"
    assert inv.sources[0]["sha256"]


def test_px4_ulog_legacy_board(kb, fixture):
    inv = load(fixture("px4/drotek_pixhawk3pro.ulg"), kb)
    fc = next(c for c in inv.components if c.slot == "FC")
    assert fc.vendor_id == "drotek"


def test_dataflash(kb, fixture):
    inv = load(fixture("ardupilot_siyi.bin"), kb)
    assert inv.autopilot == "ArduPilot"
    by_slot = {c.slot: c for c in inv.components}
    assert by_slot["FC"].vendor_id == "cubepilot"
    assert by_slot["FC"].uids == ["003A002E3131511335353931"]
    assert by_slot["MNT1"].vendor_id == "siyi" and by_slot["MNT1"].confidence == "reported"
    assert by_slot["GPS1"].vendor_id == "unicore" and by_slot["GPS1"].confidence == "configured"
    assert by_slot["SERIAL6"].vendor_id == "dji"
    can = by_slot["CAN:org.ardupilot.MatekL431-Periph"]
    assert can.vendor_id == "matek" and can.uids
    assert inv.params["MNT1_TYPE"] == 8


def test_tlog(kb, fixture):
    inv = load(fixture("copter_siyi.tlog"), kb)
    assert inv.autopilot == "ArduPilot"
    cats = {c.category for c in inv.components}
    assert {"flight_controller", "camera", "gimbal", "gnss", "remote_id", "operating_software"} <= cats
    cam = next(c for c in inv.components if c.category == "camera")
    assert cam.vendor_id == "siyi" and cam.name == "Siyi ZT30"  # heartbeat and CAMERA_INFORMATION merged
    rid = next(c for c in inv.components if c.category == "remote_id")
    assert any("1596" in n for n in rid.notes)


def test_bom_csv(kb, fixture):
    inv = load(fixture("bom_example.csv"), kb)
    by_vendor = {c.vendor_id: c for c in inv.components}
    assert by_vendor["tmotor"].category == "motor" and by_vendor["tmotor"].units == 4
    assert by_vendor["tmotor"].country_of_origin == "CN"
    assert by_vendor["quectel"].category == "cellular_modem"
    assert by_vendor["doodlelabs"].country_of_origin == "SG"
    assert all(c.confidence == "declared" for c in inv.components)


def test_combined_evidence(kb, fixture):
    inv = load(fixture("ardupilot_clean.bin"), kb)
    load(fixture("bom_example.csv"), kb, inv)
    assert len(inv.sources) == 2
    assert {"flight_controller", "motor", "battery"} <= {c.category for c in inv.components}


def test_rejects_unknown_file(tmp_path, kb):
    p = tmp_path / "notes.bin"
    p.write_bytes(b"hello world")
    with pytest.raises(ValueError):
        load(str(p), kb)
