"""RobotKOL Final Rapor Sekilleri Olusturucu.

build_final_report.py icinden cagrilir. matplotlib ile 5 sema/figur
uretip rapor_sekiller/ altina PNG olarak yazar:

    sekil1_sistem_mimarisi.png   - Blok diyagrami
    sekil2_state_machine.png     - Kontrol algoritmasi durum makinesi
    sekil3_eklem_zinciri.png     - Mekanik eklem zigzag dizilimi
    sekil4_boot_once_homing.png  - Encoder boot-once veri akisi
    sekil5_hata_vektoru.png      - Goruntu duzleminde e_x, e_y, e_h
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
import numpy as np


OUT_DIR = Path(__file__).resolve().parent / "rapor_sekiller"


def _save(fig, name: str) -> Path:
    OUT_DIR.mkdir(exist_ok=True)
    path = OUT_DIR / name
    fig.savefig(path, dpi=160, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return path


def _block(ax, x, y, w, h, text, color="#E8EEF7", edge="#14253D",
           text_color="#14253D", font_size=10):
    box = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.04,rounding_size=0.08",
        linewidth=1.4, edgecolor=edge, facecolor=color,
    )
    ax.add_patch(box)
    ax.text(x + w / 2, y + h / 2, text,
            ha="center", va="center",
            fontsize=font_size, color=text_color, wrap=True)


def _arrow(ax, x1, y1, x2, y2, label=None, color="#14253D",
           label_pos=0.5, label_color="#14253D", label_size=8):
    arr = FancyArrowPatch(
        (x1, y1), (x2, y2),
        arrowstyle="-|>", mutation_scale=15,
        linewidth=1.3, color=color,
    )
    ax.add_patch(arr)
    if label is not None:
        lx = x1 + (x2 - x1) * label_pos
        ly = y1 + (y2 - y1) * label_pos
        ax.text(lx, ly, label, ha="center", va="center",
                fontsize=label_size, color=label_color,
                bbox=dict(facecolor="white", edgecolor="none", pad=1.5))


# --------------------------------------------------------------------------- #
# Sekil 1: Sistem mimarisi blok diyagrami
# --------------------------------------------------------------------------- #
def sekil1_sistem_mimarisi() -> Path:
    fig, ax = plt.subplots(figsize=(10, 5.5))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 6)
    ax.axis("off")

    # Telefon
    _block(ax, 0.2, 4.5, 1.6, 1.0,
           "Telefon\n(IP Webcam)", color="#FFE9CC", edge="#B26900")
    # PC
    _block(ax, 2.5, 3.5, 2.8, 2.0,
           "PC (Windows)\nPython + OpenCV +\nMediaPipe Face Detector\nKontrol algoritmasi (10 Hz)",
           color="#D8E8FF", edge="#1F4E91")
    # Teensy
    _block(ax, 6.2, 3.5, 2.6, 2.0,
           "Teensy 4.0\nAccelStepper + TMC UART\nWatchdog (500 ms)\nTelemetri (20 Hz)",
           color="#E1F5D7", edge="#2E6B1F")
    # Motorlar
    _block(ax, 9.0, 4.7, 0.9, 0.8, "NEMA17\nx 4", color="#FFD9D9", edge="#8B1818")
    _block(ax, 9.0, 3.8, 0.9, 0.6, "Servo S1", color="#FFD9D9", edge="#8B1818")

    # Encoderlar
    _block(ax, 6.2, 1.0, 2.6, 1.0,
           "AS5600 x 4 (gearbox onunde)\n+ PCA9548A I2C anahtari\n[kanal 1, 2, 4, 6]",
           color="#F1E1FF", edge="#5D2E91", font_size=9)
    # Dashboard
    _block(ax, 2.5, 1.0, 2.8, 1.0,
           "Web Dashboard\n(localhost:8790)\nBAŞLAT / DURDUR / TELEMETRİ",
           color="#FFFCD7", edge="#8B7918", font_size=9)
    # Kamera onizleme cikti
    _block(ax, 0.2, 1.5, 1.6, 1.0,
           "Telefon\nMJPEG onizleme", color="#FFE9CC", edge="#B26900", font_size=9)

    # Oklar
    _arrow(ax, 1.85, 5.0, 2.5, 5.0, "HTTP MJPEG\n(yerel WiFi)", label_pos=0.5)
    _arrow(ax, 5.3, 4.5, 6.2, 4.5, "USB-Serial\nJSON (10 Hz)", label_pos=0.5)
    _arrow(ax, 8.8, 5.0, 9.0, 5.0)
    _arrow(ax, 8.8, 4.2, 9.0, 4.2)
    _arrow(ax, 7.5, 3.5, 7.5, 2.0, "I2C\n(boot-once)", label_pos=0.5, label_size=8)
    _arrow(ax, 5.3, 4.0, 6.2, 4.0)  # PC -> Teensy ack
    _arrow(ax, 6.2, 3.7, 5.3, 3.7, label="telemetri", label_pos=0.5, label_size=8)

    # Dashboard - PC
    _arrow(ax, 3.9, 2.0, 3.9, 3.5)
    _arrow(ax, 1.0, 2.5, 1.0, 4.5)
    _arrow(ax, 1.8, 2.0, 2.5, 2.0)

    ax.set_title("RobotKOL sistem mimarisi",
                 fontsize=12, pad=12, color="#14253D")
    return _save(fig, "sekil1_sistem_mimarisi.png")


# --------------------------------------------------------------------------- #
# Sekil 2: Kontrol algoritmasi durum makinesi
# --------------------------------------------------------------------------- #
def sekil2_state_machine() -> Path:
    fig, ax = plt.subplots(figsize=(10, 5.5))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 6)
    ax.axis("off")

    # Durumlar
    _block(ax, 0.5, 3.0, 1.8, 0.9, "IDLE\n(BAŞLAT bekler)",
           color="#E0E0E0", edge="#444")
    _block(ax, 3.0, 3.0, 1.8, 0.9, "TRACKING\n(yüz var, takip)",
           color="#D5F4D5", edge="#2E7D32")
    _block(ax, 5.5, 3.0, 1.8, 0.9, "LOST_HOLD\n(<= 1500 ms)",
           color="#FFF4CC", edge="#B28200")
    _block(ax, 8.0, 3.0, 1.8, 0.9, "LOST\n(> 5000 ms)",
           color="#FFD9D9", edge="#8B1818")
    _block(ax, 5.5, 1.0, 1.8, 0.9, "PARKING\n(park komutu)",
           color="#E0E0FF", edge="#33369B")
    _block(ax, 3.0, 1.0, 1.8, 0.9, "ESTOP\n(yazılımsal)",
           color="#FFD9D9", edge="#8B1818")

    # Gecisler
    _arrow(ax, 2.3, 3.45, 3.0, 3.45, "yüz tespit", label_pos=0.5, label_size=8)
    _arrow(ax, 4.8, 3.55, 5.5, 3.55, "yüz kayıp", label_pos=0.5, label_size=8)
    _arrow(ax, 5.5, 3.35, 4.8, 3.35, "yüz geri", label_pos=0.5, label_size=8)
    _arrow(ax, 7.3, 3.45, 8.0, 3.45, "timeout", label_pos=0.5, label_size=8)
    _arrow(ax, 8.9, 2.95, 6.4, 1.9, "park", label_pos=0.5, label_size=8)
    _arrow(ax, 6.4, 1.9, 4.8, 1.45, "DUR", label_pos=0.5, label_size=8)
    _arrow(ax, 3.9, 1.45, 3.9, 0.0)
    _arrow(ax, 8.9, 3.0, 3.9, 1.45, "Acil dur\n(stop+en=0)",
           label_pos=0.55, label_size=8, color="#8B1818")

    # IDLE -> ESTOP geri donus
    _arrow(ax, 3.9, 1.9, 1.4, 3.0, "kapanış", label_pos=0.5, label_size=8)

    ax.set_title("Otonom yüz takibi kontrol durum makinesi",
                 fontsize=12, pad=12, color="#14253D")
    return _save(fig, "sekil2_state_machine.png")


# --------------------------------------------------------------------------- #
# Sekil 3: Mekanik eklem zigzag dizilimi
# --------------------------------------------------------------------------- #
def sekil3_eklem_zinciri() -> Path:
    fig, ax = plt.subplots(figsize=(9, 7))
    ax.set_xlim(-1.5, 4)
    ax.set_ylim(0, 9)
    ax.set_aspect("equal")
    ax.axis("off")

    # Zemin
    ax.plot([-1.5, 4], [0.4, 0.4], color="#666", linewidth=1.5)
    for x in np.linspace(-1.3, 3.8, 22):
        ax.plot([x, x - 0.15], [0.4, 0.25], color="#666", linewidth=0.6)

    # Taban gobegi
    base = patches.Rectangle((-0.4, 0.4), 0.8, 0.6,
                             facecolor="#444", edgecolor="black")
    ax.add_patch(base)
    ax.text(0, 0.7, "Taban", ha="center", va="center",
            color="white", fontsize=9, weight="bold")

    # Link 1: taban -> J1 -> J2 (zigzag baslangic)
    joints = [
        (0.0, 1.0,  "J1\n+Z yaw\n(NEMA17)"),
        (-0.4, 2.5, "J2\n-X pitch"),
        ( 0.0, 4.5, "J3\n+X pitch"),
        (-0.4, 6.5, "J4\n-X pitch"),
        ( 0.0, 7.7, "S1\n+Z yaw (servo)"),
    ]

    # Linkleri ciz
    for i in range(len(joints) - 1):
        x1, y1, _ = joints[i]
        x2, y2, _ = joints[i + 1]
        ax.plot([x1, x2], [y1, y2], color="#1F4E91", linewidth=4, solid_capstyle="round")

    # S1 -> tepsi
    ax.plot([0.0, 0.5], [7.7, 8.2], color="#1F4E91", linewidth=4, solid_capstyle="round")
    # Tepsi
    tray = patches.Rectangle((0.2, 8.1), 1.6, 0.4,
                             facecolor="#888", edgecolor="black")
    ax.add_patch(tray)
    ax.text(1.0, 8.3, "Taşıyıcı tepsi", ha="center", va="center",
            fontsize=9, color="white")
    # Telefon
    phone = patches.Rectangle((0.6, 8.5), 0.8, 0.4,
                              facecolor="#333", edgecolor="black")
    ax.add_patch(phone)
    ax.text(1.0, 8.7, "Telefon", ha="center", va="center",
            fontsize=8, color="white")

    # Eklemler
    for x, y, label in joints:
        circ = patches.Circle((x, y), 0.25, facecolor="#FFE9CC",
                              edgecolor="#B26900", linewidth=1.5, zorder=5)
        ax.add_patch(circ)
        ax.text(x + 0.5, y, label, ha="left", va="center",
                fontsize=9, color="#14253D")

    # Eksenler
    ax.annotate("", xy=(3.6, 1.0), xytext=(2.8, 1.0),
                arrowprops=dict(arrowstyle="->", color="black"))
    ax.text(3.7, 1.0, "X", fontsize=10, weight="bold")
    ax.annotate("", xy=(2.8, 1.8), xytext=(2.8, 1.0),
                arrowprops=dict(arrowstyle="->", color="black"))
    ax.text(2.8, 1.95, "Z", fontsize=10, weight="bold")

    # Aciklama
    ax.text(-1.3, 8.5,
            "Zigzag dizilim:\nJ2 -X, J3 +X, J4 -X\n(vektör-link FK)",
            fontsize=9, color="#14253D",
            bbox=dict(facecolor="#FFFCD7", edgecolor="#8B7918"))

    ax.set_title("RobotKOL mekanik eklem zinciri (sıfır poz)",
                 fontsize=12, pad=12, color="#14253D")
    return _save(fig, "sekil3_eklem_zinciri.png")


# --------------------------------------------------------------------------- #
# Sekil 4: Encoder boot-once homing veri akisi
# --------------------------------------------------------------------------- #
def sekil4_boot_once_homing() -> Path:
    fig, ax = plt.subplots(figsize=(10, 5.5))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 6)
    ax.axis("off")

    # Adimlar
    _block(ax, 0.2, 4.5, 2.3, 1.0,
           "1. Robot manuel olarak\nreferans poza alınır",
           color="#E1F5D7", edge="#2E6B1F", font_size=9)
    _block(ax, 2.9, 4.5, 2.3, 1.0,
           "2. Teensy reset\nboot sırasında her\nAS5600 bir kez okunur",
           color="#D8E8FF", edge="#1F4E91", font_size=9)
    _block(ax, 5.6, 4.5, 2.3, 1.0,
           "3. Telemetri\nenc_deg [4]\n(motor şaftı açısı)",
           color="#D8E8FF", edge="#1F4E91", font_size=9)
    _block(ax, 0.2, 2.4, 2.3, 1.0,
           "4. PC: cal_zero_park.py\n2.5 s pencerede\nortalama -> raw_zero_deg",
           color="#FFE9CC", edge="#B26900", font_size=9)
    _block(ax, 2.9, 2.4, 2.3, 1.0,
           "5. encoder_calibration.\njson DOSYAYA YAZ",
           color="#FFE9CC", edge="#B26900", font_size=9)
    _block(ax, 5.6, 2.4, 2.3, 1.0,
           "6. Sonraki açılış:\njoint_deg = wrap_180(\n  enc - raw_zero) / 28.4",
           color="#FFE9CC", edge="#B26900", font_size=9)
    _block(ax, 0.2, 0.3, 4.0, 1.0,
           "7. set_pos JSON -> Teensy\nstepper.setCurrentPosition()",
           color="#E1F5D7", edge="#2E6B1F", font_size=9)
    _block(ax, 4.6, 0.3, 4.0, 1.0,
           "8. Loop'ta encoder OKUMA YOK\nI2C bus serbest -> step döngüsü temiz",
           color="#E1F5D7", edge="#2E6B1F", font_size=9)

    # Oklar
    _arrow(ax, 2.5, 5.0, 2.9, 5.0)
    _arrow(ax, 5.2, 5.0, 5.6, 5.0)
    _arrow(ax, 6.7, 4.5, 6.7, 3.4)
    _arrow(ax, 5.6, 2.9, 5.2, 2.9)
    _arrow(ax, 2.9, 2.9, 2.5, 2.9)
    _arrow(ax, 1.3, 2.4, 1.3, 1.3)
    _arrow(ax, 4.2, 0.8, 4.6, 0.8)

    # PC vs Teensy renkleri legendi
    pc_p = patches.Patch(facecolor="#FFE9CC", edgecolor="#B26900", label="PC adımı")
    teensy_p = patches.Patch(facecolor="#E1F5D7", edgecolor="#2E6B1F", label="Teensy adımı")
    boot_p = patches.Patch(facecolor="#D8E8FF", edgecolor="#1F4E91", label="Boot okuma")
    ax.legend(handles=[teensy_p, pc_p, boot_p], loc="upper right",
              fontsize=9, frameon=True)

    ax.set_title("Encoder boot-once homing veri akışı",
                 fontsize=12, pad=12, color="#14253D")
    return _save(fig, "sekil4_boot_once_homing.png")


# --------------------------------------------------------------------------- #
# Sekil 5: Hata vektoru e_x, e_y, e_h
# --------------------------------------------------------------------------- #
def sekil5_hata_vektoru() -> Path:
    fig, ax = plt.subplots(figsize=(8, 6))
    # Kamera kare
    frame = patches.Rectangle((0, 0), 640, 480,
                              linewidth=2, edgecolor="#14253D",
                              facecolor="#F4F4F4")
    ax.add_patch(frame)

    # Hedef bolge (cross)
    target_x = 320  # 0.5 * 640
    target_y = 480 - 480 * 0.42  # y_ref = 0.42, but y axis inverted in image
    h_ref = 0.28 * 480  # yuz kutusu yuksekligi hedef
    ref_box_x = target_x - 0.18 * 640 / 2
    ref_box_y = target_y - h_ref / 2
    ref_box = patches.Rectangle((ref_box_x, ref_box_y),
                                0.18 * 640, h_ref,
                                linewidth=2, linestyle="--",
                                edgecolor="#2E7D32", facecolor="none")
    ax.add_patch(ref_box)
    ax.plot(target_x, target_y, "+", color="#2E7D32", markersize=14, markeredgewidth=2)
    ax.text(target_x + 8, target_y + 12, "(x_ref, y_ref)",
            color="#2E7D32", fontsize=9)

    # Olculen yuz (cinli)
    face_cx, face_cy = 410, 230  # saga ve asagiya kaymis
    face_h = 0.22 * 480  # h_ref'den kucuk -> uzaklasma
    face_w = face_h * 0.78
    face_box = patches.Rectangle((face_cx - face_w / 2, face_cy - face_h / 2),
                                 face_w, face_h,
                                 linewidth=2, edgecolor="#1F4E91",
                                 facecolor="#D8E8FF", alpha=0.6)
    ax.add_patch(face_box)
    ax.plot(face_cx, face_cy, "x", color="#1F4E91", markersize=12, markeredgewidth=2)
    ax.text(face_cx + 8, face_cy + 14, "(x_face, y_face)",
            color="#1F4E91", fontsize=9)

    # Hata oklari
    ax.annotate("", xy=(face_cx, target_y), xytext=(target_x, target_y),
                arrowprops=dict(arrowstyle="->", color="red", linewidth=2))
    ax.text((face_cx + target_x) / 2, target_y - 15, "e_x = +0.14",
            color="red", fontsize=10, ha="center", weight="bold")

    ax.annotate("", xy=(face_cx, face_cy), xytext=(face_cx, target_y),
                arrowprops=dict(arrowstyle="->", color="red", linewidth=2))
    ax.text(face_cx + 8, (face_cy + target_y) / 2, "e_y = -0.11",
            color="red", fontsize=10, weight="bold")

    # e_h gosterimi (tarafsiz kutu boyutu farki)
    ax.text(40, 60,
            "e_h = h_face - h_ref\n     = 0.22 - 0.28\n     = -0.06\n(yüz hedeften küçük,\n uzak görülüyor)",
            color="red", fontsize=10,
            bbox=dict(facecolor="#FFE9CC", edgecolor="#B26900"))

    # Intent ciktilari
    ax.text(360, 60,
            "yaw_intent      = +0.78 (sağa dön)\n"
            "vertical_intent = -0.55 (yukarı git)\n"
            "distance_intent = +0.30 (yaklaş)",
            color="#14253D", fontsize=10,
            bbox=dict(facecolor="#FFFCD7", edgecolor="#8B7918"))

    ax.set_xlim(-20, 660)
    ax.set_ylim(-20, 500)
    ax.invert_yaxis()
    ax.set_xlabel("x (piksel)")
    ax.set_ylabel("y (piksel)")
    ax.set_aspect("equal")
    ax.set_title("Görüntü düzleminde hata vektörü (e_x, e_y, e_h)",
                 fontsize=12, pad=12, color="#14253D")
    return _save(fig, "sekil5_hata_vektoru.png")


# --------------------------------------------------------------------------- #
# Tum sekilleri uret
# --------------------------------------------------------------------------- #
def generate_all() -> list[Path]:
    return [
        sekil1_sistem_mimarisi(),
        sekil2_state_machine(),
        sekil3_eklem_zinciri(),
        sekil4_boot_once_homing(),
        sekil5_hata_vektoru(),
    ]


if __name__ == "__main__":
    paths = generate_all()
    for p in paths:
        print(f"Yazildi: {p}")
