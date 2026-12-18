"""Engelsiz Navigasyon Sistemi - Kivy (Android / masaüstü) sürümü.

Tüm mantık ve koordinatlar veri.py'de. Bu dosya yalnızca arayüz:
harita, rota çizimi, butonlar, seslendirme.

Masaüstünde denemek için:  python main.py
"""

import threading

from kivy.app import App
from kivy.clock import Clock
from kivy.core.audio import SoundLoader
from kivy.core.window import Window
from kivy.graphics import Color, Ellipse, Line, Rectangle
from kivy.metrics import dp
from kivy.properties import BooleanProperty, StringProperty
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.screenmanager import Screen, ScreenManager
from kivy.uix.scrollview import ScrollView
from kivy.uix.spinner import Spinner
from kivy.uix.widget import Widget

import veri

YESIL = (0.16, 0.65, 0.27, 1)
KIRMIZI = (0.86, 0.21, 0.27, 1)
MAVI = (0.13, 0.59, 0.95, 1)
GRI = (0.42, 0.46, 0.49, 1)
SARI = (1, 0.84, 0, 1)
TURUNCU = (1, 0.44, 0, 1)
KOYU_KIRMIZI = (0.61, 0, 0, 1)

ROTA_RENK = {"mavi": (0.1, 0.4, 0.9, 1), "kirmizi": (0.9, 0.1, 0.1, 1)}


