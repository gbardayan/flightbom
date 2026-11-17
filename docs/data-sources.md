# Data sources

flightbom's answers are only as good as its data, so every table says where it came from.

| Table | Source | How it is refreshed |
|---|---|---|
| PX4 board targets, hardware-revision IDs, sensor driver codes | PX4-Autopilot source tree (`boards/*/*`, `board_config.h`, `src/drivers/drv_sensor.h`) | `tools/gen_tables.py` (records the commit) |
| ArduPilot board IDs, hwdef names, peripheral node names, parameter value tables | ArduPilot source tree (`Tools/AP_Bootloader/board_types.txt`, `libraries/AP_HAL_ChibiOS/hwdef`, `@Values` docs) | `tools/gen_tables.py` (records the commit) |
| Who makes which board, how to split shared reference targets | `data/boards.yaml`, from PX4 board docs and `board_config.h` comments | by hand, with the source in a comment |
| Vendor locations | `data/vendors.yaml`, each entry with URLs and a summary of what each source says | by hand; `tests/test_kb.py` rejects entries without sources |
| Consolidated Screening List subset | International Trade Administration CSL download | `tools/snapshot_csl.py`; `--csl FILE` screens against the full list |
| Statutory lists (section 889, section 154, FCC section 1709) | the statute or regulation text | by hand, quoting the text |
| 1260H list entries | DoD notice (Federal Register 2026-11571) and the reporting sources named on each entry | by hand; verify against the official notice |
| Blue UAS items | vendor statements; DCMA's site does not allow automated access | by hand, or `--blue-list FILE` |

## Adding a vendor

1. Find a source that states where the company is based: its own contact or about page, a datasheet with an address, a government record, or an encyclopedia entry. Prefer the company's own words.
2. Add an entry to `src/flightbom/data/vendors.yaml` with `domicile`, `hq`, and `sources` (URL plus one sentence on what it says).
3. Only fill `manufacturing` when a source says where products are built.
4. Run `pytest` and `python tools/gen_docs.py`.

Hong Kong is recorded as `HK`. The country tests treat it as part of the People's Republic of China unless `--hk-separate` is given.
