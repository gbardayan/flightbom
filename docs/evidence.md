# Evidence levels

Every part flightbom lists carries the evidence that put it there and one of four confidence levels.

| Level | Meaning | Example |
|---|---|---|
| reported | The device identified itself, or a driver produced data from it. | DroneCAN node `org.ardupilot.ARK_GPS`; `CAMERA_INFORMATION` from component 100; `u-blox ZED-F9P 1 HW: 00190000`; PX4 `ver_hw = CUAV_X7PRO`; a sensor device ID decoded to the `ICM42688P` driver |
| configured | Only a parameter selects a driver for it. The device may not be connected. | `MNT1_TYPE = 8` selects the SIYI gimbal driver |
| declared | A bill of materials or a CycloneDX file lists it. | a BOM row `T-MOTOR, MN501-S, qty 4, China` |
| inferred | A pattern match. | `PX4_FMU_V6C` attributed to Holybro because PX4's docs list only Holybro boards on that target |

Rules treat the levels differently in one place: a finding on a **configured** part is capped at *review*, with the message "If this part is installed (only a parameter selects it)", because a driver setting is not proof of hardware.

## What logs can and cannot show

Logs record what talks to the autopilot: the flight controller itself, GNSS receivers, DroneCAN peripherals, MAVLink cameras, gimbals and Remote ID modules, rangefinders, and sometimes ESCs. They do not record motors, batteries (beyond a smart battery's CAN node), frames, propellers or the internals of a payload. The report's coverage table lists every category each law names and marks the ones the evidence did not reach, so a clean result on a partial picture is never mistaken for a clean aircraft.

## Identifiers and privacy

MCU unique IDs (`sys_uuid`, ArduPilot's boot-time board ID line), DroneCAN hardware IDs and device serial numbers are kept so configuration drift can be detected, but every report and baseline stores them as the first 16 hex characters of a SHA-256 hash. `--show-uids` adds the raw values to JSON output for internal use. flightbom never reads GPS positions or flight paths.
