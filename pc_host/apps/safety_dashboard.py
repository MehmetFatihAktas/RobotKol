from __future__ import annotations

import argparse
import json
import mimetypes
import os
import signal
import subprocess
import sys
import threading
import time
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse
from urllib.request import Request, urlopen

try:
    from serial.tools import list_ports
except ImportError:  # pragma: no cover - surfaced in the web UI
    list_ports = None

# pc_host paketini sys.path'e ekle ki "core" mutlak importu calissin
_HERE = Path(__file__).resolve().parent          # pc_host/apps/
_PC_HOST = _HERE.parent                          # pc_host/
if str(_PC_HOST) not in sys.path:
    sys.path.insert(0, str(_PC_HOST))

from core.comm.teensy_link import TeensyLink  # noqa: E402

# Modul yollari (refactor sonrasi yeni yapi)
ROOT = _PC_HOST                                  # pc_host/
STATIC_ROOT = ROOT / "dashboard"                 # pc_host/dashboard/ (HTML/JS/CSS)
REPO_ROOT = ROOT.parent                          # RobotKOL/
AUTONOMY_DEMO = ROOT / "apps" / "face_tracking_demo.py"
AUTONOMY_CONFIG_DEFAULT = ROOT / "config" / "autonomy" / "phone_ip_teensy_simple.example.json"

try:
    from core.encoder import (  # noqa: E402
        EncoderCalibration,
        joint_deg_from_motor_enc,
        DEFAULT_CALIBRATION_PATH,
    )
    _ENC_AVAILABLE = True
except Exception:
    _ENC_AVAILABLE = False


def _read_phone_stream_url() -> str:
    """Autonomy config'inden telefon stream URL'sini oku.

    Bulamazsa makul varsayilan dondurur. UI'da img src buradan beslenir."""
    try:
        with open(AUTONOMY_CONFIG_DEFAULT, "r", encoding="utf-8") as fh:
            cfg = json.load(fh)
        cam = cfg.get("camera", {})
        return str(cam.get("url") or cam.get("source") or "http://192.168.1.64:8080/video")
    except Exception:
        return "http://192.168.1.64:8080/video"


def _load_autonomy_config() -> dict[str, Any]:
    with open(AUTONOMY_CONFIG_DEFAULT, "r", encoding="utf-8") as fh:
        return json.load(fh)


def _write_autonomy_config(cfg: dict[str, Any]) -> None:
    with open(AUTONOMY_CONFIG_DEFAULT, "w", encoding="utf-8") as fh:
        json.dump(cfg, fh, indent=2, ensure_ascii=False)


def _probe_camera_url(url: str, timeout_s: float = 3.0) -> dict[str, Any]:
    url = str(url or "").strip()
    if not url:
        return {"ok": False, "error": "Kamera URL bos."}
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"}:
        return {"ok": False, "error": "Sadece http/https IP kamera URL destekleniyor."}
    try:
        req = Request(url, headers={"User-Agent": "RobotKOL-dashboard/1.0"})
        with urlopen(req, timeout=timeout_s) as resp:
            chunk = resp.read(4096)
            return {
                "ok": True,
                "status": getattr(resp, "status", 200),
                "content_type": resp.headers.get("Content-Type", ""),
                "bytes": len(chunk),
            }
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def now_ms() -> int:
    return int(time.time() * 1000)


def autodetect_teensy_port() -> str | None:
    if list_ports is None:
        return None
    ports = list(list_ports.comports())
    for port in ports:
        if port.vid == 0x16C0 and port.pid == 0x0483:
            return port.device
    for port in ports:
        desc = port.description or ""
        if "Teensy" in desc or "USB Serial Device" in desc:
            return port.device
    return None


