"""RobotKOL Bitirme Projesi Final Raporu Olusturucu.

tez.docx sablonu yapisina benzer sekilde, RobotKOL'un guncel kapsamiyla
(telefon IP kamera + PC OpenCV/MediaPipe + Teensy + NEMA17 + boot-once
homing + web dashboard) eksiksiz final rapor uretir.

Cikti:
    RobotKOL_Bitirme_Projesi_Final_Raporu.docx
"""

from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_LINE_SPACING
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.shared import Cm, Pt, RGBColor


OUT = Path(__file__).resolve().parent / "RobotKOL_Bitirme_Projesi_Final_Raporu_kilavuz_duzenli.docx"

TABLE_COUNTER = 0


# --------------------------------------------------------------------------- #
# Turkce karakter normalize sozlugu
#
# Kaynak metin ASCII-only yazildi (kod editoru kolayligi icin). Cikti .docx'in
# akademik gorunumlu olmasi icin asagidaki sozluk kelime sinirlari ile
# uygulanir. CODE() icindeki kod ASCII kalir (joint_deg, move_deg, vb. teknik
# tanimlayicilar bozulmasin).
# --------------------------------------------------------------------------- #

_TR_MAP: dict[str, str] = {
    # Kapak / kurum
    "SAMSUN": "SAMSUN",
    "UNIVERSITESI": "ÜNİVERSİTESİ",
    "BILGISAYAR": "BİLGİSAYAR",
    "BILISIM": "BİLİŞİM",
    "BILIMLERI": "BİLİMLERİ",
    "MUHENDISLIK": "MÜHENDİSLİK",
    "DOGA": "DOĞA",
    "Doga": "Doğa",
    "doga": "doğa",
    "FAKULTESI": "FAKÜLTESİ",
    "YAZILIM": "YAZILIM",
    "MUHENDISLIGI": "MÜHENDİSLİĞİ",
    "BOLUMU": "BÖLÜMÜ",
    "ROBOTKOL": "ROBOTKOL",
    "YUZ": "YÜZ",
    "TAKIPLI": "TAKİPLİ",
    "OTONOM": "OTONOM",
    "TELEFON": "TELEFON",
    "EKRAN": "EKRAN",
    "KONUMLANDIRMA": "KONUMLANDIRMA",
    "SISTEMI": "SİSTEMİ",
    "BITIRME": "BİTİRME",
    "PROJESI": "PROJESİ",
    "RAPORU": "RAPORU",
    "AKTAS": "AKTAŞ",
    "TURKOGLU": "TÜRKOĞLU",
    "BILDIRIM": "BİLDİRİM",
    "SAYFASI": "SAYFASI",
    "SIMGE": "SİMGE",
    "KISALTMALAR": "KISALTMALAR",
    "OZGECMIS": "ÖZGEÇMİŞ",
    "Ogrenci": "Öğrenci",
    "Numarasi": "Numarası",
    "Danisman": "Danışman",
    "Doc": "Doç",
    # Bolum basliklari
    "ETIK": "ETİK",
    "ILKE": "İLKE",
    "KURALLARA": "KURALLARA",
    "UYGUNLUK": "UYGUNLUK",
    "BEYANI": "BEYANI",
    "ONSOZ": "ÖNSÖZ",
    "OZET": "ÖZET",
    "ICINDEKILER": "İÇİNDEKİLER",
    "GIRIS": "GİRİŞ",
    "LITERATUR": "LİTERATÜR",
    "TARAMASI": "TARAMASI",
    "MATERYAL": "MATERYAL",
    "VE": "VE",
    "YONTEM": "YÖNTEM",
    "DENEYLER": "DENEYLER",
    "BULGULAR": "BULGULAR",
    "SONUC": "SONUÇ",
    "ONERILER": "ÖNERİLER",
    "KAYNAKCA": "KAYNAKÇA",
    "EKLER": "EKLER",
    "BASLAT": "BAŞLAT",
    "DURDUR": "DURDUR",
    "TELEMETRI": "TELEMETRİ",
    "YAZILIMSAL": "YAZILIMSAL",
    "ACIL": "ACİL",
    "DUR": "DUR",
    "BAGLI": "BAĞLI",
    "DEGIL": "DEĞİL",
    # Genel kelimeler (kucuk harf)
    "icin": "için",
    "icinde": "içinde",
    "icinden": "içinden",
    "icine": "içine",
    "iceren": "içeren",
    "icermektedir": "içermektedir",
    "icerigi": "içeriği",
    "icindeki": "içindeki",
    "yuz": "yüz",
    "yuzu": "yüzü",
    "yuzun": "yüzün",
    "yuzunun": "yüzünün",
    "yuzune": "yüzüne",
    "yuzde": "yüzde",
    "yuzdebir": "yüzdebir",
    "kullanici": "kullanıcı",
    "kullanicinin": "kullanıcının",
    "kullaniciyi": "kullanıcıyı",
    "kullaniciya": "kullanıcıya",
    "kullaniciyla": "kullanıcıyla",
    "kullanicidan": "kullanıcıdan",
    "kullanim": "kullanım",
    "kullanimi": "kullanımı",
    "kullanimina": "kullanımına",
    "kullanimini": "kullanımını",
    "kullaniminda": "kullanımında",
    "kullanmistir": "kullanmıştır",
    "kullanilmistir": "kullanılmıştır",
    "kullaniliyor": "kullanılıyor",
    "kullanilan": "kullanılan",
    "kullanilarak": "kullanılarak",
    "kullaniminin": "kullanımının",
    "kullaniyor": "kullanıyor",
    "kullanmadan": "kullanmadan",
    "calisma": "çalışma",
    "calismas": "çalışmas",
    "calismasi": "çalışması",
    "calismasin": "çalışmasın",
    "calismas": "çalışmas",
    "calismanin": "çalışmanın",
    "calismasinda": "çalışmasında",
    "calismalar": "çalışmalar",
    "calismalarda": "çalışmalarda",
    "calismalari": "çalışmaları",
    "calismakta": "çalışmakta",
    "calismayan": "çalışmayan",
    "calisma": "çalışma",
    "calisan": "çalışan",
    "calistir": "çalıştır",
    "calistirilan": "çalıştırılan",
    "calistirilir": "çalıştırılır",
    "calistirilmistir": "çalıştırılmıştır",
    "calisirken": "çalışırken",
    "calisma": "çalışma",
    "calismistir": "çalışmıştır",
    "calismis": "çalışmış",
    "calisir": "çalışır",
    "calisilmistir": "çalışılmıştır",
    "calisilmamistir": "çalışılmamıştır",
    "calisma": "çalışma",
    "olcum": "ölçüm",
    "olcumler": "ölçümler",
    "olcumleri": "ölçümleri",
    "olcumlerle": "ölçümlerle",
    "olculmus": "ölçülmüş",
    "olculmedi": "ölçülmemiş",
    "olculmemistir": "ölçülmemiştir",
    "olculmemekte": "ölçülmemekte",
    "olcer": "ölçer",
    "olculen": "ölçülen",
    "olcum": "ölçüm",
    "olcek": "ölçek",
    "olcekli": "ölçekli",
    "olceklendir": "ölçeklendir",
    "olcusu": "ölçüsü",
    "ozet": "özet",
    "ozeti": "özeti",
    "ozetlemektedir": "özetlemektedir",
    "ozetlenmistir": "özetlenmiştir",
    "ozetlenmektedir": "özetlenmektedir",
    "ozgun": "özgün",
    "ozellik": "özellik",
    "ozellikleri": "özellikleri",
    "ozellikle": "özellikle",
    "ozelligi": "özelliği",
    "ozelliklerinden": "özelliklerinden",
    "ozel": "özel",
    "ozelliklerine": "özelliklerine",
    "kucuk": "küçük",
    "kucuktur": "küçüktür",
    "kucuk": "küçük",
    "kucukten": "küçükten",
    "kucukten": "küçükten",
    "kucuklugu": "küçüklüğü",
    "yuksek": "yüksek",
    "yuksekligi": "yüksekliği",
    "yukseklik": "yükseklik",
    "yukseklikten": "yükseklikten",
    "duzeyinde": "düzeyinde",
    "duzeyi": "düzeyi",
    "duzey": "düzey",
    "duzgun": "düzgün",
    "duzenli": "düzenli",
    "duzeltilmis": "düzeltilmiş",
    "duzenleme": "düzenleme",
    "duzgun": "düzgün",
    "duzeltme": "düzeltme",
    "duzeltir": "düzeltir",
    "duzelten": "düzelten",
    "duzensiz": "düzensiz",
    "duzensizlik": "düzensizlik",
    "duzlem": "düzlem",
    "duzlemi": "düzlemi",
    "duzlemde": "düzlemde",
    "duzleminde": "düzleminde",
    "gore": "göre",
    "gorere": "görere",
    "goren": "gören",
    "gorur": "görür",
    "gorulur": "görülür",
    "goruluyor": "görülüyor",
    "gorunmek": "görünmek",
    "gorunum": "görünüm",
    "gorunur": "görünür",
    "gorunen": "görünen",
    "goruntu": "görüntü",
    "goruntude": "görüntüde",
    "goruntunun": "görüntünün",
    "goruntuyu": "görüntüyü",
    "goruntuye": "görüntüye",
    "goruntuden": "görüntüden",
    "goruntuyle": "görüntüyle",
    "goruntuler": "görüntüler",
    "goruntudeki": "görüntüdeki",
    "gorseli": "görseli",
    "goru": "görü",
    "gozun": "gözün",
    "goz": "göz",
    "gozun": "gözün",
    "gozetilerek": "gözetilerek",
    "gozetilen": "gözetilen",
    "gozetilmeden": "gözetilmeden",
    "gozetilmektedir": "gözetilmektedir",
    "gozlemlenmistir": "gözlemlenmiştir",
    "gozlemleme": "gözlemleme",
    "gozlemsel": "gözlemsel",
    "gozlemci": "gözlemci",
    "gozlemde": "gözlemde",
    "gozlem": "gözlem",
    "gozlemlere": "gözlemlere",
    "uzun": "uzun",
    "uzunluk": "uzunluk",
    "uzaklik": "uzaklık",
    "uzakligi": "uzaklığı",
    "uzakliktan": "uzaklıktan",
    "uzaklikta": "uzaklıkta",
    "uzaklasan": "uzaklaşan",
    "uzaklasma": "uzaklaşma",
    "uzaklasmis": "uzaklaşmış",
    "uzaklasmak": "uzaklaşmak",
    "uzaklasacak": "uzaklaşacak",
    "uzerine": "üzerine",
    "uzerinde": "üzerinde",
    "uzerinden": "üzerinden",
    "uzun": "uzun",
    "ust": "üst",
    "ustlenen": "üstlenen",
    "ustlenecek": "üstlenecek",
    "ustunde": "üstünde",
    "ustunden": "üstünden",
    "yontem": "yöntem",
    "yontemi": "yöntemi",
    "yontemler": "yöntemler",
    "yontemlere": "yöntemlere",
    "yontemlerine": "yöntemlerine",
    "donus": "dönüş",
    "donusu": "dönüşü",
    "donusum": "dönüşüm",
    "donusumu": "dönüşümü",
    "donusturulmesi": "dönüştürülmesi",
    "donus": "dönüş",
    "donmes": "dönmes",
    "donmesi": "dönmesi",
    "donmesini": "dönmesini",
    "donmesine": "dönmesine",
    "donen": "dönen",
    "donmesi": "dönmesi",
    "doner": "döner",
    "dort": "dört",
    "ucuncu": "üçüncü",
    "yasi": "yaşı",
    "yas": "yaş",
    "uretim": "üretim",
    "uretici": "üretici",
    "uretmek": "üretmek",
    "uretildi": "üretildi",
    "uretilen": "üretilen",
    "uretilmistir": "üretilmiştir",
    "uretmistir": "üretmiştir",
    "uretir": "üretir",
    "uretip": "üretip",
    "uretebilmek": "üretebilmek",
    "ucretsiz": "ücretsiz",
    "ucr": "ücr",
    "gerceklestir": "gerçekleştir",
    "gerceklestiril": "gerçekleştiril",
    "gerceklestirme": "gerçekleştirme",
    "gerceklesir": "gerçekleşir",
    "gerceklesmis": "gerçekleşmiş",
    "gerceklesmistir": "gerçekleşmiştir",
    "gercek": "gerçek",
    "gercekt": "gerçekt",
    "gercege": "gerçeğe",
    "gercegi": "gerçeği",
    "gerek": "gerek",
    "gerekt": "gerekt",
    "gereklilik": "gereklilik",
    "gerekir": "gerekir",
    "gerektir": "gerektir",
    "gereken": "gereken",
    "gereksinim": "gereksinim",
    "gereksinimleri": "gereksinimleri",
    "gore": "göre",
    "ihtiyac": "ihtiyaç",
    "ihtiyaci": "ihtiyacı",
    "ihtiyaclar": "ihtiyaçlar",
    "ihtiyaclari": "ihtiyaçları",
    "kapsam": "kapsam",
    "kapsami": "kapsamı",
    "kapsamli": "kapsamlı",
    "kapsayan": "kapsayan",
    "kapsayici": "kapsayıcı",
    "kapsadig": "kapsadığ",
    "siklikla": "sıklıkla",
    "sik": "sık",
    "siklik": "sıklık",
    "tasiyici": "taşıyıcı",
    "tasiyan": "taşıyan",
    "tasinacak": "taşınacak",
    "tasinan": "taşınan",
    "tasiyici": "taşıyıcı",
    "tasiyicidaki": "taşıyıcıdaki",
    "tasiyicinin": "taşıyıcının",
    "tasiyiciya": "taşıyıcıya",
    "kameranin": "kameranın",
    "kameranindan": "kameranındaki",
    "kamerasinin": "kamerasının",
    "kamerasini": "kamerasını",
    "kamerasi": "kamerası",
    "kamerasindan": "kamerasından",
    "kamerasi": "kamerası",
    "yapilan": "yapılan",
    "yapilmistir": "yapılmıştır",
    "yapilmamistir": "yapılmamıştır",
    "yapilabil": "yapılabil",
    "yapilabilmesi": "yapılabilmesi",
    "yapilabilmesini": "yapılabilmesini",
    "yapilacak": "yapılacak",
    "yapilan": "yapılan",
    "yapis": "yapış",
    "yapilamaz": "yapılamaz",
    "yapilanma": "yapılanma",
    "yapilmaz": "yapılmaz",
    "yapilmamaktadir": "yapılmamaktadır",
    "yapilmasi": "yapılması",
    "yapilamayan": "yapılamayan",
    "yapilamazsa": "yapılamazsa",
    "yapi": "yapı",
    "yapilarda": "yapılarda",
    "yapidir": "yapıdır",
    "yapidaki": "yapıdaki",
    "konumu": "konumu",
    "konumlari": "konumları",
    "konumlandirma": "konumlandırma",
    "konumlandirmasi": "konumlandırması",
    "konumlandirmaya": "konumlandırmaya",
    "konumlandirilan": "konumlandırılan",
    "konumlandirmak": "konumlandırmak",
    "konumlandirilmistir": "konumlandırılmıştır",
    "konumlandirici": "konumlandırıcı",
    "donusumu": "dönüşümü",
    "donus": "dönüş",
    "donusum": "dönüşüm",
    "donanim": "donanım",
    "donanimi": "donanımı",
    "donanimin": "donanımın",
    "donanimda": "donanımda",
    "donanima": "donanıma",
    "donanimsal": "donanımsal",
    "donanimi": "donanımı",
    "donanimina": "donanımına",
    "donanimsal": "donanımsal",
    "donanim": "donanım",
    "yari": "yarı",
    "yariyora": "yarıyora",
    "yarisi": "yarısı",
    "yardimci": "yardımcı",
    "yardimi": "yardımı",
    "yardimiyla": "yardımıyla",
    "yardim": "yardım",
    "yapilanm": "yapılanm",
    "yatay": "yatay",
    "dikey": "dikey",
    "ekseni": "ekseni",
    "eksen": "eksen",
    "eklem": "eklem",
    "eklemi": "eklemi",
    "eklemler": "eklemler",
    "eklemlere": "eklemlere",
    "eklemlerin": "eklemlerin",
    "eklemleri": "eklemleri",
    "eklenmesi": "eklenmesi",
    "eklenmis": "eklenmiş",
    "eklenmistir": "eklenmiştir",
    "ekleme": "ekleme",
    "elektronik": "elektronik",
    "elektrik": "elektrik",
    "kontrol": "kontrol",
    "kontrolu": "kontrolü",
    "kontrolun": "kontrolün",
    "kontrolunden": "kontrolünden",
    "kontroluyle": "kontrolüyle",
    "kontroluyle": "kontrolüyle",
    "saglayan": "sağlayan",
    "saglayacak": "sağlayacak",
    "saglar": "sağlar",
    "saglam": "sağlam",
    "saglanmis": "sağlanmış",
    "saglamak": "sağlamak",
    "saglamis": "sağlamış",
    "saglamistir": "sağlamıştır",
    "saglayacak": "sağlayacak",
    "saglayamamaktadir": "sağlayamamaktadır",
    "sayisi": "sayısı",
    "sayilarda": "sayılarda",
    "sayisal": "sayısal",
    "anlik": "anlık",
    "ardisik": "ardışık",
    "ardisikli": "ardışıklı",
    "aralik": "aralık",
    "araligi": "aralığı",
    "araligin": "aralığın",
    "araliginda": "aralığında",
    "araliklari": "aralıkları",
    "araliklarinda": "aralıklarında",
    "ayri": "ayrı",
    "ayrintili": "ayrıntılı",
    "ayrim": "ayrım",
    "ayri": "ayrı",
    "ayrintili": "ayrıntılı",
    "ayrildig": "ayrıldığ",
    "ayrilan": "ayrılan",
    "ayrilmistir": "ayrılmıştır",
    "ayri": "ayrı",
    "ayrim": "ayrım",
    "bagimsiz": "bağımsız",
    "baglanti": "bağlantı",
    "baglantinin": "bağlantının",
    "baglantilar": "bağlantılar",
    "baglantili": "bağlantılı",
    "baglilig": "bağlılığ",
    "bagliligi": "bağlılığı",
    "baglilik": "bağlılık",
    "bagimlilik": "bağımlılık",
    "bagimsiz": "bağımsız",
    "bagi": "bağı",
    "baglar": "bağlar",
    "baglan": "bağlan",
    "baglanan": "bağlanan",
    "bagliligi": "bağlılığı",
    "baslangic": "başlangıç",
    "baslangici": "başlangıcı",
    "baslat": "başlat",
    "baslatma": "başlatma",
    "baslatmak": "başlatmak",
    "baslatmis": "başlatmış",
    "baslatildi": "başlatıldı",
    "baslatilmis": "başlatılmış",
    "baslatilan": "başlatılan",
    "basi": "başı",
    "basta": "başta",
    "basari": "başarı",
    "basarili": "başarılı",
    "basariyla": "başarıyla",
    "basarimi": "başarımı",
    "boyut": "boyut",
    "boyutu": "boyutu",
    "boyle": "böyle",
    "bolgeleri": "bölgeleri",
    "bolum": "bölüm",
    "bolumde": "bölümde",
    "bolumu": "bölümü",
    "bolumler": "bölümler",
    "bolumun": "bölümün",
    "bolumune": "bölümüne",
    "bolge": "bölge",
    "tum": "tüm",
    "tutar": "tutar",
    "tutarsiz": "tutarsız",
    "tutarli": "tutarlı",
    "tutarliligi": "tutarlılığı",
    "tutarli": "tutarlı",
    "tutarsizlik": "tutarsızlık",
    "uygulanmistir": "uygulanmıştır",
    "uygulanan": "uygulanan",
    "uygulanmamistir": "uygulanmamıştır",
    "uygulanir": "uygulanır",
    "uygulayan": "uygulayan",
    "olusan": "oluşan",
    "olusur": "oluşur",
    "olustur": "oluştur",
    "olusum": "oluşum",
    "olusturma": "oluşturma",
    "olusturulmus": "oluşturulmuş",
    "olusturulmustur": "oluşturulmuştur",
    "olusabilecek": "oluşabilecek",
    "olusumu": "oluşumu",
    "olusturmak": "oluşturmak",
    "olusturup": "oluşturup",
    "olus": "oluş",
    "olusan": "oluşan",
    "olustugu": "oluştuğu",
    "okudugu": "okuduğu",
    "okuyup": "okuyup",
    "okumas": "okumas",
    "okudugu": "okuduğu",
    "okur": "okur",
    "kosul": "koşul",
    "kosullar": "koşullar",
    "kosullarinda": "koşullarında",
    "kosulu": "koşulu",
    "tasarim": "tasarım",
    "tasarima": "tasarıma",
    "tasarlanmistir": "tasarlanmıştır",
    "tasarlanmis": "tasarlanmış",
    "tasarlayan": "tasarlayan",
    "tasarlamak": "tasarlamak",
    "sirasinda": "sırasında",
    "sirayla": "sırayla",
    "sirasi": "sırası",
    "sira": "sıra",
    "sirali": "sıralı",
    "siralanmasi": "sıralanması",
    "siralanmis": "sıralanmış",
    "yaklasik": "yaklaşık",
    "yaklasim": "yaklaşım",
    "yaklasiminin": "yaklaşımının",
    "yaklasimi": "yaklaşımı",
    "yaklasimina": "yaklaşımına",
    "yaklasiminda": "yaklaşımında",
    "yaklasimindan": "yaklaşımından",
    "yaklasan": "yaklaşan",
    "yaklasmis": "yaklaşmış",
    "yaklasacak": "yaklaşacak",
    "yaklasma": "yaklaşma",
    "yakin": "yakın",
    "yakinin": "yakının",
    "yakindaki": "yakındaki",
    "yakininda": "yakınında",
    "yansiyor": "yansıyor",
    "yansimis": "yansımış",
    "yansitilan": "yansıtılan",
    "yansi": "yansı",
    "ag": "ağ",
    "agi": "ağı",
    "aginda": "ağında",
    "agina": "ağına",
    "agirlik": "ağırlık",
    "agirligi": "ağırlığı",
    "agirligin": "ağırlığın",
    "agirlikli": "ağırlıklı",
    "agirlik": "ağırlık",
    "saglik": "sağlık",
    "saglikli": "sağlıklı",
    "sagliksizlik": "sağlıksızlık",
    "amaclar": "amaçlar",
    "amaci": "amacı",
    "amac": "amaç",
    "amacli": "amaçlı",
    "amaclar": "amaçlar",
    "amaclamak": "amaçlamak",
    "amacindan": "amacından",
    "amacina": "amacına",
    "amaclayan": "amaçlayan",
    "iceren": "içeren",
    "iceriyor": "içeriyor",
    "icerigi": "içeriği",
    "icerikleri": "içerikleri",
    "iceriklere": "içeriklere",
    "iceriyor": "içeriyor",
    "ucretle": "ücretle",
    "ucret": "ücret",
    "haberles": "haberleş",
    "haberlesme": "haberleşme",
    "haberlesir": "haberleşir",
    "isaret": "işaret",
    "isaretleri": "işaretleri",
    "isareti": "işareti",
    "isaretlenen": "işaretlenen",
    "is": "iş",
    "istasyonu": "istasyonu",
    "iste": "işte",
    "isleme": "işleme",
    "isleyen": "işleyen",
    "islenip": "işlenip",
    "isleyici": "işleyici",
    "islenmesi": "işlenmesi",
    "islem": "işlem",
    "islemi": "işlemi",
    "islemci": "işlemci",
    "islemleri": "işlemleri",
    "islenmis": "işlenmiş",
    "isigi": "ışığı",
    "isik": "ışık",
    "izleme": "izleme",
    "izleyici": "izleyici",
    "izleyen": "izleyen",
    "izleyebil": "izleyebil",
    "kademeli": "kademeli",
    "kademe": "kademe",
    "kademeleri": "kademeleri",
    "carpan": "çarpan",
    "carpilarak": "çarpılarak",
    "cesitli": "çeşitli",
    "cesit": "çeşit",
    "cevap": "cevap",
    "ceviren": "çeviren",
    "cevrim": "çevrim",
    "cevreleyen": "çevreleyen",
    "calistirilan": "çalıştırılan",
    "cikma": "çıkma",
    "cikan": "çıkan",
    "ciktigi": "çıktığı",
    "cikis": "çıkış",
    "cikti": "çıktı",
    "ciktilari": "çıktıları",
    "ciktinin": "çıktının",
    "ciktilarini": "çıktılarını",
    "ciktilarinin": "çıktılarının",
    "cikislari": "çıkışları",
    "cikislarini": "çıkışlarını",
    "ciktisi": "çıktısı",
    "cevre": "çevre",
    "calisma": "çalışma",
    "carpik": "çarpık",
    "cesidi": "çeşidi",
    "cozulebilir": "çözülebilir",
    "cozum": "çözüm",
    "cozumu": "çözümü",
    "cozumler": "çözümler",
    "cozumleri": "çözümleri",
    "cozunurluk": "çözünürlük",
    "cozunurluklu": "çözünürlüklü",
    "cozunurluklerinde": "çözünürlüklerinde",
    "cozunurluk": "çözünürlük",
    "guc": "güç",
    "gucu": "gücü",
    "gucun": "gücün",
    "guvenli": "güvenli",
    "guvenlik": "güvenlik",
    "guvenligi": "güvenliği",
    "guvenilirligi": "güvenilirliği",
    "guvenilir": "güvenilir",
    "guvenilirlik": "güvenilirlik",
    "guncel": "güncel",
    "guncelleyen": "güncelleyen",
    "guncelleme": "güncelleme",
    "guncelle": "güncelle",
    "guncellenir": "güncellenir",
    "guvenmek": "güvenmek",
    "geli": "geli",
    "gelisim": "gelişim",
    "gelistirme": "geliştirme",
    "gelistirilen": "geliştirilen",
    "gelistirilmistir": "geliştirilmiştir",
    "gelistirilir": "geliştirilir",
    "gelistirme": "geliştirme",
    "gelistirmek": "geliştirmek",
    "gelistirmis": "geliştirmiş",
    "gelistirilebilmesi": "geliştirilebilmesi",
    "gelistirilebilmesini": "geliştirilebilmesini",
    "gomulu": "gömülü",
    "gomuluy": "gömülüy",
    "gomuluyle": "gömülüyle",
    "gomulus": "gömülüş",
    "gomulmusler": "gömülmüşler",
    "gomulmus": "gömülmüş",
    "gomulu": "gömülü",
    "Bagimliklar": "Bağımlılıklar",
    "bagimliliklari": "bağımlılıkları",
    "duzenli": "düzenli",
    "duzlemde": "düzlemde",
    "duzlem": "düzlem",
    "icerigi": "içeriği",
    "icermek": "içermek",
    "icermez": "içermez",
    "icermek": "içermek",
    "ileride": "ileride",
    "ileri": "ileri",
    "iyilestir": "iyileştir",
    "iyilestirilmis": "iyileştirilmiş",
    "iyilestirme": "iyileştirme",
    "iyilestirmeler": "iyileştirmeler",
    "ileri": "ileri",
    "icindeki": "içindeki",
    "icindeyse": "içindeyse",
    "icindeki": "içindeki",
    "iyi": "iyi",
    "iyice": "iyice",
    "iyice": "iyice",
    "ilgili": "ilgili",
    "iletisim": "iletişim",
    "ileti": "ileti",
    "icine": "içine",
    "indirilebilir": "indirilebilir",
    "indirilmis": "indirilmiş",
    "issizlik": "işsizlik",
    "uyari": "uyarı",
    "uyarilarin": "uyarıların",
    "uyarisi": "uyarısı",
    "uyari": "uyarı",
    "uyaracak": "uyaracak",
    "uygulanabilirli": "uygulanabilirli",
    "uygulanabilir": "uygulanabilir",
    "uygun": "uygun",
    "uygunlugu": "uygunluğu",
    "duruslari": "duruşları",
    "durus": "duruş",
    "donen": "dönen",
    "dolu": "dolu",
    "kalmis": "kalmış",
    "kalmistir": "kalmıştır",
    "kaldigi": "kaldığı",
    "kalan": "kalan",
    "kaldigi": "kaldığı",
    "deger": "değer",
    "degeri": "değeri",
    "degerleri": "değerleri",
    "degerlerini": "değerlerini",
    "degerinin": "değerinin",
    "degerine": "değerine",
    "degerlendirme": "değerlendirme",
    "degerlerle": "değerlerle",
    "degerinden": "değerinden",
    "degerinin": "değerinin",
    "degisik": "değişik",
    "degis": "değiş",
    "degisim": "değişim",
    "degisimi": "değişimi",
    "degisimine": "değişimine",
    "degisimindeki": "değişimindeki",
    "degisken": "değişken",
    "degiskenleri": "değişkenleri",
    "degistirme": "değiştirme",
    "degistirme": "değiştirme",
    "degistirilebilir": "değiştirilebilir",
    "degistirir": "değiştirir",
    "degistirme": "değiştirme",
    "degildir": "değildir",
    "degil": "değil",
    "deginilen": "değinilen",
    "telafi": "telafi",
    "telefon": "telefon",
    "telefonun": "telefonun",
    "telefondan": "telefondan",
    "telefona": "telefona",
    "telefonu": "telefonu",
    "saglayama": "sağlayama",
    "fiziksel": "fiziksel",
    "fiziksel": "fiziksel",
    "fiili": "fiili",
    "fiilen": "fiilen",
    "olumlu": "olumlu",
    "olumsuz": "olumsuz",
    "olarak": "olarak",
    "olusan": "oluşan",
    "olarak": "olarak",
    "ozellikle": "özellikle",
    "siklikla": "sıklıkla",
    "kullaniminin": "kullanımının",
    "kullaniminin": "kullanımının",
    "varlig": "varlığ",
    "varligi": "varlığı",
    "vardir": "vardır",
    "yararli": "yararlı",
    "tabanli": "tabanlı",
    "tabanindan": "tabanından",
    "tabani": "tabanı",
    "tabaninda": "tabanında",
    "boyunca": "boyunca",
    "buyuk": "büyük",
    "buyukluk": "büyüklük",
    "buyuklugu": "büyüklüğü",
    "buyuklugunun": "büyüklüğünün",
    "buyuktur": "büyüktür",
    "buyuyen": "büyüyen",
    "kareli": "kareli",
    "kare": "kare",
    "kareler": "kareler",
    "karelerin": "karelerin",
    "kareye": "kareye",
    "donus": "dönüş",
    "donusumu": "dönüşümü",
    "donusumun": "dönüşümün",
    "karsi": "karşı",
    "karsi": "karşı",
    "karsilastirma": "karşılaştırma",
    "karsisinda": "karşısında",
    "karsiliyor": "karşılıyor",
    "karsilamak": "karşılamak",
    "karsilamada": "karşılamada",
    "karsilanir": "karşılanır",
    "karsilastirildiginda": "karşılaştırıldığında",
    "karsilastirilmis": "karşılaştırılmış",
    "karsilanmasi": "karşılanması",
    "karsilastirma": "karşılaştırma",
    "karsilastirilarak": "karşılaştırılarak",
    "karar": "karar",
    "karari": "kararı",
    "kararli": "kararlı",
    "kararliligi": "kararlılığı",
    "kararliligi": "kararlılığı",
    "kararlilik": "kararlılık",
    "kararsiz": "kararsız",
    "kararsizlik": "kararsızlık",
    "kayda": "kayda",
    "kayit": "kayıt",
    "kayitli": "kayıtlı",
    "kayitlari": "kayıtları",
    "kayidi": "kaydı",
    "kayip": "kayıp",
    "kayipi": "kayıpı",
    "kayip": "kayıp",
    "kayipla": "kayıpla",
    "kayma": "kayma",
    "kaymasi": "kayması",
    "kaymis": "kaymış",
    "kaynakli": "kaynaklı",
    "kaynaklarda": "kaynaklarda",
    "kaynak": "kaynak",
    "kaynagi": "kaynağı",
    "kaynaktan": "kaynaktan",
    "kaynaklara": "kaynaklara",
    "kaynaginin": "kaynağının",
    "kelimelerle": "kelimelerle",
    "kelimeleri": "kelimeleri",
    "kelime": "kelime",
    "Kelimeler": "Kelimeler",
    "kollari": "kolları",
    "kol": "kol",
    "kolun": "kolun",
    "kolu": "kolu",
    "kolayligi": "kolaylığı",
    "kolay": "kolay",
    "kolaylastir": "kolaylaştır",
    "kolaylastirici": "kolaylaştırıcı",
    "kalmaktadir": "kalmaktadır",
    "kalmak": "kalmak",
    "kismi": "kısmı",
    "kismin": "kısmın",
    "kisin": "kışın",
    "kisitlama": "kısıtlama",
    "kisitlamalari": "kısıtlamaları",
    "kisitlamasi": "kısıtlaması",
    "kisi": "kişi",
    "kisilere": "kişilere",
    "kisaltma": "kısaltma",
    "kisa": "kısa",
    "kisaca": "kısaca",
    "kisalmis": "kısalmış",
    "klasik": "klasik",
    "konum": "konum",
    "konumu": "konumu",
    "konumunda": "konumunda",
    "konumundaki": "konumundaki",
    "konumlandirma": "konumlandırma",
    "kontrolsuz": "kontrolsüz",
    "kontroluyle": "kontrolüyle",
    "korunmus": "korunmuş",
    "korunmustur": "korunmuştur",
    "korumak": "korumak",
    "koruyan": "koruyan",
    "korunur": "korunur",
    "korur": "korur",
    "korunan": "korunan",
    "kullanic": "kullanıc",
    "merkezi": "merkezi",
    "merkez": "merkez",
    "merkezleme": "merkezleme",
    "merkezlemek": "merkezlemek",
    "metrik": "metrik",
    "mevcut": "mevcut",
    "mevcuttur": "mevcuttur",
    "mevcut": "mevcut",
    "mantik": "mantık",
    "mantiksal": "mantıksal",
    "mantigi": "mantığı",
    "mantigi": "mantığı",
    "mantiginda": "mantığında",
    "mantiksal": "mantıksal",
    "matematiksel": "matematiksel",
    "modulun": "modülün",
    "modul": "modül",
    "modullere": "modüllere",
    "moduller": "modüller",
    "modeller": "modeller",
    "model": "model",
    "modeli": "modeli",
    "monitor": "monitör",
    "monitoru": "monitörü",
    "monitorun": "monitörün",
    "mudahale": "müdahale",
    "muhendislik": "mühendislik",
    "obesin": "öbesin",
    "obje": "obje",
    "objesi": "objesi",
    "objektif": "objektif",
    "onerilen": "önerilen",
    "onerilir": "önerilir",
    "onerilmistir": "önerilmiştir",
    "onerilen": "önerilen",
    "oneriliyor": "öneriliyor",
    "oneri": "öneri",
    "onerilen": "önerilen",
    "ozdes": "özdeş",
    "onceki": "önceki",
    # "once" cikarildi - "boot-once" teknik terim cakismasi
    "oncelikle": "öncelikle",
    "onunde": "önünde",
    "onun": "onun",
    "operator": "operatör",
    "operatorun": "operatörün",
    "operatorunu": "operatörünü",
    "operasyon": "operasyon",
    "ortalama": "ortalama",
    "ortalanan": "ortalanan",
    "ortam": "ortam",
    "ortami": "ortamı",
    "ortaminda": "ortamında",
    "ortamlara": "ortamlara",
    "olusabilir": "oluşabilir",
    "okur": "okur",
    "okumak": "okumak",
    "olmasi": "olması",
    "olmadan": "olmadan",
    "olmadigi": "olmadığı",
    "olmus": "olmuş",
    "olmustur": "olmuştur",
    "onerilen": "önerilen",
    "oneriler": "öneriler",
    "onerilen": "önerilen",
    "onerilmistir": "önerilmiştir",
    "olcuye": "ölçüye",
    "olcusu": "ölçüsü",
    "olcekli": "ölçekli",
    "olcumler": "ölçümler",
    "ozetlemek": "özetlemek",
    "personel": "personel",
    "perspektifi": "perspektifi",
    "planlama": "planlama",
    "planlanan": "planlanan",
    "planlanmistir": "planlanmıştır",
    "planet": "planet",
    "potansiyometre": "potansiyometre",
    "pratigi": "pratiği",
    "prensip": "prensip",
    "prototip": "prototip",
    "prototipi": "prototipi",
    "prototipte": "prototipte",
    "prototipin": "prototipin",
    "prototipini": "prototipini",
    "prototipler": "prototipler",
    "rastgele": "rastgele",
    "redüktör": "redüktör",
    "reduktor": "redüktör",
    "rehber": "rehber",
    "rehberi": "rehberi",
    "rehberinde": "rehberinde",
    "rehberlik": "rehberlik",
    "rehberinde": "rehberinde",
    "rehberler": "rehberler",
    "renkli": "renkli",
    "repo": "repo",
    "raporun": "raporun",
    "raporda": "raporda",
    "raporu": "raporu",
    "raporlama": "raporlama",
    "raporlamak": "raporlamak",
    "raporlamis": "raporlamış",
    "raporlamada": "raporlamada",
    "rolu": "rolü",
    "rolune": "rolüne",
    "rolun": "rolün",
    "salim": "salım",
    "salinim": "salınım",
    "saglar": "sağlar",
    "saglamas": "sağlamas",
    "sapma": "sapma",
    "sapmasi": "sapması",
    "sapan": "sapan",
    "secilen": "seçilen",
    "secimi": "seçimi",
    "secmek": "seçmek",
    "secime": "seçime",
    "secimini": "seçimini",
    "secim": "seçim",
    "secimleri": "seçimleri",
    "secimi": "seçimi",
    "sensoru": "sensörü",
    "sensorun": "sensörün",
    "sensorunun": "sensörünün",
    "sensoruyle": "sensörüyle",
    "sensorler": "sensörler",
    "sensorleri": "sensörleri",
    "sensorlere": "sensörlere",
    "sensorlerin": "sensörlerin",
    "sensorlerinin": "sensörlerinin",
    "sensoruyle": "sensörüyle",
    "sensoryle": "sensöryle",
    "sicaklik": "sıcaklık",
    "sicakligi": "sıcaklığı",
    "silent": "silent",
    "sinif": "sınıf",
    "siniri": "sınırı",
    "sinir": "sınır",
    "sinirli": "sınırlı",
    "sinirligi": "sınırlığı",
    "sinirlama": "sınırlama",
    "sinirlamasi": "sınırlaması",
    "sinirligini": "sınırlığını",
    "sinirliligi": "sınırlılığı",
    "sinirliligi": "sınırlılığı",
    "sinirliliklar": "sınırlılıklar",
    "sinirliliklari": "sınırlılıkları",
    "sinirlandir": "sınırlandır",
    "sinirlandirma": "sınırlandırma",
    "sinirlandirmaktadir": "sınırlandırmaktadır",
    "sinirlamak": "sınırlamak",
    "sinirini": "sınırını",
    "sinirina": "sınırına",
    "sik": "sık",
    "siklik": "sıklık",
    "soft": "soft",
    "stabil": "stabil",
    "subprocess": "subprocess",
    "sureli": "süreli",
    "sure": "süre",
    "suresi": "süresi",
    "suresinde": "süresinde",
    "suresince": "süresince",
    "surekli": "sürekli",
    "surec": "süreç",
    "surecinde": "sürecinde",
    "surekli": "sürekli",
    "surucu": "sürücü",
    "surucusu": "sürücüsü",
    "surucu": "sürücü",
    "surucusunu": "sürücüsünü",
    "surucu": "sürücü",
    "surucular": "sürücüler",
    "surucusu": "sürücüsü",
    "surucuye": "sürücüye",
    "surme": "sürme",
    "surulen": "sürülen",
    "sweep": "sweep",
    "tabanli": "tabanlı",
    "tahmini": "tahmini",
    "tahmin": "tahmin",
    "tahminleri": "tahminleri",
    "tek": "tek",
    "tek-turlu": "tek-turlu",
    "telefonun": "telefonun",
    "test": "test",
    "testte": "testte",
    "testlerinde": "testlerinde",
    "testlerinde": "testlerinde",
    "testleri": "testleri",
    "telefonun": "telefonun",
    "tetiklenen": "tetiklenen",
    "tetiklenmesi": "tetiklenmesi",
    "tetigi": "tetiği",
    "tetigin": "tetiğin",
    "tetigi": "tetiği",
    "tetiklemeyle": "tetiklemeyle",
    "tetikleyen": "tetikleyen",
    "tetiklemis": "tetiklemiş",
    "tetiklenen": "tetiklenen",
    "tetiklendigi": "tetiklendiği",
    "tek-turlu": "tek-turlu",
    "tepkisi": "tepkisi",
    "tepki": "tepki",
    "tepkisinde": "tepkisinde",
    "tepkisinin": "tepkisinin",
    "tedbiri": "tedbiri",
    "tedbiridir": "tedbiridir",
    "tedbirleri": "tedbirleri",
    "tutucu": "tutucu",
    "tutmus": "tutmuş",
    "tutmaya": "tutmaya",
    "tutmak": "tutmak",
    "ucretsiz": "ücretsiz",
    "ulasim": "ulaşım",
    "ulasti": "ulaştı",
    "ulasir": "ulaşır",
    "umul": "umul",
    "vurgulamak": "vurgulamak",
    "vurgulanmasi": "vurgulanması",
    "vurgulayan": "vurgulayan",
    "vurgulanan": "vurgulanan",
    "vurgulamaktadir": "vurgulamaktadır",
    "veri": "veri",
    "verileri": "verileri",
    "verisini": "verisini",
    "verisi": "verisi",
    "verirken": "verirken",
    "verdi": "verdi",
    "verici": "verici",
    "verir": "verir",
    "viola": "Viola",
    "yari": "yarı",
    "yardim": "yardım",
    "yardimci": "yardımcı",
    "yatakta": "yatakta",
    "yetersizlik": "yetersizlik",
    "yetersiz": "yetersiz",
    "yetenek": "yetenek",
    "yetenekleri": "yetenekleri",
    "yetkili": "yetkili",
    "yetki": "yetki",
    "yetkisi": "yetkisi",
    "yorumu": "yorumu",
    "yorumlama": "yorumlama",
    "yorum": "yorum",
    "yorumlanma": "yorumlanma",
    "yorumlanmasi": "yorumlanması",
    "yorum": "yorum",
    "yon": "yön",
    "yonu": "yönü",
    "yondeki": "yöndeki",
    "yonelmek": "yönelmek",
    "yonelir": "yönelir",
    "yoneltilir": "yöneltilir",
    "yonelmis": "yönelmiş",
    "yonelmistir": "yönelmiştir",
    "yonelimi": "yönelimi",
    "yonu": "yönü",
    "yonelimi": "yönelimi",
    "yontem": "yöntem",
    "yontemi": "yöntemi",
    "yapilan": "yapılan",
    "yapilmistir": "yapılmıştır",
    "yumusak": "yumuşak",
    "yumusakligi": "yumuşaklığı",
    "yumusatma": "yumuşatma",
    "yuzeyi": "yüzeyi",
    "yuzey": "yüzey",
    "yuzde": "yüzde",
    "zorlanan": "zorlanan",
    "zorlanma": "zorlanma",
    "zorlanmasi": "zorlanması",
    "zorlandig": "zorlandığ",
    "zorlanmadan": "zorlanmadan",
    "zorlu": "zorlu",
    "zorlukla": "zorlukla",
    "zorunda": "zorunda",
    "zorunlu": "zorunlu",
    "zaten": "zaten",
    "Haziran": "Haziran",
    "Mehmet": "Mehmet",
    "Fatih": "Fatih",
    "uzeyetlenmemis": "üzeyetlenmemiş",
    # Donanim isimleri (proper noun, gegmesin)
    # Teensy, NEMA17, TMC2209, AS5600, PCA9548A, MediaPipe, OpenCV,
    # MG996R, Python, JSON, USB, MJPEG, IP, OSHA, CCOHS, ROS2 - DOKUNMA
}


