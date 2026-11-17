"""Rules engine: evaluate an Inventory against data/rules.yaml.

The engine never says "compliant". It says what the evidence shows, which
rules that triggers for which reader, and what is still unknown.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Callable, Dict, List, Optional, Sequence

from .kb import KB, Rule, Vendor
from .model import SEVERITIES, Component, Finding, Inventory

COUNTRY_NAMES = {
    "CN": "the People's Republic of China",
    "HK": "Hong Kong",
    "RU": "Russia",
    "IR": "Iran",
    "KP": "North Korea",
    "US": "the United States",
    "TW": "Taiwan",
    "JP": "Japan",
    "KR": "South Korea",
    "CH": "Switzerland",
    "DE": "Germany",
    "FR": "France",
    "GB": "the United Kingdom",
    "CA": "Canada",
    "AU": "Australia",
    "VN": "Vietnam",
    "SG": "Singapore",
    "BE": "Belgium",
    "ZA": "South Africa",
    "IL": "Israel",
    "IN": "India",
    "NL": "the Netherlands",
    "SE": "Sweden",
    "IT": "Italy",
    "ES": "Spain",
    "MX": "Mexico",
    "UA": "Ukraine",
    "PL": "Poland",
    "CZ": "Czechia",
}

PROFILES = {
    "dod": "Selling to or flying for the Department of Defense",
    "federal": "Selling to or flying for civilian federal agencies",
    "grant": "Spending federal grant or cooperative-agreement money",
    "fcc": "Getting new FCC equipment authorizations",
    "export": "Sending EAR items to suppliers",
    "import": "Importing drones or parts",
}

# Statutory groupings for the coverage table.
COVERAGE = {
    "NDAA 848": [
        ("Flight controllers", ["flight_controller", "companion_computer"]),
        ("Radios / data transmission devices", ["data_link", "rc_link", "video_link", "cellular_modem"]),
        ("Cameras", ["camera"]),
        ("Gimbals", ["gimbal"]),
        ("Ground control system", ["ground_control"]),
        ("Operating software", ["operating_software"]),
        ("Network connectivity / data storage", ["network_service"]),
    ],
    "FCC critical components": [
        (
            "Data transmission devices / communications systems",
            ["data_link", "rc_link", "video_link", "cellular_modem", "remote_id", "adsb"],
        ),
        ("Flight controllers", ["flight_controller", "companion_computer"]),
        ("Ground control stations and UAS controllers", ["ground_control"]),
        ("Navigation systems", ["gnss"]),
        ("Sensors and cameras", ["camera", "gimbal", "rangefinder", "proximity", "optical_flow", "airspeed"]),
        ("Batteries and battery management systems", ["battery"]),
        ("Motors", ["motor", "esc"]),
        ("Associated software", ["operating_software"]),
    ],
}


def country_name(code: Optional[str]) -> str:
    return COUNTRY_NAMES.get(code or "", code or "an unknown country")


@dataclass
class CoverageRow:
    law: str
    group: str
    categories: List[str]
    components: List[str]
    worst: Optional[str]


@dataclass
class Assessment:
    inventory: Inventory
    findings: List[Finding]
    coverage: List[CoverageRow]
    as_of: str
    profiles: List[str]
    simulation: bool = False
    kb_versions: Dict[str, str] = field(default_factory=dict)

    def for_component(self, key: str) -> List[Finding]:
        return [f for f in self.findings if f.component_key == key]

    def worst(self, findings: Sequence[Finding]) -> Optional[str]:
        for s in SEVERITIES:
            if any(f.severity == s for f in findings):
                return s
        return None

    def verdicts(self) -> Dict[str, Dict[str, object]]:
        out = {}
        profs = list(PROFILES) if "all" in self.profiles else [p for p in self.profiles if p in PROFILES]
        for p in profs:
            fs = [f for f in self.findings if p in f.profiles or "all" in f.profiles]
            counts = {s: sum(1 for f in fs if f.severity == s) for s in SEVERITIES}
            if counts["blocked"]:
                label = "Blocked"
            elif counts["upcoming"]:
                label = "Blocked from a future date"
            elif counts["review"]:
                label = "Needs review"
            else:
                label = "No issues in the evidence"
            law = "FCC critical components" if p == "fcc" else "NDAA 848"
            gaps = [r.group for r in self.coverage if r.law == law and not r.components]
            out[p] = {"label": label, "description": PROFILES[p], "counts": counts, "not_observed": gaps}
        return out


class Context:
    def __init__(self, kb: KB, as_of: str, hk_separate: bool):
        self.kb, self.as_of, self.hk_separate = kb, as_of, hk_separate

    def country(self, code: Optional[str]) -> Optional[str]:
        if code == "HK" and not self.hk_separate:
            return "CN"
        return code

    def describe(self, code: Optional[str]) -> str:
        if code == "HK" and not self.hk_separate:
            return "Hong Kong (part of the People's Republic of China)"
        return country_name(code)


Result = Optional[List[tuple]]  # [(severity, message)]


def _vendor(ctx: Context, c: Component) -> Optional[Vendor]:
    return ctx.kb.vendor(c.vendor_id)


def _label(c: Component) -> str:
    return c.name if not c.slot or c.slot.startswith(("BOM:", "DEV:", "CAN:", "MAV:")) else f"{c.name} [{c.slot}]"


def test_covered_country(rule: Rule, c: Component, ctx: Context) -> Result:
    countries = ctx.kb.country_set(rule.params["countries"])
    v = _vendor(ctx, c)
    reasons = []
    if c.country_of_origin and ctx.country(c.country_of_origin) in countries:
        reasons.append(f"the BOM gives its country of origin as {ctx.describe(c.country_of_origin)}")
    if v:
        dom = ctx.country(v.domicile)
        made = {ctx.country(x) for x in v.manufacturing}
        if dom in countries:
            basis = f" ({v.domicile_basis.rstrip('.')[0].lower() + v.domicile_basis.rstrip('.')[1:]})" if v.domicile_basis else ""
            reasons.append(f"its maker, {v.name}, is based in {ctx.describe(v.domicile)}{basis}")
        elif made & countries:
            reasons.append(f"{v.name} builds products in {', '.join(ctx.describe(x) for x in sorted(made & countries))}")
    if reasons:
        return [("blocked", f"{_label(c)}: " + "; ".join(reasons) + ".")]
    if not v:
        return None
    if v.domicile is None:
        return [
            ("review", f"{_label(c)} is made by {v.name}; where the company is based is not established in the vendor database.")
        ]
    if not v.manufacturing and not c.country_of_origin:
        return [
            (
                "review",
                f"{_label(c)} is made by {v.name} ({ctx.describe(v.domicile)}). Where this part is "
                f"manufactured is not established; the rule also covers parts built in a covered country "
                f"by a company based elsewhere. Get a country-of-origin statement.",
            )
        ]
    return None


def test_software_origin(rule: Rule, c: Component, ctx: Context) -> Result:
    v = _vendor(ctx, c)
    countries = ctx.kb.country_set(rule.params["countries"])
    if v and ctx.country(v.domicile) in countries:
        return [("blocked", f"{_label(c)} is developed by {v.name}, based in {ctx.describe(v.domicile)}.")]
    if c.category == "ground_control":
        return [("review", f"{_label(c)}: confirm who developed the ground control software.")]
    vendor_build = any("vendor build" in n or "OEM build" in n for n in c.notes)
    if vendor_build:
        return [
            (
                "review",
                f"{_label(c)} is a vendor-modified build. Section 848 asks where operating software was "
                f"developed; get the build's origin from the vendor.",
            )
        ]
    if v and v.id in ("px4", "ardupilot"):
        git = (c.fw_version or "").partition("(")[2].rstrip(")")
        rev = f" (source revision {git})" if git else ""
        return [
            (
                "info",
                f"{c.name} is open-source autopilot firmware{rev}. Keep a record of who built this binary and from which source.",
            )
        ]
    return None


def test_listed(rule: Rule, c: Component, ctx: Context) -> Result:
    entries = ctx.kb.entries_for(rule.params["list"], c.vendor_id)
    if not entries:
        return None
    v = _vendor(ctx, c)
    if "severity" in rule.params:
        sev = rule.params["severity"]
    else:
        sev = rule.params["aircraft_severity"] if c.category == "aircraft" else rule.params["element_severity"]
    title = ctx.kb.lists[rule.params["list"]]["title"]
    details = "; ".join(sorted({e.detail for e in entries if e.detail}))
    msg = f"{_label(c)} is made by {v.name if v else c.vendor_id}, which appears on the {title}" + (
        f": {details}." if details else "."
    )
    if rule.id.startswith("ASDA") and c.category != "aircraft":
        msg += (
            " The prohibition reaches drones 'manufactured or assembled by' a covered foreign entity, including the"
            " communication links and control components; whether this part makes the whole system covered needs a"
            " legal call."
        )
    return [(sev, msg)]


def test_listed_1260h(rule: Rule, c: Component, ctx: Context) -> Result:
    entries = ctx.kb.entries_for(rule.params["list"], c.vendor_id)
    if not entries:
        return None
    v = _vendor(ctx, c)
    name = v.name if v else c.vendor_id
    if c.category == "aircraft":
        return [
            (
                "blocked",
                f"{_label(c)} is produced by {name}, which is reported on the 1260H list. DoD may not contract "
                f"with it directly; from {rule.params['indirect_effective']} DoD may not buy goods that include "
                f"items it produced.",
            )
        ]
    return [
        (
            "info",
            f"{_label(c)} is made by {name}, which is reported on the 1260H list. Section 805 excludes "
            f"components (41 U.S.C. 105), so a part inside a drone is not itself barred, but DoD may not buy "
            f"from {name} directly.",
        )
    ]


def test_covered_uas_company(rule: Rule, c: Component, ctx: Context) -> Result:
    v = _vendor(ctx, c)
    if not v:
        return None
    if v.id == "dji":
        return [
            (
                "blocked",
                f"{_label(c)} is DJI equipment. DJI is named as a covered UAS company; contractors may not "
                f"operate it in the performance of a DoD contract.",
            )
        ]
    on_csl = bool(ctx.kb.entries_for("csl", v.id))
    countries = ctx.kb.country_set(rule.params["countries"])
    if c.category == "aircraft" and (on_csl or ctx.country(v.domicile) in countries):
        return [
            (
                "blocked",
                f"{_label(c)} comes from {v.name}, a UAS maker that is "
                f"{'on the Consolidated Screening List' if on_csl else 'based in ' + ctx.describe(v.domicile)}.",
            )
        ]
    if on_csl:
        return [
            (
                "review",
                f"{v.name} is on the Consolidated Screening List. If it 'produces or provides unmanned aircraft "
                f"systems', it is a covered UAS company and contractors may not operate its equipment on DoD work.",
            )
        ]
    return None


def test_battery_feoc(rule: Rule, c: Component, ctx: Context) -> Result:
    v = _vendor(ctx, c)
    phases = rule.params["phases"]
    when = ", ".join(f"{k.replace('_', ' ')} from {d}" for k, d in phases.items())
    countries = ctx.kb.country_set(rule.params["countries"])
    if v and (ctx.kb.entries_for(rule.params["list"], v.id) or ctx.country(v.domicile) in countries):
        return [
            (
                "upcoming",
                f"{_label(c)} comes from {v.name}. DoD advanced batteries may not use cell components from a "
                f"foreign entity of concern ({when}).",
            )
        ]
    if not v:
        return [
            (
                "review",
                f"{_label(c)}: the cell maker is not identified. 10 U.S.C. 4865 looks through the pack to the "
                f"cathode, anode and separator sources ({when}).",
            )
        ]
    return None


def test_foreign_produced(rule: Rule, c: Component, ctx: Context) -> Result:
    v = _vendor(ctx, c)
    until = rule.params.get("exemptions_until")
    blue = ctx.kb.blue_listed(c.vendor_id, c.model or c.name)
    if blue and (not until or ctx.as_of < until):
        return [
            (
                "info",
                f"{_label(c)} matches a Blue UAS list item ({blue.get('product')}); exempt from the Covered List "
                f"entry until {until}.",
            )
        ]
    produced = {c.country_of_origin} if c.country_of_origin else set(v.manufacturing if v else [])
    if produced and produced <= {"US"}:
        return None
    if produced - {"US"}:
        where = ", ".join(ctx.describe(x) for x in sorted(produced - {"US"}))
        return [
            (
                "blocked",
                f"{_label(c)} is produced in {where}. A new FCC equipment authorization for it, or for a "
                f"drone that includes it, is barred unless DoW or DHS grants an approval.",
            )
        ]
    if not v:
        return None
    if v.domicile == "US":
        return [
            (
                "review",
                f"{_label(c)} is from a U.S. company ({v.name}); confirm it is produced in the U.S. to stay "
                f"outside the Covered List entry.",
            )
        ]
    if v.domicile:
        return [
            (
                "review",
                f"{_label(c)} is from {v.name}, based in {ctx.describe(v.domicile)}; it is likely produced "
                f"abroad. Confirm the country of production.",
            )
        ]
    return None


def test_tariff_origin(rule: Rule, c: Component, ctx: Context) -> Result:
    v = _vendor(ctx, c)
    allied = ctx.kb.country_set(rule.params["allied"])
    produced = {c.country_of_origin} if c.country_of_origin else set(v.manufacturing if v else [])
    if not produced and v and v.domicile and v.domicile != "US":
        produced = {v.domicile}
        basis = " (country assumed from the maker's location)"
    else:
        basis = ""
    produced = {ctx.country(x) if x != "HK" else "CN" for x in produced}
    foreign = produced - {"US"}
    if not foreign:
        return None
    if foreign <= allied:
        return [
            (
                "info",
                f"{_label(c)} from {', '.join(country_name(x) for x in sorted(foreign))}{basis}: partner-country "
                f"rate capped at 15% (UK 10%) with a certification that critical components are U.S. or partner origin.",
            )
        ]
    return [
        (
            "info",
            f"{_label(c)} from {', '.join(country_name(x) for x in sorted(foreign))}{basis}: Section 232 duties "
            f"of 25% to 100% may apply depending on classification.",
        )
    ]


TESTS: Dict[str, Callable[[Rule, Component, Context], Result]] = {
    "covered_country": test_covered_country,
    "software_origin": test_software_origin,
    "listed": test_listed,
    "listed_1260h": test_listed_1260h,
    "covered_uas_company": test_covered_uas_company,
    "battery_feoc": test_battery_feoc,
    "foreign_produced": test_foreign_produced,
    "tariff_origin": test_tariff_origin,
}

CHECKED = {
    "aircraft",
    "flight_controller",
    "companion_computer",
    "data_link",
    "rc_link",
    "video_link",
    "cellular_modem",
    "camera",
    "gimbal",
    "gnss",
    "rangefinder",
    "proximity",
    "optical_flow",
    "airspeed",
    "esc",
    "motor",
    "battery",
    "remote_id",
    "adsb",
    "ground_control",
    "network_service",
    "can_node",
    "power_module",
}


def assess(
    inv: Inventory, kb: KB, profiles: Sequence[str] = ("all",), as_of: Optional[str] = None, hk_separate: bool = False
) -> Assessment:
    as_of = as_of or date.today().isoformat()
    ctx = Context(kb, as_of, hk_separate)
    findings: List[Finding] = []
    simulation = any("Simulation build" in n for c in inv.components if c.category == "flight_controller" for n in c.notes)
    rules = kb.rules_for(profiles)
    for c in inv.components:
        if c.category == "sensor_chip":
            continue
        for rule in rules:
            if not rule.applies_to_category(c.category):
                continue
            results = TESTS[rule.test](rule, c, ctx) or []
            for sev, msg in results:
                eff = rule.effective
                if sev == "blocked" and eff and as_of < eff:
                    sev, msg = "upcoming", f"From {eff}: {msg}"
                if c.confidence == "configured" and sev in ("blocked", "upcoming"):
                    sev, msg = "review", f"If this part is installed (only a parameter selects it): {msg}"
                findings.append(
                    Finding(
                        rule_id=rule.id,
                        severity=sev,
                        title=rule.title,
                        message=msg,
                        component_key=c.key,
                        profiles=rule.profiles,
                        citation=rule.citation,
                        url=rule.url,
                        effective=eff,
                        until=rule.params.get("exemptions_until") if rule.test == "foreign_produced" else None,
                    )
                )
        findings.extend(_provenance(c, kb))
    findings.sort(key=lambda f: (SEVERITIES.index(f.severity), f.rule_id, f.component_key or ""))
    coverage = _coverage(inv, findings)
    return Assessment(
        inventory=inv,
        findings=findings,
        coverage=coverage,
        as_of=as_of,
        profiles=list(profiles),
        simulation=simulation,
        kb_versions={
            "rules": kb.rules_version,
            "vendors": kb.vendors_retrieved,
            "csl": kb.csl_snapshot,
            "px4_tables": kb.px4["upstream"]["commit"][:12],
            "ardupilot_tables": kb.ardupilot["upstream"]["commit"][:12],
        },
    )


def _provenance(c: Component, kb: KB) -> List[Finding]:
    if c.category not in CHECKED or any("Simulation" in n for n in c.notes):
        return []
    v = kb.vendor(c.vendor_id)
    out = []
    if not v:
        who = f"'{c.vendor_name}'" if c.vendor_name else "its maker"
        out.append(
            Finding(
                rule_id="PROVENANCE",
                severity="review",
                title="Maker not identified",
                message=f"{_label(c)}: {who} is not in the vendor database, so no country rule could be "
                f"checked. Add the manufacturer and country of origin (a BOM row is enough).",
                component_key=c.key,
                profiles=["all"],
                citation="flightbom vendor database",
                url="docs/data-sources.md",
            )
        )
    elif v.domicile is None and v.id not in ("px4", "ardupilot"):
        out.append(
            Finding(
                rule_id="PROVENANCE",
                severity="review",
                title="Maker location not established",
                message=f"{_label(c)} is made by {v.name}, but where the company is based is not established "
                f"in the vendor database, so country rules could not be checked.",
                component_key=c.key,
                profiles=["all"],
                citation="flightbom vendor database",
                url="docs/data-sources.md",
            )
        )
    if c.confidence == "configured":
        out.append(
            Finding(
                rule_id="EVIDENCE",
                severity="info",
                title="Only a driver setting points to this part",
                message=f"{_label(c)} is selected in the parameters; the log does not show the device "
                f"answering. Confirm it is installed.",
                component_key=c.key,
                profiles=["all"],
                citation="flightbom evidence levels",
                url="docs/evidence.md",
            )
        )
    return out


def _coverage(inv: Inventory, findings: List[Finding]) -> List[CoverageRow]:
    rows = []
    for law, groups in COVERAGE.items():
        for label, cats in groups:
            comps = [c for c in inv.components if c.category in cats]
            fs = [f for f in findings if f.component_key in {c.key for c in comps}]
            worst = next((s for s in SEVERITIES if any(f.severity == s for f in fs)), None)
            rows.append(CoverageRow(law=law, group=label, categories=cats, components=[c.name for c in comps], worst=worst))
    return rows