# ---------------------------------------------------------------------------
# HARİTA + ROTA ÇİZİM ALANI
# ---------------------------------------------------------------------------
class HaritaAlani(FloatLayout):
  """Haritayı gösterir; rota ve etiketleri üstüne çizer.

  Harita resmi orijinal piksel koordinatlarıyla çizilir; rota noktaları da
  aynı koordinat sisteminde olduğu için birebir hizalanır.
  """

  def __init__(self, **kwargs):
    super().__init__(**kwargs)
    self.kat_id = None
    self.mekanlar = {}
    self._resim = None
    self._resim_genislik = 1200
    self._resim_yukseklik = 800
    self._yazi_boyutu = 9

    self.bg = Widget()
    self.add_widget(self.bg)
    self.img = Image(allow_stretch=True, keep_ratio=True)
    self.add_widget(self.img)
    self.overlay = Widget()
    self.add_widget(self.overlay)
    self.bind(pos=self._yeniden_ciz, size=self._yeniden_ciz)
    self.overlay.bind(pos=self._yeniden_ciz, size=self._yeniden_ciz)

  # -- yükleme -----------------------------------------------------------
  def yukle(self, kat_id, yazi_boyutu=9):
    self.kat_id = kat_id
    self.mekanlar = dict(veri.KATLAR[kat_id]["mekanlar"])
    self._yazi_boyutu = yazi_boyutu
    yol = veri.harita_yolu(veri.KATLAR[kat_id]["dosya"])
    try:
      self.img.source = yol
      self.img.reload()
      self._resim_genislik = self.img.texture_size[0] or 1200
      self._resim_yukseklik = self.img.texture_size[1] or 800
    except Exception as hata:
      print("Harita yüklenemedi:", yol, hata)
      self.img.source = ""
      self._resim_genislik, self._resim_yukseklik = 1200, 800
    self._yeniden_ciz()

  # -- koordinat dönüşümü ------------------------------------------------
  def _olcek(self):
    """Resim pikselinden ekran pikseline oran (ve kaydırma)."""
    w, h = self.size
    if not self._resim_genislik or not self._resim_yukseklik:
      return 1.0, 0.0, 0.0
    oran = min(w / self._resim_genislik, h / self._resim_yukseklik)
    kaydir_x = self.x + (w - self._resim_genislik * oran) / 2
    kaydir_y = self.y + (h - self._resim_yukseklik * oran) / 2
    return oran, kaydir_x, kaydir_y

  def _donustur(self, nokta):
    oran, kx, ky = self._olcek()
    px, py = nokta
    # Kivy'de y aşağıdan yukarı; harita koordinatları yukarıdan aşağı.
    return (kx + px * oran, ky + (self._resim_yukseklik - py) * oran)

  # -- çizim -------------------------------------------------------------
  def _yeniden_ciz(self, *_):
    self.overlay.canvas.clear()
    if self.kat_id is None:
      return
    with self.overlay.canvas:
      for isim, bilgi in self.mekanlar.items():
        kx, ky = self._donustur(bilgi["konum"])
        kkx, kky = self._donustur(bilgi["kapi"])
        # kapı noktası (sarı)
        Color(*SARI)
        Ellipse(pos=(kkx - dp(3), kky - dp(3)), size=(dp(6), dp(6)))
        # mekan noktası (kırmızı)
        Color(0.9, 0.1, 0.1, 1)
        Ellipse(pos=(kx - dp(5), ky - dp(5)), size=(dp(10), dp(10)))
        # isim
        Color(0, 0, 0, 1)
        boyut = max(self._yazi_boyutu, 8) * 1.6
        self.overlay.canvas.add(
            Line(circle=(kx, ky, 0.1))  # tutamaç; asıl yazı aşağıda
        )
        etiket = Label(
            text=isim,
            font_size=f"{boyut}sp",
            color=(0, 0, 0, 1),
            size_hint=(None, None),
            bold=True,
        )
        etiket.texture_update()
        etiket.size = etiket.texture_size
        etiket.pos = (kx - etiket.width / 2, ky + dp(8))
        self.overlay.add_widget(etiket)

  def yazilari_buyut(self):
    self._yazi_boyutu = min(self._yazi_boyutu + 4, veri.YAZI_BOYUTU_MAKS)
    # Etiketleri temizleyip yeniden çiz
    for cocuk in list(self.overlay.children):
      self.overlay.remove_widget(cocuk)
    self._yeniden_ciz()

  def rota_ciz(self, baslangic, hedef, renk="mavi"):
    noktalar = veri.rota_noktalari(baslangic, hedef)
    if len(noktalar) < 2:
      return
    rgba = ROTA_RENK.get(renk, ROTA_RENK["mavi"])
    with self.overlay.canvas:
      Color(*rgba)
      for i in range(len(noktalar) - 1):
        x1, y1 = self._donustur(noktalar[i])
        x2, y2 = self._donustur(noktalar[i + 1])
        Line(points=[x1, y1, x2, y2], width=dp(4))
        # ok başı
        Ellipse(pos=(x2 - dp(4), y2 - dp(4)), size=(dp(8), dp(8)))

  def halka_ciz(self, konum, renk=MAVI):
    x, y = self._donustur(konum)
    with self.overlay.canvas:
      Color(*renk)
      Line(circle=(x, y, dp(14)), width=dp(3))


