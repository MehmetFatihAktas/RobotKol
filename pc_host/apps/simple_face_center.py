"""Minimal yuz ortalama - sadece J1 (yatay) + J4 (dikey).

Tek is: yuzu frame ortasinda tut. J2, J3, S1, S2 SABIT kalir.

Kullanim:
    python pc_host\\apps\\simple_face_center.py
    python pc_host\\apps\\simple_face_center.py --url http://192.168.1.156:8080/video --port COM5
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

# pc_host paketini sys.path'e ekle
_PC_HOST = Path(__file__).resolve().parent.parent
if str(_PC_HOST) not in sys.path:
    sys.path.insert(0, str(_PC_HOST))

import cv2  # noqa: E402

from core.comm.teensy_link import TeensyLink  # noqa: E402
from core.perception.face_tracker import FaceTracker, FaceTrackingConfig  # noqa: E402
from core.perception.mediapipe_detector import MediaPipeFaceDetector  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://192.168.1.156:8080/video",
                    help="Telefon IP webcam MJPEG akisi")
    ap.add_argument("--port", default="COM5", help="Teensy COM port")
    ap.add_argument("--baud", type=int, default=115200)
    # Yon (kullanici tarafindan kalibre edilir)
    # 2026-06-10 calistirma: yuz frame solunda yaw_intent=-1 iken robot yanlis
    # yone donuyor + J4 anlik -60 (alt limit) e siktirdi. Iki sign de flip edildi.
    ap.add_argument("--j1-sign", type=float, default=+1.0,
                    help="Default +1: yuz frame sagindayken (yaw_intent>0) J1 pozitif komut.")
    ap.add_argument("--j4-sign", type=float, default=-1.0,
                    help="Default -1: yuz frame ustunde (vertical_intent<0) J4 pozitif komut (yukari bak).")
    # Hareket buyuklugu
    ap.add_argument("--j1-step", type=float, default=0.40, help="Her komutta max J1 hareketi (deg)")
    ap.add_argument("--j4-step", type=float, default=0.30, help="Her komutta max J4 hareketi (deg)")
    # Soft limit
    ap.add_argument("--j1-min", type=float, default=-80.0)
    ap.add_argument("--j1-max", type=float, default=+80.0)
    ap.add_argument("--j4-min", type=float, default=-60.0)
    ap.add_argument("--j4-max", type=float, default=+60.0)
    # Hiz/ivme
    ap.add_argument("--speed", type=float, default=8.0)
    ap.add_argument("--accel", type=float, default=20.0)
    ap.add_argument("--send-hz", type=float, default=10.0)
    # Yuz takip parametreleri
    ap.add_argument("--target-x", type=float, default=0.5, help="Hedef frame x (0..1, ortasi 0.5)")
    ap.add_argument("--target-y", type=float, default=0.5, help="Hedef frame y (0..1, ortasi 0.5)")
    ap.add_argument("--deadband", type=float, default=0.04,
                    help="Bu yariciapin altinda komut yok")
    ap.add_argument("--command-scale", type=float, default=0.20,
                    help="Hata -> intent olcek (kucuk = agresif)")
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--no-home", action="store_true",
                    help="Boot-once homing'i ATLA (encoder cal varsayilan + raw_zero kullanmaz)")
    ap.add_argument("--enable-refresh-s", type=float, default=2.0,
                    help="Her N saniyede bir motor enable yenile (yuz uzun sure kaybolsa motor disable olmasin)")
    args = ap.parse_args()

    print(f"[simple] kamera: {args.url}")
    print(f"[simple] teensy: {args.port}")
    print(f"[simple] hedef merkez: ({args.target_x}, {args.target_y})")
    print(f"[simple] j1_sign={args.j1_sign} j4_sign={args.j4_sign}")

    # Kamera
    cap = cv2.VideoCapture(args.url, cv2.CAP_FFMPEG)
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    if not cap.isOpened():
        print("!! kamera acilamadi:", args.url)
        return 1

    # Algilama + tracker
    detector = MediaPipeFaceDetector(min_detection_confidence=0.60)
    tracker = FaceTracker(FaceTrackingConfig(
        target_x=args.target_x,
        target_y=args.target_y,
        target_face_height_ratio=0.28,
        x_deadband=args.deadband,
        y_deadband=args.deadband,
        size_deadband=0.05,
        command_scale=args.command_scale,
        center_ema_alpha=0.35,
        size_ema_alpha=0.25,
    ))

    # Teensy
    link = TeensyLink(args.port, args.baud)
    try:
        pong = link.request({"cmd": "ping"}, timeout=1.5)
        print(f"[teensy] {pong}")
    except Exception as e:
        print(f"!! teensy ping basarisiz: {e}")
        return 1

    # BOOT-ONCE HOMING (encoder cal kayitli ise)
    if not args.no_home:
        try:
            from core.encoder import (  # noqa: E402
                EncoderCalibration, joint_deg_from_motor_enc, DEFAULT_CALIBRATION_PATH,
            )
            cal = EncoderCalibration.load(DEFAULT_CALIBRATION_PATH)
            if cal.enabled:
                time.sleep(0.4)
                tlm = link.latest_telemetry or {}
                enc = tlm.get("enc_deg") or []
                if isinstance(enc, list) and len(enc) >= 4:
                    joints = [
                        joint_deg_from_motor_enc(
                            float(enc[i]), cal.raw_zero_deg[i], cal.gearbox_ratio)
                        for i in range(4)
                    ]
                    link.send({"cmd": "set_pos", "j": [round(v, 4) for v in joints]})
                    print(f"[simple] BOOT-ONCE HOME: enc={[round(x,1) for x in enc[:4]]} "
                          f"-> joint={[round(x,2) for x in joints]}")
                    time.sleep(0.3)
        except Exception as exc:
            print(f"[simple] boot-once homing atlandi: {exc}")

    # Telemetri ZORUNLU - J2/J3 kilit pozisyonu gercek olmali
    # (Codex bulgusu: telemetri gelmezse j2_lock=0/j3_lock=0 ile robot 0'a
    # zorlanir, mekanik tehlike). Bu yuzden 3 saniye bekleyip alabilirsek
    # devam, alamazsak exit ediyoruz.
    print("[simple] telemetri bekleniyor (max 3sn)...")
    target_j1 = None
    target_j4 = None
    j2_lock = None
    j3_lock = None
    t_deadline = time.monotonic() + 3.0
    while time.monotonic() < t_deadline:
        tlm = link.latest_telemetry
        if tlm and isinstance(tlm.get("joint_deg"), list) and len(tlm["joint_deg"]) >= 4:
            jd = tlm["joint_deg"]
            target_j1 = float(jd[0])
            target_j4 = float(jd[3])
            j2_lock = float(jd[1])
            j3_lock = float(jd[2])
            break
        time.sleep(0.1)

    if j2_lock is None:
        print("!! HATA: 3 saniye boyunca Teensy telemetri'sinden joint_deg gelmedi.")
        print("   J2/J3 kilit pozisyonu okunamadi, otonomu BASLATMIYORUZ.")
        print("   Cozumler:")
        print("   - Teensy'yi resetle (USB cek-tak)")
        print("   - Encoder cal dosyasi dogru mu kontrol et")
        print("   - Dashboard 'Eksen Telemetrisi' ekraninda joint_deg geliyor mu bak")
        try:
            link.send({"cmd": "en", "on": 0})
            link.close()
        except Exception:
            pass
        return 2

    print(f"[simple] baslangic: J1={target_j1:.2f}  J4={target_j4:.2f}")
    print(f"[simple] KILIT POZISYONU: J2={j2_lock:.2f}  J3={j3_lock:.2f}  (asla degismez)")

    # Motor enable
    link.send({"cmd": "en", "on": 1})
    time.sleep(0.2)
    last_enable = time.monotonic()

    send_period = 1.0 / max(0.1, args.send_hz)
    last_send = 0.0
    print("[simple] hazir. Yuzunu goster. Ctrl+C ile cik.")

    try:
        while True:
            ok, frame = cap.read()
            if not ok or frame is None:
                time.sleep(0.05)
                continue

            tms = int(time.monotonic() * 1000)
            obs = detector.detect(frame, tms)
            out = tracker.update(obs, tms)

            now = time.monotonic()
            if now - last_send < send_period:
                continue

            # Periyodik motor enable yenile (yuz uzun sure kayipsa motor disable olmasin)
            if now - last_enable >= args.enable_refresh_s:
                link.send({"cmd": "en", "on": 1})
                last_enable = now

            # SADECE J1 (yatay) ve J4 (dikey) — yuz varsa
            if out.face_valid and out.state == "TRACKING":
                d_j1 = out.yaw_intent      * args.j1_step * args.j1_sign
                d_j4 = out.vertical_intent * args.j4_step * args.j4_sign
                target_j1 = max(args.j1_min, min(args.j1_max, target_j1 + d_j1))
                target_j4 = max(args.j4_min, min(args.j4_max, target_j4 + d_j4))

                if not args.quiet:
                    print(f"  yaw={out.yaw_intent:+.2f}  vert={out.vertical_intent:+.2f}  "
                          f"-> J1={target_j1:+.2f}  J4={target_j4:+.2f}")
            else:
                # Yuz yoksa hedef DEGISMEZ, ama HEARTBEAT olarak yine gonderiyoruz
                # ki firmware CMD_TIMEOUT (500ms) ile motor disable olmasin.
                if not args.quiet:
                    print(f"  state={out.state}  hedef korunuyor (heartbeat)")

            # J2/J3 SABIT KILIT - HER ZAMAN ayni deger gider
            payload = {
                "cmd": "move_deg",
                "j": [
                    round(target_j1, 3),
                    round(j2_lock, 3),
                    round(j3_lock, 3),
                    round(target_j4, 3),
                ],
                "v": args.speed,
                "a": args.accel,
            }
            link.send(payload)
            last_send = now
    except KeyboardInterrupt:
        print("\n[simple] cikiliyor...")
    finally:
        try:
            link.send({"cmd": "stop"})
            link.send({"cmd": "en", "on": 0})
            link.close()
        except Exception:
            pass
        cap.release()
        detector.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
