"""Yerel MP3 ve isteğe bağlı Android çevrimdışı Türkçe seslendirme."""
import os

from kivy.clock import Clock
from kivy.core.audio import SoundLoader
from kivy.utils import platform

import veri


class SesYoneticisi:
  def __init__(self, durum_bildir):
    self.durum_bildir = durum_bildir
    self._ses = None
    self._tts = None
    self._dinleyici = None
    self._hazir = False
    self._baslatiliyor = platform == "android"
    self._bekleyen = None
    self._kapali = False
    if self._baslatiliyor:
      self._android_baslat()

  def _android_baslat(self):
    try:
      from android.runnable import run_on_ui_thread
      from jnius import autoclass, PythonJavaClass, java_method
      yonetici = self

      class Dinleyici(PythonJavaClass):
        __javainterfaces__ = ["android/speech/tts/TextToSpeech$OnInitListener"]
        __javacontext__ = "app"

        @java_method("(I)V")
        def onInit(self, durum):
          Clock.schedule_once(lambda *_: yonetici._tts_hazir(durum), 0)

      self._dinleyici = Dinleyici()

      @run_on_ui_thread
      def baslat():
        if self._kapali:
          return
        try:
          tts_sinif = autoclass("android.speech.tts.TextToSpeech")
          activity = autoclass("org.kivy.android.PythonActivity").mActivity
          self._tts = tts_sinif(activity, self._dinleyici)
        except Exception as hata:
          print("TTS başlatılamadı:", hata)
          Clock.schedule_once(lambda *_: self._tts_hazir(-1), 0)

      baslat()
    except Exception as hata:
      print("Android TTS kullanılamıyor:", hata)
      self._baslatiliyor = False

  def _tts_hazir(self, durum):
    if self._kapali:
      return
    self._baslatiliyor = False
    try:
      if durum == 0 and self._tts is not None:
        sesler = self._tts.getVoices()
        if sesler is not None:
          it = sesler.iterator()
          while it.hasNext():
            ses = it.next()
            ozellikler = ses.getFeatures()
            yuklu = ozellikler is None or not ozellikler.contains("notInstalled")
            if (ses.getLocale().getLanguage() == "tr"
                and not ses.isNetworkConnectionRequired() and yuklu):
              if self._tts.setVoice(ses) == 0:
                self._tts.setSpeechRate(0.9)
                self._hazir = True
                break
    except Exception as hata:
      print("Çevrimdışı Türkçe ses seçilemedi:", hata)

    bekleyen, self._bekleyen = self._bekleyen, None
    if bekleyen:
      self.cal(bekleyen)

  def durdur(self):
    self._bekleyen = None
    if self._ses is not None:
      try:
        self._ses.stop()
        self._ses.unload()
      except Exception as hata:
        print("MP3 durdurulamadı:", hata)
      self._ses = None
    if self._tts is not None and self._hazir:
      try:
        self._tts.stop()
      except Exception:
        pass

  def cal(self, ses_id):
    if self._kapali:
      return
    metin = veri.SES_METINLERI.get(ses_id)
    if not metin:
      return
    # Bütün çağrılar Kivy'nin arayüz iş parçacığındadır; geçmiş
    # ekranlardan gecikmeli sesler ve üst üste oynatma oluşmaz.
    self.durdur()
    self.durum_bildir("")
    yol = veri.ses_yolu(ses_id)
    if os.path.isfile(yol):
      try:
        self._ses = SoundLoader.load(yol)
        if self._ses is not None:
          self._ses.play()
          return
      except Exception as hata:
        print("Ses dosyası oynatılamadı:", hata)
    if self._hazir:
      try:
        sonuc = self._tts.speak(metin, 0, None, "navigasyon")
        if sonuc == 0:
          return
      except Exception as hata:
        print("Çevrimdışı seslendirme hatası:", hata)
    elif self._baslatiliyor:
      self._bekleyen = ses_id
      return
    # Yanlış kaydı çalmak veya internet isteyen sese geçmek yerine
    # doğru talimat zaten yazılı olarak ekranda gösterilir.
    self.durum_bildir("Çevrimdışı Türkçe ses kullanılamıyor. Yazılı yönlendirmeyi takip edin.")

  def kapat(self):
    self._kapali = True
    self.durdur()
    if self._tts is not None:
      try:
        self._tts.shutdown()
      except Exception:
        pass
      self._tts = None
