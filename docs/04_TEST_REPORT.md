# Test ve Kalite Güvencesi Raporu

## Test Stratejisi

| Tür | Dosya | Neyi sınar |
| :--- | :--- | :--- |
| Birim | `test_game.py`, `test_db.py` | Sipariş üretimi, kova kapasitesi, pişme ve sabır sınırları, sonsuz modun müşteri planı, stok, sipariş uyumu, ücret ve bahşiş, yıldız ve restoran puanının sınır değerleri, iflas anı, veritabanı ayarları |
| Entegrasyon | `test_api.py`, `test_health.py` | API'yi gerçek bir PostgreSQL ile: para, stok, süre, yetki, günlerin ilerlemesi, sıralama, puanın ne zaman değiştiği ve neyi etkilediği, iki iflas kuralı ve iflas etmemesi gereken durumlar. `/health` veritabanı açıkken `200`, ulaşılamazken `503` döner |
| Ekran dosyaları | `test_web.py` | Sayfanın kullandığı her dosyanın sunulduğu, sunucudaki her malzeme, kova ve geliştirme kodunun ekranda karşılığı olduğu |
| Tarayıcı | `test_cafe.py` | Oyunun Chrome'da gerçekten oynanabildiği |
| Konteyner | CI'daki `docker` işi | Projenin `docker compose` ile başladığı ve `/health` adresinin yanıt verdiği |

- Testler ayrı bir veritabanı şemasında çalışır. Saat testin içinden ilerletilir, bu yüzden süreye bağlı testler beklemeden biter.
- **Eş zamanlılık:** Aynı siparişe aynı anda 5 servis isteği gönderilir, yalnızca biri para kazandırır. Satır kilidi geçici olarak kaldırıldığında bu test başarısız oldu, yani kilidi gerçekten denetliyor.
- Yeni özelliklerin testleri aynı PR içinde yazılır.

### Tarayıcı testlerinin kapsamı

- **Oyun akışı:** Beş gün, her gün bir servis, alışverişte özel müşterilerin haber verilmesi, beklenen müşteri sayısının doğru çıkması, fişte yıldızlar ve puan, beşinci günün sonunda sıralama. Müşteriye tıklayarak seçim, süresi dolan müşterinin ayrılması, son servisin sonucunun fişten önce görünmesi.
- **Hazırlık:** Çiğ ve yanık waffle, biten stok, dolu kova, son katı çıkarma, çöp kutusu. Müşteri ayrılınca hazırlığın korunması.
- **Kontroller:** Sürükleyerek malzeme ekleme ve servis, 390 piksel genişlikte dokunarak oynama, yatay taşma olmaması, sepet sıfırlama düğmeleri.
- **Geliştirmeler:** Uzayan sabır, iki makinenin aynı anda çalışması, hızlı pişirme. Bu testte oyuncunun parası 700 ₺ olarak ayarlanır.
- **Sonsuz mod:** Üç servis, sayfa yenileme, canların bitmesi, üç kez reddedilen kova, kendi sıralaması ve kayıt yerindeki görünüşü.
- **İflas:** Uyarının ilk düşük günden sonra çıkması, ikinci düşük günde oyunun bitmesi ve kayıt listesindeki görünüşü, para ve malzeme bitince günün beklemeden kapanması.
- **Kayıtlar:** Üç oyunun birbirine karışmaması, silmeden önce onay, açık günden çıkış uyarısı, eski sürümdeki oyunun korunması, sunucuda bulunamayan kayıt.
- **Yönlendirme:** Yalnızca parlayan düğmelerle doğru servis, yanlış malzemenin çıkarılması, stok yetmeyince durması, tezgâhın yerinden oynamaması, hareket azaltma ayarı.
- **Açılış ve sesler:** Yarım oyunun sürmesi, açık günde doğrudan tezgâha dönüş, sunucu uyanırken bekleme. Çan ve tik tak seslerinin birer kez çalması, ses ayarlarının hatırlanması.

## Çalıştırma Komutları

