## flightbom report

Evidence: `ardupilot_siyi.bin`, `bom_example.csv` · as of 2026-11-17

| Who | Result | Blocked | Later | Review |
|---|---|---:|---:|---:|
| Selling to or flying for the Department of Defense | **Blocked** | 3 | 2 | 8 |
| Selling to or flying for civilian federal agencies | **Blocked** | 1 | 0 | 4 |
| Spending federal grant or cooperative-agreement money | **Blocked** | 1 | 0 | 3 |
| Getting new FCC equipment authorizations | **Blocked** | 5 | 0 | 8 |
| Sending EAR items to suppliers | **Blocked** | 1 | 0 | 4 |
| Importing drones or parts | **Blocked** | 1 | 0 | 2 |

### Parts

| Status | Part | Maker | Based in | Evidence |
|---|---|---|---|---|
| Review | CubeOrange | CubePilot Pty Ltd | AU | `APJ=140 BT=3 FWS='ArduCopter V4.6.2 (a1b2c3d4)'` |
| Note | ArduCopter V4.6.2 | ArduPilot | open source | `APJ=140 BT=3 FWS='ArduCopter V4.6.2 (a1b2c3d4)'` |
| Blocked | SIYI ZT30 | SIYI Technology (Shenzhen) Co., Ltd. | CN | `"Mount: Siyi ZT30"` |
| Review | org.ardupilot.MatekL431-Periph | Matek Systems | ? | `node 125 'org.ardupilot.MatekL431-Periph' hw 1.0 sw 2e4c1a9f` |
| Review | Unicore GNSS receiver (UnicoreNMEA driver) | Unicore Communications, Inc. | CN | `GPS1_TYPE = 24 (UnicoreNMEA)` |
| Review | Benewake rangefinder (BenewakeTFmini-Serial driver) | Benewake (Beijing) Co., Ltd. | CN | `RNGFND1_TYPE = 20 (BenewakeTFmini-Serial)` |
| Review | DJI video link (DJI FPV driver) | SZ DJI Technology Co., Ltd. | CN | `SERIAL6_PROTOCOL = 33 (DJI FPV)` |
| Blocked | T-MOTOR MN501-S KV340 | Jiangxi Xintuo Enterprise Co. Ltd. (T-MOTOR) | origin CN (BOM) | `Item=1; Description=Brushless motor 340KV; Manufacturer=T-MOTOR; MPN=MN501-S KV3` |
| Blocked | Hobbywing XRotor X8 FOC | Shenzhen HOBBYWING Technology Co., Ltd. | origin CN (BOM) | `Item=2; Description=ESC 40A, CAN; Manufacturer=Hobbywing; MPN=XRotor X8 FOC; Qty` |
| Blocked | EVE Energy INR21700-50E | EVE Energy Co., Ltd. | origin CN (BOM) | `Item=3; Description=Battery pack 12S 22Ah (cells: EVE INR21700-50E); Manufacture` |
| Note | Doodle Labs Helix Mesh Rider | Doodle Labs | origin SG (BOM) | `Item=4; Description=Mesh radio, 2.4 GHz; Manufacturer=Doodle Labs; MPN=Helix Mes` |
| Blocked | Quectel EG25-G | Quectel Wireless Solutions Co., Ltd. | origin CN (BOM) | `Item=5; Description=LTE modem; Manufacturer=Quectel; MPN=EG25-G; Qty=1; Country ` |
| Review | Teledyne FLIR Boson 640 | Teledyne FLIR | origin US (BOM) | `Item=6; Description=Thermal camera core; Manufacturer=Teledyne FLIR; MPN=Boson 6` |
| ok | Generic P18x6.1 | Generic | ? | `Item=7; Description=Propeller 18x6.1 CF; Manufacturer=Generic; MPN=P18x6.1; Qty=` |

### Findings