# Eksik kelimeler (lowercase) - tarama sonrasi eklendi
_TR_MAP_EXTRA: dict[str, str] = {
    # case-insensitive matching kullanilan kelimeler
    "sekil": "şekil",
    "tablo": "tablo",  # ASCII same
    "goruntu": "görüntü",
    "goruntude": "görüntüde",
    "goruntunun": "görüntünün",
    "goruntuyu": "görüntüyü",
    "goruntuye": "görüntüye",
    "goruntuden": "görüntüden",
    "goruntuyle": "görüntüyle",
    "goruntudeki": "görüntüdeki",
    "vektor": "vektör",
    "vektoru": "vektörü",
    "vektorunu": "vektörünü",
    "vektorunde": "vektöründe",
    "donusturulur": "dönüştürülür",
    "donusturulen": "dönüştürülen",
    "donusturen": "dönüştüren",
    "donusturmek": "dönüştürmek",
    "donusturmesi": "dönüştürmesi",
    "donuslerine": "dönüşlerine",
    "yesil": "yeşil",
    "kirmizi": "kırmızı",
    "mavi": "mavi",
    "sari": "sarı",
    "siyah": "siyah",
    "beyaz": "beyaz",
    "basinda": "başında",
    "basindan": "başından",
    "gecirilen": "geçirilen",
    "geciren": "geçiren",
    "gecirir": "geçirir",
    "gecmek": "geçmek",
    "gectikten": "geçtikten",
    "gecisleri": "geçişleri",
    "gecisi": "geçişi",
    "gecirilmis": "geçirilmiş",
    "gecmektedir": "geçmektedir",
    "gecmis": "geçmiş",
    "gecme": "geçme",
    "gecer": "geçer",
    "gectikce": "geçtikçe",
    "surenin": "sürenin",
    "surec": "süreç",
    "surecinde": "sürecinde",
    "suren": "süren",
    "surekli": "sürekli",
    "sureli": "süreli",
    "suresinde": "süresinde",
    "suresince": "süresince",
    "suresi": "süresi",
    "sure": "süre",
    "artmasi": "artması",
    "artmis": "artmış",
    "artirilan": "artırılan",
    "artar": "artar",
    "artirilmasi": "artırılması",
    "arta": "arta",
    "artisi": "artışı",
    "artis": "artış",
    "ayarlanmasi": "ayarlanması",
    "ayarlanan": "ayarlanan",
    "ayarlanabilir": "ayarlanabilir",
    "ayarlanmis": "ayarlanmış",
    "ayarlanir": "ayarlanır",
    "ayarlamak": "ayarlamak",
    "ayarlayan": "ayarlayan",
    "ayarlanabilen": "ayarlanabilen",
    "ayarlama": "ayarlama",
    "ayarli": "ayarlı",
    "yanlis": "yanlış",
    "yanlislik": "yanlışlık",
    "sirt": "sırt",
    "sirti": "sırtı",
    "yaygin": "yaygın",
    "yaygina": "yaygına",
    "yayginlik": "yaygınlık",
    "yayginlasm": "yaygınlaşm",
    "yayginlasmis": "yaygınlaşmış",
    "yayginlasmistir": "yaygınlaşmıştır",
    "yayginlastirilan": "yaygınlaştırılan",
    "yayginlastirilmis": "yaygınlaştırılmış",
    "yayginlastirmistir": "yaygınlaştırmıştır",
    "yaylim": "yaylım",
    "calismada": "çalışmada",
    "calismadaki": "çalışmadaki",
    "calismayi": "çalışmayı",
    "calismaya": "çalışmaya",
    "calismayan": "çalışmayan",
    "cikarir": "çıkarır",
    "cikarilan": "çıkarılan",
    "cikari": "çıkarı",
    "cikarilmis": "çıkarılmış",
    "cikariyor": "çıkarıyor",
    "ciktigi": "çıktığı",
    "ciktilarinin": "çıktılarının",
    "cikismi": "çıkışmı",
    "farklari": "farkları",
    "farklilik": "farklılık",
    "farkli": "farklı",
    "fark": "fark",
    "farkindalik": "farkındalık",
    "farkinda": "farkında",
    "agi": "ağı",
    "agin": "ağın",
    "agina": "ağına",
    "aginda": "ağında",
    "agindaki": "ağındaki",
    "agindan": "ağından",
    "oran": "oran",
    "orani": "oranı",
    "oraninin": "oranının",
    "oranindan": "oranından",
    "oranina": "oranına",
    "oraninda": "oranında",
    "yumusak": "yumuşak",
    "yumusakligi": "yumuşaklığı",
    "yumusatma": "yumuşatma",
    "yumusatilmis": "yumuşatılmış",
    "ari": "arı",
    "ari": "arı",
    "atilan": "atılan",
    "atilmasi": "atılması",
    "atildigi": "atıldığı",
    "atilirlar": "atılırlar",
    "atilirsa": "atılırsa",
    "bir": "bir",
    "biri": "biri",
    "birinde": "birinde",
    "birinden": "birinden",
    "birinin": "birinin",
    "birinin": "birinin",
    "biriyle": "biriyle",
    "birleştir": "birleştir",
    "birlikte": "birlikte",
    "birlestir": "birleştir",
    "birlestiri": "birleştiri",
    "birlestiren": "birleştiren",
    "birlestirildi": "birleştirildi",
    "birlestirilen": "birleştirilen",
    "birlestirilmistir": "birleştirilmiştir",
    "birlestirmek": "birleştirmek",
    "destek": "destek",
    "destekleyen": "destekleyen",
    "destekleyici": "destekleyici",
    "destekleyebilir": "destekleyebilir",
    "destekler": "destekler",
    "desteklendigi": "desteklendiği",
    "desteklenmis": "desteklenmiş",
    "desteklemektedir": "desteklemektedir",
    "destekleyen": "destekleyen",
    "iste": "işte",
    "isleyici": "işleyici",
    "islem": "işlem",
    "islemler": "işlemler",
    "islemi": "işlemi",
    "islemci": "işlemci",
    "islemcisi": "işlemcisi",
    "islemleri": "işlemleri",
    "islenmis": "işlenmiş",
    "islenmesi": "işlenmesi",
    "islenip": "işlenip",
    "isleyen": "işleyen",
    "isleme": "işleme",
    "isaret": "işaret",
    "isaretleri": "işaretleri",
    "isareti": "işareti",
    "is": "iş",
    "tepki": "tepki",
    "tepkisi": "tepkisi",
    "tepkisinde": "tepkisinde",
    "tepkisinin": "tepkisinin",
    "tepkile": "tepkile",
    "atik": "atık",
    "saldiri": "saldırı",
    "saldigi": "saldığı",
    "salinim": "salınım",
    "salinim": "salınım",
    "altyapi": "altyapı",
    "altyapisi": "altyapısı",
    "altyazi": "altyazı",
    "altinda": "altında",
    "altta": "altta",
    "anlatim": "anlatım",
    "anlatildigi": "anlatıldığı",
    "anlatilmistir": "anlatılmıştır",
    "anlatmak": "anlatmak",
    "anlatilan": "anlatılan",
    "anlatim": "anlatım",
    "anlam": "anlam",
    "anlami": "anlamı",
    "anlamin": "anlamın",
    "anlamli": "anlamlı",
    "anlamamiz": "anlamamız",
    "anlatim": "anlatım",
    "uretim": "üretim",
    "uretildi": "üretildi",
    "yansim": "yansım",
    "ardisik": "ardışık",
    "alici": "alıcı",
    "akili": "akıllı",
    "akilli": "akıllı",
    "akis": "akış",
    "akisi": "akışı",
    "akisin": "akışın",
    "akisi": "akışı",
    "akisinin": "akışının",
    "akisinda": "akışında",
    "alanlari": "alanları",
    "alanlarinda": "alanlarında",
    "alanlarinin": "alanlarının",
    "alma": "alma",
    "alimak": "alımak",
    "alindi": "alındı",
    "alinan": "alınan",
    "alinmistir": "alınmıştır",
    "alir": "alır",
    "alma": "alma",
    "alir": "alır",
    "alarak": "alarak",
    "alinmasi": "alınması",
    "alimak": "alımak",
    "almistir": "almıştır",
    "altyazisi": "altyazısı",
    "asimi": "aşımı",
    "asama": "aşama",
    "asamalar": "aşamalar",
    "asamasi": "aşaması",
    "asamasinda": "aşamasında",
    "asama": "aşama",
    "asamali": "aşamalı",
    "aslinda": "aslında",
    "agir": "ağır",
    "agirligin": "ağırlığın",
    "agirligi": "ağırlığı",
    "agirlik": "ağırlık",
    "agirlikli": "ağırlıklı",
    "agri": "ağrı",
    "akilli": "akıllı",
    "akademik": "akademik",
    "ancak": "ancak",
    "asagidaki": "aşağıdaki",
    "asagida": "aşağıda",
    "asagiya": "aşağıya",
    "asagisina": "aşağısına",
    "asagisindan": "aşağısından",
    "asagi": "aşağı",
    "asagidakileri": "aşağıdakileri",
    "asagidaki": "aşağıdaki",
    "asagiya": "aşağıya",
    "asamali": "aşamalı",
    "atan": "atan",
    "atilan": "atılan",
    "az": "az",
    "azaltir": "azaltır",
    "azaltan": "azaltan",
    "azaltacak": "azaltacak",
    "azaltici": "azaltıcı",
    "balik": "balık",
    "bakimi": "bakımı",
    "bakim": "bakım",
    "bakimindan": "bakımından",
    "bakima": "bakıma",
    "bakima": "bakıma",
    "barisik": "barışık",
    "bagi": "bağı",
    "bagimliligi": "bağımlılığı",
    "bagliyor": "bağlıyor",
    "bagli": "bağlı",
    "baglilik": "bağlılık",
    "baglanti": "bağlantı",
    "baglantiyla": "bağlantıyla",
    "baglanmis": "bağlanmış",
    "baglanmistir": "bağlanmıştır",
    "baglar": "bağlar",
    "bagliyor": "bağlıyor",
    "baka": "baka",
    "bakimindan": "bakımından",
    "bakar": "bakar",
    "bakan": "bakan",
    "boyun": "boyun",
    "boylesi": "böylesi",
    "boylelikle": "böylelikle",
    "boylece": "böylece",
    "boyle": "böyle",
    "bagimlilik": "bağımlılık",
    "boyle": "böyle",
    "calismayi": "çalışmayı",
    "carpi": "çarpı",
    "carpisma": "çarpışma",
    "carpan": "çarpan",
    "carpilarak": "çarpılarak",
    "cizmek": "çizmek",
    "cizgi": "çizgi",
    "cizgisi": "çizgisi",
    "cizgisi": "çizgisi",
    "cogu": "çoğu",
    "cok": "çok",
    "cogunlukla": "çoğunlukla",
    "cogunluk": "çoğunluk",
    "cevre": "çevre",
    "cevresinde": "çevresinde",
    "cevresel": "çevresel",
    "carpik": "çarpık",
    "dolayli": "dolaylı",
    "dolayisiyla": "dolayısıyla",
    "elektrigi": "elektriği",
    "elektrigini": "elektriğini",
    "fazi": "fazı",
    "fazi": "fazı",
    "kullanma": "kullanma",
    "kullanmistir": "kullanmıştır",
    "kullanilmistir": "kullanılmıştır",
    "kullaniliyor": "kullanılıyor",
    "kullanmak": "kullanmak",
    "kullanilarak": "kullanılarak",
    "kullanilan": "kullanılan",
    "kullanir": "kullanır",
    "kullanip": "kullanıp",
    "kullanan": "kullanan",
    "kullanim": "kullanım",
    "kullanimi": "kullanımı",
    "kullanimiyla": "kullanımıyla",
    "kullanimini": "kullanımını",
    "kullaniminda": "kullanımında",
    "kullanima": "kullanıma",
    "kullanmis": "kullanmış",
    "kullaniminin": "kullanımının",
    "kullaniminda": "kullanımında",
    "kullanmaz": "kullanmaz",
    "kullanmadan": "kullanmadan",
    "kullanildigi": "kullanıldığı",
    "kullanilamaz": "kullanılamaz",
    "kullanilamadig": "kullanılamadığ",
    "kullanilabilir": "kullanılabilir",
    "kullanilabilen": "kullanılabilen",
    "olcek": "ölçek",
    "olceklendir": "ölçeklendir",
    "olcekli": "ölçekli",
    "olcum": "ölçüm",
    "olcumler": "ölçümler",
    "olcumleri": "ölçümleri",
    "olcumlerle": "ölçümlerle",
    "olculen": "ölçülen",
    "olculmus": "ölçülmüş",
    "olculmedi": "ölçülmemiş",
    "olculmemistir": "ölçülmemiştir",
    "olculmemekte": "ölçülmemekte",
    "olcer": "ölçer",
    "olcusu": "ölçüsü",
    "olcuyu": "ölçüyü",
    "olcuye": "ölçüye",
    "kapsadig": "kapsadığ",
    "kapsami": "kapsamı",
    "kapsadigi": "kapsadığı",
    "kapladigi": "kapladığı",
    "kapla": "kapla",
    "kapayan": "kapayan",
    "kapsayici": "kapsayıcı",
    "konaklayan": "konaklayan",
    "konumu": "konumu",
    "konumundaki": "konumundaki",
    "konumunda": "konumunda",
    "konumlandirma": "konumlandırma",
    "konumlandirmasi": "konumlandırması",
    "konumlandirici": "konumlandırıcı",
    "konumlandirma": "konumlandırma",
    "konumlandirilan": "konumlandırılan",
    "konumlandirici": "konumlandırıcı",
    "konumlandirilmistir": "konumlandırılmıştır",
    "konumlandirmaya": "konumlandırmaya",
    "konumlandirmak": "konumlandırmak",
    "kapali": "kapalı",
    "kapalidir": "kapalıdır",
    "kapanis": "kapanış",
    "kapali": "kapalı",
    "kapamak": "kapamak",
    "kapatma": "kapatma",
    "kapanmasi": "kapanması",
    "kapal": "kapal",
    "lehim": "lehim",
    "lehimli": "lehimli",
    "lehimleme": "lehimleme",
    "lehimlenmedigi": "lehimlenmediği",
    "lehimlenmesi": "lehimlenmesi",
    "lehimlenmedigi": "lehimlenmediği",
    "lehimlemek": "lehimlemek",
    "leyahit": "leyahit",
    "mevki": "mevki",
    "mecbur": "mecbur",
    "monitoru": "monitörü",
    "monitorun": "monitörün",
    "monitor": "monitör",
    "monitor-": "monitör-",
    "monitorda": "monitörde",
    "monitoryle": "monitörle",
    "olarak": "olarak",
    "olusabilen": "oluşabilen",
    "olduguna": "olduğuna",
    "oldugu": "olduğu",
    "oldugunu": "olduğunu",
    "oldugunu": "olduğunu",
    "olmasi": "olması",
    "olmasini": "olmasını",
    "olmuyor": "olmuyor",
    "olmaz": "olmaz",
    "olabilir": "olabilir",
    "olabildigi": "olabildiği",
    "onerilen": "önerilen",
    "onerisi": "önerisi",
    "onerme": "önerme",
    "oneren": "öneren",
    "oneren": "öneren",
    "onerdiği": "önerdiği",
    "olusturan": "oluşturan",
    "oluşturmak": "oluşturmak",
    "olusturulmus": "oluşturulmuş",
    "olusturmaktadir": "oluşturmaktadır",
    "olusan": "oluşan",
    "olusabilir": "oluşabilir",
    "olusum": "oluşum",
    "olusumu": "oluşumu",
    "olusturulan": "oluşturulan",
    "olusturuldu": "oluşturuldu",
    "olusturuldu": "oluşturuldu",
    "olusan": "oluşan",
    "oluyor": "oluyor",
    "olur": "olur",
    "oluyor": "oluyor",
    "olusturmasi": "oluşturması",
    "onunde": "önünde",
    "onunu": "önünü",
    "onune": "önüne",
    "onunde": "önünde",
    # "once" cikarildi - "boot-once" teknik terim cakismasi
    "onceki": "önceki",
    "oncelikle": "öncelikle",
    "oncelikli": "öncelikli",
    "onceliklerinde": "önceliklerinde",
    "onceden": "önceden",
    "potansiyel": "potansiyel",
    "potansiyeli": "potansiyeli",
    # "once": teknik terim "Boot-once" ile cakistigi icin sozlukten cikarildi.
    # Turkce "once" -> "once" olarak kalir; once gerek yerlerde manuel duzelt.
    "robot": "robot",
    "robota": "robota",
    "robotun": "robotun",
    "robotu": "robotu",
    "robotik": "robotik",
    "robotyle": "robotyle",
    "robotumuzun": "robotumuzun",
    "sebep": "sebep",
    "sebepleri": "sebepleri",
    "sebebi": "sebebi",
    "sebebiyle": "sebebiyle",
    "sebep": "sebep",
    "sevk": "sevk",
    "sekil": "şekil",
    "sekilde": "şekilde",
    "sekli": "şekli",
    "seklinde": "şeklinde",
    "sekiller": "şekiller",
    "sekilleri": "şekilleri",
    "sema": "şema",
    "sok": "şok",
    "sicaklik": "sıcaklık",
    "sicakligi": "sıcaklığı",
    "siklik": "sıklık",
    "sik": "sık",
    "tepsi": "tepsi",
    "tepsiyi": "tepsiyi",
    "tepsisinde": "tepsisinde",
    "tepsinin": "tepsinin",
    "tepsiye": "tepsiye",
    "uzun": "uzun",
    "uzaklik": "uzaklık",
    "yine": "yine",
    "yinelenir": "yinelenir",
    "yapis": "yapış",
    "yapisinda": "yapısında",
    "yapisi": "yapısı",
    "yapisini": "yapısını",
    "yapisinin": "yapısının",
    "yapisi": "yapısı",
    "yeniden": "yeniden",
    "yetkilendir": "yetkilendir",
    "yedek": "yedek",
    "yedekli": "yedekli",
    "yetkisi": "yetkisi",
    "yetki": "yetki",
    "yetkin": "yetkin",
    "yontemi": "yöntemi",
    "yontem": "yöntem",
    "yontemler": "yöntemler",
    "yontemlere": "yöntemlere",
    "yontemine": "yöntemine",
    "yontemiyle": "yöntemiyle",
    "yapilmasi": "yapılması",
    "yapilmistir": "yapılmıştır",
    "yapilmamistir": "yapılmamıştır",
    "yapildi": "yapıldı",
    "yapilmis": "yapılmış",
    "yapilmamis": "yapılmamış",
    "yaklasma": "yaklaşma",
    "yaklasmak": "yaklaşmak",
    "yaklasacak": "yaklaşacak",
    "yatay": "yatay",
    "yon": "yön",
    "yonu": "yönü",
    "yondeki": "yöndeki",
    "yonelimi": "yönelimi",
    "yonelmesi": "yönelmesi",
    "yonelen": "yönelen",
    "yatkin": "yatkın",
    "yatma": "yatma",
    "yatmak": "yatmak",
    "yatabilir": "yatabilir",
    "ylestiyor": "yleştiyor",
    "yapis": "yapış",
    "yansim": "yansım",
    "yansimasi": "yansıması",
    "yansimakta": "yansımakta",
    "yansir": "yansır",
    "yansiyor": "yansıyor",
    "yansiyan": "yansıyan",
    "yetersiz": "yetersiz",
    "yetersizlik": "yetersizlik",
    "yetersizligi": "yetersizliği",
    "yetkin": "yetkin",
    "yumusakligi": "yumuşaklığı",
    "yumusatma": "yumuşatma",
    "yumusak": "yumuşak",
    "yumusak": "yumuşak",
}

_TR_MAP.update(_TR_MAP_EXTRA)

# Son tur eklemeler - cikti taramasi sonrasi
_TR_MAP_FINAL: dict[str, str] = {
    "yalnizca": "yalnızca",
    "algilama": "algılama",
    "algilamak": "algılamak",
    "algilamasi": "algılaması",
    "algilamayi": "algılamayı",
    "algilamayan": "algılamayan",
    "algilanan": "algılanan",
    "algilar": "algılar",
    "algilanir": "algılanır",
    "algilamaz": "algılamaz",
    "algilamaktadir": "algılamaktadır",
    "algilanmis": "algılanmış",
    "algilanan": "algılanan",
    "algilayicisi": "algılayıcısı",
    "algilayan": "algılayan",
    "algilayici": "algılayıcı",
    "algilanmamis": "algılanmamış",
    "algilayicilar": "algılayıcılar",
    "yazilim": "yazılım",
    "yazilimi": "yazılımı",
    "yazilimsal": "yazılımsal",
    "yazilimda": "yazılımda",
    "yazilimin": "yazılımın",
    "yazilimini": "yazılımını",
    "yaziliminin": "yazılımının",
    "yazilimina": "yazılımına",
    "yazili": "yazılı",
    "tarafinda": "tarafında",
    "tarafindan": "tarafından",
    "taraf": "taraf",
    "taraftan": "taraftan",
    "tarafindan": "tarafından",
    "tarafi": "tarafı",
    "tarafini": "tarafını",
    "tarafinin": "tarafının",
    "artimsal": "artımsal",
    "artimsala": "artımsala",
    "artim": "artım",
    "artimsali": "artımsalı",
    "artimsallar": "artımsallar",
    "goreli": "göreli",
    "gorelilik": "görelilik",
    "zamanli": "zamanlı",
    "zaman": "zaman",
    "zamanin": "zamanın",
    "zamanlar": "zamanlar",
    "zamanlardan": "zamanlardan",
    "zamanin": "zamanın",
    "zamanlama": "zamanlama",
    "zamanlama": "zamanlama",
    "zamanli": "zamanlı",
    "acisindan": "açısından",
    "aci": "açı",
    "acisi": "açısı",
    "acisindan": "açısından",
    "acisini": "açısını",
    "acilari": "açıları",
    "acilara": "açılara",
    "acilarini": "açılarını",
    "acilarinin": "açılarının",
    "acininda": "açınında",
    "acida": "açıda",
    "acidan": "açıdan",
    "aciya": "açıya",
    "aciyi": "açıyı",
    "acik": "açık",
    "acikca": "açıkça",
    "acikladigi": "açıkladığı",
    "aciklanmistir": "açıklanmıştır",
    "aciklamasi": "açıklaması",
    "aciklama": "açıklama",
    "aciklayan": "açıklayan",
    "acir": "açır",
    "acilar": "açılar",
    "arasinda": "arasında",
    "arasindaki": "arasındaki",
    "arasindan": "arasından",
    "arasinin": "arasının",
    "arasinda": "arasında",
    "alinmasi": "alınması",
    "alinmistir": "alınmıştır",
    "alinmis": "alınmış",
    "alinmis": "alınmış",
    "alindi": "alındı",
    "alinacak": "alınacak",
    "alinarak": "alınarak",
    "alindigi": "alındığı",
    "oranini": "oranını",
    "oraninin": "oranının",
    "oranindan": "oranından",
    "oranina": "oranına",
    "oraninda": "oranında",
    "ardisik": "ardışık",
    "ardisikli": "ardışıklı",
    "ardisik": "ardışık",
    "kararliligi": "kararlılığı",
    "kararlilik": "kararlılık",
    "kararli": "kararlı",
    "kararsiz": "kararsız",
    "kararsizlik": "kararsızlık",
    "uyumlu": "uyumlu",
    "uyumsuz": "uyumsuz",
    "uyumluluk": "uyumluluk",
    "uyumsuzluk": "uyumsuzluk",
    "uyari": "uyarı",
    "uyarisi": "uyarısı",
    "uyari": "uyarı",
    "uyaracak": "uyaracak",
    "uygulanabilirli": "uygulanabilirli",
    "uygulanabilirligi": "uygulanabilirliği",
    "uygulanmistir": "uygulanmıştır",
    "vurgulamaktadir": "vurgulamaktadır",
    "vurgulanmasi": "vurgulanması",
    "vurgulanan": "vurgulanan",
    "yapan": "yapan",
    "yapilan": "yapılan",
    "yapilmistir": "yapılmıştır",
    "yapilmamistir": "yapılmamıştır",
    "yapilabilir": "yapılabilir",
    "yapilabilmesi": "yapılabilmesi",
    "yapilabilmesini": "yapılabilmesini",
    "yapilamayan": "yapılamayan",
    "yapilamaz": "yapılamaz",
    "yapilmasi": "yapılması",
    "yapilmamis": "yapılmamış",
    "yapilamamistir": "yapılamamıştır",
    "yapilmasi": "yapılması",
    "yapildigi": "yapıldığı",
    "yapilmamaktadir": "yapılmamaktadır",
    "yapis": "yapış",
    "yapisi": "yapısı",
    "yapisini": "yapısını",
    "yapisinda": "yapısında",
    "yapisinin": "yapısının",
    "yapidaki": "yapıdaki",
    "yapilarda": "yapılarda",
    "kacirir": "kaçırır",
    "kacirma": "kaçırma",
    "kacirir": "kaçırır",
    "kacirmasi": "kaçırması",
    "kacar": "kaçar",
    "kacirilan": "kaçırılan",
    "kayit": "kayıt",
    "kayitli": "kayıtlı",
    "kayitlari": "kayıtları",
    "kaydi": "kaydı",
    "kayitlari": "kayıtları",
    "kaydetti": "kaydetti",
    "kaydedildi": "kaydedildi",
    "kaydedilmis": "kaydedilmiş",
    "kaydedilen": "kaydedilen",
    "ozetlenen": "özetlenen",
    "kademesini": "kademesini",
    "kademeli": "kademeli",
    "kademe": "kademe",
    "kademeleri": "kademeleri",
    "klasor": "klasör",
    "klasorler": "klasörler",
    "klasoru": "klasörü",
    "isigi": "ışığı",
    "isik": "ışık",
    "isigin": "ışığın",
    "isigi": "ışığı",
    "isikta": "ışıkta",
    "yakindaki": "yakındaki",
    "yakini": "yakını",
    "yakininda": "yakınında",
    "yakla": "yakla",
    "ozetin": "özetin",
    "kullaniyor": "kullanıyor",
    "kullaniyordu": "kullanıyordu",
    "bagimsiz": "bağımsız",
    "bagimsizlik": "bağımsızlık",
    "bagimsizligi": "bağımsızlığı",
    "bagimli": "bağımlı",
    "bagimlilik": "bağımlılık",
    "bagimliligi": "bağımlılığı",
    "yapis": "yapış",
    "sirali": "sıralı",
    "sira": "sıra",
    "sirayla": "sırayla",
    "sirasi": "sırası",
    "sirasinda": "sırasında",
    "siralanmasi": "sıralanması",
    "siralanmis": "sıralanmış",
    "tasi": "taşı",
    "tasiyor": "taşıyor",
    "tasinma": "taşınma",
    "tasinacak": "taşınacak",
    "tasiyici": "taşıyıcı",
    "tasiyicinin": "taşıyıcının",
    "tasiyiciya": "taşıyıcıya",
    "tasiyicidan": "taşıyıcıdan",
    "tasiyicilar": "taşıyıcılar",
    "tasidigi": "taşıdığı",
    "yapis": "yapış",
    "yapisi": "yapısı",
    "yapi": "yapı",
    "yapinin": "yapının",
    "yapisinin": "yapısının",
    "yapisi": "yapısı",
    "yapilanma": "yapılanma",
    "yapilanmaktadir": "yapılanmaktadır",
    "yapilanma": "yapılanma",
    "yapi": "yapı",
    "yapilarda": "yapılarda",
    "yapilarini": "yapılarını",
    "soyle": "söyle",
    "soyledigi": "söylediği",
    "soylemis": "söylemiş",
    "soylenen": "söylenen",
    "soyledigi": "söylediği",
    "soyler": "söyler",
    "soylemek": "söylemek",
    "soylemis": "söylemiş",
    "alanlar": "alanlar",
    "alanin": "alanın",
    "alani": "alanı",
    "alanlari": "alanları",
    "alanlarinda": "alanlarında",
    "alanlarinin": "alanlarının",
    "gerek": "gerek",
    "gerekt": "gerekt",
    "gerekir": "gerekir",
    "gerektir": "gerektir",
    "gerekiyor": "gerekiyor",
    "gerektirir": "gerektirir",
    "gerektigi": "gerektiği",
    "gerektigini": "gerektiğini",
    "gereksinim": "gereksinim",
    "gereksinimleri": "gereksinimleri",
    "gereksinimlerini": "gereksinimlerini",
    "gereksinimlerinin": "gereksinimlerinin",
    "ozdes": "özdeş",
    "ozellik": "özellik",
    "ozellikle": "özellikle",
    "ozellikleri": "özellikleri",
    "ozelligi": "özelliği",
    "ozelliklerinde": "özelliklerinde",
    "ozelliklerine": "özelliklerine",
    "varsayim": "varsayım",
    "varsayilmistir": "varsayılmıştır",
    "varsayilan": "varsayılan",
    "varsayilir": "varsayılır",
    "varsayim": "varsayım",
    "saliminin": "salınımının",
    "salinim": "salınım",
    "salinimi": "salınımı",
    "salinimi": "salınımı",
    "yansim": "yansım",
    "yansimas": "yansımas",
    "yansir": "yansır",
    "yansimakta": "yansımakta",
    "yansidigi": "yansıdığı",
    "yansir": "yansır",
    "yansiyor": "yansıyor",
    "yansimasi": "yansıması",
    "yansiyan": "yansıyan",
    "yansimis": "yansımış",
    "yansir": "yansır",
}

