# Yapay Zeka Kullanım ve Hata Günlüğü

Bu günlük geliştirme sürerken güncellenir.

## Kullanılan YZ Araçları

| Araç | Kullanım amacı |
| :--- | :--- |
| Claude Code | Ödev isterlerinin analizi, planlama, Trello kartları, mimari belgesi, kod, test, Docker ve CI |
| Codex | Tuba'nın işleri: PRD, oyun kuralları, birim ve entegrasyon testleri, oyun ekranı, restoran tasarımı, müşteri animasyonları, sürükle-bırak ve hata düzeltme |
| T3 Code (Claude Opus 5.6 ile) | Ömer'in eklediği müşteri tipleri ve sonsuz mod |

## Başarılı Prompt Örnekleri

### 1. Fikri isterlerle karşılaştırma
> peki bu haliyle bütün isterleri mantık olarak kapsıyor mu

**Sonuç:** O sıradaki proje fikri her isterle tek tek karşılaştırıldı. Riskli noktalar kod yazılmadan görüldü ve sonunda tek başına web'de çalışan bu oyuna karar verildi.

### 2. İsterlere dayalı plan
> şimdi ilk başta projeyi hocanın isterlerine göre planla eksiği kalmasın 3 günlük bir plan oluşturmanı istiyorum teslim tarihi salı akşamı ona göre

**Sonuç:** Üç günlük iş listesi ve yetişmezse çıkarılacak özelliklerin sırası çıktı. Bu plan iki kişiye bölünüp 17 karta dönüştürüldü.

### 3. Restoran görünümü (28 Aralık, Tuba, Codex)
> pekı restorant goruntusunde kucuk bı ınsanın yonettıgı musterılerın gelıp gıttıgı bır yapıda yapabılır mıyız

**Sonuç:** Hareketli bir aşçının çalıştığı, müşterilerin gelip sipariş verdiği ve ayrıldığı restoran ekranı ortaya çıktı.

### 4. Sesleri dinleyerek seçme (28 Aralık)
> sesleri de değiştirsek nasıl olur

**Sonuç:** YZ sesleri duyamadığını baştan söyledi ve her sesin seçeneklerini yan yana çalan bir deneme sayfası hazırladı. Ege dinleyip seçti, beğenmediği kasa ve hata sesleri için ikinci tur yapıldı. YZ seslerin çaldığını ölçtü, güzel olup olmadığına insan karar verdi.

### 5. Müşteri çeşitliliği (28 Aralık, Ömer)
> müşteri çeşitliliğini arttırmak istiyorum ne ekleyebilirim

**Sonuç:** YZ dört müşteri tipi önerdi, teslim yakın olduğu için aceleci ve gurmenin yeteceğini söyledi. Ömer bu küçük paketi onayladı. Özellik 29 Aralık'ta Ege'nin isteğiyle beş günlük oyuna da eklendi.

### 6. Sorunu tarif etme (29 Aralık)
> biraz animasyon ekleyelim ve oyunda kullandığımız butonlar çok dikkat çekici değil ekran daha ilgi çekiyor oyuna odaklanamıyoruz bence

**Sonuç:** İstek yalnızca "daha güzel yap" demiyor, sorunu da söylüyordu. Bu yüzden animasyon eklemekle kalınmadı: üstteki sahne küçülüp soldu, düğmeler büyüdü ve basılacak düğme parlamaya başladı.

### 7. Yaşanan durumdan kural çıkarma (29 Aralık)
> mesela ben şuan 0 paradayım ve hiçbir şey alamıyorum ve hiçbir sipariş veremiyorum bu ve benzeri durumlarda bence iflas etmeli çünkü zaman kaybı

**Sonuç:** Ege oynarken çıkmaza girdiği anı anlattı. Parası ve kullanılabilir malzemesi biten büfenin kapanması bu istekten çıktı. Aynı mesajda istenen düşük puandan iflas kuralı da eklendi.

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

### Vaka 4: Müşteriyle birlikte silinen waffle (28 Aralık, Tuba, Codex)
- **Ne oldu:** Codex waffle hazırlığını müşteriye bağlı tasarladı. Müşterinin bekleme süresi dolunca hazırlanan waffle ve kovadaki malzemeler de sıfırlanıyordu.
- **Nasıl fark edildi:** Tuba oyunu kendisi oynarken gördü.
- **Nasıl düzeltildi:** Tuba hazırlığın müşteriye değil makineye bağlı olmasını istedi. Artık müşteri gitse de ürün tezgâhta kalıyor ve başka müşteriye verilebiliyor. Tuba düzeltmeden sonra yeniden oynayıp sorunun çözüldüğünü gördü.
- **Çıkarılan ders:** Hazırlığın müşteri gidince ne olacağı gibi ara durumlar YZ'ye baştan söylenmeli, sonra oynanarak denenmelidir.

### Vaka 5: Testlerden geçen ama bekleten oyun (28 Aralık)
- **Ne oldu:** Müşterilerin geliş saatleri gün başında belirleniyor, servis hızlı olsa da değişmiyordu. Dördüncü müşteri, ilk müşterinin sabır süresi dolmadan gelmiyordu. Kurallar doğru çalıştığı için testler bunu göstermedi.
- **Nasıl fark edildi:** Ege canlı deneme bitince hataların listelenmesini istedi. Betikle gerçek saatte oynanan beş günde oyun 30 saniyeye yakın boş kaldı. Aynı denemede ilk gün malzemenin yetmediği ve eksik kovaya tam ücret ödendiği de görüldü.
- **Nasıl düzeltildi:** Ege listedeki 7 sorunun düzeltilmesini istedi, kendisi de sepeti sıfırlama düğmelerini ekletti. Servisten sonra sıradaki müşteri öne çekildi, yerel denemede 3. gün 123 saniyeden 34 saniyeye indi. Ege yeni sürümü onayladıktan sonra PR açıldı.
- **Çıkarılan ders:** Testler kuralı denetler, oyunun akıcı olup olmadığını göstermez. Bunun için gerçek saatle oynamak gerekir.

### Vaka 6: Ekrandaki "nullnull" yazısı (29 Aralık)
- **Ne oldu:** YZ iflas uyarısını eklerken uyarı veya özel müşteri olmayan günlerde boş kalan iki bölümü de ekrana yazdırdı. 1. günün alışveriş ekranında "nullnull" yazısı çıktı ve düzen kaydı. Hata testlerden geçti ve canlıya da çıktı.
- **Nasıl fark edildi:** Ege koyu temayı denerken gördü ve ekran görüntüsüyle bildirdi. Yazı YZ'nin kendi ölçüm çıktısında da vardı, ama YZ fark etmemişti.
- **Nasıl düzeltildi:** Boş bölümler artık hiçbir ekrana yazılmıyor. Bunun için bir test eklendi ve düzeltme geri alındığında testin başarısız olduğu görüldü. Ege'nin isteğiyle birleştirmeden önce yerelde, sonra canlıda uçtan uca deneme yapıldı.
- **Çıkarılan ders:** YZ'nin "testler geçti" demesi yetmez, değişen ekrana bir insan da bakmalıdır.
