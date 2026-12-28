# Sistem Mimarisi ve Tasarım

Bu belge Kova Kova Waffle'ın ilk sürüm tasarımıdır. Geliştirme sırasında bir karar değişirse belge aynı PR içinde güncellenir.

## Sistem Mimarisi

```mermaid
graph LR
    Oyuncu[Oyuncu] --> Web[Oyun ekranı<br/>HTML + JavaScript]
    subgraph Imaj[Tek Docker imajı]
        Web
        API[FastAPI<br/>API ve hata logları]
        Kurallar[Oyun kuralları<br/>saf Python]
    end
    Web -->|JSON / HTTPS| API
    API --> Kurallar
    API --> DB[(PostgreSQL)]
```

| Bölüm | Klasör | Görevi |
| :--- | :--- | :--- |
| Oyun ekranı | `src/web/` | `app.js`: giriş, alışveriş, geliştirme, gün sonu ve sıralama. `title.js`: açılış ekranı. `saves.js`: kayıt ekranı. `synth.js`: kodla üretilen efektler ve kafe müziği. `sounds.js`: ses ayarları. `cafe.js`: açık günün ekranı ve sıradaki adımın işaretlenmesi. `focus.css`: düğmelerin ortak görünümü ve oyun içi hareketler. `theme.js` ve `dark.css`: açık ve koyu tema, koyu temada sahne `restaurant-night.svg` ile çizilir. `common.js`: API istekleri, sunucu saati, malzeme adları ve çizimleri. Sepet toplamı gibi bilgileri gösterir, para ve skorda sunucunun sonucu geçerlidir. |
| API | `src/main.py`, `src/api/` | İstekleri doğrular, zamanı tutar, sonucu kaydeder. |
| Oyun kuralları | `src/game/` | Kapasite, pişme, sipariş uyumu, sabır, stok ve kazanç. Veritabanını ve saati bilmez, değerleri parametre olarak alır. |
| Veritabanı erişimi | `src/db/` | Tablolar ve sorgular. |

### Canlı yayın

Uygulama ve veritabanı Render'da, Frankfurt bölgesinde çalışır. Ayarlar `render.yaml` dosyasındadır. `main` dalındaki değişiklik CI yeşilse kendiliğinden yayınlanır. Veritabanı internete kapalıdır, adresini uygulamaya Render ortam değişkeni olarak verir.

### Bir siparişin akışı

`drag.js` fare, dokunma ve kalem hareketlerini Pointer Events ile işler. Sürükleyerek bırakma ve düğmeler aynı malzeme ekleme ve servis kontrollerini çağırır. Sürüklemede hedef, kovanın bırakıldığı müşteri veya sipariş kartıdır. Düğme seçili müşteriyi kullanır. `synth.js` efektleri ve kafe müziğini Web Audio ile üretir. Oyuncunun seçtiği müzik dosyası sekme içinde bir nesne URL’si ile çalınır.

Pişirme göstergesi ve sipariş kartı aynı `ovenDisplay` sonucunu kullanır. Böylece hızlı makine de dahil olmak üzere iki gösterge aynı anda durum değiştirir.

`restaurant.js` açık siparişleri tezgâhta bekleyen müşteriler olarak gösterir. Müşteriye tıklamak aynı numaralı kartı seçer. Aşçı, oyuncunun işlemlerine göre yer değiştirir. Hareketler sipariş süresini veya sunucuya giden servis isteğini geciktirmez. Müşterinin görünüşü sipariş kimliğinden seçilir, bu yüzden sayfa yenilense de değişmez. Özel müşteriler kendi eşyalarıyla tanınır. Hareket azaltma tercihi açıksa karakterler doğrudan konumlarına geçer.

Tarayıcı her makine için ayrı bir kova ve pişirme durumu tutar. Müşteri ayrıldığında yalnızca servis hedefi ve malzeme önerileri değişir. Pişme sınırları ve kova kapasiteleri `GET /api/catalog` yanıtından okunur.

Ekran, açık kovalara ayrılan malzemeleri kullanılabilir stoktan geçici olarak düşer. Son kat çıkarılırsa veya hazırlık çöpe atılırsa ilgili miktar serbest kalır. Servis sürerken tekrar gönderim engellenir. Sonrasında `GET /api/state` ile stok, kasa ve siparişler yenilenir. Gün bitince veya sayfa yenilenince henüz gönderilmeyen kova ve pişirme ilerlemesi kaybolur.

