# flightbom

[![ci](https://github.com/GITHUB_USER/flightbom/actions/workflows/ci.yml/badge.svg)](https://github.com/GITHUB_USER/flightbom/actions/workflows/ci.yml)

**flightbom reads a drone's own flight logs, lists the parts it actually flew with, and checks each one against the U.S. rules that restrict foreign drone hardware.**

It works with the software drone teams already run every day: PX4 and ArduPilot logs, MAVLink telemetry from QGroundControl and Mission Planner, a live MAVLink link to a vehicle or SITL, and bills of materials exported from a PLM or ERP system. Results come out as a terminal summary, a self-contained HTML report, Markdown for a pull request, SARIF for GitHub code scanning, or a CycloneDX hardware BOM.

```text
$ flightbom scan 2026-10-16-flight.ulg --profile dod
flightbom 0.1.0  as of 2026-11-17
Evidence: 2026-10-16-flight.ulg
Aircraft: PX4 multirotor  |  flight controller: SIYI N7  |  firmware: PX4 v1.17.0 alpha

  dod      Blocked  (1 blocked, 2 review)

Parts
  Blocked       autopilot      SIYI N7                              SIYI Technology (Shenzhen) Co., Ltd.   CN
  Review        firmware       PX4 v1.17.0 alpha                    PX4 Autopilot (Dronecode Foundation)   open source
  ok            esc            SIYI ESC ×3                          SIYI Technology (Shenzhen) Co., Ltd.   CN
  Review        GNSS           NMEA receiver (maker not reported)   not identified                         ?
  (+ 7 sensor chips: BMI088, ICM20689, IST8310, MS5611, RM3100)

Findings
  [Blocked] NDAA848-A1B: SIYI N7 [FC]: its maker, SIYI Technology (Shenzhen) Co., Ltd., is based in the
            People's Republic of China.
  [Review] NDAA848-A1C: PX4 v1.17.0 alpha [FW] is a vendor-modified build. Section 848 asks where
           operating software was developed; get the build's origin from the vendor.
  [Review] PROVENANCE: NMEA receiver (maker not reported) [GPS1]: its maker is not in the vendor database...

Not seen in the evidence (add a BOM to check these): NDAA 848: Radios / data transmission devices; Cameras; ...
```

That log is a real public flight from PX4 Flight Review. The full reports for it and three other public logs are in [`examples/flight-review`](examples/flight-review).

## Why

Paperwork says what was approved. The log says what flew.

Since December 2019 the Department of Defense may not buy or fly a drone whose flight controller, radio, data link, camera or gimbal was made in China, Russia, Iran or North Korea (FY2020 NDAA section 848). Since December 22, 2025 no federal agency, contractor or grant recipient may fly a drone made or assembled by a company on the Consolidated Screening List (American Security Drone Act). The same day the FCC put every foreign-produced drone and drone critical component on its Covered List. In 2026 the 1260H contracting ban took effect and Section 232 tariffs reached drone parts.

A fleet that passed review can drift out of it one field repair at a time: a replacement GPS puck, a different gimbal, a radio swapped at a trade show. The autopilot logs most of those parts at every boot. flightbom turns that record into evidence a compliance reviewer can check, and tells them exactly what the log cannot show.

## What it reads

| Evidence | Comes from | What flightbom gets out of it |
|---|---|---|
| PX4 ULog (`.ulg`) | PX4 Autopilot, Flight Review, QGroundControl log download | Board target and hardware revision resistors (`ver_hw`, `ver_hw_subtype`), MCU and board unique ID, firmware build and vendor/OEM markers, sensor drivers decoded from device IDs, DroneCAN devices with names, versions and serials (`device_information`), MAVLink components heard on each link, driver parameters |
| ArduPilot DataFlash (`.bin`) | ArduPilot, Mission Planner | APJ board ID (`VER`), boot banner, board name with MCU unique ID, u-blox receiver generation (`MON-VER`), gimbal driver announcements (SIYI, Topotek, Viewpro, MAVLink gimbals), DroneCAN node info (`CAND`), every parameter |
| MAVLink telemetry (`.tlog`) | QGroundControl, Mission Planner, MAVProxy | `AUTOPILOT_VERSION`, `CAMERA_INFORMATION`, `GIMBAL_DEVICE_INFORMATION`, `COMPONENT_INFORMATION_BASIC`, `UAVCAN_NODE_INFO`, Remote ID serial (`OPEN_DRONE_ID_BASIC_ID`), parameters |
| Live MAVLink | a vehicle on serial, UDP or TCP, or SITL | the same identity messages, requested directly (`flightbom live udpin:0.0.0.0:14550`) |
| BOM (`.csv`) or CycloneDX (`.json`) | PLM / ERP exports, KiCad, Altium | Motors, batteries, frames and payloads the autopilot never sees, plus the country-of-origin column |

Pass several files for one aircraft and they are merged: `flightbom scan flight.bin parts.csv`.

How sure flightbom is about each part is part of the output:

- **reported**: the device identified itself (a DroneCAN node name, `CAMERA_INFORMATION`, a u-blox version string, the board ID)
- **configured**: only a parameter selects a driver for it, so it may not be installed. Findings on these parts are capped at "review".
- **declared**: a BOM says so
- **inferred**: a pattern match, such as a shared Pixhawk reference target attributed using PX4's own documentation

Identification tables are generated from the autopilots' source trees ([`tools/gen_tables.py`](tools/gen_tables.py)): every PX4 board target, the hardware-revision IDs in each `board_config.h` (which is how a log from a Holybro Pixhawk 6X is told apart from a CUAV one on the shared FMUv6X target), PX4 sensor driver codes, ArduPilot's 545 board IDs, its DroneCAN peripheral node names, and the value tables of driver-selection parameters such as `MNT1_TYPE` and `GPS1_TYPE`. Each generated file records the upstream commit.

## Rules checked

| Rule | Who has to act | In force |
|---|---|---|
| FY2020 NDAA §848(a)(1)(A)-(D): aircraft, parts, operating software and data services from covered countries | DoD | Dec 20, 2019 |
| §848(b): operating equipment from a covered UAS company (DJI and others) on a DoD contract | DoD contractors | Oct 1, 2024 |
| American Security Drone Act §§1823-1825: buying, flying, or spending federal money on drones made or assembled by a CSL-listed entity | Federal agencies, contractors, grantees | Dec 22, 2023 / Dec 22, 2025 |
| FCC Covered List, DA 25-1086: foreign-produced UAS critical components; Blue UAS and Buy American exemptions to Jan 1, 2027 (DA 26-22) | Makers and importers seeking FCC authorization | Dec 22, 2025 |
| FCC Covered List, FY2025 NDAA §1709: DJI and Autel equipment | Same | Dec 22, 2025 |
| FY2019 NDAA §889: Huawei, ZTE, Hytera, Hikvision, Dahua equipment as a substantial or essential component | Federal agencies and contractors | Aug 13, 2019 |
| FY2024 NDAA §805: companies on the 1260H list (components excluded by §805(a)(3)(C)) | DoD | Jun 30, 2026 / Jun 30, 2027 |
| FY2024 NDAA §154: batteries from CATL, BYD, Envision, EVE, Gotion, Hithium | DoD | Oct 1, 2027 |
| 10 U.S.C. 4865: advanced battery cell components from foreign entities of concern | DoD | Jan 1, 2028, phased |
| OFAC SDN list | Every U.S. person | — |
| BIS Entity List | Exporters | — |
| Section 232 proclamation on UAS components | Importers | Sep 3, 2026 / Feb 9, 2027 |

Each rule quotes its operative text and links to the statute, regulation or notice: [`docs/rules.md`](docs/rules.md). Rules are evaluated as of a date (`--as-of 2027-10-02`), so the report shows what is barred now and what becomes barred later.

A few results that surprise people:

- **T-MOTOR is on two U.S. government lists.** Jiangxi Xintuo Enterprise Co. Ltd., alternate name T-MOTOR, was added to the BIS Entity List on April 11, 2024 (89 FR 25505) and is on OFAC's SDN list under the Russia program. Being on the Consolidated Screening List also makes it an American Security Drone Act covered foreign entity.
- **Hong Kong counts.** Holybro lists its headquarters in Hong Kong. flightbom treats Hong Kong as part of the PRC for the country tests; `--hk-separate` reports it on its own.
- **A U.S. company's part can still fail section 848.** The test is "manufactured in a covered foreign country *or* by an entity domiciled in one". Where a vendor has not said where it builds a part, flightbom says so instead of passing it.
- **The 1260H ban excludes components.** Section 805(a)(3)(C) says the prohibition "shall not apply with respect to components". A 1260H-listed company's LTE modem inside a drone is a note; a 1260H company's drone is a block.

## Who builds the flight controllers the PX4 community flies

PX4 Flight Review publishes metadata for every public log, including the board name PX4 writes into each ULog. flightbom classified all 491,466 public logs (451,907 from real hardware) by where the flight controller's maker is based:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="analysis/census-dark.svg">
  <img alt="Share of public PX4 logs by flight-controller maker location, 2020 to 2026. In 2026, 27% China or Hong Kong, 19% Holybro reference targets, 2% United States, 7% elsewhere, 30% shared targets, 14% not established." src="analysis/census-light.svg">
</picture>

| 2026 logs (152,200) | Share |
|---|---:|
| Maker based in China or Hong Kong, from the board name | 27% |
| Holybro reference target per PX4 docs (Hong Kong) | 19% |
| Maker based in the United States | 2% |
| Maker based elsewhere (99% CubePilot, Australia) | 7% |
| Shared Pixhawk target, maker not in the log | 30% |
| Maker or its location not established | 14% |

Nearly half of 2026's public logs came from boards made by companies based in China or Hong Kong; 2% came from U.S. makers. Public uploads are developers, researchers and hobbyists, not any particular fleet, and "based in" is headquarters, not factory. Full tables by year and board: [`analysis/census.md`](analysis/census.md). Reproduce with `flightbom census dbinfo.json`.

## Use

```bash
pip install git+https://github.com/GITHUB_USER/flightbom

flightbom scan flight.ulg                                   # terminal summary
flightbom scan 00000042.BIN parts.csv -f html -o report.html
flightbom scan flight.tlog --profile dod,fcc --fail-on blocked
flightbom live udpin:0.0.0.0:14550 --bom parts.csv          # a vehicle or SITL on the link
flightbom scan flight.ulg -f cyclonedx -o hbom.cdx.json     # hardware BOM with provenance
flightbom scan flight.ulg --csl consolidated.json           # screen against the full CSL download
flightbom explain NDAA848-A1B
```

Profiles pick the reader: `dod`, `federal`, `grant`, `fcc`, `export`, `import`, or `all` (default).

### Configuration control

```bash
flightbom baseline approved-flight.bin -o approved.json   # the configuration that was cleared
flightbom diff approved.json todays-flight.bin --fail-on-change
```

```text
3 change(s) from the baseline configuration:
  changed  Viewpro Q30TIR  [gimbal:mnt1]
           vendor_id: 'gremsy' -> 'viewpro'
  removed  org.ardupilot.ARK_GPS  [gnss:can:org.ardupilot.ark_gps]
  added    org.ardupilot.MatekL431-GPS  [gnss:can:org.ardupilot.matekl431-gps]
```

Hardware serials and MCU unique IDs are compared as SHA-256 hashes, so a swapped unit of the same model is caught without the baseline file holding serial numbers. Reports hash them too unless `--show-uids` is given.

### In CI

```yaml
- uses: GITHUB_USER/flightbom@v0.1.0
  with:
    files: hardware/bom.csv logs/acceptance-flight.ulg
    profile: dod
    fail-on: blocked
```

The action writes a Markdown summary to the job and uploads SARIF, so findings appear in the repository's code scanning alerts on the BOM line that caused them.

## How the data stays honest

- Every vendor location in [`vendors.yaml`](src/flightbom/data/vendors.yaml) cites a public source with a one-line summary of what it says ([`docs/vendors.md`](docs/vendors.md)). A test fails if one is missing.
- Unknown stays unknown. A part whose maker is not in the database, or whose maker has not said where it builds, is reported for review. It is never passed.
- Government lists come from government records: the Consolidated Screening List snapshot is generated by [`tools/snapshot_csl.py`](tools/snapshot_csl.py) with Federal Register citations; statutory lists (section 889, section 154, section 1709) quote the statute.
- Third-party reporting is labeled as such (the 1260H entries cite the reporting source and the official notice).
- The report never says "compliant". It says what the evidence shows, which categories the evidence did not cover, and what to add.

## Limitations

- Logs show the electronics that talk to the autopilot. Motors, batteries, frames, props and most payload internals need a BOM.
- Several companies build boards on the shared Pixhawk reference targets. Without `ver_hw_subtype` or a BOM, flightbom names the target and asks.
- A parameter selecting a driver is not proof the device is installed; those parts are capped at "review".
- The vendor database holds 63 companies today. Unlisted makers are reported, not guessed.
- DCMA's Blue UAS list site does not allow automated access, so the Blue UAS seed list is small; load your own export with `--blue-list`.
- This is not legal advice. Several questions (whether an open-source autopilot was "developed" in a covered country, whether one listed part makes a whole system "manufactured or assembled by" a listed entity) are legal calls; flightbom flags them as such.

## Development

```bash
pip install -e ".[dev]"
pytest                    # 53 offline tests, synthetic and real fixtures
pytest -m network         # 9 tests on real public logs, pinned by SHA-256
python tools/gen_tables.py --px4 ../PX4-Autopilot --ardupilot ../ardupilot
python tools/snapshot_csl.py consolidated.json > src/flightbom/data/lists/csl.yaml
python tools/gen_docs.py
```

Licensed under Apache-2.0. See [NOTICE](NOTICE) for third-party data.
