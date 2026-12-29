# Kova Kova Waffle

## Proje Özeti
Kova waffle siparişlerini yetiştirmeye çalıştığınız, tarayıcıda oynanan bir kafe oyunu. Waffle'ı doğru sürede pişirir, kovayı müşterinin istediği malzemelerle doldurur ve sabrı bitmeden servis edersiniz.

İki mod vardır. Beş günlük oyunda kazandığınız parayla malzeme ve geliştirme alırsınız. Sonsuz modda malzeme sınırsızdır, üç canınız bitene kadar oynarsınız. Her modun kendi sıralaması vardır. Süreyi, stoku ve kazancı sunucu hesaplar.

**Teknolojiler:** Python, FastAPI, PostgreSQL, HTML/JavaScript, Docker, GitHub Actions

| Belge | İçerik |
| :--- | :--- |
| [Ürün gereksinimleri](docs/01_PRD.md) | Oyunun amacı, kullanıcı hikâyeleri ve kapsamı |
| [Mimari](docs/02_ARCHITECTURE.md) | Diyagramlar, veritabanı, API, oyun sayıları ve kararlar |
| [Yapay zekâ günlüğü](docs/03_AI_WORKFLOW.md) | Kullanılan araçlar, istemler ve yaşanan hatalar |
| [Test raporu](docs/04_TEST_REPORT.md) | Test sonuçları, denemeler ve bilinen kısıtlar |

## Nasıl oynanır?

1. Açılışta “Oyna”ya bas, takma adınla büfeyi aç. Kayıtlı oyunun varsa önce kayıtlar açılır. Alışverişte “Hepsinden birer tane ekle” ile başlangıç sepetini hazırlayıp günü aç. Sepetteki adetleri her grup için “Sıfırla”, hepsi için “Hepsini sıfırla” ile temizleyebilirsin.
2. Gün açılır açılmaz makineye veya pişirme düğmesine basabilirsin. Gösterge yeşil alandayken waffle’ı al. İkinci makineyi satın aldıysan numaralı düğmelerle iki ayrı tezgâh arasında geçiş yapabilirsin.
3. Balondaki kova boyunu seç. Sarı işaretli malzemeleri kovaya sürükle veya üzerlerine dokun. Hatalı katları sondan çıkarabilirsin. Turuncu halkayla parlayan düğme sıradaki adımı gösterir. Ona uymak zorunda değilsin.
4. Müşteri ayrılırsa kova ve waffle tezgâhta kalır. Pişirme sürer, waffle yanabilir. Kovayı istediğin müşteriye veya kartına sürükle. “Servis et” seçili müşteriye gönderir. Sipariş uyumu yeni müşteriye göre hesaplanır. Eksik veya yanlış her malzeme ücreti ve bahşişi düşürür. Hızlı servis yaparsan sıradaki müşteri de erken gelir.
5. “Çöpe at” düğmesine basarak veya kovayı üzerine bırakarak etkin tezgâhı sıfırla. Servis edilmemiş malzemeler yeniden kullanılabilir. Gün bitince hazırlıklar temizlenir. Beşinci günün ardından sıralama açılır.

### Özel müşteriler

- **Aceleci:** Yüzü kızarmıştır, kulaklarından buhar çıkar. Az bekler ve küçük kova ister.
- **Gurme:** Bereli ve bıyıklıdır. Bitter çikolatalı, Antep fıstıklı büyük kova ister, tek hatada bahşiş bırakmaz.

İkisinin en yüksek bahşişi normalin iki katıdır. Beş günlük oyunda aceleci 2. gün, gurme 3. gün gelmeye başlar. Alışveriş ekranı o gün kaç özel müşteri geleceğini yazar.

### Restoran puanı

Her müşteri 1 ile 5 arasında yıldız verir. Hata yapmak ve bekletmek yıldızı düşürür, kaçan veya kovayı almayan müşteri 1 yıldız verir. Puan 3,0 ile başlar ve bütün müşterilerin ortalamasıyla değişir.

Beş günlük oyunda puan gün sonunda değişir. Yüksek puan ertesi gün daha çok müşteri getirir ve kova ücretini en fazla %20 artırır, düşük puan ikisini de azaltır. Sonsuz modda puan her müşteriden sonra değişir ve yalnızca ücreti etkiler. Sıralama kazanca göredir, puan yanında görünür.

### İflas

Beş günlük oyun iki durumda erken biter:

- **Para bitti:** Malzeme alacak paran kalmadıysa ve elindekiyle hiçbir müşteriye servis yapamıyorsan büfe hemen kapanır.
- **Puan düşük:** Restoran puanın iki gün üst üste 3 veya altında kalırsa büfe iflas eder. İlk düşük günden sonra oyun seni uyarır.

