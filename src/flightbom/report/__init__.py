"""Report writers: text, Markdown, HTML, JSON, SARIF 2.1.0 and CycloneDX 1.6."""

from __future__ import annotations

import html
import json
import uuid
from datetime import datetime, timezone
from importlib import resources
from typing import Any, Dict, List

from .. import __version__
from ..engine import Assessment, country_name
from ..kb import KB
from ..model import CATEGORIES, SEVERITIES, Component

SHORT = {
    "flight_controller": "autopilot",
    "companion_computer": "computer",
    "operating_software": "firmware",
    "data_link": "data link",
    "rc_link": "RC link",
    "video_link": "video link",
    "cellular_modem": "cellular",
    "gnss": "GNSS",
    "rangefinder": "rangefinder",
    "optical_flow": "optical flow",
    "power_module": "power",
    "remote_id": "Remote ID",
    "ground_control": "GCS",
    "network_service": "network",
    "can_node": "CAN node",
}
SEVERITY_WORDS = {"blocked": "Blocked", "upcoming": "Blocked later", "review": "Review", "info": "Note"}
DISCLAIMER = (
    "flightbom reports what the evidence shows and which rules it touches. It is not legal advice and "
    "does not certify compliance. Missing parts are not checked; see the coverage table."
)


def _maker(kb: KB, c: Component) -> str:
    v = kb.vendor(c.vendor_id)
    if v:
        return v.name
    return c.vendor_name or "not identified"


def _where(kb: KB, c: Component) -> str:
    v = kb.vendor(c.vendor_id)
    if v and v.id in ("px4", "ardupilot"):
        return "open source"
    if c.country_of_origin:
        return f"origin {c.country_of_origin} (BOM)"
    if v and v.domicile:
        return v.domicile
    return "?"


def as_dict(a: Assessment, kb: KB, show_uids: bool = False) -> Dict[str, Any]:
    comps = []
    for c in a.inventory.components:
        d = c.to_dict(show_uids)
        d["maker"] = _maker(kb, c)
        v = kb.vendor(c.vendor_id)
        if v:
            d["maker_domicile"] = v.domicile
            d["maker_sources"] = v.sources
        d["status"] = a.worst(a.for_component(c.key))
        comps.append(d)
    return {
        "schema": "flightbom/assessment/1",
        "tool": {"name": "flightbom", "version": __version__},
        "generated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "as_of": a.as_of,
        "profiles": a.profiles,
        "simulation": a.simulation,
        "knowledge_base": a.kb_versions,
        "verdicts": a.verdicts(),
        "aircraft": {
            "autopilot": a.inventory.autopilot,
            "vehicle_type": a.inventory.vehicle_type,
            "sources": a.inventory.sources,
        },
        "components": comps,
        "findings": [f.to_dict() for f in a.findings],
        "coverage": [r.__dict__ for r in a.coverage],
        "warnings": a.inventory.warnings,
        "disclaimer": DISCLAIMER,
    }


def to_json(a: Assessment, kb: KB, show_uids: bool = False) -> str:
    return json.dumps(as_dict(a, kb, show_uids), indent=2, default=str) + "\n"


# ------------------------------------------------------------------ text --