class AutonomyManager:
    """face_tracking_demo.py subprocess yoneticisi.

    Start/stop, log buffer, demo telemetri parse.
    Safety dashboard Teensy bagliysa start oncesi otomatik disconnect eder
    (COM port cakismasi engeli). Stop sonrasinda dashboard bagli kalmaz;
    kullanici tekrar Baglan demek ister."""

    def __init__(self, dashboard: "SafetyDashboard") -> None:
        self.dashboard = dashboard
        self.lock = threading.RLock()
        self.proc: subprocess.Popen | None = None
        self.log_buffer: deque[str] = deque(maxlen=400)
        self.last_demo_telemetry: dict[str, Any] = {}
        self.config_path: str = str(AUTONOMY_CONFIG_DEFAULT)
        self.last_port: str = ""

    def start(self, config_path: str | None = None, port: str | None = None) -> dict[str, Any]:
        with self.lock:
            if self.proc is not None and self.proc.poll() is None:
                return {"ok": False, "already_running": True, "pid": self.proc.pid}

            # Teensy baglantisi varsa kapat -> demo COM portu acabilsin
            if self.dashboard.link is not None:
                self.dashboard.disconnect(add_log=False)
                self.dashboard.add_event("info", "Otonom icin Teensy auto-disconnect")

            cfg = config_path or self.config_path or str(AUTONOMY_CONFIG_DEFAULT)
            cmd = [
                sys.executable,
                str(AUTONOMY_DEMO),
                "--config", cfg,
                "--no-display",
            ]
            if port:
                cmd += ["--teensy-port", port]
                self.last_port = port
            self.config_path = cfg

            self.log_buffer.clear()
            self.log_buffer.append(f"[autonomy] launching: {' '.join(cmd)}")
            try:
                self.proc = subprocess.Popen(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    bufsize=1,
                    cwd=str(REPO_ROOT),
                    env=dict(os.environ, PYTHONUNBUFFERED="1"),
                    creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if os.name == "nt" else 0,
                )
            except Exception as exc:
                self.log_buffer.append(f"[autonomy] launch error: {exc}")
                self.dashboard.add_event("danger", f"Otonom baslamadi: {exc}")
                return {"ok": False, "error": str(exc)}

            threading.Thread(target=self._log_reader, args=(self.proc,), daemon=True).start()
            self.dashboard.add_event("ok", f"Otonom baslatildi pid={self.proc.pid}")
            return {"ok": True, "pid": self.proc.pid}

    def stop(self) -> dict[str, Any]:
        with self.lock:
            if self.proc is None:
                return {"ok": True, "not_running": True}
            if self.proc.poll() is not None:
                rc = self.proc.returncode
                self.log_buffer.append(f"[autonomy] already exited rc={rc}")
                self.proc = None
                return {"ok": True, "already_stopped": True, "exit_code": rc}
            self.log_buffer.append("[autonomy] terminate")
            try:
                if os.name == "nt":
                    self.proc.send_signal(signal.CTRL_BREAK_EVENT)
                else:
                    self.proc.terminate()
                self.proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.log_buffer.append("[autonomy] terminate timeout -> kill")
                self.proc.kill()
                try:
                    self.proc.wait(timeout=2)
                except Exception:
                    pass
            rc = self.proc.returncode if self.proc.poll() is not None else None
            self.log_buffer.append(f"[autonomy] stopped rc={rc}")
            self.proc = None
            self.dashboard.add_event("info", f"Otonom durduruldu rc={rc}")
            return {"ok": True, "exit_code": rc}

    def _log_reader(self, p: subprocess.Popen) -> None:
        assert p.stdout is not None
        for line_bytes in iter(p.stdout.readline, b""):
            try:
                line = line_bytes.decode("utf-8", errors="ignore").rstrip("\r\n")
            except Exception:
                continue
            if not line:
                continue
            self.log_buffer.append(line)
            if line.startswith("{") and '"timestamp_ms"' in line:
                try:
                    j = json.loads(line)
                    self.last_demo_telemetry = j
                except json.JSONDecodeError:
                    pass
        self.log_buffer.append("[autonomy] stdout EOF")

    def state(self) -> dict[str, Any]:
        running = self.proc is not None and self.proc.poll() is None
        return {
            "running": running,
            "pid": self.proc.pid if running else None,
            "logs": list(self.log_buffer)[-80:],
            "telemetry": dict(self.last_demo_telemetry) if self.last_demo_telemetry else {},
            "config_path": self.config_path,
            "last_port": self.last_port,
        }

    def auto_home(self) -> dict[str, Any]:
        """Otonom durdur + boot-once homing + motor enable + park + S1 noter.

        Akis:
          1) Subprocess varsa terminate (COM port serbest)
          2) Dashboard'un kendi Teensy link'ini ac (autodetect)
          3) Telemetri'den enc_deg cache snapshot oku
          4) encoder_calibration.json'dan raw_zero oku
          5) joint_deg = (enc - raw_zero) / 28.4
          6) set_pos ile step counter'a gercek pozisyonu yaz (boot-once)
          7) en on=1 (motor enable)
          8) park komutu -> 0,0,0,0 hedef -> robot dik konuma kademeli gider
          9) S1 servo 90 (noter)
        """
        with self.lock:
            steps: list[str] = []
            if self.proc is not None and self.proc.poll() is None:
                self.log_buffer.append("[auto_home] otonom durduruluyor")
                self.stop()
                steps.append("autonomy_stopped")
                time.sleep(0.8)

            # 2) Teensy bagli degilse bagla
            if self.dashboard.link is None:
                try:
                    self.dashboard.connect(self.last_port or None)
                    steps.append("teensy_connected")
                except Exception as exc:
                    self.log_buffer.append(f"[auto_home] teensy baglanmadi: {exc}")
                    return {"ok": False, "error": f"Teensy baglanmadi: {exc}",
                            "steps": steps}

            link = self.dashboard.link
            # Telemetri akmaya baslamasi icin biraz bekle
            time.sleep(0.6)

            # 3-6) Boot-once homing: encoder snapshot -> set_pos
            homed_via_encoder = False
            if _ENC_AVAILABLE:
                try:
                    cal = EncoderCalibration.load(DEFAULT_CALIBRATION_PATH)
                    if cal.enabled:
                        tlm = link.latest_telemetry or {}
                        enc = tlm.get("enc_deg") or []
                        if isinstance(enc, list) and len(enc) >= 4:
                            joints = [
                                joint_deg_from_motor_enc(
                                    float(enc[i]),
                                    cal.raw_zero_deg[i],
                                    cal.gearbox_ratio,
                                )
                                for i in range(4)
                            ]
                            link.send({"cmd": "set_pos",
                                       "j": [round(v, 4) for v in joints]})
                            self.log_buffer.append(
                                f"[auto_home] boot-once homing applied: "
                                f"enc={[round(x,2) for x in enc[:4]]} "
                                f"-> joint={[round(x,3) for x in joints]}"
                            )
                            steps.append("boot_once_homed")
                            homed_via_encoder = True
                            time.sleep(0.4)
                        else:
                            self.log_buffer.append(
                                "[auto_home] uyari: telemetride enc_deg yok, "
                                "boot-once homing atlandi"
                            )
                    else:
                        self.log_buffer.append(
                            "[auto_home] encoder cal disabled -> boot-once atlandi"
                        )
                except Exception as exc:
                    self.log_buffer.append(f"[auto_home] boot-once hata: {exc}")

            if not homed_via_encoder:
                self.log_buffer.append(
                    "[auto_home] DIKKAT: boot-once homing yapilamadi. "
                    "Step counter onceki haline gore park hesaplar."
                )

            # 7) Motor enable
            try:
                link.send({"cmd": "en", "on": 1})
                steps.append("motors_enabled")
                time.sleep(0.2)
            except Exception as exc:
                self.dashboard.add_event("danger", f"Auto-Home enable hatasi: {exc}")
                return {"ok": False, "error": f"enable: {exc}", "steps": steps}

            # 8) Park - 4 stepper 0,0,0,0'a kademeli gider
            try:
                link.send({"cmd": "park", "v": 3.0, "a": 6.0})
                steps.append("park_sent")
            except Exception as exc:
                self.dashboard.add_event("danger", f"Auto-Home park hatasi: {exc}")
                return {"ok": False, "error": f"park: {exc}", "steps": steps}

            # 9) S1 servo noter
            try:
                link.send({"cmd": "servo_direct", "idx": 1, "deg": 90})
                steps.append("s1_neutral_sent")
            except Exception as exc:
                self.dashboard.add_event("warn", f"Auto-Home S1 noter hatasi: {exc}")

            self.dashboard.add_event("ok",
                                     f"Auto-Home tamam: {' -> '.join(steps)}")
            self.log_buffer.append(f"[auto_home] tamam: {steps}")
            return {"ok": True, "steps": steps, "homed_via_encoder": homed_via_encoder}

    def get_autonomy_config(self) -> dict[str, Any]:
        try:
            cfg = _load_autonomy_config()
            return {"ok": True, "config": cfg, "path": str(AUTONOMY_CONFIG_DEFAULT)}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    def get_camera_config(self) -> dict[str, Any]:
        try:
            cfg = _load_autonomy_config()
            cam = cfg.setdefault("camera", {})
            return {
                "ok": True,
                "camera": cam,
                "stream_url": str(cam.get("url") or cam.get("source") or ""),
            }
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    def set_camera_config(self, data: dict[str, Any]) -> dict[str, Any]:
        try:
            url = str(data.get("url") or data.get("source") or "").strip()
            if not url:
                return {"ok": False, "error": "Kamera URL bos olamaz."}
            cfg = _load_autonomy_config()
            cam = cfg.setdefault("camera", {})
            cam["source"] = url
            cam["url"] = ""
            if data.get("backend"):
                cam["backend"] = str(data["backend"])
            _write_autonomy_config(cfg)
            self.dashboard.add_event("info", f"Kamera URL kaydedildi: {url}")
            probe = _probe_camera_url(url) if bool(data.get("probe", True)) else {"ok": True}
            return {"ok": True, "stream_url": url, "probe": probe}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    def set_autonomy_config(self, patch: dict[str, Any]) -> dict[str, Any]:
        """Kismi patch ile autonomy config'i guncelle.

        Frontend genelde 'teensy' altindaki ayarlari gonderir. Sadece
        bilinen anahtarlar guncellenir (guvenlik); diger alanlar silinmez.
        """
        try:
            current = _load_autonomy_config()
            teensy_patch = patch.get("teensy") or {}
            tracking_patch = patch.get("tracking") or {}
            camera_patch = patch.get("camera") or {}
            cur_tee = current.setdefault("teensy", {})
            cur_trk = current.setdefault("tracking", {})
            cur_cam = current.setdefault("camera", {})

            # teensy: sadece sayisal/boolean basit alanlar + nested objects
            for key, val in teensy_patch.items():
                if key.startswith("_"):
                    continue
                if isinstance(val, dict) and isinstance(cur_tee.get(key), dict):
                    for k2, v2 in val.items():
                        if not k2.startswith("_"):
                            cur_tee[key][k2] = v2
                else:
                    cur_tee[key] = val
            for key, val in tracking_patch.items():
                if key.startswith("_"):
                    continue
                cur_trk[key] = val
            for key, val in camera_patch.items():
                if key.startswith("_"):
                    continue
                cur_cam[key] = val

            _write_autonomy_config(current)
            self.dashboard.add_event("info", "Otonom ayarlar guncellendi")
            return {"ok": True}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}


