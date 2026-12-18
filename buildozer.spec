[app]

# Uygulama adı ve paket bilgileri
title = Engelsiz Navigasyon
package.name = engelsiznavigasyon
package.domain = org.teknofest

source.dir = .
source.include_exts = py,png,jpg,jpeg,kv,atlas,mp3,json

version = 1.0

# Gereksinimler: Kivy + resim + Android köprüsü
requirements = python3,kivy,pillow,pyjnius,android

orientation = landscape
fullscreen = 0

# Kamera izni (QR okuma için). QR kullanılmasa da zarar vermez.
android.permissions = CAMERA

# Google Play hedef API seviyesi (yeni uygulamalar için güncel gereklilik)
android.api = 35
android.minapi = 24
android.ndk = 25b
android.archs = arm64-v8a, armeabi-v7a

android.accept_sdk_license = True
android.entrypoint = org.kivy.android.PythonActivity
p4a.bootstrap = sdl2

# Uygulamanın simgesi (varsa)
# icon.filename = %(source.dir)s/icon.png

# Açılış ekranı
# presplash.filename = %(source.dir)s/presplash.png
