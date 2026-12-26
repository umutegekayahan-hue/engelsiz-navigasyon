"""Regresyon: Kivy/Android gerektirmeyen uygulama mantığı ve veri testleri."""
import math
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import veri

# Gerçek yöntemleri çağırırız. Yalnızca Kivy'nin grafik/Android bağımlılıkları
# yer tutucudur; bu, gerçek bir dokunmatik ekran/MP3 testi değildir.
class KivyWidget:
  pass


def ui_modulleri():
  moduller = {}
  def mod(ad, **kwargs):
    moduller[ad] = types.ModuleType(ad)
    for k, v in kwargs.items():
      setattr(moduller[ad], k, v)
  mod("kivy")
  mod("kivy.app", App=KivyWidget)
  mod("kivy.clock", Clock=Mock())
  mod("kivy.core")
  mod("kivy.core.window", Window=Mock())
  mod("kivy.core.audio", SoundLoader=Mock())
  mod("kivy.graphics", Color=Mock(), Ellipse=Mock(), Line=Mock())
  mod("kivy.metrics", dp=lambda v: v)
  mod("kivy.properties", StringProperty=lambda v: v)
  mod("kivy.utils", platform="linux")
  mod("kivy.uix")
  for module, cls in [
      ("boxlayout", "BoxLayout"), ("button", "Button"),
      ("floatlayout", "FloatLayout"), ("image", "Image"), ("label", "Label"),
      ("popup", "Popup"), ("widget", "Widget")]:
    mod("kivy.uix." + module, **{cls: KivyWidget})
  mod("kivy.uix.screenmanager", Screen=KivyWidget, ScreenManager=KivyWidget)
  mod("kivy.uix.spinner", Spinner=KivyWidget, SpinnerOption=KivyWidget)
  return moduller


with patch.dict(sys.modules, ui_modulleri()):
  import main
  import ses


class HaritaTaklidi:
  def __init__(self):
    self.yuklenen = []
    self.rota = None
    self.konum = None
  def yukle(self, kat, _boyut):
    self.yuklenen.append(kat)
    self.rota = self.konum = None
  def rota_ciz(self, baslangic, hedef, renk):
    self.rota = (baslangic, hedef, renk)
  def halka_ciz(self, konum):
    self.konum = konum


class EkranYoneticisi:
  def __init__(self, harita_ekrani):
    self._current = "giris"
    self.harita_ekrani = harita_ekrani
  @property
  def current(self):
    return self._current
  @current.setter
  def current(self, ad):
    onceki, self._current = self._current, ad
    if onceki != ad and ad == "harita":
      self.harita_ekrani.on_pre_enter()
  def get_screen(self, ad):
    assert ad == "harita"
    return self.harita_ekrani


