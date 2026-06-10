from __future__ import annotations

import argparse
import json
import sys
import threading
import time
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
PC_HOST = HERE.parent
if str(PC_HOST) not in sys.path:
    sys.path.insert(0, str(PC_HOST))

from core.comm.teensy_link import TeensyLink  # noqa: E402
from core.encoder import (  # noqa: E402
    DEFAULT_CALIBRATION_PATH,
    EncoderCalibration,
    joint_deg_from_motor_enc,
)


JOINTS = [
    {
        "idx": 0,
        "name": "J1 base yaw",
        "delta": 3.0,
        "speed": 1.0,
        "accel": 1.5,
        "expected_plus": "Tell me: kullanicinin sagina / kullanicinin soluna / hareket yok",
    },
    {
        "idx": 1,
        "name": "J2 shoulder pitch",
        "delta": 1.2,
        "speed": 0.6,
        "accel": 0.8,
        "expected_plus": "Tell me: kullaniciya dogru / kullanicidan uzaga / saga / sola / hareket yok",
    },
    {
        "idx": 2,
        "name": "J3 elbow pitch",
        "delta": 1.0,
        "speed": 0.45,
        "accel": 0.6,
        "expected_plus": "Tell me: kullaniciya dogru / kullanicidan uzaga / saga / sola / hareket yok",
    },
    {
        "idx": 3,
        "name": "J4 wrist pitch",
        "delta": 1.2,
        "speed": 0.6,
        "accel": 0.8,
        "expected_plus": "Tell me: kullaniciya dogru / kullanicidan uzaga / saga / sola / hareket yok",
    },
]

OUT_PATH = PC_HOST / "config" / "autonomy" / "joint_direction_observations.json"


class KeepAlive:
    def __init__(self, link: TeensyLink, period_s: float = 0.2):
        self.link = link
        self.period_s = period_s
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        self._thread.join(timeout=1.0)

    def _run(self) -> None:
        while not self._stop.wait(self.period_s):
            try:
                # Keeps Teensy's 500 ms command watchdog alive without changing targets.
                self.link.send({"cmd": "en", "on": 1})
            except Exception:
                return


def request(link: TeensyLink, payload: dict[str, Any], timeout: float = 1.5) -> dict[str, Any] | None:
    try:
        return link.request(payload, timeout=timeout)
    except Exception as exc:
        print(f"[WARN] command failed: {payload} -> {exc}")
        return None


def wait_tlm(link: TeensyLink, timeout_s: float = 2.0) -> dict[str, Any] | None:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        tlm = link.latest_telemetry
        if tlm and isinstance(tlm.get("joint_deg"), list):
            return tlm
        time.sleep(0.05)
    return None


def wait_idle(
    link: TeensyLink,
    timeout_s: float = 5.0,
    min_wait_s: float = 0.7,
) -> dict[str, Any] | None:
    last = None
    started = time.monotonic()
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        tlm = link.latest_telemetry
        if tlm:
            last = tlm
            if time.monotonic() - started >= min_wait_s and not bool(tlm.get("moving", False)):
                return tlm
        time.sleep(0.05)
    return last


def apply_boot_once_home(link: TeensyLink) -> list[float]:
    cal = EncoderCalibration.load(DEFAULT_CALIBRATION_PATH)
    tlm = wait_tlm(link)
    if not tlm:
        print("[WARN] telemetry not received; starting from [0,0,0,0].")
        return [0.0, 0.0, 0.0, 0.0]

    enc = tlm.get("enc_deg")
    if cal.enabled and isinstance(enc, list) and len(enc) >= 4:
        joints = [
            joint_deg_from_motor_enc(float(enc[i]), cal.raw_zero_deg[i], cal.gearbox_ratio)
            for i in range(4)
        ]
        request(link, {"cmd": "set_pos", "j": [round(v, 4) for v in joints]})
        print(f"Boot-zero applied: enc={ [round(float(v), 3) for v in enc[:4]] }")
        print(f"Current joint deg: { [round(v, 4) for v in joints] }")
        return joints

    joint = tlm.get("joint_deg")
    if isinstance(joint, list) and len(joint) >= 4:
        return [float(v) for v in joint[:4]]
    return [0.0, 0.0, 0.0, 0.0]


def move_abs(link: TeensyLink, targets: list[float], speed: float, accel: float) -> None:
    before = wait_tlm(link, timeout_s=1.0)
    before_joints = None
    if before and isinstance(before.get("joint_deg"), list) and len(before["joint_deg"]) >= 4:
        before_joints = [float(v) for v in before["joint_deg"][:4]]

    payload = {
        "cmd": "move_deg",
        "j": [round(v, 4) for v in targets],
        "v": float(speed),
        "a": float(accel),
    }
    request(link, payload, timeout=1.0)
    if before_joints:
        max_delta = max(abs(float(targets[i]) - before_joints[i]) for i in range(4))
    else:
        max_delta = 1.0
    min_wait = max(1.0, min(5.0, (max_delta / max(float(speed), 0.05)) + 0.5))
    tlm = wait_idle(link, timeout_s=min_wait + 3.0, min_wait_s=min_wait)
    if tlm:
        print(
            "  telemetry joint_deg="
            f"{[round(float(v), 4) for v in tlm.get('joint_deg', [])[:4]]} "
            f"moving={tlm.get('moving')}"
        )


