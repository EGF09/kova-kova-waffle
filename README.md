# Kova Kova Waffle

## Proje Özeti
Kova waffle siparişlerini yetiştirmeye çalıştığınız, tarayıcıda oynanan bir kafe oyunu. Waffle'ı doğru sürede pişirir, kovayı müşterinin istediği malzemelerle doldurur ve sabrı bitmeden servis edersiniz. Oyun geliştirme aşamasındadır.

İki oyun modu vardır: beş günlük oyun ve sonsuz mod.

Beş oyun gününün akışı, kullanıcı hikâyeleri ve ilk sürümün kapsamı [Ürün Gereksinim Dokümanı](docs/01_PRD.md) içinde açıklanır.

## Nasıl oynanır?

1. Takma adınla büfeyi aç. Alışverişte “Hepsinden birer tane ekle” ile başlangıç sepetini hazırlayıp günü aç.
2. Gün açılır açılmaz makineye veya pişirme düğmesine basabilirsin. Gösterge yeşil alandayken waffle’ı al. İkinci makineyi satın aldıysan numaralı düğmelerle iki ayrı tezgâh arasında geçiş yapabilirsin.
3. Balondaki kova boyunu seç. Sarı işaretli malzemeleri kovaya sürükle veya üzerlerine dokun. Hatalı katları sondan çıkarabilirsin.
   Aceleci müşteri 2. günden itibaren gelir, az bekler ve küçük kova ister. Gurme 3. günden itibaren gelir, büyük kova ister. İkisinin en yüksek bahşişi iki katıdır, ama gurme tek hatada bahşiş bırakmaz.
4. Müşteri ayrılırsa kova ve waffle tezgâhta kalır. Pişirme sürer, waffle yanabilir. Kovayı istediğin müşteriye veya kartına sürükle. “Servis et” seçili müşteriye gönderir. Sipariş uyumu yeni müşteriye göre hesaplanır.
5. “Çöpe at” düğmesine basarak veya kovayı üzerine bırakarak etkin tezgâhı sıfırla. Servis edilmemiş malzemeler yeniden kullanılabilir. Gün bitince hazırlıklar temizlenir. Beşinci günün ardından sıralama açılır.

### Sonsuz mod

Giriş ekranında takma adını yazıp “Sonsuz mod” düğmesine bas. Gün ve alışveriş yoktur, malzemeler sınırsızdır ve iki makine baştan açıktır. Ücret ve bahşişler puan olarak toplanır. Kaçan veya kovayı almayan her müşteri 3 candan birini götürür. Servis yaptıkça müşteriler sabırsızlaşır. Canlar bitince puan, sonsuz modun ayrı sıralamasına girer.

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
