"""Engelsiz Navigasyon Sistemi - veri ve saf mantık katmanı.

Bu dosya HİÇBİR arayüz kütüphanesi kullanmaz (tkinter, kivy yok).
Böylece aynı mantık hem masaüstü (Tkinter) hem Android (Kivy) sürümünde
çalışır ve doğrudan test edilebilir.

Koordinatlar orijinal Tkinter sürümünden BİREBİR alınmıştır.
"""

import math
import os

# ---------------------------------------------------------------------------
# KAT VE MEKAN VERİSİ
# "kapi" değerleri ara yönlendirme noktasıdır.
# ---------------------------------------------------------------------------
KATLAR = {
    1: {
        "dosya": "1harita.png",
        "mekanlar": {
            "Giriş/Çıkış1": {"konum": (265, 480), "kapi": (270, 350)},
            "Giriş/Çıkış2": {"konum": (270, 70), "kapi": (270, 200)},
            "Büyük Resim Sınıfı": {"konum": (100, 230), "kapi": (220, 235)},
            "Tuvalet": {"konum": (320, 100), "kapi": (300, 160)},
            "Küçük Resim Sınıfı": {"konum": (350, 150), "kapi": (300, 160)},
            "Müdür Yar.1": {"konum": (420, 350), "kapi": (300, 220)},
            "Müdür Yar.2": {"konum": (370, 350), "kapi": (300, 220)},
            "Müzik Sınıfı": {"konum": (100, 300), "kapi": (170, 300)},
            "Merdivenler": {"konum": (170, 115), "kapi": (180, 170)},
        },
    },
    2: {
        "dosya": "2harita.png",
        "mekanlar": {
            "Merdivenler": {"konum": (210, 100), "kapi": (220, 210)},
            "Felsefe": {"konum": (140, 220), "kapi": (220, 210)},
            "Tuvalet": {"konum": (315, 150), "kapi": (315, 250)},
            "Drama": {"konum": (475, 280), "kapi": (380, 280)},
            "Yapay Zeka": {"konum": (100, 400), "kapi": (250, 420)},
            "Bilgisayar Atölyesi": {"konum": (230, 540), "kapi": (230, 450)},
            "B": {"konum": (450, 430), "kapi": (380, 430)},
        },
    },
    3: {
        "dosya": "3harita.png",
        "mekanlar": {
            "Erkek/Tuvalet": {"konum": (320, 200), "kapi": (325, 250)},
            "Merdivenler": {"konum": (260, 200), "kapi": (260, 260)},
            "D": {"konum": (480, 280), "kapi": (400, 285)},
            "Matematik1 Sınıfı": {"konum": (155, 130), "kapi": (190, 225)},
            "Matematik2 Sınıfı": {"konum": (120, 250), "kapi": (190, 225)},
            "Diğer Sınıflar": {"konum": (480, 450), "kapi": (380, 450)},
            "Robotik Kodlama": {"konum": (250, 525), "kapi": (240, 430)},
            "Akıl ve Zeka Oyunları": {"konum": (165, 420), "kapi": (230, 410)},
        },
    },
    "Ek Bina": {
        "dosya": "ekbina.png",
        "mekanlar": {
            "Biyoloji Sınıfı": {"konum": (305, 230), "kapi": (290, 300)},
            "Kimya Sınıfı": {"konum": (725, 200), "kapi": (730, 300)},
            "Giriş/Çıkış": {"konum": (500, 340), "kapi": (500, 280)},
            "Fizik Sınıfı": {"konum": (850, 300), "kapi": (730, 300)},
            "Uçak Sınıfı": {"konum": (180, 270), "kapi": (290, 300)},
        },
    },
}

KAT_RENKLERI = {1: "#2196F3", 2: "#FF9800", 3: "#9C27B0"}
EK_BINA = "Ek Bina"
MERDIVEN = "Merdivenler"
YAZI_BOYUTU_MAKS = 22

