# Test fixtures

- `px4/drotek_pixhawk3pro.ulg`, `px4/cubeorange_vtol.ulg`: real PX4 logs from the [pyulog](https://github.com/PX4/pyulog) test data (BSD 3-Clause).
- `ardupilot_*.bin`, `copter_siyi.tlog`, `bom_example.csv`: synthetic, written by `make_fixtures.py` using ArduPilot's DataFlash message formats and status strings and MAVLink's message definitions. Serial numbers and hashes are invented.

Real logs downloaded at test time (`pytest -m network`) are listed with their SHA-256 in `../test_public_logs.py`.
