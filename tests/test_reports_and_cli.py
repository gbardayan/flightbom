import json
import re

from flightbom import baseline
from flightbom.cli import main
from flightbom.engine import assess
from flightbom.report import render
from flightbom.sources import load


def _assessment(kb, fixture, *names):
    inv = None
    for n in names:
        inv = load(fixture(n), kb, inv)
    return assess(inv, kb, as_of="2026-11-17")


def test_all_formats_render(kb, fixture):
    a = _assessment(kb, fixture, "ardupilot_siyi.bin", "bom_example.csv")
    for fmt in ("text", "md", "html", "json", "sarif", "cyclonedx"):
        out = render(fmt, a, kb)
        assert out.strip()
        if fmt in ("json", "sarif", "cyclonedx"):
            json.loads(out)


def test_html_is_self_contained(kb, fixture):
    html = render("html", _assessment(kb, fixture, "ardupilot_siyi.bin"), kb)
    assert "<script" not in html
    assert not re.search(r'<link[^>]+href="https?://', html)
    assert "SIYI ZT30" in html


def test_sarif_shape(kb, fixture):
    doc = json.loads(render("sarif", _assessment(kb, fixture, "bom_example.csv"), kb))
    run = doc["runs"][0]
    assert doc["version"] == "2.1.0"
    ids = {r["id"] for r in run["tool"]["driver"]["rules"]}
    for res in run["results"]:
        assert res["ruleId"] in ids
        assert res["level"] in ("error", "warning", "note")
    # BOM findings point at the CSV line that caused them
    assert any(r["locations"][0]["physicalLocation"].get("region", {}).get("startLine") for r in run["results"])


def test_cyclonedx_round_trip(kb, fixture, tmp_path):
    a = _assessment(kb, fixture, "bom_example.csv")
    path = tmp_path / "hbom.json"
    path.write_text(render("cyclonedx", a, kb))
    doc = json.loads(path.read_text())
    assert doc["bomFormat"] == "CycloneDX" and doc["specVersion"] == "1.6"
    again = load(str(path), kb)
    assert {c.vendor_id for c in again.components} >= {"tmotor", "quectel"}


def test_uids_are_hashed_by_default(kb, fixture):
    a = _assessment(kb, fixture, "ardupilot_siyi.bin")
    out = render("json", a, kb)
    assert "003A002E3131511335353931" not in out
    assert "003A002E3131511335353931" in render("json", a, kb, show_uids=True)


def test_baseline_diff_catches_swaps(kb, fixture):
    base = baseline.make(load(fixture("ardupilot_clean.bin"), kb))
    changes = baseline.diff(base, load(fixture("ardupilot_swapped.bin"), kb))
    kinds = {(c.kind, c.key) for c in changes}
    assert ("changed", "gimbal:mnt1") in kinds
    assert ("removed", "gnss:can:org.ardupilot.ark_gps") in kinds
    assert ("added", "gnss:can:org.ardupilot.matekl431-gps") in kinds
    assert baseline.diff(base, load(fixture("ardupilot_clean.bin"), kb)) == []


def test_cli_scan_and_fail_on(capsys, fixture):
    assert main(["scan", fixture("ardupilot_clean.bin"), "--profile", "dod"]) == 0
    assert main(["scan", fixture("ardupilot_siyi.bin"), "--profile", "dod", "--fail-on", "blocked"]) == 1
    assert main(["scan", fixture("ardupilot_siyi.bin"), "-f", "json", "--as-of", "2026-11-17"]) == 0
    out = capsys.readouterr().out
    assert '"as_of": "2026-11-17"' in out


def test_cli_diff(tmp_path, fixture, capsys):
    b = tmp_path / "approved.json"
    assert main(["baseline", fixture("ardupilot_clean.bin"), "-o", str(b)]) == 0
    assert main(["diff", str(b), fixture("ardupilot_swapped.bin"), "--fail-on-change"]) == 1
    assert "changed" in capsys.readouterr().out


def test_cli_rules_and_explain(capsys):
    assert main(["rules"]) == 0
    assert main(["explain", "NDAA848-A1B"]) == 0
    assert "flight controllers, radios" in capsys.readouterr().out
