"""Engelsiz Navigasyon Sistemi - Kivy (Android / masaüstü) sürümü.

Tüm mantık ve koordinatlar veri.py'de. Bu dosya yalnızca arayüz:
harita, rota çizimi, butonlar, seslendirme.

Masaüstünde denemek için:  python main.py
"""

import math

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Ellipse, Line
from kivy.metrics import dp
from kivy.properties import StringProperty
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.screenmanager import Screen, ScreenManager
from kivy.uix.spinner import Spinner, SpinnerOption
from kivy.uix.widget import Widget

import veri
from ses import SesYoneticisi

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
  """Rota ve konum, yeniden boyutlandırmada da aynı haritaya sabitlenir."""

  def __init__(self, **kwargs):
    super().__init__(**kwargs)
    self.kat_id = None
    self.mekanlar = {}
    self._yazi_boyutu = 9
    self._rota = []
    self._rota_rengi = "mavi"
    self._konum = None
    self._merkez = None
    self._dalga = None
    self._dalga_renk = None
    self._animasyon = None
    self._zaman = 0
    self.img = Image(allow_stretch=True, keep_ratio=True)
    self.add_widget(self.img)
    self.rota_katmani = Widget()
    self.add_widget(self.rota_katmani)
    self.overlay = Widget()
    self.add_widget(self.overlay)
    self.konum_katmani = Widget()
    self.add_widget(self.konum_katmani)
    self._cizim = Clock.create_trigger(self._yeniden_ciz, 0)
    self.bind(pos=self._cizim, size=self._cizim)
    self.img.bind(texture_size=self._cizim)

  def yukle(self, kat_id, yazi_boyutu=9):
    self.temizle()
    self.kat_id = kat_id
    self.mekanlar = dict(veri.KATLAR[kat_id]["mekanlar"])
    self._yazi_boyutu = yazi_boyutu
    yol = veri.harita_yolu(veri.KATLAR[kat_id]["dosya"])
    if self.img.source != yol:
      self.img.source = yol
    self._cizim()

  def temizle(self):
    self._rota = []
    self._konum = None
    self._merkez = self._dalga = self._dalga_renk = None
    self.rota_katmani.canvas.clear()
    self.konum_katmani.canvas.clear()
    if self._animasyon is not None:
      self._animasyon.cancel()
      self._animasyon = None

  def _olcek(self):
    w, h = self.size
    rw, rh = self.img.texture_size
    oran = min(w / rw, h / rh)
    return (oran, self.x + (w - rw * oran) / 2,
            self.y + (h - rh * oran) / 2)

  def _donustur(self, nokta):
    oran, kx, ky = self._olcek()
    px, py = nokta
    return kx + px * oran, ky + (self.img.texture_size[1] - py) * oran

  def _yeniden_ciz(self, *_):
    # Eski katın etiketlerini/canvas talimatlarını tamamen kaldır.
    self.overlay.clear_widgets()
    self.overlay.canvas.clear()
    self.rota_katmani.canvas.clear()
    self.konum_katmani.canvas.clear()
    self._merkez = self._dalga = self._dalga_renk = None
    if self.kat_id is None or not all(self.img.texture_size):
      return
    if len(self._rota) >= 2:
      noktalar = [self._donustur(nokta) for nokta in self._rota]
      duz = [koordinat for nokta in noktalar for koordinat in nokta]
      with self.rota_katmani.canvas:
        Color(1, 1, 1, 0.95)
        Line(points=duz, width=dp(5), joint="round", cap="round")
        Color(*ROTA_RENK.get(self._rota_rengi, ROTA_RENK["mavi"]))
        Line(points=duz, width=dp(3.5), joint="round", cap="round")
        Color(1, 1, 1, 1)
        for ok in veri.rota_oklari(noktalar, dp(34), dp(5), dp(3)):
          Line(points=ok, width=dp(1.4), cap="round", joint="round")
    for isim, bilgi in self.mekanlar.items():
      kx, ky = self._donustur(bilgi["konum"])
      kkx, kky = self._donustur(bilgi["kapi"])
      with self.overlay.canvas:
        Color(*SARI)
        Ellipse(pos=(kkx - dp(3), kky - dp(3)), size=(dp(6), dp(6)))
        Color(0.65, 0.12, 0.12, 1)
        Ellipse(pos=(kx - dp(4), ky - dp(4)), size=(dp(8), dp(8)))
      etiket = Label(
          text=isim, font_size=f"{max(self._yazi_boyutu, 8) * 1.6}sp",
          color=(0, 0, 0, 1), size_hint=(None, None), bold=True,
          outline_width=1, outline_color=(1, 1, 1, 1),
      )
      etiket.texture_update()
      etiket.size = etiket.texture_size
      etiket.pos = (kx - etiket.width / 2, ky + dp(11))
      self.overlay.add_widget(etiket)
    if self._konum is not None:
      x, y = self._donustur(self._konum)
      self._merkez = (x, y)
      with self.konum_katmani.canvas:
        self._dalga_renk = Color(0.02, 0.55, 0.24, 0.55)
        self._dalga = Line(circle=(x, y, dp(14)), width=dp(2.5))
        Color(1, 1, 1, 1)
        Ellipse(pos=(x-dp(11), y-dp(11)), size=(dp(22), dp(22)))
        Color(0.02, 0.53, 0.22, 1)
        Ellipse(pos=(x-dp(8), y-dp(8)), size=(dp(16), dp(16)))
        Color(1, 1, 1, 1)
        Ellipse(pos=(x-dp(2.5), y-dp(2.5)), size=(dp(5), dp(5)))
      if self._animasyon is None:
        self._zaman = 0
        self._animasyon = Clock.schedule_interval(self._nabiz, 1/25)
      self._nabiz(0)

  def _nabiz(self, dt):
    if self._merkez is None or self._dalga is None:
      return
    self._zaman = (self._zaman + dt) % 1.8
    t = (1 - math.cos(2 * math.pi * self._zaman / 1.8)) / 2
    x, y = self._merkez
    self._dalga.circle = (x, y, dp(14 + 10*t))
    self._dalga_renk.a = 0.7 - 0.45*t

  def rota_ciz(self, baslangic, hedef, renk="mavi"):
    self._rota = veri.rota_noktalari(baslangic, hedef)
    self._rota_rengi = renk
    self._cizim()

  def halka_ciz(self, konum):
    self._konum = konum
    self._cizim()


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
    self.app.tema_uygula(self)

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
        on_release=lambda *_: self.app.geri(),
    ))
    self.add_widget(kutu)

  def _ek_bina(self, *_):
    if self.app.engelli_modu:
      self.app.uyari("Erişim Kısıtlı", "Ek binada rampa bulunmamaktadır.")
    else:
      self.app.haritaya_gec(veri.EK_BINA)

  def on_pre_enter(self, *_):
    self.app.ses_cal("bulundugun_bina_sec")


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
        on_release=lambda *_: self.app.geri(),
    ))
    self.add_widget(self.kutu)

  def on_pre_enter(self, *_):
    self.butonlar.clear_widgets()
    for kat in veri.kat_listesi(self.app.engelli_modu):
      renk = veri.KAT_RENKLERI[kat]
      self.butonlar.add_widget(Button(
          text=veri.kat_adi(kat), font_size="22sp",
          background_color=_hex_to_rgba(renk),
          on_release=lambda _b, k=kat: self.app.haritaya_gec(k),
      ))
    if self.app.engelli_modu:
      self.butonlar.add_widget(Label(
          text="Engelli modunda yalnızca zemin kat kullanılabilir.",
          font_size="14sp", color=(0.1, 0.2, 0.8, 1),
      ))
    self.app.tema_uygula(self)
    self.app.ses_cal("kat_sec")