# ---------------------------------------------------------------------------
# EKRANLAR
# ---------------------------------------------------------------------------
class GirisEkrani(Screen):
  def __init__(self, app, **kwargs):
    super().__init__(name="giris", **kwargs)
    self.app = app
    kutu = BoxLayout(orientation="vertical", padding=dp(16), spacing=dp(10))
    kutu.add_widget(Label(
        text="NAVİGASYON SİSTEMİ", font_size="26sp", bold=True,
        size_hint=(1, 0.25),
    ))

    tema = BoxLayout(size_hint=(1, 0.12), spacing=dp(8))
    tema.add_widget(Button(
        text="KARANLIK MOD", background_color=(0.18, 0.49, 0.2, 1),
        on_release=lambda *_: self.app.tema_degistir("karanlik"),
    ))
    tema.add_widget(Button(
        text="AYDINLIK MOD", background_color=(0.98, 0.75, 0.18, 1),
        color=(0, 0, 0, 1),
        on_release=lambda *_: self.app.tema_degistir("aydinlik"),
    ))
    kutu.add_widget(tema)

    self.btn_engelli = Button(
        text=self._engelli_metni(), size_hint=(1, 0.14),
        background_color=(1, 0.76, 0.03, 1) if app.engelli_modu else (0.85, 0.85, 0.85, 1),
        color=(0, 0, 0, 1),
        on_release=self._engelli_degistir,
    )
    kutu.add_widget(self.btn_engelli)

    kutu.add_widget(Button(
        text="QR KOD İLE GİRİŞ", font_size="18sp",
        background_color=MAVI, size_hint=(1, 0.18),
        on_release=lambda *_: self.app.qr_ekranina_gec(),
    ))
    kutu.add_widget(Button(
        text="MANUEL GİRİŞ", font_size="18sp",
        background_color=GRI, size_hint=(1, 0.18),
        on_release=lambda *_: self.app.bina_secim_ekranina_gec(),
    ))
    self.add_widget(kutu)

  def _engelli_metni(self):
    return "Engelli Erişimi: " + ("AÇIK" if self.app.engelli_modu else "KAPALI")

  def _engelli_degistir(self, *_):
    self.app.engelli_modu = not self.app.engelli_modu
    self.btn_engelli.text = self._engelli_metni()
    self.btn_engelli.background_color = (
        (1, 0.76, 0.03, 1) if self.app.engelli_modu
        else (0.85, 0.85, 0.85, 1)
    )

  def on_pre_enter(self, *_):
    self.btn_engelli.text = self._engelli_metni()
    self.app.ses_cal("hosgeldiniz")


class BinaEkrani(Screen):
  def __init__(self, app, **kwargs):
    super().__init__(name="bina", **kwargs)
    self.app = app
    kutu = BoxLayout(orientation="vertical", padding=dp(16), spacing=dp(12))
    kutu.add_widget(Label(
        text="Lütfen bulunduğunuz binayı seçiniz:", font_size="20sp",
        size_hint=(1, 0.2),
    ))
    kutu.add_widget(Button(
        text="ANA BİNA", font_size="22sp", background_color=YESIL,
        size_hint=(1, 0.25),
        on_release=lambda *_: self.app.kat_secim_ekranina_gec(),
    ))
    kutu.add_widget(Button(
        text="EK BİNA", font_size="22sp",
        background_color=(1, 0.34, 0.13, 1), size_hint=(1, 0.25),
        on_release=self._ek_bina,
    ))
    kutu.add_widget(Button(
        text="< Geri Dön", size_hint=(1, 0.12),
        background_color=GRI,
        on_release=lambda *_: self.app.giris_ekranina_gec(),
    ))
    self.add_widget(kutu)

  def _ek_bina(self, *_):
    if self.app.engelli_modu:
      self.app.uyari("Erişim Kısıtlı", "Ek binada rampa bulunmamaktadır.")
    else:
      self.app.haritaya_gec(veri.EK_BINA)

  def on_pre_enter(self, *_):
    self.app.ses_cal("bina_sec")


class KatEkrani(Screen):
  def __init__(self, app, **kwargs):
    super().__init__(name="kat", **kwargs)
    self.app = app
    self.kutu = BoxLayout(orientation="vertical", padding=dp(16), spacing=dp(10))
    self.kutu.add_widget(Label(
        text="Lütfen bulunduğunuz katı seçiniz:", font_size="20sp",
        size_hint=(1, 0.15),
    ))
    self.butonlar = BoxLayout(orientation="vertical", spacing=dp(10),
                              size_hint=(1, 0.65))
    self.kutu.add_widget(self.butonlar)
    self.kutu.add_widget(Button(
        text="< Geri Dön", size_hint=(1, 0.12), background_color=GRI,
        on_release=lambda *_: self.app.bina_secim_ekranina_gec(),
    ))
    self.add_widget(self.kutu)

  def on_pre_enter(self, *_):
    self.butonlar.clear_widgets()
    for kat in veri.kat_listesi(self.app.engelli_modu):
      renk = veri.KAT_RENKLERI[kat]
      self.butonlar.add_widget(Button(
          text=f"{kat}. KAT", font_size="22sp",
          background_color=_hex_to_rgba(renk),
          on_release=lambda _b, k=kat: self.app.haritaya_gec(k),
      ))
    if self.app.engelli_modu:
      self.butonlar.add_widget(Label(
          text="Engelli modunda yalnızca zemin kat kullanılabilir.",
          font_size="14sp", color=(0.1, 0.2, 0.8, 1),
      ))
    self.app.ses_cal("kat_sec")


