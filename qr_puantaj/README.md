# QR Puantaj (Odoo 15)

Login gerektirmeyen `/puantaj` sayfası: personel adını seçer, PIN girer, giriş/çıkış standart `hr.attendance` kaydına düşer.

## Kurulum
1. `qr_puantaj` klasörünü addons yoluna kopyalayın, Odoo'yu yeniden başlatın.
2. Uygulamalar → Uygulama listesini güncelle → "QR Puantaj" → Kur.
3. (İsteğe bağlı) Puantaj → Yapılandırma → Ayarlar → **QR Puantaj IP Kısıtlaması**'nı açıp izinli IP'leri virgülle yazın. Kapalıyken sayfa her yerden açılır; açık ve liste boşken kimseye açılmaz.
4. Personel kartı → HR Settings sekmesi → PIN tanımlayın (PIN'i olmayan personel listede görünmez).
5. QR'ı `https://<alan-adı>/puantaj` adresine göre üretip kapıya asın.

## Notlar
- Odoo nginx vb. arkasındaysa `odoo.conf` içinde `proxy_mode = True` olmalı ve proxy `X-Forwarded-For` / `X-Real-IP` göndermeli; yoksa herkes proxy IP'si olarak görünür. Engellenen sayfada görünen IP ile kontrol edin.
- Çoklu veritabanı varsa `dbfilter` ile alan adının tek veritabanına gittiğinden emin olun.
- 5 hatalı PIN → o personel 10 dk kilitlenir. Aynı kişi 60 sn içinde ikinci işlem yapamaz (çift tıklama koruması).
- Telefon son seçilen ismi hatırlar; sonraki seferlerde sadece PIN girilir.
