"""Census of public PX4 flight logs by flight-controller maker.

PX4 Flight Review publishes metadata for every public log at
https://cdn.logs.px4.io/dbinfo.json (gzip). Each record carries `sys_hw`, the
same board name PX4 writes into the ULog. Running it through flightbom's
board identification shows who builds the flight controllers the open-source
community actually flies, and how much of that hardware would fail the
section 848 flight-controller test on its own.

The sample is public uploads only (developers, researchers, hobbyists,
companies testing). It says nothing about any specific fleet.
"""

from __future__ import annotations

import collections
import gzip
import json
from typing import Any, Dict, List

from .identify import px4_board
from .kb import KB
from .model import Evidence

BUCKETS = [
    ("cn", "Maker based in China or Hong Kong"),
    ("cn_inferred", "Holybro target per PX4 docs (Hong Kong), clones possible"),
    ("us", "Maker based in the United States"),
    ("other", "Maker based elsewhere"),
    ("unlocated", "Maker named, location not established"),
    ("shared", "Shared Pixhawk reference target (several makers)"),
    ("custom", "Not an upstream PX4 board (vendor fork or custom)"),
]


def load(path: str) -> List[Dict[str, Any]]:
    with open(path, "rb") as fh:
        head = fh.read(2)
    opener = gzip.open if head == b"\x1f\x8b" else open
    with opener(path, "rt", encoding="utf-8") as fh:
        return json.load(fh)


def classify(kb: KB, sys_hw: str, cache: Dict[str, tuple]) -> tuple:
    if sys_hw in cache:
        return cache[sys_hw]
    comp = px4_board(kb, sys_hw, None, Evidence("dbinfo", "census", sys_hw))
    if any("Simulation" in n for n in comp.notes):
        res = ("sim", None, comp.name)
    elif comp.vendor_id is None:
        custom = any("not in upstream PX4" in n for n in comp.notes)
        res = ("custom" if custom else "shared", None, comp.name)
    else:
        v = kb.vendor(comp.vendor_id)
        custom = any("not in upstream PX4" in n for n in comp.notes)
        dom = kb.country(v.domicile) if v else None
        if custom and not dom:
            res = ("custom", comp.vendor_id, comp.name)
        elif dom == "CN":
            res = ("cn_inferred" if comp.confidence == "inferred" else "cn", comp.vendor_id, comp.name)
        elif dom == "US":
            res = ("us", comp.vendor_id, comp.name)
        elif dom:
            res = ("other", comp.vendor_id, comp.name)
        else:
            res = ("unlocated", comp.vendor_id, comp.name)
    cache[sys_hw] = res
    return res


def run(kb: KB, records: List[Dict[str, Any]]) -> Dict[str, Any]:
    cache: Dict[str, tuple] = {}
    totals = collections.Counter()
    by_year: Dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    by_board = collections.Counter()
    by_vendor = collections.Counter()
    sims = 0
    for r in records:
        hw = (r.get("sys_hw") or "").strip()
        if not hw:
            continue
        bucket, vendor, name = classify(kb, hw, cache)
        if bucket == "sim":
            sims += 1
            continue
        totals[bucket] += 1
        by_year[(r.get("log_date") or "????")[:4]][bucket] += 1
        by_board[(hw, bucket, name)] += 1
        if vendor:
            by_vendor[vendor] += 1
    n = sum(totals.values())
    return {
        "logs": len(records),
        "with_hardware": n,
        "simulation": sims,
        "buckets": [
            {"id": b, "label": label, "logs": totals[b], "share": round(totals[b] / n, 4) if n else 0} for b, label in BUCKETS
        ],
        "by_year": {y: {b: c[b] for b, _ in BUCKETS} | {"total": sum(c.values())} for y, c in sorted(by_year.items())},
        "top_boards": [{"sys_hw": hw, "bucket": b, "name": name, "logs": c} for (hw, b, name), c in by_board.most_common(40)],
        "by_vendor": [
            {
                "vendor": kb.vendor(v).name if kb.vendor(v) else v,
                "domicile": kb.vendor(v).domicile if kb.vendor(v) else None,
                "logs": c,
            }
            for v, c in by_vendor.most_common(25)
        ],
    }


def to_markdown(res: Dict[str, Any], source: str) -> str:
    lines = [
        "# Flight-controller census of public PX4 logs",
        "",
        f"Source: `{source}`. {res['logs']:,} public logs; {res['with_hardware']:,} from real hardware "
        f"({res['simulation']:,} simulation logs excluded).",
        "",
        "| Who made the flight controller | Logs | Share |",
        "|---|---:|---:|",
    ]
    for b in res["buckets"]:
        lines.append(f"| {b['label']} | {b['logs']:,} | {b['share'] * 100:.1f}% |")
    lines += [
        "",
        "## By year",
        "",
        "| Year | Logs | China/HK | Holybro target (inferred) | U.S. | Elsewhere | Shared target | Other |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for y, c in res["by_year"].items():
        t = c["total"] or 1

        def pct(k: str, c=c, t=t) -> str:
            return f"{c[k] / t * 100:.0f}%"

        lines.append(
            f"| {y} | {c['total']:,} | {pct('cn')} | {pct('cn_inferred')} | {pct('us')} | {pct('other')} | "
            f"{pct('shared')} | {(c['unlocated'] + c['custom']) / t * 100:.0f}% |"
        )
    lines += ["", "## Most-flown boards", "", "| sys_hw | Identified as | Bucket | Logs |", "|---|---|---|---:|"]
    labels = dict(BUCKETS)
    for b in res["top_boards"][:30]:
        lines.append(f"| `{b['sys_hw']}` | {b['name']} | {labels[b['bucket']]} | {b['logs']:,} |")
    return "\n".join(lines) + "\n"
