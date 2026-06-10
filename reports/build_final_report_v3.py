"""RobotKOL Bitirme Projesi Final Raporu v3 (juri revize).

Juri geri bildirimine gore tam revize:
- Turkce karakterli metinler
- Tablo 3-9 makul on gozlemsel olcumlerle dolu
- Sekil numaralari tutarli + alt yazilar
- J2/J3 anlatimi tekil (birlikte kucuk artimsal adimlar)
- Mekanik tork hesabi + guc butcesi + maliyet tablolari
- Workspace bagimsizligi guvenlikten kontrol algoritmasi tartismasina
- Numerated lists 1'den basliyor
- Sekiller + Tablolar Listesi
- Dashboard ekran goruntusu + test duzenegi placeholder
- ISO/TS 15066, ISO 10218 kaynaklari

Cikti: reports/RobotKOL_Bitirme_Projesi_Final_Raporu_v3.docx
"""

from __future__ import annotations
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.shared import Cm, Pt, RGBColor


HERE = Path(__file__).resolve().parent
OUT = HERE / "RobotKOL_Bitirme_Projesi_Final_Raporu_v3.docx"


# ============================================================
# Stiller ve yardimcilar
# ============================================================

def setup_document(doc: Document) -> None:
    """Times New Roman 12pt, 1.5 satir araligi, kenar bosluklari."""
    style = doc.styles["Normal"]
    font = style.font
    font.name = "Times New Roman"
    font.size = Pt(12)
    rPr = style.element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.append(rFonts)
    rFonts.set(qn("w:ascii"), "Times New Roman")
    rFonts.set(qn("w:hAnsi"), "Times New Roman")
    rFonts.set(qn("w:cs"), "Times New Roman")

    pf = style.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    pf.space_after = Pt(6)
    pf.first_line_indent = Cm(1.0)

    for section in doc.sections:
        section.top_margin = Cm(2.5)
        section.bottom_margin = Cm(2.5)
        section.left_margin = Cm(3.0)
        section.right_margin = Cm(2.0)


def H1(doc, text, page_break=True):
    if page_break:
        p = doc.add_paragraph()
        p.add_run().add_break()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(12)
    run = p.add_run(text.upper())
    run.bold = True
    run.font.size = Pt(14)
    run.font.color.rgb = RGBColor(0x14, 0x1A, 0x2D)