```mermaid
sequenceDiagram
    participant W as Oyun ekranı
    participant A as API
    participant K as Oyun kuralları
    participant D as PostgreSQL
    W->>A: Günü başlat
    A->>K: Siparişleri üret
    A->>D: Günü ve siparişleri kaydet
    A-->>W: Siparişler, geliş ve bitiş zamanları
    Note over W: Pişirme ve doldurma tarayıcıda akar
    W->>A: Siparişi servis et
    A->>D: Oyuncu satırını kilitle, siparişi oku
    A->>K: Süre, pişme, kapasite, stok ve uyum kontrolü
    alt Kurala uygun
        A->>D: Stok düş, parayı ekle, siparişi kapat
        A->>K: Sıradaki müşterileri öne çek
        A->>D: Yeni geliş ve bitiş zamanlarını kaydet
        A-->>W: Kazanç ve bahşiş
    else Kurala aykırı
        A-->>W: Hata kodu ve açıklama
    end
```

## Veritabanı Şeması (ERD)

```mermaid
erDiagram
    PLAYERS ||--o{ GAME_DAYS : oynar
    PLAYERS ||--o{ STOCK : tutar
    PLAYERS ||--o{ PLAYER_UPGRADES : alir
    GAME_DAYS ||--o{ ORDERS : icerir

    PLAYERS {
        uuid id PK
        string nickname
        string mode
        string token_hash
        int money
        int total_earned
        datetime created_at
        datetime broke_at
    }
    GAME_DAYS {
        uuid id PK
        uuid player_id FK
        int day_number
        datetime started_at
        datetime ends_at
    }
    ORDERS {
        uuid id PK
        uuid game_day_id FK
        string customer_type
        string bucket_size
        json ingredients
        datetime arrives_at
        datetime expires_at
        string status
        int payment
        int tip
        int stars
        datetime served_at
    }
    STOCK {
        uuid player_id PK, FK
        string ingredient PK
        int quantity
    }
    PLAYER_UPGRADES {
        uuid player_id PK, FK
        string upgrade PK
        datetime bought_at
    }
```

- Bir `PLAYERS` kaydı tek bir oyundur. `mode` değeri 5 günlük oyunda `classic`, sonsuz modda `endless` olur. Takma ad benzersiz değildir, aynı kişi yeniden oynayabilir.
- `GAME_DAYS` içinde `(player_id, day_number)` benzersizdir, aynı gün iki kez başlatılamaz.
- `ORDERS.status` değerleri: `open`, `served`, `rejected`. Süresi dolan sipariş ayrıca işaretlenmez, `expires_at` değerinden anlaşılır.
- `ORDERS.customer_type` değerleri: `normal`, `hasty`, `gourmet`.
- `ORDERS.stars` sipariş açılırken 1 yazılır, servis bunu değiştirir. Böylece kaçan müşteri de 1 yıldız vermiş olur. Restoran puanı saklanmaz, ayrılan müşterilerin yıldızlarından hesaplanır.
- `PLAYERS.broke_at`, parası biten oyuncunun servis edebileceği son müşterinin ayrılacağı andır. Gün açılınca ve her servisten sonra yeniden hesaplanır. Gün o anda kapanır, kalan müşteriler kaçmış sayılır. Puandan iflas saklanmaz, yıldızlardan hesaplanır.
- `mode`, `customer_type`, `stars` ve `broke_at` sonradan eklendi. Uygulama ilk istekte `ADD COLUMN IF NOT EXISTS` ile eski tabloları tamamlar. Eski kayıtlar `classic` ve `normal` olur, `stars` ve `broke_at` boş kalır, yıldızsız günler puana ve iflasa sayılmaz.
- Sonsuz mod oyunu tek bir `GAME_DAYS` kaydıdır, `STOCK` kaydı yoktur.
- `STOCK.quantity` ve `PLAYERS.money` sıfırın altına düşemez, bunu veritabanı kısıtı da engeller.
- Para tam sayı olarak tutulur.

## API Özeti

