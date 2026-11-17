"""Real flight logs from public sources, downloaded on demand and pinned by SHA-256.

    pytest -m network

PX4 logs come from PX4 Flight Review's public log store (cdn.logs.px4.io).
The ArduPilot DataFlash log and the telemetry log come from pymavlink's test
data. Files are cached in ~/.cache/flightbom-test-logs.
"""

import hashlib
import os
import urllib.request

import pytest

from flightbom.engine import assess
from flightbom.sources import load

CACHE = os.path.expanduser("~/.cache/flightbom-test-logs")
PYMAVLINK = "https://raw.githubusercontent.com/ArduPilot/pymavlink/1aa625b34ee7038b8a34671931ab9c55455197c0"

# log, sha256, expected flight-controller maker, expected FC name, worst DoD result
PX4_LOGS = [
    (
        "cfc02b86-8d12-4e92-83ff-2d9b7d5fe0b0",
        "83667fcbe826e29d21967276dffb03694d6c388c3ae5384af0042cf7cd557ade",
        "siyi",
        "SIYI N7",
        "Blocked",
    ),
    (
        "87d138b3-dd04-4428-b37c-84fa5cd67442",
        "89014ba13d69055b015f1916d86babda557cea13272ad90c973563c60c70f15f",
        "holybro",
        "Holybro Pixhawk 6X (sensor set rev 8)",
        "Blocked",
    ),
    (
        "cff2c08e-504d-44f1-a664-f8fe527b3e58",
        "11315dd9caa3d3e07c71845888b8c83050563763a693c2090416f35fc77497c8",
        "cuav",
        "CUAV X7 / X7 Pro",
        "Blocked",
    ),
    (
        "f2516a64-94a1-4d0b-a6d0-3f772c82ccc9",
        "f699ecf4f882adbc013319e0ff96682b4cc0ce80597112ce9f39fea7f3a83cdd",
        "ark",
        "ARKV6X",
        "No issues in the evidence",
    ),
    (
        "90e94995-683b-45c0-8273-3f5901aa52ad",
        "c6b07e414c34301289d93317b0e25e2b8d87a8386c200ea381141fc0c35865ae",
        "modalai",
        "ModalAI VOXL 2",
        None,
    ),
    (
        "4edbe2fa-98ba-46a7-b13c-d3881f09e576",
        "ff74726e186e68f388ecc2fa156d99f5706eb6f87c53eba0274eeff715884816",
        "cubepilot",
        "Cube Orange+",
        "Needs review",
    ),
]


def fetch(url: str, sha256: str, name: str) -> str:
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        with urllib.request.urlopen(url, timeout=120) as r, open(path + ".part", "wb") as fh:
            fh.write(r.read())
        os.replace(path + ".part", path)
    digest = hashlib.sha256(open(path, "rb").read()).hexdigest()
    assert digest == sha256, f"{name} changed upstream"
    return path


@pytest.mark.network
@pytest.mark.parametrize("log_id,sha,vendor,name,dod", PX4_LOGS)
def test_flight_review_logs(kb, log_id, sha, vendor, name, dod):
    path = fetch(f"https://cdn.logs.px4.io/{log_id}.ulg", sha, f"{log_id}.ulg")
    inv = load(path, kb)
    fc = next(c for c in inv.components if c.slot == "FC")
    assert (fc.vendor_id, fc.name) == (vendor, name)
    if dod:
        assert assess(inv, kb, profiles=["dod"]).verdicts()["dod"]["label"] == dod


@pytest.mark.network
def test_siyi_log_reports_its_can_escs(kb):
    path = fetch("https://cdn.logs.px4.io/cfc02b86-8d12-4e92-83ff-2d9b7d5fe0b0.ulg", PX4_LOGS[0][1], PX4_LOGS[0][0] + ".ulg")
    inv = load(path, kb)
    esc = next(c for c in inv.components if c.category == "esc" and c.vendor_id == "siyi")
    assert esc.units == 3 and esc.fw_version == "2.7.0"


@pytest.mark.network
def test_pymavlink_dataflash_log(kb):
    path = fetch(f"{PYMAVLINK}/tests/test.BIN", "a51f040b2ad7f55185c1da5705f226f51469b86562c4ff76d05c99e0e52c2bf4", "test.BIN")
    inv = load(path, kb)
    by_slot = {c.slot: c for c in inv.components}
    assert by_slot["FW"].name.startswith("ArduPlane 3.8.2")
    assert by_slot["GPS1"].name == "u-blox 7 receiver"
    assert by_slot["FC"].uids == ["003600293036510331323731"]


@pytest.mark.network
def test_pymavlink_tlog(kb):
    path = fetch(
        f"{PYMAVLINK}/generator/swift/Tests/MAVLinkTests/Testdata/flight.tlog",
        "16c79fedb900a61e9f67bca6133dd49a40a66f6b431e75138c8d9023c9a31523",
        "flight.tlog",
    )
    inv = load(path, kb)
    assert inv.autopilot == "ArduPilot"
    assert any(c.category == "data_link" for c in inv.components)  # SiK radio on sysid 51 / compid 68