- **Blocked** · [FCC-UAS-COVERED](https://docs.fcc.gov/public/attachments/DA-25-1086A1.pdf) · EVE Energy INR21700-50E is produced in the People's Republic of China. A new FCC equipment authorization for it, or for a drone that includes it, is barred unless DoW or DHS grants an approval.
- **Blocked** · [FCC-UAS-COVERED](https://docs.fcc.gov/public/attachments/DA-25-1086A1.pdf) · Quectel EG25-G is produced in the People's Republic of China. A new FCC equipment authorization for it, or for a drone that includes it, is barred unless DoW or DHS grants an approval.
- **Blocked** · [FCC-UAS-COVERED](https://docs.fcc.gov/public/attachments/DA-25-1086A1.pdf) · Hobbywing XRotor X8 FOC is produced in the People's Republic of China. A new FCC equipment authorization for it, or for a drone that includes it, is barred unless DoW or DHS grants an approval.
- **Blocked** · [FCC-UAS-COVERED](https://docs.fcc.gov/public/attachments/DA-25-1086A1.pdf) · T-MOTOR MN501-S KV340 is produced in the People's Republic of China. A new FCC equipment authorization for it, or for a drone that includes it, is barred unless DoW or DHS grants an approval.
- **Blocked** · [NDAA848-A1B](https://www.law.cornell.edu/uscode/text/10/4871) · Quectel EG25-G: the BOM gives its country of origin as the People's Republic of China; its maker, Quectel Wireless Solutions Co., Ltd., is based in the People's Republic of China (inferred from the company's listing on the DoD section 1260H list of Chinese military companies).
- **Blocked** · [NDAA848-A1B](https://www.law.cornell.edu/uscode/text/10/4871) · SIYI ZT30 [MNT1]: its maker, SIYI Technology (Shenzhen) Co., Ltd., is based in the People's Republic of China.
- **Blocked** · [OFAC-SDN](https://home.treasury.gov/policy-issues/financial-sanctions/specially-designated-nationals-and-blocked-persons-list-sdn-human-readable-lists) · T-MOTOR MN501-S KV340 is made by Jiangxi Xintuo Enterprise Co. Ltd. (T-MOTOR), which appears on the OFAC Specially Designated Nationals (via CSL snapshot): JIANGXI XINTUO ENTERPRISE CO LTD (Specially Designated Nationals (SDN)).
- **Blocked later** · [NDAA154-BATTERY](https://www.congress.gov/118/plaws/publ31/PLAW-118publ31.pdf) · From 2027-10-01: EVE Energy INR21700-50E is made by EVE Energy Co., Ltd., which appears on the FY2024 NDAA section 154 battery makers: EVE Energy Company, Limited.
- **Blocked later** · [USC4865-BATTERY](https://www.law.cornell.edu/uscode/text/10/4865) · EVE Energy INR21700-50E comes from EVE Energy Co., Ltd.. DoD advanced batteries may not use cell components from a foreign entity of concern (new programs from 2028-01-01, standard batteries from 2029-01-01, existing programs from 2031-01-30).
- **Review** · [ASDA-1823](https://www.acquisition.gov/far/52.240-1) · DJI video link (DJI FPV driver) [SERIAL6] is made by SZ DJI Technology Co., Ltd., which appears on the Consolidated Screening List (snapshot): DJI (Entity List (EL), 85 FR 83420; 86 FR 29193, listed 2020-12-18); SZ DJI Technology Co., Ltd. (Non-SDN Chinese Military-Industrial Complex Companies List (CMIC)). The prohibition reaches drones 'manufactured or assembled by' a covered foreign entity, including the communication links and control components; whether this part makes the whole system covered needs a legal call.
- **Review** · [ASDA-1824](https://www.acquisition.gov/far/52.240-1) · DJI video link (DJI FPV driver) [SERIAL6] is made by SZ DJI Technology Co., Ltd., which appears on the Consolidated Screening List (snapshot): DJI (Entity List (EL), 85 FR 83420; 86 FR 29193, listed 2020-12-18); SZ DJI Technology Co., Ltd. (Non-SDN Chinese Military-Industrial Complex Companies List (CMIC)). The prohibition reaches drones 'manufactured or assembled by' a covered foreign entity, including the communication links and control components; whether this part makes the whole system covered needs a legal call.
- **Review** · [ASDA-1825](https://www.acquisition.gov/far/52.240-1) · DJI video link (DJI FPV driver) [SERIAL6] is made by SZ DJI Technology Co., Ltd., which appears on the Consolidated Screening List (snapshot): DJI (Entity List (EL), 85 FR 83420; 86 FR 29193, listed 2020-12-18); SZ DJI Technology Co., Ltd. (Non-SDN Chinese Military-Industrial Complex Companies List (CMIC)). The prohibition reaches drones 'manufactured or assembled by' a covered foreign entity, including the communication links and control components; whether this part makes the whole system covered needs a legal call.
- **Review** · [EAR-ENTITY-LIST](https://www.bis.gov/regulations/ear/744#supplement-4-744) · T-MOTOR MN501-S KV340 is made by Jiangxi Xintuo Enterprise Co. Ltd. (T-MOTOR), which appears on the BIS Entity List (via CSL snapshot): Jiangxi Xintuo Enterprise Co. Ltd. (Entity List (EL), 89 FR 25505, listed 2024-04-11).
- **Review** · [EAR-ENTITY-LIST](https://www.bis.gov/regulations/ear/744#supplement-4-744) · DJI video link (DJI FPV driver) [SERIAL6] is made by SZ DJI Technology Co., Ltd., which appears on the BIS Entity List (via CSL snapshot): DJI (Entity List (EL), 85 FR 83420; 86 FR 29193, listed 2020-12-18).
- **Review** · [FCC-1709](https://docs.fcc.gov/public/attachments/DA-25-1086A1.pdf) · If this part is installed (only a parameter selects it): DJI video link (DJI FPV driver) [SERIAL6] is made by SZ DJI Technology Co., Ltd., which appears on the FCC Covered List entry for DJI and Autel equipment (FY2025 NDAA section 1709): All communications and video surveillance equipment and services produced by DJI.
- **Review** · [FCC-UAS-COVERED](https://docs.fcc.gov/public/attachments/DA-25-1086A1.pdf) · CubeOrange [FC] is from CubePilot Pty Ltd, based in Australia; it is likely produced abroad. Confirm the country of production.
- **Review** · [FCC-UAS-COVERED](https://docs.fcc.gov/public/attachments/DA-25-1086A1.pdf) · SIYI ZT30 [MNT1] is from SIYI Technology (Shenzhen) Co., Ltd., based in the People's Republic of China; it is likely produced abroad. Confirm the country of production.
- **Review** · [FCC-UAS-COVERED](https://docs.fcc.gov/public/attachments/DA-25-1086A1.pdf) · Unicore GNSS receiver (UnicoreNMEA driver) [GPS1] is from Unicore Communications, Inc., based in the People's Republic of China; it is likely produced abroad. Confirm the country of production.
- **Review** · [FCC-UAS-COVERED](https://docs.fcc.gov/public/attachments/DA-25-1086A1.pdf) · Benewake rangefinder (BenewakeTFmini-Serial driver) [RNGFND1] is from Benewake (Beijing) Co., Ltd., based in the People's Republic of China; it is likely produced abroad. Confirm the country of production.
- **Review** · [FCC-UAS-COVERED](https://docs.fcc.gov/public/attachments/DA-25-1086A1.pdf) · DJI video link (DJI FPV driver) [SERIAL6] is from SZ DJI Technology Co., Ltd., based in the People's Republic of China; it is likely produced abroad. Confirm the country of production.
- **Review** · [NDAA848-A1B](https://www.law.cornell.edu/uscode/text/10/4871) · CubeOrange [FC] is made by CubePilot Pty Ltd (Australia). Where this part is manufactured is not established; the rule also covers parts built in a covered country by a company based elsewhere. Get a country-of-origin statement.
- **Review** · [NDAA848-A1B](https://www.law.cornell.edu/uscode/text/10/4871) · If this part is installed (only a parameter selects it): DJI video link (DJI FPV driver) [SERIAL6]: its maker, SZ DJI Technology Co., Ltd., is based in the People's Republic of China.
- **Review** · [NDAA848-B](https://www.law.cornell.edu/uscode/text/10/4871) · Jiangxi Xintuo Enterprise Co. Ltd. (T-MOTOR) is on the Consolidated Screening List. If it 'produces or provides unmanned aircraft systems', it is a covered UAS company and contractors may not operate its equipment on DoD work.
- **Review** · [NDAA848-B](https://www.law.cornell.edu/uscode/text/10/4871) · If this part is installed (only a parameter selects it): DJI video link (DJI FPV driver) [SERIAL6] is DJI equipment. DJI is named as a covered UAS company; contractors may not operate it in the performance of a DoD contract.
- **Review** · [PROVENANCE](docs/data-sources.md) · Teledyne FLIR Boson 640: 'Teledyne FLIR' is not in the vendor database, so no country rule could be checked. Add the manufacturer and country of origin (a BOM row is enough).
- **Review** · [PROVENANCE](docs/data-sources.md) · org.ardupilot.MatekL431-Periph is made by Matek Systems, but where the company is based is not established in the vendor database, so country rules could not be checked.
- **Note** · [EVIDENCE](docs/evidence.md) · Unicore GNSS receiver (UnicoreNMEA driver) [GPS1] is selected in the parameters; the log does not show the device answering. Confirm it is installed.
- **Note** · [EVIDENCE](docs/evidence.md) · Benewake rangefinder (BenewakeTFmini-Serial driver) [RNGFND1] is selected in the parameters; the log does not show the device answering. Confirm it is installed.
- **Note** · [EVIDENCE](docs/evidence.md) · DJI video link (DJI FPV driver) [SERIAL6] is selected in the parameters; the log does not show the device answering. Confirm it is installed.
- **Note** · [FCC-UAS-COVERED](https://docs.fcc.gov/public/attachments/DA-25-1086A1.pdf) · Doodle Labs Helix Mesh Rider matches a Blue UAS list item (Helix Mesh Rider Radio); exempt from the Covered List entry until 2027-01-01.
- **Note** · [NDAA805-1260H](https://www.congress.gov/118/plaws/publ31/PLAW-118publ31.pdf) · EVE Energy INR21700-50E is made by EVE Energy Co., Ltd., which is reported on the 1260H list. Section 805 excludes components (41 U.S.C. 105), so a part inside a drone is not itself barred, but DoD may not buy from EVE Energy Co., Ltd. directly.
- **Note** · [NDAA805-1260H](https://www.congress.gov/118/plaws/publ31/PLAW-118publ31.pdf) · Quectel EG25-G is made by Quectel Wireless Solutions Co., Ltd., which is reported on the 1260H list. Section 805 excludes components (41 U.S.C. 105), so a part inside a drone is not itself barred, but DoD may not buy from Quectel Wireless Solutions Co., Ltd. directly.
- **Note** · [NDAA805-1260H](https://www.congress.gov/118/plaws/publ31/PLAW-118publ31.pdf) · DJI video link (DJI FPV driver) [SERIAL6] is made by SZ DJI Technology Co., Ltd., which is reported on the 1260H list. Section 805 excludes components (41 U.S.C. 105), so a part inside a drone is not itself barred, but DoD may not buy from SZ DJI Technology Co., Ltd. directly.
- **Note** · [NDAA848-A1C](https://www.law.cornell.edu/uscode/text/10/4871) · ArduCopter V4.6.2 is open-source autopilot firmware (source revision a1b2c3d4). Keep a record of who built this binary and from which source.
- **Note** · [SEC232-UAS](https://www.dlapiper.com/en-us/insights/publications/2026/08/two-us-drone-actions-reshape-export-controls-and-import-tariffs) · EVE Energy INR21700-50E from the People's Republic of China: Section 232 duties of 25% to 100% may apply depending on classification.
- **Note** · [SEC232-UAS](https://www.dlapiper.com/en-us/insights/publications/2026/08/two-us-drone-actions-reshape-export-controls-and-import-tariffs) · Quectel EG25-G from the People's Republic of China: Section 232 duties of 25% to 100% may apply depending on classification.
- **Note** · [SEC232-UAS](https://www.dlapiper.com/en-us/insights/publications/2026/08/two-us-drone-actions-reshape-export-controls-and-import-tariffs) · Doodle Labs Helix Mesh Rider from Singapore: Section 232 duties of 25% to 100% may apply depending on classification.
- **Note** · [SEC232-UAS](https://www.dlapiper.com/en-us/insights/publications/2026/08/two-us-drone-actions-reshape-export-controls-and-import-tariffs) · Hobbywing XRotor X8 FOC from the People's Republic of China: Section 232 duties of 25% to 100% may apply depending on classification.
- **Note** · [SEC232-UAS](https://www.dlapiper.com/en-us/insights/publications/2026/08/two-us-drone-actions-reshape-export-controls-and-import-tariffs) · CubeOrange [FC] from Australia (country assumed from the maker's location): Section 232 duties of 25% to 100% may apply depending on classification.
- **Note** · [SEC232-UAS](https://www.dlapiper.com/en-us/insights/publications/2026/08/two-us-drone-actions-reshape-export-controls-and-import-tariffs) · SIYI ZT30 [MNT1] from the People's Republic of China (country assumed from the maker's location): Section 232 duties of 25% to 100% may apply depending on classification.
- **Note** · [SEC232-UAS](https://www.dlapiper.com/en-us/insights/publications/2026/08/two-us-drone-actions-reshape-export-controls-and-import-tariffs) · Unicore GNSS receiver (UnicoreNMEA driver) [GPS1] from the People's Republic of China (country assumed from the maker's location): Section 232 duties of 25% to 100% may apply depending on classification.
- **Note** · [SEC232-UAS](https://www.dlapiper.com/en-us/insights/publications/2026/08/two-us-drone-actions-reshape-export-controls-and-import-tariffs) · T-MOTOR MN501-S KV340 from the People's Republic of China: Section 232 duties of 25% to 100% may apply depending on classification.
- **Note** · [SEC232-UAS](https://www.dlapiper.com/en-us/insights/publications/2026/08/two-us-drone-actions-reshape-export-controls-and-import-tariffs) · Benewake rangefinder (BenewakeTFmini-Serial driver) [RNGFND1] from the People's Republic of China (country assumed from the maker's location): Section 232 duties of 25% to 100% may apply depending on classification.
- **Note** · [SEC232-UAS](https://www.dlapiper.com/en-us/insights/publications/2026/08/two-us-drone-actions-reshape-export-controls-and-import-tariffs) · DJI video link (DJI FPV driver) [SERIAL6] from the People's Republic of China (country assumed from the maker's location): Section 232 duties of 25% to 100% may apply depending on classification.

<details><summary>Not seen in the evidence</summary>

Ground control system (NDAA 848), Network connectivity / data storage (NDAA 848), Ground control stations and UAS controllers (FCC critical components). Add a bill of materials to check these.

</details>

<sub>flightbom reports what the evidence shows and which rules it touches. It is not legal advice and does not certify compliance. Missing parts are not checked; see the coverage table.</sub>
