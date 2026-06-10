"""RobotKOL — Joint limit fiziksel kalibrasyon (wrap-aware multi-turn).

Motorlar disabled iken kullanıcı kolu eliyle hareket ettirir. Her eksen için
fiziksel min ve max pozisyon encoder'dan multi-turn integrasyonla okunur ve
yazılım soft-limit'i olarak kaydedilir.

AS5600 single-revolution (0..360°), gearbox 28.4 → joint 1° = motor 28.4°.
Wrap detection: ardışık iki örnek arası fark > 180° → tam tur olmuş demek,
toplam motor delta'sına ±360 eklenir. Cumulative integration multi-turn'ü
doğru takip eder.

Kullanım:
    python pc_host\\calibrate_joint_limits.py --port COM5

İnteraktif: her eksen için "min" ve "max" pozisyona kolu götür → ENTER bas.
Script o ana kadar olan cumulative joint delta'sını kaydeder.

Sonuç dosyaları:
    pc_host/manual_profile_win.example.json
    pc_host/autonomy/config/phone_ip_teensy.example.json
"""

from __future__ import annotations

import argparse
import json
import sys
import threading
import time
from pathlib import Path

import serial

_HERE = Path(__file__).resolve().parent
_PC_HOST = _HERE.parent
if str(_PC_HOST) not in sys.path:
    sys.path.insert(0, str(_PC_HOST))

from core.encoder import (  # noqa: E402
    EncoderCalibration,
    DEFAULT_CALIBRATION_PATH,
    wrap_180,
)


JOINT_NAMES = ["J1 (taban yaw)", "J2 (omuz pitch)", "J3 (dirsek pitch)", "J4 (bilek pitch)"]


class EncoderTracker:
    """Background thread — Teensy telemetry oku, 4 axis için wrap-aware
    cumulative motor delta hesapla. Her axis joint açısı (mutlak, park'tan
    göreceli) sorulabilir."""

    def __init__(self, port: serial.Serial, gearbox_ratio: float = 28.4):
        self.port = port
        self.gearbox = gearbox_ratio
        self._lock = threading.Lock()
        self._last_enc: list[float | None] = [None, None, None, None]
        self._cumulative_motor: list[float] = [0.0, 0.0, 0.0, 0.0]
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()

    def reset(self) -> None:
        """Mevcut pozisyonu yeni 'sıfır' olarak işaretle (kalibrasyon başı)."""
        with self._lock:
            self._last_enc = [None, None, None, None]
            self._cumulative_motor = [0.0, 0.0, 0.0, 0.0]

    def joint_delta_deg(self, idx: int) -> float:
        """Reset'ten beri toplam joint delta (cumulative motor / gearbox)."""
        with self._lock:
            return self._cumulative_motor[idx] / self.gearbox

    def enc_now(self) -> list[float | None]:
        with self._lock:
            return list(self._last_enc)

    def _run(self) -> None:
        while not self._stop.is_set():
            try:
                line = self.port.readline().decode("utf-8", errors="ignore").strip()
            except Exception:
                continue
            if not line:
                continue
            try:
                msg = json.loads(line)
            except json.JSONDecodeError:
                continue
            enc = msg.get("enc_deg")
            if not isinstance(enc, list) or len(enc) < 4:
                continue
            with self._lock:
                for i in range(4):
                    cur = float(enc[i])
                    prev = self._last_enc[i]
                    if prev is None:
                        self._last_enc[i] = cur
                        continue
                    # Wrap-aware delta
                    diff = cur - prev
                    if diff > 180.0:
                        diff -= 360.0
                    elif diff < -180.0:
                        diff += 360.0
                    self._cumulative_motor[i] += diff
                    self._last_enc[i] = cur


def prompt(text: str) -> str:
    return input(text + " [Enter=tamam, s=atla, q=cik]: ").strip().lower()


