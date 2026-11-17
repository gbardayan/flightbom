# Examples

## Public flight logs (`flight-review/`)

Reports for real flights uploaded publicly to [PX4 Flight Review](https://logs.px4.io), generated with `--as-of 2026-11-17`. Hardware identifiers are hashed; no positions are read.

| Report | Flight Review log | Flight controller | DoD result |
|---|---|---|---|
| [siyi-n7.md](flight-review/siyi-n7.md), [html](flight-review/siyi-n7.html) | [cfc02b86](https://logs.px4.io/plot_app?log=cfc02b86-8d12-4e92-83ff-2d9b7d5fe0b0) | SIYI N7, with three SIYI DroneCAN ESCs | Blocked |
| [holybro-pixhawk-6x.md](flight-review/holybro-pixhawk-6x.md) | [87d138b3](https://logs.px4.io/plot_app?log=87d138b3-dd04-4428-b37c-84fa5cd67442) | Holybro Pixhawk 6X, identified from `ver_hw_subtype = V6X008` | Blocked |
| [cuav-x7-pro.md](flight-review/cuav-x7-pro.md) | [cff2c08e](https://logs.px4.io/plot_app?log=cff2c08e-504d-44f1-a664-f8fe527b3e58) | CUAV X7 Pro | Blocked |
| [ark-v6x.md](flight-review/ark-v6x.md) | [f2516a64](https://logs.px4.io/plot_app?log=f2516a64-94a1-4d0b-a6d0-3f772c82ccc9) | ARKV6X | No issues in the evidence (most categories not in the log) |

## Synthetic aircraft (`synthetic/`)

An ArduCopter on a Cube Orange with a SIYI ZT30 gimbal, plus a purchasing BOM (`tests/fixtures/`), in every output format:

- [report.html](synthetic/report.html), [report.md](synthetic/report.md)
- [report.sarif](synthetic/report.sarif) for GitHub code scanning
- [hbom.cdx.json](synthetic/hbom.cdx.json), a CycloneDX 1.6 hardware BOM with findings as annotations
- [approved-baseline.json](synthetic/approved-baseline.json) and [drift.md](synthetic/drift.md): the configuration-control check after a gimbal and GPS swap