class HaritaEkrani(Screen):
  """Harita + sağ/sol yönlendirme paneli."""

  def __init__(self, app, **kwargs):
    super().__init__(name="harita", **kwargs)
    self.app = app
    kok = BoxLayout(orientation="horizontal")

    self.harita = HaritaAlani()
    kok.add_widget(self.harita)

    panel = BoxLayout(orientation="vertical", size_hint=(None, 1),
                      width=dp(230), padding=dp(8), spacing=dp(6))
    self.panel = panel

    panel.add_widget(Button(
        text="< Geri", size_hint=(1, 0.08), background_color=GRI,
        on_release=lambda *_: self.app.haritadan_geri(),
    ))
    self.baslik = Label(text="YÖNLENDİRME", font_size="17sp", bold=True,
                        size_hint=(1, 0.1))
    panel.add_widget(self.baslik)

    self.engelli_lbl = Label(text="♿ Engelsiz Mod", font_size="12sp",
                             color=(0, 0, 0.9, 1), size_hint=(1, 0.06))
    panel.add_widget(self.engelli_lbl)

    self.soru = Label(text="...", font_size="14sp", size_hint=(1, 0.2),
                      halign="center", valign="middle")
    self.soru.bind(size=lambda w, *_: setattr(w, "text_size", w.size))
    panel.add_widget(self.soru)

    # Kat seçici
    self.kat_kutusu = BoxLayout(size_hint=(1, 0.1), spacing=dp(4))
    self.kat_kutusu.add_widget(Button(
        text="<", on_release=lambda *_: self._kat_kaydir(-1)))
    self.kat_lbl = Label(text="1. KAT", font_size="15sp", bold=True)
    self.kat_kutusu.add_widget(self.kat_lbl)
    self.kat_kutusu.add_widget(Button(
        text=">", on_release=lambda *_: self._kat_kaydir(1)))
    panel.add_widget(self.kat_kutusu)

    # Mekan seçici
    self.spinner = Spinner(text="Seçiniz", values=[], size_hint=(1, 0.1),
                           font_size="14sp")
    panel.add_widget(self.spinner)

    self.btn_onayla = Button(
        text="ONAYLA", size_hint=(1, 0.12), font_size="16sp",
        background_color=YESIL, on_release=lambda *_: self._onayla(),
    )
    panel.add_widget(self.btn_onayla)

    self.btn_evet = Button(
        text="EVET, ULAŞTIM", size_hint=(1, 0.12), font_size="16sp",
        background_color=YESIL, on_release=lambda *_: self._evet(),
    )
    self.btn_hayir = Button(
        text="HAYIR, ULAŞMADIM", size_hint=(1, 0.12), font_size="14sp",
        background_color=KIRMIZI, on_release=lambda *_: self._hayir(),
    )
    panel.add_widget(self.btn_evet)
    panel.add_widget(self.btn_hayir)
    panel.add_widget(Widget(size_hint=(1, 0.02)))
    panel.add_widget(Button(
        text="⚠️ ACİL ÇIKIŞ", size_hint=(1, 0.16), font_size="18sp",
        bold=True, background_color=KOYU_KIRMIZI,
        on_release=lambda *_: self.app.acil_durum(),
    ))

    kok.add_widget(panel)
    self.add_widget(kok)

  # -- yardımcılar -------------------------------------------------------
  def _kat_kaydir(self, yon):
    self.app.hedef_kat_kaydir(yon)
    self.kat_lbl.text = f"{self.app.secili_hedef_kat}. KAT"
    self.spinner.values = veri.hedef_mekan_listesi(
        self.app.secili_hedef_kat, self.app.engelli_modu
    )
    self.spinner.text = "Seçiniz"

  def _onayla(self):
    self.app.onayla(self.spinner.text)
    self.spinner.text = "Seçiniz"

  def _evet(self):
    self.app.ilerle()

  def _hayir(self):
    self.app.ulasamama_penceresi()

  # -- ekran kurulumu ----------------------------------------------------
  def on_pre_enter(self, *_):
    app = self.app
    self.harita.yukle(app.su_anki_kat, app.yazi_boyutu)
    baslik = (f"{app.su_anki_kat}. KAT"
              if isinstance(app.su_anki_kat, int) else app.su_anki_kat)
    self.baslik.text = f"{baslik}\nYÖNLENDİRME"
    self.engelli_lbl.text = "♿ Engelsiz Mod" if app.engelli_modu else ""
    self.arayuzu_kur()

  def arayuzu_kur(self):
    """Uygulama durumuna göre paneli göster/gizle."""
    app = self.app
    self.btn_evet.disabled = True
    self.btn_hayir.disabled = True
    self.spinner.disabled = False
    self.btn_onayla.disabled = False
    self.kat_kutusu.opacity = 0
    self.kat_kutusu.disabled = True
    self.spinner.values = list(app.hedef_mekanlar.keys())
    self.spinner.text = "Seçiniz"

    if app.acil_durum_aktif:
      self.kat_kutusu.opacity = 0
      self.spinner.opacity = 0
      self.btn_onayla.opacity = 0
      hedef = veri.acil_cikis_hedefi(
          app.su_anki_kat, app.mekanlar, app.baslangic_verisi["konum"]
      )
      if app.su_anki_kat in (1, veri.EK_BINA):
        if hedef is None:
          self.soru.text = veri.SES_METINLERI["cikis_yok"]
        else:
          self.soru.text = (
              "Zemin kattasınız! Lütfen en yakın ana çıkış kapısına ilerleyin."
          )
          self.harita.rota_ciz(app.baslangic_verisi, hedef, "kirmizi")
        self.btn_evet.text = "EVET, ULAŞTIM"
      else:
        self.soru.text = (
            "Acil Durum! Lütfen merdivenleri kullanarak bir alt kata inin.\n"
            "İndiniz mi?"
        )
        if hedef is None:
          self.soru.text = veri.SES_METINLERI["merdiven_bulunamadi"]
        else:
          self.harita.rota_ciz(app.baslangic_verisi, hedef, "kirmizi")
        self.btn_evet.text = "ALT KATA İNDİM"
      self.btn_evet.disabled = False
      return

    if app.hedef_kat_id is not None and app.asama in (2, 3):
      self.spinner.opacity = 0
      self.btn_onayla.opacity = 0
      if app.su_anki_kat == app.hedef_kat_id:
        self.harita.rota_ciz(
            app.baslangic_verisi,
            app.mekanlar[app.hedef_mekan_adi],
            "mavi",
        )
        self.soru.text = f"{app.hedef_mekan_adi} hedefine ulaştınız mı?"
        self.btn_evet.text = "EVET, ULAŞTIM"
        self.btn_hayir.disabled = False
      else:
        merdiven = app.mekanlar.get(veri.MERDIVEN)
        if merdiven is None:
          self.soru.text = veri.SES_METINLERI["merdiven_bulunamadi"]
        else:
          self.harita.rota_ciz(app.baslangic_verisi, merdiven, "mavi")
          self.soru.text = (
              f"Lütfen merdivenleri kullanarak {app.hedef_kat_id}. kata "
              "ilerleyin.\nKat değiştirdiniz mi?"
          )
        self.btn_evet.text = "KAT DEĞİŞTİRDİM"
      self.btn_evet.disabled = False
      return

    if app.asama == 0:
      self.soru.text = "Lütfen şu an nerede olduğunuzu seçin:"
    elif app.asama == 1:
      self.soru.text = "Nereye gitmek istiyorsunuz?"
      if app.su_anki_kat != veri.EK_BINA:
        self.kat_kutusu.opacity = 1
        self.kat_kutusu.disabled = False
        self.kat_lbl.text = f"{app.secili_hedef_kat}. KAT"
        self.spinner.values = veri.hedef_mekan_listesi(
            app.secili_hedef_kat, app.engelli_modu
        )
      self.spinner.opacity = 1
      self.btn_onayla.opacity = 1

    if app.baslangic_verisi:
      self.harita.halka_ciz(app.baslangic_verisi["konum"])


