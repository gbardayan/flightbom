## flightbom report

Evidence: `cff2c08e-504d-44f1-a664-f8fe527b3e58.ulg` · as of 2026-11-17

| Who | Result | Blocked | Later | Review |
|---|---|---:|---:|---:|
| Selling to or flying for the Department of Defense | **Blocked** | 1 | 0 | 0 |
| Selling to or flying for civilian federal agencies | **No issues in the evidence** | 0 | 0 | 0 |
| Spending federal grant or cooperative-agreement money | **No issues in the evidence** | 0 | 0 | 0 |
| Getting new FCC equipment authorizations | **Needs review** | 0 | 0 | 1 |
| Sending EAR items to suppliers | **No issues in the evidence** | 0 | 0 | 0 |
| Importing drones or parts | **No issues in the evidence** | 0 | 0 | 0 |

### Parts

| Status | Part | Maker | Based in | Evidence |
|---|---|---|---|---|
| Blocked | CUAV X7 / X7 Pro | CUAV Tech Inc., Ltd. | CN | `ver_hw = CUAV_X7PRO` |
| Note | PX4 v1.17.0 | PX4 Autopilot (Dronecode Foundation) | open source | `ver_sw_release = 17891583, ver_sw = d6f12ad1c4f70ad3230afd7d86e971421e02fef4` |

### Findings

- **Blocked** · [NDAA848-A1B](https://www.law.cornell.edu/uscode/text/10/4871) · CUAV X7 / X7 Pro [FC]: its maker, CUAV Tech Inc., Ltd., is based in the People's Republic of China.
- **Review** · [FCC-UAS-COVERED](https://docs.fcc.gov/public/attachments/DA-25-1086A1.pdf) · CUAV X7 / X7 Pro [FC] is from CUAV Tech Inc., Ltd., based in the People's Republic of China; it is likely produced abroad. Confirm the country of production.
- **Note** · [NDAA848-A1C](https://www.law.cornell.edu/uscode/text/10/4871) · PX4 v1.17.0 is open-source autopilot firmware (source revision d6f12ad1c4f7). Keep a record of who built this binary and from which source.
- **Note** · [SEC232-UAS](https://www.dlapiper.com/en-us/insights/publications/2026/08/two-us-drone-actions-reshape-export-controls-and-import-tariffs) · CUAV X7 / X7 Pro [FC] from the People's Republic of China (country assumed from the maker's location): Section 232 duties of 25% to 100% may apply depending on classification.

<details><summary>Not seen in the evidence</summary>

Radios / data transmission devices (NDAA 848), Cameras (NDAA 848), Gimbals (NDAA 848), Ground control system (NDAA 848), Network connectivity / data storage (NDAA 848), Data transmission devices / communications systems (FCC critical components), Ground control stations and UAS controllers (FCC critical components), Navigation systems (FCC critical components), Sensors and cameras (FCC critical components), Batteries and battery management systems (FCC critical components), Motors (FCC critical components). Add a bill of materials to check these.

</details>

<sub>flightbom reports what the evidence shows and which rules it touches. It is not legal advice and does not certify compliance. Missing parts are not checked; see the coverage table.</sub>
