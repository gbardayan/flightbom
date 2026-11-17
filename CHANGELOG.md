# Changelog

## 0.1.0 (2026-11-18)

First release.

- Readers for PX4 ULog, ArduPilot DataFlash, MAVLink tlogs and live MAVLink links, CSV BOMs and CycloneDX.
- Board identification generated from PX4 and ArduPilot sources, including PX4 hardware-revision decoding for shared Pixhawk targets.
- 17 rules: NDAA 848 (A-D, b), ASDA 1823-1825, FCC Covered List (DA 25-1086 with DA 26-22 exemptions, section 1709), section 889, section 805 / 1260H, section 154 and 10 U.S.C. 4865 batteries, OFAC SDN, BIS Entity List, Section 232 UAS tariffs.
- Reports: text, Markdown, self-contained HTML, JSON, SARIF 2.1.0, CycloneDX 1.6.
- Configuration baselines and drift detection with hashed serials.
- Census of PX4 Flight Review's public logs by flight-controller maker.