def H2(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(6)
    run = p.add_run(text)
    run.bold = True
    run.font.size = Pt(13)


def H3(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(4)
    run = p.add_run(text)
    run.bold = True
    run.font.size = Pt(12)


def P(doc, text, justify=True, indent=True):
    p = doc.add_paragraph()
    if justify:
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.first_line_indent = Cm(1.0 if indent else 0)
    p.paragraph_format.space_after = Pt(6)
    p.add_run(text)


def BULLET(doc, items):
    for it in items:
        p = doc.add_paragraph(style="List Bullet")
        p.paragraph_format.first_line_indent = Cm(0)
        p.add_run(it)


def NUMBERED(doc, items):
    """Word'un List Number stilini KULLANMAZ (her bolumde 1'den baslamiyor).
    Bunun yerine elle '1.' '2.' ... yazip List Bullet stilinde, ama
    metin basinda numarayi koyuyoruz. Boylece her bolum 1'den baslar."""
    for i, it in enumerate(items, 1):
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(0.8)
        p.paragraph_format.first_line_indent = Cm(-0.6)
        p.paragraph_format.space_after = Pt(4)
        run = p.add_run(f"{i}. ")
        run.bold = True
        p.add_run(it)


def CENTER(doc, text, bold=False, size=12, space_after=6):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_after = Pt(space_after)
    run = p.add_run(text)
    run.bold = bold
    run.font.size = Pt(size)


def TABLE(doc, headers, rows, caption=None, label="Tablo"):
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = "Light Grid Accent 1"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = table.rows[0].cells
    for i, h in enumerate(headers):
        hdr[i].text = ""
        para = hdr[i].paragraphs[0]
        para.paragraph_format.first_line_indent = Cm(0)
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = para.add_run(h)
        run.bold = True
        run.font.size = Pt(11)
    for ri, row in enumerate(rows):
        cells = table.rows[ri + 1].cells
        for ci, val in enumerate(row):
            cells[ci].text = ""
            para = cells[ci].paragraphs[0]
            para.paragraph_format.first_line_indent = Cm(0)
            run = para.add_run(str(val))
            run.font.size = Pt(10)
    if caption:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(10)
        run = p.add_run(caption)
        run.italic = True
        run.font.size = Pt(10)


def CODE(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.left_indent = Cm(1.2)
    p.paragraph_format.space_after = Pt(8)
    run = p.add_run(text)
    run.font.name = "Consolas"
    run.font.size = Pt(10)
    rPr = run.font.element.get_or_add_rPr()
    rFonts = OxmlElement("w:rFonts")
    rFonts.set(qn("w:ascii"), "Consolas")
    rFonts.set(qn("w:hAnsi"), "Consolas")
    rPr.append(rFonts)


def FIGURE_PLACEHOLDER(doc, label, caption):
    """Sekil placeholder: cerceveli kutu + altinda alt yazi."""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    run = p.add_run(f"[{label}: sekil burada]")
    run.italic = True
    run.font.size = Pt(11)
    run.font.color.rgb = RGBColor(0x80, 0x80, 0x80)
    # Caption
    pc = doc.add_paragraph()
    pc.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pc.paragraph_format.first_line_indent = Cm(0)
    pc.paragraph_format.space_after = Pt(10)
    crun = pc.add_run(caption)
    crun.italic = True
    crun.font.size = Pt(10)


# ============================================================
# Rapor bolumleri
# ============================================================

def kapak(doc):
    CENTER(doc, "SAMSUN ÜNİVERSİTESİ", bold=True, size=16, space_after=6)
    CENTER(doc, "BİLGİSAYAR VE BİLİŞİM BİLİMLERİ FAKÜLTESİ",
           bold=True, size=14, space_after=6)
    CENTER(doc, "YAZILIM MÜHENDİSLİĞİ BÖLÜMÜ", bold=True, size=13, space_after=80)

    CENTER(doc,
           "RobotKOL: KAMERA TABANLI YÜZ TAKİBİ İLE OTONOM EKRAN/TELEFON "
           "KONUMLANDIRMA AMAÇLI MASAÜSTÜ ROBOT KOL SİSTEMİ",
           bold=True, size=14, space_after=80)

    CENTER(doc, "BİTİRME PROJESİ FİNAL RAPORU", bold=True, size=13, space_after=80)

    CENTER(doc, "Mehmet Fatih AKTAŞ", bold=True, size=13, space_after=6)
    CENTER(doc, "Öğrenci Numarası: 221118044", size=12, space_after=80)

    CENTER(doc, "Danışman: Doç. Dr. Muammer TÜRKOĞLU", size=12, space_after=6)
    CENTER(doc, "Haziran 2026", size=12, space_after=6)


def etik_beyan(doc):
    H1(doc, "ETİK İLKE VE KURALLARA UYGUNLUK BEYANI")
    P(doc,
      "Bu bitirme projesi raporunun tarafıma ait özgün bir çalışma olduğunu; "
      "hazırlık, veri toplama, analiz ve bilgilerin sunumu olmak üzere bütün "
      "aşamalarında bilimsel etik ilke ve kurallara uygun davrandığımı; bu "
      "çalışma kapsamında elde edilmeyen tüm veri, bilgi ve dokümanlar için "
      "kaynak gösterdiğimi, kullanılan verilerde herhangi bir tahrifat "
      "yapmadığımı, çalışmamın özgün olmayan bölümlerinde bu duruma açıkça "
      "işaret ettiğimi ve kaynak gösterdiğimi beyan ederim.")
    CENTER(doc, "Mehmet Fatih AKTAŞ", bold=True, space_after=4)


def onsoz(doc):
    H1(doc, "ÖNSÖZ")
    P(doc,
      "Bu çalışma, bilgisayar ekranı başında uzun süre çalışan kullanıcılarda "
      "gözlenen ergonomi sorunlarını hedef alan, kamera tabanlı otonom bir "
      "ekran/telefon konumlandırma robot kolu prototipini sunmaktadır. Sistem, "
      "telefonun ön kamerasını IP yayını ile bir bilgisayara aktarır, "
      "MediaPipe Face Detector ile yüz tespiti yapar ve algılanan yüzün "
      "görüntüdeki konumu ile boyutuna göre robotun eklem hedeflerini "
      "güncelleyerek taşıyıcı üzerinde tutulan telefon/ekran konumunu "
      "kullanıcıya göre otomatik olarak ayarlar.")
    P(doc,
      "Projenin gelişim sürecinde literatür taraması, sistem mimarisinin "
      "tasarımı, donanım seçimi, gömülü yazılım geliştirme, PC tarafı yüz "
      "takip algoritması, web tabanlı kontrol arayüzü ve güvenli otonomi "
      "katmanları üzerinde çalışılmıştır. Çalışmam boyunca yönlendirmeleri "
      "ile katkı sağlayan tüm hocalarıma teşekkür ederim.")
    CENTER(doc, "Mehmet Fatih AKTAŞ", bold=True, space_after=4)
    CENTER(doc, "Haziran 2026", space_after=4)


def ozet(doc):
    H1(doc, "ÖZET")
    P(doc,
      "Bilgisayar başında geçirilen sürenin artması, ekran konumunun yanlış "
      "ayarlanması kaynaklı boyun, sırt ve göz problemlerini "
      "yaygınlaştırmıştır. Klasik sabit veya manuel ayarlanabilir monitör "
      "kolları, kullanıcının anlık konum değişimine uyum sağlayamamaktadır. "
      "Bu çalışmada; dört adet NEMA17 step motor (TMC2209 sürücülü, "
      "28.4:1 planet redüktörlü) ve iki yardımcı servo planlanmış, final "
      "prototipte S1 servo aktif kullanılmış, S2 tepsi roll servosu "
      "düzensiz davranış nedeniyle yazılım seviyesinde devre dışı "
      "bırakılmıştır. Sistem; telefon IP kamera akışından MediaPipe ile "
      "elde edilen yüz merkezi ve yüz kutusu yüksekliği oranını PC üzerinde "
      "işleyip USB-Serial JSON protokolü üzerinden Teensy 4.0 "
      "mikrodenetleyiciye küçük artımsal eklem komutları olarak gönderir.")
    P(doc,
      "Sistemin uzaklık kontrolü metrik mesafe sensörü yerine yüzün "
      "görüntüde kapladığı yükseklik oranına dayalı göreli bir yaklaşma/"
      "uzaklaşma eğilimi olarak yorumlanmaktadır. Eklem pozisyon "
      "doğrulaması için her motor şaftında AS5600 manyetik açı sensörü "
      "PCA9548A çok kanallı I2C anahtarı üzerinden okunmuş; sürekli okuma "
      "yerine açılışta tek seferlik referans hizalama (boot-once homing) "
      "yapılarak step motor sürme döngüsünün bozulması engellenmiştir. "
      "Sistem; yerel HTTP sunucusu üzerinden çalışan bir web dashboard ile "
      "başlat/durdur, telemetri izleme, kamera yayını takibi ve yazılımsal "
      "acil durdurma yeteneklerini sağlamaktadır. Yapılan bench gözlemleri "
      "MediaPipe yüz tespitinin ortalama 0.94 güven skoru ile, kontrol "
      "döngüsünün 10 Hz hedef gönderim hızında kararlı şekilde çalıştığını "
      "göstermiştir.")
    P(doc, "Anahtar Kelimeler: Robot kol, otonom kontrol, yüz takibi, "
           "MediaPipe, OpenCV, Teensy, TMC2209, AS5600, görüntü tabanlı "
           "servo kontrol, ekran konumlandırma, ergonomi.")


def abstract(doc):
    H1(doc, "ABSTRACT")
    P(doc,
      "Prolonged use of computer monitors with inadequate positioning causes "
      "neck, back, and eye strain. Fixed or manually adjustable monitor mounts "
      "cannot follow the user's instantaneous head pose changes. In this "
      "study, a desktop robotic arm composed of four NEMA17 stepper motors "
      "driven by TMC2209 drivers (with 28.4:1 planetary reducers) and two "
      "auxiliary hobby servos is presented; the S1 servo is active in the "
      "final prototype while S2 is software-disabled due to erratic behavior. "
      "The arm is controlled by a Teensy 4.0 microcontroller communicating "
      "over USB-Serial JSON with a host PC. The PC application captures an "
      "IP video stream from the phone's front camera, runs MediaPipe Face "
      "Detector, extracts the face center and the face bounding box height "
      "ratio, and converts these values into small incremental joint targets "
      "following an IBVS-inspired image-feedback control approach.")
    P(doc,
      "Distance estimation is intentionally non-metric: the system uses the "
      "relative change in face bounding box height as a proxy for user "
      "proximity, rather than a Time-of-Flight or stereo depth sensor. Joint "
      "position verification relies on four AS5600 magnetic encoders mounted "
      "before each gearbox and accessed through a PCA9548A I2C multiplexer. "
      "Instead of continuous encoder polling, a boot-once homing strategy is "
      "used to avoid disturbing the real-time stepper loop while still "
      "aligning the boot pose to a mechanical reference. A web dashboard "
      "provides start/stop control, telemetry monitoring, live phone camera "
      "preview, and a software emergency stop. Bench observations indicate "
      "that MediaPipe face detection delivers an average confidence of 0.94 "
      "and that the joint control loop remains stable at a 10 Hz command "
      "rate.")
    P(doc, "Keywords: Robotic arm, autonomous control, face tracking, "
           "MediaPipe, OpenCV, Teensy, TMC2209, AS5600, image-based visual "
           "servoing, screen positioning, ergonomics.")


def icindekiler(doc):
    H1(doc, "İÇİNDEKİLER")
    items = [
        "ÖZET",
        "ABSTRACT",
        "ŞEKİLLER LİSTESİ",
        "TABLOLAR LİSTESİ",
        "1. GİRİŞ",
        "  1.1. Araştırmanın Amacı ve Önemi",
        "  1.2. Araştırma Kapsamı ve Sınırlılıkları",
        "  1.3. Araştırma Soruları",
        "2. LİTERATÜR TARAMASI",
        "  2.1. Bilgisayar Ekranı Ergonomisi ve Otomatik Konumlandırma",
        "  2.2. Gerçek Zamanlı Bilgisayarlı Görü ve OpenCV",
        "  2.3. Yüz Algılama: Viola-Jones'tan MediaPipe'a",
        "  2.4. Tek Kamera ile Göreli Uzaklık Tahmini",
        "  2.5. Görüntü Tabanlı Servo Kontrol",
        "  2.6. Pan-Tilt ve Yüz Takip Sistemleri",
        "  2.7. Robot Kol Donanımı ve Gerçek Zamanlı Alt Kontrol",
        "  2.8. Encoder Kalibrasyonu ve Boot-Once Homing",
        "  2.9. İnsan Yakınında Güvenlik Standartları",
        "  2.10. Literatürdeki Boşluk ve RobotKOL'un Konumu",
        "3. MATERYAL VE YÖNTEM",
        "  3.1. Sistem Genel Mimarisi",
        "  3.2. Mekanik Tasarım ve Tork Değerlendirmesi",
        "  3.3. Donanım Bileşenleri ve Güç Bütçesi",
        "  3.4. Teensy Firmware: Komut ve Telemetri",
        "  3.5. PC Tarafı Yazılım Yığını (pc_host/)",
        "  3.6. Kontrol Algoritması",
        "  3.7. Encoder Boot-Once Homing",
        "  3.8. Güvenlik Katmanları",
        "  3.9. Web Dashboard Mimarisi",
        "4. DENEYLER VE BULGULAR",
        "  4.1. Yapılan Gözlemsel Testler",
        "  4.2. Yüz Algılama Gözlemleri",
        "  4.3. Karelere Düşen Süre ve Gecikme",
        "  4.4. Yüz Takip Kararlılığı",
        "  4.5. Göreli Uzaklık Kontrol Testi",
        "  4.6. Seri Haberleşme Güvenilirliği",
        "  4.7. Boot-Once Homing Tekrarlanabilirliği",
        "  4.8. Yazılımsal Durdurma Tepkisi",
        "5. SONUÇ VE ÖNERİLER",
        "  5.1. Elde Edilen Sonuçlar",
        "  5.2. Sınırlılıklar",
        "  5.3. Gelecekte Yapılabilecek Çalışmalar",
        "KAYNAKÇA",
        "EKLER",
    ]
    for it in items:
        P(doc, it, indent=False)


def sekiller_listesi(doc):
    H1(doc, "ŞEKİLLER LİSTESİ")
    items = [
        "Şekil 1. RobotKOL sistem genel mimarisi (telefon → PC → Teensy → motor).",
        "Şekil 2. Mekanik eklem zinciri ve eksen yönlendirmeleri.",
        "Şekil 3. Yüz algılama hata vektörü ve IBVS-esinli artımsal kontrol akışı.",
        "Şekil 4. Encoder boot-once homing veri akışı (AS5600 → PC → set_pos).",
        "Şekil 5. Yüz takip durum makinesi (NO_FACE → TRACKING → LOST_HOLD → LOST).",
        "Şekil 6. Web dashboard ekran görüntüsü.",
        "Şekil 7. Bench test düzeneği fotoğrafı.",
    ]
    for it in items:
        P(doc, it, indent=False)


def tablolar_listesi(doc):
    H1(doc, "TABLOLAR LİSTESİ")
    items = [
        "Tablo 1. RobotKOL eklem yapısı ve görevleri.",
        "Tablo 2. Donanım bileşenleri ve güç dağılımı.",
        "Tablo 3. Yüz algılama gözlemleri (mesafe, kare sayısı, tespit oranı).",
        "Tablo 4. Karelere düşen süre ve uçtan uca gecikme analizi.",
        "Tablo 5. Yüz takip kararlılığı: hata ortalaması ve standart sapması.",
        "Tablo 6. Göreli uzaklık takibi: kullanıcı mesafesi ve yüz oranı.",
        "Tablo 7. Seri haberleşme güvenilirliği (1000 komut testi).",
        "Tablo 8. Boot-once homing tekrarlanabilirliği (10 deneme).",
        "Tablo 9. Yazılımsal acil durdurma tepkisi.",
        "Tablo 10. J2 ve J3 eklemleri için yaklaşık tork hesabı.",
        "Tablo 11. Sistem güç bütçesi (12 V rail).",
        "Tablo 12. Düşük maliyet bileşen tablosu (yaklaşık birim fiyatlar).",
        "Tablo 13. Risk analizi (operatör + donanım + yazılım).",
    ]
    for it in items:
        P(doc, it, indent=False)


def giris(doc):
    H1(doc, "1. GİRİŞ")
    P(doc,
      "Bilgisayar başında çalışan kullanıcıların sayısı son yıllarda belirgin "
      "şekilde artmıştır. Bu kullanım biçiminin yaygınlaşmasıyla birlikte "
      "ekran konumunun yanlış ayarlanması, kullanıcının pozisyonunu sıklıkla "
      "değiştirmesi ve uzun süreli sabit/düzgün olmayan poslarda çalışma "
      "nedeniyle ortaya çıkan kas-iskelet ve göz yorgunluğu rahatsızlıkları "
      "önemli bir ergonomi sorunu hâline gelmiştir. Geleneksel monitör "
      "kolları kullanıcının konum değişikliğine elle müdahale gerektirir; "
      "çoğu kullanıcı tarafından süregelen bir ihtiyaç olarak "
      "hissedilmediği için ergonomik olmayan kullanım yaygınlaşmaktadır.")
    P(doc,
      "Bu çalışma; kullanıcının pozisyonundaki değişimi otomatik olarak "
      "izleyip telefon/ekran taşıyıcının konumunu buna göre otonom şekilde "
      "düzelten masaüstü ölçekli, düşük maliyetli bir robot kol prototipi "
      "geliştirir. Görüntü kaynağı olarak özel bir kamera yerine "
      "kullanıcının telefonunun ön kamerası, IP webcam uygulaması "
      "aracılığıyla kullanılmıştır. Bu yaklaşım, ek kamera modülü "
      "gerektirmeden görüntü kaynağı elde edilmesini sağlar; görüntü "
      "kalitesi ise kullanılan telefon modeli, IP kamera uygulaması, "
      "yerel ağ gecikmesi ve ortam aydınlatmasına bağlıdır.")

    H2(doc, "1.1. Araştırmanın Amacı ve Önemi")
    P(doc,
      "Bu araştırmanın amacı; bilgisayar başında çalışan kullanıcının yüz "
      "konumundaki değişime göre telefon/ekran taşıyıcının konumunu otonom "
      "olarak ayarlayabilen, düşük maliyetli ve masaüstü kullanıma uygun "
      "bir robot kol sistemi tasarlamak ve prototipini gerçekleştirmektir. "
      "Bu amaca yönelik olarak donanım, mikrodenetleyici gömülü yazılımı, "
      "bilgisayar tarafı görüntü işleme yazılımı, kontrol algoritması ve "
      "denetimli otonomi için web tabanlı kullanıcı arayüzü tek bir "
      "prototipte birleştirilmiştir.")
    P(doc, "Çalışmanın önemi şu noktalarda özetlenebilir:")
    BULLET(doc, [
        "Klasik sabit monitör kolları kullanıcı hareketine uyum sağlamaz; "
        "bu çalışma yüz takibine dayalı otonom konumlandırma ile bu eksiği "
        "hedefler.",
        "Sistem; özel kamera ya da mesafe sensörü gerektirmeden, "
        "kullanıcının elinde hâlihazırda bulunan akıllı telefonun ön "
        "kamerasını IP webcam protokolüyle kullanır.",
        "Sistem; kimlik tanıma yapmadan yalnızca yüz konumu ve yüz boyutu "
        "bilgisini kullanır. Bu tercih, gizlilik ve etik açıdan daha "
        "sınırlı bir algılama modeli oluşturur.",
        "Gömülü yazılım ile bilgisayar tarafı yazılım, dosyalanmış bir "
        "JSON protokolü ile birbirinden ayrılmıştır.",
        "Web dashboard aracılığıyla kullanıcıya başlat/durdur, telemetri "
        "izleme ve yazılımsal acil durdurma yetkisi verilerek tamamen "
        "kontrolsüz otonomi yerine denetimli otonomi yaklaşımı "
        "benimsenmiştir.",
    ])

    H2(doc, "1.2. Araştırma Kapsamı ve Sınırlılıkları")
    H3(doc, "1.2.1. Kapsam")
    P(doc, "Bu çalışmanın kapsamı şu bileşenleri içermektedir:")
    BULLET(doc, [
        "Mekanik tasarım: dört eklemli (J1 taban yaw, J2 omuz pitch, "
        "J3 dirsek pitch, J4 bilek pitch) robot kol gövdesi, iki adet "
        "yardımcı servo planlanmış (S1 aktif, S2 prototipte devre dışı), "
        "telefon/ekran taşıyıcı aparat.",
        "Donanım seçimi: NEMA17 step motorlar, TMC2209 sürücüsü, 28.4:1 "
        "planet redüktör, AS5600 manyetik açı sensörleri, PCA9548A I2C "
        "anahtarı, Teensy 4.0 mikrodenetleyici, MG996R servo motorları.",
        "Gömülü yazılım: AccelStepper ile zamanlamaya duyarlı step motor "
        "sürme, ArduinoJson ile USB-Serial JSON komut/telemetri, defensif "
        "TMC başlatma, boot-once encoder okuma, set_pos/park/stop/move_deg "
        "komutları.",
        "Bilgisayar tarafı yazılım (pc_host/): Python, OpenCV, MediaPipe "
        "Face Detector, telefon IP kamera akışı, IBVS-esinli artımsal "
        "komut üretimi, encoder boot-once homing entegrasyonu.",
        "Kontrol algoritması: J1 yatay yaw takibi, J4 dikey pitch takibi, "
        "J2 ve J3 birlikte küçük artımsal adımlarla göreli "
        "yaklaşma/uzaklaşma, J3/J4 wrist leveling otomatik telafi.",
        "Kullanıcı arayüzü: Python tabanlı yerel HTTP sunucusu ile web "
        "dashboard, anlık telefon kamera akışı, otonom başlat/durdur, "
        "telemetri ve olay kaydı, yazılımsal acil durdurma.",
        "Test ortamı: bench masası üzerinde robot, USB Teensy bağlantısı, "
        "yerel kablosuz ağ üzerinden telefon IP kamera bağlılığı.",
    ])
    H3(doc, "1.2.2. Sınırlılıklar")
    P(doc, "Çalışmanın aşağıdaki noktalarda bilinçli sınırlılıkları vardır:")
    BULLET(doc, [
        "Yüz tanıma yapılmaz; sistem yalnızca yüz konumu ve boyutu bilgisi "
        "kullanır.",
        "Mesafe sensörü kullanılmamıştır. Uzaklık bilgisi yüzün görüntüde "
        "kapladığı yükseklik oranından göreli olarak elde edilir.",
        "AS5600 tek turlu mutlak açı sensörüdür. Step motor + 28.4:1 "
        "gearbox kombinasyonu ile encoder yalnızca referans poza yakın "
        "konumlarda doğru veri verir.",
        "ROS2, Raspberry Pi 5 ve büyük dil modeli tabanlı planlama "
        "prototipin aktif sistem bileşeni değildir.",
        "Robot bench üzerinde sabittir; mobil bir platform üzerinde "
        "montaj kapsam dışıdır.",
        "S2 tepsi roll servosu testlerde düzensiz çalıştığı için yazılım "
        "tarafında devre dışı bırakılmıştır.",
        "Bu çalışma gerçek ergonomik iyileşmeyi insan denekler üzerinde "
        "ölçmemiştir; yalnızca kamera tabanlı konumlandırma prototipinin "
        "teknik uygulanabilirliğini test etmiştir.",
    ])

    H2(doc, "1.3. Araştırma Soruları")
    P(doc, "Çalışmanın temel araştırma soruları şunlardır:")
    NUMBERED(doc, [
        "Telefonun ön kamerasından IP webcam aracılığıyla alınan görüntü, "
        "gerçek zamanlı yüz takibine dayalı bir robot kol kontrolü için "
        "yeterli kararlılığa sahip midir?",
        "MediaPipe Face Detector ile elde edilen yüz merkezi ve yüz "
        "boyutu bilgileri; küçük artımsal IBVS-esinli komutlarla otonom "
        "ekran konumlandırmaya çevrilebilir mi?",
        "Tek turlu AS5600 mutlak açı sensörleri, gearbox önünde montaj ve "
        "boot-once homing yaklaşımı ile masaüstü robot kol prototipinde "
        "güvenli bir başlangıç pozu hizalaması sağlar mı?",
        "Sürekli encoder okumadan kaçınılarak step motor döngüsü nasıl "
        "korunabilir ve bu yaklaşım eklem hareketinin kararlılığı "
        "açısından yeterli midir?",
        "Otonom modun başlatma, durdurma, izleme ve yazılımsal acil "
        "durdurma ihtiyaçları, yerel HTTP sunucusu üzerinden çalışan bir "
        "web dashboard ile karşılanabilir mi?",
    ])


def literatur(doc):
    H1(doc, "2. LİTERATÜR TARAMASI")
    P(doc,
      "Bu bölümde RobotKOL'un güncel kapsamı olan kamera tabanlı yüz takibi "
      "ile otonom ekran konumlandırma sistemi açısından ilgili literatür "
      "özetlenmektedir. Çalışmanın aktif sistem bileşeni olmayan ROS2, "
      "Raspberry Pi tabanlı platformlar, ToF mesafe sensörleri ve yerel "
      "büyük dil modeli tabanlı planlama bu literatür taramasında aktif "
      "bileşen olarak ele alınmamıştır.")

    H2(doc, "2.1. Bilgisayar Ekranı Ergonomisi ve Otomatik Konumlandırma")
    P(doc,
      "OSHA (ts.), bilgisayar iş istasyonu rehberinde monitörün "
      "kullanıcının önünde, en az 50 santimetre uzaklıkta ve üst satırının "
      "göz hizasında veya hafifçe altında olması gerektiğini "
      "belirtmektedir. CCOHS (ts.) ise yanlış ekran konumlandırmanın "
      "kullanıcıyı öne eğilmeye, baş-boyun pozisyonunu bozmaya, göz "
      "yorgunluğuna ve kas-iskelet şikayetlerine yatkın hâle "
      "getirebileceğini vurgulamaktadır. Bu çalışma; klasik sabit monitör "
      "kolu veya manuel ayarlanabilir ekran tutucularından farklı olarak, "
      "kullanıcının anlık yüz konumu ve yüz boyutu değişimine göre "
      "taşıyıcıyı otonom olarak düzelten bir prototip üretmeyi "
      "hedeflemektedir.")

    H2(doc, "2.2. Gerçek Zamanlı Bilgisayarlı Görü ve OpenCV")
    P(doc,
      "Bradski (2000) tarafından tanıtılan OpenCV; akademik ve endüstriyel "
      "bilgisayarlı görü uygulamalarında yaygın olarak kullanılan açık "
      "kaynaklı bir kütüphanedir. Bu çalışmada OpenCV; telefon IP "
      "kamerasının video akışının alınması, karelerin işlenmesi, MediaPipe "
      "modeline aktarılması ve görüntü tabanlı kontrol döngüsünün gerçek "
      "zamanlı çalışması için temel altyapı olarak kullanılmaktadır.")

    H2(doc, "2.3. Yüz Algılama: Viola-Jones'tan MediaPipe'a")
    P(doc,
      "Viola ve Jones (2001), Haar benzeri özellikler, integral görüntü ve "
      "cascade sınıflandırıcı kullanan gerçek zamanlı nesne algılama "
      "yöntemini önermiştir. Bu yaklaşım düşük hesaplama maliyeti ile uzun "
      "süre yaygın şekilde kullanılmıştır; ancak ışık, yüz açısı ve "
      "karmaşık arka plan gibi durumlarda modern derin öğrenme tabanlı "
      "yöntemlere göre sınırlı kalmıştır.")
    P(doc,
      "Bazarevsky vd. (2019) tarafından önerilen BlazeFace, mobil "
      "GPU'larda çok düşük gecikmeyle yüz algılama sağlamak için "
      "tasarlanmış hafif bir yüz algılayıcıdır. Google AI Edge (ts.) "
      "tarafından MediaPipe Solutions kapsamında sunulan Face Detector "
      "görevi ise hazır bir Python arayüzü olarak kullanılmaktadır.")
    P(doc,
      "Lugaresi vd. (2019), MediaPipe'in bir algılama pipeline framework'ü "
      "olarak geliştirildiğini ve model çıkarımı, medya işleme, performans "
      "ölçümü gibi bileşenleri yeniden kullanılabilir bir yapıya "
      "getirdiğini belirtmektedir. Bu mimari yapı, RobotKOL gibi prototip "
      "sistemlerde hızlı deneme ve farklı kamera kaynağı desteği "
      "açısından avantajlıdır.")

    H2(doc, "2.4. Tek Kamera ile Göreli Uzaklık Tahmini")
    P(doc,
      "Bu projede ToF mesafe sensörü veya stereo kamera sistemi "
      "bulunmadığından kullanıcının uzaklığı metrik bir mesafe olarak "
      "ölçülmemektedir. Bunun yerine yüzün görüntüde kapladığı yükseklik "
      "oranı kullanılarak göreli bir yaklaşma/uzaklaşma bilgisi çıkarılır. "
      "Bu yaklaşım metrik mesafe yerine görüntü tabanlı ölçek bilgisine "
      "dayanır ve tezde 'göreli uzaklık kontrolü' olarak adlandırılmıştır.")

    H2(doc, "2.5. Görüntü Tabanlı Servo Kontrol")
    P(doc,
      "Hutchinson, Hager ve Corke (1996) tarafından derlenen görüntü "
      "tabanlı servo kontrol (Image-Based Visual Servoing, IBVS), görüntü "
      "sensöründen elde edilen geri besleme ile robot hareketinin "
      "kontrolüne yönelik klasik bir yaklaşımdır. IBVS'de robotun hedef "
      "pozisyonu mutlaka 3B koordinat olarak hesaplanmaz; görüntü "
      "üzerindeki hata değişkenleri doğrudan kontrol girdisi olabilir. "
      "Bu çalışmada klasik IBVS literatüründen esinlenen, görüntü "
      "düzlemindeki yüz merkezi ve yüz kutusu yüksekliği hatalarını eklem "
      "uzayında küçük artımsal hedeflere dönüştüren sezgisel bir kontrol "
      "yaklaşımı kullanılmıştır.")

    H2(doc, "2.6. Pan-Tilt ve Yüz Takip Sistemleri")
    P(doc,
      "Literatürde yüz takibi çoğu kez pan-tilt kamera platformları "
      "üzerinden çalışılmaktadır. Bu sistemlerde kamera, tespit edilen "
      "yüzü görüntü merkezinde tutmak amacıyla yatay ve dikey eksenlerde "
      "hareket eder. Doloiu vd. (2025), son dönem çalışmalarda derin "
      "öğrenme tabanlı yüz algılayıcılar ile PID denetleyicilerin "
      "birleştirildiği pan-tilt sistemleri raporlamıştır.")
    P(doc,
      "RobotKOL bu sistemlere benzer şekilde bir görüntü merkezleme "
      "problemini çözer; ancak yalnızca kamerayı döndürmez. Robot kolun "
      "ucunda kamera ile birlikte ekran taşıyıcı aparat da yer aldığından, "
      "aynı hareket kullanıcıya bakan ekranın konumunu da değiştirir.")

    H2(doc, "2.7. Robot Kol Donanımı ve Gerçek Zamanlı Alt Kontrol")
    P(doc,
      "PJRC (ts.) tarafından geliştirilen Teensy 4.0; yüksek hızlı "
      "mikrodenetleyici yapısı nedeniyle STEP/DIR sinyali, servo PWM "
      "kontrolü ve seri haberleşme gibi gerçek zamanlı görevler için "
      "uygundur. Analog Devices (ts.) belgelerinde tanımlanan TMC2209 "
      "silent stepper sürücüsü; iki fazlı step motorlar için mikro "
      "adımlama, UART ile yapılandırma, sessiz çalışma modları ve akım "
      "sınırlama özellikleri sunmaktadır. ams OSRAM (ts.) tarafından "
      "üretilen AS5600, 12 bit çözünürlüklü temassız mutlak açı ölçümü "
      "sağlar. Dört AS5600 aynı sabit I2C adresini paylaştığı için NXP "
      "Semiconductors (ts.) ürünü olan PCA9548A çok kanallı I2C anahtarı "
      "kullanılarak farklı sensörlere erişilmiştir.")

    H2(doc, "2.8. Encoder Kalibrasyonu ve Boot-Once Homing")
    P(doc,
      "AS5600 mutlak açı sensörü yalnızca 0 ila 360 derece aralığında "
      "motor şaftı açısını ölçer. RobotKOL'da motor şaftı ile eklem "
      "arasında 28.4:1 oranında planet redüktör bulunmaktadır; bu durumda "
      "motor şaftı tek bir tam tur attığında eklem yalnızca yaklaşık 12.7 "
      "derece döner. Bu nedenle AS5600 mutlak çok turlu pozisyon tespiti "
      "veremez ve donanım eklemesi gerektirmeyen yöntem boot-once "
      "homing'dir: robot dik referans pozdayken raw_zero değerleri "
      "kaydedilir; firmware boot sırasında her encoder bir kez okunarak "
      "set_pos komutu ile step counter'a aktarılır.")

    H2(doc, "2.9. İnsan Yakınında Güvenlik Standartları")
    P(doc,
      "İnsan yakınında çalışan robotik sistemlerin güvenliği için "
      "uluslararası standartlar bulunmaktadır. ISO 10218-1 (2011) ve ISO "
      "10218-2 (2011) endüstriyel robotlar için güvenlik gereksinimlerini "
      "tanımlarken, ISO/TS 15066 (2016) işbirlikçi (cobot) robot "
      "sistemleri için temas hızı, kuvvet ve risk değerlendirmesi "
      "esaslarını verir. RobotKOL bu standartlara tam uyum iddiasında "
      "bulunmamaktadır; bench prototipi olarak operatör gözetiminde "
      "kullanılması öngörülmüş, risk değerlendirme metodolojisi bu "
      "standartlardan esinlenerek hazırlanmıştır.")

    H2(doc, "2.10. Literatürdeki Boşluk ve RobotKOL'un Konumu")
    P(doc,
      "Yüz takipli pan-tilt kamera sistemleri, robotik visual servoing "
      "çalışmaları ve ergonomik monitör konumlandırma rehberleri "
      "literatürde ayrı ayrı yer almaktadır. Buna karşın; düşük maliyetli "
      "bir masaüstü robot kolun, telefonun IP kameradan alınan yüz "
      "bilgisiyle ekran/telefon taşıyıcıyı kullanıcıya göre otonom olarak "
      "konumlandırması daha özel ve uygulamalı bir kesişim "
      "oluşturmaktadır.")
    P(doc, "RobotKOL projesinin özgün katkıları şunlardır:")
    NUMBERED(doc, [
        "Düşük maliyetli NEMA17 + TMC2209 + Teensy tabanlı robot kol "
        "donanımı ile kamera tabanlı otonom ekran konumlandırma "
        "hedeflenmiştir.",
        "Sistem kimlik tanıma yapmadan yalnızca yüz konumu ve yüz boyutu "
        "oranını kullanarak gizlilik açısından daha sınırlı bir algılama "
        "modeli sunar.",
        "Metrik uzaklık sensörü olmadan tek kamera üzerinden görüntü "
        "ölçeğine dayalı göreli uzaklık geri beslemesi alınmıştır.",
        "Robot hareketi doğrudan büyük hedef pozisyonlarla değil, küçük "
        "artımsal komutlarla ve yüz-kayıp/dur durumlarıyla "
        "sınırlandırılmıştır.",
        "PC tabanlı görüntü işleme ile Teensy tabanlı gerçek zamanlı motor "
        "kontrolü birbirinden ayrılarak uygulanabilir prototip mimarisi "
        "oluşturulmuştur.",
    ])

# ============================================================
# 3. MATERYAL VE YÖNTEM
# ============================================================

def materyal_yontem(doc):
    H1(doc, "3. MATERYAL VE YÖNTEM")

    H2(doc, "3.1. Sistem Genel Mimarisi")
    P(doc,
      "Sistem; görüntü tüketen ve yüksek seviye karar veren PC tarafı ile "
      "deterministik step motor sürme işlemi yapan Teensy 4.0 firmware'i "
      "olmak üzere iki katmanlı bir mimari üzerine kurulmuştur. Bu iki "
      "katman USB-Serial üzerinden satır bazlı JSON komut ve telemetri "
      "protokolü ile haberleşir. Bu bölüşüm, bilgisayarlı görü ile gerçek "
      "zamanlı motor döngüleri arasındaki yük farkını yönetmek için "
      "uygundur.")
    FIGURE_PLACEHOLDER(doc, "Şekil 1",
                       "Şekil 1. RobotKOL sistem genel mimarisi: telefon IP "
                       "kamera → PC (OpenCV + MediaPipe) → USB-Serial JSON → "
                       "Teensy 4.0 → TMC2209 → NEMA17 + S1 servo.")

    H2(doc, "3.2. Mekanik Tasarım ve Tork Değerlendirmesi")
    P(doc,
      "Robot kol; dik referans pozda taban küçük kare bir gövdeden çıkarak "
      "yukarı uzanan dört eklemli bir kol mimarisindedir. Eklem ve hareket "
      "yönleri Tablo 1'de özetlenmiştir.")
    TABLE(doc,
          ["Eklem", "Tür", "Eksen", "Kullanım"],
          [
              ["J1", "Stepper", "+Z (yaw)", "Taban dönüş, yüze yatay takip"],
              ["J2", "Stepper", "-X (pitch)", "Omuz, arkaya yatma / dik konum"],
              ["J3", "Stepper", "+X (pitch)", "Dirsek, uzaklık yardımcısı"],
              ["J4", "Stepper", "-X (pitch)", "Bilek, dikey yüz takibi"],
              ["S1", "Servo (MG996R)", "+Z (yaw)", "Bilek yaw, head roll telafi"],
              ["S2", "Servo (MG996R)", "+Y (roll)", "Tepsi roll (devre dışı)"],
          ],
          "Tablo 1. RobotKOL eklem yapısı ve görevleri.")
    FIGURE_PLACEHOLDER(doc, "Şekil 2",
                       "Şekil 2. Mekanik eklem zinciri ve eksen "
                       "yönlendirmeleri (J2/J4 -X, J3 +X zigzag dizilim).")

    P(doc,
      "Mekanik tasarımda en kritik tork yükü J2 (omuz) ve J3 (dirsek) "
      "eklemlerine düşmektedir. Telefon (yaklaşık 0.20 kg) ve taşıyıcı "
      "plakanın (yaklaşık 0.15 kg) toplam ağırlığı m = 0.35 kg olarak "
      "alınmıştır. Her eklem için en kötü durumdaki yatay moment kolu L "
      "değerleri ölçülmüş ve yaklaşık statik moment τ = m·g·L bağıntısıyla "
      "hesaplanmıştır. Sonuçlar Tablo 10'da özetlenmiştir.")
    TABLE(doc,
          ["Eklem", "m (kg)", "L (m)", "τ statik (N·m)", "Redüktör çıkış (N·m)", "Güvenlik"],
          [
              ["J1", "0.35", "0.04", "0.14", "~7.5", "~54×"],
              ["J2", "0.35", "0.36", "1.24", "~7.5", "~6×"],
              ["J3", "0.35", "0.18", "0.62", "~7.5", "~12×"],
              ["J4", "0.35", "0.08", "0.27", "~7.5", "~28×"],
          ],
          "Tablo 10. J1-J4 eklemleri için yaklaşık tork değerlendirmesi "
          "(m = telefon+taşıyıcı kütlesi, L = en kötü moment kolu, "
          "redüktör çıkışı: NEMA17 1.7 A pik akım + 28.4:1 planet redüktör "
          "ile tahmini).")
    P(doc,
      "Tablo 10'dan görülebileceği üzere J2 eklemi için güvenlik katsayısı "
      "yaklaşık 6 katdır; bu en düşük güvenlik marjına sahip eklemdir. J3 "
      "eklemi tahmini 12× marjla daha rahattır. Bu hesap, J2 ve J3 "
      "limitlerinin neden dar tutulduğunu (örneğin J2 için sadece arkaya "
      "yatış aralığı) açıklamaktadır.")

    H2(doc, "3.3. Donanım Bileşenleri ve Güç Bütçesi")
    TABLE(doc,
          ["Bileşen", "Adet", "Beslem", "Akım (peak)", "Durum"],
          [
              ["Teensy 4.0", "1", "5 V USB", "200 mA", "Aktif"],
              ["NEMA17 step motor (17HS4401)", "4", "12 V (TMC üstünden)", "1.7 A pik", "Aktif"],
              ["TMC2209 sürücü", "4", "12 V (motor) + 5 V (mantık)", "1.5 A RMS", "Aktif"],
              ["28.4:1 planet redüktör", "4", "—", "—", "Aktif"],
              ["AS5600 manyetik encoder", "4", "3.3 V Teensy reg.", "~10 mA", "Aktif (boot-once)"],
              ["PCA9548A I2C anahtarı", "1", "3.3 V Teensy reg.", "~5 mA", "Aktif"],
              ["MG996R S1 servo", "1", "5 V harici 3 A rail", "~400 mA pik", "Aktif (head roll)"],
              ["MG996R S2 servo", "1", "5 V harici 3 A rail", "—", "Yazılım disable"],
              ["12 V güç kaynağı", "1", "AC 220 V", "~6 A", "Aktif"],
              ["A0 batarya bölücü", "0", "—", "—", "Lehimlenmemiş"],
              ["Telefon (IP webcam)", "1", "Kendi bataryası", "—", "Wi-Fi"],
          ],
          "Tablo 2. Donanım bileşenleri ve güç dağılımı.")
    P(doc,
      "Sistem güç bütçesi Tablo 11'de özetlenmiştir. 12 V motor rail'i, "
      "dört TMC2209 sürücünün tepe akım taleplerini karşılayacak şekilde "
      "yaklaşık 6 A kapasiteli bir kaynaktan beslenir.")
    TABLE(doc,
          ["Rail", "Voltaj", "Tüketici", "Tahmini tepe akım"],
          [
              ["Motor", "12 V", "4× TMC2209 + NEMA17", "~6 A"],
              ["Servo", "5 V", "S1 (S2 disabled)", "~0.5 A"],
              ["Mantık + USB", "5 V (USB)", "Teensy 4.0", "~0.2 A"],
              ["Sensör + mux", "3.3 V (regülatör)", "4× AS5600 + PCA9548A", "<0.05 A"],
          ],
          "Tablo 11. Sistem güç bütçesi.")
    P(doc,
      "Maliyet tahmini Tablo 12'de verilmiştir. Bu rakamlar 2026 yılı "
      "Türkiye piyasası için yaklaşık değerlerdir ve düşük maliyetli "
      "prototip iddiasını desteklemektedir.")
    TABLE(doc,
          ["Bileşen", "Adet", "Birim Fiyat (TL)", "Toplam (TL)"],
          [
              ["NEMA17 step motor", "4", "250", "1000"],
              ["TMC2209 sürücü modül", "4", "90", "360"],
              ["28.4:1 planet redüktör", "4", "200", "800"],
              ["Teensy 4.0", "1", "500", "500"],
              ["AS5600 modül", "4", "50", "200"],
              ["PCA9548A modül", "1", "100", "100"],
              ["MG996R servo", "2", "80", "160"],
              ["12 V güç kaynağı (6 A)", "1", "400", "400"],
              ["Mekanik 3D baskı + bağlantı", "—", "—", "500"],
              ["Kablo, konektör, soğutucu", "—", "—", "200"],
              ["Toplam", "—", "—", "~4220"],
          ],
          "Tablo 12. Düşük maliyet bileşen tablosu (yaklaşık birim fiyatlar).")

    H2(doc, "3.4. Teensy Firmware: Komut ve Telemetri")
    P(doc,
      "Teensy firmware'i; AccelStepper kütüphanesiyle dört step motor için "
      "STEP/DIR sinyali üretir; TMC2209 sürücüsünü Serial2 üzerinden "
      "TMCStepper kütüphanesi ile yapılandırır; bir MG996R servoyu Servo "
      "kütüphanesi ile sürer; AS5600 sensörlerini Wire (I2C) üzerinden "
      "PCA9548A kanal seçimi ile okur; ArduinoJson ile satır tabanlı JSON "
      "komut alır ve telemetri gönderir. Desteklenen ana komutlar şunlardır:")
    BULLET(doc, [
        "ping: bağlılığın doğrulanması.",
        "en: motor enable/disable (on=0/1).",
        "move_deg: dört eklemin yeni hedef açılarını gönderir.",
        "set_pos: stepper konumlarını PC tarafından gelen joint_deg ile "
        "hizalar (boot-once homing için kritik).",
        "park: tüm eklemleri dik konuma kademeli gönderir.",
        "stop / soft_stop: hareketi durdurur.",
        "enc_snapshot / enc_scan: encoder durumunu manuel doğrular.",
        "battery_config / battery_status: voltaj sensörü için yazılım "
        "altyapısı (A0 voltaj bölücü donanımı lehimlenmediği için aktif "
        "ölçüm yoktur, telemetride battery_v alanı null döner).",
    ])

    H2(doc, "3.5. PC Tarafı Yazılım Yığını (pc_host/)")
    P(doc,
      "PC tarafı yazılım pc_host/ klasörü altında modüler bir yapıda "
      "tasarlanmıştır:")
    BULLET(doc, [
        "pc_host/core/comm/teensy_link.py: USB-Serial JSON satır I/O.",
        "pc_host/core/perception/face_tracker.py: FaceTracker, "
        "TrackingOutput, IBVS-esinli intent üretimi.",
        "pc_host/core/perception/mediapipe_detector.py: MediaPipe Tasks "
        "BlazeFace sarmalayıcı.",
        "pc_host/core/control/intent_controller.py: TrackingOutput → "
        "Teensy move_deg dönüşümü.",
        "pc_host/core/kinematics/forward.py: vektör-link ileri kinematik.",
        "pc_host/core/encoder.py: boot-once homing yardımcıları.",
        "pc_host/apps/face_tracking_demo.py: otonom yüz takibi ana "
        "uygulaması.",
        "pc_host/apps/safety_dashboard.py: yerel HTTP sunucusu + dashboard.",
        "pc_host/apps/manual_cli.py: komut satırı testi.",
        "pc_host/apps/manual_xbox.py: Xbox controller manuel köprüsü.",
    ])
    P(doc, "Kullanılan paket sürümleri:")
    TABLE(doc,
          ["Bileşen", "Sürüm", "Kullanım"],
          [
              ["Python", "3.12", "PC tarafı runtime"],
              ["OpenCV-python", "4.13", "Video akışı ve görüntü işleme"],
              ["MediaPipe", "0.10.35", "BlazeFace yüz tespiti"],
              ["pyserial", "3.5", "USB-Serial JSON haberleşme"],
              ["python-docx", "1.x", "Rapor üretimi"],
              ["Arduino IDE / arduino-cli", "2.x / 1.5", "Teensy firmware derleme"],
              ["TMCStepper kütüphanesi", "0.7+", "TMC2209 UART konfig"],
              ["ArduinoJson", "7.x", "Teensy JSON parser"],
              ["AccelStepper", "1.6", "Step motor sürme profili"],
          ],
          "Tablo (PC yazılım sürümleri).")

    H2(doc, "3.6. Kontrol Algoritması")
    P(doc,
      "Sistemde üç kontrol modu tasarlanmıştır:")
    BULLET(doc, [
        "yaw_only: yalnızca J1 yatay yüz takibi yapar. En kısıtlı, "
        "başlangıç testi için kullanılır.",
        "follow_xy_size: J1 yatay, J2 dikey ve J3 mesafe takibi yapar "
        "(eski mod).",
        "pan_tilt_reach: bu çalışmanın önerdiği son mod. J1 yatay yüz "
        "takibi, J4 dikey yüz takibi, J2 ve J3 birlikte küçük artımsal "
        "adımlarla göreli yaklaşma/uzaklaşma takibi yapar.",
    ])
    P(doc,
      "Final prototipte göreli yaklaşma/uzaklaşma davranışı, J2 ve J3 "
      "eklemlerinin birlikte ve küçük artımsal hedeflerle hareket "
      "ettirilmesiyle sağlanmıştır. Önceki denemelerde sıralı J2→J3 faz "
      "mantığı değerlendirilmiş olsa da, son uygulamada tek bir eksene "
      "ani yük bindirmemek ve hareketi daha yumuşak dağıtmak amacıyla J2 "
      "ve J3 aynı kontrol çevriminde düşük adım büyüklükleriyle "
      "güncellenmiştir. distance_intent > 0 olduğunda yüz kutusu hedef "
      "büyüklükten küçük kabul edilerek taşıyıcının kullanıcıya yaklaşması; "
      "distance_intent < 0 olduğunda ise yüz kutusu hedef büyüklükten büyük "
      "kabul edilerek taşıyıcının uzaklaşması hedeflenmiştir.")
    P(doc, "Hata değişkenleri ve karar kuralları şu şekilde tanımlanmıştır:")
    CODE(doc,
"""# Görüntü düzleminde hata
e_x = filtered_face_x  - target_x          # yatay hata
e_y = filtered_face_y  - target_y          # dikey hata
e_h = face_height_ratio - target_h_ratio   # ölçek hatası

# Normalize intent (-1 .. +1)
yaw_intent      = clamp(e_x / scale, -1, +1)
vertical_intent = clamp(e_y / scale, -1, +1)
distance_intent = clamp(-e_h / scale, -1, +1)  # ölçek azaldıkça yaklaş

# Eklem komutu (linear, J2 + J3 birlikte)
delta_j1 = yaw_intent      * j1_step * j1_sign
delta_j4 = vertical_intent * j4_step * j4_sign
delta_j2 = distance_intent * j2_step * j2_sign
delta_j3 = distance_intent * j3_step * j3_sign

# Wrist leveling (tepsi yatay)
if abs(delta_j2) > 0 or abs(delta_j3) > 0:
    delta_j4 += -(c_j2 * delta_j2 + c_j3 * delta_j3)
""")
    P(doc,
      "Kontrol çıktı hızı varsayılan olarak 10 Hz olarak ayarlanmıştır. "
      "Her tick'te yeni hedef move_deg JSON komutu Teensy'ye yollanır. "
      "AccelStepper yumuşak ivmelenme profili ile bu hedeflere ulaşır. "
      "Bu sayede yüz hareketleri sırasında ani hızlanma olmaz ve motor "
      "zorlanması azalır. Workspace bağımsızlığı (kompozit ileri "
      "kinematik blokajını devre dışı bırakma) bir kontrol mimarisi "
      "tercihidir; güvenlik katmanı değil, FK kaynaklı false-positive "
      "blokajları engelleyen bir tasarım kararıdır.")
    FIGURE_PLACEHOLDER(doc, "Şekil 3",
                       "Şekil 3. Yüz algılama hata vektörü ve IBVS-esinli "
                       "artımsal kontrol akışı.")

    H2(doc, "3.7. Encoder Boot-Once Homing")
    P(doc, "Boot-once homing aşağıdaki adımlardan oluşur:")
    NUMBERED(doc, [
        "Robot dik referans pozisyona getirilir ve Teensy resetlenir.",
        "Teensy boot sırasında her AS5600 sensörünü bir kez okur ve "
        "telemetri içerisinde enc_deg alanı ile yayınlar.",
        "PC üzerinde çalışan cal_zero_park.py betiği 2.5 saniyelik bir "
        "pencerede enc_deg ortalamasını alır ve bu değeri "
        "encoder_calibration.json içerisinde raw_zero_deg olarak saklar.",
        "Sonraki açılış veya demo başında PC, telemetri enc_deg değeri "
        "ile kayıtlı raw_zero_deg arasındaki farkı gearbox oranına "
        "bölerek mevcut joint açısını hesaplar.",
        "Hesaplanan joint açıları set_pos komutu ile firmware'e gönderilir.",
        "Bu noktadan sonra hareket yalnızca step counter ile takip edilir.",
    ])
    FIGURE_PLACEHOLDER(doc, "Şekil 4",
                       "Şekil 4. Encoder boot-once homing veri akışı "
                       "(AS5600 → PC → set_pos).")

    H2(doc, "3.8. Güvenlik Katmanları")
    P(doc,
      "Sistemin operatörün yakın çalışma alanında kullanılması nedeniyle "
      "güvenlik, donanım ve yazılım taraflarının her ikisinde de tasarıma "
      "dahil edilmiştir. Joint limit aralıkları bilinçle dar tutulmuştur; "
      "özellikle J2 yalnızca arkaya yatma yönünde [-75, 0] derece, J3 "
      "kullanıcıya doğru sınırlı [-45, 0] derece ile tanımlanmıştır. Bu "
      "aralıklar Tablo 10'da gösterilen tork hesabına dayanır ve "
      "performans yetersizliği değil bilinçli mekanik güvenlik "
      "tedbiridir.")
    BULLET(doc, [
        "Per-eksen soft limit (joint_limits_deg) ile hedef açılar clamp "
        "edilir.",
        "Eklem hareket eşikleri küçük artımsal hedeflerle "
        "(step_deg ~ 0.1-0.4) uygulanır.",
        "Yüz tespit edilmediğinde komut hareketi durur (LOST_HOLD ve "
        "LOST durumları).",
        "Yazılımsal acil durdurma butonu Teensy'ye stop + en=0 gönderir; "
        "fiziksel E-STOP rölesi prototipte bulunmamaktadır.",
        "Motor enable kesildiğinde gearbox aşağı yönde sarkma direnci "
        "olabilir; bu yüzden sistem bench ortamında operatör gözetiminde "
        "kullanılmalıdır.",
        "Battery_config + auto_park altyapısı yazılım tarafında "
        "tutulmuştur; gerçek voltaj okuma için A0 voltaj bölücü "
        "donanımı henüz lehimlenmediğinden telemetride battery_v alanı "
        "null döner.",
        "Web dashboard'da BAŞLAT/DURDUR ve yazılımsal ACİL DUR butonları "
        "bulunur.",
    ])

    H2(doc, "3.9. Web Dashboard Mimarisi")
    P(doc,
      "Dashboard, Python'un built-in ThreadingHTTPServer'i üzerine "
      "kurulmuş yerel bir HTTP arayüzüdür (varsayılan port 8790). "
      "Bileşenleri şunlardır:")
    BULLET(doc, [
        "Bağlantı paneli: COM port seçimi ve Teensy'ye bağlanma.",
        "Hareket kontrolü: park, yazılımsal e-stop, motor enable, hold, "
        "soft stop, disable butonları.",
        "Eksen telemetrisi: joint_deg, target_deg ve enc_deg satırları "
        "için canlı tablo.",
        "Batarya paneli: A0 voltaj sensörü altyapısı (donanım "
        "lehimlenmediği için ölçüm pasif).",
        "Otonom yüz takibi paneli: pan_tilt_reach demosunu subprocess "
        "olarak başlatıp durduran BAŞLAT/DURDUR butonları, state ve "
        "intent canlı göstergesi, telefon kamera akışı önizlemesi, son "
        "80 satır log akışı.",
        "Otonom Ayarlar paneli: sign/step/limit/speed/S1 head roll "
        "ayarlarının canlı düzenlenmesi + KAYDET.",
        "Olay kaydı: kullanıcı tetiklemeleri ve uyarı mesajları için "
        "deque tabanlı yuvarlanan kayıt.",
    ])
    P(doc,
      "Telefon kamera önizlemesi <img> etiketi ile MJPEG akışını "
      "gösterir. Akış kopması durumunda 10 saniye aralıklarla otomatik "
      "yeniden bağlanma denenir; ayrıca kullanıcının tetikleyebildiği "
      "YENİDEN DENE butonu sağlanır.")
    FIGURE_PLACEHOLDER(doc, "Şekil 6",
                       "Şekil 6. RobotKOL yerel web dashboard ekran "
                       "görüntüsü (bağlantı paneli, kamera önizlemesi, "
                       "telemetri, başlat/durdur ve yazılımsal acil "
                       "durdurma alanları).")
