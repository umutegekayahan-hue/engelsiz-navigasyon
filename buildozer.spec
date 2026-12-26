[app]

# Uygulama adı ve paket bilgileri
title = Engelsiz Navigasyon
package.name = engelsiznavigasyon
package.domain = org.teknofest

source.dir = .
source.exclude_dirs = tests
source.include_exts = py,png,jpg,jpeg,kv,atlas,mp3,json,xml

version = 1.1

# Gereksinimler: Kivy + resim + Android köprüsü
requirements = python3,kivy,pillow,pyjnius,android

orientation = landscape
fullscreen = 0

# Kamera izni (QR okuma için). QR kullanılmasa da zarar vermez.
android.permissions = CAMERA
android.extra_manifest_xml = tts_manifest.xml

# Google Play hedef API seviyesi (yeni uygulamalar için güncel gereklilik)
android.api = 36
android.minapi = 24
android.ndk = 29
android.archs = arm64-v8a, armeabi-v7a

android.accept_sdk_license = True
# Build-tools surumunu acikca belirt: buildozer aksi halde listedeki en yuksek
# RC surumu (orn. 38.0.0rc2) secip indiremiyor -> "Aidl not found".
android.build_tools_version = 36.0.0
android.entrypoint = org.kivy.android.PythonActivity
p4a.bootstrap = sdl2
# p4a'nin "master" dali pip 26.3 ile bozuk (capture_logging ImportError).
# Duzeltme develop dalinda; bu yuzden develop kullaniyoruz.
p4a.branch = develop

# Uygulamanın simgesi (varsa)
# icon.filename = %(source.dir)s/icon.png

# Açılış ekranı
# presplash.filename = %(source.dir)s/presplash.png
