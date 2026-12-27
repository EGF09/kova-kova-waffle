# Test ve Kalite Güvencesi Raporu

## Test Stratejisi

- **Birim testleri:** Veritabanı adresi ve eksik ayar kontrollerinin yanında sipariş üretimini, kova kapasitesini, pişme ve sabır sınırlarını, stok yeterliliğini, sipariş uyumunu ve kazancı sınar.
- **Entegrasyon testleri:** API'yi gerçek bir PostgreSQL ile dener. `/health` uç noktasının veritabanı açıkken `200`, ulaşılamazken `503` döndüğü ve ana sayfanın açıldığı doğrulanır.
- **Konteyner kontrolü:** CI'daki ayrı bir iş projeyi `docker compose` ile başlatır ve `/health` adresini çağırır.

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
| `tests/test_db.py` | 4 | 4 | 0 |
| `tests/test_health.py` | 3 | 3 | 0 |
| `tests/test_game.py` | 25 | 25 | 0 |
| **Toplam** | **32** | **32** | **0** |

Güncel CI sonuçları: https://github.com/EGF09/kova-kova-waffle/actions

## Bilinen Kısıtlar

- Oyun kuralları tek başına sınanıyor. Servis API'si henüz eklenmediği için stok ve kazancın veritabanına kaydı bu testlerin kapsamında değildir.
- Entegrasyon testleri çalışan bir PostgreSQL ister, veritabanı yoksa ilgili test başarısız olur.
- Test istemcisi, kullanılan `httpx` paketinin ileride değişeceğine dair bir uyarı veriyor. Sonuçları etkilemiyor.
