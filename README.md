# Kova Kova Waffle

## Proje Özeti
Kova waffle siparişlerini yetiştirmeye çalıştığınız, tarayıcıda oynanan bir kafe oyunu. Waffle'ı doğru sürede pişirir, kovayı müşterinin istediği malzemelerle doldurur ve sabrı bitmeden servis edersiniz. Oyun geliştirme aşamasındadır.

Beş oyun gününün akışı, kullanıcı hikâyeleri ve ilk sürümün kapsamı [Ürün Gereksinim Dokümanı](docs/01_PRD.md) içinde açıklanır.

## Nasıl oynanır?

1. Takma adınla büfeyi aç. Alışverişte “Hepsinden birer tane ekle” ile başlangıç sepetini hazırlayıp günü aç.
2. Müşteriye veya sipariş kartına tıkla. Tezgâhtaki makineye veya pişirme düğmesine bas. Gösterge yeşil alandayken waffle’ı al.
3. Balondaki kova boyunu seç. Sarı işaretli malzemeleri kovaya sürükle veya üzerlerine dokun. Hatalı katları sondan çıkarabilirsin.
4. Sabır bitmeden kovayı ilgili müşteriye ya da kartına bırak. “Servis et” düğmesini de kullanabilirsin. Gün sonu fişinde kazancını gör ve ertesi gün için stok veya geliştirme al. Beşinci günün ardından sıralama açılır.

“Ses” menüsünde efektleri açıp kapatabilir ve cihazından müzik seçebilirsin. Dosya sunucuya gönderilmez. Sayfayı yenilediğinde müziği yeniden seçmen gerekir.

## Canlı Erişim
- **Canlı Uygulama:** https://kova-kova-waffle.onrender.com
- **Health Check:** https://kova-kova-waffle.onrender.com/health
- **API denemesi:** https://kova-kova-waffle.onrender.com/docs

Ücretsiz sunucu 15 dakika kullanılmazsa uyur, ilk açılış yaklaşık 1 dakika sürebilir. Ücretsiz veritabanının süresi 26 Ocak 2027'de dolar.

## Kurulum ve Çalıştırma
Docker kurulu olmalıdır.

```bash
docker compose up --build
```

- Uygulama: http://localhost:8000
- Sağlık kontrolü: http://localhost:8000/health
- API'yi tarayıcıdan deneme: http://localhost:8000/docs

## Geliştirme
Chrome ile ekran testleri için geliştirme ortamına ayrıca `python -m pip install playwright==1.66.1` kurun. Aşağıdaki test komutunda `pytest tests/test_cafe.py` kullanarak ekran testlerini tek başına çalıştırabilirsiniz. Playwright yoksa pytest bu modülü atlar.

Test ortamını aşağıdaki adımlarla hazırladıktan sonra yalnızca oyun kurallarını sınamak için test komutunda `pytest tests/test_game.py` kullanın. [Mimari belgesi](docs/02_ARCHITECTURE.md) pişirme sürelerini ve kazanç hesabını açıklar.

Python 3.13 veya üstü gerekir. Entegrasyon testleri gerçek bir PostgreSQL kullanır.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
cp .env.example .env
docker compose up -d --wait db
```

| İş | Komut |
| :--- | :--- |
| Uygulamayı çalıştırma | `uvicorn src.main:app --reload --env-file .env` |
| Lint | `ruff check .` ve `ruff format --check .` |
| Test (Bash) | `DATABASE_URL=postgresql://waffle@localhost:5433/waffle pytest` |
| Test (PowerShell) | `$env:DATABASE_URL="postgresql://waffle@localhost:5433/waffle"; pytest` |
| Paket sürümlerini kilitleme | `uv pip compile --universal --python-version 3.13 --generate-hashes requirements.in -o requirements.txt` |

Paketler `requirements.in` ve `requirements-dev.in` dosyalarına yazılır, `.txt` dosyaları bu komutla üretilir ve elle değiştirilmez. Paket değişince komut iki dosya için de çalıştırılır.
