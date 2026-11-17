"""The data files are the product. These tests keep them honest."""

import re
from datetime import date

KNOWN_TESTS = {
    "covered_country",
    "software_origin",
    "listed",
    "listed_1260h",
    "covered_uas_company",
    "battery_feoc",
    "foreign_produced",
    "tariff_origin",
}


def test_every_vendor_has_a_source(kb):
    for v in kb.vendors.values():
        assert v.sources, f"{v.id} has no source"
        for s in v.sources:
            assert s["url"].startswith("https://"), f"{v.id}: {s['url']}"
            assert s["says"].strip(), f"{v.id}: source needs a 'says' summary"


def test_country_codes_are_iso(kb):
    for v in kb.vendors.values():
        for c in [v.domicile] + v.manufacturing:
            assert c is None or re.fullmatch(r"[A-Z]{2}", c), f"{v.id}: {c}"


def test_rules_are_complete(kb):
    for r in kb.rules:
        assert r.test in KNOWN_TESTS, r.id
        assert r.url.startswith("https://"), r.id
        assert r.citation and r.title and r.profiles, r.id
        if r.effective:
            date.fromisoformat(r.effective)


def test_list_entries_point_at_known_vendors(kb):
    for lid, entries in kb.list_entries.items():
        for e in entries:
            assert e.vendor_id is None or e.vendor_id in kb.vendors, f"{lid}: {e.vendor_id}"


def test_named_statutory_entities_present(kb):
    assert {e.vendor_id for e in kb.list_entries["ndaa889"]} >= {"huawei", "zte", "hytera", "hikvision", "dahua"}
    assert {e.vendor_id for e in kb.list_entries["battery154"]} == {"catl", "byd", "envision", "eve", "gotion", "hithium"}
    assert {e.vendor_id for e in kb.list_entries["fcc1709"]} == {"dji", "autel"}


def test_alias_matching(kb):
    assert kb.vendor_by_name("T-MOTOR") == "tmotor"
    assert kb.vendor_by_name("SZ DJI Technology Co., Ltd.") == "dji"
    assert kb.vendor_by_name("u-blox AG") == "ublox"
    assert kb.vendor_by_name("Hex/ProfiCNC") == "cubepilot"
    assert kb.vendor_by_name("Generic") is None
    assert kb.vendor_by_product("Benewake TFmini Plus lidar") == "benewake"


def test_generated_tables_record_upstream(kb):
    assert len(kb.px4["upstream"]["commit"]) == 40
    assert len(kb.ardupilot["upstream"]["commit"]) == 40
    assert "PX4_FMU_V6X" in kb.px4["boards"]
