# Flight-controller census of public PX4 logs

Source: `https://cdn.logs.px4.io/dbinfo.json` (downloaded 2026-11-17). 491,466 public logs; 451,907 from real hardware (37,064 simulation logs excluded).

| Who made the flight controller | Logs | Share |
|---|---:|---:|
| Maker based in China or Hong Kong | 87,069 | 19.3% |
| Holybro target per PX4 docs (Hong Kong), clones possible | 85,295 | 18.9% |
| Maker based in the United States | 13,761 | 3.0% |
| Maker based elsewhere | 36,023 | 8.0% |
| Maker named, location not established | 9,069 | 2.0% |
| Shared Pixhawk reference target (several makers) | 178,474 | 39.5% |
| Not an upstream PX4 board (vendor fork or custom) | 42,216 | 9.3% |

## By year

| Year | Logs | China/HK | Holybro target (inferred) | U.S. | Elsewhere | Shared target | Other |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2016 | 70 | 0% | 0% | 0% | 0% | 99% | 1% |
| 2017 | 6,228 | 0% | 0% | 0% | 15% | 82% | 3% |
| 2018 | 11,664 | 0% | 0% | 0% | 16% | 83% | 1% |
| 2019 | 4,960 | 0% | 0% | 0% | 9% | 91% | 0% |
| 2020 | 3,510 | 1% | 0% | 2% | 1% | 79% | 16% |
| 2021 | 1,892 | 12% | 0% | 11% | 4% | 67% | 6% |
| 2022 | 1,623 | 4% | 1% | 16% | 10% | 61% | 7% |
| 2023 | 6,190 | 4% | 22% | 4% | 12% | 47% | 10% |
| 2024 | 113,374 | 13% | 20% | 4% | 9% | 43% | 11% |
| 2025 | 150,196 | 20% | 21% | 3% | 8% | 38% | 11% |
| 2026 | 152,200 | 27% | 19% | 2% | 7% | 30% | 14% |

## Most-flown boards

| sys_hw | Identified as | Bucket | Logs |
|---|---|---|---:|
| `PX4_FMU_V6C` | Pixhawk 6C class (FMUv6C) | Holybro target per PX4 docs (Hong Kong), clones possible | 81,026 |
| `PX4_FMU_V5` | FMUv5 (Pixhawk 4 class) | Shared Pixhawk reference target (several makers) | 61,796 |
| `PX4_FMU_V6X` | Pixhawk 6X class (FMUv6X) | Shared Pixhawk reference target (several makers) | 61,197 |
| `CUAV_X7PRO` | CUAV X7 / X7 Pro | Maker based in China or Hong Kong | 27,731 |
| `HKUST_NXT_DUAL` | HKUST NXT-Dual | Maker based in China or Hong Kong | 18,400 |
| `PX4_FMU_V3` | Pixhawk 2 class (FMUv3) | Shared Pixhawk reference target (several makers) | 18,335 |
| `CUBEPILOT_CUBEORANGEPLUS` | Cube Orange+ | Maker based elsewhere | 17,311 |
| `MICOAIR_H743_V2` | MicoAir H743 v2 | Maker based in China or Hong Kong | 14,532 |
| `CUBEPILOT_CUBEORANGE` | Cube Orange | Maker based elsewhere | 13,552 |
| `PX4FMU_V2` | Pixhawk 1 class (FMUv2) | Shared Pixhawk reference target (several makers) | 13,003 |
| `PX4_FMU_V4` | Pixracer class (FMUv4) | Shared Pixhawk reference target (several makers) | 7,221 |
| `CUAV_NORA` | CUAV Nora | Maker based in China or Hong Kong | 6,765 |
| `PX4_FMU_V2` | Pixhawk 1 class (FMUv2) | Shared Pixhawk reference target (several makers) | 4,685 |
| `MICOAIR_H743` | MicoAir H743 | Maker based in China or Hong Kong | 4,641 |
| `MODALAI_VOXL2` | ModalAI VOXL 2 | Maker based in the United States | 4,524 |
| `DRONEYEE_ZYFC_H7` | DRONEYEE_ZYFC_H7 | Not an upstream PX4 board (vendor fork or custom) | 4,406 |
| `PX4FMU_V4` | Pixracer class (FMUv4) | Shared Pixhawk reference target (several makers) | 4,308 |
| `CUAV_7_NANO` | CUAV 7-Nano | Maker based in China or Hong Kong | 4,214 |
| `HOLYBRO_KAKUTEH7` | Holybro Kakute H7 | Maker based in China or Hong Kong | 3,817 |
| `PX4_FMU_V6XRT` | Pixhawk 6X-RT (FMUv6X-RT) | Holybro target per PX4 docs (Hong Kong), clones possible | 3,216 |
| `ZEROONE_X6` | ZeroOne x6 | Maker named, location not established | 3,127 |
| `PX4_FMU_V5X` | Pixhawk 5X class (FMUv5X) | Shared Pixhawk reference target (several makers) | 3,017 |
| `ARK_FMU_V6X` | ARKV6X | Maker based in the United States | 2,869 |
| `PX4FMU_V4PRO` | Pixhawk 3 Pro (FMUv4 Pro) | Maker based elsewhere | 2,632 |
| `MATEK_H743` | Matek H743 | Maker named, location not established | 2,543 |
| `MRO_PIXRACERPRO` | mRo Pixracer Pro | Maker based in the United States | 1,884 |
| `UAT_Q100` | UAT_Q100 | Not an upstream PX4 board (vendor fork or custom) | 1,858 |
| `CODEV_DP1000_V2` | CODEV_DP1000_V2 | Not an upstream PX4 board (vendor fork or custom) | 1,814 |
| `RHINOSKY_SHEEPDOG_V1` | RHINOSKY_SHEEPDOG_V1 | Not an upstream PX4 board (vendor fork or custom) | 1,802 |
| `PX4FMU_V5` | FMUv5 class | Shared Pixhawk reference target (several makers) | 1,724 |