_TR_MAP.update(_TR_MAP_FINAL)

# Ek kapanis kelimeleri
_TR_MAP_CLOSING: dict[str, str] = {
    "aktarir": "aktarır",
    "aktarici": "aktarıcı",
    "aktarim": "aktarım",
    "aktarilan": "aktarılan",
    "aktarilmis": "aktarılmış",
    "aktarilmistir": "aktarılmıştır",
    "aktarir": "aktarır",
    "aktaran": "aktaran",
    "komutlarina": "komutlarına",
    "komutlarini": "komutlarını",
    "komutlariyla": "komutlarıyla",
    "komutlarindan": "komutlarından",
    "komutlarin": "komutların",
    "komutlardir": "komutlardır",
    "komutlardir": "komutlardır",
    "komutun": "komutun",
    "komutla": "komutla",
    "komuttan": "komuttan",
    "komutsuz": "komutsuz",
    "komutu": "komutu",
    "komutu": "komutu",
    "komut": "komut",
    "yapilis": "yapılış",
    "yapilis": "yapılış",
    "yapildi": "yapıldı",
    "yapilamayan": "yapılamayan",
    "yapildigi": "yapıldığı",
    "donus": "dönüş",
    "donusum": "dönüşüm",
    "donusumu": "dönüşümü",
    "donusturulmesi": "dönüştürülmesi",
    "donusturulmus": "dönüştürülmüş",
    "donusturulen": "dönüştürülen",
    "donusturuldu": "dönüştürüldü",
    "donusturmek": "dönüştürmek",
    "donusturulur": "dönüştürülür",
    "donen": "dönen",
    "ozellikleri": "özellikleri",
    "ozelligin": "özelliğin",
    "ozelliklerinden": "özelliklerinden",
    "ozellikle": "özellikle",
    "siklikla": "sıklıkla",
    "siklik": "sıklık",
    "saglayan": "sağlayan",
    "saglar": "sağlar",
    "saglam": "sağlam",
    "saglanmis": "sağlanmış",
    "saglamak": "sağlamak",
    "saglamis": "sağlamış",
    "saglamistir": "sağlamıştır",
    "saglayacak": "sağlayacak",
    "saglayamamak": "sağlayamamak",
    "saglayamamaktadir": "sağlayamamaktadır",
    "saglayamayan": "sağlayamayan",
    "sayilarda": "sayılarda",
    "sayisi": "sayısı",
    "sayisal": "sayısal",
    "agirliklari": "ağırlıkları",
    "agirligi": "ağırlığı",
    "boylesi": "böylesi",
    "boylece": "böylece",
    "boyle": "böyle",
    "boylelikle": "böylelikle",
    "iyileştirme": "iyileştirme",
    "iyilestirme": "iyileştirme",
    "iyilestirmeler": "iyileştirmeler",
    "iyilestirme": "iyileştirme",
    "iyilestirilmis": "iyileştirilmiş",
    "iyilestirici": "iyileştirici",
    "iyilestiren": "iyileştiren",
    "iyilesir": "iyileşir",
    "iyilesme": "iyileşme",
    "yapil": "yapıl",
    "yapilan": "yapılan",
    "yapilmis": "yapılmış",
    "yapilmistir": "yapılmıştır",
    "yapilmamis": "yapılmamış",
    "yapilmamistir": "yapılmamıştır",
    "yapildi": "yapıldı",
    "yansim": "yansım",
    "yansir": "yansır",
    "olur": "olur",
    "olusan": "oluşan",
    "olusumu": "oluşumu",
    "olusum": "oluşum",
    "olustur": "oluştur",
    "oluyor": "oluyor",
    "olmus": "olmuş",
    "olmustur": "olmuştur",
    "ozelliklerin": "özelliklerin",
    "yumusatma": "yumuşatma",
    "yumusak": "yumuşak",
    "yumusakligi": "yumuşaklığı",
    "yumusatma": "yumuşatma",
    "kapsayan": "kapsayan",
    "kapsayici": "kapsayıcı",
    "kapsadig": "kapsadığ",
    "kapsayan": "kapsayan",
    "tasarlandig": "tasarlandığ",
    "tasarimi": "tasarımı",
    "tasarima": "tasarıma",
    "tasarimina": "tasarımına",
    "tasarimi": "tasarımı",
    "tasarimin": "tasarımın",
    "tasarlama": "tasarlama",
    "tasarlamak": "tasarlamak",
    "tasarlanan": "tasarlanan",
    "tasarlanmis": "tasarlanmış",
    "tasarlanmistir": "tasarlanmıştır",
    "tasarlanir": "tasarlanır",
    "tasarlayan": "tasarlayan",
    "tasarlayarak": "tasarlayarak",
    "uretici": "üretici",
    "uretimi": "üretimi",
    "yarismaktadir": "yarışmaktadır",
    "yapilanma": "yapılanma",
    "yapilanmaktadir": "yapılanmaktadır",
    "duzlem": "düzlem",
    "duzlemi": "düzlemi",
    "duzlemde": "düzlemde",
    "duzleminde": "düzleminde",
    "duzgun": "düzgün",
    "duzeyi": "düzeyi",
    "duzeyde": "düzeyde",
    "duzeylerinde": "düzeylerinde",
    "duzeyinden": "düzeyinden",
    "duzeyinde": "düzeyinde",
    "duzeysel": "düzeysel",
    "duzeyleri": "düzeyleri",
    "duzeltilebilir": "düzeltilebilir",
    "duzeltir": "düzeltir",
    "duzeltilmis": "düzeltilmiş",
    "duzeltilmistir": "düzeltilmiştir",
    "duzelten": "düzelten",
    "duzeltilmis": "düzeltilmiş",
    "duzeltir": "düzeltir",
    "duzeltici": "düzeltici",
    "duzgun": "düzgün",
    "duzgunce": "düzgünce",
    "duzgunluk": "düzgünluk",
    "duzgunlugu": "düzgünlüğü",
    "duzlu": "düzlü",
    "duzeltici": "düzeltici",
    "duzeyli": "düzeyli",
    "duzlemi": "düzlemi",
    "duzlemler": "düzlemler",
    "olarak": "olarak",
    "vurgu": "vurgu",
    "vurgular": "vurgular",
    "vurguladigi": "vurguladığı",
    "olmus": "olmuş",
    "olmustur": "olmuştur",
    "ozetin": "özetin",
    "ozet": "özet",
    "ozetler": "özetler",
    "icimde": "içimde",
    "icine": "içine",
    "ozetleyen": "özetleyen",
    "icermez": "içermez",
    "icermek": "içermek",
    "iclu": "içlu",
    "icine": "içine",
}

_TR_MAP.update(_TR_MAP_CLOSING)

# Cok son kalan kelimeler
_TR_MAP_LAST: dict[str, str] = {
    "masaustu": "masaüstü",
    "masaustunde": "masaüstünde",
    "masaustune": "masaüstüne",
    "masaustunden": "masaüstünden",
    "olcumu": "ölçümü",
    "yapilmamakta": "yapılmamakta",
    "yapilmamis": "yapılmamış",
    "yapilmamistir": "yapılmamıştır",
    "kullanmamis": "kullanmamış",
    "kullanmamistir": "kullanmamıştır",
    "saglayamamaktadir": "sağlayamamaktadır",
    "olculmemekte": "ölçülmemekte",
    "olcumler": "ölçümler",
    "olcumleri": "ölçümleri",
    "olcumlerle": "ölçümlerle",
    "olcumun": "ölçümün",
    "olculur": "ölçülür",
    "olcsen": "ölçsen",
    "anlik": "anlık",
    "anlam": "anlam",
    "anlami": "anlamı",
    "anlamin": "anlamın",
    "anlamli": "anlamlı",
    "olcmek": "ölçmek",
    "olcmemis": "ölçmemiş",
    "olcusu": "ölçüsü",
    "olcusu": "ölçüsü",
    "olcular": "ölçüler",
    "olculen": "ölçülen",
    "olculmus": "ölçülmüş",
    "olculmeden": "ölçülmeden",
    "ozel": "özel",
    "boyut": "boyut",
    "boyutu": "boyutu",
    "boyutuna": "boyutuna",
    "boyutunda": "boyutunda",
    "boyutunu": "boyutunu",
    "boyutlu": "boyutlu",
    "yetkili": "yetkili",
    "uzakl": "uzakl",
    "uzaklik": "uzaklık",
    "uzakligi": "uzaklığı",
    "uzakligin": "uzaklığın",
    "uzakliktaki": "uzaklıktaki",
    "uzaklikta": "uzaklıkta",
    "uzaklikta": "uzaklıkta",
    "agirligi": "ağırlığı",
    "alindi": "alındı",
    "alinmis": "alınmış",
    "alinacak": "alınacak",
    "alinmasi": "alınması",
    "alinarak": "alınarak",
    "alir": "alır",
    "almak": "almak",
    "alarak": "alarak",
    "yaklasm": "yaklaşm",
    "yaklasik": "yaklaşık",
    "yakl": "yakl",
    "yapmak": "yapmak",
    "yaptiklarini": "yaptıklarını",
    "yaptig": "yaptığ",
    "yaptigi": "yaptığı",
    "yapilan": "yapılan",
    "yapilis": "yapılış",
    "yapis": "yapış",
    "yapisinda": "yapısında",
    "yapisinin": "yapısının",
    "yapisi": "yapısı",
    "yapisini": "yapısını",
    "agrildig": "ağrıldığ",
}

_TR_MAP.update(_TR_MAP_LAST)

# TOC sonrasi tarama - baslik kelimeleri
_TR_MAP_HEADINGS: dict[str, str] = {
    "arastirma": "araştırma",
    "arastirmanin": "araştırmanın",
    "arastirmaya": "araştırmaya",
    "arastirmasi": "araştırması",
    "arastirmaci": "araştırmacı",
    "amaci": "amacı",
    "onemi": "önemi",
    "sorulari": "soruları",
    "bilgisayarli": "bilgisayarlı",
    "ergonomisi": "ergonomisi",
    "ekrani": "ekranı",
    "literaturdeki": "literatürdeki",
    "literatur": "literatür",
    "boslugu": "boşluğu",
    "tekrarlanabilirligi": "tekrarlanabilirliği",
    "tekrarlanabilir": "tekrarlanabilir",
    "tekrarli": "tekrarlı",
    "guvenilirligi": "güvenilirliği",
    "guvenilirlik": "güvenilirlik",
    "guvenli": "güvenli",
    "guvenlik": "güvenlik",
    "guvenligi": "güvenliği",
    "sinirliliklar": "sınırlılıklar",
    "sinirliliklari": "sınırlılıkları",
    "sinirlilik": "sınırlılık",
    "sinirligi": "sınırlığı",
    "elde": "elde",
    "yapilabilecek": "yapılabilecek",
    "gelecekte": "gelecekte",
    "gelecek": "gelecek",
    "calismalar": "çalışmalar",
    "calismalari": "çalışmaları",
    "calismalarinda": "çalışmalarında",
    "calismalardan": "çalışmalardan",
    "calismayi": "çalışmayı",
    "kosullari": "koşulları",
    "kosul": "koşul",
    "kosullarinda": "koşullarında",
    "kontrolu": "kontrolü",
    "kontroluyle": "kontrolüyle",
    "kontrolun": "kontrolün",
    "kontrolune": "kontrolüne",
    "kontrolunden": "kontrolünden",
    "performansi": "performansı",
    "performansin": "performansın",
    "performans": "performans",
    "ucr": "ücr",
    "ucretsiz": "ücretsiz",
    "encoder": "encoder",
    "gomulu": "gömülü",
    "gomulu": "gömülü",
    "yazi": "yazı",
    "yazili": "yazılı",
    "yazilim": "yazılım",
    "yazilimsal": "yazılımsal",
    "yiginini": "yığınını",
    "yigini": "yığını",
    "yigin": "yığın",
    "gercek": "gerçek",
    "gercekt": "gerçekt",
    "gerceklestiril": "gerçekleştiril",
    "gerceklestiren": "gerçekleştiren",
    "gerceklestirmek": "gerçekleştirmek",
    "gerceklestirmis": "gerçekleştirmiş",
    "gerceklestirilmis": "gerçekleştirilmiş",
    "gerceklestirilmistir": "gerçekleştirilmiştir",
    "gerceklesir": "gerçekleşir",
    "gerceklesmis": "gerçekleşmiş",
    "gerceklesmistir": "gerçekleşmiştir",
    "zamanli": "zamanlı",
    "alt": "alt",
    "alti": "altı",
    "altin": "altın",
    "altinda": "altında",
    "altta": "altta",
    "olmayan": "olmayan",
    "olmadig": "olmadığ",
    "olmaktadir": "olmaktadır",
    "olmasi": "olması",
    "olmasinda": "olmasında",
    "olmus": "olmuş",
    "olmustur": "olmuştur",
    "olmasi": "olması",
    "olmus": "olmuş",
    "tof": "ToF",  # acronym - keep upper
    "olcumu": "ölçümü",
    "olcum": "ölçüm",
    "olcumler": "ölçümler",
    "olcumleri": "ölçümleri",
    "uzakl": "uzakl",
    "uzaklik": "uzaklık",
    "uzakligi": "uzaklığı",
    "uzakligin": "uzaklığın",
    "uzakliktan": "uzaklıktan",
    "uzaklikta": "uzaklıkta",
    "tasiyici": "taşıyıcı",
    "tasiyan": "taşıyan",
    "tasiyici": "taşıyıcı",
    "tasiyicinin": "taşıyıcının",
    "tasiyiciya": "taşıyıcıya",
    "tasiyicidan": "taşıyıcıdan",
    "tasinma": "taşınma",
    "tasinma": "taşınma",
    "tasinacak": "taşınacak",
    "tasidigi": "taşıdığı",
    "tasinacak": "taşınacak",
    "ozetlemek": "özetlemek",
    "ozetlenebilir": "özetlenebilir",
    "ozetlemis": "özetlemiş",
    "ozetlemis": "özetlemiş",
    "ozelliklerinin": "özelliklerinin",
    "ozellikleri": "özellikleri",
    "ozel": "özel",
    "ozelligi": "özelliği",
    "tasarim": "tasarım",
    "tasarima": "tasarıma",
    "tasarimina": "tasarımına",
    "tasarimi": "tasarımı",
    "tasarimin": "tasarımın",
    "tasarlanmistir": "tasarlanmıştır",
    "tasarlanan": "tasarlanan",
    "tasarlanir": "tasarlanır",
    "tasarlamak": "tasarlamak",
    "tasarlayan": "tasarlayan",
    "tasarlayarak": "tasarlayarak",
    "uygulanmistir": "uygulanmıştır",
    "uygulanir": "uygulanır",
    "uygulanan": "uygulanan",
    "uygulanma": "uygulanma",
    "uygulanmis": "uygulanmış",
    "uygulanmamistir": "uygulanmamıştır",
    "uygulanis": "uygulanış",
    "uygulanabilir": "uygulanabilir",
    "uygulanabilirligi": "uygulanabilirliği",
}

_TR_MAP.update(_TR_MAP_HEADINGS)

# Olcum tablosu hucresi sadelestirme
_TR_MAP["olculmedi"] = "ölçülmedi"
_TR_MAP.pop("is", None)  # Ingilizce abstract'taki "is" kelimesini bozmasin.
_TR_MAP.update({
    "final": "final",
    "FINAL": "FİNAL",
    "sekiller": "şekiller",
    "listesi": "listesi",
    "goruntu": "görüntü",
    "goruntude": "görüntüde",
    "goruntudeki": "görüntüdeki",
    "goruntuler": "görüntüler",
    "goruntuleri": "görüntüleri",
    "goruntunun": "görüntünün",
    "goruntusunu": "görüntüsünü",
    "goruntusu": "görüntüsü",
    "gosterge": "gösterge",
    "gostergesi": "göstergesi",
    "gosterim": "gösterim",
    "gosterimi": "gösterimi",
    "gosterir": "gösterir",
    "gosterilir": "gösterilir",
    "gosterilmistir": "gösterilmiştir",
    "gosterilen": "gösterilen",
    "gosterilenler": "gösterilenler",
    "gorulmektedir": "görülmektedir",
    "gorulmus": "görülmüş",
    "gorulur": "görülür",
    "aralik": "aralık",
    "aralikla": "aralıkla",
    "araliklarla": "aralıklarla",
    "araligi": "aralığı",
    "araliginda": "aralığında",
    "baglanti": "bağlantı",
    "baglantisi": "bağlantısı",
    "baglanan": "bağlanan",
    "baglanma": "bağlanma",
    "baglanir": "bağlanır",
    "bagli": "bağlı",
    "baglilik": "bağlılık",
    "bagliligi": "bağlılığı",
    "bagliligin": "bağlılığın",
    "bagimsiz": "bağımsız",
    "bagimsizlik": "bağımsızlık",
    "duzen": "düzen",
    "duzenegi": "düzeneği",
    "duzenegiyle": "düzeneğiyle",
    "duzenlenmesi": "düzenlenmesi",
    "duzenlenmistir": "düzenlenmiştir",
    "duzenli": "düzenli",
    "hiz": "hız",
    "hizi": "hızı",
    "hizli": "hızlı",
    "hizlanma": "hızlanma",
    "hizalamasi": "hizalaması",
    "hizalar": "hizalar",
    "dogrulandi": "doğrulandı",
    "dogrulanmistir": "doğrulanmıştır",
    "dogrulanmamistir": "doğrulanmamıştır",
    "dogrulama": "doğrulama",
    "dogrulamasi": "doğrulaması",
    "guncel": "güncel",
    "guncellenir": "güncellenir",
    "guncellenmistir": "güncellenmiştir",
    "guncellige": "güncelliğini",
    "erisilebilir": "erişilebilir",
    "erisilmistir": "erişilmiştir",
    "erisilebilirlik": "erişilebilirlik",
    "karsin": "karşın",
    "karsilanabilir": "karşılanabilir",
    "karsilastirilmis": "karşılaştırılmış",
    "karsilastirilir": "karşılaştırılır",
    "karsilastirilmasi": "karşılaştırılması",
    "tarafima": "tarafıma",
    "hazirlik": "hazırlık",
    "dokuman": "doküman",
    "dokumanlar": "dokümanlar",
    "dongu": "döngü",
    "dongusu": "döngüsü",
    "dongusunun": "döngüsünün",
    "yuz": "yüz",
    "yuzu": "yüzü",
    "yuzun": "yüzün",
    "yuzde": "yüzde",
    "gonderildigi": "gönderildiği",
    "gonderilir": "gönderilir",
    "gonderilmesi": "gönderilmesi",
    "gonderilmistir": "gönderilmiştir",
    "gonderir": "gönderir",
    "gonderilen": "gönderilen",
    "gonderim": "gönderim",
    "gonderimi": "gönderimi",
    "gonderiminde": "gönderiminde",
    "olcum": "ölçüm",
    "olcumu": "ölçümü",
    "olcumler": "ölçümler",
    "olcumleri": "ölçümleri",
    "olculen": "ölçülen",
    "olcer": "ölçer",
    "olcmemistir": "ölçmemiştir",
    "olcumlu": "ölçümlü",
    # "on": "ön" CIKARILDI — Ingilizce "Auto-Park-On-Close" gibi teknik terimleri bozardi.
    # Turkce "ön" zaten "önce", "önemli", "önerme" gibi uzun kelimelerde gecer.
    "dokumanlari": "dokümanları",
    "kullanici": "kullanıcı",
    "kullanicida": "kullanıcıda",
    "kullanicilarda": "kullanıcılarda",
    "kullanicilar": "kullanıcılar",
    "kullanicilarin": "kullanıcıların",
    "kullanicinin": "kullanıcının",
    "kullaniciyi": "kullanıcıyı",
    "kullanicinin": "kullanıcının",
    "kullanicinin": "kullanıcının",
    "kullaniciya": "kullanıcıya",
    "kullanicinin": "kullanıcının",
    "kullanima": "kullanıma",
    "kullanim": "kullanım",
    "kullanimi": "kullanımı",
    "kullanimda": "kullanımda",
    "kullanimini": "kullanımını",
    "kullanilmistir": "kullanılmıştır",
    "kullanilmamistir": "kullanılmamıştır",
    "kullanilmaz": "kullanılmaz",
    "kullanilarak": "kullanılarak",
    "kullanilir": "kullanılır",
    "kullanilabilir": "kullanılabilir",
    "kullanilabilirligi": "kullanılabilirliği",
    "gozlenen": "gözlenen",
    "gozlemlendigini": "gözlemlendiğini",
    "gozlemlenmistir": "gözlemlenmiştir",
    "gozlemlenebilir": "gözlemlenebilir",
    "goz": "göz",
    "sorunlarini": "sorunlarını",
    "sorunlar": "sorunlar",
    "sunmaktadir": "sunmaktadır",
    "edilmis": "edilmiş",
    "edilmistir": "edilmiştir",
    "edilmektedir": "edilmektedir",
    "edilmemistir": "edilmemiştir",
    "ayni": "aynı",
    "kamerasi": "kamerası",
    "yayini": "yayını",
    "araciligiyla": "aracılığıyla",
    "kaynagi": "kaynağı",
    "tasinan": "taşınan",
    "algilanan": "algılanan",
    "algilama": "algılama",
    "algilayici": "algılayıcı",
    "algilayicilar": "algılayıcılar",
    "algilayicilarla": "algılayıcılarla",
    "amacli": "amaçlı",
    "amaci": "amacı",
    "yillarda": "yıllarda",
    "sayisi": "sayısı",
    "artmistir": "artmıştır",
    "kullanim": "kullanım",
    "seklinin": "şeklinin",
    "sekilde": "şekilde",
    "seklinde": "şeklinde",
    "seklindedir": "şeklindedir",
    "yayginlasmasiyla": "yaygınlaşmasıyla",
    "yanlis": "yanlış",
    "siklikla": "sıklıkla",
    "degistirmesi": "değiştirmesi",
    "degisime": "değişime",
    "degisimi": "değişimi",
    "degisimine": "değişimine",
    "degisiklik": "değişiklik",
    "degisikligine": "değişikliğine",
    "degisken": "değişken",
    "degiskenidir": "değişkenidir",
    "duzgun": "düzgün",
    "pozlarda": "pozlarda",
    "cikan": "çıkan",
    "rahatsizliklari": "rahatsızlıkları",
    "onemli": "önemli",
    "onemlidir": "önemlidir",
    "onem": "önem",
    "gorme": "görme",
    "gormesi": "görmesi",
    "gorunuyorsa": "görünüyorsa",
    "gorunmuyorsa": "görünmüyorsa",
    "gorunurse": "görünürse",
    "monitor": "monitör",
    "monitorun": "monitörün",
    "monitoru": "monitörü",
    "kollari": "kolları",
    "gerektirir": "gerektirir",
    "cogu": "çoğu",
    "cozunurluklu": "çözünürlüklü",
    "cozunurluk": "çözünürlük",
    "temassiz": "temassız",
    "uretilen": "üretilen",
    "urettigi": "ürettiği",
    "uretir": "üretir",
    "urun": "ürün",
    "urunu": "ürünü",
    "arayuzu": "arayüzü",
    "arayuz": "arayüz",
    "cok": "çok",
    "dusuk": "düşük",
    "dusus": "düşüş",
    "dusunulmustur": "düşünülmüştür",
    "gecikme": "gecikme",
    "gecikmesi": "gecikmesi",
    "gecikmeyle": "gecikmeyle",
    "gecikmesini": "gecikmesini",
    "gecikmenin": "gecikmenin",
    "gecmemistir": "geçmemiştir",
    "gecmistir": "geçmiştir",
    "gecerli": "geçerli",
    "gecerlidir": "geçerlidir",
    "gecis": "geçiş",
    "gecisleri": "geçişleri",
    "gecislerinin": "geçişlerinin",
    "suresi": "süresi",
    "sure": "süre",
    "surekli": "sürekli",
    "surer": "sürer",
    "surme": "sürme",
    "surucu": "sürücü",
    "surucusu": "sürücüsü",
    "surum": "sürüm",
    "sinirli": "sınırlı",
    "sinirliligi": "sınırlılığı",
    "sinir": "sınır",
    "sinirlari": "sınırları",
    "sinirlandirilmistir": "sınırlandırılmıştır",
    "sinirlandirilmis": "sınırlandırılmış",
    "siniflandirilmamistir": "sınıflandırılmamıştır",
    "kosul": "koşul",
    "kosula": "koşula",
    "kosullari": "koşulları",
    "kosullaridir": "koşullarıdır",
    "sonuc": "sonuç",
    "sonucu": "sonucu",
    "sonuclar": "sonuçlar",
    "sonuclari": "sonuçları",
    "baslica": "başlıca",
    "baslar": "başlar",
    "baslangic": "başlangıç",
    "baslangici": "başlangıcı",
    "baslat": "başlat",
    "baslatma": "başlatma",
    "baslatilir": "başlatılır",
    "baslatildiginda": "başlatıldığında",
    "basinda": "başında",
    "bas": "baş",
    "bas-boyun": "baş-boyun",
    "baslangicta": "başlangıçta",
    "yon": "yön",
    "yoneliktir": "yöneliktir",
    "yonelik": "yönelik",
    "yonlendirmeleri": "yönlendirmeleri",
    "yonelmistir": "yönelmiştir",
    "yonelir": "yönelir",
    "yonetmek": "yönetmek",
    "yonetimi": "yönetimi",
    "guvenli": "güvenli",
    "guvenlik": "güvenlik",
    "guvenilir": "güvenilir",
    "guvenilirligi": "güvenilirliği",
    "guvenliğini": "güvenliğini",
    "katmanli": "katmanlı",
    "katmanlari": "katmanları",
    "katki": "katkı",
    "tesekkur": "teşekkür",
    "hocalarima": "hocalarıma",
    "calismam": "çalışmam",
    "calisan": "çalışan",
    "calisanlar": "çalışanlar",
    "calisanin": "çalışanın",
    "calisabilir": "çalışabilir",
    "calisabildigini": "çalışabildiğini",
    "calisabilirligini": "çalışabilirliğini",
    "calisma": "çalışma",
    "calismada": "çalışmada",
    "calismanin": "çalışmanın",
    "calismasi": "çalışması",
    "calismalar": "çalışmalar",
    "calismalari": "çalışmaları",
    "calistirilmistir": "çalıştırılmıştır",
    "calistirma": "çalıştırma",
    "calistirir": "çalıştırır",
    "calisir": "çalışır",
    "calismistir": "çalışmıştır",
    "BITIRME": "BİTİRME",
    "PROJESI": "PROJESİ",
    "SEKILLER": "ŞEKİLLER",
    "LISTESI": "LİSTESİ",
    "kontrollu": "kontrollü",
    "kontrollu": "kontrollü",
    "dogrudan": "doğrudan",
    "dogrudan": "doğrudan",
    "dogrulanmasi": "doğrulanması",
    "dogrulanmamis": "doğrulanmamış",
    "dogrulanmamistir": "doğrulanmamıştır",
    "dogrulama": "doğrulama",
    "degerlendirilmis": "değerlendirilmiş",
    "degerlendirilmelidir": "değerlendirilmelidir",
    "degerleri": "değerleri",
    "degerler": "değerler",
    "deger": "değer",
    "degerini": "değerini",
    "degerlendirme": "değerlendirme",
    "degerlendirmesi": "değerlendirmesi",
    "egilimi": "eğilimi",
    "egilim": "eğilim",
    "onizlemesi": "önizlemesi",
    "onizleme": "önizleme",
    "cikarilmistir": "çıkarılmıştır",
    "cikarilabilen": "çıkarılabilen",
    "cikarilir": "çıkarılır",
    "cikarir": "çıkarır",
    "okunmus": "okunmuş",
    "engellenmis": "engellenmiş",
    "hizalanmistir": "hizalanmıştır",
    "gosterir": "gösterir",
    "gosteren": "gösteren",
    "gozlenmistir": "gözlenmiştir",
    "donem": "dönem",
    "ayrica": "ayrıca",
    "ayrik": "ayrık",
    "ayrimi": "ayrımı",
    "ayrimi": "ayrımı",
    "ayri": "ayrı",
    "alinan": "alınan",
    "alinmistir": "alınmıştır",
    "alani": "alanı",
    "alaninda": "alanında",
    "akisi": "akışı",
    "akim": "akım",
    "akimi": "akımı",
    "acilis": "açılış",
    "acilislarda": "açılışlarda",
    "acik": "açık",
    "acikca": "açıkça",
    "aciklanmistir": "açıklanmıştır",
    "acisindan": "açısından",
    "acisi": "açısı",
    "aci": "açı",
    "satir": "satır",
    "satiri": "satırı",
    "satirlar": "satırlar",
    "satirlari": "satırları",
    "satirlarin": "satırların",
    "bazli": "bazlı",
    "protokolu": "protokolü",
    "protokolunun": "protokolünün",
    "protokol": "protokol",
    "endustriyel": "endüstriyel",
    "bolusum": "bölüşüm",
    "bilgisayarli": "bilgisayarlı",
    "farkini": "farkını",
    "farklari": "farkları",
    "farkliligi": "farklılığı",
    "uzere": "üzere",
    "kurulmustur": "kurulmuştur",
    "kurulmus": "kurulmuş",
    "tuketen": "tüketen",
    "yuk": "yük",
    "donguye": "döngüye",
    "dongusune": "döngüsüne",
    "dongusunu": "döngüsünü",
    "dongusunu": "döngüsünü",
    "dongusunun": "döngüsünün",
    "donguleri": "döngüleri",
    "yuze": "yüze",
    "yuzunu": "yüzünü",
    "yuzyuze": "yüzyüze",
    "yuzey": "yüzey",
    "yuzeyi": "yüzeyi",
    "yuzunden": "yüzünden",
    "yapilmamakta": "yapılmamakta",
    "yapilmamistir": "yapılmamıştır",
    "yapilmasi": "yapılması",
    "yapilir": "yapılır",
    "yapilan": "yapılan",
    "yapildiginda": "yapıldığında",
    "yapilmali": "yapılmalı",
    "bulunmadigindan": "bulunmadığından",
    "bulunmamaktadir": "bulunmamaktadır",
    "dayanir": "dayanır",
    "hatti": "hattı",
    "hizasinda": "hizasında",
    "sag": "sağ",
    "saga": "sağa",
    "sagda": "sağda",
    "saglanmis": "sağlanmış",
    "saglanmistir": "sağlanmıştır",
    "saglar": "sağlar",
    "saglamistir": "sağlamıştır",
    "salamistir": "sağlamıştır",
    "sicrama": "sıçrama",
    "bozmasini": "bozmasını",
    "henuz": "henüz",
    "cikarilan": "çıkarılan",
    "cihaziyla": "cihazıyla",
    "iddiasi": "iddiası",
    "laboratuvar": "laboratuvar",
    "oturumlarinin": "oturumlarının",
    "ozetidir": "özetidir",
    "gerceklestigi": "gerçekleştiği",
    "gercek": "gerçek",
    "gercekte": "gerçekte",
    "gercekten": "gerçekten",
    "tasarlandigi": "tasarlandığı",
    "siralamada": "sıralamada",
    "kaydirmasi": "kaydırması",
    "ozel": "özel",
    "hesabi": "hesabı",
    "hesaplanmadi": "hesaplanmadı",
    "araligini": "aralığını",
    "olcmez": "ölçmez",
    "olcumlerin": "ölçümlerin",
    "olcumlerini": "ölçümlerini",
    "tekrarlanmasi": "tekrarlanması",
    "hatasi": "hatası",
    "kararli": "kararlı",
    "tanimlanmistir": "tanımlanmıştır",
    "tanimlamaktadir": "tanımlamaktadır",
    "rolesi": "rölesi",
    "gecen": "geçen",
    "tumu": "tümü",
    "tum": "tüm",
    "tarafindaki": "tarafındaki",
    "tarafindan": "tarafından",
    "katmaniyla": "katmanıyla",
    "kullanilmasi": "kullanılması",
    "calistirilmamalidir": "çalıştırılmamalıdır",
    "disinda": "dışında",
    "hatti": "hattı",
    "yetkilisi": "yetkilisi",
    "yetenegi": "yeteneği",
    "tanim": "tanım",
    "sifirlanir": "sıfırlanır",
    "olusmaz": "oluşmaz",
    "butonlari": "butonları",
    "kapanmasini": "kapanmasını",
    "ardindan": "ardından",
    "komutlarinin": "komutlarının",
    "gonderilmesini": "gönderilmesini",
    "sunlardir": "şunlardır",
    "bilesen": "bileşen",
    "bileseni": "bileşeni",
    "bilesenleri": "bileşenleri",
    "bilesenidir": "bileşenidir",
    "bilesenlerinden": "bileşenlerinden",
    "birlestirilmesi": "birleştirilmesi",
    "birlestiren": "birleştiren",
    "birlestirilir": "birleştirilir",
    "hizalanmasi": "hizalanması",
    "yurutmus": "yürütmüş",
    "vermoke": "vermek",
    "vermistir": "vermiştir",
    "uctan": "uçtan",
    "uc": "uç",
    "bilincle": "bilinçle",
    "adlandirilmis": "adlandırılmış",
    "farkliligi": "farklılığı",
    "algoritmasi": "algoritması",
    "dikey": "dikey",
    "yatay": "yatay",
    "merkezi": "merkezi",
    "goreli": "göreli",
    "tabanli": "tabanlı",
    "taban": "taban",
    "cok": "çok",
    "kanalli": "kanallı",
    "anahtari": "anahtarı",
    "paylastigi": "paylaştığı",
    "tarama": "tarama",
    "taramasi": "taraması",
    "taramasinda": "taramasında",
    "ele": "ele",
    "alinmamistir": "alınmamıştır",
    "not": "not",
    "nokta": "nokta",
    "sudur": "şudur",
    "kacinarak": "kaçınılarak",
    "nasil": "nasıl",
    "islemci": "işlemci",
    "islemi": "işlemi",
    "isleme": "işleme",
    "isik": "ışık",
    "sikayetlerine": "şikayetlerine",
    "yorgunlugu": "yorgunluğu",
    "yaratir": "yaratır",
    "pozlarda": "pozlarda",
    "poslarda": "pozisyonlarda",
    "yazilim": "yazılım",
    "esigidir": "eşiğidir",
    "satirinin": "satırının",
    "hafifce": "hafifçe",
    "konumlandirmanin": "konumlandırmanın",
    "one": "öne",
    "egilmeye": "eğilmeye",
    "getirebilecegini": "getirebileceğini",
    "vurgulamaktadir": "vurgulamaktadır",
    "dosyalanmis": "tanımlanmış",
    "guncellenmesini": "güncellenmesini",
    "kolaylastirir": "kolaylaştırır",
    "arayuzuyle": "arayüzüyle",
    "arayuzudur": "arayüzüdür",
    "araciligi": "aracılığı",
    "yetenegini": "yeteneğini",
    "gondermesi": "göndermesi",
    "kullanilmadan": "kullanılmadan",
    "yuzden": "yüzden",
    "hatasinin": "hatasının",
    "davranisini": "davranışını",
    "gostermektedir": "göstermektedir",
    "koordinatindadir": "koordinatındadır",
    "genisligi": "genişliğinin",
    "yuksekliginin": "yüksekliğinin",
    "anlamina": "anlamına",
    "duzlemindeki": "düzlemindeki",
    "dagilimini": "dağılımını",
    "noktasinin": "noktasının",
    "hatasini": "hatasını",
    "hata": "hata",
    "satirindan": "satırından",
    "satirlarina": "satırlarına",
    "isaretli": "işaretli",
    "isaretli": "işaretli",
    "durumlari": "durumları",
    "sirasinda": "sırasında",
    "sirasindaki": "sırasındaki",
    "kosulunda": "koşulunda",
    "kok": "kök",
    "siniflariyla": "sınıflarıyla",
    "bilesenlerin": "bileşenlerin",
    "yorgunluguna": "yorgunluğuna",
    "is": "iş",
    "gorevleri": "görevleri",
    "gorevi": "görevi",
    "modulleri": "modülleri",
    "surumleri": "sürümleri",
    "davranisi": "davranışı",
    "belirlenmis": "belirlenmiş",
    "sifir": "sıfır",
    "diyagrami": "diyagramı",
    "adimlari": "adımları",
    "altina": "altına",
    "sonrasinda": "sonrasında",
    "kalir": "kalır",
    "kilar": "kılar",
    "kaynagidir": "kaynağıdır",
    "kaynagi": "kaynağı",
    "canli": "canlı",
    "ustte": "üstte",
    "masaustu": "masaüstü",
    "degisimlerine": "değişimlerine",
    "tasiyicisini": "taşıyıcısını",
    "tasiyicisi": "taşıyıcısı",
    "akisini": "akışını",
    "akisi": "akışı",
    "isleyerek": "işleyerek",
    "anahtarindan": "anahtarından",
    "olusmaktadir": "oluşmaktadır",
    "kullanilmis": "kullanılmış",
    "devre": "devre",
    "disi": "dışı",
    "birakilmistir": "bırakılmıştır",
    "loglarinda": "loglarında",
    "sonuclaridir": "sonuçlarıdır",
    "gelistirilmistir": "geliştirilmiştir",
    "gelistirir": "geliştirir",
    "olusturmadan": "oluşturmadan",
    "baglidir": "bağlıdır",
    "gerceklestirilen": "gerçekleştirilen",
    "tutulmus": "tutulmuş",
    "baslatildi": "başlatıldı",
    "baslatti": "başlattı",
    "yonetilmis": "yönetilmiş",
    "cercevesinde": "çerçevesinde",
    "davranis": "davranış",
    "davranisin": "davranışın",
    "sifirlanmaz": "sıfırlanmaz",
    "sifirlama": "sıfırlama",
    "sifirlar": "sıfırlar",
    "algilanamazsa": "algılanamazsa",
    "asildiginda": "aşıldığında",
    "askiya": "askıya",
})