class HaritaEkrani(Screen):
  """Harita + yönlendirme paneli."""

  def __init__(self, app, **kwargs):
    super().__init__(name="harita", **kwargs)
    self.app = app
    kok = BoxLayout(orientation="horizontal")
    self.harita = HaritaAlani()
    kok.add_widget(self.harita)
    panel = BoxLayout(orientation="vertical", size_hint=(None, 1),
                      width=dp(260), padding=dp(8), spacing=dp(5))
    self.panel = panel

    panel.add_widget(Button(
        text="< Geri", size_hint=(1, 0.12), background_color=GRI,
        font_size="16sp", on_release=lambda *_: self.app.haritadan_geri(),
    ))
    self.baslik = Label(text="YÖNLENDİRME", font_size="16sp", bold=True,
                        size_hint=(1, 0.16), halign="center", valign="middle")
    self.baslik.bind(size=lambda w, *_: setattr(w, "text_size", w.size))
    panel.add_widget(self.baslik)
    self.engelli_lbl = Label(text="", font_size="13sp", size_hint=(1, 0.07))
    panel.add_widget(self.engelli_lbl)
    self.soru = Label(text="...", font_size="16sp", size_hint=(1, 0.30),
                      halign="center", valign="middle")
    self.soru.bind(size=lambda w, *_: setattr(w, "text_size", w.size))
    panel.add_widget(self.soru)

    self.kat_kutusu = BoxLayout(size_hint=(1, 0.13), spacing=dp(4))
    self.kat_kutusu.add_widget(Button(
        text="<", size_hint_x=0.22, background_color=GRI,
        on_release=lambda *_: self._kat_kaydir(-1)))
    self.kat_lbl = Label(text="Zemin Kat", font_size="16sp", bold=True)
    self.kat_kutusu.add_widget(self.kat_lbl)
    self.kat_kutusu.add_widget(Button(
        text=">", size_hint_x=0.22, background_color=GRI,
        on_release=lambda *_: self._kat_kaydir(1)))
    panel.add_widget(self.kat_kutusu)

    self.spinner = Spinner(text="Seçiniz", values=[], size_hint=(1, 0.16),
                           font_size="15sp", background_color=GRI,
                           option_cls=OkunabilirSecenek)
    panel.add_widget(self.spinner)
    self.btn_onayla = Button(
        text="ONAYLA", size_hint=(1, 0.16), font_size="16sp",
        background_color=YESIL, on_release=lambda *_: self._onayla(),
    )
    panel.add_widget(self.btn_onayla)
    self.btn_evet = Button(
        text="EVET, ULAŞTIM", size_hint=(1, 0.16), font_size="16sp",
        background_color=YESIL, on_release=lambda *_: self.app.ilerle(),
    )
    self.btn_hayir = Button(
        text="HAYIR, ULAŞMADIM", size_hint=(1, 0.16), font_size="15sp",
        background_color=KIRMIZI,
        on_release=lambda *_: self.app.ulasamama_penceresi(),
    )
    panel.add_widget(self.btn_evet)
    panel.add_widget(self.btn_hayir)
    self.ses_uyari = Label(text="", font_size="12sp", halign="center",
                          valign="middle", size_hint=(1, 0.13))
    self.ses_uyari.bind(size=lambda w, *_: setattr(w, "text_size", w.size))
    panel.add_widget(self.ses_uyari)
    self.app.bind(ses_durum=self._ses_durum_degisti)
    panel.add_widget(Button(
        text="ACİL ÇIKIŞ", size_hint=(1, 0.16), font_size="16sp",
        bold=True, background_color=KOYU_KIRMIZI,
        on_release=lambda *_: self.app.acil_durum(),
    ))
    kok.add_widget(panel)
    self.add_widget(kok)

  @staticmethod
  def _goster(bilesen, gorunur, oran):
    bilesen.opacity = 1 if gorunur else 0
    bilesen.disabled = not gorunur
    bilesen.size_hint_y = oran if gorunur else 0

  def _ses_durum_degisti(self, _app, mesaj):
    self.ses_uyari.text = mesaj
    self._goster(self.ses_uyari, bool(mesaj), 0.15)

  def _kat_kaydir(self, yon):
    self.app.hedef_kat_kaydir(yon)
    self.kat_lbl.text = veri.kat_adi(self.app.secili_hedef_kat)
    self.spinner.values = veri.hedef_mekan_listesi(
        self.app.secili_hedef_kat, self.app.engelli_modu
    )
    self.spinner.text = "Seçiniz"

  def _onayla(self):
    self.app.onayla(self.spinner.text)

  def on_pre_enter(self, *_):
    self.guncelle()

  def on_pre_leave(self, *_):
    self.harita.temizle()

  def guncelle(self):
    app = self.app
    self.harita.yukle(app.su_anki_kat, app.yazi_boyutu)
    self.baslik.text = f"{veri.kat_adi(app.su_anki_kat)}\nYÖNLENDİRME"
    self.engelli_lbl.text = "Engelsiz Mod" if app.engelli_modu else ""
    self._goster(self.engelli_lbl, app.engelli_modu, 0.07)
    self._ses_durum_degisti(app, app.ses_durum)
    self.arayuzu_kur()
    app.tema_uygula(self)

  def arayuzu_kur(self):
    app = self.app
    self._goster(self.btn_evet, False, 0.16)
    self._goster(self.btn_hayir, False, 0.16)
    self._goster(self.spinner, False, 0.16)
    self._goster(self.btn_onayla, False, 0.16)
    self._goster(self.kat_kutusu, False, 0.13)
    self.spinner.text = "Seçiniz"
    if app.baslangic_verisi:
      self.harita.halka_ciz(app.baslangic_verisi["konum"])

    if app.acil_durum_aktif:
      hedef = veri.acil_cikis_hedefi(
          app.su_anki_kat, app.mekanlar, app.baslangic_verisi["konum"]
      )
      if hedef is None:
        anahtar = ("cikis_yok" if app.su_anki_kat in (1, veri.EK_BINA)
                   else "merdiven_bulunamadi")
        self.soru.text = veri.SES_METINLERI[anahtar]
        return
      self.harita.rota_ciz(app.baslangic_verisi, hedef, "kirmizi")
      if app.su_anki_kat in (1, veri.EK_BINA):
        self.soru.text = "Haritada gösterilen çıkışa ulaştınız mı?"
        self.btn_evet.text = "EVET, ULAŞTIM"
      else:
        self.soru.text = "Gösterilen merdivene ulaşıp bir alt kata indiniz mi?"
        self.btn_evet.text = "ALT KATA İNDİM"
      self._goster(self.btn_evet, True, 0.16)
      return

    if app.hedef_kat_id is not None and app.asama in (2, 3):
      if app.su_anki_kat == app.hedef_kat_id:
        self.harita.rota_ciz(
            app.baslangic_verisi, app.mekanlar[app.hedef_mekan_adi], "mavi"
        )
        self.soru.text = f"{app.hedef_mekan_adi} hedefine ulaştınız mı?"
        self.btn_evet.text = "EVET, ULAŞTIM"
        self._goster(self.btn_hayir, True, 0.16)
      else:
        merdiven = app.mekanlar.get(veri.MERDIVEN)
        if merdiven is None:
          self.soru.text = veri.SES_METINLERI["merdiven_bulunamadi"]
          return
        self.harita.rota_ciz(app.baslangic_verisi, merdiven, "mavi")
        sonraki = veri.sonraki_kat(app.su_anki_kat, app.hedef_kat_id)
        self.soru.text = f"Bir sonraki kat: {veri.kat_adi(sonraki)}.\nKat değiştirdiniz mi?"
        self.btn_evet.text = "KAT DEĞİŞTİRDİM"
      self._goster(self.btn_evet, True, 0.16)
      return

    if app.asama == 0:
      self.soru.text = "Lütfen bulunduğunuz konumu seçiniz:"
      self.spinner.values = list(app.hedef_mekanlar)
    else:
      self.soru.text = "Nereye gitmek istiyorsunuz?"
      if app.su_anki_kat != veri.EK_BINA:
        self._goster(self.kat_kutusu, True, 0.13)
        self.kat_lbl.text = veri.kat_adi(app.secili_hedef_kat)
        self.spinner.values = veri.hedef_mekan_listesi(
            app.secili_hedef_kat, app.engelli_modu
        )
      else:
        self.spinner.values = list(app.hedef_mekanlar)
    self._goster(self.spinner, True, 0.16)
    self._goster(self.btn_onayla, True, 0.16)


