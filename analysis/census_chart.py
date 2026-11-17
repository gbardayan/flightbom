#!/usr/bin/env python3
"""Draw the census chart (light and dark SVG) from `flightbom census -f json` output.

    flightbom census dbinfo.json -f json -o analysis/census.json
    python analysis/census_chart.py analysis/census.json analysis/

Colors are the first three slots of a validated categorical palette (checked
for color-vision deficiency separation in both modes); the two "maker unknown"
buckets are neutral grays so they read as absence of an answer, not a fourth
and fifth group. Every segment over 7% carries its own label, and the README
repeats the numbers as a table.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

SERIES = [  # (bucket ids, label, light fill, dark fill, hatched)
    (["cn"], "China or Hong Kong", "#2a78d6", "#3987e5", False),
    (["cn_inferred"], "Holybro reference target (Hong Kong, from PX4 docs)", "#2a78d6", "#3987e5", True),
    (["us"], "United States", "#eb6834", "#d95926", False),
    (["other"], "Elsewhere", "#1baf7a", "#199e70", False),
    (["shared"], "Shared Pixhawk target, maker not in the log", "#a3a29c", "#6a6964", False),
    (["unlocated", "custom"], "Maker or location not established", "#d6d5cf", "#45443f", False),
]
THEMES = {
    "light": {"surface": "#fcfcfb", "text": "#0b0b0b", "text2": "#52514e", "rule": "#deddd8", "on_fill": "#ffffff"},
    "dark": {"surface": "#1a1a19", "text": "#f0efec", "text2": "#c3c2b7", "rule": "#3a3936", "on_fill": "#0b0b0b"},
}
YEARS = ["2020", "2021", "2022", "2023", "2024", "2025", "2026"]


def svg(res: dict, mode: str) -> str:
    t = THEMES[mode]
    w, left, right, top = 880, 64, 96, 132
    bar_h, gap = 26, 14
    plot_w = w - left - right
    h = top + len(YEARS) * (bar_h + gap) + 70
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
        f'font-family="-apple-system, Segoe UI, Roboto, Helvetica, Arial, sans-serif" role="img" '
        f'aria-labelledby="t d">',
        "<title id='t'>Who made the flight controller in public PX4 logs, by year</title>",
        "<desc id='d'>100% stacked bars by year showing the share of public PX4 Flight Review logs by where the "
        "flight-controller maker is based. Numbers are repeated in the table in the README.</desc>",
        "<defs>",
    ]
    for i, s in enumerate(SERIES):
        if s[4]:
            fill = s[2] if mode == "light" else s[3]
            out.append(
                f'<pattern id="hatch{i}" patternUnits="userSpaceOnUse" width="6" height="6" patternTransform="rotate(45)">'
                f'<rect width="6" height="6" fill="{fill}" opacity="0.45"/><rect width="2.4" height="6" fill="{fill}"/></pattern>'
            )
    out.append("</defs>")
    out.append(f'<rect width="{w}" height="{h}" fill="{t["surface"]}"/>')
    out.append(
        f'<text x="{left}" y="34" font-size="19" font-weight="650" fill="{t["text"]}">'
        "Who made the flight controller, by year</text>"
    )
    out.append(
        f'<text x="{left}" y="56" font-size="13" fill="{t["text2"]}">Share of public PX4 Flight Review logs from real '
        f"hardware, by where the board's maker is based ({res['with_hardware']:,} logs).</text>"
    )
    # legend: two rows
    lx, ly = left, 82
    for i, s in enumerate(SERIES):
        fill = f"url(#hatch{i})" if s[4] else (s[2] if mode == "light" else s[3])
        label_w = 7.1 * len(s[1]) + 34
        if lx + label_w > w - 20:
            lx, ly = left, ly + 22
        out.append(f'<rect x="{lx}" y="{ly - 10}" width="12" height="12" rx="2" fill="{fill}"/>')
        out.append(f'<text x="{lx + 18}" y="{ly}" font-size="12.5" fill="{t["text2"]}">{s[1]}</text>')
        lx += label_w
    y = top
    for year in YEARS:
        row = res["by_year"].get(year)
        if not row or not row["total"]:
            continue
        total = row["total"]
        out.append(
            f'<text x="{left - 12}" y="{y + bar_h / 2 + 4.5}" font-size="13" text-anchor="end" fill="{t["text"]}">{year}</text>'
        )
        x = left
        segs = []
        for i, s in enumerate(SERIES):
            v = sum(row.get(b, 0) for b in s[0])
            segs.append((i, s, v, v / total * plot_w))
        out.append(f'<clipPath id="clip{year}"><rect x="{left}" y="{y}" width="{plot_w}" height="{bar_h}" rx="4"/></clipPath>')
        out.append(f'<g clip-path="url(#clip{year})">')
        for i, s, v, sw in segs:
            if sw <= 0:
                continue
            fill = f"url(#hatch{i})" if s[4] else (s[2] if mode == "light" else s[3])
            out.append(
                f'<rect x="{x:.1f}" y="{y}" width="{max(sw - 2, 0.5):.1f}" height="{bar_h}" fill="{fill}">'
                f"<title>{year}: {s[1]}: {v:,} logs ({v / total * 100:.1f}%)</title></rect>"
            )
            x += sw
        out.append("</g>")
        x = left
        for i, s, v, sw in segs:
            share = v / total * 100
            if share >= 7:
                ink = t["on_fill"] if i < 4 else t["text"]
                halo = ""
                if s[4]:  # keep the label legible over the hatch
                    base = s[2] if mode == "light" else s[3]
                    halo = f' stroke="{base}" stroke-width="3" paint-order="stroke"'
                out.append(
                    f'<text x="{x + sw / 2:.1f}" y="{y + bar_h / 2 + 4.5}" font-size="12" font-weight="600" '
                    f'text-anchor="middle" fill="{ink}"{halo}>{share:.0f}%</text>'
                )
            x += sw
        out.append(
            f'<text x="{left + plot_w + 10}" y="{y + bar_h / 2 + 4.5}" font-size="12" fill="{t["text2"]}">{total:,} logs</text>'
        )
        y += bar_h + gap
    out.append(
        f'<text x="{left}" y="{y + 18}" font-size="11.5" fill="{t["text2"]}">Maker location is where the company is '
        "headquartered, not where boards are built. Source: cdn.logs.px4.io/dbinfo.json, classified with flightbom.</text>"
    )
    out.append("</svg>")
    return "\n".join(out) + "\n"


def main() -> None:
    res = json.loads(Path(sys.argv[1]).read_text())
    outdir = Path(sys.argv[2])
    for mode in THEMES:
        (outdir / f"census-{mode}.svg").write_text(svg(res, mode))
    print("wrote", outdir / "census-light.svg", outdir / "census-dark.svg")


if __name__ == "__main__":
    main()