def to_text(a: Assessment, kb: KB) -> str:
    inv = a.inventory
    lines = []
    fc = next((c for c in inv.components if c.category == "flight_controller"), None)
    fw = next((c for c in inv.components if c.slot == "FW"), None)
    lines.append(f"flightbom {__version__}  as of {a.as_of}")
    lines.append("Evidence: " + ", ".join(s["file"] for s in inv.sources))
    lines.append(
        f"Aircraft: {inv.autopilot or '?'} {inv.vehicle_type or ''}  |  flight controller: "
        f"{fc.name if fc else 'not identified'}  |  firmware: {fw.name if fw else '?'}"
    )
    if a.simulation:
        lines.append("Note: simulation log, no real hardware.")
    lines.append("")
    for p, v in a.verdicts().items():
        c = v["counts"]
        extra = ", ".join(f"{c[s]} {SEVERITY_WORDS[s].lower()}" for s in SEVERITIES if c[s])
        lines.append(f"  {p:8} {v['label']}" + (f"  ({extra})" if extra else ""))
    lines.append("")
    lines.append("Parts")
    for c in inv.components:
        if c.category == "sensor_chip":
            continue
        status = a.worst(a.for_component(c.key))
        lines.append(
            f"  {SEVERITY_WORDS.get(status, 'ok'):13} {SHORT.get(c.category, c.category):14} "
            f"{(c.name + (f' ×{c.units}' if c.units > 1 else ''))[:46]:46} {_maker(kb, c)[:40]:40} {_where(kb, c)}"
        )
    chips = [c for c in inv.components if c.category == "sensor_chip"]
    if chips:
        lines.append(f"  (+ {len(chips)} sensor chips: " + ", ".join(sorted({c.name for c in chips})) + ")")
    lines.append("")
    if a.findings:
        lines.append("Findings")
        for f in a.findings:
            if f.severity == "info":
                continue
            lines.append(f"  [{SEVERITY_WORDS[f.severity]}] {f.rule_id}: {f.message}")
            lines.append(f"      {f.citation}")
        infos = sum(1 for f in a.findings if f.severity == "info")
        if infos:
            lines.append(f"  + {infos} notes (use --format md or html to see them)")
    gaps = [f"{r.law}: {r.group}" for r in a.coverage if not r.components]
    if gaps:
        lines.append("")
        lines.append("Not seen in the evidence (add a BOM to check these): " + "; ".join(gaps))
    lines.append("")
    lines.append(DISCLAIMER)
    return "\n".join(lines) + "\n"


# -------------------------------------------------------------- markdown --


def to_markdown(a: Assessment, kb: KB) -> str:
    inv = a.inventory
    out = ["## flightbom report", ""]
    out.append(f"Evidence: {', '.join('`' + s['file'] + '`' for s in inv.sources)} · as of {a.as_of}")
    if a.simulation:
        out.append("")
        out.append("> Simulation log: no real hardware.")
    out.append("")
    out.append("| Who | Result | Blocked | Later | Review |")
    out.append("|---|---|---:|---:|---:|")
    for v in a.verdicts().values():
        c = v["counts"]
        out.append(f"| {v['description']} | **{v['label']}** | {c['blocked']} | {c['upcoming']} | {c['review']} |")
    out.append("")
    out.append("### Parts")
    out.append("")
    out.append("| Status | Part | Maker | Based in | Evidence |")
    out.append("|---|---|---|---|---|")
    for c in inv.components:
        if c.category == "sensor_chip":
            continue
        status = a.worst(a.for_component(c.key))
        ev = c.evidence[0].detail.replace("|", "\\|") if c.evidence else ""
        out.append(f"| {SEVERITY_WORDS.get(status, 'ok')} | {c.name} | {_maker(kb, c)} | {_where(kb, c)} | `{ev[:80]}` |")
    out.append("")
    if a.findings:
        out.append("### Findings")
        out.append("")
        for f in a.findings:
            out.append(f"- **{SEVERITY_WORDS[f.severity]}** · [{f.rule_id}]({f.url}) · {f.message}")
        out.append("")
    gaps = [f"{r.group} ({r.law})" for r in a.coverage if not r.components]
    if gaps:
        out.append("<details><summary>Not seen in the evidence</summary>")
        out.append("")
        out.append(", ".join(gaps) + ". Add a bill of materials to check these.")
        out.append("")
        out.append("</details>")
        out.append("")
    out.append(f"<sub>{DISCLAIMER}</sub>")
    return "\n".join(out) + "\n"


# ------------------------------------------------------------------ SARIF --

SARIF_LEVEL = {"blocked": "error", "upcoming": "warning", "review": "warning", "info": "note"}