Oyuncu oluşturulunca rastgele bir anahtar verilir. Sıralama, katalog, sağlık kontrolü ve oyuncu oluşturma dışındaki istekler bu anahtarı `Authorization: Bearer <anahtar>` başlığında gönderir. Veritabanında anahtarın yalnızca özeti (hash) saklanır. Tarayıcı en fazla üç oyunun anahtarını `localStorage` içinde tutar, her kayıt sunucuda ayrı bir oyuncudur. Kaydı silmek yalnızca bu anahtarı siler, sunucudaki oyun ve skor kalır.

| Uç nokta | Görevi | Başlıca hatalar |
| :--- | :--- | :--- |
| `GET /health` | Uygulama ve veritabanı durumu | `503` veritabanına ulaşılamıyor |
| `GET /api/catalog` | Fiyatlar, kapasiteler, pişme aralıkları ve her günün özel müşterileri. Ekran bu sayıları ayrıca yazmaz. | - |
| `POST /api/players` | Takma adla yeni oyun. `mode` verilmezse `classic` | `422` geçersiz takma ad |
| `GET /api/state` | Para, stok, geliştirmeler, gün, siparişler, restoran puanı (`rating`) sıradaki günün müşteri sayısı (`next_customers`), iflas nedeni (`bankrupt`: `money`, `rating` veya `null`) ve iflas uyarısı (`rating_warning`) | `401` geçersiz anahtar |
| `POST /api/stock/purchases` | Malzeme satın alma (gün başlamadan) | `409 NO_SHOP` sonsuz modda, `409 NOT_ENOUGH_MONEY`, `409 DAY_IN_PROGRESS` |
| `POST /api/upgrades` | Geliştirme satın alma (gün başlamadan) | `409 NO_SHOP` sonsuz modda, `409 NOT_ENOUGH_MONEY`, `409 ALREADY_OWNED`, `409 DAY_IN_PROGRESS` |
| `POST /api/days` | Sıradaki günü başlatma | `409 DAY_IN_PROGRESS`, `409 GAME_FINISHED`, `409 BANKRUPT` |
| `POST /api/orders/{id}/serve` | Siparişi servis etme | Aşağıdaki tablo |
| `GET /api/leaderboard?mode=` | `classic` 5 günü tamamlayanlar, `endless` canları bitenler. Toplam kazanca göre. `rating`, puan sisteminden önceki oyunlarda `null` olur | - |

İflastan sonra alışveriş istekleri de `409 BANKRUPT` döner.

Gün, süresi dolunca, açık sipariş kalmayınca veya oyuncu `broke_at` anına gelince biter. Sonsuz mod, üçüncü müşteri kaçınca veya kovayı almayınca biter. Bunun için ayrı bir istek yoktur.

5 günlük oyunda her servisten sonra `pull_forward` gelecek müşterileri öne çeker. Hiçbir müşteri gecikmez, sabır süresi değişmez ve aynı anda en fazla 3 müşteri bekler. Ekran yeni zamanları servisten sonraki `GET /api/state` yanıtından alır.

### Servis isteği

```json
{
  "bucket_size": "medium",
  "baked_ms": 5200,
  "ingredients": ["milk_chocolate", "strawberry", "banana", "pistachio"]
}
```

| Kod | Durum | Sipariş açık kalır mı? |
| :--- | :--- | :--- |
| `404 ORDER_NOT_FOUND` | Sipariş yok veya başka oyuncunun | - |
| `409 ORDER_NOT_ARRIVED` | Müşteri henüz gelmedi | Evet |
| `409 ORDER_CLOSED` | Sipariş daha önce kapandı | Hayır |
| `409 ORDER_EXPIRED` | Müşterinin sabrı bitti | Hayır |
| `409 GAME_FINISHED` | Sonsuz modda canlar bitti | Hayır |
| `409 BANKRUPT` | Para ve kullanılabilir malzeme bitti, büfe kapandı | Hayır |
| `409 OUT_OF_STOCK` | Malzeme yetersiz | Evet |
| `422 BUCKET_OVERFLOW` | Kova kapasitesi aşıldı | Evet |
| `422 WAFFLE_RAW` / `422 WAFFLE_BURNT` | Waffle çiğ veya yanık | Evet |
| `422 INVALID_BAKE_TIME` | Pişme süresi, oyun günü başladığından beri geçen süreden uzun | Evet |

