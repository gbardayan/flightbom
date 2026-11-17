"""flightbom command line."""

from __future__ import annotations

import argparse
import json
import sys
from typing import List, Optional

from . import __version__
from .kb import default_kb
from .model import SEVERITIES, Inventory

FORMATS = ["text", "md", "html", "json", "sarif", "cyclonedx"]
PROFILE_NAMES = ["all", "dod", "federal", "grant", "fcc", "export", "import"]


def _common(p: argparse.ArgumentParser) -> None:
    p.add_argument(
        "--profile", default="all", help="comma-separated readers to check for: " + ", ".join(PROFILE_NAMES) + " (default: all)"
    )
    p.add_argument("--as-of", help="evaluate rules as of this date (YYYY-MM-DD); default today")
    p.add_argument("--format", "-f", choices=FORMATS, default="text")
    p.add_argument("--output", "-o", help="write the report here instead of stdout")
    p.add_argument("--show-uids", action="store_true", help="include raw hardware serials in JSON output")
    p.add_argument("--csl", help="screen against a full Consolidated Screening List JSON download")
    p.add_argument("--blue-list", help="CSV export of the Blue UAS list (columns: vendor, product)")
    p.add_argument("--hk-separate", action="store_true", help="do not treat Hong Kong as part of the PRC in country tests")
    p.add_argument(
        "--fail-on",
        choices=list(SEVERITIES) + ["never"],
        default="never",
        help="exit with status 1 if any finding is at least this severe (for CI)",
    )


def _kb(args):
    kb = default_kb()
    if getattr(args, "csl", None):
        n = kb.load_csl_file(args.csl)
        print(f"flightbom: matched {n} CSL entries to known vendors", file=sys.stderr)
    if getattr(args, "blue_list", None):
        kb.load_blue_list(args.blue_list)
    return kb


def _load(paths: List[str], kb) -> Inventory:
    from .sources import load

    inv = Inventory()
    for p in paths:
        load(p, kb, inv)
    return inv


def _emit(text: str, output: Optional[str]) -> None:
    if output:
        with open(output, "w", encoding="utf-8") as fh:
            fh.write(text)
        print(f"flightbom: wrote {output}", file=sys.stderr)
    else:
        sys.stdout.write(text)


def _report(args, inv: Inventory, kb) -> int:
    from .engine import assess
    from .report import render

    profiles = [p.strip() for p in args.profile.split(",") if p.strip()]
    bad = [p for p in profiles if p not in PROFILE_NAMES]
    if bad:
        raise SystemExit(f"unknown profile: {', '.join(bad)}")
    a = assess(inv, kb, profiles=profiles, as_of=args.as_of, hk_separate=args.hk_separate)
    _emit(render(args.format, a, kb, show_uids=args.show_uids), args.output)
    if args.fail_on != "never":
        limit = SEVERITIES.index(args.fail_on)
        if any(SEVERITIES.index(f.severity) <= limit for f in a.findings):
            return 1
    return 0


def cmd_scan(args) -> int:
    kb = _kb(args)
    return _report(args, _load(args.files, kb), kb)


def cmd_live(args) -> int:
    from .live import query

    kb = _kb(args)
    inv = query(args.connection, kb, timeout=args.timeout, baud=args.baud)
    for extra in args.bom or []:
        from .sources import load

        load(extra, kb, inv)
    return _report(args, inv, kb)


def cmd_baseline(args) -> int:
    from . import baseline

    kb = default_kb()
    doc = baseline.make(_load(args.files, kb))
    _emit(json.dumps(doc, indent=2) + "\n", args.output)
    return 0


def cmd_diff(args) -> int:
    from . import baseline

    kb = default_kb()
    changes = baseline.diff(baseline.load(args.baseline), _load(args.files, kb), ignore_firmware=args.ignore_firmware)
    _emit(baseline.render(changes, args.format), args.output)
    return 1 if changes and args.fail_on_change else 0


def cmd_census(args) -> int:
    from . import census

    kb = default_kb()
    res = census.run(kb, census.load(args.dbinfo))
    text = json.dumps(res, indent=2) + "\n" if args.format == "json" else census.to_markdown(res, args.dbinfo)
    _emit(text, args.output)
    return 0


