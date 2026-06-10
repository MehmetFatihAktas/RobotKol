"""RobotKOL — telefon kamerasından yüz takip prototipi.

Telefondaki IP Webcam (Pavel Khlebovich) uygulamasının MJPEG akışını okur,
OpenCV ile yüz tespiti yapar ve yüz bbox genişliğinden kabaca mesafe tahmini
gösterir. Henüz Teensy'e komut göndermez — sadece görselleştirme.

Mesafe modeli (pinhole monoküler):
    distance_cm = (KNOWN_FACE_WIDTH_CM * FOCAL_PX) / face_width_px

`FOCAL_PX` cihaza bağlıdır; default 800 sadece kaba başlangıç değeri. Doğru
mesafe için kalibrasyon gerekli: yüzünü tam karşıda BILDIĞIN bir mesafede
tut (örn. 50 cm), ekrandaki `fw=...` değerini oku, sonra:

    FOCAL_PX = (fw * mesafe_cm) / FACE_WIDTH_CM

Sonucu `--focal` argümanı ile geri besle.

Kullanım:
    python face_track.py --source http://192.168.1.64:8080/video
    python face_track.py --source http://192.168.1.64:8080/video --focal 950
    python face_track.py --source 0   # USB kamera için

Klavye:
    q veya ESC : çık
    s          : ekran görüntüsü kaydet (face_track_<ts>.png)
"""

from __future__ import annotations

import argparse
import os
import time
from pathlib import Path

import cv2


# --------------------------------------------------------------------------- #
# Yardımcılar
# --------------------------------------------------------------------------- #

def estimate_distance_cm(
    face_width_px: float,
    focal_px: float,
    real_face_width_cm: float,
) -> float | None:
    """Pinhole modeli: d = (W * f) / w_px. Pixel <= 0 ise None."""
    if face_width_px <= 0:
        return None
    return (real_face_width_cm * focal_px) / face_width_px


def open_capture(source: str) -> cv2.VideoCapture:
    """`source` int gibi görünüyorsa USB index, değilse URL/dosya yolu."""
    try:
        idx = int(source)
        cap = cv2.VideoCapture(idx, cv2.CAP_DSHOW)
    except ValueError:
        # IP Webcam MJPEG akışı için FFMPEG backend en stabil olanı.
        cap = cv2.VideoCapture(source, cv2.CAP_FFMPEG)
    return cap