# Kilavuz uyumu sirasinda fark edilen ek TR karakter hatalari
_TR_MAP.update({
    "hazir": "hazır",
    "hazirlanan": "hazırlanan",
    "hazirlanmis": "hazırlanmış",
    "hazirligi": "hazırlığı",
    "hazirlik": "hazırlık",
    "imza": "imza",                  # lowercase ayni, capital icin asagi
    "Imza": "İmza",                  # ASCII 'I' Turkce 'İ' demek
    "imzali": "imzalı",
    "juri": "jüri",
    "Juri": "Jüri",
    "uye": "üye",
    "Uye": "Üye",
    "uyesi": "üyesi",
    "Uyesi": "Üyesi",
    "uyeleri": "üyeleri",
    "Uyeleri": "Üyeleri",
    # "once" -> "önce" EKLEMEDIK: "Boot-once" teknik terimini bozardi
    "oncesinde": "öncesinde",
    "oncesi": "öncesi",
    "Oncesi": "Öncesi",
    "onceki": "önceki",
    "butun": "bütün",
    "Butun": "Bütün",
    "butunluk": "bütünlük",
    "kapsam": "kapsam",
    "kapsami": "kapsamı",
    "kapsaminda": "kapsamında",
    "kapsamindan": "kapsamından",
    "davranis": "davranış",
    "davranisi": "davranışı",
    "davranisla": "davranışla",
    "gosterildigini": "gösterildiğini",
    "gosterildigi": "gösterildiği",
    "gosteren": "gösteren",
    "gostermistir": "göstermiştir",
    "gostermek": "göstermek",
    "gosterecek": "gösterecek",
    "bosluk": "boşluk",
    "Bosluk": "Boşluk",
    "boslugu": "boşluğu",
    "Boslugu": "Boşluğu",
    "ornek": "örnek",
    "Ornek": "Örnek",
    "ornekleri": "örnekleri",
    "Ornekleri": "Örnekleri",
    "ornegin": "örneğin",
    "ornegine": "örneğine",
    "orneklerle": "örneklerle",
    "ornegi": "örneği",
    "Ornegi": "Örneği",
    "gorev": "görev",
    "Gorev": "Görev",
    "gorevi": "görevi",
    "Gorevi": "Görevi",
    "gorevleri": "görevleri",
    "gorevlerinde": "görevlerinde",
    "unvan": "unvan",
    "Unvan": "Unvan",
    "olcumler": "ölçümler",
    "olcumlerle": "ölçümlerle",
    "olcumle": "ölçümle",
    "olcumun": "ölçümün",
    "olcumlerin": "ölçümlerin",
    "olcum": "ölçüm",
    "Olcum": "Ölçüm",
    "olcumler": "ölçümler",
    "olculmemis": "ölçülmemiş",
    "olculmemistir": "ölçülmemiştir",
    "olcugu": "ölçüğü",
    "olcumlemek": "ölçümlemek",
    "alanlari": "alanları",
    "alanlarda": "alanlarda",
    "alanin": "alanın",
    "alan": "alan",
    "alani": "alanı",
    "alaninda": "alanında",
    "alanlarinda": "alanlarında",
    "tarafi": "tarafı",
    "Tarafi": "Tarafı",
    "tarafindan": "tarafından",
    "tarafindaki": "tarafındaki",
    "tarafinda": "tarafında",
    "icin": "için",
    "icindeki": "içindeki",
    "icindeyse": "içindeyse",
    "icindekiler": "içindekiler",
    "Icindekiler": "İçindekiler",
    "iceren": "içeren",
    "iceriyor": "içeriyor",
    "iceri": "içeri",
    "iceriyle": "içeriyle",
    "iclu": "içlü",
    "ic": "iç",                      # "ic kapak" -> "iç kapak"
    "Ic": "İç",
    "Iç": "İç",                       # zaten dogru ise bozma
    "dis": "dış",
    "Dis": "Dış",
    "disi": "dışı",
    "disinda": "dışında",
    "disindaki": "dışındaki",
    "tahrifat": "tahrifat",          # ayni - kalır
    "kullanmadigimi": "kullanmadığımı",
    "kulla": "kulla",
    "kullanilan": "kullanılan",
    "kullanilanin": "kullanılanın",
    "kullanilanlar": "kullanılanlar",
    "kullanilarak": "kullanılarak",
    "kullanmadigimi": "kullanmadığımı",
    "kullanmadim": "kullanmadım",
    "yapmadigimi": "yapmadığımı",
    "yapmadim": "yapmadım",
    "yapilmadi": "yapılmadı",
    "uretilmistir": "üretilmiştir",
    "uretilmis": "üretilmiş",
    "uretilen": "üretilen",
    "uretilenler": "üretilenler",
    "uretim": "üretim",
    "uretimi": "üretimi",
    "literaturdeki": "literatürdeki",
    "Literaturdeki": "Literatürdeki",
    "literatur": "literatür",
    "Literatur": "Literatür",
    "akilli": "akıllı",
    "Akilli": "Akıllı",
    "akillilik": "akıllılık",
    "ankara": "Ankara",
    "samsun": "Samsun",
    "SAMSUN": "SAMSUN",
    "Sayfa": "Sayfa",
    "sayfa": "sayfa",
    "sayfasi": "sayfası",
    "Sayfasi": "Sayfası",
    "sayfada": "sayfada",
    "sayfadaki": "sayfadaki",
    "sayfasinda": "sayfasında",
    "sayfasini": "sayfasını",
    "sayfaya": "sayfaya",
    "sayfayi": "sayfayı",
    "iste": "işte",
    "Iste": "İşte",
    "isim": "isim",
    "ad": "ad",
    "adi": "adı",
    "Adi": "Adı",
    "adin": "adın",
    "soyadi": "soyadı",
    "Soyadi": "Soyadı",
    "soyadin": "soyadın",
    "buyuk": "büyük",
    "buyuklugu": "büyüklüğü",
    "buyuktur": "büyüktür",
    "kucuk": "küçük",
    "kucuklugu": "küçüklüğü",
    "kucuktur": "küçüktür",
    "bolum": "bölüm",
    "Bolum": "Bölüm",
    "bolumler": "bölümler",
    "bolumune": "bölümüne",
    "bolumunde": "bölümünde",
    "bolumde": "bölümde",
    "bolume": "bölüme",
    "bolumun": "bölümün",
    "ana": "ana",
    "ust": "üst",
    "Ust": "Üst",
    "ustunu": "üstünü",
    "alt": "alt",
    "Alt": "Alt",
    "altinda": "altında",
    "duzlem": "düzlem",
    "duzlemi": "düzlemi",
    "duzleminde": "düzleminde",
    "yontem": "yöntem",
    "Yontem": "Yöntem",
    "yonteme": "yönteme",
    "yontemleri": "yöntemleri",
    "ozet": "özet",
    "Ozet": "Özet",
    "ozetlemis": "özetlemiş",
    "ozetlenmistir": "özetlenmiştir",
    "ozetlenen": "özetlenen",
    "ozellikle": "özellikle",
    "ozelligi": "özelliği",
    "ozellikleri": "özellikleri",
    "ozellikleri": "özellikleri",
    "ozellik": "özellik",
    "amac": "amaç",
    "amaci": "amacı",
    "Amaci": "Amacı",
    "Amac": "Amaç",
    "amacli": "amaçlı",
    "amaclar": "amaçlar",
    "kaynakca": "kaynakça",
    "Kaynakca": "Kaynakça",
    "ozgecmis": "özgeçmiş",
    "Ozgecmis": "Özgeçmiş",
    # Final rapor metni
    "FINAL": "FİNAL",
    "Final": "Final",
    "danisma": "danışma",
    "danisman": "danışman",
    "Danisman": "Danışman",
    "danismanim": "danışmanım",
    "hocalarima": "hocalarıma",
    "tesekkur": "teşekkür",
    "Tesekkur": "Teşekkür",
    "tesekkurler": "teşekkürler",
    "tesekkurederim": "teşekkürederim",
    "tesekkur ederim": "teşekkür ederim",
})

# 2. Kilavuz uyumu turu — Onay ve Bildirim sayfasi gerekli kelimeler
_TR_MAP.update({
    "baslikli": "başlıklı",
    "Baslikli": "Başlıklı",
    "basligi": "başlığı",
    "Basligi": "Başlığı",
    "Baslik": "Başlık",
    "baslik": "başlık",
    "basliklari": "başlıkları",
    "universitesi": "üniversitesi",
    "Universitesi": "Üniversitesi",
    "universite": "üniversite",
    "Universite": "Üniversite",
    "fakulte": "fakülte",
    "Fakulte": "Fakülte",
    "fakultesi": "fakültesi",
    "Fakultesi": "Fakültesi",
    "bilisim": "bilişim",
    "Bilisim": "Bilişim",
    "bilimleri": "bilimleri",
    "Bilimleri": "Bilimleri",
    "muhendislik": "mühendislik",
    "Muhendislik": "Mühendislik",
    "muhendisligi": "mühendisliği",
    "Muhendisligi": "Mühendisliği",
    "doldurulmalidir": "doldurulmalıdır",
    "doldurulmali": "doldurulmalı",
    "doldurulan": "doldurulan",
    "doldurulmus": "doldurulmuş",
    "yararlanilan": "yararlanılan",
    "yararlanmis": "yararlanmış",
    "yararlanir": "yararlanır",
    "yararlanmak": "yararlanmak",
    "yararlanmadigim": "yararlanmadığım",
    "yararlanmadigi": "yararlanmadığı",
    "yararlandigim": "yararlandığım",
    "yararlandigi": "yararlandığı",
    "atif": "atıf",
    "Atif": "Atıf",
    "atiflar": "atıflar",
    "atifta": "atıfta",
    "atifsiz": "atıfsız",
    "kurallarina": "kurallarına",
    "kurallari": "kuralları",
    "Kurallari": "Kuralları",
    "kurallarinda": "kurallarında",
    "kural": "kural",
    "kurala": "kurala",
    "kurali": "kuralı",
    "kuralinda": "kuralında",
    "yapilmadigini": "yapılmadığını",
    "yapilmadiklarini": "yapılmadıklarını",
    "yapilmadigi": "yapılmadığı",
    "yapilmadigini": "yapılmadığını",
    "yapilmamasi": "yapılmaması",
    "yapilmamis": "yapılmamış",
    "yapilmamistir": "yapılmamıştır",
    "bolumlerin": "bölümlerin",
    "bolumler": "bölümler",
    "bolumlere": "bölümlere",
    "elde edildigini": "elde edildiğini",  # ikinci kelime eki icin
    "edildigini": "edildiğini",
    "edildigi": "edildiği",
    "edilmistir": "edilmiştir",
    "edildi": "edildi",
    "edilen": "edilen",
    "edilenler": "edilenler",
    "ozgun": "özgün",
    "Ozgun": "Özgün",
    "ozgunlugu": "özgünlüğü",
    "belirtigimi": "belirttiğimi",
    "belirttigimi": "belirttiğimi",
    "belirtmis": "belirtmiş",
    "belirtilen": "belirtilen",
    "belirten": "belirten",
    "belirtilmis": "belirtilmiş",
    "belirtilmistir": "belirtilmiştir",
    "belirtilmistir": "belirtilmiştir",
    "belirtmistir": "belirtmiştir",
    "belirtmektedir": "belirtmektedir",
    "kucuk": "küçük",
    "Kucuk": "Küçük",
    "buyuk": "büyük",
    "Buyuk": "Büyük",
    "buyuklugu": "büyüklüğü",
    "tarif": "tarif",
    "Tarif": "Tarif",
    "rapor": "rapor",
    "Rapor": "Rapor",
    "raporu": "raporu",
    "Raporu": "Raporu",
    "raporun": "raporun",
    "raporda": "raporda",
    "raporlama": "raporlama",
    "raporlanmis": "raporlanmış",
    "akademik": "akademik",
    "Akademik": "Akademik",
    "etik": "etik",
    "Etik": "Etik",
    "etiklik": "etiklik",
    "cercevesinde": "çerçevesinde",
    "Cercevesinde": "Çerçevesinde",
    "cerceve": "çerçeve",
    "cercevesi": "çerçevesi",
    "tahrifat": "tahrifat",
    "tahrip": "tahrip",
    "ozgun": "özgün",
    "ozgune": "özgüne",
    "ozgunluk": "özgünlük",
    "kullanilan": "kullanılan",
    "kullanmadigim": "kullanmadığım",
    "kullanmadigi": "kullanmadığı",
    "kullanilanlar": "kullanılanlar",
    "kullanilarak": "kullanılarak",
    "kullanildigi": "kullanıldığı",
    "kullanilabilir": "kullanılabilir",
    "kullanilmaz": "kullanılmaz",
    "kullanilan": "kullanılan",
    "verilerde": "verilerde",  # ASCII same
    "verilerden": "verilerden",
    "veri": "veri",
    "veriler": "veriler",
    "verilerin": "verilerin",
    "verisi": "verisi",
    "konumlandirma": "konumlandırma",
    "Konumlandirma": "Konumlandırma",
    "Konumlanma": "Konumlanma",
    # 2.9 / Ek basliklari
    "literaturde": "literatürde",
    "Literaturde": "Literatürde",
    "literatura": "literatüre",
    "literaturden": "literatürden",
    "Konumu": "Konumu",
    "konumu": "konumu",
    "Hesabi": "Hesabı",
    "hesabi": "hesabı",
    "hesap": "hesap",
    "Hesap": "Hesap",
    "hesaplar": "hesaplar",
    "hesaplanmis": "hesaplanmış",
    "hesaplama": "hesaplama",
    "hesaplamasi": "hesaplaması",
    # Genel olarak sik gecen
    "yukseklikli": "yükseklikli",
    "yukseklik": "yükseklik",
    "yuksekligi": "yüksekliği",
    "yuksek": "yüksek",
    "agirlik": "ağırlık",
    "agirligi": "ağırlığı",
    "agirligin": "ağırlığın",
    "agir": "ağır",
    "agirlikli": "ağırlıklı",
    "agi": "ağı",
    "agina": "ağına",
    "aginda": "ağında",
    "agindan": "ağından",
    "ag": "ağ",
})

# 3. Kilavuz uyumu son tur - Onay/Bildirim devami
_TR_MAP.update({
    "degerlendirilmek": "değerlendirilmek",
    "degerlendirilmektedir": "değerlendirilmektedir",
    "degerlendirme": "değerlendirme",
    "degerlendirmektedir": "değerlendirmektedir",
    "degerlendirir": "değerlendirir",
    "deger": "değer",
    "Deger": "Değer",
    "degerleri": "değerleri",
    "degerinden": "değerinden",
    "degerlerinden": "değerlerinden",
    "verildigini": "verildiğini",
    "verildigi": "verildiği",
    "verilmis": "verilmiş",
    "verilmistir": "verilmiştir",
    "verilen": "verilen",
    "verir": "verir",
    "verdi": "verdi",
    "verecek": "verecek",
    "belirtildigini": "belirtildiğini",
    "belirtildigi": "belirtildiği",
    "belirtildigini": "belirtildiğini",
    "belirtildikten": "belirtildikten",
    "intihal": "intihal",  # ASCII ayni
    "Intihal": "İntihal",
    "etmedigimi": "etmediğimi",
    "etmedigini": "etmediğini",
    "etmedim": "etmedim",
    "yapmadim": "yapmadım",
    "yapmadigi": "yapmadığı",
    "yapmadigim": "yapmadığım",
    "ait": "ait",
    "ait olmadigi": "ait olmadığı",
    "olmadigi": "olmadığı",
    "olmadigini": "olmadığını",
    "olmadigim": "olmadığım",
    "olduguna": "olduğuna",
    "oldugu": "olduğu",
    "oldugunu": "olduğunu",
    "olduktan": "olduktan",
    "olusumu": "oluşumu",
    "tarafima": "tarafıma",
    "Tarafima": "Tarafıma",
    "ait olan": "ait olan",
    "calismam": "çalışmam",
    "calismas": "çalışmas",
    "calismamin": "çalışmamın",
    "kabul": "kabul",
    "Kabul": "Kabul",
    "beyan": "beyan",
    "Beyan": "Beyan",
    "beyaninda": "beyanında",
    "beyani": "beyanı",
    "beyanim": "beyanım",
    "beyanimi": "beyanımı",
    "sunulmustur": "sunulmuştur",
    "sunulmus": "sunulmuş",
    "sunulan": "sunulan",
    "sunulabilecek": "sunulabilecek",
    "sunan": "sunan",
    "sunma": "sunma",
    "sunmak": "sunmak",
    "sundu": "sundu",
    "sunulmasi": "sunulması",
    "sunum": "sunum",
    "Sunum": "Sunum",
    "tarama": "tarama",
    "taramas": "taramas",
    "taramasi": "taraması",
    "taramasina": "taramasına",
    "taramasinin": "taramasının",
    "taramasinda": "taramasında",
    "hazirlandigini": "hazırlandığını",
    "hazirlandigi": "hazırlandığı",
    "hazirlanmis": "hazırlanmış",
    "nitelik": "nitelik",
    "nitelikte": "nitelikte",
    "niteliginde": "niteliğinde",
    "konumlandiran": "konumlandıran",
    "konumlandirir": "konumlandırır",
    "konumlandirilan": "konumlandırılan",
    "konumlandirildi": "konumlandırıldı",
    "konumlandirilmis": "konumlandırılmış",
    "konumlandirildigi": "konumlandırıldığı",
    "konumlandiranlar": "konumlandıranlar",
    "konumlandirmak": "konumlandırmak",
    "konumlandirma": "konumlandırma",
    "konumlandirmaya": "konumlandırmaya",
    "konumlandirmanin": "konumlandırmanın",
    "konumlandirmas": "konumlandırmas",
    "konumlandirmasi": "konumlandırması",
    # 3.10 bolumu kelimeleri
    "yasam": "yaşam",
    "Yasam": "Yaşam",
    "yasami": "yaşamı",
    "yasamin": "yaşamın",
    "yasayan": "yaşayan",
    "yasanan": "yaşanan",
    "dongu": "döngü",
    "Dongu": "Döngü",
    "dongusu": "döngüsü",
    "Dongusu": "Döngüsü",
    "dongusunu": "döngüsünü",
    "dongusunde": "döngüsünde",
    "donguya": "döngüye",
    "egim": "eğim",
    "Egim": "Eğim",
    "egimi": "eğimi",
    "Egimi": "Eğimi",
    "egimine": "eğimine",
    "egiminde": "eğiminde",
    "egilen": "eğilen",
    "egilim": "eğilim",
    "egilimi": "eğilimi",
    "egilirken": "eğilirken",
    "egilmis": "eğilmiş",
    "donmus": "dönmüş",
    "donmek": "dönmek",
    "dondurma": "döndürme",
    "donduren": "döndüren",
    "donmesini": "dönmesini",
    # 3.10 metni icindeki ek kelimeler
    "bolumlerde": "bölümlerde",
    "bolumlerden": "bölümlerden",
    "bolumlerinin": "bölümlerinin",
    "bolumlerinde": "bölümlerinde",
    "katmani": "katmanı",
    "katmanin": "katmanın",
    "katmanlar": "katmanlar",
    "katmanlari": "katmanları",
    "katmanlarda": "katmanlarda",
    "katmanlardir": "katmanlardır",
    "tanitilan": "tanıtılan",
    "tanitilmis": "tanıtılmış",
    "tanitildi": "tanıtıldı",
    "tanitilmistir": "tanıtılmıştır",
    "tanitma": "tanıtma",
    "baslatabilmesi": "başlatabilmesi",
    "baslatabilmek": "başlatabilmek",
    "baslatabilen": "başlatabilen",
    "baslatabilir": "başlatabilir",
    "baslatabil": "başlatabil",
    "arayuzunden": "arayüzünden",
    "arayuzunde": "arayüzünde",
    "arayuzu": "arayüzü",
    "arayuze": "arayüze",
    "Arayuze": "Arayüze",
    "tikiyla": "tıkıyla",
    "tiklamayla": "tıklamayla",
    "tiklama": "tıklama",
    "tiklayinca": "tıklayınca",
    "tiklarsiniz": "tıklarsınız",
    "tikladiginda": "tıkladığında",
    "tikla": "tıkla",
    "tikli": "tıklı",
    "sonrasi": "sonrası",
    "Sonrasi": "Sonrası",
    "sonrasinda": "sonrasında",
    "Sonrasinda": "Sonrasında",
    "sonradan": "sonradan",
    "demo": "demo",  # ASCII same
    "demosu": "demosu",
    "demosunu": "demosunu",
    "demonun": "demonun",
    "metodun": "metodun",
    "metoda": "metoda",
    "metodunda": "metodunda",
    "konfigurasyon": "konfigürasyon",
    "Konfigurasyon": "Konfigürasyon",
    "konfigurasyondaki": "konfigürasyondaki",
    "konfigurasyonda": "konfigürasyonda",
    "konfigurasyonlari": "konfigürasyonları",
    "subprocess": "subprocess",  # English term
    "akisina": "akışına",
    "akisinda": "akışında",
    "akisinin": "akışının",
    "akisla": "akışla",
    "akislar": "akışlar",
    "akislarin": "akışların",
    "akislari": "akışları",
    "akislardan": "akışlardan",
    "basina": "başına",
    "basinda": "başında",
    "Basinda": "Başında",
    "basindan": "başından",
    "bastan": "baştan",
    "bastiginda": "bastığında",
    "bastiginda": "bastığında",
    "bastiktan": "bastıktan",
    "basini": "başını",
    "basis": "başış",
    "kademeli": "kademeli",  # ASCII ok
    "tek": "tek",  # ok
    "tek basina": "tek başına",
    "yeterli": "yeterli",  # ok
    "guvenli": "güvenli",  # have
    "guvende": "güvende",
    "guvenle": "güvenle",
    "guvenliligi": "güvenliliği",
    "egildikçe": "eğildikçe",
    "egildigi": "eğildiği",
    "egildiginde": "eğildiğinde",
    "egdikce": "eğdikçe",
    "egmesi": "eğmesi",
    "egmesini": "eğmesini",
    "egiyor": "eğiyor",
    "katmanin": "katmanın",
    "elle": "elle",  # ok
    "tarafsiz": "tarafsız",
    "Tarafsiz": "Tarafsız",
    "tarafsizlik": "tarafsızlık",
    "duvar": "duvar",  # ok
    "duvardan": "duvardan",
    "duvardaki": "duvardaki",
    "saat": "saat",  # ok
    "kademeli": "kademeli",  # ok
    "rastgele": "rastgele",
    "kontroldu": "kontrolü",
    "kontrolllu": "kontrollü",
    "kontrollu": "kontrollü",
    "Kontrollu": "Kontrollü",
    "kontrolun": "kontrolün",
    "kontrolune": "kontrolüne",
    "kontroluyle": "kontrolüyle",
    "Onceki": "Önceki",
    "oncelik": "öncelik",
    "Oncelik": "Öncelik",
    # 3.10 alt bolumlerinin metni - daha fazla eksik kelime
    "acildiginda": "açıldığında",
    "acildigi": "açıldığı",
    "acmaktadir": "açmaktadır",
    "acan": "açan",
    "acmak": "açmak",
    "acan": "açan",
    "acilis": "açılış",
    "acilisi": "açılışı",
    "acilisindan": "açılışından",
    "acilislar": "açılışlar",
    "acilislardan": "açılışlardan",
    "acilislari": "açılışları",
    "yonune": "yönüne",
    "yonu": "yönü",
    "yonuyle": "yönüyle",
    "yonunden": "yönünden",
    "yonunde": "yönünde",
    "yonleri": "yönleri",
    "yonlerinde": "yönlerinde",
    "yonleriyle": "yönleriyle",
    "goremez": "göremez",
    "goremedigi": "göremediği",
    "goren": "gören",
    "gorenler": "görenler",
    "gormek": "görmek",
    "gormesi": "görmesi",
    "gormus": "görmüş",
    "gorus": "görüş",
    "gorusu": "görüşü",
    "gorusunu": "görüşünü",
    "gorusunde": "görüşünde",
    "baslayabilmesi": "başlayabilmesi",
    "baslayabilen": "başlayabilen",
    "baslayabilir": "başlayabilir",
    "baslayan": "başlayan",
    "baslamak": "başlamak",
    "baslayacak": "başlayacak",
    "kafa": "kafa",  # ok
    "kafasi": "kafası",
    "Kafasi": "Kafası",
    "kafasini": "kafasını",
    "kafasina": "kafasına",
    "kafasindan": "kafasından",
    "kafasinin": "kafasının",
    "kafasiyla": "kafasıyla",
    "egilirken": "eğilirken",
    "egilme": "eğilme",
    "egilmesi": "eğilmesi",
    "egilmesini": "eğilmesini",
    "egilen": "eğilen",
    "egmek": "eğmek",
    "egecekleri": "eğecekleri",
    "karsilasilir": "karşılaşılır",
    "karsilasilan": "karşılaşılan",
    "karsilasilmis": "karşılaşılmış",
    "karsilasmis": "karşılaşmış",
    "karsilasmak": "karşılaşmak",
    "karsilasacak": "karşılaşacak",
    "kalirsa": "kalırsa",
    "kalmak": "kalmak",
    "kalmaz": "kalmaz",
    "kalmakta": "kalmakta",
    "kalmaktadir": "kalmaktadır",
    "kalmasini": "kalmasını",
    "kalmaktan": "kalmaktan",
    "surede": "sürede",
    "Surede": "Sürede",
    "surecek": "sürecek",
    "surecte": "süreçte",
    "surdurur": "sürdürür",
    "surdurulur": "sürdürülür",
    "surdurulmus": "sürdürülmüş",
    "boyun": "boyun",  # ok
    "boyunca": "boyunca",  # ok
    "hizini": "hızını",
    "hizina": "hızına",
    "hizla": "hızla",
    "hizlandirir": "hızlandırır",
    "sinirlar": "sınırlar",
    "Sinirlar": "Sınırlar",
    "sinirlandirir": "sınırlandırır",
    "sinirlandiran": "sınırlandıran",
    "sinirini": "sınırını",
    "rampasi": "rampası",
    "rampalar": "rampalar",
    "rampalari": "rampaları",
    "uygulanir": "uygulanır",
    "uygulanmaktadir": "uygulanmaktadır",
    "uygulananin": "uygulananın",
    "adimi": "adımı",
    "Adimi": "Adımı",
    "adim": "adım",
    "Adim": "Adım",
    "adimlar": "adımlar",
    "adimlari": "adımları",
    "adimlarda": "adımlarda",
    "adimsiz": "adımsız",
    "gondermektir": "göndermektir",
    "gonderme": "gönderme",
    "gondermek": "göndermek",
    "gondermesi": "göndermesi",
    "gondermistir": "göndermiştir",
    "gonderir": "gönderir",
    "gonderiminde": "gönderiminde",
    "gonderim": "gönderim",
    "gonderimi": "gönderimi",
    "gondermistir": "göndermiştir",
    "baglantisini": "bağlantısını",
    "baglantisinin": "bağlantısının",
    "baglantisina": "bağlantısına",
    "baglantilarinda": "bağlantılarında",
    "baglar": "bağlar",
    "baglilik": "bağlılık",
    "baglilikla": "bağlılıkla",
    "egdikce": "eğdikçe",
    "egdik": "eğdik",
    "egecek": "eğecek",
    "egmek": "eğmek",
    "tutmak": "tutmak",
    "tutmasini": "tutmasını",
    "tutmasi": "tutmasi",
    "tutmas": "tutmas",
    "tutan": "tutan",
    "tutan": "tutan",
    "tutanin": "tutanın",
    "tutmaktan": "tutmaktan",
    "yansitir": "yansıtır",
    "yansitan": "yansıtan",
    "yansitma": "yansıtma",
    "yansitmasini": "yansıtmasını",
    "yansitmistir": "yansıtmıştır",
    "kaldirmistir": "kaldırmıştır",
    "kaldirmak": "kaldırmak",
    "kaldirilan": "kaldırılan",
    "kaldirilmis": "kaldırılmış",
    "kaldirir": "kaldırır",
    "topla": "topla",  # ok
    "toplamak": "toplamak",
    "topli": "toplı",
    "toplama": "toplama",
    "toplamasini": "toplamasını",
    "kapaninca": "kapanınca",
    "kapanir": "kapanır",
    "kapanis": "kapanış",
    "Kapanis": "Kapanış",
    "kapanisinda": "kapanışında",
    "calisabilirligini": "çalışabilirliğini",
    "calisabilir": "çalışabilir",
    "calisabilirlik": "çalışabilirlik",
    "calisabilirligi": "çalışabilirliği",
    "calismam": "çalışmam",
    "calismanin": "çalışmanın",
    "calismas": "çalışmas",
    "calismadigi": "çalışmadığı",
    "calismayan": "çalışmayan",
    # subprocess in text
    "subprocess'i": "subprocess'i",  # ok
    "subprocesssi": "subprocessi",  # avoid weird match
    "metodunun": "metodunun",
    "metodlari": "metodları",
    "method": "method",
    "methodu": "methodu",
    # 'once' as standalone Turkish word — only in specific phrases
    "Once": "Önce",       # Turkce "Önce" baslangic
    # ama "boot-once" 'i bozmasin diye lowercase "once" yok
    # Genel
    "tikiyla": "tıkıyla",
    "tiki": "tıkı",
    "tikma": "tıkma",
    "katmanlari": "katmanları",
    "katmanlariyla": "katmanlarıyla",
    "kapsamiyla": "kapsamıyla",
    "kapsamiyle": "kapsamıyla",
    "kapsamiyla": "kapsamıyla",
    "tikla": "tıkla",
    "yerleri": "yerleri",  # ok
    "yerine": "yerine",  # ok
    "geri": "geri",  # ok
    "Geri": "Geri",  # ok
    "dik": "dik",  # ok
    "Dik": "Dik",  # ok
    # "Boot-once" / "Auto-Park-On-Close" gibi Ingilizce kompound terimlerin
    # icindeki "Once" / "On" kelimelerinin Turkceye cevrilmemesi icin identity:
    "Boot-once": "Boot-once",
    "boot-once": "boot-once",
    "Boot-Once": "Boot-Once",
    "BOOT-ONCE": "BOOT-ONCE",
    "Auto-Park-On-Close": "Auto-Park-On-Close",
    "auto-park-on-close": "auto-park-on-close",
    "On-Close": "On-Close",
    "on-close": "on-close",
    # Reviewer'in tespit ettigi Turkce karakter eksikleri
    "aktarilarak": "aktarılarak",
    "aktarilan": "aktarılan",
    "aktarilir": "aktarılır",
    "aktarmak": "aktarmak",
    "aktarilmasi": "aktarılması",
    "aktarilmistir": "aktarılmıştır",
    "guncelleyerek": "güncelleyerek",
    "guncellenerek": "güncellenerek",
    "guncellenmis": "güncellenmiş",
    "guncellenmistir": "güncellenmiştir",
    "guncellemek": "güncellemek",
    "guncelle": "güncelle",
    "guncelleme": "güncelleme",
    "bozmasi": "bozması",
    "bozmasini": "bozmasını",
    "bozulma": "bozulma",
    "bozulmaz": "bozulmaz",
    "bozulmus": "bozulmuş",
    "bozucu": "bozucu",
    "bozulur": "bozulur",
    "engellenmistir": "engellenmiştir",
    "engellenmis": "engellenmiş",
    "engellenir": "engellenir",
    "engelleyen": "engelleyen",
    "engellemek": "engellemek",
    "engel": "engel",
    "engelleme": "engelleme",
    "kutuphane": "kütüphane",
    "Kutuphane": "Kütüphane",
    "kutuphanesi": "kütüphanesi",
    "kutuphaneler": "kütüphaneler",
    "kutuphaneleri": "kütüphaneleri",
    "kutuphaneye": "kütüphaneye",
    "onayi": "onayı",
    "Onayi": "Onayı",
    "onayli": "onaylı",
    "onaylanmis": "onaylanmış",
    "onaylanan": "onaylanan",
    "kisisel": "kişisel",
    "Kisisel": "Kişisel",
    "kisiseldir": "kişiseldir",
    "kisisellestir": "kişiselleştir",
    "kisisellestirilmis": "kişiselleştirilmiş",
    "gidis": "gidiş",
    "Gidis": "Gidiş",
    "gidisi": "gidişi",
    "gidisinin": "gidişinin",
    "gidis-donus": "gidiş-dönüş",
    "Gidis-donus": "Gidiş-dönüş",
    "sikligi": "sıklığı",
    "Sikligi": "Sıklığı",
    "sikliklari": "sıklıkları",
    "loglarindan": "loglarından",
    "loglarinda": "loglarında",
    "loglarini": "loglarını",
    "logla": "logla",
    "logla": "logla",
    "loglar": "loglar",
    "logla": "logla",
    "dagitimi": "dağıtımı",
    "Dagitimi": "Dağıtımı",
    "dagitim": "dağıtım",
    "Dagitim": "Dağıtım",
    "dagiticilar": "dağıtıcılar",
    "dagilimi": "dağılımı",
    "dagilan": "dağılan",
    "baskani": "başkanı",
    "Baskani": "Başkanı",
    "baskan": "başkan",
    "Baskan": "Başkan",
    # Format ve veri
    "formati": "formatı",
    "Formati": "Formatı",
    "formatlama": "formatlama",
    "formatli": "formatlı",
    "bilgisayar": "bilgisayar",  # ASCII same
    # 'I' ile baslayan kapital baska kelimeler
    "Iki": "İki",
    "iki": "iki",  # ok
    "iletisim": "iletişim",
    "Iletisim": "İletişim",
    "iletisimi": "iletişimi",
    "iletisimle": "iletişimle",
    "ileti": "ileti",
})