class SafetyDashboard:
    def __init__(self) -> None:
        self.lock = threading.RLock()
        self.link: TeensyLink | None = None
        self.port = ""
        self.connected_at_ms: int | None = None
        self.last_error = ""
        self.latest_telemetry: dict[str, Any] | None = None
        self.latest_seen_ms: int | None = None
        self.last_battery_level = "unknown"
        self.park_sent_for_low_battery = False
        self.events: deque[dict[str, Any]] = deque(maxlen=80)
        self.battery_config = {
            "enabled": False,
            "auto_park": True,
            "divider": 11.0,
            "warn_v": 10.8,
            "critical_v": 10.2,
            "shutdown_v": 10.0,
        }
        self.autonomy = AutonomyManager(self)
        self.monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.monitor_thread.start()

    def add_event(self, level: str, message: str) -> None:
        self.events.appendleft(
            {
                "t_ms": now_ms(),
                "level": level,
                "message": message,
            }
        )

    def ports(self) -> list[dict[str, Any]]:
        if list_ports is None:
            return []
        out = []
        for port in list_ports.comports():
            out.append(
                {
                    "device": port.device,
                    "description": port.description,
                    "vid": port.vid,
                    "pid": port.pid,
                    "is_teensy": port.vid == 0x16C0 and port.pid == 0x0483,
                }
            )
        return out

    def connect(self, port: str | None = None) -> dict[str, Any]:
        with self.lock:
            self.disconnect(add_log=False)
            selected = port or autodetect_teensy_port()
            if not selected:
                raise RuntimeError("Teensy COM port bulunamadi.")
            link = TeensyLink(selected, 115200)
            self.link = link
            self.port = selected
            self.connected_at_ms = now_ms()
            self.last_error = ""
            self.latest_telemetry = None
            self.latest_seen_ms = None
            ping = link.request({"cmd": "ping"}, timeout=1.5)
            try:
                self._send_battery_config_locked(clear_latch=True)
            except Exception as exc:
                self.last_error = "battery_config uygulanamadi; Teensy firmware eski olabilir."
                self.add_event("warn", self.last_error)
            self.add_event("ok", f"Baglandi: {selected}")
            return {"ok": True, "port": selected, "ping": ping}

    def disconnect(self, add_log: bool = True) -> None:
        if self.link is not None:
            try:
                self.link.send({"cmd": "soft_stop"})
                self.link.send({"cmd": "hold"})
            except Exception:
                pass
            try:
                self.link.close()
            except Exception:
                pass
        self.link = None
        self.port = ""
        self.connected_at_ms = None
        self.latest_telemetry = None
        self.latest_seen_ms = None
        self.park_sent_for_low_battery = False
        self.last_error = ""
        if add_log:
            self.add_event("info", "Baglanti kapatildi; motorlar hold modunda birakildi")

    def command(self, name: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        payload = payload or {}
        with self.lock:
            if name == "estop":
                stopped_autonomy = False
                if self.autonomy.proc is not None and self.autonomy.proc.poll() is None:
                    self.autonomy.stop()
                    stopped_autonomy = True
                    time.sleep(0.7)
                if self.link is None:
                    self.connect(self.autonomy.last_port or None)
                assert self.link is not None
                self.link.send({"cmd": "stop"})
                self.link.send({"cmd": "en", "on": 0})
                self.add_event("danger", "E-stop: otonom durdu + stop + disable")
                return {
                    "ok": True,
                    "stopped_autonomy": stopped_autonomy,
                    "sent": [{"cmd": "stop"}, {"cmd": "en", "on": 0}],
                }
            if self.link is None:
                raise RuntimeError("Teensy bagli degil.")
            if name == "enable":
                req = {"cmd": "en", "on": 1}
            elif name == "disable":
                req = {"cmd": "en", "on": 0}
            elif name == "hold":
                req = {"cmd": "hold"}
            elif name == "soft_stop":
                req = {"cmd": "soft_stop"}
            elif name == "park":
                req = {
                    "cmd": "park",
                    "v": float(payload.get("v", 3.0)),
                    "a": float(payload.get("a", 6.0)),
                }
                self.park_sent_for_low_battery = False
            elif name == "tmc_status":
                req = {"cmd": "tmc_status"}
            elif name == "battery_status":
                req = {"cmd": "battery_status"}
            else:
                raise RuntimeError(f"Bilinmeyen komut: {name}")
            res = self.link.request(req, timeout=1.5)
            self.add_event("info", f"Komut: {name}")
            return {"ok": True, "response": res}

    def update_battery_config(self, data: dict[str, Any]) -> dict[str, Any]:
        with self.lock:
            for key in ("enabled", "auto_park"):
                if key in data:
                    self.battery_config[key] = bool(data[key])
            for key in ("divider", "warn_v", "critical_v", "shutdown_v"):
                if key in data:
                    self.battery_config[key] = float(data[key])

            self.park_sent_for_low_battery = False
            response = self._send_battery_config_locked(clear_latch=bool(data.get("clear_latch", False)))
            self.add_event("info", "Batarya esikleri guncellendi")
            return {"ok": True, "response": response, "config": self.battery_config}

    def _send_battery_config_locked(self, clear_latch: bool = False) -> dict[str, Any] | None:
        if self.link is None:
            return None
        payload = {
            "cmd": "battery_config",
            "enabled": 1 if self.battery_config["enabled"] else 0,
            "auto_park": 1 if self.battery_config["auto_park"] else 0,
            "divider": self.battery_config["divider"],
            "warn_v": self.battery_config["warn_v"],
            "critical_v": self.battery_config["critical_v"],
            "shutdown_v": self.battery_config["shutdown_v"],
            "clear_latch": 1 if clear_latch else 0,
        }
        return self.link.request(payload, timeout=1.5)

    def state(self) -> dict[str, Any]:
        with self.lock:
            telemetry = dict(self.latest_telemetry or {})
            battery = self._battery_status_locked(telemetry)
            connected = self.link is not None
            stale_ms = None
            if self.latest_seen_ms is not None:
                stale_ms = now_ms() - self.latest_seen_ms
            return {
                "connected": connected,
                "port": self.port,
                "connected_at_ms": self.connected_at_ms,
                "last_error": self.last_error,
                "telemetry": telemetry,
                "telemetry_age_ms": stale_ms,
                "battery": battery,
                "battery_config": dict(self.battery_config),
                "events": list(self.events),
                "ports": self.ports(),
                "autonomy": self.autonomy.state(),
                "phone_stream_url": _read_phone_stream_url(),
                "camera": self.autonomy.get_camera_config(),
            }

    def _battery_status_locked(self, telemetry: dict[str, Any]) -> dict[str, Any]:
        voltage = telemetry.get("battery_v")
        sensor = bool(telemetry.get("battery_sensor", False)) or bool(self.battery_config["enabled"])
        level = "no_sensor"
        message = "Sensor yok"
        if isinstance(voltage, (int, float)):
            if voltage <= float(self.battery_config["shutdown_v"]):
                level = "shutdown"
                message = "Kapatma esigi"
            elif voltage <= float(self.battery_config["critical_v"]):
                level = "critical"
                message = "Kritik voltaj"
            elif voltage <= float(self.battery_config["warn_v"]):
                level = "warn"
                message = "Dusuk voltaj"
            else:
                level = "ok"
                message = "Normal"
        elif not sensor:
            level = "no_sensor"
            message = "A0 batarya sensoru kapali"

        return {
            "level": level,
            "message": message,
            "voltage": voltage,
            "sensor": sensor,
            "auto_park_armed": bool(self.battery_config["auto_park"]),
            "park_sent": self.park_sent_for_low_battery,
        }

    def _monitor_loop(self) -> None:
        while True:
            time.sleep(0.12)
            with self.lock:
                if self.link is None:
                    continue
                telemetry = self.link.latest_telemetry
                if telemetry:
                    self.latest_telemetry = telemetry
                    self.latest_seen_ms = now_ms()
                    battery = self._battery_status_locked(telemetry)
                    level = battery["level"]
                    if level != self.last_battery_level:
                        self.last_battery_level = level
                        if level in {"warn", "critical", "shutdown"}:
                            self.add_event(level, f"{battery['message']}: {battery['voltage']:.2f} V")
                    if (
                        level in {"critical", "shutdown"}
                        and self.battery_config["auto_park"]
                        and not self.park_sent_for_low_battery
                    ):
                        try:
                            self.link.send({"cmd": "park", "v": 3.0, "a": 6.0})
                            self.park_sent_for_low_battery = True
                            self.add_event("danger", "Auto-park gonderildi")
                        except Exception as exc:
                            self.last_error = str(exc)
                            self.add_event("danger", f"Auto-park hatasi: {exc}")


dashboard = SafetyDashboard()


class Handler(BaseHTTPRequestHandler):
    server_version = "RobotKOLSafetyDashboard/1.0"

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        if parsed.path == "/api/state":
            return self._json(200, dashboard.state())
        if parsed.path == "/api/ports":
            return self._json(200, {"ports": dashboard.ports()})
        if parsed.path == "/api/autonomy/config":
            return self._json(200, dashboard.autonomy.get_autonomy_config())
        if parsed.path == "/api/camera":
            return self._json(200, dashboard.autonomy.get_camera_config())
        if parsed.path == "/api/camera/test":
            return self._json(200, _probe_camera_url(_read_phone_stream_url()))
        if parsed.path == "/":
            return self._send_file(STATIC_ROOT / "index.html")
        safe_path = parsed.path.lstrip("/")
        target = (STATIC_ROOT / safe_path).resolve()
        if STATIC_ROOT.resolve() not in target.parents and target != STATIC_ROOT.resolve():
            return self._json(403, {"ok": False, "error": "forbidden"})
        if target.is_file():
            return self._send_file(target)
        return self._json(404, {"ok": False, "error": "not found"})

    def do_POST(self) -> None:  # noqa: N802
        try:
            data = self._read_json()
            parsed = urlparse(self.path)
            if parsed.path == "/api/connect":
                return self._json(200, dashboard.connect(data.get("port") or None))
            if parsed.path == "/api/disconnect":
                dashboard.disconnect()
                return self._json(200, {"ok": True})
            if parsed.path == "/api/command":
                return self._json(200, dashboard.command(str(data.get("name", "")), data))
            if parsed.path == "/api/battery":
                return self._json(200, dashboard.update_battery_config(data))
            if parsed.path == "/api/camera":
                return self._json(200, dashboard.autonomy.set_camera_config(data))
            if parsed.path == "/api/camera/test":
                return self._json(200, _probe_camera_url(str(data.get("url") or _read_phone_stream_url())))
            if parsed.path == "/api/autonomy/start":
                return self._json(200, dashboard.autonomy.start(
                    config_path=data.get("config") or None,
                    port=data.get("port") or None,
                ))
            if parsed.path == "/api/autonomy/stop":
                return self._json(200, dashboard.autonomy.stop())
            if parsed.path == "/api/autonomy/auto_home":
                return self._json(200, dashboard.autonomy.auto_home())
            if parsed.path == "/api/autonomy/config":
                return self._json(200, dashboard.autonomy.set_autonomy_config(data))
            return self._json(404, {"ok": False, "error": "not found"})
        except Exception as exc:
            dashboard.last_error = str(exc)
            dashboard.add_event("danger", str(exc))
            return self._json(500, {"ok": False, "error": str(exc)})

    def log_message(self, format: str, *args: Any) -> None:
        return

    def _read_json(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0") or 0)
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        return json.loads(raw.decode("utf-8"))

    def _json(self, status: int, payload: dict[str, Any]) -> None:
        raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def _send_file(self, path: Path) -> None:
        raw = path.read_bytes()
        content_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="RobotKOL local safety dashboard")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8790)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"RobotKOL Safety Dashboard: http://{args.host}:{args.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        dashboard.disconnect(add_log=False)
        server.server_close()


if __name__ == "__main__":
    main()
