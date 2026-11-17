from flightbom.engine import assess
from flightbom.model import Component, Evidence, Inventory
from flightbom.sources import load


def inventory(*parts):
    inv = Inventory()
    for p in parts:
        inv.add(p)
    return inv


def part(category, vendor, name="part", confidence="reported", **kw):
    return Component(
        category=category, name=name, confidence=confidence, vendor_id=vendor, evidence=[Evidence("unit", "test", name)], **kw
    )


def rules_hit(a, severity=None):
    return {f.rule_id for f in a.findings if severity is None or f.severity == severity}


def test_chinese_gimbal_blocks_dod(kb):
    a = assess(inventory(part("gimbal", "siyi", "SIYI ZT30", slot="MNT1")), kb, as_of="2026-11-17")
    assert "NDAA848-A1B" in rules_hit(a, "blocked")
    assert a.verdicts()["dod"]["label"] == "Blocked"


def test_hong_kong_counts_as_prc_unless_told_otherwise(kb):
    inv = inventory(part("flight_controller", "holybro", "Pixhawk 6X", slot="FC"))
    assert "NDAA848-A1B" in rules_hit(assess(inv, kb), "blocked")
    separate = assess(inv, kb, hk_separate=True)
    assert "NDAA848-A1B" not in rules_hit(separate, "blocked")
    assert "NDAA848-A1B" in rules_hit(separate, "review")  # manufacturing location still unknown


def test_us_part_with_us_manufacturing_is_clear(kb):
    a = assess(inventory(part("flight_controller", "ark", "ARKV6X", slot="FC")), kb)
    assert not [f for f in a.findings if f.severity in ("blocked", "upcoming", "review")]


def test_foreign_company_without_factory_data_needs_review(kb):
    a = assess(inventory(part("gimbal", "gremsy", "Gremsy T7", slot="MNT1")), kb)
    assert "NDAA848-A1B" in rules_hit(a, "review")


def test_bom_country_of_origin_overrides(kb):
    # a U.S. company's part declared as made in China fails 848
    a = assess(inventory(part("flight_controller", "ark", "ARKV6X", slot="FC", country_of_origin="CN")), kb)
    assert "NDAA848-A1B" in rules_hit(a, "blocked")


def test_t_motor_hits_sanctions_and_entity_list(kb):
    a = assess(inventory(part("motor", "tmotor", "MN501-S", confidence="declared")), kb)
    assert "OFAC-SDN" in rules_hit(a, "blocked")
    assert "EAR-ENTITY-LIST" in rules_hit(a, "review")
    assert "NDAA848-A1B" not in rules_hit(a)  # motors are not in 848's list


def test_dji_aircraft_everything(kb):
    a = assess(inventory(part("aircraft", "dji", "Matrice 350")), kb, as_of="2026-11-17")
    blocked = rules_hit(a, "blocked")
    assert {"NDAA848-A1A", "NDAA848-B", "ASDA-1823", "ASDA-1824", "FCC-1709"} <= blocked


def test_dates_are_respected(kb):
    a = assess(inventory(part("aircraft", "dji", "Matrice 350")), kb, as_of="2025-06-01")
    assert "ASDA-1824" in rules_hit(a, "upcoming")  # operations ban starts 2025-12-22
    assert "ASDA-1823" in rules_hit(a, "blocked")


def test_battery_rules_phase_in(kb):
    inv = inventory(part("battery", "catl", "cells", confidence="declared"))
    assert "NDAA154-BATTERY" in rules_hit(assess(inv, kb, as_of="2026-11-17"), "upcoming")
    assert "NDAA154-BATTERY" in rules_hit(assess(inv, kb, as_of="2027-10-02"), "blocked")


def test_1260h_components_are_excluded_but_end_items_are_not(kb):
    modem = assess(inventory(part("cellular_modem", "quectel", "EG25-G")), kb)
    f = next(f for f in modem.findings if f.rule_id == "NDAA805-1260H")
    assert f.severity == "info" and "excludes components" in f.message
    drone = assess(inventory(part("aircraft", "autel", "EVO Max 4T")), kb)
    assert "NDAA805-1260H" in rules_hit(drone, "blocked")


def test_889_names(kb):
    a = assess(inventory(part("camera", "hikvision", "thermal core")), kb)
    assert "NDAA889" in rules_hit(a, "blocked")


def test_parameter_only_parts_are_downgraded(kb):
    a = assess(inventory(part("gimbal", "siyi", "SIYI gimbal (Siyi driver)", confidence="configured", slot="MNT1")), kb)
    assert not rules_hit(a, "blocked")
    f = next(f for f in a.findings if f.rule_id == "NDAA848-A1B")
    assert f.severity == "review" and f.message.startswith("If this part is installed")


def test_unknown_maker_is_reported_not_passed(kb):
    a = assess(inventory(Component(category="data_link", name="Telemetry radio", confidence="reported", slot="RADIO")), kb)
    assert "PROVENANCE" in rules_hit(a, "review")
    assert a.verdicts()["dod"]["label"] == "Needs review"


def test_blue_list_exemption_for_fcc(kb):
    a = assess(
        inventory(
            part(
                "data_link",
                "doodlelabs",
                "Helix Mesh Rider Radio",
                confidence="declared",
                model="Helix Mesh Rider",
                country_of_origin="SG",
            )
        ),
        kb,
        as_of="2026-11-17",
    )
    fcc = [f for f in a.findings if f.rule_id == "FCC-UAS-COVERED"]
    assert fcc and fcc[0].severity == "info"
    later = assess(a.inventory, kb, as_of="2027-02-01")
    assert next(f for f in later.findings if f.rule_id == "FCC-UAS-COVERED").severity == "blocked"


def test_coverage_shows_gaps(kb, fixture):
    a = assess(load(fixture("ardupilot_clean.bin"), kb), kb)
    gaps = {r.group for r in a.coverage if not r.components}
    assert "Batteries and battery management systems" in gaps
    assert "Motors" in gaps


def test_never_says_compliant(kb, fixture):
    a = assess(load(fixture("ardupilot_clean.bin"), kb), kb)
    for v in a.verdicts().values():
        assert "compliant" not in v["label"].lower()