Kurala uygun ama çok hatalı kovayı müşteri almaz: yanıt `200` ve `accepted: false` olur, malzemeler harcanır, sipariş `rejected` olarak kapanır.

Kabul edilen bir servisin yanıtı: `{"accepted": true, "mistakes": 0, "payment": 50, "tip": 12, "stars": 5, "money": 162}`

**Saat farkı:** Oyuncunun bilgisayar saati yanlış olabilir. Ekran, sabır ve geliş sürelerini `Date.now()` ile değil, `GET /api/state` yanıtındaki `server_time` ile hesaplar: önce `fark = server_time - Date.now()` bulunur, sonra her sürede `Date.now() + fark` kullanılır.

Hata yanıtlarının biçimi ortaktır: `{"code": "BUCKET_OVERFLOW", "message": "Orta kova en fazla 5 malzeme alır."}`

### Sabit kodlar

| Tür | Kodlar |
| :--- | :--- |
| Kova (kapasite) | `small` (3), `medium` (5), `large` (7) |
| Sos | `milk_chocolate`, `white_chocolate`, `dark_chocolate` |
| Meyve | `strawberry`, `banana`, `kiwi`, `blueberry` |
| Süsleme | `pistachio`, `hazelnut`, `sprinkles` |
| Müşteri | `normal`, `hasty` (aceleci), `gourmet` (gurme) |
| Geliştirme | `fast_machine`, `second_machine`, `patient_customers` |

Alan adı veya türü yanlış isteklere `422 INVALID_REQUEST`, veritabanına ulaşılamayan isteklere `503 DATABASE_UNAVAILABLE` döner.

### Oyun sayıları (ilk sürüm)

Servis sırasında API, müşterinin gelişinden beri geçen süreyi ve toplam sabrı saniye olarak `timing_error` fonksiyonuna iletir. Sabır süresine ulaşıldığında servis kapanır. `has_stock` aynı malzemenin tüm kullanımlarını karşılayacak stok arar. Stok kaydını yalnızca API değiştirir.

Sayılar `src/game/` içindedir, zorluk ayarında değişebilir.

| Konu | Değer |
| :--- | :--- |
| Başlangıç parası | 140 |
| Kova ücreti | Küçük 30, orta 50, büyük 70 |
| Pişme aralığı | 4-7 saniye, `fast_machine` ile 2-5 saniye |
| Müşteri sayısı | 1. gün 5, her gün bir fazla. Restoran puanı 4,5 ve üstünde 2, 3,5 ve üstünde 1 fazla, 2,5 altında 1 az. Aynı anda en fazla 3 müşteri bekler. |
| Müşteri aralığı | 1. gün en az 6 saniye, her gün 1 saniye az. |
| Erken gelen müşteri | Müşteri ayrılınca bekleyen kalmadıysa sıradaki 2 saniye sonra, kaldıysa günün en kısa aralığı kadar sonra gelir. |
| Sabır | 1. gün 43 saniye, her gün 5 saniye az. `patient_customers` ile 1,5 katı. |
| Hata sayısı | Eksik ve fazla malzemeden büyük olanı, kova boyu yanlışsa bir fazlası |
| Ret | Hata sayısı istenen malzemenin yarısını geçerse müşteri kovayı almaz |
| Ücret | Her hata, kova ücretini istenen malzeme sayısına bölünen payı kadar düşürür. 7 malzemede 3 hata: 70 yerine 40. |
| Müşterinin yıldızı | 5'ten başlar. Her hata, sabrın yarısından azının kalması ve beşte birinden azının kalması birer yıldız düşürür. Servis alan en az 2, kaçan veya kovayı almayan 1 yıldız verir. |
| Restoran puanı | Yıldızların ortalaması, başta beş tane 3 yıldızlı yorum varmış gibi hesaplanır. 5 günlük oyunda gün bitince, sonsuz modda her müşteriden sonra değişir. |
| Puanın ücrete etkisi | 1 puanda 0,8, 3 puanda 1, 5 puanda 1,2 katı. Bahşiş değişmez. |
| İflas | En ucuz malzemeyi alacak para (2) yokken kalan müşterilerin hiçbirine istediği malzemelerin yarısı verilemiyorsa, veya puan iki gün üst üste 3 ve altındaysa. 5. günde iflas yoktur. |
| Bahşiş | En fazla tam ücretin %30'u. Kalan sabırla azalır, bir hatada yarıya, iki hatada sıfıra iner. |
| Sonsuz mod | 3 can. Sabır 45 saniye, her 5 serviste 2 saniye azalır, en az 20 saniye. İlk 5 servisten sonra müşterilerin yaklaşık %25'i aceleci, %15'i gurmedir. |
| Aceleci | Sabır 0,7 katı, küçük kova, bahşiş 2 katı. 2 ve 3. günde 1, 4 ve 5. günde 2 müşteri. |
| Gurme | Büyük kova, bitter çikolata ve Antep fıstığı hep var. Bahşiş 2 katı, tek hatada sıfır. 3 ve 4. günde 1, 5. günde 2 müşteri. |

