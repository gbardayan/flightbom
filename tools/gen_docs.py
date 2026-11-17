#!/usr/bin/env python3
"""Write docs/rules.md and docs/vendors.md from the knowledge base, so the docs never drift from the data.

python tools/gen_docs.py
"""

from __future__ import annotations

from pathlib import Path

from flightbom.engine import PROFILES, country_name
from flightbom.kb import default_kb

DOCS = Path(__file__).resolve().parent.parent / "docs"


def rules_md(kb) -> str:
    out = [
        "# Rules",
        "",
        f"Generated from `src/flightbom/data/rules.yaml` by `tools/gen_docs.py`. Rules version {kb.rules_version}.",
        "",
        "Each rule names who must act on it:",
        "",
    ]
    out += [f"- **{k}**: {v}" for k, v in PROFILES.items()]
    out += ["- **all**: anyone (sanctions apply to every U.S. person)", ""]
    out += ["| Rule | Who | From | What it says |", "|---|---|---|---|"]
    for r in kb.rules:
        out.append(f"| [{r.id}](#{r.id.lower()}) | {', '.join(r.profiles)} | {r.effective or '—'} | {r.title} |")
    for r in kb.rules:
        out += ["", f"## {r.id}", "", f"**{r.title}**", "", f"{r.citation}. [Source]({r.url})", ""]
        if r.quote:
            out += [f"> {r.quote}", ""]
        cats = "every part" if "*" in r.categories else ", ".join(f"`{c}`" for c in r.categories)
        out += [f"Checked against: {cats}. Test: `{r.test}`."]
        for n in r.notes:
            out += ["", f"- {n}"]
    return "\n".join(out) + "\n"


def vendors_md(kb) -> str:
    out = [
        "# Vendor provenance database",
        "",
        f"Generated from `src/flightbom/data/vendors.yaml` by `tools/gen_docs.py`. Sources read on {kb.vendors_retrieved}.",
        "",
        "Every location claim has a source. Where no source said where a company builds its products, "
        "the manufacturing column is empty and flightbom reports the gap instead of guessing.",
        "",
        "| Vendor | Based in | Builds in | Listed on | Source |",
        "|---|---|---|---|---|",
    ]
    for v in sorted(kb.vendors.values(), key=lambda v: v.name.lower()):
        lists = sorted(
            {kb.lists[lid]["title"].split(" (")[0] for lid, es in kb.list_entries.items() for e in es if e.vendor_id == v.id}
        )
        src = "; ".join(f"[{i + 1}]({s['url']})" for i, s in enumerate(v.sources))
        out.append(
            f"| {v.name} | {country_name(v.domicile) if v.domicile else 'not established'} | "
            f"{', '.join(v.manufacturing) or '—'} | {'; '.join(lists) or '—'} | {src} |"
        )
    return "\n".join(out) + "\n"


def main() -> None:
    kb = default_kb()
    DOCS.mkdir(exist_ok=True)
    (DOCS / "rules.md").write_text(rules_md(kb))
    (DOCS / "vendors.md").write_text(vendors_md(kb))
    print("wrote docs/rules.md and docs/vendors.md")


if __name__ == "__main__":
    main()
