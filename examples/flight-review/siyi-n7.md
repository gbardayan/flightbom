## flightbom report

Evidence: `cfc02b86-8d12-4e92-83ff-2d9b7d5fe0b0.ulg` · as of 2026-11-17

| Who | Result | Blocked | Later | Review |
|---|---|---:|---:|---:|
| Selling to or flying for the Department of Defense | **Blocked** | 1 | 0 | 2 |
| Selling to or flying for civilian federal agencies | **Needs review** | 0 | 0 | 1 |
| Spending federal grant or cooperative-agreement money | **Needs review** | 0 | 0 | 1 |
| Getting new FCC equipment authorizations | **Needs review** | 0 | 0 | 3 |
| Sending EAR items to suppliers | **Needs review** | 0 | 0 | 1 |
| Importing drones or parts | **Needs review** | 0 | 0 | 1 |

### Parts

| Status | Part | Maker | Based in | Evidence |
|---|---|---|---|---|
| Blocked | SIYI N7 | SIYI Technology (Shenzhen) Co., Ltd. | CN | `ver_hw = SIYI_N7, ver_hw_subtype = VD000000` |
| Review | PX4 v1.17.0 alpha | PX4 Autopilot (Dronecode Foundation) | open source | `ver_sw_release = 17891392, ver_sw = 710adefb4ce88fcc5471f4e6bf37935519c5d719` |
| Review | SIYI ESC | SIYI Technology (Shenzhen) Co., Ltd. | CN | `device_type=2 name='SIYI ESC' fw=2.7.0 hw=3.0` |
| Review | NMEA receiver (maker not reported) | not identified | ? | `sensor_gps[0] device_id=0xab0015: serial, driver NMEA` |

### Findings

- **Blocked** · [NDAA848-A1B](https://www.law.cornell.edu/uscode/text/10/4871) · SIYI N7 [FC]: its maker, SIYI Technology (Shenzhen) Co., Ltd., is based in the People's Republic of China.
- **Review** · [FCC-UAS-COVERED](https://docs.fcc.gov/public/attachments/DA-25-1086A1.pdf) · SIYI ESC is from SIYI Technology (Shenzhen) Co., Ltd., based in the People's Republic of China; it is likely produced abroad. Confirm the country of production.
- **Review** · [FCC-UAS-COVERED](https://docs.fcc.gov/public/attachments/DA-25-1086A1.pdf) · SIYI N7 [FC] is from SIYI Technology (Shenzhen) Co., Ltd., based in the People's Republic of China; it is likely produced abroad. Confirm the country of production.
- **Review** · [NDAA848-A1C](https://www.law.cornell.edu/uscode/text/10/4871) · PX4 v1.17.0 alpha [FW] is a vendor-modified build. Section 848 asks where operating software was developed; get the build's origin from the vendor.
- **Review** · [PROVENANCE](docs/data-sources.md) · NMEA receiver (maker not reported) [GPS1]: its maker is not in the vendor database, so no country rule could be checked. Add the manufacturer and country of origin (a BOM row is enough).
- **Note** · [SEC232-UAS](https://www.dlapiper.com/en-us/insights/publications/2026/08/two-us-drone-actions-reshape-export-controls-and-import-tariffs) · SIYI ESC from the People's Republic of China (country assumed from the maker's location): Section 232 duties of 25% to 100% may apply depending on classification.
- **Note** · [SEC232-UAS](https://www.dlapiper.com/en-us/insights/publications/2026/08/two-us-drone-actions-reshape-export-controls-and-import-tariffs) · SIYI N7 [FC] from the People's Republic of China (country assumed from the maker's location): Section 232 duties of 25% to 100% may apply depending on classification.

<details><summary>Not seen in the evidence</summary>

Radios / data transmission devices (NDAA 848), Cameras (NDAA 848), Gimbals (NDAA 848), Ground control system (NDAA 848), Network connectivity / data storage (NDAA 848), Data transmission devices / communications systems (FCC critical components), Ground control stations and UAS controllers (FCC critical components), Sensors and cameras (FCC critical components), Batteries and battery management systems (FCC critical components). Add a bill of materials to check these.

</details>

<sub>flightbom reports what the evidence shows and which rules it touches. It is not legal advice and does not certify compliance. Missing parts are not checked; see the coverage table.</sub>