# Seslendirme metinleri (anahtar = ses kimliği = mp3 dosya adı)
SES_METINLERI = {
    "hosgeldiniz": "Engelsiz Navigasyon Sistemine hoş geldiniz.",
    "neredesiniz": "Lütfen şu an bulunduğunuz konumu seçiniz.",
    "bulundugun_bina_sec": "Lütfen bulunduğunuz binayı seçiniz.",
    "hedef_sec": "Lütfen gitmek istediğiniz konumu seçiniz.",
    "rota_takip": "Haritadaki okları takip ediniz. Hedefinize ulaştığınızda onaylayınız.",
    "kat_degistir": "Haritadaki rotayı takip ediniz. Kat değiştirdiğinizde onaylayınız.",
    "hedefe_ulasildi": "Hedefinize ulaştınız. Yeni bir hedef seçebilirsiniz.",
    "kat_sec": "Lütfen bulunduğunuz katı seçiniz.",
    "merdiven_bulunamadi": (
        "Bu katta tanımlı merdiven bulunamadı. Lütfen görevliye başvurun."
    ),
    "acil_durum": (
        "Acil durum modu aktif edildi. Lütfen en yakın çıkışa ilerleyiniz."
    ),
    "acil_merdiven": "Lütfen merdivenleri kullanarak bir alt kata inin.",
    "acil_alt_kat": (
        "Bir alt kattasınız. Lütfen en yakın çıkışa doğru ilerleyiniz."
    ),
    "acil_ulasildi": "Çıkışa ulaştınız. Güvenli bir noktaya geçiniz.",
    "cikis_yok": (
        "Bu binada tanımlı çıkış bulunamadı. Lütfen görevliye başvurun."
    ),
}


# ---------------------------------------------------------------------------
# YOL / DOSYA YARDIMCILARI
# ---------------------------------------------------------------------------
def dosya_ara(dosya_adi, alt_klasor=""):
  """Veri dosyasını çalışma dizininden bağımsız bulur.

  Sırayla: (1) bu .py dosyasının yanı, (2) çalışma dizini,
  (3) klasik PyCharm proje klasörü. Bulunamazsa dosya adı aynen döner.
  """
  if os.path.isabs(dosya_adi) and os.path.exists(dosya_adi):
    return dosya_adi

  betik_dizini = os.path.dirname(os.path.abspath(__file__))
  adaylar = [
      os.path.join(betik_dizini, alt_klasor, dosya_adi),
      os.path.join(os.getcwd(), alt_klasor, dosya_adi),
      os.path.join(
          os.path.expanduser("~"), "PycharmProjects", "PythonProject",
          alt_klasor, dosya_adi,
      ),
  ]
  for aday in adaylar:
    if os.path.exists(aday):
      return aday
  return dosya_adi


def harita_yolu(dosya_adi):
  """Harita görselinin tam yolunu döndürür."""
  return dosya_ara(dosya_adi)


def ses_yolu(ses_id):
  """Projeyle gelen mp3'ün tam yolunu döndürür (yoksa adı döner)."""
  # Kaynak dosyalar repo kökünde; eski masaüstü sürümünde sesler/ içinde.
  ad = f"{ses_id}.mp3"
  yol = dosya_ara(ad)
  return yol if os.path.isfile(yol) else dosya_ara(ad, "sesler")


# ---------------------------------------------------------------------------
# SAF MANTIK
# ---------------------------------------------------------------------------
def engelli_haric_mekanlar(mekanlar, engelli_modu):
  """Engelli modunda merdivenler HEDEF listesinden çıkarılır.

  Acil durum için merdiven verisi sözlükte kalmalıdır; bu yüzden kopya döner.
  """
  if not engelli_modu:
    return dict(mekanlar)
  return {ad: v for ad, v in mekanlar.items() if ad != MERDIVEN}


