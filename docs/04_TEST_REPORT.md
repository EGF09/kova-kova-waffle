# Test ve Kalite Güvencesi Raporu

## Test Stratejisi

- **Birim testleri:** Veritabanı adresi ve eksik ayar kontrollerinin yanında sipariş üretimini, kapasiteyi, pişme ve sabır sınırlarını, stok yeterliliğini, sipariş uyumunu ve bahşişi sınar.
- **Entegrasyon testleri:** API'yi gerçek bir PostgreSQL ile dener. `/health` uç noktasının veritabanı açıkken `200`, ulaşılamazken `503` döndüğü ve ana sayfanın açıldığı doğrulanır. Oyun API'sinde para, stok, süre, yetki, günlerin ilerlemesi ve sıralama denenir. Testler ayrı bir veritabanı şemasında çalışır, saat testin içinden ilerletilir.
- **Eş zamanlılık testi:** Aynı siparişe aynı anda 5 servis isteği gönderilir, yalnızca birinin para kazandırdığı doğrulanır. Satır kilidi geçici olarak kaldırıldığında bu test başarısız oldu, yani kilidi gerçekten denetliyor.
- **Ekran dosyaları:** Sayfanın kullandığı bütün dosyaların sunulduğu ve sunucudaki her malzeme, kova ve geliştirme kodunun ekranda karşılığı olduğu doğrulanır.
- **Konteyner kontrolü:** CI'daki ayrı bir iş projeyi `docker compose` ile başlatır ve `/health` adresini çağırır.

Yeni özelliklerin testleri aynı PR içinde yazılır.

## Çalıştırma Komutları

```bash
docker compose up -d --wait db
ruff check .
ruff format --check .
DATABASE_URL=postgresql://waffle@localhost:5433/waffle pytest -v
```

## Test Sonuçları

Son yerel çalıştırma: 28 Aralık 2026

| Dosya | Test | Geçen | Kalan |
| :--- | :---: | :---: | :---: |
| `tests/test_api.py` | 35 | 35 | 0 |
| `tests/test_db.py` | 4 | 4 | 0 |
| `tests/test_health.py` | 3 | 3 | 0 |
| `tests/test_game.py` | 34 | 34 | 0 |
| `tests/test_web.py` | 5 | 5 | 0 |
| `tests/test_cafe.py` | 15 | 15 | 0 |
| **Toplam** | **96** | **96** | **0** |

28 Aralık 2026 tarihinde Chrome ve Playwright ile dört ekran testi çalıştırıldı. Tarayıcı istekleri FastAPI TestClient üzerinden PostgreSQL test şemasına yönlendirildi. Tarayıcı ve sunucu saatleri birlikte ilerletildi. Her gün bir sipariş servis edildi, kalan müşterilerin süresi geçirildi ve beşinci gün takma ad sıralamada doğrulandı.

Restoran testinde üç müşteri, müşteriye tıklayarak kart seçimi, aşçının istasyon değiştirmesi ve süresi biten müşterilerin ayrılması doğrulandı. Diğer iki testte çiğ ve yanık waffle, biten stok, kapasite, son katı çıkarma ve 390 piksel genişlikte yatay taşma kontrol edildi. Geliştirme testinde oyuncunun başlangıç bütçesi test şemasında 700 ₺ olarak ayarlandı. Üç geliştirme arayüzden satın alındı. Uzayan sabır, iki makinenin eş zamanlı çalışması ve hızlı pişirme doğrulandı.

Canlı deneme: 27 Aralık 2026'da canlı adreste gerçek saatle bir oyun günü oynandı, 2. gün başlatıldı ve 14 kural ihlali ile hata durumu denendi. Hepsi beklenen sonucu verdi. İlk denemede siparişler geç kalmış göründü, nedeni denemeyi yapan bilgisayarın saatinin 56 saniye geri olmasıydı. Bu yüzden ekranın sunucu saatini kullanması mimari belgesine eklendi.

Ekran denemesi: 27 Aralık 2026'da yerel ortamda, tarayıcıda 1440 ve 390 piksel genişlikte giriş, alışveriş, geliştirme satın alma, 1. ve 5. gün, gün sonu fişi ve sıralama denendi. Servis düğmesine bir betik bastı. 2, 3 ve 4. günler oynanmadı, kayıtları denemeyi kısaltmak için veritabanına elle eklendi.

Chrome testleri sürükleyerek malzeme eklemeyi, seçili müşteri dışındaki bir müşteriye servisi, doğru serviste kazanç bildirimini, efekt tercihinin korunmasını ve 390 piksel genişlikte dokunarak oynamayı doğrular. Ses kalitesi ve kullanıcı müzik dosyasının çalınması bu testlere dahil değildir.

Müşteri gelmeden pişirmeye başlama, müşteri ayrılınca hazırlığın korunması ve çöp kutusuyla yalnızca etkin makinenin temizlenmesi Chrome ile doğrulandı. API testi, müşterinin gelişinden önce pişirilmeye başlanan waffle’ın servis edilebildiğini doğruladı.

Açılış ekranı: Chrome testleri yarım oyunun açılıştan sürmesini, açık günde doğrudan tezgâha dönülmesini ve sunucu uyanırken düğmenin kapalı kalmasını sınar.

Sesler: Chrome testi çanın waffle hazır olunca, tik tak sesinin sabır azalınca birer kez çaldığını ve ses ayarlarının yenilemeden sonra korunduğunu sınar. Seslerin kulağa nasıl geldiği elle dinlenerek seçildi.

Denge denemesi: 28 Aralık 2026'da önceki sürüm canlıda gerçek saatle bir betikle 5 gün oynandı, 35 müşterinin 34'üne servis yapıldı. Müşteri aralarında uzun boşluklar, ilk gün yetersiz malzeme ve eksik kovaya tam ücret görüldü. Düzeltmeden sonra yerelde 5 gün masaüstü, 2 gün telefon boyutunda oynandı: 3. gün 123 saniyeden 34 saniyeye indi, 46 müşterinin hepsine servis yapıldı. Betik bir insandan hızlıdır, zorluk gerçek oyuncularla ayrıca denenmelidir.

Güncel CI sonuçları: https://github.com/EGF09/kova-kova-waffle/actions

## Bilinen Kısıtlar

- Önceki sürüm canlıda TubaTest adıyla otomatik oynandı. Beş günde 35 müşteri ve 2.094 ₺ kazanç doğrulandı. Yeni sürükleme ve ses kontrolleri yalnızca yerelde sınandı.
- Tarayıcı testleri Chrome ve Playwright gerektirir. Varsayılan CI paketlerinde Playwright olmadığı için bu on beş test atlanır.
- Pişme süresini tarayıcı bildirir. Sunucu yalnızca geçen süreden uzun olmadığını denetler (ADR-01).
- Entegrasyon testleri çalışan bir PostgreSQL ister, veritabanı yoksa ilgili test başarısız olur.
- Test istemcisi, kullanılan `httpx` paketinin ileride değişeceğine dair bir uyarı veriyor. Sonuçları etkilemiyor.