def to_sarif(a: Assessment, kb: KB) -> str:
    rules_meta = []
    seen = set()
    for f in a.findings:
        if f.rule_id in seen:
            continue
        seen.add(f.rule_id)
        rule = next((r for r in kb.rules if r.id == f.rule_id), None)
        rules_meta.append(
            {
                "id": f.rule_id,
                "name": f.rule_id.replace("-", ""),
                "shortDescription": {"text": f.title},
                "fullDescription": {"text": (rule.quote if rule and rule.quote else f.title)},
                "helpUri": f.url if f.url.startswith("http") else None,
                "help": {"text": f.citation},
                "properties": {"tags": ["drone", "supply-chain", "compliance"]},
            }
        )
    by_key = {c.key: c for c in a.inventory.components}
    results = []
    for f in a.findings:
        c = by_key.get(f.component_key or "")
        ev = c.evidence[0] if c and c.evidence else None
        loc: Dict[str, Any] = {"physicalLocation": {"artifactLocation": {"uri": ev.source if ev else "unknown"}}}
        if ev and ev.line:
            loc["physicalLocation"]["region"] = {"startLine": ev.line}
        results.append(
            {
                "ruleId": f.rule_id,
                "level": SARIF_LEVEL[f.severity],
                "message": {"text": f.message},
                "locations": [loc],
                "partialFingerprints": {"flightbom/v1": f"{f.rule_id}:{f.component_key}"},
                "properties": {
                    "severity": f.severity,
                    "profiles": f.profiles,
                    "citation": f.citation,
                    "evidence": ev.detail if ev else None,
                },
            }
        )
    doc = {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": "flightbom",
                        "version": __version__,
                        "informationUri": "https://github.com/GITHUB_USER/flightbom",
                        "rules": [{k: v for k, v in r.items() if v is not None} for r in rules_meta],
                    }
                },
                "results": results,
            }
        ],
    }
    return json.dumps(doc, indent=2) + "\n"


# -------------------------------------------------------------- CycloneDX --


def to_cyclonedx(a: Assessment, kb: KB) -> str:
    comps = []
    refs = {}
    for c in a.inventory.components:
        ref = f"flightbom:{c.key}"
        refs[c.key] = ref
        v = kb.vendor(c.vendor_id)
        entry: Dict[str, Any] = {
            "type": "firmware" if c.category == "operating_software" else "device",
            "bom-ref": ref,
            "name": c.model or c.name,
            "description": c.name,
        }
        if c.fw_version:
            entry["version"] = c.fw_version
        if v or c.vendor_name:
            m: Dict[str, Any] = {"name": v.name if v else c.vendor_name}
            if v and v.domicile:
                m["address"] = {"country": v.domicile}
            entry["manufacturer"] = m
        props = [{"name": "flightbom:category", "value": c.category}, {"name": "flightbom:confidence", "value": c.confidence}]
        if c.slot:
            props.append({"name": "flightbom:slot", "value": c.slot})
        if c.country_of_origin:
            props.append({"name": "flightbom:country_of_origin", "value": c.country_of_origin})
        if c.hw_version:
            props.append({"name": "flightbom:hardware_version", "value": c.hw_version})
        if c.units > 1:
            props.append({"name": "flightbom:units", "value": str(c.units)})
        for h in c.uid_hashes:
            props.append({"name": "flightbom:uid_sha256_16", "value": h})
        for e in c.evidence[:5]:
            props.append({"name": "flightbom:evidence", "value": f"{e.source}: {e.detail}"})
        entry["properties"] = props
        comps.append(entry)
    annotations = []
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    for f in a.findings:
        if f.severity == "info":
            continue
        annotations.append(
            {
                "subjects": [refs.get(f.component_key or "", "")],
                "annotator": {"component": {"type": "application", "name": "flightbom", "version": __version__}},
                "timestamp": now,
                "text": f"[{f.severity}] {f.rule_id}: {f.message} ({f.citation})",
            }
        )
    doc = {
        "bomFormat": "CycloneDX",
        "specVersion": "1.6",
        "serialNumber": f"urn:uuid:{uuid.uuid4()}",
        "version": 1,
        "metadata": {
            "timestamp": now,
            "tools": {"components": [{"type": "application", "name": "flightbom", "version": __version__}]},
            "properties": [
                {"name": "flightbom:as_of", "value": a.as_of},
                {"name": "flightbom:sources", "value": ", ".join(s["file"] for s in a.inventory.sources)},
            ],
        },
        "components": comps,
    }
    if annotations:
        doc["annotations"] = annotations
    return json.dumps(doc, indent=2) + "\n"