def save_observations(observations: list[dict[str, Any]]) -> None:
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(
        json.dumps(
            {
                "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                "note": "Physical observations for firmware move_deg sign calibration.",
                "observations": observations,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )


def ask(prompt: str) -> str:
    return input(prompt).strip()


def main() -> int:
    ap = argparse.ArgumentParser(description="Tiny joint direction probe for RobotKOL.")
    ap.add_argument("--port", default="COM5")
    ap.add_argument("--baud", type=int, default=115200)
    ap.add_argument("--current", default="1200,1350,1500,1400")
    args = ap.parse_args()

    print()
    print("=== RobotKOL joint direction probe ===")
    print("This is NOT manual control.")
    print("Each joint moves by only 1-3 deg, very slowly.")
    print("Observation words: kullaniciya dogru, kullanicidan uzaga,")
    print("kullanicinin sagina, kullanicinin soluna, yukari, asagi, hareket yok.")
    print("Keep one hand near power/stop and support the arm if needed.")
    print("Servo 2 is not used.")
    print()
    print("Type q at any prompt to quit safely.")
    print()

    link = TeensyLink(args.port, args.baud)
    keepalive: KeepAlive | None = None
    observations: list[dict[str, Any]] = []

    try:
        time.sleep(0.7)
        print(request(link, {"cmd": "ping"}))
        request(link, {"cmd": "enc_disable", "on": 1})
        request(link, {"cmd": "servo_detach", "idx": 0})
        request(link, {"cmd": "servo_detach", "idx": 1})

        currents = [int(x.strip()) for x in args.current.split(",") if x.strip()]
        if len(currents) == 4:
            print(request(link, {"cmd": "set_current", "j": currents}, timeout=1.5))

        base = apply_boot_once_home(link)
        request(link, {"cmd": "en", "on": 1})
        keepalive = KeepAlive(link)
        keepalive.start()

        start = ask("Arm must be in/reference-near pose. Press Enter to start, q to quit: ")
        if start.lower() == "q":
            return 0

        for joint in JOINTS:
            idx = int(joint["idx"])
            delta = float(joint["delta"])
            speed = float(joint["speed"])
            accel = float(joint["accel"])
            name = str(joint["name"])

            print()
            print("=" * 72)
            print(f"{name} | test delta: +/-{delta} deg | speed {speed} deg/s")
            print(str(joint["expected_plus"]))
            print(f"Baseline target: {[round(v, 4) for v in base]}")

            ans = ask(f"Press Enter to move {name} to +{delta} deg, s skip, q quit: ")
            if ans.lower() == "q":
                break
            if ans.lower() == "s":
                continue

            target = base[:]
            target[idx] += delta
            print(f"Moving +: target={ [round(v, 4) for v in target] }")
            move_abs(link, target, speed, accel)
            plus_obs = ask("Observed physical direction for POSITIVE move: ")
            if plus_obs.lower() == "q":
                break

            ans = ask("Press Enter to return baseline slowly, q quit: ")
            if ans.lower() == "q":
                break
            move_abs(link, base, speed, accel)

            ans = ask(f"Press Enter to move {name} to -{delta} deg, s skip, q quit: ")
            if ans.lower() == "q":
                break
            minus_obs = ""
            if ans.lower() != "s":
                target = base[:]
                target[idx] -= delta
                print(f"Moving -: target={ [round(v, 4) for v in target] }")
                move_abs(link, target, speed, accel)
                minus_obs = ask("Observed physical direction for NEGATIVE move: ")
                if minus_obs.lower() == "q":
                    break
                ans = ask("Press Enter to return baseline slowly, q quit: ")
                if ans.lower() == "q":
                    break
                move_abs(link, base, speed, accel)

            observations.append(
                {
                    "joint": name,
                    "axis_index": idx,
                    "delta_deg": delta,
                    "expected_positive": joint["expected_plus"],
                    "observed_positive": plus_obs,
                    "observed_negative": minus_obs,
                }
            )
            save_observations(observations)
            print(f"Saved observations -> {OUT_PATH}")

        print()
        print("Probe finished. Returning to baseline and disabling motors.")
        move_abs(link, base, 0.5, 0.8)
        request(link, {"cmd": "stop"})
        request(link, {"cmd": "en", "on": 0})
        return 0

    except KeyboardInterrupt:
        print()
        print("Interrupted. Stopping and disabling motors.")
        return 130
    finally:
        if keepalive is not None:
            keepalive.stop()
        try:
            link.send({"cmd": "stop"})
            link.send({"cmd": "en", "on": 0})
        except Exception:
            pass
        link.close()


if __name__ == "__main__":
    raise SystemExit(main())