def draw_hud(
    frame,
    fps: float,
    focal_px: float,
    face_count: int,
) -> None:
    h, w = frame.shape[:2]
    # Merkez çizgileri
    cv2.line(frame, (w // 2, 0), (w // 2, h), (80, 80, 80), 1)
    cv2.line(frame, (0, h // 2), (w, h // 2), (80, 80, 80), 1)
    # HUD metni
    cv2.putText(
        frame,
        f"FPS {fps:5.1f}  faces {face_count}  focal {focal_px:.0f}px",
        (10, 28),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.65,
        (0, 255, 255),
        2,
        cv2.LINE_AA,
    )


def draw_face(
    frame,
    x: int,
    y: int,
    fw: int,
    fh: int,
    dist_cm: float | None,
) -> None:
    h, w = frame.shape[:2]
    cx, cy = x + fw // 2, y + fh // 2
    dx, dy = cx - w // 2, cy - h // 2

    # Bbox + merkez nokta
    cv2.rectangle(frame, (x, y), (x + fw, y + fh), (0, 255, 0), 2)
    cv2.circle(frame, (cx, cy), 4, (0, 0, 255), -1)

    # Üst etiket: mesafe
    dist_txt = f"~{dist_cm:.0f} cm" if dist_cm is not None else "?"
    cv2.putText(
        frame,
        f"{dist_txt}  fw={fw}px",
        (x, max(0, y - 8)),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.55,
        (0, 255, 0),
        2,
        cv2.LINE_AA,
    )

    # Alt etiket: merkez offset (robot kontrolü için ön-veri)
    cv2.putText(
        frame,
        f"dx={dx:+d} dy={dy:+d}",
        (x, min(h - 5, y + fh + 18)),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.5,
        (255, 200, 0),
        1,
        cv2.LINE_AA,
    )


# --------------------------------------------------------------------------- #
# Ana akış
# --------------------------------------------------------------------------- #

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Telefon kamerasından yüz tespit + kaba mesafe tahmini",
    )
    parser.add_argument(
        "--source",
        default="http://192.168.1.64:8080/video",
        help="Video kaynağı: IP Webcam URL veya USB index (örn. 0)",
    )
    parser.add_argument(
        "--focal",
        type=float,
        default=800.0,
        help="Pinhole focal length (pixel cinsi). Kalibrasyondan sonra güncelle.",
    )
    parser.add_argument(
        "--face-width-cm",
        type=float,
        default=14.0,
        help="Hedef yüz genişliği (cm). Default 14, çocuk için 11-12 koy.",
    )
    parser.add_argument(
        "--min-face",
        type=int,
        default=60,
        help="Algılanacak minimum yüz kenarı (px)",
    )
    parser.add_argument(
        "--no-display",
        action="store_true",
        help="Pencere açma, sadece konsola yaz (headless test).",
    )
    args = parser.parse_args()

    # Haar Cascade — OpenCV ile geliyor, ek indirme yok
    cascade_path = (
        Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml"
    )
    if not cascade_path.exists():
        raise SystemExit(f"Haar cascade bulunamadı: {cascade_path}")
    face_cascade = cv2.CascadeClassifier(str(cascade_path))

    print(f"[face_track] Source: {args.source}")
    cap = open_capture(args.source)
    if not cap.isOpened():
        raise SystemExit(
            f"Video kaynağı açılamadı: {args.source}\n"
            "  - Telefonda IP Webcam server çalışıyor mu?\n"
            "  - Aynı WiFi'da mısın?\n"
            "  - URL'in sonunda /video olmalı"
        )

    # MJPEG buffer'sız modunu zorla — gecikme azaltır
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

    last_t = time.monotonic()
    fps_smooth = 0.0
    last_log_t = 0.0

    try:
        while True:
            ok, frame = cap.read()
            if not ok or frame is None:
                # Stream takıldıysa kısa bekle, tekrar dene
                time.sleep(0.05)
                continue

            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = face_cascade.detectMultiScale(
                gray,
                scaleFactor=1.2,
                minNeighbors=5,
                minSize=(args.min_face, args.min_face),
            )

            # FPS
            now = time.monotonic()
            dt = now - last_t
            last_t = now
            inst_fps = 1.0 / dt if dt > 0 else 0.0
            fps_smooth = 0.9 * fps_smooth + 0.1 * inst_fps

            # En büyük yüzü seç (genelde kullanıcının yüzü en yakın olan)
            primary = None
            if len(faces) > 0:
                primary = max(faces, key=lambda f: f[2] * f[3])

            # Konsol log (saniyede 1 kere)
            if primary is not None and now - last_log_t > 1.0:
                x, y, fw, fh = primary
                d = estimate_distance_cm(fw, args.focal, args.face_width_cm)
                h, w = frame.shape[:2]
                dx = (x + fw // 2) - w // 2
                dy = (y + fh // 2) - h // 2
                d_txt = f"{d:.1f} cm" if d is not None else "?"
                print(
                    f"[face] fw={fw}px d={d_txt} dx={dx:+d} dy={dy:+d} fps={fps_smooth:.1f}",
                    flush=True,
                )
                last_log_t = now

            if not args.no_display:
                # Tüm yüzleri çiz, ama mesafe etiketini sadece primary'e koy
                for (x, y, fw, fh) in faces:
                    is_primary = primary is not None and (x, y, fw, fh) == tuple(primary)
                    dist = (
                        estimate_distance_cm(fw, args.focal, args.face_width_cm)
                        if is_primary
                        else None
                    )
                    draw_face(frame, x, y, fw, fh, dist)

                draw_hud(frame, fps_smooth, args.focal, len(faces))
                cv2.imshow("RobotKOL face track", frame)

                key = cv2.waitKey(1) & 0xFF
                if key == ord("q") or key == 27:
                    break
                if key == ord("s"):
                    ts = time.strftime("%Y%m%d_%H%M%S")
                    out = f"face_track_{ts}.png"
                    cv2.imwrite(out, frame)
                    print(f"[face_track] Saved {out}")

    finally:
        cap.release()
        if not args.no_display:
            cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