Son günü tamamlayan oyuncu iflas etmez. Sıralamaya yalnızca beş günü bitiren oyunlar girer.

### Sonsuz mod

Takma adını yazıp “Sonsuz mod” düğmesine bas. Gün ve alışveriş yoktur, iki makine baştan açıktır. Kaçan veya kovayı almayan her müşteri üç candan birini götürür. Servis yaptıkça müşteriler sabırsızlaşır.

İlk beş servisten sonra aceleci ve gurme müşteriler de gelir.

### Sesler ve kayıtlar

Waffle hazır olunca çan çalar, müşterinin sabrı azalınca tik tak sesi gelir. “Ayarlar” menüsünde efektleri ve kafe müziğini açıp kapatabilir, müziğin sesini ayarlayabilirsin. Kafe müziği yerine cihazından bir parça da seçebilirsin. Dosya sunucuya gönderilmez, sayfayı yenilediğinde kafe müziği döner.

“Ayarlar” içindeki “Görünüm” ile açık veya koyu temayı seçersin. “Cihaz” seçiliyken oyun, cihazının ayarına uyar.

Aynı anda üç oyun saklayabilirsin. Oyun kendiliğinden kaydedilir. “Ayarlar” içindeki “Kayıtlar ve yeni oyun” ile başka oyuna geçer, yeni oyun açar veya kayıt silersin. Gün açıkken çıkarsan süre işlemeye devam eder. Kayıtlar yalnızca o tarayıcıda görünür.

## Canlı Erişim
- **Canlı Uygulama:** https://kova-kova-waffle.onrender.com
- **Health Check:** https://kova-kova-waffle.onrender.com/health
- **API denemesi:** https://kova-kova-waffle.onrender.com/docs

Ücretsiz sunucu 15 dakika kullanılmazsa uyur, ilk açılış yaklaşık 1 dakika sürebilir. Ücretsiz veritabanının süresi 26 Ocak 2027'de dolar.

## Kurulum ve Çalıştırma
Git ve Docker kurulu olmalıdır. 8000 ve 5433 numaralı portlar boş olmalıdır.

```bash
git clone https://github.com/EGF09/kova-kova-waffle.git
cd kova-kova-waffle
docker compose up --build
```

- Uygulama: http://localhost:8000
- Sağlık kontrolü: http://localhost:8000/health
- API'yi tarayıcıdan deneme: http://localhost:8000/docs

Durdurmak için `Ctrl+C`, kayıtları da silmek için `docker compose down -v` kullanın.

## Süreç Görüntüleri
Görüntüler 29 Aralık 2026'da alındı. Güncel durum [Actions](https://github.com/EGF09/kova-kova-waffle/actions) ve [Issues](https://github.com/EGF09/kova-kova-waffle/issues?q=is%3Aissue) sayfalarındadır.

**GitHub Actions:** `main` dalına giren her değişiklikte lint, testler ve Docker kurulumu çalışır.

![main dalındaki son CI koşuları, hepsi başarılı](docs/images/actions.png)

![Bir CI koşusunda başarılı lint-and-test ve docker işleri](docs/images/actions-kosu.png)

**GitHub Issues:** Planlanan işlerin bir bölümü issue olarak açıldı ve sorumlularına atandı.

![Projenin açık ve kapalı issue listesi](docs/images/issues.png)

## Geliştirme
Python 3.13 veya üstü gerekir. Entegrasyon testleri gerçek bir PostgreSQL kullanır.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
cp .env.example .env
docker compose up -d --wait db
```

`uvicorn` da 8000 portunu kullanır. Oyun Docker ile açıksa önce `docker compose stop app` ile durdurun.

| İş | Komut |
| :--- | :--- |
| Uygulamayı çalıştırma | `uvicorn src.main:app --reload --env-file .env` |
| Lint | `ruff check .` ve `ruff format --check .` |
| Test (Bash) | `DATABASE_URL=postgresql://waffle@localhost:5433/waffle pytest` |
| Test (PowerShell) | `$env:DATABASE_URL="postgresql://waffle@localhost:5433/waffle"; pytest` |
| Yalnızca oyun kuralları | Test komutunun sonuna `tests/test_game.py` ekleyin |
| Yalnızca ekran testleri | Test komutunun sonuna `tests/test_cafe.py` ekleyin |
| Paket sürümlerini kilitleme | `uv pip compile --universal --python-version 3.13 --generate-hashes requirements.in -o requirements.txt` |

Ekran testleri bilgisayardaki Chrome'u kullanır ve `pip install playwright==1.66.1` ister. Playwright yoksa pytest bu testleri atlar.

Paketler `requirements.in` ve `requirements-dev.in` dosyalarına yazılır, `.txt` dosyaları bu komutla üretilir ve elle değiştirilmez. Paket değişince komut iki dosya için de çalıştırılır.
