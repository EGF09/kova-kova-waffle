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
| Oyun ekranı | `src/web/` | Animasyon, pişirme göstergesi, kova doldurma. Para veya skor hesaplamaz. |
| API | `src/main.py`, `src/api/` | İstekleri doğrular, zamanı tutar, sonucu kaydeder. |
| Oyun kuralları | `src/game/` | Kapasite, pişme, sipariş uyumu, sabır, stok ve kazanç. Veritabanını ve saati bilmez, değerleri parametre olarak alır. |
| Veritabanı erişimi | `src/db/` | Tablolar ve sorgular. |

### Bir siparişin akışı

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
        string token_hash
        int money
        int total_earned
        datetime created_at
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
        string bucket_size
        json ingredients
        datetime arrives_at
        datetime expires_at
        string status
        int payment
        int tip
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

- Bir `PLAYERS` kaydı, 5 günlük tek bir oyundur. Takma ad benzersiz değildir, aynı kişi yeniden oynayabilir.
- `GAME_DAYS` içinde `(player_id, day_number)` benzersizdir, aynı gün iki kez başlatılamaz.
- `ORDERS.status` değerleri: `open`, `served`, `rejected`. Süresi dolan sipariş ayrıca işaretlenmez, `expires_at` değerinden anlaşılır.
- `STOCK.quantity` ve `PLAYERS.money` sıfırın altına düşemez, bunu veritabanı kısıtı da engeller.
- Para tam sayı olarak tutulur.

## API Özeti

Oyuncu oluşturulunca rastgele bir anahtar verilir. Sıralama, sağlık kontrolü ve oyuncu oluşturma dışındaki istekler bu anahtarı `Authorization: Bearer <anahtar>` başlığında gönderir. Veritabanında anahtarın yalnızca özeti (hash) saklanır.

| Uç nokta | Görevi | Başlıca hatalar |
| :--- | :--- | :--- |
| `GET /health` | Uygulama ve veritabanı durumu | `503` veritabanına ulaşılamıyor |
| `POST /api/players` | Takma adla yeni oyun | `422` geçersiz takma ad |
| `GET /api/state` | Para, stok, geliştirmeler, gün ve siparişler | `401` geçersiz anahtar |
| `POST /api/stock/purchases` | Malzeme satın alma (gün başlamadan) | `409 NOT_ENOUGH_MONEY`, `409 DAY_IN_PROGRESS` |
| `POST /api/upgrades` | Geliştirme satın alma (gün başlamadan) | `409 NOT_ENOUGH_MONEY`, `409 ALREADY_OWNED`, `409 DAY_IN_PROGRESS` |
| `POST /api/days` | Sıradaki günü başlatma | `409 DAY_IN_PROGRESS`, `409 GAME_FINISHED` |
| `POST /api/orders/{id}/serve` | Siparişi servis etme | Aşağıdaki tablo |
| `GET /api/leaderboard` | 5 günü tamamlayan oyunlar, toplam kazanca göre | - |

Gün, süresi dolunca veya açık sipariş kalmayınca biter. Bunun için ayrı bir istek yoktur.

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
| `409 OUT_OF_STOCK` | Malzeme yetersiz | Evet |
| `422 BUCKET_OVERFLOW` | Kova kapasitesi aşıldı | Evet |
| `422 WAFFLE_RAW` / `422 WAFFLE_BURNT` | Waffle çiğ veya yanık | Evet |
| `422 INVALID_BAKE_TIME` | Pişme süresi, müşteri geldiğinden beri geçen süreden uzun | Evet |

Kurala uygun ama çok hatalı kovayı müşteri almaz: yanıt `200` ve `accepted: false` olur, malzemeler harcanır, sipariş `rejected` olarak kapanır.

Hata yanıtlarının biçimi ortaktır: `{"code": "BUCKET_OVERFLOW", "message": "Orta kova en fazla 5 malzeme alır."}`

### Sabit kodlar

| Tür | Kodlar |
| :--- | :--- |
| Kova (kapasite) | `small` (3), `medium` (5), `large` (7) |
| Sos | `milk_chocolate`, `white_chocolate`, `dark_chocolate` |
| Meyve | `strawberry`, `banana`, `kiwi`, `blueberry` |
| Süsleme | `pistachio`, `hazelnut`, `sprinkles` |
| Geliştirme | `fast_machine`, `second_machine`, `patient_customers` |

### Servis kuralları ve puanlama

`src/game/rules.py` içindeki `generate_order(rng)` her siparişe bir sos, bir meyve ve bir süsleme koyar. Kalan yerlere kapasiteyi aşmadan rastgele farklı malzemeler ekleyebilir.

`serve` siparişi ve hazırlanan kovayı karşılaştırır. API, müşterinin gelişinden beri geçen süreyi ve toplam sabır süresini milisaniye olarak verir. Sabır süresine ulaşıldığında servis kapanır. Aynı malzemenin her kullanımı bir stok birimi gerektirir.

İlk oynanış denemeleri için seçilen değerler şunlardır.

- Normal makinede 4–6 saniye, hızlı makinede 3–5 saniye arası tam pişmiş sayılır. İki sınır da dahildir.
- Küçük, orta ve büyük kovanın taban ödemesi sırasıyla 30, 50 ve 70 birimdir.
- Katman sırası puanı etkilemez. Eksik ve fazla malzeme adetlerinden büyük olanı hata sayısını verir. Örneğin çilek yerine muz koymak tek hatadır.
- Hatasız serviste 10, tek hatada 5 birim bahşiş verilir. Yanlış kova boyunda veya en az iki hatada müşteri kovayı reddeder ve kazanç sıfır olur.

`ServiceError` oluşursa stok ve para değişmez. `Sale` dönerse API, müşteri kovayı reddetse bile kullanılan malzemeleri stoktan düşer ve siparişi kapatır. Kasaya yalnızca `earnings` (ödeme ve bahşiş toplamı) eklenir.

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