class NavigasyonTestleri(unittest.TestCase):
  def setUp(self):
    self.app = app = main.NavigasyonApp()
    app.engelli_modu = False
    app.yazi_boyutu = 9
    app.su_anki_kat = 1
    app.ekran_gecmisi = []
    app._popup = None
    app._durum_temizle(1)
    app.ses_cal = Mock()
    app.ses_durdur = Mock()
    app.tema_uygula = Mock()
    app.uyari = Mock()
    self.ekran = ekran = main.HaritaEkrani.__new__(main.HaritaEkrani)
    ekran.app = app
    ekran.harita = HaritaTaklidi()
    for ad in ["btn_evet", "btn_hayir", "spinner", "btn_onayla", "kat_kutusu",
               "baslik", "engelli_lbl", "ses_uyari", "kat_lbl", "soru"]:
      setattr(ekran, ad, types.SimpleNamespace())
    app.sm = EkranYoneticisi(ekran)

  def gir(self, kat=1):
    self.app.bina_secim_ekranina_gec()
    if kat != veri.EK_BINA:
      self.app.kat_secim_ekranina_gec()
    self.assertTrue(self.app.haritaya_gec(kat))

  def konum(self, ad):
    self.assertTrue(self.app.onayla(ad))

  def hedef(self, kat, ad):
    self.app.secili_hedef_kat = kat
    self.assertTrue(self.app.onayla(ad))

  def test_ses_ve_ayni_kat(self):
    self.gir()
    self.app.ses_cal.assert_called_with("neredesiniz")
    self.assertFalse(self.ekran.spinner.disabled)
    self.konum("Büyük Resim Sınıfı")
    self.app.ses_cal.assert_called_with("hedef_sec")
    self.hedef(1, "Müzik Sınıfı")
    self.app.ses_cal.assert_called_with("rota_takip")
    self.assertTrue(self.ekran.spinner.disabled)
    self.assertIsNotNone(self.ekran.harita.rota)
    self.assertTrue(self.app.ilerle())
    self.app.ses_cal.assert_called_with("hedefe_ulasildi")
    self.assertEqual(self.app.asama, 1)
    self.assertEqual(self.app.baslangic_adi, "Müzik Sınıfı")
    self.assertIsNone(self.app.hedef_mekan_adi)
    self.assertIsNone(self.ekran.harita.rota)

  def test_1den_2ye_oda_ve_harita(self):
    self.gir()
    self.konum("Müzik Sınıfı")
    self.ekran._kat_kaydir(1)
    self.assertEqual(self.app.secili_hedef_kat, 2)
    self.assertIn("Felsefe", self.ekran.spinner.values)
    self.assertNotIn("Müzik Sınıfı", self.ekran.spinner.values)
    self.hedef(2, "Felsefe")
    self.app.ses_cal.assert_called_with("kat_degistir")
    self.assertTrue(self.app.ilerle())
    self.assertEqual(self.app.su_anki_kat, 2)
    self.assertEqual(self.ekran.harita.yuklenen[-1], 2)
    self.assertIn("2. Kat", self.ekran.baslik.text)
    self.assertNotIn("Müzik Sınıfı", self.app.mekanlar)
    self.assertEqual(self.app.baslangic_verisi, veri.KATLAR[2]["mekanlar"]["Merdivenler"])
    self.assertEqual(self.ekran.harita.rota[1], veri.KATLAR[2]["mekanlar"]["Felsefe"])
    self.assertEqual(self.app.asama, 2)
    self.app.ses_cal.assert_called_with("rota_takip")

  def test_iki_kat_asamali(self):
    self.gir(1)
    self.konum("Giriş/Çıkış1")
    self.hedef(3, "Robotik Kodlama")
    self.assertTrue(self.app.ilerle())
    self.assertEqual(self.app.su_anki_kat, 2)
    self.assertEqual(self.app.asama, 3)
    self.assertTrue(self.app.ilerle())
    self.assertEqual(self.app.su_anki_kat, 3)
    self.assertEqual(self.app.asama, 2)
    self.assertEqual(self.ekran.harita.yuklenen[-2:], [2, 3])
    self.assertTrue(self.app.ilerle())
    self.assertEqual(self.app.baslangic_adi, "Robotik Kodlama")

  def test_3ten_zemine(self):
    self.gir(3)
    self.konum("D")
    self.hedef(1, "Giriş/Çıkış2")
    self.assertTrue(self.app.ilerle())
    self.assertEqual(self.app.su_anki_kat, 2)
    self.assertTrue(self.app.ilerle())
    self.assertEqual(self.app.su_anki_kat, 1)
    self.assertEqual(self.ekran.harita.yuklenen[-2:], [2, 1])
    self.assertIn("Zemin Kat", self.ekran.baslik.text)

  def test_ayni_isimli_oda_dogru_kattan(self):
    self.gir(1)
    self.konum("Tuvalet")
    self.hedef(2, "Tuvalet")
    self.assertEqual(self.app.hedef_kat_id, 2)
    self.assertTrue(self.app.ilerle())
    self.assertEqual(self.ekran.harita.rota[1], veri.KATLAR[2]["mekanlar"]["Tuvalet"])

  def test_yanlis_oda_kabul_edilmez(self):
    self.gir()
    self.konum("Müzik Sınıfı")
    self.app.secili_hedef_kat = 2
    self.assertFalse(self.app.onayla("Giriş/Çıkış1"))
    self.assertEqual(self.app.asama, 1)

  def test_geri_tek_ekran(self):
    self.gir(2)
    for ad in ["kat", "bina", "giris"]:
      self.assertTrue(self.app.geri())
      self.assertEqual(self.app.sm.current, ad)
    self.assertFalse(self.app.geri())

  def test_kat_degisimleri_gecmisi_sisirmez(self):
    self.gir(1)
    self.konum("Müzik Sınıfı")
    self.hedef(3, "D")
    self.app.ilerle()
    self.app.ilerle()
    self.app.haritadan_geri()
    self.assertEqual(self.app.sm.current, "kat")
    self.assertEqual(self.app.ekran_gecmisi, ["giris", "bina"])

  def test_ek_bina_ve_qr_atlama_gecmisi(self):
    self.app.qr_ekranina_gec()
    self.app.bina_secim_ekranina_gec()
    self.assertTrue(self.app.haritaya_gec(veri.EK_BINA))
    self.konum("Biyoloji Sınıfı")
    self.hedef(veri.EK_BINA, "Fizik Sınıfı")
    self.assertTrue(self.app.ilerle())
    for ad in ["bina", "qr", "giris"]:
      self.assertTrue(self.app.geri())
      self.assertEqual(self.app.sm.current, ad)

  def test_engelsiz_mod_kisitlari(self):
    self.app.engelli_modu = True
    self.gir()
    self.assertNotIn(veri.MERDIVEN, self.ekran.spinner.values)
    self.konum("Müzik Sınıfı")
    self.app.hedef_kat_kaydir(1)
    self.assertEqual(self.app.secili_hedef_kat, 1)
    self.assertFalse(self.app.haritaya_gec(2))
    self.assertFalse(self.app.haritaya_gec(veri.EK_BINA))
    self.assertFalse(self.app.onayla(veri.MERDIVEN))