def cmd_vendors(args) -> int:
    kb = default_kb()
    from .kb import norm

    q = norm(args.search) if args.search else None
    for v in sorted(kb.vendors.values(), key=lambda v: v.id):
        if q and q not in norm(" ".join([v.id, v.name] + v.aliases + v.products)):
            continue
        lists = [lid for lid, es in kb.list_entries.items() if any(e.vendor_id == v.id for e in es) and lid != "csl"]
        print(f"{v.id:14} {v.domicile or '?':3} {v.name}" + (f"  [{', '.join(lists)}]" if lists else ""))
        if args.search:
            for s in v.sources:
                print(f"{'':19}{s['url']}\n{'':19}{s['says']}")
    return 0


def cmd_rules(args) -> int:
    kb = default_kb()
    for r in kb.rules:
        print(f"{r.id:18} {','.join(r.profiles):18} from {r.effective or 'n/a':10}  {r.title}")
    return 0


def cmd_explain(args) -> int:
    kb = default_kb()
    r = next((r for r in kb.rules if r.id.lower() == args.rule.lower()), None)
    if not r:
        print(f"no rule {args.rule}; see `flightbom rules`", file=sys.stderr)
        return 2
    print(f'{r.id}: {r.title}\n\n{r.citation}\n{r.url}\n\n"{r.quote}"\n')
    print(f"Applies to: {', '.join(r.profiles)}; effective {r.effective or 'n/a'}; part categories: {', '.join(r.categories)}")
    for n in r.notes:
        print(f"\n- {n}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="flightbom", description="Parts list from drone logs, checked against U.S. drone rules.")
    ap.add_argument("--version", action="version", version=f"flightbom {__version__}")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("scan", help="scan logs and BOMs for one aircraft")
    p.add_argument("files", nargs="+", help="ULog, DataFlash .bin, .tlog, BOM .csv or CycloneDX .json")
    _common(p)
    p.set_defaults(fn=cmd_scan)

    p = sub.add_parser("live", help="query a vehicle over MAVLink (serial, UDP, TCP or SITL)")
    p.add_argument("connection", help="pymavlink connection string, e.g. udpin:0.0.0.0:14550 or /dev/ttyACM0")
    p.add_argument("--baud", type=int, default=115200)
    p.add_argument("--timeout", type=float, default=30.0)
    p.add_argument("--bom", action="append", help="add a BOM file to the live inventory")
    _common(p)
    p.set_defaults(fn=cmd_live)

    p = sub.add_parser("baseline", help="record an approved configuration from known-good logs")
    p.add_argument("files", nargs="+")
    p.add_argument("--output", "-o")
    p.set_defaults(fn=cmd_baseline)

    p = sub.add_parser("diff", help="compare logs against an approved configuration")
    p.add_argument("baseline")
    p.add_argument("files", nargs="+")
    p.add_argument("--format", "-f", choices=["text", "md", "json"], default="text")
    p.add_argument("--output", "-o")
    p.add_argument("--ignore-firmware", action="store_true", help="do not report firmware version changes")
    p.add_argument("--fail-on-change", action="store_true", help="exit 1 when anything changed")
    p.set_defaults(fn=cmd_diff)

    p = sub.add_parser("census", help="flight-controller makers across PX4 Flight Review's public logs")
    p.add_argument("dbinfo", help="dbinfo.json from https://cdn.logs.px4.io/dbinfo.json (gzip is fine)")
    p.add_argument("--format", "-f", choices=["md", "json"], default="md")
    p.add_argument("--output", "-o")
    p.set_defaults(fn=cmd_census)

    p = sub.add_parser("vendors", help="list vendors in the provenance database")
    p.add_argument("--search", "-s")
    p.set_defaults(fn=cmd_vendors)

    p = sub.add_parser("rules", help="list the rules checked")
    p.set_defaults(fn=cmd_rules)

    p = sub.add_parser("explain", help="show a rule's text and citation")
    p.add_argument("rule")
    p.set_defaults(fn=cmd_explain)
    return ap


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.fn(args)
    except (ValueError, FileNotFoundError, TimeoutError) as exc:
        print(f"flightbom: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