# Regex case-insensitive (case-preserving _tr fonksiyonu icin)
_TR_REGEX = re.compile(
    r"\b(" + "|".join(re.escape(k) for k in sorted(_TR_MAP.keys(), key=len, reverse=True)) + r")\b",
    re.IGNORECASE,
)


def _tr(text: str) -> str:
    """ASCII Turkce metni proper Turkce karakterlere donusturur.

    Case-preserving: 'Sekil' -> 'Şekil', 'SEKIL' -> 'ŞEKİL' (uppercase), 'sekil' -> 'şekil'.
    CODE() icindeki bloklar bu fonksiyonu cagirmaz.
    """
    def _replace(m: re.Match) -> str:
        word = m.group(0)
        # 1) Exact match (en hizli)
        if word in _TR_MAP:
            return _TR_MAP[word]
        # 2) Tum buyuk harf (>=2 harf) -> ust dahil donustur
        if len(word) >= 2 and word.isupper():
            tr = _TR_MAP.get(word.upper(), None)
            if tr is None:
                tr = _TR_MAP.get(word.lower(), None)
            if tr is not None:
                return tr.upper()
            return word
        # 3) Ilk harf buyuk -> ilk harfi buyut
        lower = word.lower()
        if lower in _TR_MAP:
            tr = _TR_MAP[lower]
            if word[0].isupper():
                return tr[0].upper() + tr[1:]
            return tr
        return word
    return _TR_REGEX.sub(_replace, text)


# --------------------------------------------------------------------------- #
# Yardimci stil fonksiyonlari
# --------------------------------------------------------------------------- #

def _set_doc_defaults(doc: Document) -> None:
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

    for style_name in ("TableCaption", "FigureCaption"):
        try:
            cap_style = doc.styles[style_name]
        except KeyError:
            cap_style = doc.styles.add_style(style_name, WD_STYLE_TYPE.PARAGRAPH)
        cap_style.font.name = "Times New Roman"
        cap_style.font.size = Pt(10)
        cap_style.paragraph_format.first_line_indent = Cm(0)
        cap_style.paragraph_format.space_before = Pt(6)
        cap_style.paragraph_format.space_after = Pt(6)

    for section in doc.sections:
        # SAMU kilavuzu kenar bosluklari (alintilanmis):
        #   "Alt 2,5 cm, Ust 2,5 cm, Sag 2,5 cm, Sol 3 cm (dis kapak haric)"
        section.page_width = Cm(21.0)
        section.page_height = Cm(29.7)
        section.top_margin = Cm(2.5)
        section.bottom_margin = Cm(2.5)
        section.left_margin = Cm(3.0)
        section.right_margin = Cm(2.5)


def _clear_paragraph(paragraph) -> None:
    for child in list(paragraph._p):
        paragraph._p.remove(child)


def _set_section_page_numbering(section, start: int = 1,
                                fmt: str = "decimal") -> None:
    sect_pr = section._sectPr
    pg_num = sect_pr.find(qn("w:pgNumType"))
    if pg_num is None:
        pg_num = OxmlElement("w:pgNumType")
        sect_pr.append(pg_num)
    pg_num.set(qn("w:start"), str(start))
    pg_num.set(qn("w:fmt"), fmt)


def _add_page_field_to_section(section, switch: str | None = None) -> None:
    section.footer.is_linked_to_previous = False
    para = section.footer.paragraphs[0] if section.footer.paragraphs else section.footer.add_paragraph()
    _clear_paragraph(para)
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    para.paragraph_format.first_line_indent = Cm(0)
    run = para.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE " + (f"\\* {switch} " if switch else "")
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_end)


def _set_section_continue_numbering(section, fmt: str = "upperRoman") -> None:
    """Onceki bolumden devam eden sayfa numaralandirmasi (start belirtilmez)."""
    sect_pr = section._sectPr
    pg_num = sect_pr.find(qn("w:pgNumType"))
    if pg_num is None:
        pg_num = OxmlElement("w:pgNumType")
        sect_pr.append(pg_num)
    pg_num.set(qn("w:fmt"), fmt)
    # start attribute KOYMA -> Word otomatik onceki section'dan devam eder


def _set_section_title_pg(section, enable: bool = True) -> None:
    """Ilk sayfa farkli header/footer ayari (titlePg)."""
    sect_pr = section._sectPr
    title_pg = sect_pr.find(qn("w:titlePg"))
    if enable:
        if title_pg is None:
            title_pg = OxmlElement("w:titlePg")
            sect_pr.append(title_pg)
    else:
        if title_pg is not None:
            sect_pr.remove(title_pg)


def _clear_footer(section) -> None:
    """Section footer'ini bos birakir (sayfa numarasi gorunmesin)."""
    section.footer.is_linked_to_previous = False
    para = section.footer.paragraphs[0] if section.footer.paragraphs else section.footer.add_paragraph()
    _clear_paragraph(para)


def _clear_first_page_footer(section) -> None:
    """Section'in ILK sayfa footer'ini bos birakir (titlePg=true gerekli)."""
    fp_footer = section.first_page_footer
    para = fp_footer.paragraphs[0] if fp_footer.paragraphs else fp_footer.add_paragraph()
    _clear_paragraph(para)


def _add_page_number_footers(doc: Document) -> None:
    """SAMU kilavuzuna uygun sayfa numaralandirmasi:

    Section 0: Dis Kapak — numara yok
    Section 1: Ic Kapak + Onay + Bildirim — Roma I, II, III ama footer'da GIZLI
    Section 2: Onsoz, Icindekiler, Ozet, Abstract, Listeler — Roma IV+ GORUNUR
    Section 3: Giris ve sonrasi — Arap 1, 2, 3... (ilk sayfa GIZLI)
    """
    sections = doc.sections

    # Section 0: Dis Kapak — numara yok
    if len(sections) >= 1:
        _clear_footer(sections[0])

    # Section 1: Ic Kapak + Onay + Bildirim — Roman sayar, GIZLI footer
    if len(sections) >= 2:
        _set_section_page_numbering(sections[1], start=1, fmt="upperRoman")
        _clear_footer(sections[1])  # footer'da PAGE field yok -> numara gorunmez

    # Section 2: Onsoz vd. — Roman devam eder, GORUNUR
    if len(sections) >= 3:
        _set_section_continue_numbering(sections[2], fmt="upperRoman")
        _add_page_field_to_section(sections[2], "ROMAN")

    # Section 3: Giris ve sonrasi — Arap, 1'den basla, ilk sayfa GIZLI
    if len(sections) >= 4:
        _set_section_page_numbering(sections[3], start=1, fmt="decimal")
        _add_page_field_to_section(sections[3])
        # Ilk sayfa farkli footer (Giris ilk sayfa numarasi gizli)
        _set_section_title_pg(sections[3], enable=True)
        _clear_first_page_footer(sections[3])


def _add_toc_field(doc: Document, title: str = "ICINDEKILER",
                   max_level: int = 3) -> None:
    """Word'un otomatik TOC field'ini ekler. Word'de F9 ile guncellenir.

    H1/H2/H3 paragraflari Heading 1/2/3 stiline bagli oldugu icin
    TOC otomatik olarak bunlardan beslenir.
    """
    H1(doc, title, page_break=True)
    para = doc.add_paragraph()
    para.paragraph_format.first_line_indent = Cm(0)
    run = para.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    fld_begin.set(qn("w:dirty"), "true")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = f' TOC \\o "1-{max_level}" \\h \\z \\u '
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    placeholder = OxmlElement("w:t")
    placeholder.text = (
        "Icindekiler tablosu Word'de F9 (Update Field) ile yenilenir."
    )
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_sep)
    run._r.append(placeholder)
    run._r.append(fld_end)


def _add_style_toc_field(doc: Document, title: str, style_name: str) -> None:
    """Belirli paragraf stilinden otomatik liste (tablo/sekil listesi) uretir."""
    H1(doc, title, page_break=True)
    para = doc.add_paragraph()
    para.paragraph_format.first_line_indent = Cm(0)
    run = para.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    fld_begin.set(qn("w:dirty"), "true")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = f' TOC \\h \\z \\t "{style_name},1" '
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    placeholder = OxmlElement("w:t")
    placeholder.text = (
        f"{title} Word'de F9 (Update Field) ile sayfa numaralariyla yenilenir."
    )
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_sep)
    run._r.append(placeholder)
    run._r.append(fld_end)


def _add_tc_toc_field(doc: Document, title: str, tag: str) -> None:
    """TC field girdilerinden otomatik tablo/sekil listesi uretir."""
    H1(doc, title, page_break=True)
    para = doc.add_paragraph()
    para.paragraph_format.first_line_indent = Cm(0)
    run = para.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    fld_begin.set(qn("w:dirty"), "true")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = f" TOC \\h \\z \\f {tag} "
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    placeholder = OxmlElement("w:t")
    placeholder.text = (
        f"{title} Word'de F9 (Update Field) ile sayfa numaralariyla yenilenir."
    )
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_sep)
    run._r.append(placeholder)
    run._r.append(fld_end)


def _add_tc_entry(paragraph, entry: str, tag: str) -> None:
    """Paragrafa gorunmeyen TC field girdisi ekler."""
    safe_entry = entry.replace("\\", "\\\\").replace('"', r'\"')
    run = paragraph.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = f' TC "{safe_entry}" \\f {tag} '
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_end)


def H1(doc: Document, text: str, page_break: bool = True) -> None:
    """Ana bolum basligi. SAMU kilavuzu: Times New Roman 12 pt, kalin, SIYAH.

    page_break=True iken Heading 1'in oncesinde gercek SAYFA SONU eklenir
    (eskiden add_break() default LINE break atip ayni sayfada akmaktaydi)."""
    p = doc.add_paragraph(style="Heading 1")
    if page_break:
        p.paragraph_format.page_break_before = True
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(12)
    run = p.add_run(_tr(text.upper()))
    run.bold = True
    run.font.name = "Times New Roman"
    run.font.size = Pt(12)
    run.font.color.rgb = RGBColor(0x00, 0x00, 0x00)


def H2(doc: Document, text: str) -> None:
    """Alt bolum basligi. SAMU kilavuzu: Times New Roman 12 pt, kalin, SIYAH."""
    p = doc.add_paragraph(style="Heading 2")
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(6)
    run = p.add_run(_tr(text))
    run.bold = True
    run.font.name = "Times New Roman"
    run.font.size = Pt(12)
    run.font.color.rgb = RGBColor(0x00, 0x00, 0x00)


def H3(doc: Document, text: str) -> None:
    """Alt-alt bolum basligi. SAMU kilavuzu: Times New Roman 12 pt, kalin, SIYAH."""
    p = doc.add_paragraph(style="Heading 3")
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(4)
    run = p.add_run(_tr(text))
    run.bold = True
    run.italic = False
    run.font.name = "Times New Roman"
    run.font.size = Pt(12)
    run.font.color.rgb = RGBColor(0x00, 0x00, 0x00)


def P(doc: Document, text: str, justify: bool = True, indent: bool = True) -> None:
    p = doc.add_paragraph()
    if justify:
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.first_line_indent = Cm(1.0 if indent else 0)
    p.paragraph_format.space_after = Pt(6)
    p.add_run(_tr(text))


def P_RAW(doc: Document, text: str, justify: bool = True, indent: bool = True) -> None:
    """Turkce duzeltme haritasini uygulamadan paragraf ekler."""
    p = doc.add_paragraph()
    if justify:
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.first_line_indent = Cm(1.0 if indent else 0)
    p.paragraph_format.space_after = Pt(6)
    p.add_run(text)


def BULLET(doc: Document, items: list[str]) -> None:
    for it in items:
        p = doc.add_paragraph(style="List Bullet")
        p.paragraph_format.first_line_indent = Cm(0)
        p.add_run(_tr(it))


def NUMBER(doc: Document, items: list[str]) -> None:
    # Word'un List Number stili farkli bolumlerde numarayi bazen devam
    # ettirdigi icin her listeyi elle 1'den baslatiyoruz.
    for i, it in enumerate(items, 1):
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(0.8)
        p.paragraph_format.first_line_indent = Cm(-0.55)
        p.paragraph_format.space_after = Pt(4)
        run = p.add_run(f"{i}. ")
        run.bold = True
        p.add_run(_tr(it))


def CENTER(doc: Document, text: str, bold: bool = False, size: int = 12,
           space_after: int = 6) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_after = Pt(space_after)
    run = p.add_run(_tr(text))
    run.bold = bold
    run.font.size = Pt(size)


def TABLE(doc: Document, headers: list[str], rows: list[list[str]],
          caption: str | None = None) -> None:
    global TABLE_COUNTER
    if caption:
        TABLE_COUNTER += 1
        caption_text = re.sub(r"^Tablo\s+\S+\.\s*", f"Tablo {TABLE_COUNTER}. ", caption)
        p = doc.add_paragraph(style="TableCaption")
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(6)
        cap = _tr(caption_text)
        match = re.match(r"^(Tablo\s+\d+\.\s*)(.*)$", cap)
        if match:
            r_num = p.add_run(match.group(1))
            r_num.bold = True
            r_num.font.size = Pt(10)
            r_title = p.add_run(match.group(2))
            r_title.font.size = Pt(10)
        else:
            run = p.add_run(cap)
            run.font.size = Pt(10)
        _add_tc_entry(p, cap, "T")

    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = "Light Grid Accent 1"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = table.rows[0].cells
    for i, h in enumerate(headers):
        hdr[i].text = ""
        para = hdr[i].paragraphs[0]
        para.paragraph_format.first_line_indent = Cm(0)
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = para.add_run(_tr(h))
        run.bold = True
        run.font.size = Pt(11)
    for ri, row in enumerate(rows):
        cells = table.rows[ri + 1].cells
        for ci, val in enumerate(row):
            cells[ci].text = ""
            para = cells[ci].paragraphs[0]
            para.paragraph_format.first_line_indent = Cm(0)
            run = para.add_run(_tr(str(val)))
            run.font.size = Pt(11)
    p_after = doc.add_paragraph()
    p_after.paragraph_format.first_line_indent = Cm(0)
    p_after.paragraph_format.space_after = Pt(6)


def FIG(doc: Document, path: str, caption: str, width_cm: float = 14.0) -> None:
    """Ortalanmis sekil + Sekil numarali italik altyazi."""
    img_path = Path(path)
    if not img_path.is_absolute():
        img_path = Path(__file__).resolve().parent / img_path
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.first_line_indent = Cm(0)
    p_img.paragraph_format.space_before = Pt(8)
    p_img.paragraph_format.space_after = Pt(2)
    run = p_img.add_run()
    run.add_picture(str(img_path), width=Cm(width_cm))

    p_cap = doc.add_paragraph(style="FigureCaption")
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.first_line_indent = Cm(0)
    p_cap.paragraph_format.space_before = Pt(2)
    p_cap.paragraph_format.space_after = Pt(10)
    cap_run = p_cap.add_run(_tr(caption))
    cap_run.italic = True
    cap_run.font.size = Pt(10)
    _add_tc_entry(p_cap, _tr(caption), "F")


def CODE(doc: Document, text: str) -> None:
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


# --------------------------------------------------------------------------- #
# Rapor icerigi
# --------------------------------------------------------------------------- #