class VeriTestleri(unittest.TestCase):
  def test_koordinatlar_tum_haritalarda_boyut_icinde(self):
    boyutlar = {1: (517, 538), 2: (630, 630), 3: (657, 652),
                veri.EK_BINA: (1007, 516)}
    for kat, bilgi in veri.KATLAR.items():
      w, h = boyutlar[kat]
      for ad, mekan in bilgi["mekanlar"].items():
        for tip in ["konum", "kapi"]:
          with self.subTest(kat=kat, ad=ad, tip=tip):
            x, y = mekan[tip]
            self.assertTrue(0 <= x <= w and 0 <= y <= h)

  def test_rota_tum_noktalarda_kopuksuz_baslangic_hedef(self):
    for bilgi in veri.KATLAR.values():
      for a in bilgi["mekanlar"].values():
        for b in bilgi["mekanlar"].values():
          noktalar = veri.rota_noktalari(a, b)
          self.assertEqual(noktalar[0], a["konum"])
          self.assertEqual(noktalar[-1], b["konum"])
          self.assertTrue(all(x != y for x, y in zip(noktalar, noktalar[1:])))

  def test_oklar_gercek_ilerleme_yonunde(self):
    for hedef in [(100, 0), (-100, 0), (0, 100), (0, -100), (100, 100)]:
      with self.subTest(hedef=hedef):
        oklar = veri.rota_oklari([(0, 0), hedef])
        self.assertTrue(oklar)
        for a, b, c, d, e, f in oklar:
          dx, dy = c - (a+e)/2, d - (b+f)/2
          self.assertGreater(dx * hedef[0] + dy * hedef[1], 0)
    self.assertEqual(veri.rota_oklari([(1, 1), (1, 1)]), [])

  def test_ses_dosyasi_kok_dizinden_bulunur(self):
    with tempfile.TemporaryDirectory() as klasor:
      yol = Path(klasor, "neredesiniz.mp3")
      yol.touch()
      with patch.object(veri, "__file__", str(Path(klasor, "veri.py"))):
        self.assertEqual(veri.ses_yolu("neredesiniz"), str(yol))


class SesTestleri(unittest.TestCase):
  @patch.object(ses.os.path, "isfile", return_value=False)
  def test_gec_eski_ses_yerine_son_talimat(self, _):
    durumlar = []
    y = ses.SesYoneticisi(durumlar.append)
    y._baslatiliyor = True
    y.cal("neredesiniz")
    y.cal("hedef_sec")
    self.assertEqual(y._bekleyen, "hedef_sec")
    y._baslatiliyor = False
    y._hazir = True
    y._tts = Mock()
    y._tts.speak.return_value = 0
    y.cal(y._bekleyen)
    self.assertEqual(y._tts.speak.call_args.args[0], veri.SES_METINLERI["hedef_sec"])
    self.assertIsNone(y._bekleyen)

  @patch.object(ses.os.path, "isfile", return_value=False)
  def test_yerel_ses_yoksa_uyari(self, _):
    durumlar = []
    y = ses.SesYoneticisi(durumlar.append)
    y.cal("hedef_sec")
    self.assertIn("Çevrimdışı Türkçe ses kullanılamıyor", durumlar[-1])


if __name__ == "__main__":
  unittest.main()
