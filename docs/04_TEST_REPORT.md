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

Son yerel çalıştırma: 27 Aralık 2026

| Dosya | Test | Geçen | Kalan |
| :--- | :---: | :---: | :---: |
| `tests/test_api.py` | 32 | 32 | 0 |
| `tests/test_db.py` | 4 | 4 | 0 |
| `tests/test_health.py` | 3 | 3 | 0 |
| `tests/test_game.py` | 28 | 28 | 0 |
| `tests/test_web.py` | 5 | 5 | 0 |
| **Toplam** | **72** | **72** | **0** |

Canlı deneme: 27 Aralık 2026'da canlı adreste gerçek saatle bir oyun günü oynandı, 2. gün başlatıldı ve 14 kural ihlali ile hata durumu denendi. Hepsi beklenen sonucu verdi. İlk denemede siparişler geç kalmış göründü, nedeni denemeyi yapan bilgisayarın saatinin 56 saniye geri olmasıydı. Bu yüzden ekranın sunucu saatini kullanması mimari belgesine eklendi.

Ekran denemesi: 27 Aralık 2026'da yerel ortamda, tarayıcıda 1440 ve 390 piksel genişlikte giriş, alışveriş, geliştirme satın alma, 1. ve 5. gün, gün sonu fişi ve sıralama denendi. Servis düğmesine bir betik bastı. 2, 3 ve 4. günler oynanmadı, kayıtları denemeyi kısaltmak için veritabanına elle eklendi.

Güncel CI sonuçları: https://github.com/EGF09/kova-kova-waffle/actions

## Bilinen Kısıtlar

- Açık günün ekranı (`src/web/cafe.js`) geçicidir: pişirme ve kova doldurma yok, sipariş tek düğmeyle servis edilir.
- Ekranların tıklama akışı otomatik test edilmiyor, tarayıcıda elle deneniyor.
- Pişme süresini tarayıcı bildirir. Sunucu yalnızca geçen süreden uzun olmadığını denetler (ADR-01).
- Entegrasyon testleri çalışan bir PostgreSQL ister, veritabanı yoksa ilgili test başarısız olur.
- Test istemcisi, kullanılan `httpx` paketinin ileride değişeceğine dair bir uyarı veriyor. Sonuçları etkilemiyor.
