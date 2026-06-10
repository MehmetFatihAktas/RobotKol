# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What This Project Is

RobotKOL is a single-battery multi-axis robotic arm. The control split is two-layer:

- **Windows PC host** (high level): phone IP camera processing, face tracking, manual/autonomous teleop, safety dashboard, and USB-Serial JSON command generation.
- **Teensy 4.0** (real-time, single Arduino sketch): step motor / servo PWM, AS5600 encoders via I2C mux, JSON telemetry over USB-Serial.

Hardware: 4× NEMA17 with TMC2209 UART drivers (28.4:1 planetary gearbox), 2× servos (only S1 on pin 14 enabled; S2 on pin 15 is firmware-disabled), 4× AS5600 encoders behind a PCA9548A mux on channels `1, 2, 4, 6` (gaps left intentional for solder clearance), and a phone IP camera stream processed on the PC host. The current active architecture has no ToF sensor and no external embedded Linux host.

Docs are mostly in Turkish — preserve language when editing them. The canonical references are `01_sistem_mimarisi.md` (power/control tree), `02_pin_map.md` (Teensy pins, must match firmware), `03_pc_host_teensy_protokol.md` (JSON wire protocol), `13_mekanik_olcu_FINAL.md` (physically measured zero-pose geometry — supersedes earlier `12_mekanik_olcu_formu.md`).

## Repository Layout

- `firmware/RobotKOL_Teensy/RobotKOL_Teensy.ino` — production firmware. Single `.ino` file; depends on `AccelStepper`, `TMCStepper`, `PWMServo`, `Wire`, `ArduinoJson` (install via Arduino Library Manager). Builds with Arduino IDE + Teensyduino.
- `firmware/MotorTest_1x/`, `firmware/MotorTest_1x_UART/` — bench sketches used during bring-up. Not active in production path.
- `pc_host/teensy_link.py` — `TeensyLink` class: thread-safe serial reader, line-based JSON, exposes `latest_telemetry`. **Every PC-host tool imports this.** When changing the wire format, update both this class and the firmware's `handleCommand` / `sendTelemetry`.
- `pc_host/manual_cli.py` — interactive REPL (`cmd` module) for `ping`, `scan`, `diag`, `move_deg`, `servo*`, `cal_zero`.
- `pc_host/manual_xbox_bridge_win.py` (pygame, Windows) / `pc_host/manual_xbox_bridge.py` (evdev, Linux) — Xbox controller bridges. Profiles in `pc_host/manual_profile*.json` (the `.json` variants are gitignored; commit the `.example.json` templates).
- `pc_host/safety_dashboard.py` + `pc_host/dashboard/` (HTML/CSS/JS, served from the Python process) — local web UI on `http://127.0.0.1:8790` for battery monitoring, E-STOP, park, and launching the autonomy demo as a subprocess. Reads/writes `pc_host/autonomy/config/phone_ip_teensy.example.json`.
- `pc_host/autonomy/face_tracking_demo.py` — MediaPipe face detection → proportional Teensy commands. Dry-run unless `--enable-teensy`. Three modes: `yaw_only` (J1 only), `follow_xy_size` (J1+J2+J3, IK-free proportional servoing), and a configured `pan_tilt_reach` mode driven by the example config. Analytic IK is **not** implemented — `kinematics.py` provides FK only.
- `pc_host/autonomy/kinematics.py` — numpy 4×4-transform vector-link FK for the 6-DOF chain (4 stepper joints + S1 yaw + S2 roll). Zero-pose camera lens at `(150, 140, 780)` mm pointing `+Z`. Joints have a zigzag axis pattern (J1 +Z, J2 −X, J3 +X, J4 −X). Numbers come from hand-measurement in `13_mekanik_olcu_FINAL.md`.
- `pc_host/autonomy/encoder.py` — encoder zero calibration + phase-based watchdog (compares AS5600 motor-shaft angle against expected from stepper counter modulo 360, divided by gearbox ratio). Persisted to `pc_host/autonomy/config/encoder_calibration.json`.
- `sim/` — Node.js (Three.js) 3D visualization for mechanical verification. Note: `sim/src/main.js` still uses the deprecated older geometry; if you touch it, port it to the `13_mekanik_olcu_FINAL.md` numbers.

## Common Commands (Windows is the primary dev environment)

Each workflow has its own pre-bootstrapped virtualenv directory at the repo root (`.venv-manual-win`, `.venv-autonomy-win`, `.venv-dashboard-win`). The PowerShell launchers create them on first run and `pip install` against the matching `pc_host/requirements-*.txt`. Prefer the launchers over hand-rolled `python` invocations.

```powershell
# Safety dashboard (Teensy serial UI, also opens browser)
.\start_safety_dashboard.ps1

# Manual Xbox teleop (auto-detects Teensy via VID 0x16C0 / PID 0x0483; pass COM port to override)
.\start_manual_easy.ps1                    # hardcoded COM5, easy/slow profile
.\pc_host\run_manual_xbox_win.ps1               # autodetect
.\pc_host\run_manual_xbox_win.ps1 COM5          # explicit port

# Manual CLI (terminal REPL)
.\pc_host\run_manual_cli_win.ps1

# Autonomy face tracking (phone IP camera examples)
.\start_autonomy_phone_preview.ps1         # dry-run preview
.\start_autonomy_phone_yaw.ps1             # yaw_only mode with Teensy
.\pc_host\run_face_tracking_win.ps1 --camera-url "http://PHONE_IP:8080/video" --opencv-backend ffmpeg --enable-teensy --teensy-mode follow_xy_size

# 3D mechanical sim
cd sim
npm install
node server.mjs                            # serves http://127.0.0.1:8765
node verify-render.mjs                     # headless Playwright render check; writes sim/artifacts/*.png
```

