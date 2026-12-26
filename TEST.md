# v1.1 test sürümü
QR kod okuma ve QR içeriklerinin üretimi sonraki aşamaya bırakılmıştır.
Bu dal ana sürümden ayrıdır; birleştirme yapılmadan önce telefon testi gerekir.

## Otomatik test
`python -m unittest discover -s tests -v`

Kontroller: kat geçişi ve kat başlığı, katlar arası oda doğrulama, aynı isimli
odalar, geri ekran geçmişi, Engelsiz Mod, ses sırası, yerel ses dosyası yolu,
rota uçları ve ok yönleri. Kivy/Android bağımlılıkları testte taklit edilir;
gerçek ses, dokunmatik ekran, animasyon ve Android derlemesi ayrıca sınanmalıdır.

## Samsung Galaxy M52 5G üzerinde kontrol listesi
- Aydınlık ve karanlık modda giriş, bina, kat ve harita yazılarını kontrol edin.
- Zemin katta bir başlangıç seçin. Önce bulunduğunuz konumu, sonra hedefi
  seçmenizi isteyen farklı sesleri duyun.
- Zemin kattan 2. kattaki yalnızca o katta bulunan bir odayı seçin.
  Kat değiştirdiniz onayından sonra harita, oda etiketleri, başlık ve rota
  birlikte yeni kata geçmelidir.
- Zemin → 3. kat ve 3. kat → zemin senaryosunu birer kat ilerleyerek deneyin.
- Bir hedefe vardığınızda yeni başlangıç son onaylanan oda olmalıdır.
- Geri tuşuyla harita → kat → bina → giriş sırasını ve ek bina akışını deneyin.
- Yeşil konum halkası rota çizilirken de görünür olmalı; oklar hedefe bakmalıdır.
- Uçak modunda yeni sesli talimatların çalışıp çalışmadığını kontrol edin.
  Yeni talimatlar için önceden kurulu, internete ihtiyaç duymayan Türkçe
  Android seslendirme sesi gerekir. Eski doğru MP3 kayıtları paket içindedir.
  Uygun ses yoksa doğru metin gösterilir ve yanlış kayıt oynatılmaz.
- Acil durum özelliğini gerçek tahliyede kullanmadan önce yetkili kişilerce
  doğrulanmış bina planı ve erişilebilir tahliye koşullarıyla ayrıca sınayın.
  Rota verisi bu sürümde değiştirilmemiştir; otomatik testler fiziksel
  koridorların geçilebilirliğini doğrulamaz.