Hazırlık adımları [README](../README.md#geliştirme) içindedir.

```bash
docker compose up -d --wait db
ruff check .
ruff format --check .
DATABASE_URL=postgresql://waffle@localhost:5433/waffle pytest -v
```

## Test Sonuçları

Son çalıştırma: 29 Aralık 2026

| Dosya | Test | Yerelde geçen | CI'da geçen |
| :--- | :---: | :---: | :---: |
| `tests/test_api.py` | 55 | 55 | 55 |
| `tests/test_db.py` | 5 | 5 | 5 |
| `tests/test_game.py` | 97 | 97 | 97 |
| `tests/test_health.py` | 3 | 3 | 3 |
| `tests/test_web.py` | 6 | 6 | 6 |
| `tests/test_cafe.py` | 30 | 30 | Atlanır |
| **Toplam** | **196** | **196** | **166** |

Başarısız test yok. CI'da Playwright kurulu olmadığı için tarayıcı testleri orada atlanır ve yalnızca yerelde çalışır. Güncel koşular [Actions sayfasındadır](https://github.com/EGF09/kova-kova-waffle/actions).

![29 Aralık 2026 tarihli başarılı CI koşusu](images/actions-kosu.png)

**Kod kalitesi:** Ruff uyarı vermiyor. SonarCloud `main` dalında hata, güvenlik açığı ve kod tekrarı bulmadı, 9 küçük düzen uyarısı verdi. Dokuzu da bu raporla aynı PR'da giderildi.

**Kurulum denemesi (28 Aralık):** Depo boş bir klasöre indirildi ve README adımları Windows'ta sırayla uygulandı. `docker compose up --build` ile uygulama açıldı, `/health` `200` döndü. Python 3.14 ile geliştirme ortamı kuruldu, `uvicorn` çalıştı ve bütün testler geçti.

### Elle ve betikle yapılan denemeler

| Tarih | Ortam | Ne denendi | Sonuç |
| :--- | :--- | :--- | :--- |
| 27 Aralık | Canlı | Gerçek saatle bir gün, 14 kural ihlali ve hata durumu | Hepsi beklenen yanıtı verdi. Siparişler önce geç görünüyordu, nedeni bilgisayar saatinin 56 saniye geri olmasıydı. Ekran bu yüzden sunucu saatini kullanır |
| 27 Aralık | Yerel | 1440 ve 390 piksel genişlikte giriş, alışveriş, 1. ve 5. gün, fiş ve sıralama | Sorun çıkmadı. 2, 3 ve 4. günler oynanmadı, kayıtları elle eklendi |
| 28 Aralık (kayıt) | Canlı | Tuba, TubaTest adıyla otomatik 5 gün, önceki sürüm | 35 müşteri, 2.094 ₺ kazanç |
| 28 Aralık | Canlı | Betikle 5 gün, gerçek saatle | 35 müşterinin 34'üne servis yapıldı. Uzun boşluklar, ilk gün yetersiz malzeme ve eksik kovaya tam ücret görüldü |
| 28 Aralık | Yerel | Düzeltmeden sonra betikle 5 gün masaüstü, 2 gün telefon boyutu | 46 müşterinin hepsine servis yapıldı. 3. gün 123 saniyeden 34 saniyeye indi |
| 28 Aralık | Canlı | Son sürümde açılış, liderlik tablosu, alışveriş, pişirme ve sayfa yenileme | Tarayıcıda ve sunucuda hata görülmedi |
| 29 Aralık | Yerel | Betikle bir gün, yalnızca parlayan düğmelere basarak | 5 müşterinin 4'ü memnun ayrıldı. Beşincinin siparişine malzeme kalmamıştı, oyun bunu yazdı |
| 29 Aralık | Yerel | Sonsuz mod dört ekran boyutunda, canlar bitene kadar | Betik 75 saniyede 16 müşteriye servis yaptı, bırakınca oyun üç kayıpla bitti ve skor sıralamaya girdi |
| 29 Aralık | Yerel | Aceleci ve gurmenin 3 ve 5. günlerdeki görünüşü, dört ekran boyutunda | Kart, balon ve yüzleri ayırt ediliyor, taşma yok. Bu günlere veritabanından geçildi |
| 29 Aralık | Yerel | Önceki sürümde açılan oyunla yeni sürüme geçiş | Oyun, stok ve sıralama yerinde kaldı |
| 29 Aralık | Yerel | Restoran puanı: aynı geçiş, ardından iki mod dört ekran boyutunda | Eski oyun ve sıralama yerinde kaldı, eski skorların puanı “—” göründü. Taşma ve tarayıcı hatası yok |
| 29 Aralık | Benzetim | Puanın zorluğa etkisi, dört oyuncu hızı, her birinde 800 oyun | Hızlı oyuncu 5. günde ortalama 10 müşterinin %96'sına yetişti. Orta hızda, geliştirme almadan toplam kazanç 1.540 ₺'den 1.740 ₺'ye çıktı |
| 29 Aralık | Yerel | İflas: önceki sürümden geçiş, ardından uyarı, kapanış ve iflas ekranları dört ekran boyutunda | Eski oyun ve sıralama yerinde kaldı. Taşma ve tarayıcı hatası yok. Süreler ve stok veritabanından değiştirildi |
| 29 Aralık | Benzetim | Puandan iflas, dört oyuncu hızı, her birinde 600 oyun | Hızlı ve orta oyuncu hiç iflas etmedi. Yavaş oyuncunun geliştirme almadan %63'ü, alınca %4'ü iflas etti. Çok yavaş oyuncu hep iflas etti |
| 29 Aralık | Yerel | Koyu tema: iki mod 1440, 390 ve 360 piksel genişlikte | Düz zeminli yazıların kontrastı ölçüldü. İlk denemede yazılar koyu kalmıştı, düzeltildikten sonra hepsi yeterli çıktı. Taşma ve tarayıcı hatası yok |
| 29 Aralık | Yerel ve canlı | Ege'nin denemesinde 1. günün alışveriş ekranında “nullnull” yazısı ve kayan düzen | Uyarı ve özel müşteri olmayan günlerde boş bölümler ekrana yazılıyordu, hata iflas sürümüyle gelmişti. Yerelde düzeltildi, testi eklendi |
| 29 Aralık | Yerel | Betikle uçtan uca, gerçek saatle: 5 gün koyu temada masaüstü ve açık temada telefon boyutu, sonsuz mod koyu temada telefon boyutu | 82 müşterinin hepsine servis yapıldı. Sayfa yenilenince oyun ve tema korundu. Sonsuz mod üç kayıpla bitti. Bozuk yazı, taşma, tarayıcı hatası ve başarısız istek yok |

## Bilinen Kısıtlar

- Tarayıcı testleri CI'da çalışmaz. Ekranı değiştiren bir PR'dan önce yerelde çalıştırılmalıdır.
- Son sürüm gerçek bir telefonda denenmedi. Telefon denemeleri Chrome'un 390 piksel genişliğindeki görünümüyle yapıldı. Safari ve Firefox denenmedi.
- Seslerin çaldığı otomatik sınanır, kulağa nasıl geldiği dinlenerek seçildi. Oyuncunun kendi müzik dosyası testlere dahil değildir.
- Denemeleri yapan betik insandan hızlıdır. Zorluk gerçek oyuncularla ayrıca denenmelidir.
- Kayıtlar tarayıcıya bağlıdır. Tarayıcı verisi silinirse oyunlara dönülemez.
- Pişme süresini tarayıcı bildirir. Sunucu yalnızca geçen süreden uzun olmadığını denetler ([ADR-01](02_ARCHITECTURE.md)).
- Ücretsiz sunucu 15 dakika kullanılmazsa uyur, ilk açılış yaklaşık 1 dakika sürebilir. Ücretsiz veritabanının süresi 26 Ocak 2027'de dolar.
- Entegrasyon testleri çalışan bir PostgreSQL ister, veritabanı yoksa başarısız olur.
- Test istemcisi, `httpx` paketinin ileride değişeceğine dair bir uyarı verir. Sonuçları etkilemez.