def main() -> None:
    ap = argparse.ArgumentParser(description="Joint limit fiziksel kalibrasyon (wrap-aware)")
    ap.add_argument("--port", default="COM5")
    ap.add_argument("--baud", type=int, default=115200)
    args = ap.parse_args()

    print("\n=== RobotKOL Joint Limit Kalibrasyon (multi-turn) ===\n")
    print("ONEMLI: Motorlar serbest birakilacak (en=0).")
    print("        Kolu KENDI ELINLE hareket ettir.")
    print("        Wrap-aware tracking: kolu BAGLAS ya da uzun mesafe gotur, sayim dogru.\n")

    port = serial.Serial(args.port, args.baud, timeout=0.3)
    time.sleep(0.5)
    port.reset_input_buffer()

    def send(d):
        port.write((json.dumps(d) + "\n").encode())

    print("1) Motor disable + encoder AKTIF...")
    send({"cmd": "en", "on": 0})
    time.sleep(0.2)
    send({"cmd": "enc_disable", "on": 0})  # KRITIK: bridge'in kapadigi encoder'i ac
    time.sleep(0.5)

    cal = EncoderCalibration.load(DEFAULT_CALIBRATION_PATH)
    gearbox = cal.gearbox_ratio
    print(f"   Gearbox ratio: {gearbox}")
    if cal.enabled:
        print(f"   Encoder cal aktif (raw_zero kayitli).")
    else:
        print("   UYARI: encoder cal disabled.")

    tracker = EncoderTracker(port, gearbox_ratio=gearbox)
    tracker.start()

    print("\n2) Encoder sample bekliyor (3 sn)...")
    time.sleep(3.0)
    enc_now = tracker.enc_now()
    print(f"   Encoder raw (0..360): {[round(v, 1) if v is not None else None for v in enc_now]}")
    if all(v is None for v in enc_now):
        print("\n   !! HATA: Teensy'den telemetri gelmiyor.")
        print("   - Bridge baska bir pencerede acik mi? Kapat.")
        print("   - Teensy'yi resetle (USB cikar/tak veya reset butonu)")
        return
    if all((v is not None and abs(v) < 0.01) for v in enc_now):
        print("\n   UYARI: Tum encoder degerleri 0. Encoder I2C okumuyor.")
        print("   Devam edebilirsin ama kolu hareket ettirdigin halde degisim olmazsa")
        print("   I2C bus tikali (Teensy reset gerekli).")

    print("\n3) CANLI TEST (5 sn): Simdi J1'i (taban) ELINLE saga sola cevire-bak.")
    print("   Asagidaki sayilar HER YANIYINDA DEGISMELI:\n")
    for _ in range(50):  # 5 sn x 10Hz
        enc = tracker.enc_now()
        s = "  enc=[" + ", ".join(f"{v:6.1f}" if v is not None else "  ---" for v in enc) + "]"
        print(s, end="\r", flush=True)
        time.sleep(0.1)
    print("\n")
    ans = prompt("   Sayilar hareketle DEGISTI mi? [Enter=evet devam, q=hayir cik]")
    if ans == "q":
        return

    limits: list[list[float]] = [[0.0, 0.0] for _ in range(4)]
    try:
        for idx, name in enumerate(JOINT_NAMES):
            print(f"\n--- {name} (idx {idx}) ---")
            # Bu axis için cumulative sıfırla (mevcut poz = referans)
            tracker.reset()
            time.sleep(0.3)
            print(f"   Su anki poz = REFERANS (0.0°). Sonraki delta'lar buna gore olur.")

            for label, slot in [("MIN (negatif yon)", 0), ("MAX (pozitif yon)", 1)]:
                ans = prompt(f"  Kolu {name} {label} pozisyonuna goture, Enter")
                if ans == "q":
                    print("Cikis.")
                    return
                if ans == "s":
                    limits[idx][slot] = -90.0 if slot == 0 else 90.0
                    print(f"   Atlandi, varsayilan: {limits[idx][slot]}")
                    continue
                joint_delta = tracker.joint_delta_deg(idx)
                limits[idx][slot] = round(joint_delta, 1)
                print(f"   Kayit: joint delta = {joint_delta:+.2f}°")

            # Min/max sırasını düzelt (kullanıcı yanlış sıralasa bile)
            lo, hi = min(limits[idx]), max(limits[idx])
            limits[idx] = [lo, hi]
            print(f"   >> {name} sinir: [{lo:+.1f}, {hi:+.1f}]")

        # Özet
        print(f"\n=== KALIBRASYON SONUCU ===")
        for idx, name in enumerate(JOINT_NAMES):
            print(f"  {name}: [{limits[idx][0]:+7.1f}, {limits[idx][1]:+7.1f}]")

        ans = prompt("\nBu limit'leri profile + config dosyalarina yaz?")
        if ans == "q" or ans == "s":
            print("Yazilmadi.")
            return

        mp_path = _HERE / "manual_profile_win.example.json"
        if mp_path.exists():
            prof = json.loads(mp_path.read_text(encoding="utf-8"))
            prof["joint_limits_deg"] = limits
            ov = prof.get("joint_limit_override", {})
            ov["enabled_on_start"] = False
            prof["joint_limit_override"] = ov
            mp_path.write_text(json.dumps(prof, indent=2, ensure_ascii=False), encoding="utf-8")
            print(f"  Yazildi: {mp_path}  (override KAPALI)")

        ft_path = _HERE / "autonomy" / "config" / "phone_ip_teensy.example.json"
        if ft_path.exists():
            ft = json.loads(ft_path.read_text(encoding="utf-8"))
            if "teensy" in ft:
                ft["teensy"]["joint_limits_deg"] = limits
                ft_path.write_text(json.dumps(ft, indent=2, ensure_ascii=False), encoding="utf-8")
                print(f"  Yazildi: {ft_path}")

        print("\nKalibrasyon TAMAM. Bridge / face_tracking_demo'yu tekrar baslat.")
    finally:
        tracker.stop()
        port.close()


if __name__ == "__main__":
    main()
