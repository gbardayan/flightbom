## flightbom report

Evidence: `87d138b3-dd04-4428-b37c-84fa5cd67442.ulg` · as of 2026-11-17

| Who | Result | Blocked | Later | Review |
|---|---|---:|---:|---:|
| Selling to or flying for the Department of Defense | **Blocked** | 1 | 0 | 1 |
| Selling to or flying for civilian federal agencies | **Needs review** | 0 | 0 | 1 |
| Spending federal grant or cooperative-agreement money | **Needs review** | 0 | 0 | 1 |
| Getting new FCC equipment authorizations | **Needs review** | 0 | 0 | 2 |
| Sending EAR items to suppliers | **Needs review** | 0 | 0 | 1 |
| Importing drones or parts | **Needs review** | 0 | 0 | 1 |

### Parts

| Status | Part | Maker | Based in | Evidence |
|---|---|---|---|---|
| Blocked | Holybro Pixhawk 6X (sensor set rev 8) | Holybro | HK | `ver_hw = PX4_FMU_V6X, ver_hw_subtype = V6X008` |
| Note | PX4 v1.17.0 dev | PX4 Autopilot (Dronecode Foundation) | open source | `ver_sw_release = 17891328, ver_sw = 0aea8a65aaf95cf5278c35820a1f72fd08580375` |
| Review | Distance sensor over MAVLink | not identified | ? | `distance_sensor[0] device_id=0x940106: MAVLink, driver MAVLINK` |

### Findings

- **Blocked** · [NDAA848-A1B](https://www.law.cornell.edu/uscode/text/10/4871) · Holybro Pixhawk 6X (sensor set rev 8) [FC]: its maker, Holybro, is based in Hong Kong (part of the People's Republic of China).
- **Review** · [FCC-UAS-COVERED](https://docs.fcc.gov/public/attachments/DA-25-1086A1.pdf) · Holybro Pixhawk 6X (sensor set rev 8) [FC] is from Holybro, based in Hong Kong (part of the People's Republic of China); it is likely produced abroad. Confirm the country of production.
- **Review** · [PROVENANCE](docs/data-sources.md) · Distance sensor over MAVLink [DIST1]: its maker is not in the vendor database, so no country rule could be checked. Add the manufacturer and country of origin (a BOM row is enough).
- **Note** · [NDAA848-A1C](https://www.law.cornell.edu/uscode/text/10/4871) · PX4 v1.17.0 dev is open-source autopilot firmware (source revision 0aea8a65aaf9). Keep a record of who built this binary and from which source.
- **Note** · [SEC232-UAS](https://www.dlapiper.com/en-us/insights/publications/2026/08/two-us-drone-actions-reshape-export-controls-and-import-tariffs) · Holybro Pixhawk 6X (sensor set rev 8) [FC] from the People's Republic of China (country assumed from the maker's location): Section 232 duties of 25% to 100% may apply depending on classification.

<details><summary>Not seen in the evidence</summary>

Radios / data transmission devices (NDAA 848), Cameras (NDAA 848), Gimbals (NDAA 848), Ground control system (NDAA 848), Network connectivity / data storage (NDAA 848), Data transmission devices / communications systems (FCC critical components), Ground control stations and UAS controllers (FCC critical components), Navigation systems (FCC critical components), Batteries and battery management systems (FCC critical components), Motors (FCC critical components). Add a bill of materials to check these.

</details>

<sub>flightbom reports what the evidence shows and which rules it touches. It is not legal advice and does not certify compliance. Missing parts are not checked; see the coverage table.</sub>
