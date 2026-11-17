# Contributing

The most useful contributions are data with sources:

- **Vendors**: where a drone-component company is based and, if it says, where it builds. See [docs/data-sources.md](docs/data-sources.md).
- **Identification**: DroneCAN node names, status strings or MAVLink identity values your hardware reports, with a log excerpt.
- **Rules**: a statute, regulation or notice flightbom does not cover yet, with the operative text.

Code changes: `pip install -e ".[dev]"`, then `ruff check`, `ruff format`, and `pytest` must pass. Regenerate docs with `python tools/gen_docs.py` when data changes.

Please do not attach flight logs that contain positions you are not allowed to share. flightbom only needs the boot portion of a log.