class QrEkrani(Screen):
  """Kamera ile QR okuma. Android'de kamera izni ister.

  Kamera/QR kütüphanesi yoksa kullanıcıyı manuel girişe yönlendirir;
  uygulamanın geri kalanı QR'sız tam çalışır.
  """

  def __init__(self, app, **kwargs):
    super().__init__(name="qr", **kwargs)
    self.app = app
    kutu = BoxLayout(orientation="vertical", padding=dp(16), spacing=dp(12))
    self.durum = Label(
        text="Kamerayı QR koda doğrultun...", font_size="18sp",
        size_hint=(1, 0.5), halign="center",
    )
    self.durum.bind(size=lambda w, *_: setattr(w, "text_size", w.size))
    kutu.add_widget(self.durum)
    kutu.add_widget(Button(
        text="QR OKUTMADAN DEVAM ET", size_hint=(1, 0.15),
        background_color=GRI,
        on_release=lambda *_: self.app.bina_secim_ekranina_gec(),
    ))
    kutu.add_widget(Button(
        text="< Geri Dön", size_hint=(1, 0.12), background_color=GRI,
        on_release=lambda *_: self.app.giris_ekranina_gec(),
    ))
    self.add_widget(kutu)

  def on_pre_enter(self, *_):
    self.durum.text = "Kamera başlatılıyor..."
    Clock.schedule_once(self._kamerayi_baslat, 0.3)

  def _kamerayi_baslat(self, *_):
    try:
      from kivy.uix.camera import Camera  # noqa: F401
      from pyzbar.pyzbar import decode  # noqa: F401
    except Exception as hata:
      print("QR/kamera kullanılamıyor:", hata)
      self.durum.text = (
          "Bu cihazda kamera/QR okuyucu kullanılamıyor.\n"
          "Manuel giriş ile devam edebilirsiniz."
      )
      return
    # Kamera erişilebiliyorsa okuma döngüsü burada başlatılır.
    self.durum.text = "Kamera hazır. QR kodu gösterin."
    Clock.schedule_interval(self._oku, 0.2)

  def _oku(self, *_):
    # Gerçek kamera karesi alınabilirse burada decode edilir.
    # Okunamazsa döngü devam eder; kullanıcı manuel devam edebilir.
    return True