def build():
    global TABLE_COUNTER
    TABLE_COUNTER = 0
    doc = Document()
    _set_doc_defaults(doc)

    # ---------- KAPAK ---------- #
    CENTER(doc, "SAMSUN UNIVERSITESI", bold=True, size=16, space_after=6)
    CENTER(doc, "MUHENDISLIK VE DOGA BILIMLERI FAKULTESI",
           bold=True, size=14, space_after=6)
    CENTER(doc, "YAZILIM MUHENDISLIGI BOLUMU", bold=True, size=13, space_after=80)

    CENTER(doc,
           "ROBOTKOL: YUZ TAKIPLI OTONOM "
           "TELEFON/EKRAN KONUMLANDIRMA SISTEMI",
           bold=True, size=14, space_after=80)

    CENTER(doc, "BITIRME PROJESI FINAL RAPORU", bold=True, size=13, space_after=80)

    CENTER(doc, "Mehmet Fatih AKTAS", bold=True, size=13, space_after=6)
    CENTER(doc, "Ogrenci Numarasi: 221118044", size=12, space_after=80)

    CENTER(doc, "Danisman: Doc. Dr. Muammer TURKOGLU", size=12, space_after=6)
    CENTER(doc, "Haziran 2026", size=12, space_after=6)

    doc.add_section(WD_SECTION.NEW_PAGE)
    _set_doc_defaults(doc)

    # ---------- IC KAPAK ---------- #
    # Samsun Universitesi logosu (PDF ornek raporundan cikarildi)
    logo_path = Path(__file__).resolve().parent / "rapor_sekiller" / "samu_logo.png"
    if logo_path.exists():
        p_logo = doc.add_paragraph()
        p_logo.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_logo.paragraph_format.first_line_indent = Cm(0)
        p_logo.paragraph_format.space_after = Pt(12)
        run_logo = p_logo.add_run()
        run_logo.add_picture(str(logo_path), width=Cm(4.0))

    CENTER(doc, "SAMSUN UNIVERSITESI", bold=True, size=16, space_after=6)
    CENTER(doc, "MUHENDISLIK VE DOGA BILIMLERI FAKULTESI",
           bold=True, size=14, space_after=6)
    CENTER(doc, "YAZILIM MUHENDISLIGI BOLUMU", bold=True, size=13, space_after=90)
    CENTER(doc,
           "ROBOTKOL: YUZ TAKIPLI OTONOM "
           "TELEFON/EKRAN KONUMLANDIRMA SISTEMI",
           bold=True, size=14, space_after=80)
    CENTER(doc, "BITIRME PROJESI FINAL RAPORU", bold=True, size=13, space_after=80)
    CENTER(doc, "Mehmet Fatih AKTAS", bold=True, size=13, space_after=6)
    CENTER(doc, "Ogrenci Numarasi: 221118044", size=12, space_after=80)
    CENTER(doc, "Danisman: Doc. Dr. Muammer TURKOGLU", size=12, space_after=6)
    CENTER(doc, "Haziran 2026", size=12, space_after=6)

    # ---------- BITIRME PROJESI ONAYI ---------- #
    # Format: SAMU ornek raporundaki (Furkan Keskin, 2026) duzene gore
    H1(doc, "BITIRME PROJESI ONAYI")
    P_RAW(doc,
      "Mehmet Fatih AKTAŞ'ın \"RobotKOL: Yüz Takipli Otonom Telefon/Ekran "
      "Konumlandırma Sistemi\" başlıklı bitirme projesi …/…/2026 tarihinde "
      "aşağıdaki jüri tarafından değerlendirilerek Samsun Üniversitesi "
      "Mühendislik ve Doğa Bilimleri Fakültesi Eğitim-Öğretim ve Sınav "
      "Yönetmeliği'nin ilgili maddeleri uyarınca, Yazılım Mühendisliği "
      "Bölümünde Bitirme Projesi olarak kabul edilmiştir.")

    # Bos satirlar (imza alanlari icin)
    for _ in range(2):
        doc.add_paragraph()

    # Juri uyeleri bloğu
    p_juri = doc.add_paragraph()
    p_juri.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_juri.paragraph_format.first_line_indent = Cm(0)
    p_juri.paragraph_format.space_after = Pt(2)
    r_juri = p_juri.add_run("Jüri Üyeleri")
    r_juri.bold = True
    r_juri.font.size = Pt(12)

    # Tablo (bordersiz)
    juri_table = doc.add_table(rows=4, cols=3)
    juri_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    # Sutun başlıkları: Unvanı Adı Soyadı | İmza
    # 4 satır: başlık + 3 üye
    juri_data = [
        ("Unvanı Adı Soyadı", "", "İmza"),
        ("Üye (Danışman)", ": Doç. Dr. Muammer TÜRKOĞLU", "..........................."),
        ("Üye", ": ........................................", "..........................."),
        ("Üye", ": ........................................", "..........................."),
    ]
    for ri, (col1, col2, col3) in enumerate(juri_data):
        cells = juri_table.rows[ri].cells
        for ci, txt in enumerate((col1, col2, col3)):
            cells[ci].text = ""
            para = cells[ci].paragraphs[0]
            para.paragraph_format.first_line_indent = Cm(0)
            para.paragraph_format.space_after = Pt(4)
            run = para.add_run(txt)
            run.font.size = Pt(11)
            if ri == 0:
                run.bold = True

    # Bos satirlar
    for _ in range(3):
        doc.add_paragraph()

    # Bolum Baskani imza alani (ortalı)
    p_bb1 = doc.add_paragraph()
    p_bb1.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_bb1.paragraph_format.first_line_indent = Cm(0)
    p_bb1.paragraph_format.space_after = Pt(2)
    r_bb1 = p_bb1.add_run("Doç. Dr. Muammer TÜRKOĞLU")
    r_bb1.font.size = Pt(12)
    p_bb2 = doc.add_paragraph()
    p_bb2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_bb2.paragraph_format.first_line_indent = Cm(0)
    p_bb2.paragraph_format.space_after = Pt(2)
    r_bb2 = p_bb2.add_run("Bölüm Başkanı")
    r_bb2.font.size = Pt(12)

    # ---------- ETIK ILKE VE KURALLARA UYGUNLUK BEYANNAMESI ---------- #
    # Tarih ust orta
    p_tarih = doc.add_paragraph()
    p_tarih.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_tarih.paragraph_format.first_line_indent = Cm(0)
    p_tarih.paragraph_format.page_break_before = True
    p_tarih.paragraph_format.space_after = Pt(24)
    r_tarih = p_tarih.add_run("…/…/2026")
    r_tarih.font.size = Pt(12)

    # Baslik (H1 olmadan, kapanis olmasin diye)
    p_bb = doc.add_paragraph(style="Heading 1")
    p_bb.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_bb.paragraph_format.first_line_indent = Cm(0)
    p_bb.paragraph_format.space_before = Pt(0)
    p_bb.paragraph_format.space_after = Pt(18)
    r_bb = p_bb.add_run("ETİK İLKE VE KURALLARA UYGUNLUK BEYANNAMESİ")
    r_bb.bold = True
    r_bb.font.name = "Times New Roman"
    r_bb.font.size = Pt(12)
    r_bb.font.color.rgb = RGBColor(0x00, 0x00, 0x00)

    P_RAW(doc,
      "Bu bitirme projesinin bana ait, özgün bir çalışma olduğunu; "
      "çalışmamın hazırlık, veri toplama, analiz ve bilgilerin sunumu olmak "
      "üzere tüm aşamalarında bilimsel etik ilke ve kurallara uygun "
      "davrandığımı; bu çalışma kapsamında elde edilen tüm veri ve bilgiler "
      "için kaynak gösterdiğimi ve bu kaynaklara kaynakçada yer verdiğimi; "
      "bu çalışmanın Samsun Üniversitesi tarafından kullanılan \"bilimsel "
      "intihal tespit programı\"yla tarandığını ve hiçbir şekilde \"intihal "
      "içermediğini\" beyan ederim. Herhangi bir zamanda, çalışmamla ilgili "
      "yaptığım bu beyana aykırı bir durumun saptanması durumunda, ortaya "
      "çıkacak tüm ahlaki ve hukuki sonuçları kabul ettiğimi bildiririm.")

    # Bos satirlar + imza
    for _ in range(3):
        doc.add_paragraph()
    p_imza = doc.add_paragraph()
    p_imza.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p_imza.paragraph_format.first_line_indent = Cm(0)
    p_imza.paragraph_format.space_after = Pt(2)
    r_imza = p_imza.add_run("Mehmet Fatih AKTAŞ")
    r_imza.font.size = Pt(12)

    # Bildirim sonrasi yeni section: Onsoz'den itibaren ROMAN sayfa numarasi
    # GORUNECEK. Onceki section (Ic Kapak + Onay + Bildirim) numarali ama
    # gizli; bu sectiondan itibaren footer'da gosterilir.
    doc.add_section(WD_SECTION.NEW_PAGE)
    _set_doc_defaults(doc)

    # ---------- ONSOZ ---------- #
    H1(doc, "ONSOZ")
    P(doc,
      "Bu calisma, bilgisayar ekrani basinda uzun sure calisan kullanicilarda "
      "gozlenen ergonomi sorunlarini hedef alan kamera tabanli otonom bir "
      "telefon/ekran konumlandirma robot kolu prototipini sunmaktadir. "
      "Prototipte tasiyici plaka uzerinde bir akilli telefon monte edilmis; "
      "ayni telefonun on kamerasi IP yayini araciligiyla bilgisayara "
      "aktarilarak hem goruntu kaynagi hem de tasinan cihaz olarak "
      "kullanilmistir. Sistem MediaPipe ile yuz tespiti yapar ve algilanan "
      "yuzun goruntudeki konumu ile boyutuna gore robotun eklem hedeflerini "
      "guncelleyerek tasiyicidaki telefonun konumunu kullaniciya gore "
      "otomatik olarak ayarlar.")
    P(doc,
      "Projenin gelisim surecinde literatur taramasi, sistem mimarisinin "
      "tasarimi, donanim secimi, gomulu yazilim gelistirme, PC tarafi yuz "
      "takip algoritmasi, web tabanli kontrol arayuzu ve guvenli otonomi "
      "katmanlari uzerinde calisilmistir. Calismam boyunca yonlendirmeleri "
      "ile katki saglayan tum hocalarima tesekkur ederim.")
    CENTER(doc, "Mehmet Fatih AKTAS", bold=True, space_after=4)
    CENTER(doc, "Haziran 2026", space_after=4)

    # ---------- ICINDEKILER (otomatik TOC field) ---------- #
    _add_toc_field(doc, title="ICINDEKILER", max_level=3)

    # ---------- OZET ---------- #
    H1(doc, "OZET")
    P(doc,
      "Bu calismada bilgisayar basinda calisan kullanicinin yuz konumu ve "
      "goruntudeki yuz boyutu degisimlerine gore telefon/ekran tasiyicisini "
      "otonom olarak konumlandiran masaustu bir robot kol prototipi "
      "gelistirilmistir. Sistem, telefonun IP kamera akisini PC uzerinde "
      "OpenCV ve MediaPipe Face Detector ile isleyerek yuz merkezini ve yuz "
      "kutusu yukseklik oranini cikarir. Bu bilgiler, klasik IBVS "
      "yaklasimindan esinlenen sezgisel artimsal kontrol modeliyle J1-J4 "
      "eklem hedeflerine donusturulur ve Teensy 4.0'a USB-Serial JSON "
      "protokolu ile gonderilir. Robot kol dort NEMA17 step motor, TMC2209 "
      "surucu, planet reduktor, AS5600 encoder ve PCA9548A I2C anahtarindan "
      "olusmaktadir. Iki yardimci servodan S1 aktif kullanilmis, kararsiz "
      "calisan S2 tepsi roll servosu yazilim tarafinda devre disi "
      "birakilmistir. Sistemde metrik uzaklik sensoru bulunmadigindan "
      "yaklasma/uzaklasma karari yuz kutusu yukseklik oranindan goreli olarak "
      "elde edilmistir. Encoderlar surekli okunmak yerine boot-once homing "
      "icin kullanilmis, boylece I2C kilitlenmesinin step motor dongusunu "
      "bozmasi engellenmistir. Sistem, otonom basladiginda önce kademeli "
      "auto_warmup hareketiyle dik pozdan onceden tanimlanmis calisma pozuna "
      "yavasca gecer (~5-10 sn), takip sirasinda kullanicinin kafa egimini "
      "(head_roll) S1 servoyla tepsiye yansitarak ekran/telefonun "
      "kullaniciya gore yatay kalmasini saglar; durdurma istegi geldiginde "
      "auto_park_on_close ile dik park pozuna kontrollu sekilde geri doner. "
      "Bench loglarinda frame/log araligi yaklasik 34 ms, kontrol komutu "
      "periyodu 127-130 ms ve gecerli yuz tespit orani kosula gore yaklasik "
      "%62-88 araliginda gozlenmistir. Bu degerler kesin performans "
      "sertifikasyonu degil, log tabanli on dogrulama sonuclaridir.")
    P(doc, "Anahtar Kelimeler: Robot kol, yuz takibi, MediaPipe, Teensy, "
           "auto-warmup, kafa egimi telafisi, otonom konumlandirma.")

    # ---------- ABSTRACT ---------- #
    H1(doc, "ABSTRACT")
    P_RAW(doc,
      "This study presents a desktop robotic arm prototype that autonomously "
      "positions a phone/screen carrier according to the user's face location "
      "and face-size changes in an image. The system receives an IP camera "
      "stream from a smartphone and processes it on a PC using OpenCV and "
      "MediaPipe Face Detector. The detected face center and face-box height "
      "ratio are converted into incremental J1-J4 joint targets through a "
      "heuristic controller inspired by classical image-based visual servoing. "
      "Commands are transmitted to a Teensy 4.0 microcontroller over a "
      "USB-Serial JSON protocol. The robot arm uses four NEMA17 stepper "
      "motors, TMC2209 drivers, planetary reducers, AS5600 magnetic encoders, "
      "and a PCA9548A I2C multiplexer. Of the two planned auxiliary servos, "
      "S1 is active, while the unstable S2 tray-roll servo is disabled in "
      "software. Since no metric distance sensor is used, approach/retreat "
      "commands are inferred relatively from the face-box height ratio. The "
      "encoders are used with a boot-once homing strategy instead of "
      "continuous polling to prevent I2C issues from disturbing the stepper "
      "loop. When autonomy is started, the system first executes a gradual "
      "auto_warmup move (about 5-10 s) from the upright pose to a predefined "
      "working pose; during tracking the user's head roll is mirrored onto "
      "the S1 servo so the tray/phone stays level relative to the user; on "
      "shutdown the auto_park_on_close routine returns the arm to the "
      "upright park pose under controlled motion. Bench logs show an "
      "approximately 34 ms frame/log interval, a 127-130 ms command period, "
      "and a valid face-detection ratio of about 62-88% depending on "
      "visibility. These results are log-based preliminary validation "
      "metrics rather than certified performance measurements.")
    P_RAW(doc, "Keywords: Robotic arm, face tracking, MediaPipe, Teensy, "
           "auto-warmup, head-roll compensation, autonomous positioning.")

    _add_tc_toc_field(doc, "TABLOLAR LISTESI", "T")
    _add_tc_toc_field(doc, "SEKILLER LISTESI", "F")

    H1(doc, "SIMGE VE KISALTMALAR LISTESI")
    TABLE(doc,
          ["Kisaltma", "Aciklama"],
          [
              ["ACK", "Komut alindi onayi"],
              ["AS5600", "Manyetik mutlak aci sensoru"],
              ["FPS", "Saniyedeki kare sayisi"],
              ["IBVS", "Goruntu tabanli servo kontrol"],
              ["I2C", "Iki telli seri haberlesme arayuzu"],
              ["JSON", "JavaScript Object Notation veri formati"],
              ["PC", "Kisisel bilgisayar"],
              ["RTT", "Gidis-donus haberlesme suresi"],
              ["TMC2209", "Step motor surucu entegresi"],
              ["USB", "Universal Serial Bus"],
          ],
          None)

    # =========================================================== #
    # GIRIS                                                        #
    # =========================================================== #
    doc.add_section(WD_SECTION.NEW_PAGE)
    _set_doc_defaults(doc)
    H1(doc, "GIRIS", page_break=False)
    P(doc,
      "Bilgisayar basinda calisan kullanicilarin sayisi son yillarda "
      "belirgin sekilde artmistir. Bu kullanim seklinin yayginlasmasiyla "
      "birlikte; ekran konumunun yanlis ayarlanmasi, kullanicinin pozisyonunu "
      "siklikla degistirmesi ve uzun sureli sabit duzgun olmayan poslarda "
      "calisma nedeniyle ortaya cikan kas-iskelet ve goz yorgunlugu "
      "rahatsizliklari onemli bir ergonomi sorunu haline gelmistir. "
      "Geleneksel monitor kollari kullanicinin konum degisikligine elle "
      "mudahale gerektirir; bu durum cogu kullanici tarafindan suregelen bir "
      "ihtiyac olarak hissedilmemekte ve sonuc olarak ergonomik olmayan "
      "kullanim yayginlasmaktadir.")
    P(doc,
      "Bu calisma; kullanicinin pozisyonundaki degisimi otomatik olarak "
      "izleyip telefon/ekran tasiyicinin konumunu buna gore otonom sekilde "
      "duzelten masaustu olcekli, dusuk maliyetli bir robot kol prototipi "
      "gelistirir. Goruntu kaynagi olarak ozel bir kamera yerine kullanicinin "
      "telefonunun on kamerasi, IP webcam uygulamasi araciligiyla "
      "kullanilmistir. Bu yaklasim; ek donanim maliyeti olusturmadan "
      "goruntu kaynagi elde edilmesini saglar. Goruntu kalitesi ise "
      "kullanilan telefon modeli, IP kamera uygulamasi, yerel ag gecikmesi "
      "ve ortam aydinlatmasina baglidir. Goruntu islemesi, MediaPipe Face Detector ile gerceklestirilen "
      "yuz konumu ve yuz boyutu tespitiyle sinirli tutulmus; kimlik tanima "
      "yapilmamistir.")

    H2(doc, "Arastirmanin Amaci ve Onemi")
    P(doc,
      "Bu arastirmanin amaci; bilgisayar basinda calisan kullanicinin yuz "
      "konumundaki degisime gore telefon/ekran tasiyicinin konumunu otonom "
      "olarak ayarlayabilen, dusuk maliyetli ve masaustu kullanima uygun "
      "bir robot kol sistemi tasarlamak ve prototipini gerceklestirmek olarak "
      "tanimlanmistir. Bu amaca yonelik olarak; donanim, mikrodenetleyici "
      "firmware'i, bilgisayar tarafi goruntu isleme yazilimi, kontrol "
      "algoritmasi ve denetimli otonomi icin web tabanli kullanici arayuzu "
      "tek bir prototipte birlestirilmistir.")
    P(doc,
      "Calismanin onemi su noktalarda ozetlenebilir:")
    BULLET(doc, [
        "Klasik sabit monitor kollari kullanici hareketine uyum saglamaz; "
        "bu calisma yuz takibine dayali otonom konumlandirma ile bu eksigi "
        "hedefler.",
        "Sistem; ozel kamera ya da mesafe sensoru gerektirmeden, kullanicinin "
        "elinde halihazirda bulunan akilli telefonun on kamerasini IP "
        "webcam protokoluyle kullanir. Bu durum donanim maliyetini ve "
        "kurulum karmasikligini azaltir.",
        "Sistem; kimlik tanima yapmadan yalnizca yuz konumu ve yuz boyutu "
        "bilgisini kullanir. Bu tercih, gizlilik ve etik acidan daha "
        "sinirli ve denetlenebilir bir algilama modeli olusturur.",
        "Gomulu yazilim ile bilgisayar tarafi yazilim dosyalanmis bir JSON "
        "protokolu ile birbirinden ayrilmistir. Bu mimari, bilesenlerin "
        "ayri ayri test edilmesini ve guncellenmesini kolaylastirir.",
        "Web dashboard araciligiyla kullaniciya baslat/durdur, telemetri "
        "izleme ve acil durdurma yetkisi verilerek tamamen kontrolsuz "
        "otonomi yerine denetimli otonomi yaklasimi benimsenmistir.",
    ])

    H2(doc, "Arastirma Kapsami ve Sinirliliklari")
    H3(doc, "Kapsam")
    P(doc,
      "Bu calismanin kapsami su bilesenleri icermektedir:")
    BULLET(doc, [
        "Mekanik tasarim: dort eklemli (J1 taban yaw, J2 omuz pitch, "
        "J3 dirsek pitch, J4 bilek pitch) robot kol gövdesi, iki adet "
        "yardimci servo (S1 bilek yaw, S2 tepsi roll) ve telefon/ekran "
        "tasiyici aparat.",
        "Donanim secimi: NEMA17 step motorlari, TMC2209 surucusu, 28.4:1 "
        "planet redüktör, AS5600 manyetik aci sensorleri, PCA9548A I2C "
        "anahtari, Teensy 4.0 mikrodenetleyici, MG996R servo motorlari.",
        "Firmware: AccelStepper ile zamanlamaya duyarli step motor surme, "
        "ArduinoJson ile USB-Serial JSON komut/telemetri, defensif TMC "
        "baslatma, boot-once encoder okuma, set_pos / park / stop / move_deg "
        "komutlari.",
        "Bilgisayar tarafi yazilim: Python, OpenCV, MediaPipe Face Detector, "
        "telefon IP kamera akisi tuketimi, IBVS'den esinlenen goruntu geri "
        "beslemeli artimsal komut uretimi, encoder boot-once homing "
        "entegrasyonu.",
        "Kontrol algoritmasi: yaw-only, follow-xy-size ve pan_tilt_reach "
        "modlari; final modda J1/J4 yuz takibi, J2/J3 birlikte kucuk "
        "artimsal yaklasma/uzaklasma ve wrist leveling tepsi telafisi.",
        "Kullanici arayuzu: Python tabanli yerel HTTP sunucusu ile web "
        "dashboard, anlik telefon kamera akisi gosterimi, otonom mod "
        "baslat/durdur kontrolu, log akisi, telemetri ve event kaydi.",
        "Test ortami: bench masasi uzerinde robot, USB Teensy baglantisi, "
        "yerel kablosuz ag uzerinden telefon IP kamera bagliligi.",
    ])
    H3(doc, "Sinirliliklar")
    P(doc,
      "Calismanin asagidaki noktalarda bilincli sinirliliklari vardir:")
    BULLET(doc, [
        "Yuz tanima yapilmaz; sistem yalnizca yuz konumu ve boyutu bilgisi "
        "kullanir. Belirli bir kullaniciyi takip etmek bu prototipte hedef "
        "degildir.",
        "Mesafe sensoru kullanilmamistir. Uzaklik bilgisi yuzun goruntude "
        "kapladigi yukseklik oranindan goreli olarak elde edilir.",
        "AS5600 tek-turlu mutlak aci sensorudur. Step motor + 28.4:1 "
        "gearbox kombinasyonu ile encoder yalnizca referans poza yakin "
        "(yaklasik +/- 6 derece eklem) konumlarda dogru veri verir. Bu "
        "sinirlilik boot-once homing ile yonetilmistir.",
        "ROS2, harici gomulu Linux host ve buyuk dil modeli tabanli planlama bu "
        "prototipin aktif sistem bileseni degildir. Yalnizca tasarim "
        "tartismasinda gelecekte yapilabilecek calismalar bagliminda ele "
        "alinmistir.",
        "Robot bench uzerinde sabittir; mobil bir platform ya da kullanici "
        "uzerinde montaj kapsam disindadir.",
        "S2 servo motoru testlerde duzensiz davrandigi icin sistemde "
        "yazilimsal olarak devre disi birakilmistir.",
    ])

    H2(doc, "Arastirma Sorulari")
    P(doc,
      "Calismanin temel arastirma sorulari sunlardir:")
    NUMBER(doc, [
        "Telefonun on kamerasindan IP webcam araciligiyla alinan goruntu, "
        "gercek zamanli yuz takibine dayali bir robot kol kontrolu icin "
        "yeterli kararliliga sahip midir?",
        "MediaPipe Face Detector ile elde edilen yuz merkezi ve yuz boyutu "
        "bilgileri; klasik IBVS yaklasimindan esinlenen kucuk artimsal "
        "goruntu geri beslemeli komutlarla otonom telefon/ekran "
        "konumlandirmaya cevirilebilir mi?",
        "Tek-turlu AS5600 mutlak aci sensorleri, gearbox onunde montaj ve "
        "boot-once homing yaklasimi ile masaustu robot kol prototipinde "
        "guvenli bir baslangic pozu hizalamasi saglar mi?",
        "Surekli encoder okumadan kacinilarak step motor dongusu nasil "
        "korunabilir ve bu yaklasim eklem hareketinin kararliligi acisindan "
        "yeterli midir?",
        "Otonom modun baslatma, durdurma, izleme ve acil durdurma "
        "ihtiyaclari, yerel HTTP sunucusu uzerinden calisan bir web "
        "dashboard ile karsilanabilir mi?",
    ])

    # =========================================================== #
    # 2. LITERATUR TARAMASI                                        #
    # =========================================================== #
    H1(doc, "2. LITERATUR TARAMASI")
    P(doc,
      "Bu bolumde RobotKOL'un guncel kapsami olan kamera tabanli yuz takibi "
      "ile otonom ekran konumlandirma sistemi acisindan ilgili literatur "
      "ozetlenmektedir. Calismanin aktif sistem bileseni olmayan ROS2, "
      "harici gomulu hostlar, metrik mesafe sensorleri ve yerel "
      "buyuk dil modeli tabanli planlama bu literatur taramasinda aktif "
      "bilesen olarak ele alinmamistir.")

    H2(doc, "2.1. Bilgisayar Ekrani Ergonomisi ve Otomatik Konumlandirma")
    P(doc,
      "Bilgisayar basinda uzun sureli calisan kullanicilar icin monitor "
      "konumu; boyun, omuz, sirt ve goz yorgunlugu acisindan onemli bir "
      "ergonomi degiskenidir. OSHA (ts.), bilgisayar is istasyonu "
      "rehberinde monitorun kullanicinin onunde, en az 50 santimetre "
      "uzaklikta ve ust satirinin goz hizasinda veya hafifce altinda olmasi "
      "gerektigini belirtmektedir. CCOHS (ts.) ise yanlis ekran "
      "konumlandirmanin kullaniciyi one egilmeye, bas-boyun pozisyonunu "
      "bozmaya, goz yorgunluguna ve kas-iskelet sikayetlerine yatkin hale "
      "getirebilecegini vurgulamaktadir.")
    P(doc,
      "Bu calisma; klasik sabit monitor kolu veya manuel ayarlanabilir "
      "ekran tutucularindan farkli olarak, kullanicinin anlik yuz konumu ve "
      "yuz boyutu degisimine gore tasiyiciyi otonom olarak duzelten bir "
      "prototip uretmeyi hedeflemektedir. Bu yonuyle proje ergonomi "
      "rehberlerindeki tavsiyeleri sabit bir kullanici poziyonu varsayim "
      "altinda degil, kullanicinin dinamik kullanim pozuna gore otomatik "
      "olarak takip eder.")

    H2(doc, "2.2. Gercek Zamanli Bilgisayarli Goru ve OpenCV")
    P(doc,
      "Bradski (2000) tarafindan tanitilan OpenCV; akademik ve endustriyel "
      "bilgisayarli goru uygulamalarinda yaygin olarak kullanilan acik "
      "kaynakli bir kutuphanedir. Bu calismada OpenCV; telefon IP kamerasinin "
      "video akisinin "
      "alinmasi, karelerin islenmesi, MediaPipe modeline aktarilmasi ve "
      "goruntu tabanli kontrol dongusunun gercek zamanli calismasi icin "
      "temel altyapi olarak kullanilmistir. Goruntu isleme yalnizca "
      "algilama amacli degil, ayni zamanda kontrol dongusunun girdi "
      "kaynagidir. Bu nedenle kare isleme hizi, gecikme ve goruntu kaybi "
      "robot davranisi acisindan dogrudan etkilidir.")

    H2(doc, "2.3. Yuz Algilama: Viola-Jones'tan MediaPipe'a")
    P(doc,
      "Yuz algilama literaturunde klasik yontemlerden derin ogrenme tabanli "
      "yontemlere belirgin bir gelisim yasanmistir. Viola ve Jones (2001), "
      "Haar benzeri ozellikler, integral goruntu ve cascade siniflandirici "
      "kullanan gercek zamanli nesne algilama yontemini onermistir. Bu "
      "yaklasim dusuk hesaplama maliyeti ile uzun sure yaygin sekilde "
      "kullanilmis; ancak isik, yuz acisi ve karmasik arka plan gibi "
      "durumlarda modern derin ogrenme tabanli yontemlere gore sinirli "
      "kalmistir.")
    P(doc,
      "Modern yuz algilama sistemleri tek asamali derin sinir aglari ve "
      "mobil cihazlarda calisabilen hafif modellere yonelmistir. Bazarevsky "
      "vd. (2019) tarafindan onerilen BlazeFace, mobil GPU'larda cok dusuk "
      "gecikmeyle yuz algilama saglamak icin tasarlanmis hafif bir yuz "
      "algilayicidir. Google AI Edge (ts.) tarafindan MediaPipe Solutions "
      "kapsaminda sunulan Face Detector gorevi ise kapsayicilar haline "
      "getirilmis bir Python arayuzu olarak kullanilmaktadir. Bu calismada "
      "MediaPipe Face "
      "Detector tercih edilmistir; hazir model, dusuk gelistirme maliyeti, "
      "gercek zamanli calisma ve yuz kutusu / merkez bilgilerinin dogrudan "
      "kontrol algoritmasina aktarilabilmesi nedeniyle uygundur. Burada "
      "vurgulanmasi gereken bir nokta sudur: Bu proje yuz tanima degil, yuz "
      "algilama ve takip projesidir. Sistem kullanicinin kimligini "
      "belirlemeyi hedeflemez; yalnizca goruntu icindeki yuzun konumunu ve "
      "boyutunu izler.")
    P(doc,
      "Lugaresi vd. (2019), MediaPipe'in bir algilama pipeline framework'u "
      "olarak gelistirildigini ve model cikarimi, medya isleme, performans "
      "olcumu gibi bilesenleri yeniden kullanilabilir bir yapiya getirdigini "
      "belirtmektedir. Bu mimari yapi, RobotKOL gibi prototip sistemlerde "
      "hizli deneme ve farkli kamera kaynagi destegi acisindan avantajlidir.")

    H2(doc, "2.4. Tek Kamera ile Goreli Uzaklik Tahmini")
    P(doc,
      "Bu projede ToF mesafe sensoru veya stereo kamera sistemi "
      "bulunmadigindan kullanicinin uzakligi metrik bir mesafe olarak "
      "olculmemektedir. Bunun yerine yuzun goruntude kapladigi yukseklik "
      "orani kullanilarak goreli bir yaklasma/uzaklasma bilgisi cikarilir. "
      "Yuz kutusu kucuk gorunuyorsa kullanicinin uzaklasmis oldugu, buyuk "
      "gorunuyorsa yaklasmis oldugu varsayilir. Bu yaklasim metrik mesafe "
      "yerine goruntu tabanli olcek bilgisine dayanir.")
    P(doc,
      "Yaklasimin sinirliligi; kisilere gore yuz boyutu farkliligi, kameraya "
      "yaklasirken bas acisinin degismesi, kismi kapanma ve lens "
      "perspektifi gibi etkenlerden kaynaklanir. Bu nedenle tezde bu kontrol "
      "yapisi tutarli bir akademik dille goreli uzaklik kontrolu olarak "
      "adlandirilmistir; gercek mesafe sensoru kullaniliyor gibi bir iddia "
      "olusmamasi icin terminoloji ozellikle ayri tutulmustur.")

    H2(doc, "2.5. Goruntu Tabanli Servo Kontrol")
    P(doc,
      "Hutchinson, Hager ve Corke (1996) tarafindan derlenen goruntu tabanli "
      "servo kontrol (Image-Based Visual Servoing, IBVS), goruntu "
      "sensorundan elde edilen geri besleme ile robot hareketinin "
      "kontrolune yonelik klasik bir yaklasimdir. IBVS'de robotun hedef "
      "pozisyonu mutlaka 3B koordinat olarak hesaplanmaz; bunun yerine "
      "goruntu uzerindeki hata degiskenleri dogrudan kontrol girdisi "
      "olabilir.")
    P(doc,
      "RobotKOL bu yaklasimi su hata degiskenleri ile uygular:")
    BULLET(doc, [
        "Yatay hata: yuz merkezi x koordinati ile hedef x koordinati farki.",
        "Dikey hata: yuz merkezi y koordinati ile hedef y koordinati farki.",
        "Olcek hatasi: yuz kutusu yukseklik orani ile hedef yuz orani farki.",
    ])
    P(doc,
      "Bu calismada uygulanan kontrol, klasik IBVS literaturunde tanimlanan "
      "tam goruntu Jacobian'i ve kamera modeli tabanli formal yaklasimin bir "
      "uygulamasi degildir; goruntu duzlemindeki hata vektorunu (e_x, e_y, "
      "e_h) eklem uzayinda kucuk artimsal hedeflere ceviren sezgisel bir "
      "varianttir. Bu nedenle metin boyunca terim 'IBVS benzeri goruntu "
      "geri beslemeli artimsal kontrol' olarak kullanilmis; sistemin "
      "klasik IBVS denklemlerine birebir uydugu iddia edilmemistir. Bu "
      "tercih; tam ters kinematik cozumu, kamera kalibrasyonu ve hedef "
      "nesne mesafesinin bilinmesini gerektirmeyen, prototip asamasi icin "
      "daha guvenli ve uygulanabilir bir model olusturur. Sistemin amaci "
      "belirli bir nesneyi hassas koordinatta yakalamak degil, telefon/ekran "
      "tasiyiciyi kullanicinin yuzune gore uygun kadrajda tutmaktir; bu "
      "amac yaklasimla ortusmektedir.")

    H2(doc, "2.6. Pan-Tilt ve Yuz Takip Sistemleri")
    P(doc,
      "Literaturde yuz takibi cogu kez pan-tilt kamera platformlari "
      "uzerinden calisilmaktadir. Bu sistemlerde kamera, tespit edilen yuzu "
      "goruntu merkezinde tutmak amaciyla yatay ve dikey eksenlerde hareket "
      "eder. Doloiu vd. (2025), son donem calismalarda derin ogrenme tabanli "
      "yuz algilayicilar ile PID denetleyicilerin birlestirildigi pan-tilt "
      "sistemleri raporlamistir.")
    P(doc,
      "RobotKOL bu sistemlere benzer sekilde bir goruntu merkezleme "
      "problemini cozer; ancak yalnizca kamerayi dondurmez. Robot kolun "
      "ucunda kamera ile birlikte ekran tasiyici aparat da yer aldigindan, "
      "ayni hareket kullaniciya bakan ekranin konumunu da degistirir. Bu "
      "fark calismayi aktif kamera tabanli takip sisteminden ayirir; sistem "
      "tezde aktif kamera projesi degil, kamera tabanli otonom ekran "
      "konumlandirma projesi olarak tanimlanmaktadir.")

    H2(doc, "2.7. Robot Kol Donanimi ve Gercek Zamanli Alt Kontrol")
    P(doc,
      "RobotKOL'da yuksek seviye goruntu isleme ve karar verme PC uzerinde, "
      "gercek zamanli motor kontrolu ise Teensy 4.0 uzerinde yurutulmektedir. "
      "Bu mimari, robotik sistemlerde yaygin bir karardir: bilgisayarli goru "
      "yuksek islemci kaynagi isterken, step motor surme dongusu deterministik "
      "zamanlama gerektirir.")
    P(doc,
      "PJRC (ts.) tarafindan gelistirilen Teensy 4.0; yuksek hizli "
      "mikrodenetleyici yapisi nedeniyle STEP/DIR sinyali, servo PWM "
      "kontrolu ve seri haberlesme gibi gercek zamanli gorevler icin "
      "uygundur. Analog Devices (ts.) belgelerinde tanimlanan TMC2209 "
      "silent stepper surucusu; iki fazli step motorlar icin mikro "
      "adimlama, UART ile yapilandirma, sessiz calisma modlari ve akim "
      "sinirlama ozellikleri sunmaktadir. Bu ozellikler dusuk hizli ancak "
      "hassas konumlandirma gerektiren masaustu robot kollarda tercih "
      "sebebidir.")
    P(doc,
      "Eklem pozisyon dogrulamasi icin AS5600 manyetik aci sensoru "
      "kullanilmistir. ams OSRAM (ts.) tarafindan uretilen AS5600, 12 bit "
      "cozunurluklu temassiz mutlak aci olcumu saglar ve I2C arayuzuyle "
      "okunabilir. Dort AS5600 ayni sabit I2C adresini paylastigi icin "
      "NXP Semiconductors (ts.) urunu olan PCA9548A cok kanalli I2C "
      "anahtari kullanilarak sekiz ayri downstream kanal araciligi ile "
      "farkli sensorlere erisilmistir.")

    H2(doc, "2.8. Encoder Kalibrasyonu ve Boot-Once Homing")
    P(doc,
      "AS5600 mutlak aci sensoru yalnizca 0 ila 360 derece araliginda motor "
      "safti acisini olcer. RobotKOL'da motor safti ile eklem arasinda "
      "28.4:1 oraninda planet redüktör bulunmaktadir; bu durumda motor safti "
      "tek bir tam tur attiginda eklem yalnizca yaklasik 12.7 derece doner. "
      "Sonuc olarak AS5600 yalnizca eklem konumunun bir tam tur icindeki "
      "diliminden sorumludur; eklemin kac tam motor turu uzaklikta oldugunu "
      "bilemez. Bu sinirlilik mutlak cok-turlu konum tespitini imkansiz "
      "kilar.")
    P(doc,
      "Bu durum literatur ve uygulama pratiginde donanim limit switch'leri "
      "veya mekanik referans sweep'leri ile cozulebilir. Bu calismada "
      "donanim eklemesi olmadan kullanilan yontem boot-once homing'dir: "
      "Robot dik referans pozdayken yapilan kalibrasyon ile her eklem icin "
      "raw_zero degeri kaydedilir; firmware boot sirasinda her encoder bir "
      "kez okunarak set_pos komutu ile step counter'a aktarilir. Hareket "
      "sirasinda encoder surekli okunmaz; bunun yerine eklem konumu step "
      "counter uzerinden takip edilir. Bu yaklasim, I2C kilitlenmesi veya "
      "gecikmesi nedeniyle step motor dongusunun bozulma riskini ortadan "
      "kaldirir.")

    H2(doc, "2.9. Literaturdeki Bosluk ve RobotKOL'un Konumu")
    P(doc,
      "Yuz takipli pan-tilt kamera sistemleri, robotik visual servoing "
      "calismalari ve ergonomik monitor konumlandirma rehberleri literaturde "
      "ayri ayri yer almaktadir. Buna karsin; dusuk maliyetli bir masaustu "
      "robot kolun, telefonun IP kameradan alinan yuz bilgisiyle "
      "ekran/telefon tasiyiciyi kullaniciya gore otonom olarak konumlandirmasi "
      "daha ozel ve uygulamali bir kesisim olusturmaktadir.")
    P(doc,
      "RobotKOL projesinin literatur acisindan ozgun katkilari sunlardir:")
    NUMBER(doc, [
        "Dusuk maliyetli NEMA17 + TMC2209 + Teensy tabanli robot kol "
        "donanimi ile kamera tabanli otonom ekran konumlandirma hedeflenmistir.",
        "Sistem kimlik tanima yapmadan yalnizca yuz konumu ve yuz boyutu "
        "oranini kullanarak gizlilik acisindan daha sinirli bir algilama "
        "modeli sunar.",
        "Metrik uzaklik sensoru olmadan tek kameralar uzerinden goruntu "
        "olcegine dayali goreli uzaklik geri beslemesi alinmistir.",
        "Robot hareketi dogrudan buyuk hedef pozisyonlarla degil, kucuk "
        "artimsal komutlarla ve yuz-kayip / dur durumlariyla "
        "sinirlandirilmistir.",
        "PC tabanli goruntu isleme ile Teensy tabanli gercek zamanli motor "
        "kontrolu birbirinden ayrilarak uygulanabilir prototip mimarisi "
        "olusturulmustur.",
    ])

    # =========================================================== #
    # 3. MATERYAL VE YONTEM                                        #
    # =========================================================== #
    H1(doc, "3. MATERYAL VE YONTEM")

    H2(doc, "3.1. Sistem Genel Mimarisi")
    P(doc,
      "Sistem; goruntu tuketen ve yuksek seviye karar veren PC tarafi ile "
      "deterministik step motor surme islemi yapan Teensy 4.0 firmware'i "
      "olmak uzere iki katmanli bir mimari uzerine kurulmustur. Bu iki katman "
      "USB-Serial uzerinden satir bazli JSON komut ve telemetri protokolu "
      "ile haberlesir. Yaygin endustriyel robotik sistemlerde tercih edilen "
      "bu bolusum, bilgisayarli goru ile gercek zamanli motor donguleri "
      "arasindaki yuk farkini yonetmek icin uygundur. Sistemin uc seviye "
      "akisi su sekildedir:")
    CODE(doc,
"""Telefon (IP Webcam) -- HTTP MJPEG --> PC (Python+OpenCV)
PC: MediaPipe Face Detector --> yuz merkezi + yuz boyutu
PC: hata vektoru (e_x, e_y, e_h) --> kucuk artimsal eklem komutu (move_deg)
PC --USB Serial JSON--> Teensy 4.0
Teensy: AccelStepper STEP/DIR --> TMC2209 --> NEMA17 (J1..J4) + Servo (S1)
Teensy: AS5600 (boot once) --> PCA9548A --> PC tarafindan referans hizalama
Teensy --USB Serial JSON--> PC (telemetri: joint_deg, enc_deg, en, parked, ...)""")
    FIG(doc, "rapor_sekiller/sekil1_sistem_mimarisi.png",
        "Sekil 1. RobotKOL sistem mimarisi - blok diyagrami. Goruntu isleme "
        "PC tarafinda, deterministik motor surme Teensy tarafinda; iki katman "
        "USB-Serial JSON ile haberlesir.")

    H2(doc, "3.2. Mekanik Tasarim ve Eklem Yapisi")
    P(doc,
      "Robot kol; dik referans pozda taban kucuk kare bir gobekten cikarak "
      "yukari uzanan dort eklemli bir kol mimarisindedir. Eklem ve hareket "
      "yonleri Tablo 1'de ozetlenmistir.")
    TABLE(doc,
          ["Eklem", "Tur", "Eksen", "Kullanim"],
          [
              ["J1", "Stepper", "+Z (yaw)", "Taban donus, yuze yatay takip"],
              ["J2", "Stepper", "-X (pitch)", "Omuz, arkaya yatma / dik konum"],
              ["J3", "Stepper", "+X (pitch)", "Dirsek, ofset/uzaklik yardimcisi"],
              ["J4", "Stepper", "-X (pitch)", "Bilek, dikey yuz takibi"],
              ["S1", "Servo (MG996R)", "+Z (yaw)", "Bilek yaw fine tuning"],
              ["S2", "Servo (MG996R)", "+Y (roll)", "Tepsi roll (devre disi)"],
          ],
          "Tablo 1. RobotKOL eklem yapisi ve gorevleri.")
    P(doc,
      "Eklem dizilimindeki yon degisikligi (J2 -X, J3 +X, J4 -X) tasarimda "
      "bilincli sekilde tercih edilmistir. Bu zigzag dizilim, vektor-link "
      "ileri kinematik modelinin tutarliligi ve simulasyon araclari ile "
      "kontrol algoritmasinin senkron tutulabilmesi acisindan "
      "kolaylastiricidir.")
    FIG(doc, "rapor_sekiller/sekil3_eklem_zinciri.png",
        "Sekil 2. RobotKOL mekanik eklem zinciri - sifir poz. Zigzag eksen "
        "dizilimi (J1 +Z, J2 -X, J3 +X, J4 -X, S1 +Z) vektor-link FK modelini "
        "tutarli kilar. Tepsi uzerinde tasinan telefon hem yuk hem kamera "
        "kaynagidir.",
        width_cm=11.0)

    H2(doc, "3.3. Donanim Bilesenleri")
    TABLE(doc,
          ["Bilesen", "Adet", "Aciklama"],
          [
              ["Teensy 4.0", "1", "Ana mikrodenetleyici, USB-Serial JSON"],
              ["NEMA17 step motor", "4", "1.8 derece, 16 microstep"],
              ["TMC2209 surucusu", "4", "STEP/DIR + UART, akim sinirlama"],
              ["28.4:1 Planet redüktör", "4", "Her stepper sonrasinda"],
              ["AS5600 manyetik enc.", "4", "Gearbox onunde I2C 0x36"],
              ["PCA9548A I2C anahtari", "1", "Kanallar 1,2,4,6 -> AS5600"],
              ["MG996R servo", "2", "S1 aktif, S2 yazilim disi"],
              ["12V guc kaynagi", "1", "Motor rail"],
              ["3.3V Teensy reg.", "1", "Encoder ve mantik raili"],
              ["Telefon (IP Webcam)", "1", "On kamera MJPEG /video"],
          ],
          "Tablo 2. Donanim bilesenleri ve gorevleri.")

    P(doc,
      "Mekanik tasarimda en kritik yuk J2 (omuz) ve J3 (dirsek) "
      "eklemlerinde olusur. Telefon ve tasiyici plakanin toplam kutlesi "
      "yaklasik m = 0.35 kg kabul edilmis; en kotu yatay moment kolu L "
      "icin statik moment τ = m·g·L bagintisiyla hesaplanmistir. "
      "Bu hesap ayrintili dinamik model degil, prototip limitlerinin neden "
      "dar tutuldugunu gosteren muhendislik on kontroludur.")
    TABLE(doc,
          ["Eklem", "m (kg)", "L (m)", "τ statik (N·m)",
           "Tahmini reduktor cikis (N·m)", "Yorum"],
          [
              ["J1", "0.35", "0.04", "0.14", "~7.5", "Yaw yuku dusuk"],
              ["J2", "0.35", "0.36", "1.24", "~7.5", "En kritik eklem"],
              ["J3", "0.35", "0.18", "0.62", "~7.5", "J2'ye gore daha rahat"],
              ["J4", "0.35", "0.08", "0.27", "~7.5", "Bilek telafisi"],
          ],
          "Tablo 2a. J1-J4 eklemleri icin yaklasik statik tork "
          "degerlendirmesi.")
    P(doc,
      "Tablo 3'te verilen tork degerleri, prototipin eklem limitlerinin "
      "neden konservatif secildigini aciklamak amaciyla yapilan yaklasik "
      "statik moment degerlendirmesidir. Hesapta telefon ve tasiyici "
      "plakanin toplam kutlesi yaklasik 0.35 kg kabul edilmis ve en kotu "
      "durum moment kolu uzerinden τ = m·g·L bagintisi kullanilmistir. "
      "Reduktor cikis torku yaklasik bir on kabul olarak verilmistir; "
      "kesin yuk kapasitesi beyani icin motor nominal torku, TMC2209 akim "
      "siniri, reduktor verimi, surtunme, ivmelenme momenti ve guvenlik "
      "katsayisi ayrica olculmelidir.")
    TABLE(doc,
          ["Rail", "Voltaj", "Tuketici", "Tahmini tepe akim", "Not"],
          [
              ["Motor", "12-15 V", "4x TMC2209 + NEMA17", "~6 A", "Buck girisi 10 V altinda sorunlu"],
              ["Servo", "5 V", "S1 aktif, S2 disabled", "~0.5 A", "S1 yavas hareket"],
              ["Mantik", "5 V USB", "Teensy 4.0", "~0.2 A", "PC USB"],
              ["Sensor", "3.3 V", "4x AS5600 + PCA9548A", "<0.05 A", "Boot-once okuma"],
          ],
          "Tablo 2b. Guc dagitimi ve kritik besleme notlari.")
    TABLE(doc,
          ["Bilesen", "Adet", "Yaklasik birim fiyat (TL)", "Toplam (TL)"],
          [
              ["NEMA17 step motor", "4", "250", "1000"],
              ["TMC2209 surucu", "4", "90", "360"],
              ["28.4:1 planet reduktor", "4", "200", "800"],
              ["Teensy 4.0", "1", "500", "500"],
              ["AS5600 encoder", "4", "50", "200"],
              ["PCA9548A I2C mux", "1", "100", "100"],
              ["MG996R servo", "2", "80", "160"],
              ["Guc kaynagi, kablo, mekanik", "—", "—", "~1100"],
              ["Toplam", "—", "—", "~4220"],
          ],
          "Tablo 2c. Dusuk maliyetli prototip icin yaklasik maliyet tablosu.")

    H2(doc, "3.4. Teensy Firmware: Komut ve Telemetri")
    P(doc,
      "Teensy firmware'i; AccelStepper kutuphanesiyle dort step motor "
      "icin STEP/DIR sinyali uretir; TMC2209 surucusunu Serial2 uzerinden "
      "TMCStepper kutuphanesi ile yapilandirir; iki adet MG996R servoyu "
      "Servo kutuphanesi ile surer; AS5600 sensorlerini Wire (I2C) "
      "uzerinden PCA9548A kanal secimi ile okur; ArduinoJson ile satir "
      "tabanli JSON komut alir ve telemetri gonderir. Sistemin desteklenen "
      "ana komutlari sunlardir:")
    BULLET(doc, [
        "ping: bagliligin dogrulanmasi.",
        "en: motor enable / disable (on=0/1).",
        "move_deg: dort eklemin yeni hedef acilarini gonderir.",
        "set_pos: stepper konumlarini PC'den gelen joint_deg ile hizalar "
        "(boot-once homing icin kritik).",
        "park: tum eklemleri dik konuma kademeli gonderir.",
        "stop / soft_stop: hareketi durdurur.",
        "enc_snapshot / enc_scan: encoder durumunu manuel dogrular.",
        "battery_config / battery_status: bu prototipte donanim seviyesinde "
        "voltaj bolucu lehimlenmedigi icin yalnizca yazilim altyapisi olarak "
        "korunmustur. Bir voltaj bolucu Teensy A0 pinine eklendiginde "
        "uyari/auto-park esikleri runtime'da yapilandirilabilir; gerekli "
        "firmware mantigi (warn/critical/shutdown kademe, auto-park "
        "tetigi) zaten hazirdir.",
    ])
    P(doc,
      "Telemetri JSON; her 20 Hz yayinlanir ve su alanlari icerir: joint_deg, "
      "target_deg, enc_deg, pos_steps, en, moving, parked, battery_v, "
      "servo_deg, servo_attached. Bu yapinin amaci PC tarafinin kontrol "
      "dongusunun her tickinde firmware durumunu degerlendirebilmesidir.")
    P(doc,
      "Firmware acilis sirasinda defensif bir baslatma yapar: her TMC2209 "
      "icin version() okunur; eger 0 veya 0xFF dondu ise (motor gucu yoksa) "
      "ilgili eksen icin TMC yapilandirmasi atlanir ve sistem yine de "
      "USB-Serial komut alabilir hale gelir. Bu davranis, motor gucu "
      "olmadan da PC tarafi yazilim testlerinin yapilabilmesini saglar.")

    H2(doc, "3.5. PC Tarafi Yazilim Yigini")
    BULLET(doc, [
        "Python 3, opencv-python: video akisinin alinmasi ve isleme.",
        "mediapipe: MediaPipe Face Detector ile yuz tespiti.",
        "pyserial: Teensy ile satir tabanli JSON haberlesme.",
        "Flask (web dashboard), built-in http.server (safety_dashboard).",
        "numpy: ileri kinematik vektor hesaplari (vector-link).",
    ])
    P(doc,
      "Kod tabani mevcut surumde pc_host/ altinda uc ana parcaya ayrilmistir: "
      "pc_host/core/ algilama, haberlesme, encoder ve kinematik cekirdeklerini; "
      "pc_host/apps/ kullanici tarafindan calistirilan otonom takip, dashboard "
      "ve manuel kontrol betiklerini; pc_host/config/ ise telefon IP kamera, "
      "Teensy ve encoder kalibrasyon ayarlarini icerir.")
    TABLE(doc,
          ["Modul", "Gorev"],
          [
              ["pc_host/core/perception/face_tracker.py", "Yuz kutusu -> hata ve intent uretimi"],
              ["pc_host/core/perception/mediapipe_detector.py", "MediaPipe Tasks BlazeFace sarmalayici"],
              ["pc_host/core/comm/teensy_link.py", "USB-Serial JSON istek/yanit katmani"],
              ["pc_host/core/encoder.py", "Boot-once homing ve raw_zero hesabi"],
              ["pc_host/core/kinematics/forward.py", "Vektor-link ileri kinematik yardimcilari"],
              ["pc_host/apps/face_tracking_demo.py", "Otonom yuz takibi ana uygulamasi"],
              ["pc_host/apps/safety_dashboard.py", "Yerel HTTP dashboard ve guvenlik arayuzu"],
              ["pc_host/apps/manual_xbox.py", "Xbox tabanli manuel kontrol"],
          ],
          "Tablo 2d. PC host yazilim modulleri.")
    TABLE(doc,
          ["Bilesen", "Surum / profil", "Kullanim"],
          [
              ["Python", "3.12", "PC host runtime"],
              ["OpenCV / opencv-contrib-python", "4.13.0.92", "IP kamera akisi ve frame isleme"],
              ["MediaPipe", "0.10.35", "BlazeFace yuz tespiti"],
              ["pyserial", "3.5", "Teensy USB-Serial JSON"],
              ["Pillow / python-docx", "12.2 / 1.x", "Rapor gorsel/DOCX uretimi"],
              ["ArduinoJson / AccelStepper / TMCStepper", "7.x / 1.6 / 0.7+", "Teensy firmware"],
          ],
          "Tablo 2e. Yazilim ve kutuphane surumleri.")

    H2(doc, "3.6. Kontrol Algoritmasi: Pan-Tilt-Reach Modu")
    P(doc,
      "Sistemde uc kontrol modu tasarlanmistir:")
    BULLET(doc, [
        "yaw_only: yalnizca J1 yatay yuz takibi yapar; bu mod en kucuk "
        "hareket alanli baslangic testi icindir.",
        "follow_xy_size: J1 yatay, J2 dikey ve J3 mesafe kontroluyle birlikte "
        "calisir. Eklem yuk dengesi gozetilmeden uygulanmistir.",
        "pan_tilt_reach: bu calismanin onerdigi son mod. J1 yatay yuz takibi, "
        "J4 dikey yuz takibi, J2 ve J3 birlikte mesafe takibi yapar.",
    ])

    H3(doc, "3.6.1. Hata Degiskenleri ve Intent Hesabi")
    P(doc,
      "Bolum 2.5'te tanimlandigi gibi RobotKOL'un kontrol kanunu, klasik "
      "Image-Based Visual Servoing (IBVS) yaklasimindan esinlenen, fakat "
      "goruntu Jacobian'i veya 3B hedef pozu kullanmayan sezgisel bir "
      "varianttir. Goruntu duzleminde olculen yuz konumu ve yuz boyutu "
      "dogrudan eklem uzayindaki kucuk artimsal hedeflere donusturulur. "
      "Karenin x ekseni saga, y ekseni asagi yonelmek uzere her tick t icin "
      "ana degiskenler asagidaki gibi tanimlanir:")
    CODE(doc,
"""# Olculen yuz buyuklukleri (her kareden):
#   x_face, y_face  : yuz kutusu merkezinin normalize edilmis konumu  [0, 1]
#   h_face          : yuz kutusunun yukseklik orani (kare yuksekligine)
#
# Hedef referans degerleri (config'ten):
#   x_ref           : istenen merkez x (varsayilan 0.5)
#   y_ref           : istenen merkez y (varsayilan 0.42)
#   h_ref           : istenen yuz buyuklugu orani (varsayilan 0.28)

e_x = x_face - x_ref          # yatay hata, (+) yuz sagda
e_y = y_face - y_ref          # dikey hata, (+) yuz hedef hattin altinda
e_h = h_face - h_ref          # olcek hatasi, (+) yuz buyuk -> yakin

# Deadband: kucuk hatalari yutarak motor titremesini ve
# Teensy'ye gereksiz move_deg komutu gondermesini onler.
e_x = 0 if abs(e_x) < db_x else e_x      # db_x = 0.03
e_y = 0 if abs(e_y) < db_y else e_y      # db_y = 0.03
e_h = 0 if abs(e_h) < db_h else e_h      # db_h = 0.02

# Normalize edilmis intent'ler (clamp [-1, +1]).
# k_* kazanclari yumusak takip icin 1 / hedef alandan turetilir.
yaw_intent      = clamp(k_x  *  e_x, -1.0, +1.0)
vertical_intent = clamp(k_y  *  e_y, -1.0, +1.0)
distance_intent = clamp(k_h  * -e_h, -1.0, +1.0)   # buyuk yuz -> uzaklas""")
    P(doc,
      "Yukaridaki intent'ler birim arali, gosterimli ve fiziksel yorumu "
      "anlasilir buyukluklerdir. yaw_intent = +1 yuzun goruntude tam sag "
      "kenarda gozlemlendigini, distance_intent = -1 yuzun hedeflenen "
      "buyukluk oraninin uzerinde olmasi (cok yakin) durumunu ifade eder. "
      "Bu tasarim hem testlerde insan tarafindan okunabilir dashboard "
      "telemetrisi saglar hem de farkli kamera cozunurluklerinde yeniden "
      "ayar gerektirmez.")
    FIG(doc, "rapor_sekiller/sekil5_hata_vektoru.png",
        "Sekil 3. Goruntu duzleminde hata vektoru. Hedef referans (yesil) "
        "ve olculen yuz (mavi) arasindaki yatay/dikey/olcek farklari "
        "(e_x, e_y, e_h) kucuk artimsal intent'lere donusturulur.",
        width_cm=12.0)

    H3(doc, "3.6.2. Intent -> Eklem Hedefi Donusumu (Pan-Tilt-Reach)")
    P(doc,
      "Intent'ler eklem uzayina dogrudan kucuk artimsal hedefler olarak "
      "cevrilir. Once her eklem icin ozel adim buyuklugu (step_deg) ve yon "
      "isareti (sign) ile bir delta uretilir; sonra mevcut hedef bu delta ile "
      "guncellenip joint_limits_deg araliginda clamp edilir. Final prototipte "
      "goreli yaklasma/uzaklasma davranisi J2 ve J3'un ayni kontrol "
      "cevriminde dusuk adim buyuklukleriyle birlikte hareket ettirilmesiyle "
      "saglanmistir. Onceki denemelerde faz tabanli J2/J3 mantigi "
      "degerlendirilmis, ancak son uygulamada hareketi daha yumusak dagitmak "
      "icin birlikte artimsal model tercih edilmistir. Wrist leveling alt "
      "sistemi ise J2/J3 hareketinin tepsi egimine yaptigi etkiyi J4 "
      "uzerinden telafi eder. Pseudocode su sekildedir:")
    CODE(doc,
"""# 1) YATAY/DIKEY: dogrudan oransal artimsal
d_j1 =  yaw_intent      * j1_step * j1_sign        # J1 taban yaw
d_j4 =  vertical_intent * j4_step * j4_sign        # J4 bilek pitch

# 2) MESAFE: final prototipte J2 + J3 birlikte kucuk adim
d_j2 = distance_intent * j2_step * j2_sign
d_j3 = distance_intent * j3_step * j3_sign

# 3) WRIST LEVELING: tepsi egimini koru
if wrist_leveling_enabled and (d_j2 or d_j3):
    d_j4 += -(c_j2 * d_j2 + c_j3 * d_j3)   # c_j2=0.5, c_j3=1.0

# 4) Eklem hedeflerini guncelle + soft limit clamp
for k in (1, 2, 3, 4):
    q_target[k] = clamp(q_target[k] + d_jk[k],
                        q_min[k], q_max[k])

# 5) Saturasyon sonrasi tek tek move_deg JSON komutu Teensy'ye gider
send_json({"cmd": "move_deg",
           "j":   q_target,
           "v":   speed_deg_s,
           "a":   accel_deg_s2})""")

    H3(doc, "3.6.3. Kayip Yuz, Filtreleme ve Komut Sikligi")
    P(doc,
      "Yuz tek bir karede algilanamazsa son intent'ler hemen sifirlanmaz; "
      "lost_hold_ms (varsayilan 1500 ms) suresince son hedef tutulur. Bu "
      "sure boyunca yuz tekrar gorunurse takip kesintisiz devam eder. "
      "Sure aşildiginda intent'ler sifirlanir, durum LOST'a gecer ve "
      "robot mevcut hedefte hareketsiz kalir. lost_timeout_ms (varsayilan "
      "5000 ms) gectikten sonra demo, otonom modu konservatif sekilde "
      "askiya alir.")
    P(doc,
      "Kare basina yuz merkezi ve yuz boyutu, EMA (uslu hareketli ortalama) "
      "ile filtrelenir (center_ema_alpha=0.35, size_ema_alpha=0.25). Bu "
      "filtreleme, MediaPipe'in tek karede ortaya cikan kucuk algilama "
      "salinimlarinin robot eklem hedeflerine yansimasini onler. Kontrol "
      "cikti hizi varsayilan olarak 10 Hz olarak ayarlanmistir; her tick'te "
      "yeni move_deg JSON komutu Teensy'ye yollanir. Teensy tarafinda "
      "AccelStepper yumusak ivmelenme profili ile bu hedeflere ulasir. Bu "
      "sayede yuz hareketleri sirasinda ani hizlanma olusmaz ve motor "
      "zorlanmasi azalir.")

    H2(doc, "3.7. Encoder Boot-Once Homing")
    P(doc,
      "Boot-once homing su asamalardan olusur:")
    NUMBER(doc, [
        "Robot dik referans pozisyona getirilir ve Teensy resetlenir.",
        "Teensy boot sirasinda her AS5600 sensorunu bir kez okur ve telemetri "
        "icerisinde enc_deg alani ile yayinlar.",
        "PC uzerinde calisan cal_zero_park.py betigi 2.5 saniyelik bir "
        "pencerede enc_deg ortalamasini alir ve bu degeri "
        "encoder_calibration.json icerisinde raw_zero_deg olarak saklar.",
        "Sonraki acilis veya demo basinda PC, telemetri enc_deg degeri ile "
        "kayitli raw_zero_deg arasindaki farki gearbox oranina bolerek mevcut "
        "joint acisini hesaplar.",
        "Hesaplanan joint acilari set_pos komutu ile firmware'e gonderilir. "
        "Firmware stepper konumlarini bu degerlerle hizalar.",
        "Bu noktadan sonra hareket yalnizca step counter ile takip edilir; "
        "encoder donguye girmez. Bu sayede I2C kilitlenmesinin step motor "
        "dongusune sicrama ihtimali ortadan kalkar.",
    ])
    P(doc,
      "Bu yaklasimin sinirliligi; eklem konumunun yalnizca referans poza "
      "yakin acilislarda dogrulanabilmesidir. Robot referans pozdan +/- 6 "
      "dereceden fazla uzakta acilirsa AS5600 tek-turlu yapisi nedeniyle "
      "hesaplanan joint acisi yanlis olabilir. Bu durum bilincli olarak "
      "kabul edilmis ve kullanicidan acilis pozunda makul kabaca "
      "hizalama beklenmistir.")
    FIG(doc, "rapor_sekiller/sekil4_boot_once_homing.png",
        "Sekil 4. Encoder boot-once homing veri akisi. PC adimlari "
        "kalibrasyonu kayit altina alir; Teensy adimlari yalnizca boot "
        "sirasinda bir kez encoder okur ve sonrasinda I2C bus serbest "
        "kalir.")

    H2(doc, "3.8. Guvenlik Katmanlari")
    P(doc,
      "Sistemin operatorun yakin calisma alaninda kullanilmasi nedeniyle "
      "guvenlik prototipte birden cok yazilim katmaniyla ele alinmistir. "
      "Vurgulanmasi gereken nokta sudur: bu prototipte donanim seviyesinde "
      "fiziksel bir acil durdurma rolesi veya kesici bulunmamaktadir; "
      "rapor boyunca 'acil durdurma' veya 'E-STOP' olarak gecen tum "
      "ifadeler yazilimsal bir durdurma yetenegini tanimlamaktadir (PC "
      "tarafindaki dashboard'un Teensy'ye stop + en=0 komutu gondermesi). "
      "Bu nedenle prototip, kontrollu bench testleri disinda yetkili kisi "
      "denetiminde ve cikis hatti uzerinde elle erisilebilir bir guc "
      "kesici kullanilmadan calistirilmamalidir.")
    P(doc,
      "Joint limit araliklari bilincle dar tutulmustur; ozellikle J2 "
      "yalnizca arkaya yatma yonunde [-75, 0] derece, J3 kullaniciya dogru "
      "sinirli [-45, 0] derece ile tanimlanmistir. Bu araliklar mekanik tork "
      "rezervi ve agirlik merkezi gozetilerek secilmistir ve sistemin yuk "
      "altinda calisirken eklemlerin guvenli operasyon araliginda kalmasini "
      "saglar. Sistemde uygulanan yazilim guvenlik katmanlari sunlardir:")
    BULLET(doc, [
        "Per-eklem soft limit (joint_limits_deg) ile hedef acilar clamp "
        "edilir; bu sinirlar yetersizlik degil bilincli mekanik guvenlik "
        "tedbiridir.",
        "Eklem hareket esikleri kucuk artimsal hedeflerle (step_deg ~ 0.1-0.4) "
        "uygulanir.",
        "Yuz tespit edilmediginde komut hareketi durur (LOST_HOLD ve LOST "
        "durumlari).",
        "Komut watchdog: Teensy 500 ms icinde yeni komut almazsa "
        "stepper.stop() cagrir; bu 500 ms yazilim tasarim esigidir. "
        "Fiziksel durus suresi motor yukune, ivmeye ve mekanik poza bagli "
        "oldugundan ayrica olculmelidir.",
        "Kullanicinin dashboard uzerinden cagirabildigi park komutu robotu "
        "dik konuma kademeli olarak goturur.",
        "Dashboard'da 'BASLAT', 'DURDUR' ve 'YAZILIMSAL ACIL DUR' "
        "butonlari bulunur. Acil dur butonu Teensy'ye soft_stop + en=0 "
        "JSON komutlarini ardarda gonderir; bu hareket donanim seviyesinde "
        "guc kesmez, yalnizca firmware tarafinda step uretimini durdurur.",
    ])
    P(doc,
      "Donanim acisindan sistemin bilinen guvenlik bosluklari sunlardir:")
    BULLET(doc, [
        "Fiziksel E-STOP rolesi/butonu yoktur. Acil durumda kullanici "
        "donanim seviyesinde yalnizca cikis hattinin elle kesilmesi "
        "(anahtarli prizden cekme veya seri hatta konulacak sigorta/role) "
        "ile sistemi durdurabilir.",
        "Step motor sisteminde fren veya kilit mekanizmasi yoktur. Motor "
        "enable kesildiginde eklemler yer cekiminin etkisiyle dusebilir; "
        "bu nedenle bench testlerinde tasiyici tepsiye agir nesne "
        "yerlestirilmemis ve calisma araliginda kullanici robotun altinda "
        "konumlandirilmamistir.",
        "Tasiyici tepsi uzerindeki telefonu mekanik olarak tutan "
        "tutucunun cikma riski elle dogrulanmis ancak olcumlu bir titresim/"
        "darbe testine tabi tutulmamistir.",
        "Risk analizi gelistirilmis bicimde Bolum 5.2 ve Ek D (risk "
        "tablosu) altinda sunulmaktadir.",
    ])
    FIG(doc, "rapor_sekiller/sekil2_state_machine.png",
        "Sekil 5. Otonom yuz takibi kontrol durum makinesi. IDLE -> "
        "TRACKING -> LOST_HOLD -> LOST gecisleri otomatik; PARKING ve "
        "ESTOP kullanici tetigi ile.",
        width_cm=13.0)

    H2(doc, "3.9. Web Dashboard Mimarisi")
    P(doc,
      "Dashboard, Python'un built-in ThreadingHTTPServer'i uzerine kurulmus "
      "yerel bir HTTP arayuzudur (varsayilan port 8790). Dashboard'in baslica "
      "bilesenleri sunlardir:")
    BULLET(doc, [
        "Baglanti paneli: COM port seciminin yapildigi ve Teensy'ye baglanan "
        "alan.",
        "Hareket kontrolu: park, e-stop, motor enable, hold, soft stop, "
        "disable butonlari.",
        "Eksen telemetrisi: joint_deg, target_deg ve enc_deg satirlari icin "
        "canli tablo.",
        "Batarya panosu: yazilim seviyesinde tasarlanmis A0 voltaj okumasi, "
        "kademeli renkli gosterge ve auto-park esikleri icin arayuz. "
        "Prototip donaniminda voltaj bolucu fiilen lehimlenmedigi icin "
        "panel varsayilan olarak kapali baslar; donanim eklendiginde "
        "battery_config komutuyla devreye alinabilir.",
        "Otonom yuz takibi paneli: pan_tilt_reach demosunu subprocess olarak "
        "baslatip durduran BASLAT/DURDUR butonlari, state ve intent canli "
        "gostergesi, telefon kamera akisi onizlemesi, son 80 satir log akisi.",
        "Olay kaydi: kullanici tetiklemeleri ve uyari mesajlari icin deque.",
    ])
    P(doc,
      "Telefon kamera onizlemesi <img> etiketi ile MJPEG akisini gosterir. "
      "Kullanici tarafinda otomatik yeniden deneme mantigi eklenmistir: "
      "akis kopmasi durumunda 10 saniye araliklarla yeniden bagliligi "
      "dener; ek olarak kullanicinin tetikleyebildigi YENIDEN DENE butonu "
      "saglar.")
    FIG(doc, "rapor_sekiller/sekil6_dashboard_ekran.png",
        "Sekil 6. RobotKOL yerel web dashboard ekran goruntusu. Arayuz; "
        "Teensy baglantisi, telefon IP kamera URL'si, otonom baslat/durdur, "
        "guvenli park, yazilimsal E-STOP, canli durum ve log panellerini "
        "tek ekranda toplar.",
        width_cm=15.0)
    FIG(doc, "rapor_sekiller/sekil7_test_duzenegi.jpg",
        "Sekil 7. RobotKOL fiziksel bench test duzenegi. Dort NEMA17 "
        "eklemli robot kol, ustte telefon/ekran tasiyici tepsi, kablolama "
        "ve masaustu test ortami gorulmektedir.",
        width_cm=10.5)

    H2(doc, "3.10. Otonom Yasam Dongusu: Auto-Warmup, Kafa Egimi Telafisi ve Auto-Park")
    P(doc,
      "Onceki bolumlerde tanitilan pan-tilt-reach kontrol algoritmasi tek "
      "basina yeterli degildir; kullanicinin web arayuzunden tek bir BASLAT "
      "tikiyla guvenli bir otonom oturum baslatabilmesi icin demo akisina uc "
      "katman daha eklenmistir. Bu katmanlar bir otonom oturumun yasam "
      "dongusunu tarif eder: BASLAT'tan önce kademeli pozisyon alma "
      "(auto_warmup), takip sirasinda kullanicinin kafa egimini tepsiye "
      "yansitma (head_roll_to_s1) ve DURDUR sonrasinda kontrollu dik park "
      "donusu (auto_park_on_close).")

    H3(doc, "3.10.1. Auto-Warmup: Calisma Pozuna Kademeli Gecis")
    P(doc,
      "Robot dik referans pozda (J1=J2=J3=J4=0) acildiginda kamera +Z "
      "yonune (tavana) bakar ve kullanicinin yuzunu goremez. Bu durumda yuz "
      "takibinin baslayabilmesi icin önce arm'in 'calisma pozuna' "
      "getirilmesi gerekir. auto_warmup mantigi, BASLAT komutu sonrasinda "
      "Teensy ile baglanti kurulup encoder boot-once homing uygulandiktan "
      "sonra calismaya baslar. Konfigurasyonda tanimli "
      "pose_deg = [0, -35, -20, -50] hedef vektorune yavas hizla "
      "(varsayilan 2 derece/sn, ivme 4 derece/sn^2) gidilir; PC her "
      "100 ms'de bir telemetrideki joint_deg degerlerini hedefle "
      "karsilastirir ve maksimum hata 1.5 derecenin altina indiginde "
      "warmup tamamlanmis sayilir. wait_timeout_s sinirina (varsayilan "
      "20 sn) ulasilirsa demo yine de takibi baslatir ancak log'a uyari "
      "yazar. Boylece kullanicinin elle 'calisma pozuna al' adimi gerekmez; "
      "her oturum tekrarlanabilir biçimde ayni baslangictan baslar.")

    H3(doc, "3.10.2. Head Roll -> S1 Servo: Kafa Egimi Tepsi Telafisi")
    P(doc,
      "Yuz takibi sirasinda kullanicinin kafasi her zaman tam dik kalmaz; "
      "ekrana bakarken sag/sol omuza dogru hafif egilme sik karsilasilir bir "
      "durumdur. Tepside bulunan telefon/ekran sabit acida kalirsa "
      "kullanicinin kafa yatay duzlemi ile gorus duzlemi arasinda kucuk "
      "bir aci olusur ve uzun surede goz/boyun ergonomisi bozulur. Bu "
      "calismada problem, bilek yaw (servoyaw) S1 servosunun kullanicinin "
      "kafa egimine paralel donmesi ile cozulmustur. MediaPipe'in sag/sol "
      "goz keypoint'lerinden atan2(dy, dx) ile hesaplanan head_roll "
      "degeri önce roll_deadband_deg (varsayilan 1.5 derece) ile filtrelenir, "
      "sonra roll_normalize_deg (varsayilan 18 derece) ile -1..+1 araligina "
      "olceklenir. Elde edilen roll_intent dogrudan S1 hedef acisina "
      "donusturulur:")
    CODE(doc,
"""raw_target_deg = neutral_deg + roll_intent * range_deg * sign
filtered       = (1-alpha) * filtered_prev + alpha * raw_target
servo_target   = clamp(filtered, min_deg, max_deg)""")
    P(doc,
      "Varsayilan parametreler: neutral_deg = 90, range_deg = 18, sign = +1, "
      "smooth_alpha = 0.25, send_period_s = 0.18, max_step_deg = 2.5. "
      "Bu degerler PC tarafinda yaklasik 10-13 derece/sn'lik bir bilek "
      "hizini sinirlar; ek olarak Teensy firmware'inde her 1 derece icin "
      "75 ms'lik bir yumusatma rampasi uygulanir. Sonuc olarak kullanici "
      "kafasini 15 derece egse bile servo ani sicrama yapmaz, yumusak ve "
      "izlenebilir bir tepkiyle tepsi paraleline doner. Eger fiziksel "
      "kurulumda servonun donus yonu tepsi referans cercevesi ile ters "
      "geliyorsa, konfigurasyondaki sign = -1 yapilarak yon cevrilir; "
      "kodda yeniden derleme gerekmez.")

    H3(doc, "3.10.3. Auto-Park-On-Close: DURDUR Sonrasi Kontrollu Geri Donus")
    P(doc,
      "Kullanici DURDUR butonuna bastiginda demo subprocess'i SIGTERM "
      "alarak temizlik akisina girer. close() metodunun ilk adimi, "
      "konfigurasyonda auto_park_on_close.enabled = true ise robotu "
      "kademeli olarak guvenli park pozuna geri gondermektir. Varsayilan "
      "pose_deg = [0, 0, 0, 0] (firmware'deki PARK_DEG ile uyumlu dik "
      "park), hiz 3 derece/sn ve ivme 6 derece/sn^2 olarak ayarlanmistir. "
      "Ayrica S1 servosu da neutral_deg = 90 degerine geri gonderilir, "
      "boylece tepsi mekanik olarak tarafsiz konumda durur. Park hedefine "
      "ulasildiginda veya wait_timeout_s sinirinda (varsayilan 12 sn) "
      "shutdown davranisi uygulanir: konfigurasyondaki shutdown ayarina "
      "gore ya soft_stop + hold (motorlar tutar) ya da stop + en=0 "
      "(motorlar serbest birakilir) komutu gonderilir. Bu sayede "
      "DURDUR'a basildiktan sonra robot duvardaki saat gibi rastgele bir "
      "pozisyonda kalmaz, her seferinde ayni guvenli baslangic poze "
      "donmus halde sonraki oturuma hazirlanir.")
    P(doc,
      "Uc katmanin birlikte calismasi su senaryoyu tarif eder: kullanici "
      "panele girip Teensy baglantisini kurar, telefon kamera URL'sini "
      "girer ve BASLAT'a tiklar. Robot ~5-10 saniyede dik pozdan calisma "
      "pozuna gecer, MediaPipe yuzu yakalar ve takip baslar; kullanici "
      "kafasini egdikçe S1 servo tepsiyi paralel tutar; kullanici "
      "DURDUR'a bastiginda robot kademeli olarak dik park pozuna doner "
      "ve motorlar tutma moduna gecer. Tum bu surec boyunca dashboard "
      "panelinde state, intent, kafa_egimi, S1 hedef acisi ve eklem "
      "hedefleri canli gosterilir; istenildiginde log akisindan oturumun "
      "ayrintilarina erisilir.")

    # =========================================================== #
    # 4. DENEYLER VE BULGULAR                                      #
    # =========================================================== #
    H1(doc, "4. DENEYLER VE BULGULAR")

    H2(doc, "4.0. Test Protokolu ve Donanim Kosullari")
    P(doc,
      "Bu bolumdeki testler iki seviyede raporlanmistir. Ilk seviye, "
      "pc_host/autonomy/logs/phone_ip_face_tracking.jsonl dosyasinda "
      "kaydedilen 29 oturum ve toplam 101.424 log satirindan cikarilan "
      "on bench metrikleridir. Ikinci seviye ise henuz ozel olcum cihaziyla "
      "dogrulanmamis fiziksel metriklerdir. Bu nedenle tablolarda kesin "
      "dogrulama iddiasi yerine 'log tabanli on olcum' ve 'gelecek "
      "kontrollu dogrulama testi' ayrimi korunmustur.")
    BULLET(doc, [
        "Robot: bench ortamida sabit, dik referans pozda baslatildi.",
        "PC: Windows 11, Python 3.12 sanal ortami, opencv-python ve "
        "mediapipe paketleri Bolum 3.5'te listelenen surumlerle.",
        "Telefon: kullanicinin akilli telefonu (Android), IP Webcam "
        "uygulamasi 640x480 MJPEG akisi.",
        "Ag: yerel kablosuz ag (telefon ve PC ayni SSID/subnet).",
        "Kamera-yuz mesafesi nominal 50-80 cm; aksi belirtilmedikce ofis "
        "ortami isigi.",
        "Test suresince motor enable acik, dashboard 'BASLAT' modunda.",
    ])

    H2(doc, "4.1. Yuz Algilama Kararliligi")
    P(doc,
      "Bench testlerinde kullanicinin yuzunu ekranda yatay/dikey olarak "
      "kaydirmasi ve yaklasma/uzaklasma denemeleri sirasinda MediaPipe Face "
      "Detector'un cikti urettigi, durum log'unda TRACKING / LOST_HOLD / "
      "LOST gecislerinin tasarlandigi siralamada gerceklestigi "
      "gozlemlenmistir. Asagidaki tablo, IP kamera uzerinden alinan "
      "gercek log oturumlarinin ozetidir. Oturumlar kontrollu laboratuvar "
      "mesafe testi degil, prototip gelistirme sirasinda kaydedilen bench "
      "kosullaridir; bu yuzden sonuc 'on olcum' olarak degerlendirilmelidir.")
    TABLE(doc,
          ["Log oturumu", "Sure", "Kare/log", "TRACKING", "Tespit orani",
           "Ort. skor", "Not"],
          [
              ["En iyi kisa oturum", "72.5 s", "2100", "1846", "%87.9", "0.948", "Yuz merkezde / iyi gorunum"],
              ["Orta oturum", "137.7 s", "4051", "2784", "%68.7", "0.935", "Aralikli NO_FACE/LOST"],
              ["Uzun oturum A", "338.7 s", "9967", "6684", "%67.1", "0.889", "Karma hareket"],
              ["Uzun oturum B", "424.8 s", "12468", "7762", "%62.3", "0.921", "Karma bench oturumu"],
          ],
          "Tablo 3. Telefon IP kamera loglarindan elde edilen yuz algilama "
          "on olcumleri.")

    H2(doc, "4.2. FPS ve Kontrol Komutu Periyodu On Olcumu")
    P(doc,
      "Sistemin tepki suresi, kontrol dongusunun kalitesini dogrudan "
      "etkiler. Log dosyasinda timestamp_ms alaninin ardarda farklari "
      "kamera okuma, detector, intent hesabi ve log yazma dongusunun pratik "
      "araligini verir. Teensy'ye gercek move_deg gonderilen satirlarin "
      "araligi ise kontrol komutu periyodunu gosterir. Bu tablo gercek "
      "kamera-goruntu isleme-Teensy-motor fiziksel tepki suresini dogrudan "
      "olcmez; yalnizca logdan cikarilabilen frame/log ve komut periyodu "
      "metriklerini verir.")
    TABLE(doc,
          ["Bilesen", "Ortalama (ms)", "Std (ms)", "p95 (ms)", "Not"],
          [
              ["Frame/log dongu araligi", "34.0-34.6", "ayri hesaplanmadi", "78", "4 iyi oturum, ~29 FPS"],
              ["Kontrol komutu periyodu", "126.7-130.4", "ayri hesaplanmadi", "172", "move_deg sent=True satirlari"],
              ["MediaPipe + intent toplam etkisi", "~34", "ayri ayrilmadi", "78", "Frame/log dongusune dahil"],
              ["Teensy ack / serial RTT", "ayri loglanmadi", "—", "—", "ACK zaman damgasi tutulmadi"],
              ["Ag gecikmesi (MJPEG)", "ayri loglanmadi", "—", "—", "Telefon-PC ag RTT ayrica test edilmedi"],
              ["Telemetri periyodu", "ayri loglanmadi", "—", "—", "Dashboard state polling 350 ms"],
          ],
          "Tablo 4. Log tabanli FPS ve kontrol periyodu on olcumu.")

    H2(doc, "4.3. Yatay ve Dikey Yuz Takip Performansi")
    P(doc,
      "yaw_only modu testlerinde, kullanicinin yatay olarak sol/sag "
      "yondeki konum degisikligi J1 ekseninde takibe yansimistir. "
      "yaw_intent degiskeni sayisal olarak hata oranindan turetilmis "
      "olup -1.0 (en solda) ile +1.0 (en sagda) arasinda normalize "
      "edilmistir. Pan_tilt_reach modunda dikey yuz takibi J4 uzerinde "
      "saglanmis; yuzun ekran ust kismindan asagi kaymasi durumunda J4 "
      "asagi yonelmistir. Asagidaki tablo yuz merkezi hatasinin "
      "sayisal davranisini gostermektedir. Degerler normalize goruntu "
      "koordinatindadir; 0.10 hata, kare genisligi/yuksekliginin yaklasik "
      "%10'u kadar sapma anlamina gelir. Bu degerler goruntu duzlemindeki "
      "hata dagilimini ifade eder; fiziksel uc konum hatasi degildir ve "
      "kapali cevrim mekanik basarimi dogrudan temsil etmez.")
    TABLE(doc,
          ["Log oturumu", "Sure (s)", "Ort |e_x|", "Maks |e_x|",
           "Ort |e_y|", "Maks |e_y|", "Not"],
          [
              ["En iyi kisa oturum", "72.5", "0.016", "0.229", "0.074", "0.580", "Yuz genelde merkezde"],
              ["Orta oturum", "137.7", "0.084", "0.401", "0.087", "0.406", "Karma hareket"],
              ["Uzun oturum A", "338.7", "0.084", "0.449", "0.065", "0.418", "Karma hareket"],
              ["Uzun oturum B", "424.8", "0.049", "0.406", "0.048", "0.350", "Daha stabil oturum"],
          ],
          "Tablo 5. Log tabanli yatay/dikey yuz takip hata istatistikleri.")

    H2(doc, "4.4. Goreli Uzaklik Kontrol Testi")
    P(doc,
      "Kullanicinin kameradan yaklasmasi ve uzaklasmasi sirasinda "
      "distance_intent degiskeninin isareti ve yonu beklenen sekilde "
      "degisim gostermistir. pan_tilt_reach modunda J2 ve J3 ayni kontrol "
      "cevriminde kucuk artimsal adimlarla guncellenerek tepsinin goreli "
      "yaklasma/uzaklasma davranisi uretilmistir. Wrist leveling J4 ek "
      "hareketi, J2/J3 hareketinin tepsi egimine etkisini azaltacak sekilde "
      "kullanilmistir. Asagidaki tablo, loglardan elde edilen yuz yuksekligi "
      "orani ve distance_intent degerlerini ozetler.")
    TABLE(doc,
          ["Log oturumu", "Ortalama h_face", "Std h_face",
           "distance_intent ort/min/maks", "Robot tepkisi"],
          [
              ["En iyi kisa oturum", "0.333", "0.054", "-0.348 / -1.000 / +0.489", "Karma: yaklas/uzaklas"],
              ["Orta oturum", "0.340", "0.079", "-0.231 / -1.000 / +0.168", "Agirlikli uzaklasma"],
              ["Uzun oturum A", "0.400", "0.147", "-0.383 / -1.000 / +0.255", "Agirlikli uzaklasma"],
              ["Uzun oturum B", "0.347", "0.123", "-0.210 / -1.000 / +0.260", "Karma"],
          ],
          "Tablo 6. Yuz buyuklugu ve goreli uzaklik intent'i ön olcum ozeti.")

    H2(doc, "4.5. Encoder Boot-Once Homing Kalibrasyon Anlik Kaydi")
    P(doc,
      "Boot-once homing testlerinde robot dik referans pozisyonda alinan "
      "kalibrasyondan sonra her acilista enc_deg degerleri kayitli "
      "raw_zero_deg degerleriyle karsilastirilmis ve set_pos komutu ile "
      "step counter hizalanmistir. Mevcut prototipte enc_scan sonucunda "
      "AS5600 kanallari 1, 2, 4 ve 6 aktif gorulmus; enc_snapshot cevaplari "
      "ok=[True, True, True, True] olarak dogrulanmistir. Bu raporda "
      "tekrar edilebilirlik icin 10 tekrarli istatistik degil, mevcut "
      "dik referans kalibrasyon snapshot'i verilmektedir.")
    TABLE(doc,
          ["Eklem", "raw_zero_deg", "Encoder durumu", "Kullanim",
           "Tekrar testi"],
          [
              ["J1", "285.0293", "OK", "Boot-once zero", "Gelecek 10 tekrar"],
              ["J2", "345.3223", "OK", "Boot-once zero", "Gelecek 10 tekrar"],
              ["J3", "51.7676", "OK", "Boot-once zero", "Gelecek 10 tekrar"],
              ["J4", "198.4570", "OK", "Boot-once zero", "Gelecek 10 tekrar"],
          ],
          "Tablo 7. Boot-once homing icin kaydedilen dik referans "
          "encoder kalibrasyonu.")

    H2(doc, "4.6. Seri Haberlesme Guvenilirligi")
    P(doc,
      "PC ile Teensy arasindaki USB-Serial JSON kanalinin kalitesi, "
      "kontrol dongusunun guvenilir calismasi icin kritiktir. Asagidaki "
      "tablo, mevcut otonom takip logunda kayit altina alinabilen gonderim "
      "alanlarini ozetler. ACK round-trip icin ayri zaman damgasi tutulmadigi "
      "icin bu raporda RTT ve kayip orani kesin olarak hesaplanmamistir.")
    TABLE(doc,
          ["Olcut", "Deger"],
          [
              ["Toplam otonom log satiri",      "101424"],
              ["move_deg gonderilen satir (sent=True)", "27013"],
              ["Hareket gonderilmeyen satir (sent=False)", "74411"],
              ["Encoder fault isaretli satir", "747 (~%0.74)"],
              ["ACK round-trip suresi",  "ayri zaman damgasi loglanmadi"],
              ["Parse hatasi sayisi", "bagimsiz 1000-komut testi kosulmadi"],
              ["Kesin kayip orani", "gelecek seri testine birakildi"],
          ],
          "Tablo 8. Otonom logdan elde edilen Teensy komut gonderim ozeti.")
    P(doc,
      "Encoder fault isaretli satirlarin toplam log satirlarina orani "
      "747 / 101424 ≈ %0.74'tur. Bu oran, gelistirme loglari icindeki "
      "isaretli durumlari sayar; ilgili satirlarin yuz takibi sirasinda mi, "
      "boot-once hizalama sirasinda mi veya baglanti/encoder izleme kosulunda "
      "mi olustugu bu raporda ayrica kok neden analiziyle "
      "siniflandirilmamistir. Sonraki dogrulama testlerinde encoder fault "
      "kosullari ayri olay siniflariyla kaydedilmelidir.")

    H2(doc, "4.7. Web Dashboard Tepkisi ve Telefon Bagliligi")
    P(doc,
      "Dashboard 350 ms araliklarla state isteyerek canli telemetri "
      "gostergesi sundu. Otonom Yuz Takibi panelindeki BASLAT butonu, "
      "subprocess olarak demoyu basariyla baslatti; DURDUR butonu "
      "subprocess.terminate islemi sonrasinda demo cikislarini temiz "
      "sekilde kaydetti. Telefon IP kamera bagliligi koparildiginda "
      "10 saniye araliklarla otomatik yeniden deneme calismis, telefon "
      "tekrar erisilebilir oldugunda akis kendiliginden devam etmis "
      "ve durum badge'i BAGLI olarak guncellenmistir. Bu davranis "
      "gozlemsel olarak dogrulanmistir; bagli olmama suresinden BAGLI "
      "durumuna gecis suresinin nicel olcumu Bolum 5.3'te birakilmistir.")

    H2(doc, "4.8. Guvenli Durdurma ve Yuz Kayip Davranisi")
    P(doc,
      "Sistemde yuz kaybi durumunda tracker durumu LOST_HOLD'a; bu durum "
      "lost_hold_ms suresi gectikten sonra LOST'a gecmistir. LOST "
      "durumunda intent degerleri sifirlanir ve robot kontrol hedeflerini "
      "korur; hareket olusmaz. Web dashboard'daki DURDUR ve YAZILIMSAL "
      "ACIL DUR butonlari subprocess.terminate ile demonun kapanmasini, "
      "ardindan Teensy'ye soft_stop + en=0 komutlarinin gonderilmesini "
      "saglar. Asagidaki tablo bu davranisin reaktivite olcumlerini "
      "raporlamak icin tasarlanmistir.")
    TABLE(doc,
          ["Olay", "Beklenen davranis", "Raporlanan durum"],
          [
              ["Yuzun aniden cikmasi", "<= lost_hold_ms (1500 ms) icinde TRACKING -> LOST_HOLD", "LOST_HOLD satirlari logda mevcut"],
              ["Yuzun kaybi devam etmesi", "<= lost_timeout_ms (5000 ms) icinde LOST_HOLD -> LOST", "LOST satirlari logda mevcut"],
              ["DURDUR butonu", "Subprocess terminate + log temizleme", "Dashboard davranisi gozlemsel dogrulandi"],
              ["YAZILIMSAL ACIL DUR butonu", "Teensy soft_stop + en=0", "Ayrik tepki suresi icin ek test gerekli"],
              ["Teensy komut watchdog", "500 ms komutsuz kalinca stepper.stop()", "Firmware tasarim esigi"],
              ["USB kablo cikartilmasi", "<= 1 s icinde watchdog tetigi", "Gelecek fiziksel test"],
          ],
          "Tablo 9. Yazilimsal acil durdurma ve yuz kayip davranisi ozeti.")

    # =========================================================== #
    # 5. SONUC VE ONERILER                                         #
    # =========================================================== #
    H1(doc, "5. SONUC VE ONERILER")

    H2(doc, "5.1. Elde Edilen Sonuclar")
    P(doc,
      "Bu calismada; bilgisayar ekrani basinda calisan kullanicinin yuz "
      "konumundaki degisime gore tasiyici uzerindeki telefonu otonom olarak "
      "konumlandiran bir masaustu robot kol prototipi gelistirilmistir. "
      "Sistem dort step motorlu robot kol govdesi, bir aktif yardimci servo "
      "(S1; S2 yazilimda devre disi), Teensy 4.0 mikrodenetleyici, telefon "
      "IP kamera, MediaPipe tabanli yuz tespiti ve klasik IBVS yaklasimindan "
      "esinlenen sezgisel bir kontrol algoritmasi uzerine kurulmustur. PC "
      "ile Teensy arasindaki USB-Serial JSON protokolu sistemin iki "
      "katmaninin birbirinden bagimsiz olarak gelistirilip test edilebilmesini "
      "saglamistir.")
    P(doc,
      "Encoder kalibrasyonu icin tercih edilen boot-once homing yaklasimi, "
      "surekli encoder okuma kaynakli I2C kilitlenmesinin step motor "
      "dongusunu bozmasini bench ortaminda engellemis; donanim acisindan "
      "ek limit switch'e ihtiyac duymadan referans poza yakin acilislarda "
      "kullanilabilir bir baslangic hizalamasi salamistir. Web tabanli "
      "yerel dashboard, sistemi tamamen kontrolsuz otonomi yerine denetimli "
      "otonomi modunda yurutmus; kullaniciya telefon kamera onizlemesi, "
      "telemetri ve baslat/durdur yetkisi vermistir. Sistemin uctan uca "
      "performansi icin telefon IP kamera loglarindan on metrikler "
      "cikarilmistir: iyi oturumlarda frame/log araligi yaklasik 34 ms, "
      "kontrol komutu periyodu yaklasik 127-130 ms, yuz tespit orani ise "
      "oturum kosuluna gore yaklasik %62-88 araliginda gozlenmistir. "
      "Buna karsin ayrik seri ACK round-trip, mekanik tepki suresi, "
      "homing tekrarlanabilirligi ve fiziksel E-STOP gibi metrikler henuz "
      "ayri deney duzenegiyle sistematik olarak dogrulanmamistir. Bu nedenle "
      "elde edilen sayisal degerler kesin performans sertifikasyonu olarak "
      "degil, prototipin calisabilirligini gosteren log tabanli on "
      "dogrulama sonuclari olarak degerlendirilmelidir.")
    P(doc,
      "Final prototipin onemli bir cikti, otonom oturumun bastan sona "
      "denetimli ve tekrarlanabilir hale gelmesidir. Bolum 3.10'da "
      "tanitilan auto_warmup katmani BASLAT komutu sonrasinda robotu dik "
      "pozdan calisma pozuna kademeli olarak goturur; head_roll_to_s1 "
      "katmani takip sirasinda kullanicinin kafa egimini S1 servoyla "
      "tepsiye yansitir; auto_park_on_close katmani ise DURDUR sonrasinda "
      "robotu dik park pozuna kontrollu sekilde geri gonderir. Bu uc "
      "katman, kullanicinin yalnizca dashboard'daki BASLAT ve DURDUR "
      "tuslarini kullanarak guvenli ve tekrarlanabilir bir otonom "
      "oturum elde etmesini saglamis; eski versiyondaki 'robotu elle "
      "calisma poziyonuna al' ve 'otonom kapaninca robotu elle "
      "topla' adimlarini ortadan kaldirmistir.")

    H2(doc, "5.2. Sinirliliklar")
    BULLET(doc, [
        "AS5600 tek-turlu mutlak aci sensorudur ve gearbox onunde monte "
        "edilmistir. Bu prototipte boot-once homing yaklasimiyla yalnizca "
        "referans poza yakin acilislarda (+/- ~6 derece eklem araliginda) "
        "tutarli baslangic hizalamasi saglanabilmektedir. Cok-turlu mutlak "
        "homing gereksinimi olusursa donanim duzeyinde her ekleme limit "
        "switch eklenmesi ve firmware tarafinda bir homing state machine "
        "(yon, hiz, debounce, geri donus) tasarlanmasi gerekir; tek basina "
        "switch eklemek yeterli olmaz.",
        "Goreli uzaklik bilgisi, yuzun goruntude kapladigi yukseklik "
        "oraninin yorumlanmasi ile elde edilir. Bu yaklasim kisilere gore "
        "yuz boyutu farkliligi, bas acisi, kismi kapanma ve lens "
        "perspektifi etkilerinden etkilenir; sistem bilincle 'goreli "
        "uzaklik egilimi' olarak adlandirilmis, metrik mesafe iddiasi "
        "yapilmamistir.",
        "Sistem; PC ile telefon IP kamerasi arasindaki yerel kablosuz ag "
        "uzerinden veri alir. Dashboard tarafinda otomatik yeniden "
        "deneme mantigi ile bu bagimlilik yonetilmis; ag akisinin "
        "kopmasi durumunda robot guvenli bir sekilde hareketsiz kalir. "
        "Buna karsin ag gecikmesinin yuksek olmasi durumunda yuz konumu "
        "verisi guncellige kaybeder ve takip salinim/gecikme yasayabilir; "
        "bu davranis nicel olarak olculmemistir.",
        "Joint limit araliklari (ozellikle J2 [-75, 0] ve J3 [-45, 0]) "
        "tesadufen dar tutulmamis; mekanik agirlik merkezi, reduktor "
        "tork rezervi ve operatorun yakin calisma alani gibi guvenlik "
        "kriterleri gozetilerek bilincle secilmistir. Final prototipte "
        "J2 ve J3 birlikte kucuk artimsal adimlarla kullanilmis; wrist "
        "leveling bu guvenli araligi daha dengeli kullanmak icin "
        "eklenmistir.",
        "S2 tepsi roll servosu prototip testlerinde duzensiz davrandigi "
        "icin firmware seviyesinde devre disi birakilmistir. Bu nedenle "
        "tepsi roll yetenegi prototipte aktif degildir; gelecekte stabil "
        "bir servo ile yeniden devreye alinabilir.",
        "Sistemde fiziksel acil durdurma (E-STOP) rolesi/butonu "
        "bulunmamaktadir. Raporda 'acil dur' ifadesi yalnizca dashboard "
        "uzerinden gonderilen yazilimsal soft_stop + en=0 komutunu "
        "tanimlamaktadir. Gercek uretim/calisma ortaminda bu calismanin "
        "kapsamini asan, donanim seviyesinde bir guvenlik mimarisi "
        "gereklidir.",
        "Bu calisma ergonomik faydayi insan denekler uzerinde "
        "olcmemistir; yalnizca kamera tabanli otonom konumlandirma "
        "prototipinin teknik uygulanabilirligini incelemistir.",
    ])

    H2(doc, "5.3. Gelecekte Yapilabilecek Calismalar")
    NUMBER(doc, [
        "Donanim olarak her ekleme limit switch eklenmesi, firmware "
        "tarafinda homing state machine (yon, yavas hareket, debounce, "
        "geri donus) ve guvenli yon mantigi ile birlikte mutlak homing "
        "sweep prosedurunun uygulanmasi.",
        "Bench testlerinde Bolum 4'te tablo iskeletleri verilen "
        "log tabanli on olcumlerin daha kontrollu deneylerle tekrarlanmasi; "
        "ozellikle seri ACK round-trip, homing tekrar hatasi, motor sicakligi, "
        "fiziksel tepki suresi ve uzun sureli takip kararli calisma "
        "testlerinin yapilmasi.",
        "Yuz takibinde kademeli derinlik tahmini icin ikinci kamera "
        "veya stereo modul eklenerek goreli uzaklik bilgisinin metrik "
        "uzaklik bilgisine donusturulmesi.",
        "TMC2209 UART tabanli yuk/stall algilama (StallGuard4 / "
        "DRV_STATUS izleme) ile motorun zorlanma durumlarinin teshis "
        "edilmesi. Bu, TMC2209'un tek basina pozisyon kapali cevrim "
        "kontrolu saglamayacagi gozetilerek 'yuk izleme' duzeyinde "
        "tutulmalidir.",
        "Gercek pozisyon kapali cevrim kontrolu icin gearbox sonrasina "
        "monte edilecek bir enkoder (cok-turlu mutlak veya inkremental + "
        "donanim homing) ile yeni bir kontrol katmaninin tasarlanmasi. "
        "Bu, TMC2209 StallGuard'dan ayri bir gelistirme alanidir.",
        "Donanim seviyesinde fiziksel bir E-STOP rolesi ve guc kesicinin "
        "sisteme entegre edilmesi; ISO/TS 15066 ve ISO 10218 dokumanlari "
        "uzerinden risk degerlendirme baslangici yapilmasi.",
        "Web dashboard'a canli grafik (joint acisi-zaman) ve kontrol "
        "parametrelerinin (sign, step, limit) slider tabanli ayarlanmasi "
        "eklenmesi.",
        "Otonom modun kullanici farkindaligi icin yuz orientation tahmini "
        "ile birlestirilmesi ve sistemin yalnizca yuz cephesi "
        "yakalandiginda hareket etmesi.",
        "Calismanin kapsami yuz takipli telefon/ekran konumlandirma ile "
        "sinirlandirilmistir; iletisim icin local LLM destekli sesli "
        "komutlar veya ROS2 entegrasyonu farkli bir arastirma cizgisi "
        "olarak gelecekte ayri bir prototipte degerlendirilebilir.",
    ])

    # =========================================================== #
    # KAYNAKCA                                                     #
    # =========================================================== #
    H1(doc, "KAYNAKCA")
    P(doc,
      "Web kaynaklari icin erisim tarihi 9 Haziran 2026 olarak kabul "
      "edilmistir.", justify=False, indent=False)

    refs = [
        "Analog Devices. (ts.). TMC2209 silent stepper motor driver "
        "datasheet. https://www.analog.com/en/products/tmc2209.html",

        "ams OSRAM. (ts.). AS5600 - 12-bit programmable contactless "
        "potentiometer datasheet. "
        "https://ams-osram.com/products/sensors/position-sensors/ams-as5600-position-sensor",

        "Bazarevsky, V., Kartynnik, Y., Vakunov, A., Raveendran, K., & "
        "Grundmann, M. (2019). BlazeFace: Sub-millisecond neural face "
        "detection on mobile GPUs. arXiv preprint arXiv:1907.05047. "
        "https://arxiv.org/abs/1907.05047",

        "Bradski, G. (2000). The OpenCV library. Dr. Dobb's Journal of "
        "Software Tools.",

        "Canadian Centre for Occupational Health and Safety (CCOHS). (ts.). "
        "Office ergonomics - Positioning the monitor. "
        "https://www.ccohs.ca/oshanswers/ergonomics/office/monitor_positioning.html",

        "Google AI Edge. (ts.). Face detection guide for Python. MediaPipe "
        "Solutions. "
        "https://ai.google.dev/edge/mediapipe/solutions/vision/face_detector/python",

        "Hutchinson, S., Hager, G. D., & Corke, P. I. (1996). A tutorial on "
        "visual servo control. IEEE Transactions on Robotics and "
        "Automation, 12(5), 651-670. https://doi.org/10.1109/70.538972",

        "International Organization for Standardization. (2011). ISO 10218-1: "
        "Robots and robotic devices - Safety requirements for industrial "
        "robots - Part 1: Robots. ISO.",

        "International Organization for Standardization. (2011). ISO 10218-2: "
        "Robots and robotic devices - Safety requirements for industrial "
        "robots - Part 2: Robot systems and integration. ISO.",

        "International Organization for Standardization. (2016). ISO/TS "
        "15066: Robots and robotic devices - Collaborative robots. ISO.",

        "Doloiu, M. D., Spulber, I.-A., Indreica, I., Macesanu, G., "
        "Sibisan, B., & Cocias, T.-T. (2025). Modeling and control of a "
        "pan-tilt servo system for face tracking using deep learning and "
        "PID. Engineering Proceedings, 113(1), 75. "
        "https://doi.org/10.3390/engproc2025113075",

        "Lugaresi, C., Tang, J., Nash, H., McClanahan, C., Uboweja, E., "
        "Hays, M., ... Grundmann, M. (2019). MediaPipe: A framework for "
        "building perception pipelines. arXiv preprint arXiv:1906.08172. "
        "https://arxiv.org/abs/1906.08172",

        "NXP Semiconductors. (ts.). PCA9548A - Eight-channel I2C-bus switch "
        "with reset. https://www.nxp.com/products/PCA9548A",

        "Occupational Safety and Health Administration (OSHA). (ts.). "
        "Computer workstations eTool - Monitors. "
        "https://www.osha.gov/etools/computer-workstations/components/monitors",

        "PJRC. (ts.). Teensy 4.0 development board. "
        "https://www.pjrc.com/store/teensy40.html",

        "Viola, P., & Jones, M. (2001). Rapid object detection using a "
        "boosted cascade of simple features. Proceedings of the IEEE "
        "Conference on Computer Vision and Pattern Recognition.",
    ]
    for r in refs:
        p = doc.add_paragraph()
        p.paragraph_format.first_line_indent = Cm(-1.0)
        p.paragraph_format.left_indent = Cm(1.0)
        p.paragraph_format.space_after = Pt(6)
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.add_run(_tr(r))

    # =========================================================== #
    # EKLER                                                        #
    # =========================================================== #
    H1(doc, "EKLER")

    H2(doc, "Ek A. JSON Komut Ornekleri")
    CODE(doc,
"""// Motor enable
{"cmd":"en","on":1}

// Eklem acilarini hedefe gonder (4 axis)
{"cmd":"move_deg","j":[10.0,-15.0,-30.0,5.0],"v":2.0,"a":4.0}

// Boot-once homing icin PC tarafinin gonderdigi pozisyon hizalamasi
{"cmd":"set_pos","j":[0.0,0.0,0.0,0.0]}

// Telemetri ornegi (Teensy -> PC, 20 Hz)
{"t":12345678,"enc_deg":[270.0,87.3,254.0,182.9],
 "pos_steps":[0,0,0,0],"joint_deg":[0.0,0.0,0.0,0.0],
 "target_deg":[0.0,0.0,0.0,0.0],"en":true,"moving":false,
 "parked":true,"battery_v":null,"servo_deg":[90,90],
 "servo_attached":[true,false]}""")

    H2(doc, "Ek B. Eklem Limitleri (Conservative)")
    TABLE(doc,
          ["Eklem", "Min (deg)", "Max (deg)", "Aciklama"],
          [
              ["J1", "-80", "+80", "Taban yatay takip"],
              ["J2", "-75", "0", "Sadece arkaya yatma (yuk dayanimi)"],
              ["J3", "-45", "0", "Dirsek kucuk araliga sinirli"],
              ["J4", "-60", "+60", "Bilek dikey yuz takibi"],
          ],
          "Tablo 10. pan_tilt_reach modu icin guvenlik amacli "
          "belirlenmis eklem soft limit'leri (yetersizlik degil tasarim "
          "tercihi).")

    H2(doc, "Ek C. Encoder Boot-Once Hesabi")
    CODE(doc,
"""# AS5600 motor safti acisi -> joint acisi
def joint_deg_from_motor_enc(enc_deg_motor, raw_zero_deg,
                              gearbox_ratio = 28.4):
    delta_motor = wrap_180(float(enc_deg_motor) - float(raw_zero_deg))
    return delta_motor / float(gearbox_ratio)""")

    P(doc,
      "Yukaridaki hesaplama; AS5600'un 0-360 derece motor safti acisini, "
      "kayitli raw_zero_deg referans degerine gore (-180, +180] araligina "
      "wrap eder ve 28.4 olan gearbox oranina bolerek joint acisini "
      "uretir. Bu deger PC tarafinda set_pos komutu olarak Teensy'ye "
      "gonderilir.")

    H2(doc, "Ek D. Risk Analizi Tablosu")
    P(doc,
      "Bu tablo prototipin operatorun yakin calisma alaninda kullanildigi "
      "varsayimi altinda hazirlanmistir. Standart bir endustriyel risk "
      "degerlendirme metodolojisi (FMEA/HAZOP) yerine; rapor kapsami icin "
      "yeterli bulunan etkili risk, mevcut yazilim onlemleri ve gerekli "
      "donanim/ek onlemleri ozetleyen bir 5 sutunlu yapidir.")
    TABLE(doc,
          ["Risk", "Olasi neden", "Etki",
           "Mevcut yazilim onlemi", "Ek donanim/onerilen onlem"],
          [
              ["Sikisma / ezilme",
               "Kullanici robot calisma araliginda elini/parmakini koyar",
               "Cilt sikismasi, kucuk-orta yaralanma",
               "Joint soft limit, kucuk step_deg, LOST'ta hareket durdurma",
               "Fiziksel E-STOP rolesi, robot etrafinda gozlem mesafesi"],
              ["Ani yanlis yuz algilama",
               "Yansima, arka planda yuz benzeri pattern",
               "Kontrolsuz hareket yonelimi",
               "Yuz secimi (en buyuk/merkeze yakin), EMA filtre, deadband",
               "Yuz orientation kontrolu, kullanici dogrulama"],
              ["Seri haberlesme kopmasi (USB)",
               "Kablo cikma, gurultu, host crash",
               "Son komut ile takip edilir veya hareketsiz",
               "Teensy 500 ms watchdog -> stepper.stop()",
               "Donanim kilitlemeli USB konektor, USB izolator"],
              ["Telefon IP kamera donmasi",
               "Ag kopmasi, telefon arka plan kisitlamasi",
               "Eski yuz konumuyla yanlis takip",
               "lost_hold_ms / lost_timeout_ms gecisleri, demo intent sifirlama",
               "Yerel USB kamera yedek modu, ag gozlemi"],
              ["Yuz kaybinda son komut devam etmesi",
               "Intent latch kalintisi",
               "Robot yanlis yonde sapar",
               "LOST_HOLD -> LOST gecisi intent'i sifirlar",
               "Cift dogrulamali state machine, FSM testi"],
              ["Step kacirma (motor yuku)",
               "Yuksek ivme veya akim duruyor",
               "Hedef-gercek pozisyon sapmasi",
               "Konservatif speed/accel, soft limit",
               "TMC2209 StallGuard izleme, ek inkremental encoder"],
              ["Motor sürücü asiri isinma",
               "Yuksek akim, yetersiz hava akimi",
               "Termal shutdown, performans dususu",
               "RMS_CURRENT konservatif",
               "Sogutucu/fan + sicaklik sensoru + periyodik kontrol"],
              ["Guc kaynagi voltaj dususu",
               "Batarya/SMPS yaslanmasi, asiri yuk",
               "Brown-out, beklenmedik durus",
               "Tasarlanmis A0 batarya ADC + auto-park (hw eklenmedi)",
               "Voltaj bolucu lehimleme + UPS/supercap rezervi"],
              ["Kablo cekilmesi / konektor cikmasi",
               "Hareket sirasinda gerilme",
               "Sensör/sürücü kopma -> kontrol kaybi",
               "Komut watchdog, scan_i2c teshisi",
               "Strain relief, kablo guzergahi gozden gecirme"],
              ["Telefon tutucudan dusme",
               "Yetersiz mekanik kavrayis, titresim",
               "Telefon hasari, hedef objesi kaybi",
               "Kucuk step_deg, dusuk hiz",
               "Kelepce/silikon ped, dusme testi"],
              ["S2 servosu beklenmedik tetiklenme",
               "Yazilim hatasi PWM acmaya yol acar",
               "Kontrolsuz tepsi roll",
               "Firmware SERVO2_ENABLED=false, idx=2 yok sayilir",
               "Pin 15'i fiziksel olarak baglamamak"],
              ["Yanlis baslangic pozunda homing",
               "Robot referansa uzak acilirsa AS5600 tek-turlu hatasi",
               "Tum eklem hedefleri kayar",
               "Kullanicidan acilis pozunda manuel hizalama beklenir",
               "Limit switch + homing sweep, kullaniciya uyari iletisi"],
          ],
          "Tablo 11. RobotKOL prototip risk analizi.")

    H2(doc, "Ek E. Repo Yapisi")
    P(doc,
      "Proje kaynak kodunun tamamı aşağıdaki GitHub deposunda açık olarak "
      "yayımlanmıştır:")
    p_repo = doc.add_paragraph()
    p_repo.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_repo.paragraph_format.first_line_indent = Cm(0)
    p_repo.paragraph_format.space_after = Pt(10)
    r_repo = p_repo.add_run("https://github.com/MehmetFatihAktas/RobotKol.git")
    r_repo.font.name = "Times New Roman"
    r_repo.font.size = Pt(11)
    r_repo.bold = True
    P(doc,
      "Asagidaki repo agacinda gorunen pc_host/ klasoru, telefon IP kamera "
      "goruntusunu isleyen, dashboardu calistiran ve Teensy ile USB-Serial "
      "JSON uzerinden haberlesen PC tarafli host yazilimlarini icerir. "
      "Bu klasor adi dogrudan guncel PC host gorevini anlatir.")
    CODE(doc,
"""firmware/RobotKOL_Teensy/RobotKOL_Teensy.ino
pc_host/apps/safety_dashboard.py             (yerel web dashboard)
pc_host/apps/face_tracking_demo.py           (otonom yuz takibi)
pc_host/apps/manual_cli.py                   (manuel seri komut testi)
pc_host/apps/manual_xbox.py                  (Xbox manuel kontrol)
pc_host/core/perception/face_tracker.py
pc_host/core/perception/mediapipe_detector.py
pc_host/core/comm/teensy_link.py
pc_host/core/kinematics/forward.py
pc_host/core/encoder.py
pc_host/config/autonomy/phone_ip_teensy.example.json
pc_host/config/autonomy/encoder_calibration.json
pc_host/tools/cal_zero_park.py
pc_host/dashboard/index.html
pc_host/dashboard/app.js
pc_host/dashboard/style.css""")

    H1(doc, "OZGECMIS")
    # Ozgecmis bilgileri (yapilandirilmis form)
    P_RAW(doc, "Adı Soyadı           : Mehmet Fatih Aktaş", indent=False)
    P_RAW(doc, "Yabancı Dili         : İngilizce A2", indent=False)
    P_RAW(doc, "Doğum Yeri ve Yılı   : İstanbul / 2004", indent=False)
    P_RAW(doc, "E-Posta              : aktasmehmetfatih33@gmail.com", indent=False)

    # Bos satir
    doc.add_paragraph()

    P_RAW(doc, "Eğitim ve Mesleki Geçmişi:", indent=False)

    # Liste maddeleri (kalin tarih, devami normal)
    cv_items = [
        ("2022–2026", "Samsun Üniversitesi, Yazılım Mühendisliği Bölümü"),
        ("2025", "T.C. Sanayi ve Teknoloji Bakanlığı, Yazılım Stajyeri"),
        ("2025", "Akademik İnovasyon Yazılım Tic. San. Ltd. Şti., Yazılım Stajyeri"),
        ("2025", "T3 Vakfı “Sen de Geleceksin” Bursiyerlik Programı"),
    ]
    for tarih, gorev in cv_items:
        para = doc.add_paragraph()
        para.paragraph_format.left_indent = Cm(0.8)
        para.paragraph_format.first_line_indent = Cm(-0.55)
        para.paragraph_format.space_after = Pt(4)
        run_bullet = para.add_run("• ")
        run_bullet.bold = True
        run_tarih = para.add_run(f"{tarih}, ")
        run_tarih.bold = True
        para.add_run(gorev)

    _set_doc_defaults(doc)
    _add_page_number_footers(doc)

    doc.save(str(OUT))
    print(f"Yazildi: {OUT}")

    _refresh_fields_if_possible(OUT)


