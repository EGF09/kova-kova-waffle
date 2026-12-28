# Ürün Gereksinim Dokümanı (PRD)

## Problem

Bir müşteri sabrını kaybetmek üzereyken diğerinin waffle'ı yanmak üzere olabilir. Oyuncu hangi siparişe önce yetişeceğine, elindeki malzemeleri nasıl kullanacağına ve kazancını ne zaman harcayacağına karar verir. Amaç, beş oyun gününde doğru siparişleri zamanında servis ederek mümkün olan en yüksek toplam kazanca ulaşmaktır.

## Hedef Kitle

Kurulum yapmadan tarayıcıda oynamak isteyen, kısa turları ve zaman yönetimi oyunlarını seven oyuncular. İlk kez oynayan biri, sipariş kartlarına ve göstergelere bakarak ne hazırlayacağını ve ne kadar süresi kaldığını anlayabilmelidir.

## Kullanıcı Hikayeleri

- Oyuncu olarak gün başlamadan paramı ve stoklarımı görmek istiyorum. Böylece bütçeme göre eksik malzemeleri alabilirim.
- Oyuncu olarak her müşterinin siparişini ve kalan sabrını aynı anda görmek istiyorum. Böylece önce kime servis yapacağıma karar verebilirim.
- Oyuncu olarak waffle'ın pişme durumunu ve kovada kalan yeri görmek istiyorum. Böylece waffle'ı yakmadan ve kapasiteyi aşmadan siparişi hazırlayabilirim.
- Oyuncu olarak servis başarısız olduğunda nedenini öğrenmek istiyorum. Böylece müşteri hâlâ bekliyorsa hatamı düzeltebilirim.
- Oyuncu olarak gün sonunda kazancımı ve kaçırdığım müşteri sayısını görmek istiyorum. Böylece ertesi gün için hangi geliştirmeyi alacağıma karar verebilirim.
- Oyuncu olarak beşinci günün sonunda takma adımı ve toplam kazancımı sıralamada görmek istiyorum. Böylece sonucumu diğer oyunlarla karşılaştırabilirim.
- Oyuncu olarak alışverişle uğraşmadan, canlarım bitene kadar oynamak istiyorum. Böylece en yüksek kazancımı geçmeyi deneyebilirim.

## MVP Kapsamı

İlk sürüm, tarayıcıda tıklayarak oynanan tek kişilik bir 2D kafe oyunudur.

1. **Giriş ve hazırlık.** Oyun bir açılış ekranıyla başlar. Oyuncu takma adla yeni bir oyun başlatır. Aynı tarayıcıda en fazla üç oyun saklanır, oyuncu istediğine devam eder veya onay vererek siler. Her gün başlamadan önce bütçesiyle malzeme ve geliştirme alabilir. Sunucu hazır olana kadar açılıştaki düğme “Kafe açılıyor…” yazar ve oyun süresi işlemez.
2. **Siparişler.** Aynı anda en fazla üç müşteri bekler. Her kartta istenen kova boyu, malzemeler ve sabır çubuğu görünür. Sabrı tükenen müşteriye servis yapılamaz. 2. günden itibaren aceleci, 3. günden itibaren gurme müşteriler de gelir. Görünüşleri ve kartları tiplerini belli eder, alışveriş ekranı o gün kaçının geleceğini yazar.
3. **Pişirme ve doldurma.** Gösterge çiğ, tam pişmiş ve yanık durumlarını gösterir. Oyuncu küçük, orta veya büyük kovaya sırasıyla en fazla 3, 5 veya 7 malzeme ekleyebilir. Seçili siparişe göre sıradaki düğme parlar. Stok siparişe yetmiyorsa bu yazıyla belirtilir.
4. **Servis.** Çiğ veya yanık waffle, kapasite aşımı ve yetersiz stok durumunda oyun nedeni gösterir. Sipariş, süre kaldığı sürece düzeltilebilir. Eksik veya yanlış malzeme ücreti ve bahşişi düşürür. Siparişten çok farklı bir kovayı müşteri reddeder. Bu durumda malzemeler harcanır, oyuncu para kazanmaz ve sipariş kapanır.
5. **Gün sonu.** Süre dolduğunda veya açık sipariş kalmadığında gün biter. Özet ekranı kazancı, mutlu ve kaçan müşteri sayısını, her müşterinin yıldızını ve restoran puanının nasıl değiştiğini gösterir.
6. **Sıralama.** Beş günü tamamlayan oyunlar toplam kazanca göre sıralanır. Alışveriş için harcanan para eldeki bakiyeyi azaltır. Sıralamada sunucunun hesapladığı toplam kazanç kullanılır.
7. **Sonsuz mod.** Oyuncu isterse günler ve alışveriş olmadan, sınırsız malzemeyle oynar. Kaçan veya kovayı almayan üç müşteriden sonra oyun biter. Kazançlar ayrı bir sıralamada gösterilir.
8. **Restoran puanı.** Müşteri, siparişin doğruluğuna ve bekleme süresine göre 1-5 yıldız verir. Yıldızların ortalaması restoranın puanıdır. Beş günlük oyunda puan gün sonunda değişir, ertesi günün müşteri sayısını ve kova ücretini etkiler. Alışveriş ekranı o gün kaç müşteri beklendiğini yazar. Sonsuz modda puan her müşteriden sonra değişir ve yalnızca ücreti etkiler. Sıralamada kazancın yanında görünür.
9. **İflas.** Beş günlük oyunda oyuncunun malzeme alacak parası yoksa ve elindekiyle kalan hiçbir müşteriye servis yapamıyorsa büfe beklemeden kapanır. Puanı iki gün üst üste 3 veya altında kalan büfe de iflas eder, ilk düşük günden sonra uyarı görünür. Beşinci günde iflas yoktur. İflas eden oyun sıralamaya girmez.

| Seçenek | İlk sürümde bulunacaklar |
| :--- | :--- |
| 3 sos | Sütlü, beyaz ve bitter çikolata |
| 4 meyve | Çilek, muz, kivi ve yaban mersini |
| 3 süsleme | Antep fıstığı, fındık ve renkli şeker |
| 3 geliştirme | Daha hızlı pişiren makine, aynı anda iki waffle pişirmek için ikinci makine ve müşterilerin bekleme süresini uzatan sabırlı müşteri geliştirmesi |

## Kapsam Dışı

İlk sürümde 3D grafikler, çok oyunculu mod, kafe dekorasyonu ve ayrı bir mobil uygulama yer almayacaktır.
