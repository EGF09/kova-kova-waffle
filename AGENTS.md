# Yapay Zeka Kodlama Asistanı Kuralları

1. Tüm kaynak kodlar `src/` altında, tüm testler `tests/` altında yer almalıdır.
2. Her yeni özellik veya endpoint eklendiğinde mutlaka ilgili birim/entegrasyon testi yazılmalıdır.
3. Gizli anahtarlar (API key, DB şifresi) asla koda gömülmemeli, ortam değişkeninden okunmalıdır.
4. Kod değişikliklerinden sonra linter ve test komutları çalıştırılmalıdır: `ruff check .`, `ruff format --check .`, `pytest`.
5. `main` dalına doğrudan commit atılmaz. Her iş `feature/...` dalında yapılır ve PR ile birleşir.
6. Her değişiklikte README ve ilgili `docs/` belgesi aynı PR içinde güncellenir. Çalıştırılmamış test veya yaşanmamış hata yazılmaz.
7. `docs/` altındaki zorunlu başlıklar ve ödevin istediği dosya adları değiştirilmez.
8. Klasör görevleri, API ve hata kodları için `docs/02_ARCHITECTURE.md` esas alınır. Oyun kuralları (`src/game/`) veritabanına ve saate erişmez.
9. Süre, stok ve kazanç sunucuda hesaplanır, tarayıcıdan gelen skora güvenilmez.