def en_yakin_cikis(mekanlar, mevcut_konum):
  """'Giriş/Çıkış' ile başlayan mekanlardan konuma en yakın olanı döndürür."""
  cikislar = [
      v for ad, v in mekanlar.items() if ad.startswith("Giriş/Çıkış")
  ]
  if not cikislar:
    return None
  cikislar.sort(
      key=lambda x: math.hypot(
          mevcut_konum[0] - x["konum"][0], mevcut_konum[1] - x["konum"][1]
      )
  )
  return cikislar[0]


def rota_noktalari(baslangic, hedef):
  """konum -> ara nokta -> hedef ara nokta -> hedef konum.

  Art arda gelen aynı noktalar tekilleştirilir; iki mekanın kapısı aynıysa
  rota kopuk çizilmez. Eksik veri gelirse boş liste döner.
  """
  if not baslangic or not hedef:
    return []
  noktalar = [
      tuple(baslangic["konum"]),
      tuple(baslangic["kapi"]),
      tuple(hedef["kapi"]),
      tuple(hedef["konum"]),
  ]
  tekil = [noktalar[0]]
  for n in noktalar[1:]:
    if n != tekil[-1]:
      tekil.append(n)
  return tekil


def kat_listesi(engelli_modu):
  """Hedef olarak seçilebilecek katlar. Engelli modunda yalnızca zemin."""
  return [1] if engelli_modu else [1, 2, 3]


def hedef_mekan_listesi(kat_id, engelli_modu):
  """Bir katın hedef olarak seçilebilecek mekan adları."""
  kaynak = KATLAR[kat_id]["mekanlar"]
  return list(engelli_haric_mekanlar(kaynak, engelli_modu).keys())


def sonraki_kat(mevcut_kat, hedef_kat):
  """Katlar arası geçişte bir sonraki adım. Hedefe eşitse None."""
  if mevcut_kat == hedef_kat:
    return None
  if not isinstance(mevcut_kat, int) or not isinstance(hedef_kat, int):
    return None
  adim = 1 if hedef_kat > mevcut_kat else -1
  return mevcut_kat + adim


def alt_kat(mevcut_kat):
  """Acil durumda bir alt kat. Zemin katta veya sayı değilse None."""
  if isinstance(mevcut_kat, int) and mevcut_kat > 1:
    return mevcut_kat - 1
  return None


def acil_cikis_hedefi(kat_id, mekanlar, mevcut_konum):
  """Acil durumda o kattan gidilecek yer.

  Zemin kat / Ek Bina  -> en yakın çıkış (dict) veya None
  Üst katlar           -> merdiven (dict) veya None
  """
  if kat_id in (1, EK_BINA):
    return en_yakin_cikis(mekanlar, mevcut_konum)
  return mekanlar.get(MERDIVEN)


def kat_adi(kat_id):
  """Veri anahtarlarını değiştirmeden kullanıcıya okunabilir kat adı."""
  if kat_id == 1:
    return "Zemin Kat"
  if isinstance(kat_id, int):
    return f"{kat_id}. Kat"
  return str(kat_id)


def rota_oklari(noktalar, aralik=34, uzunluk=5, yarim_genislik=4):
  """Ekran koordinatlarında rotanın gerçek ilerleme yönüne bakan oklar.

  Çok kısa parçaları atlar, aynı uzunlukta görünüm için uzun
  parçalara eşit aralıklarla yerleştirir. Rota verisini değiştirmez.
  """
  oklar = []
  for (x1, y1), (x2, y2) in zip(noktalar, noktalar[1:]):
    dx, dy = x2 - x1, y2 - y1
    mesafe = math.hypot(dx, dy)
    if mesafe < uzunluk * 3:
      continue
    ux, uy = dx / mesafe, dy / mesafe
    adet = max(1, int(mesafe / aralik))
    for i in range(adet):
      t = (i + 0.5) / adet
      x, y = x1 + t * dx, y1 + t * dy
      oklar.append((
          x - ux * uzunluk - uy * yarim_genislik,
          y - uy * uzunluk + ux * yarim_genislik,
          x, y,
          x - ux * uzunluk + uy * yarim_genislik,
          y - uy * uzunluk - ux * yarim_genislik,
      ))
  return oklar
