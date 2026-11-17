# Rules

Generated from `src/flightbom/data/rules.yaml` by `tools/gen_docs.py`. Rules version 2026-11-17.

Each rule names who must act on it:

- **dod**: Selling to or flying for the Department of Defense
- **federal**: Selling to or flying for civilian federal agencies
- **grant**: Spending federal grant or cooperative-agreement money
- **fcc**: Getting new FCC equipment authorizations
- **export**: Sending EAR items to suppliers
- **import**: Importing drones or parts
- **all**: anyone (sanctions apply to every U.S. person)

| Rule | Who | From | What it says |
|---|---|---|---|
| [NDAA848-A1A](#ndaa848-a1a) | dod | 2019-12-20 | DoD may not buy or fly a drone made in China, Russia, Iran or North Korea |
| [NDAA848-A1B](#ndaa848-a1b) | dod | 2019-12-20 | DoD may not buy or fly a drone with a flight controller, radio, data link, camera or gimbal from China, Russia, Iran or North Korea |
| [NDAA848-A1C](#ndaa848-a1c) | dod | 2019-12-20 | DoD may not use a ground control system or operating software developed in a covered country |
| [NDAA848-A1D](#ndaa848-a1d) | dod | 2019-12-20 | DoD may not use network connectivity or data storage run by a covered-country entity |
| [NDAA848-B](#ndaa848-b) | dod | 2024-10-01 | DoD contractors may not operate equipment from a covered UAS company on a DoD contract |
| [ASDA-1823](#asda-1823) | federal, dod | 2023-12-22 | Federal agencies may not buy drones made or assembled by an ASDA covered foreign entity |
| [ASDA-1824](#asda-1824) | federal, dod | 2025-12-22 | Federal agencies (and their contractors) may not fly drones made or assembled by an ASDA covered foreign entity |
| [ASDA-1825](#asda-1825) | grant | 2025-12-22 | No federal grant or contract money for drones made or assembled by an ASDA covered foreign entity |
| [FCC-UAS-COVERED](#fcc-uas-covered) | fcc | 2025-12-22 | Foreign-produced UAS critical components cannot get new FCC equipment authorizations |
| [FCC-1709](#fcc-1709) | fcc | 2025-12-22 | DJI and Autel communications and video equipment is on the FCC Covered List |
| [NDAA889](#ndaa889) | federal, dod, grant | 2019-08-13 | Federal agencies may not buy, and contractors may not use, Huawei, ZTE, Hytera, Hikvision or Dahua equipment as a substantial or essential component |
| [NDAA805-1260H](#ndaa805-1260h) | dod | 2026-06-30 | DoD may not contract with companies on the 1260H Chinese military companies list |
| [NDAA154-BATTERY](#ndaa154-battery) | dod | 2027-10-01 | DoD may not buy batteries produced by CATL, BYD, Envision, EVE, Gotion or Hithium |
| [USC4865-BATTERY](#usc4865-battery) | dod | 2028-01-01 | DoD advanced batteries may not contain cell components from a foreign entity of concern |
| [OFAC-SDN](#ofac-sdn) | all | — | Supplier is on OFAC's Specially Designated Nationals list |
| [EAR-ENTITY-LIST](#ear-entity-list) | export | — | Supplier is on the BIS Entity List |
| [SEC232-UAS](#sec232-uas) | import | 2026-09-03 | Imported drones and drone components may owe Section 232 duties |

## NDAA848-A1A

**DoD may not buy or fly a drone made in China, Russia, Iran or North Korea**

FY2020 NDAA sec. 848(a)(1)(A), as amended by FY2023 NDAA sec. 817 (10 U.S.C. 4871 note). [Source](https://www.law.cornell.edu/uscode/text/10/4871)

> is manufactured in a covered foreign country or by an entity domiciled in a covered foreign country

Checked against: `aircraft`. Test: `covered_country`.

## NDAA848-A1B

**DoD may not buy or fly a drone with a flight controller, radio, data link, camera or gimbal from China, Russia, Iran or North Korea**

FY2020 NDAA sec. 848(a)(1)(B), as amended by FY2023 NDAA sec. 817 (10 U.S.C. 4871 note). [Source](https://www.law.cornell.edu/uscode/text/10/4871)

> uses flight controllers, radios, data transmission devices, cameras, or gimbals manufactured in a covered foreign country or by an entity domiciled in a covered foreign country

Checked against: `flight_controller`, `companion_computer`, `data_link`, `rc_link`, `video_link`, `cellular_modem`, `camera`, `gimbal`. Test: `covered_country`.

- Both tests apply: a part from a U.S. company that is manufactured in China fails, and so does a part from a China-domiciled company built elsewhere.

## NDAA848-A1C

**DoD may not use a ground control system or operating software developed in a covered country**

FY2020 NDAA sec. 848(a)(1)(C) (10 U.S.C. 4871 note). [Source](https://www.law.cornell.edu/uscode/text/10/4871)

> uses a ground control system or operating software developed in a covered foreign country or by an entity domiciled in a covered foreign country

Checked against: `operating_software`, `ground_control`. Test: `software_origin`.

## NDAA848-A1D

**DoD may not use network connectivity or data storage run by a covered-country entity**

FY2020 NDAA sec. 848(a)(1)(D) (10 U.S.C. 4871 note). [Source](https://www.law.cornell.edu/uscode/text/10/4871)

> uses network connectivity or data storage located in or administered by an entity domiciled in a covered foreign country

Checked against: `network_service`. Test: `covered_country`.

## NDAA848-B

**DoD contractors may not operate equipment from a covered UAS company on a DoD contract**

FY2020 NDAA sec. 848(b) and (e)(3), as amended by FY2023 NDAA sec. 817. [Source](https://www.law.cornell.edu/uscode/text/10/4871)

> may not enter into a contract (or extend or renew a contract) on or after October 1, 2024, with an entity that operates ... equipment from a covered unmanned aircraft system company in the performance of a Department of Defense contract

Checked against: every part. Test: `covered_uas_company`.

- A covered UAS company is DJI (or any subsidiary or affiliate), any UAS maker on the Consolidated Screening List, or any UAS maker domiciled in, or under unmitigated foreign ownership, control or influence of, a covered country.

## ASDA-1823

**Federal agencies may not buy drones made or assembled by an ASDA covered foreign entity**

American Security Drone Act of 2023 sec. 1823 (Pub. L. 118-31, div. A, title XVIII, subtitle B); FAR 52.240-1. [Source](https://www.acquisition.gov/far/52.240-1)

> may not procure any covered unmanned aircraft system that is manufactured or assembled by a covered foreign entity, which includes associated elements related to the collection and transmission of sensitive information (consisting of communication links and the components that control the unmanned aircraft)

Checked against: `aircraft`, `flight_controller`, `companion_computer`, `data_link`, `rc_link`, `video_link`, `cellular_modem`, `ground_control`, `operating_software`. Test: `listed`.

- The FASC covered-foreign-entity list in SAM 'by statute ... includes all entities on the Consolidated Screening List' and, per SAM, no other entities at this time.

- For a single element (a radio or flight controller) the clause turns on whether the system is 'manufactured or assembled by' the listed entity; flightbom reports elements for review.

## ASDA-1824

**Federal agencies (and their contractors) may not fly drones made or assembled by an ASDA covered foreign entity**

American Security Drone Act of 2023 sec. 1824; FAR 52.240-1(b)(2). [Source](https://www.acquisition.gov/far/52.240-1)

> On or after December 22, 2025, operating a FASC-prohibited unmanned aircraft system in the performance of the contract

Checked against: `aircraft`, `flight_controller`, `companion_computer`, `data_link`, `rc_link`, `video_link`, `cellular_modem`, `ground_control`, `operating_software`. Test: `listed`.

## ASDA-1825

**No federal grant or contract money for drones made or assembled by an ASDA covered foreign entity**

American Security Drone Act of 2023 sec. 1825; FAR 52.240-1(b)(3). [Source](https://www.acquisition.gov/far/52.240-1)

> no Federal funds awarded through a contract, grant, or cooperative agreement, or otherwise made available may be used ... to procure a covered unmanned aircraft system that is manufactured or assembled by a covered foreign entity

Checked against: `aircraft`, `flight_controller`, `companion_computer`, `data_link`, `rc_link`, `video_link`, `cellular_modem`, `ground_control`, `operating_software`. Test: `listed`.

## FCC-UAS-COVERED

**Foreign-produced UAS critical components cannot get new FCC equipment authorizations**

FCC Public Notice DA 25-1086 (Dec 22, 2025); exemptions in DA 26-22 (Jan 7, 2026). [Source](https://docs.fcc.gov/public/attachments/DA-25-1086A1.pdf)

> uncrewed aircraft systems (UAS) and UAS critical components produced in a foreign country

Checked against: `flight_controller`, `companion_computer`, `data_link`, `rc_link`, `video_link`, `cellular_modem`, `ground_control`, `gnss`, `camera`, `rangefinder`, `proximity`, `optical_flow`, `airspeed`, `battery`, `motor`, `esc`, `gimbal`, `remote_id`, `adsb`, `operating_software`. Test: `foreign_produced`.

- Being on the Covered List bars new equipment authorizations. Previously authorized models can still be sold and used.

- DA 26-22 exempts, until January 1, 2027, items on DCMA's Blue UAS list and items that are Buy American 'domestic end products' (made in the U.S. with more than 65 percent domestic content). Conditional approvals are listed separately.

## FCC-1709

**DJI and Autel communications and video equipment is on the FCC Covered List**

FY2025 NDAA sec. 1709; FCC Public Notice DA 25-1086 (Dec 22, 2025). [Source](https://docs.fcc.gov/public/attachments/DA-25-1086A1.pdf)

> all communications and video surveillance equipment and services produced by DJI and Autel

Checked against: every part. Test: `listed`.

- The DA 26-22 exemptions expressly do not cover section 1709 equipment.

## NDAA889

**Federal agencies may not buy, and contractors may not use, Huawei, ZTE, Hytera, Hikvision or Dahua equipment as a substantial or essential component**

FY2019 NDAA sec. 889(a)(1)(A) and (B); FAR 52.204-25. [Source](https://www.acquisition.gov/far/52.204-25)

> prohibits the head of an executive agency on or after August 13, 2019, from procuring or obtaining ... any equipment, system, or service that uses covered telecommunications equipment or services

Checked against: every part. Test: `listed`.

- 'Substantial or essential component' means 'any component necessary for the proper function or performance of a piece of equipment, system, or service.'

- Since August 13, 2020, section 889(a)(1)(B) also bars contracts with any entity that uses such equipment, even outside the federal work.

## NDAA805-1260H

**DoD may not contract with companies on the 1260H Chinese military companies list**

FY2024 NDAA sec. 805 (Pub. L. 118-31). [Source](https://www.congress.gov/118/plaws/publ31/PLAW-118publ31.pdf)

> enter into, renew, or extend a contract for the procurement of goods, services, or technology with an entity described in paragraph (2)

Checked against: every part. Test: `listed_1260h`.

- Direct contracting with a listed entity is barred from June 30, 2026; buying goods or services that include items produced or developed by a listed entity is barred from June 30, 2027.

- Section 805(a)(3)(C): the prohibitions 'shall not apply with respect to components (as defined in section 105 of title 41, United States Code).'

- DFARS implementation was still pending in mid-2026; check current DFARS before relying on dates.

## NDAA154-BATTERY

**DoD may not buy batteries produced by CATL, BYD, Envision, EVE, Gotion or Hithium**

FY2024 NDAA sec. 154 (Pub. L. 118-31). [Source](https://www.congress.gov/118/plaws/publ31/PLAW-118publ31.pdf)

> Beginning on October 1, 2027, none of the funds authorized to be appropriated or otherwise made available for the Department of Defense may be obligated or expended to procure a battery produced by an entity specified in subsection (b).

Checked against: `battery`. Test: `listed`.

- A battery counts as produced by a listed entity if it 'assembles or manufactures the final product' or 'creates or otherwise provides a majority of the components used in the battery.' Cell makers inside a pack matter.

## USC4865-BATTERY

**DoD advanced batteries may not contain cell components from a foreign entity of concern**

10 U.S.C. 4865 (added by FY2026 NDAA sec. 842, Pub. L. 119-60). [Source](https://www.law.cornell.edu/uscode/text/10/4865)

> functional cell components and technology, whether as end items or embedded within warfighting and support systems

Checked against: `battery`. Test: `battery_feoc`.

- Phased in: new acquisition programs from January 1, 2028; standard batteries from January 1, 2029; existing programs from January 30, 2031.

## OFAC-SDN

**Supplier is on OFAC's Specially Designated Nationals list**

OFAC SDN list (31 CFR Chapter V); program shown on the listing. [Source](https://home.treasury.gov/policy-issues/financial-sanctions/specially-designated-nationals-and-blocked-persons-list-sdn-human-readable-lists)

> Specially Designated Nationals and Blocked Persons List

Checked against: every part. Test: `listed`.

- U.S. persons are generally prohibited from dealing in property or interests in property of blocked persons. Buying through a distributor does not by itself remove the issue. Get sanctions counsel.

## EAR-ENTITY-LIST

**Supplier is on the BIS Entity List**

EAR Part 744, Supplement No. 4 (Entity List). [Source](https://www.bis.gov/regulations/ear/744#supplement-4-744)

> Entity List

Checked against: every part. Test: `listed`.

- An Entity List listing requires a license to send that party items subject to the EAR (returns for repair, technical data, replacement parts). It does not by itself bar buying from it, but it makes the vendor an ASDA covered foreign entity through the CSL.

## SEC232-UAS

**Imported drones and drone components may owe Section 232 duties**

Proclamation 'Adjusting Imports of Unmanned Aircraft Systems Components into the United States' (Aug 13, 2026), Trade Expansion Act of 1962 sec. 232. [Source](https://www.dlapiper.com/en-us/insights/publications/2026/08/two-us-drone-actions-reshape-export-controls-and-import-tariffs)

> 100% on UAS over 25 kg maximum takeoff weight, UAS with thermal imagers, docking stations, and certain Annex I components ... 25% on UAS of 25 kg or less

Checked against: `aircraft`, `flight_controller`, `companion_computer`, `data_link`, `rc_link`, `video_link`, `cellular_modem`, `ground_control`, `gnss`, `camera`, `rangefinder`, `proximity`, `optical_flow`, `airspeed`, `battery`, `motor`, `esc`, `gimbal`, `remote_id`, `adsb`, `operating_software`. Test: `tariff_origin`.

- Annex I and II apply from September 3, 2026; Annex III components (25%) from February 9, 2027. Partner-country goods are capped at 15% (UK 10%) when the importer certifies substantially all critical components are U.S. or partner origin.

- Whether a part is covered depends on its tariff classification and the annexes; this is an exposure flag, not a duty calculation.
