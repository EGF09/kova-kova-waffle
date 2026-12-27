# Test ve Kalite Güvencesi Raporu

## Test Stratejisi

- **Birim testleri:** Dış bağımlılığı olmayan kuralları dener. Şu an veritabanı adresinin doğru sürücüye çevrilmesini ve eksik ayarın anlaşılır hata vermesini kapsar.
- **Entegrasyon testleri:** API'yi gerçek bir PostgreSQL ile dener. `/health` uç noktasının veritabanı açıkken `200`, ulaşılamazken `503` döndüğü ve ana sayfanın açıldığı doğrulanır. Oyun API'sinde para, stok, süre, yetki, günlerin ilerlemesi ve sıralama denenir. Testler ayrı bir veritabanı şemasında çalışır, saat testin içinden ilerletilir.
- **Eş zamanlılık testi:** Aynı siparişe aynı anda 5 servis isteği gönderilir, yalnızca birinin para kazandırdığı doğrulanır. Satır kilidi geçici olarak kaldırıldığında bu test başarısız oldu, yani kilidi gerçekten denetliyor.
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
| **Toplam** | **39** | **39** | **0** |

Güncel CI sonuçları: https://github.com/EGF09/kova-kova-waffle/actions

## Bilinen Kısıtlar

- Oyun kuralları şu an yalnızca API üzerinden deneniyor, birim testleri henüz yazılmadı.
- Oyun ekranı henüz olmadığı için arayüz testi yok.
- Pişme süresini tarayıcı bildirir. Sunucu yalnızca geçen süreden uzun olmadığını denetler (ADR-01).
- Entegrasyon testleri çalışan bir PostgreSQL ister, veritabanı yoksa ilgili test başarısız olur.
- Test istemcisi, kullanılan `httpx` paketinin ileride değişeceğine dair bir uyarı veriyor. Sonuçları etkilemiyor.