# ------------------------------------------------------------------- HTML --


def _e(x: Any) -> str:
    return html.escape(str(x if x is not None else ""))


def to_html(a: Assessment, kb: KB) -> str:
    tpl = resources.files("flightbom").joinpath("report", "template.html").read_text(encoding="utf-8")
    inv = a.inventory
    fc = next((c for c in inv.components if c.category == "flight_controller"), None)
    fw = next((c for c in inv.components if c.slot == "FW"), None)

    verdicts = []
    for v in a.verdicts().values():
        cls = {"Blocked": "blocked", "Blocked from a future date": "upcoming", "Needs review": "review"}.get(v["label"], "clear")
        c = v["counts"]
        counts = " · ".join(f"{c[s]} {SEVERITY_WORDS[s].lower()}" for s in ("blocked", "upcoming", "review") if c[s])
        gaps = v.get("not_observed") or []
        verdicts.append(
            f'<div class="verdict {cls}"><div class="who">{_e(v["description"])}</div>'
            f'<div class="label">{_e(v["label"])}</div>'
            f'<div class="counts">{_e(counts or "nothing flagged")}</div>'
            + (
                f'<div class="gaps">{len(gaps)} required {"category" if len(gaps) == 1 else "categories"} not in evidence</div>'
                if gaps
                else ""
            )
            + "</div>"
        )

    rows = []
    for c in inv.components:
        if c.category == "sensor_chip":
            continue
        fs = a.for_component(c.key)
        status = a.worst(fs) or "clear"
        v = kb.vendor(c.vendor_id)
        src = ""
        if v and v.sources:
            src = f' <a class="src" href="{_e(v.sources[0]["url"])}" title="{_e(v.sources[0]["says"])}">source</a>'
        ev = "".join(
            f"<li><code>{_e(e.source)}</code> {_e(e.kind)}: {_e(e.detail)}"
            + (f" <span class='t'>t={e.time_s:.1f}s</span>" if e.time_s is not None else "")
            + (f" <span class='t'>line {e.line}</span>" if e.line else "")
            + "</li>"
            for e in c.evidence
        )
        notes = "".join(f"<li>{_e(n)}</li>" for n in c.notes)
        finds = "".join(
            f'<li class="{f.severity}"><b>{_e(SEVERITY_WORDS[f.severity])}</b> '
            f'<a href="{_e(f.url)}">{_e(f.rule_id)}</a> {_e(f.message)}</li>'
            for f in fs
        )
        qty = f" ×{c.units}" if c.units > 1 else ""
        if v and v.domicile:
            based = country_name(v.domicile)
        elif c.country_of_origin:
            based = f"origin {c.country_of_origin}"
        else:
            based = "open source" if v and v.id in ("px4", "ardupilot") else "unknown"
        rows.append(
            f'<tr class="part {status}"><td><span class="chip {status}">{_e(SEVERITY_WORDS.get(status, "OK"))}</span></td>'
            f"<td>{_e(CATEGORIES.get(c.category, c.category))}</td>"
            f"<td><details><summary>{_e(c.name)}{_e(qty)}</summary>"
            + (f'<ul class="finds">{finds}</ul>' if finds else "")
            + f'<div class="sub">Evidence ({_e(c.confidence)})</div><ul class="ev">{ev}</ul>'
            + (f'<div class="sub">Notes</div><ul class="ev">{notes}</ul>' if notes else "")
            + f"</details></td><td>{_e(_maker(kb, c))}{src}</td><td>{_e(based)}</td></tr>"
        )

    chips = sorted({(c.name, c.vendor_name or "") for c in inv.components if c.category == "sensor_chip"})
    chip_html = ", ".join(f"{_e(n)}" + (f" <span class='t'>({_e(m)})</span>" if m else "") for n, m in chips)

    cov = []
    for law in dict.fromkeys(r.law for r in a.coverage):
        cells = []
        for r in (r for r in a.coverage if r.law == law):
            status = r.worst or ("clear" if r.components else "gap")
            label = ", ".join(r.components) if r.components else "not in evidence"
            cells.append(f'<li class="{status}"><span class="g">{_e(r.group)}</span><span class="c">{_e(label)}</span></li>')
        cov.append(f'<div class="cov"><h3>{_e(law)}</h3><ul>{"".join(cells)}</ul></div>')

    findings = []
    groups: Dict[tuple, List] = {}
    for f in a.findings:  # one card per rule and severity, listing every part it touches
        groups.setdefault((f.severity, f.rule_id), []).append(f)
    for (sev, rule_id), fs in groups.items():
        rule = next((r for r in kb.rules if r.id == rule_id), None)
        quote = f"<blockquote>{_e(rule.quote)}</blockquote>" if rule and rule.quote else ""
        notes = "".join(f"<p class='rn'>{_e(n)}</p>" for n in (rule.notes if rule else []))
        items = "".join(f"<li>{_e(f.message)}</li>" for f in fs)
        findings.append(
            f'<li class="finding {sev}"><div class="fh"><span class="chip {sev}">'
            f"{_e(SEVERITY_WORDS[sev])}</span> <b>{_e(fs[0].title)}</b> <span class='rid'>{_e(rule_id)}</span></div>"
            f"<ul class='msgs'>{items}</ul><details><summary>{_e(fs[0].citation)}</summary>{quote}{notes}"
            f'<p><a href="{_e(fs[0].url)}">{_e(fs[0].url)}</a></p></details></li>'
        )

    sources = "".join(
        f"<li><code>{_e(s['file'])}</code> {_e(s.get('type'))}"
        + (f" · sha256 {_e(s['sha256'][:16])}…" if s.get("sha256") else "")
        + "</li>"
        for s in inv.sources
    )
    kbv = " · ".join(f"{k} {v}" for k, v in a.kb_versions.items())
    values = {
        "TITLE": _e(f"flightbom · {fc.name if fc else 'aircraft'}"),
        "AIRCRAFT": _e(fc.name if fc else "Flight controller not identified"),
        "AUTOPILOT": _e(" ".join(x for x in [fw.name if fw else inv.autopilot, inv.vehicle_type] if x)),
        "ASOF": _e(a.as_of),
        "SIM": '<p class="sim">Simulation log: no real hardware.</p>' if a.simulation else "",
        "VERDICTS": "".join(verdicts),
        "FINDINGS": "".join(findings) or "<li class='finding clear'>Nothing flagged.</li>",
        "ROWS": "".join(rows),
        "CHIPS": f"<p class='chips'>Sensor chips: {chip_html}</p>" if chips else "",
        "COVERAGE": "".join(cov),
        "SOURCES": sources,
        "KB": _e(kbv),
        "VERSION": _e(__version__),
        "DISCLAIMER": _e(DISCLAIMER),
    }
    for k, v in values.items():
        tpl = tpl.replace("{{" + k + "}}", v)
    return tpl


WRITERS = {
    "text": to_text,
    "md": to_markdown,
    "markdown": to_markdown,
    "html": to_html,
    "sarif": to_sarif,
    "cyclonedx": to_cyclonedx,
}


def render(fmt: str, a: Assessment, kb: KB, show_uids: bool = False) -> str:
    if fmt == "json":
        return to_json(a, kb, show_uids)
    return WRITERS[fmt](a, kb)


__all__: List[str] = ["render", "as_dict", "to_json", "to_text", "to_markdown", "to_html", "to_sarif", "to_cyclonedx"]
