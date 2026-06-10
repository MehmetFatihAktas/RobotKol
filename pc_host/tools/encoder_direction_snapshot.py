from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
PC_HOST = HERE.parent
if str(PC_HOST) not in sys.path:
    sys.path.insert(0, str(PC_HOST))

from core.comm.teensy_link import TeensyLink  # noqa: E402
from core.encoder import DEFAULT_CALIBRATION_PATH, EncoderCalibration, wrap_180  # noqa: E402


OUT_PATH = PC_HOST / "config" / "autonomy" / "manual_encoder_direction_observations.json"
JOINTS = [
    ("J2", 1, "omuz"),
    ("J3", 2, "dirsek"),
    ("J4", 3, "bilek"),
]


def request(link: TeensyLink, payload: dict[str, Any], timeout: float = 2.0) -> dict[str, Any]:
    return link.request(payload, timeout=timeout)


def snapshot(link: TeensyLink) -> dict[str, Any]:
    msg = request(link, {"cmd": "enc_snapshot"}, timeout=3.0)
    if not isinstance(msg.get("enc_deg"), list) or len(msg["enc_deg"]) < 4:
        raise RuntimeError(f"enc_snapshot missing enc_deg: {msg}")
    return msg


def deltas_from_zero(enc_deg: list[float], cal: EncoderCalibration) -> tuple[list[float], list[float]]:
    motor_delta = [wrap_180(float(enc_deg[i]) - cal.raw_zero_deg[i]) for i in range(4)]
    joint_delta = [v / cal.gearbox_ratio for v in motor_delta]
    return motor_delta, joint_delta


def print_snapshot(label: str, msg: dict[str, Any], cal: EncoderCalibration) -> dict[str, Any]:
    enc = [float(v) for v in msg["enc_deg"][:4]]
    raw = msg.get("enc_raw", [])
    ok = msg.get("ok", [])
    motor_delta, joint_delta = deltas_from_zero(enc, cal)

    print()
    print(label)
    print("-" * 72)
    print(f"ok       : {ok}")
    print(f"enc_raw  : {raw}")
    print(f"enc_deg  : {[round(v, 3) for v in enc]}")
    print(f"d_motor  : {[round(v, 3) for v in motor_delta]} deg")
    print(f"d_joint  : {[round(v, 4) for v in joint_delta]} deg residual")

    dominant = max(range(4), key=lambda i: abs(motor_delta[i]))
    print(f"dominant : J{dominant + 1} ({round(motor_delta[dominant], 3)} motor deg)")

    return {
        "label": label,
        "ok": ok,
        "enc_raw": raw,
        "enc_deg": enc,
        "delta_motor_deg": motor_delta,
        "delta_joint_residual_deg": joint_delta,
        "dominant_joint": dominant + 1,
    }


def save(observations: list[dict[str, Any]], cal: EncoderCalibration) -> None:
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(
        json.dumps(
            {
                "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                "reference_raw_zero_deg": list(cal.raw_zero_deg),
                "gearbox_ratio": cal.gearbox_ratio,
                "note": (
                    "Manual user-direction encoder snapshots. Positive delta means "
                    "AS5600 motor angle increased relative to the saved upright reference."
                ),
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
    parser = argparse.ArgumentParser(description="Manual encoder direction snapshot helper.")
    parser.add_argument("--port", default="COM5")
    parser.add_argument("--baud", type=int, default=115200)
    args = parser.parse_args()

    cal = EncoderCalibration.load(DEFAULT_CALIBRATION_PATH)
    if not cal.enabled:
        print(f"Calibration is not enabled: {DEFAULT_CALIBRATION_PATH}")
        return 2

    print()
    print("=== RobotKOL manual encoder direction snapshot ===")
    print()
    print("Bu test motor hareketi yaptirmaz.")
    print("Motorlar disable edilecek; sen J2/J3/J4'u elle az bukup Enter'a basacaksin.")
    print("Tarif: 'kullanici tarafina dogru buktum'.")
    print("Her eklem icin sadece o eklemi oynatmaya calis; 2-5 derece yeterli.")
    print("q yazarsan guvenli cikis yapar.")
    print()
    print(f"raw_zero_deg: {[round(v, 3) for v in cal.raw_zero_deg]}")

    observations: list[dict[str, Any]] = []
    link = TeensyLink(args.port, args.baud)
    try:
        time.sleep(0.7)
        print(request(link, {"cmd": "ping"}))
        request(link, {"cmd": "stop"})
        request(link, {"cmd": "en", "on": 0})
        request(link, {"cmd": "enc_disable", "on": 1})
        request(link, {"cmd": "servo_detach", "idx": 0})
        request(link, {"cmd": "servo_detach", "idx": 1})

        ans = ask("Kolu dik referansa getir, sonra Enter. q=quit: ")
        if ans.lower() == "q":
            return 0
        observations.append(print_snapshot("REFERENCE CHECK", snapshot(link), cal))
        save(observations, cal)

        for joint_name, axis_idx, label in JOINTS:
            print()
            print("=" * 72)
            print(f"{joint_name} ({label}) testi")
            print("1) Diger eklemleri sabit tut.")
            print(f"2) Sadece {joint_name}'u KULLANICI TARAFINA dogru hafif buk.")
            print("3) Hareket kucuk olsun: 2-5 derece.")

            ans = ask(f"{joint_name} kullanici tarafina bukulduyse Enter, s=skip, q=quit: ")
            if ans.lower() == "q":
                break
            if ans.lower() == "s":
                continue
            obs = print_snapshot(f"{joint_name} USER_SIDE_BEND", snapshot(link), cal)
            obs["joint_under_test"] = joint_name
            obs["axis_index"] = axis_idx
            obs["physical_motion"] = "user_side_bend"
            observations.append(obs)
            save(observations, cal)

            ans = ask(f"{joint_name}'u tekrar dik referansa al, sonra Enter. q=quit: ")
            if ans.lower() == "q":
                break
            observations.append(print_snapshot(f"{joint_name} RETURN_CHECK", snapshot(link), cal))
            save(observations, cal)

        print()
        print(f"Saved: {OUT_PATH}")
        print("Motorlar kapali kaldi.")
        return 0

    finally:
        try:
            link.send({"cmd": "stop"})
            link.send({"cmd": "en", "on": 0})
            link.send({"cmd": "enc_disable", "on": 1})
        except Exception:
            pass
        link.close()


if __name__ == "__main__":
    raise SystemExit(main())
