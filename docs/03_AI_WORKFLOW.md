# Yapay Zeka Kullanım ve Hata Günlüğü

Bu günlük geliştirme sürerken güncellenir.

## Kullanılan YZ Araçları

| Araç | Kullanım amacı |
| :--- | :--- |
| Claude Code | Ödev isterlerinin analizi, planlama, Trello kartları, mimari belgesi, kod, test, Docker ve CI |

## Başarılı Prompt Örnekleri

### 1. Fikri isterlerle karşılaştırma
> peki bu haliyle bütün isterleri mantık olarak kapsıyor mu

**Sonuç:** O sıradaki proje fikri her isterle tek tek karşılaştırıldı. Riskli noktalar kod yazılmadan görüldü ve sonunda tek başına web'de çalışan bu oyuna karar verildi.

### 2. İsterlere dayalı plan
> şimdi ilk başta projeyi hocanın isterlerine göre planla eksiği kalmasın 3 günlük bir plan oluşturmanı istiyorum teslim tarihi salı akşamı ona göre

**Sonuç:** Üç günlük iş listesi ve yetişmezse çıkarılacak özelliklerin sırası çıktı. Bu plan iki kişiye bölünüp 17 karta dönüştürüldü.

## YZ Hataları ve İnsan Müdahalesi

### Vaka 1: Kart tarihlerinin yanlış anlaşılması (27 Aralık)
- **Ne oldu:** Kartlardaki "1. Gün" yazılarının yerine son günün yazılması istendi. YZ bunu "bütün kartların tarihi teslim günü olsun" diye yorumladı ve 17 kartın hepsine 29 Aralık verdi.
- **Nasıl fark edildi:** Ege panoya bakınca işlerin kendi bitiş günlerinin kaybolduğunu gördü.
- **Nasıl düzeltildi:** Ege isteği örnekle açıkladı ("27 Aralık'ta bitecekler"). Kartlara 27, 28 veya 29 Aralık olarak kendi tarihleri verildi.
- **Çıkarılan ders:** Birden fazla anlama gelebilen toplu değişikliklerde önce tek örnek üzerinden anlaşmak gerekir.

### Vaka 2: Koda yazılan veritabanı şifresi (27 Aralık)
- **Ne oldu:** YZ, yerel geliştirme veritabanının şifresini `docker-compose.yml` ve `ci.yml` içine açık yazdı. Paketleri de alt bağımlılıklarını kilitlemeden kurdu. `AGENTS.md` gizli bilgilerin koda gömülmemesini istiyordu.
- **Nasıl fark edildi:** Lint ve 7 test geçti, ama PR'daki SonarCloud taraması 2'si yüksek önemde 6 güvenlik uyarısı verdi.
- **Nasıl düzeltildi:** Yerel veritabanı şifresiz ve yalnızca bilgisayarın kendisinden erişilebilir hale getirildi, paketler özetleriyle (hash) kilitlendi. Gerçek bir şifre sızmadı.
- **Çıkarılan ders:** Testlerin geçmesi kodun güvenli olduğunu göstermez, tarama sonucu da okunmalıdır.

### Vaka 3: Hiç çalışmayan CI (27 Aralık)
- **Ne oldu:** YZ, Vaka 2'yi düzeltirken `ci.yml` içine tırnaksız `:all: ` içeren bir komut yazdı. YAML bunu ayrı bir alan sandı, dosya geçersiz oldu ve GitHub testleri hiç başlatmadı.
- **Nasıl fark edildi:** PR'da SonarCloud yeşildi, ama kontrol listesinde `lint-and-test` ve `docker` işleri yoktu.
- **Nasıl düzeltildi:** Komut çok satırlı `run: |` biçimine alındı ve dosya yüklenmeden önce bir YAML okuyucuyla doğrulandı.
- **Çıkarılan ders:** Kırmızı kontrol olmaması yetmez, beklenen kontrollerin gerçekten çalıştığına da bakılmalıdır.