# ---------------------------------------------------------------------------
# UYGULAMA
# ---------------------------------------------------------------------------
class NavigasyonApp(App):

  def build(self):
    self.title = "Engelsiz Navigasyon Sistemi"
    self.engelli_modu = False
    self.tema_modu = "aydinlik"
    self.yazi_boyutu = 9

    self.su_anki_kat = 1
    self.mekanlar = {}
    self.hedef_mekanlar = {}
    self.asama = 0
    self.baslangic_verisi = None
    self.baslangic_belirlendi = False
    self.hedef_kat_id = None
    self.hedef_mekan_adi = None
    self.acil_durum_aktif = False
    self.merdivenden_geldi = False
    self.secili_hedef_kat = None
    self._ses = None
    self._ses_kilidi = threading.Lock()

    self.sm = ScreenManager()
    self.sm.add_widget(GirisEkrani(self))
    self.sm.add_widget(BinaEkrani(self))
    self.sm.add_widget(KatEkrani(self))
    self.sm.add_widget(HaritaEkrani(self))
    self.sm.add_widget(QrEkrani(self))
    return self.sm

  # -- ses ---------------------------------------------------------------
  def ses_cal(self, ses_id):
    metin = veri.SES_METINLERI.get(ses_id)
    if not metin:
      return

    def cal():
      with self._ses_kilidi:
        try:
          yol = veri.ses_yolu(ses_id)
          if not __import__("os").path.exists(yol):
            print("Ses dosyası yok, atlandı:", yol)
            return
          if self._ses is not None:
            self._ses.stop()
            self._ses.unload()
          self._ses = SoundLoader.load(yol)
          if self._ses:
            self._ses.play()
        except Exception as hata:
          print("Seslendirme hatası:", hata)

    threading.Thread(target=cal, daemon=True).start()

  # -- ekran geçişleri ---------------------------------------------------
  def giris_ekranina_gec(self):
    self.sm.current = "giris"

  def bina_secim_ekranina_gec(self):
    self.sm.current = "bina"

  def kat_secim_ekranina_gec(self):
    self.sm.current = "kat"

  def qr_ekranina_gec(self):
    self.sm.current = "qr"

  def haritadan_geri(self):
    self.su_anki_kat = 1
    self.asama = 0
    self.baslangic_verisi = None
    self.baslangic_belirlendi = False
    self.hedef_kat_id = None
    self.hedef_mekan_adi = None
    self.acil_durum_aktif = False
    self.merdivenden_geldi = False
    self.secili_hedef_kat = None
    self.giris_ekranina_gec()

  # -- harita ekranı -----------------------------------------------------
  def haritaya_gec(self, kat_id, merdivenden=False):
    self.su_anki_kat = kat_id
    self.merdivenden_geldi = merdivenden
    self.mekanlar = dict(veri.KATLAR[kat_id]["mekanlar"])
    self.hedef_mekanlar = veri.engelli_haric_mekanlar(
        self.mekanlar, self.engelli_modu
    )
    if merdivenden and veri.MERDIVEN in self.mekanlar:
      self.baslangic_verisi = self.mekanlar[veri.MERDIVEN]
      self.baslangic_belirlendi = True
    self.merdivenden_geldi = False
    if kat_id != veri.EK_BINA and self.secili_hedef_kat is None:
      self.secili_hedef_kat = kat_id
    self.sm.current = "harita"

  def tema_degistir(self, tema):
    self.tema_modu = tema
    if tema == "karanlik":
      Window.clearcolor = (0.13, 0.13, 0.13, 1)
    else:
      Window.clearcolor = (0.93, 0.93, 0.93, 1)

  def uyari(self, baslik, mesaj):
    Popup(
        title=baslik, content=Label(text=mesaj),
        size_hint=(0.8, 0.4),
    ).open()

  # -- durum makinesi ----------------------------------------------------
  def hedef_kat_kaydir(self, yon):
    katlar = veri.kat_listesi(self.engelli_modu)
    if len(katlar) < 2:
      return
    i = katlar.index(self.secili_hedef_kat)
    self.secili_hedef_kat = katlar[(i + yon) % len(katlar)]

  def onayla(self, secim):
    if secim in (None, "", "Seçiniz"):
      return
    if secim not in self.mekanlar:
      return

    if self.asama == 0 and not self.baslangic_belirlendi:
      self.baslangic_verisi = self.mekanlar[secim]
      self.baslangic_belirlendi = True
      self.asama = 1
      if self.su_anki_kat != veri.EK_BINA and self.secili_hedef_kat is None:
        self.secili_hedef_kat = self.su_anki_kat
      self.ses_cal("neredesiniz")
      self._paneli_tazele()
      return

    if self.asama in (0, 1):
      if self.baslangic_verisi is None:
        self.ses_cal("neredesiniz")
        self._paneli_tazele()
        return
      hedef_kat = self.su_anki_kat
      if hedef_kat != veri.EK_BINA:
        hedef_kat = self.secili_hedef_kat or self.su_anki_kat
        self.secili_hedef_kat = hedef_kat
      hedef_kaynak = veri.KATLAR.get(hedef_kat, {}).get("mekanlar")
      if not hedef_kaynak or secim not in hedef_kaynak:
        return

      self.hedef_kat_id = hedef_kat
      self.hedef_mekan_adi = secim
      self.asama = 2 if hedef_kat == self.su_anki_kat else 3
      self._paneli_tazele()

  def ilerle(self):
    """EVET / KAT DEĞİŞTİRDİM / ALT KATA İNDİM düğmesi."""
    if self.acil_durum_aktif:
      yeni = veri.alt_kat(self.su_anki_kat)
      if yeni is None:
        self.acil_durum_aktif = False
        self.hedef_kat_id = None
        self.hedef_mekan_adi = None
        self.ses_cal("acil_ulasildi")
        self._sifirla()
        return
      self.ses_cal("acil_merdiven")
      self.haritaya_gec(yeni, merdivenden=True)
      Clock.schedule_once(lambda *_: self.ses_cal("acil_alt_kat"), 0.6)
      return

    if self.hedef_kat_id is not None and self.su_anki_kat != self.hedef_kat_id:
      yeni = veri.sonraki_kat(self.su_anki_kat, self.hedef_kat_id)
      if yeni is None:
        return
      self.asama = 3
      self.haritaya_gec(yeni, merdivenden=True)
      return

    self._sifirla()

  def _sifirla(self):
    self.asama = 0
    self.baslangic_verisi = None
    self.baslangic_belirlendi = False
    self.hedef_kat_id = None
    self.hedef_mekan_adi = None
    self.acil_durum_aktif = False
    self.secili_hedef_kat = self.su_anki_kat
    self._paneli_tazele()
    self.ses_cal("neredesiniz")

  def _paneli_tazele(self):
    ekran = self.sm.get_screen("harita")
    ekran.harita.yukle(self.su_anki_kat, self.yazi_boyutu)
    ekran.arayuzu_kur()

  def acil_durum(self):
    if not self.baslangic_verisi:
      self.uyari("Uyarı", "Lütfen önce nerede olduğunuzu seçin!")
      return
    self.acil_durum_aktif = True
    self.hedef_kat_id = None
    self.hedef_mekan_adi = None
    self.asama = 0
    self.ses_cal("acil_durum")
    self._paneli_tazele()

  def ulasamama_penceresi(self):
    icerik = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(8))
    icerik.add_widget(Label(text="Ulaşamamanızın sebebi nedir?"))
    icerik.add_widget(Button(
        text="Yazılar çok küçük (Büyüt)", size_hint=(1, 0.5),
        on_release=lambda *_: self._yazilari_buyut(),
    ))
    Popup(title="Geri Bildirim", content=icerik,
          size_hint=(0.8, 0.4)).open()

  def _yazilari_buyut(self):
    self.yazi_boyutu = min(self.yazi_boyutu + 4, veri.YAZI_BOYUTU_MAKS)
    self._paneli_tazele()


def _hex_to_rgba(deger):
  deger = deger.lstrip("#")
  r, g, b = (int(deger[i:i + 2], 16) / 255 for i in (0, 2, 4))
  return (r, g, b, 1)


if __name__ == "__main__":
  NavigasyonApp().run()