Linux equivalents (`pc_host/setup_manual_env.sh`, `pc_host/run_manual_xbox.sh`, `pc_host/run_face_tracking.sh`) exist for Linux/PC-host testing. There is no project-wide test runner; firmware is verified by uploading to a Teensy, PC-host tools by running them against real or simulated hardware.

## Wire Protocol Conventions

USB-Serial, one JSON object per `\n`-terminated line, UTF-8. PC Host → Teensy commands have a `cmd` field; Teensy → PC Host messages are either `{"ack":true,...}` responses (each command gets one) or periodic telemetry frames at 20 Hz containing `enc_deg`, `pos_steps`, `joint_deg`, `target_deg`, `en`, `moving`, `parked`, `battery_*`, `servo_*`. See `03_pc_host_teensy_protokol.md` for the full command list (`move`, `move_deg`, `servo`, `en`, `stop`, `soft_stop`, `park`, `home`, `set_pos`, `ping`, `scan_i2c`, `diag`, `enc_snapshot`, `enc_scan`, `set_current`, `battery_config`, `battery_status`, `tmc_reinit`, `tmc_status`, `enc_disable`).

When adding a new command, edit the dispatcher in `handleCommand` in the `.ino`, document it in `03_pc_host_teensy_protokol.md`, and update PC-host callers (typically `manual_cli.py`, the bridges, `safety_dashboard.py`).

## Firmware Quirks to Preserve

These choices look strange but exist for documented reasons — do not "clean them up":

- **`encoder_disabled = true` default in the firmware loop** (`RobotKOL_Teensy.ino`). Continuously polling 4 AS5600s through the PCA9548A locks up the I2C bus and starves `stepper.run()`, making motors freeze. Strategy: read encoders once in `setup()` (boot-once homing), ship the values in telemetry, let the PC host compute joint zero via `EncoderCalibration` and push it back with `{"cmd":"set_pos","j":[...]}`. The autonomy config sets `skip_encoder_watchdog: true` because the firmware cache no longer reflects real motion.
- **TMC `version()` probe before `begin()`** in `setup()`. If VMOT (15 V boost) isn't powered yet, TMC UART won't respond — defensive bring-up logs `tmc_probe ok:false` per axis and skips configuration rather than hanging. Use `{"cmd":"tmc_reinit"}` after motors are powered to retry.
- **Command timeout 500 ms** (`CMD_TIMEOUT_MS`): if no command arrives within 500 ms while motors are enabled, firmware calls `stepper.stop()`. Bridges (Xbox, autonomy) must heartbeat or the arm will brake.
- **Servo smooth-stepping**: target is set instantly, but `servoSmoothStep()` walks current toward target at 1° per `SERVO_STEP_MS` (25 ms = ~40°/s) to avoid mechanical slamming. Don't bypass.
- **Servo 2 disabled at firmware level** (`SERVO2_ENABLED = false`). The tray servo on pin 15 is mechanically suspect. Commands for `idx=2` are accepted but ignored; status reports `enabled[1]=false`. Both `manual_xbox_bridge_win.py` and `phone_ip_teensy.example.json` already set `servo_enabled[1] = false` to match.
- **Pin map authority**: `02_pin_map.md` and the `constexpr` block at the top of the `.ino` must agree. If you change either, change both.

## Hardware Constants That Must Stay in Sync

If any of these change, audit firmware + PC host + docs together:

- `MOTOR_STEPS_PER_REV = 200`, `MICROSTEPS = 16`, `GEAR_RATIO = 28.4` → `STEPS_PER_DEG = 252.44`. Hard-coded in firmware (`RobotKOL_Teensy.ino`) and again in `pc_host/autonomy/encoder.py` (`GEARBOX_RATIO_DEFAULT`).
- `ENC_CHANNELS[4] = {1, 2, 4, 6}` (PCA9548A physical channels). Referenced in firmware, scan tools, and `02_pin_map.md`.
- `RMS_CURRENT[4]`, `MAX_SPEED[4]`, `MAX_ACCEL[4]` (per-axis). Default startup currents are also duplicated in `manual_xbox_bridge_win.py`'s profile and the autonomy example configs.
- Vector-link geometry (`pc_host/autonomy/kinematics.py` `_DEFAULT_JOINTS`, `arm_geometry` block in autonomy configs, `13_mekanik_olcu_FINAL.md`). `sim/src/main.js` is **not** yet updated to this geometry.

## Other Notes

- Battery telemetry is read from Teensy A0 through a 100k/10k divider (ratio 11.0). It must be enabled at runtime with `{"cmd":"battery_config","enabled":1,...}`; the dashboard handles this. Thresholds: warn 10.8 V, critical (auto-park) 10.2 V, shutdown 10.0 V.
- The `.venv-*` directories, `pc_host/manual_profile.json`, `pc_host/autonomy/logs/`, `pc_host/autonomy/models/`, and `sim/node_modules/` are gitignored. Commit only the `.example.json` profile templates.
- Numerous `.docx`/`.pdf` thesis-report files at the repo root are deliverables — `build_final_report.py` regenerates `RobotKOL_Bitirme_Projesi_Final_Raporu.docx`. Don't refactor these into other formats.