`second_machine` yalnızca ekranda ikinci bir pişirme yeri açar, sunucu kurallarını değiştirmez.

## Mimari Kararlar (ADR)

### ADR-01: Süreyi ve kazancı sunucu belirler

- **Bağlam:** Oyun tarayıcıda çalışır ve tarayıcıdan gelen her değer değiştirilebilir. Her tıklamayı sunucuya sormak ise oyunu yavaşlatır.
- **Karar:** Siparişler gün başında sunucuda üretilir. Pişirme ve doldurma tarayıcıda akar, sunucuya yalnızca servis anında sorulur. Müşterinin süresi, stok ve kazanç sunucuda hesaplanır.
- **Gerekçe:** Sıralamaya doğrudan sahte skor gönderilemez ve oyun ağ gecikmesinden az etkilenir.
- **Sonuç:** Pişme süresini (`baked_ms`) tarayıcı bildirir. Sunucu bunun geçen süreden uzun olmadığını denetler ama tam değerini doğrulayamaz. Ders projesi için kabul edilen bir kısıttır.

### ADR-02: Veritabanı olarak PostgreSQL

- **Bağlam:** Aynı sipariş için aynı anda iki servis isteği gelebilir. Ücretsiz sunucularda uygulamanın diski çoğu zaman kalıcı değildir.
- **Karar:** SQLite yerine PostgreSQL kullanılır. Parayı, stoku veya siparişi değiştiren her işlem önce oyuncu satırını kilitler (`SELECT ... FOR UPDATE`).
- **Gerekçe:** Satır kilidi sayesinde iki istekten yalnızca biri para kazandırır. Veriler uygulamadan ayrı durduğu için yeniden yayında silinmez.
- **Sonuç:** Yerelde ve CI'da da PostgreSQL çalıştırmak gerekir, bunu `docker-compose.yml` ve CI servisi sağlar.

### ADR-03: Ekran ve API tek uygulamada

- **Bağlam:** İki kişilik ekip ve üç günlük süre var. Ayrı bir arayüz projesi ikinci bir derleme, yayın ve CORS ayarı demektir.
- **Karar:** Oyun ekranı sade HTML ve JavaScript ile yazılır, FastAPI tarafından aynı adresten sunulur.
- **Gerekçe:** Tek Docker imajı, tek canlı adres ve tek yayın adımı yeterli olur.
- **Sonuç:** Hazır arayüz bileşenlerinden vazgeçilir. Tıklamayla oynanan 2D ekran için bu kabul edilebilir.

### ADR-04: Sonsuz modda müşteriler servis oldukça planlanır

- **Bağlam:** Sonsuz modun siparişleri baştan üretilemez. Hızlı oynayan oyuncu da sıradaki müşteriyi uzun süre beklememelidir.
- **Karar:** Sunucu her zaman 6 müşteri ilerisini planlar. Her servisten sonra henüz gelmeyenler silinir ve o ana göre yeniden planlanır.
- **Gerekçe:** Plan can sayısından uzundur. Oyuncu ekranı kapatsa bile müşteriler kaçar ve oyun arka planda bir iş çalıştırmadan kendiliğinden biter.
- **Sonuç:** Ekran, her servisten sonra sipariş listesini sunucudan yeniler.