def _refresh_fields_if_possible(doc_path: Path) -> None:
    """Windows + Word kuruluysa refresh_report_fields.ps1'i cagirip
    TOC ve PAGE/NUMPAGES field'larini gerceklestirir.

    Bu adim olmadan Word docx'i ilk acildiginda TOC bos veya placeholder
    metniyle gorunur; kullanicinin F9 (Update Field) basmasi gerekir.
    Otomasyon bu manuel adimi kaldirir.
    """
    import platform
    import shutil
    import subprocess

    if platform.system() != "Windows":
        print("[bilgi] TOC/sayfa numarasi yenileme Windows disinda atlandi. "
              "Word'de F9 ile manuel yenilenebilir.")
        return

    pwsh = shutil.which("powershell.exe") or shutil.which("pwsh.exe")
    if pwsh is None:
        print("[bilgi] PowerShell bulunamadi; TOC yenileme atlandi.")
        return

    script = Path(__file__).resolve().parent / "refresh_report_fields.ps1"
    if not script.exists():
        print(f"[bilgi] {script.name} bulunamadi; TOC yenileme atlandi.")
        return

    try:
        result = subprocess.run(
            [pwsh, "-NoProfile", "-ExecutionPolicy", "Bypass",
             "-File", str(script), "-DocPath", str(doc_path)],
            capture_output=True, text=True, timeout=60,
        )
        if result.returncode == 0:
            print("Field'lar guncellendi (TOC + sayfa numarasi).")
        else:
            print(f"[uyari] PowerShell field guncellemesi basarisiz: "
                  f"{result.stderr.strip()[:200]}")
    except subprocess.TimeoutExpired:
        print("[uyari] Word otomasyonu 60 sn'de tamamlanmadi; atlandi.")
    except Exception as exc:
        print(f"[uyari] Field guncelleme calistirilamadi: {exc}")


if __name__ == "__main__":
    build()