class OkunabilirSecenek(SpinnerOption):
  def __init__(self, **kwargs):
    super().__init__(**kwargs)
    self.background_normal = self.background_down = ""
    self.background_color = (0.12, 0.17, 0.25, 1)
    self.color = (1, 1, 1, 1)
    self.font_size = "15sp"
    self.height = dp(44)


class QrEkrani(Screen):
  """QR geliştirmesi bitene dek manuel girişe yönlendirir."""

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
        on_release=lambda *_: self.app.geri(),
    ))
    self.add_widget(kutu)

  def on_pre_enter(self, *_):
    self.app.ses_durdur()
    self.durum.text = (
        "QR kod okuyucu henüz tamamlanmadı.\n"
        "Manuel giriş ile devam edebilirsiniz."
    )


# ---------------------------------------------------------------------------
# UYGULAMA
# ---------------------------------------------------------------------------
class NavigasyonApp(App):
  ses_durum = StringProperty("")

  def build(self):
    self.title = "Engelsiz Navigasyon Sistemi"
    self.engelli_modu = False
    self.tema_modu = "aydinlik"
    self.yazi_boyutu = 9
    self.ekran_gecmisi = []
    self._popup = None
    self.su_anki_kat = 1
    self.mekanlar = {}
    self.hedef_mekanlar = {}
    self._durum_temizle(1)
    self._ses_yoneticisi = SesYoneticisi(
        lambda mesaj: setattr(self, "ses_durum", mesaj)
    )
    self.sm = ScreenManager()
    self.sm.add_widget(GirisEkrani(self))
    self.sm.add_widget(BinaEkrani(self))
    self.sm.add_widget(KatEkrani(self))
    self.sm.add_widget(HaritaEkrani(self))
    self.sm.add_widget(QrEkrani(self))
    self.tema_degistir(self.tema_modu)
    Window.bind(on_keyboard=self._sistem_geri)
    return self.sm

  def ses_cal(self, ses_id):
    self._ses_yoneticisi.cal(ses_id)

  def ses_durdur(self):
    self._ses_yoneticisi.durdur()
    self.ses_durum = ""

  def on_stop(self):
    Window.unbind(on_keyboard=self._sistem_geri)
    self._ses_yoneticisi.kapat()

  def on_pause(self):
    self.ses_durdur()
    return True

  def _ekran_gec(self, ad):
    if self.sm.current == ad:
      return
    self.ses_durdur()
    self.ekran_gecmisi.append(self.sm.current)
    self.sm.current = ad

  def bina_secim_ekranina_gec(self):
    self._ekran_gec("bina")

  def kat_secim_ekranina_gec(self):
    self._ekran_gec("kat")

  def qr_ekranina_gec(self):
    self._ekran_gec("qr")

  def geri(self):
    if not self.ekran_gecmisi:
      return False
    if self.sm.current == "harita":
      self._durum_temizle(1)
    self.ses_durdur()
    self.sm.current = self.ekran_gecmisi.pop()
    return True

  def _sistem_geri(self, _window, key, *_):
    if key != 27:
      return False
    if self._popup is not None:
      self._popup.dismiss()
      return True
    # Açılır oda listesi varsa önce onu kapat.
    if self.sm.current == "harita":
      spinner = self.sm.get_screen("harita").spinner
      if spinner.is_open:
        spinner.is_open = False
        return True
    return self.geri()

  def haritadan_geri(self):
    return self.geri()

  def _durum_temizle(self, kat_id):
    self.asama = 0
    self.baslangic_verisi = None
    self.baslangic_belirlendi = False
    self.baslangic_adi = None
    self.hedef_kat_id = None
    self.hedef_mekan_adi = None
    self.acil_durum_aktif = False
    self.secili_hedef_kat = kat_id

  def haritaya_gec(self, kat_id, merdivenden=False):
    if kat_id not in veri.KATLAR:
      return False
    if self.engelli_modu and kat_id != 1:
      return False
    mekanlar = dict(veri.KATLAR[kat_id]["mekanlar"])
    if merdivenden:
      if veri.MERDIVEN not in mekanlar:
        self.uyari("Uyarı", veri.SES_METINLERI["merdiven_bulunamadi"])
        self.ses_cal("merdiven_bulunamadi")
        return False
      self.baslangic_verisi = mekanlar[veri.MERDIVEN]
      self.baslangic_adi = veri.MERDIVEN
      self.baslangic_belirlendi = True
    else:
      self._durum_temizle(kat_id)
    self.su_anki_kat = kat_id
    self.mekanlar = mekanlar
    self.hedef_mekanlar = veri.engelli_haric_mekanlar(mekanlar, self.engelli_modu)
    # ScreenManager aynı ekran adı atandığında on_pre_enter tetiklemez.
    # Kat değişiminde haritayı, başlığı ve paneli açıkça yenile.
    if self.sm.current == "harita":
      self._paneli_tazele()
    else:
      self._ekran_gec("harita")
    if not merdivenden:
      self.ses_cal("neredesiniz")
    return True

  def tema_degistir(self, tema):
    self.tema_modu = tema
    Window.clearcolor = (0.09, 0.12, 0.16, 1) if tema == "karanlik" else (0.95, 0.96, 0.98, 1)
    self.tema_uygula(self.sm)

  def tema_uygula(self, kok):
    # Harita üzerindeki etiketlerin kendi kontrastı korunmalı.
    if isinstance(kok, HaritaAlani):
      return
    if isinstance(kok, Button):
      kok.background_normal = kok.background_down = ""
      renk = kok.background_color
      parlaklik = sum(a * (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
                       for a, c in zip((0.2126, 0.7152, 0.0722), renk[:3]))
      kok.color = (0, 0, 0, 1) if parlaklik > 0.179 else (1, 1, 1, 1)
    elif isinstance(kok, Label):
      kok.color = ((0.96, 0.97, 0.99, 1) if self.tema_modu == "karanlik"
                   else (0.07, 0.10, 0.15, 1))
    for cocuk in kok.children:
      self.tema_uygula(cocuk)

  def _popup_goster(self, popup):
    self._popup = popup
    popup.bind(on_dismiss=lambda *_: setattr(self, "_popup", None))
    popup.open()

  def uyari(self, baslik, mesaj):
    etiket = Label(text=mesaj, halign="center", valign="middle",
                   color=(1, 1, 1, 1))
    etiket.bind(size=lambda w, *_: setattr(w, "text_size", w.size))
    self._popup_goster(Popup(title=baslik, content=etiket, size_hint=(0.8, 0.4)))

  def hedef_kat_kaydir(self, yon):
    if self.asama != 1 or self.su_anki_kat == veri.EK_BINA:
      return
    katlar = veri.kat_listesi(self.engelli_modu)
    if self.secili_hedef_kat not in katlar:
      self.secili_hedef_kat = self.su_anki_kat
    if self.secili_hedef_kat not in katlar:
      self.secili_hedef_kat = katlar[0]
    i = katlar.index(self.secili_hedef_kat)
    self.secili_hedef_kat = katlar[(i + yon) % len(katlar)]

  def onayla(self, secim):
    if secim in (None, "", "Seçiniz"):
      return False
    if self.asama == 0:
      if secim not in self.hedef_mekanlar:
        return False
      self.baslangic_verisi = self.mekanlar[secim]
      self.baslangic_adi = secim
      self.baslangic_belirlendi = True
      self.asama = 1
      self.secili_hedef_kat = self.su_anki_kat
      self._paneli_tazele()
      self.ses_cal("hedef_sec")
      return True

    if self.asama != 1 or self.baslangic_verisi is None:
      return False
    hedef_kat = self.su_anki_kat if self.su_anki_kat == veri.EK_BINA else self.secili_hedef_kat
    # Hedefi BULUNULAN katta değil, seçilen hedef katta doğrula.
    if hedef_kat not in veri.KATLAR:
      return False
    if self.engelli_modu and hedef_kat != 1:
      return False
    if secim not in veri.hedef_mekan_listesi(hedef_kat, self.engelli_modu):
      return False
    if hedef_kat == self.su_anki_kat and secim == self.baslangic_adi:
      self.uyari("Konum", "Zaten bu konumdasınız. Başka bir hedef seçiniz.")
      self.ses_cal("hedef_sec")
      return False
    self.hedef_kat_id = hedef_kat
    self.hedef_mekan_adi = secim
    self.asama = 2 if hedef_kat == self.su_anki_kat else 3
    self._paneli_tazele()
    self._rota_sesi()
    return True

  def _rota_sesi(self):
    if self.su_anki_kat == self.hedef_kat_id:
      self.ses_cal("rota_takip")
    elif veri.MERDIVEN in self.mekanlar:
      self.ses_cal("kat_degistir")
    else:
      self.ses_cal("merdiven_bulunamadi")

  def ilerle(self):
    if self.acil_durum_aktif:
      hedef = veri.acil_cikis_hedefi(
          self.su_anki_kat, self.mekanlar, self.baslangic_verisi["konum"]
      )
      if hedef is None:
        return False
      yeni = veri.alt_kat(self.su_anki_kat)
      if yeni is None:
        self._durum_temizle(self.su_anki_kat)
        self._paneli_tazele()
        self.ses_cal("acil_ulasildi")
        return True
      if self.haritaya_gec(yeni, merdivenden=True):
        if yeni == 1:
          self.ses_cal("acil_alt_kat")
        else:
          self.ses_cal("acil_merdiven")
        return True
      return False

    if self.asama not in (2, 3) or self.hedef_kat_id is None:
      return False
    if self.su_anki_kat != self.hedef_kat_id:
      yeni = veri.sonraki_kat(self.su_anki_kat, self.hedef_kat_id)
      if yeni is None or veri.MERDIVEN not in self.mekanlar:
        return False
      onceki_asama = self.asama
      self.asama = 2 if yeni == self.hedef_kat_id else 3
      if not self.haritaya_gec(yeni, merdivenden=True):
        self.asama = onceki_asama
        return False
      self._rota_sesi()
      return True

    # Kullanıcı ulaştığını onayladı: yeni başlangıç son onaylanan oda.
    self.baslangic_adi = self.hedef_mekan_adi
    self.baslangic_verisi = self.mekanlar[self.baslangic_adi]
    self.baslangic_belirlendi = True
    self.hedef_mekan_adi = self.hedef_kat_id = None
    self.secili_hedef_kat = self.su_anki_kat
    self.asama = 1
    self._paneli_tazele()
    self.ses_cal("hedefe_ulasildi")
    return True

  def _paneli_tazele(self):
    self.sm.get_screen("harita").guncelle()

  def acil_durum(self):
    if not self.baslangic_verisi:
      self.uyari("Uyarı", "Lütfen önce nerede olduğunuzu seçin!")
      return
    self.acil_durum_aktif = True
    self.hedef_kat_id = self.hedef_mekan_adi = None
    self.asama = 0
    self._paneli_tazele()
    hedef = veri.acil_cikis_hedefi(
        self.su_anki_kat, self.mekanlar, self.baslangic_verisi["konum"]
    )
    if hedef is None:
      self.ses_cal("cikis_yok" if self.su_anki_kat in (1, veri.EK_BINA)
                  else "merdiven_bulunamadi")
    else:
      self.ses_cal("acil_durum" if self.su_anki_kat in (1, veri.EK_BINA)
                  else "acil_merdiven")

  def ulasamama_penceresi(self):
    icerik = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(8))
    icerik.add_widget(Label(text="Ulaşamamanızın sebebi nedir?"))
    icerik.add_widget(Button(
        text="Yazılar çok küçük (Büyüt)", size_hint=(1, 0.5),
        on_release=lambda *_: self._yazilari_buyut(),
    ))
    self._popup_goster(Popup(title="Geri Bildirim", content=icerik, size_hint=(0.8, 0.4)))

  def _yazilari_buyut(self):
    self.yazi_boyutu = min(self.yazi_boyutu + 4, veri.YAZI_BOYUTU_MAKS)
    self._paneli_tazele()
    if self._popup is not None:
      self._popup.dismiss()


def _hex_to_rgba(deger):
  deger = deger.lstrip("#")
  r, g, b = (int(deger[i:i + 2], 16) / 255 for i in (0, 2, 4))
  return (r, g, b, 1)


if __name__ == "__main__":
  NavigasyonApp().run()
