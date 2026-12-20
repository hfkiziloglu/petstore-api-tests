# Karşılaştırma Deneyi: Elle Tasarlanan Testler ve Schemathesis

Bu belge, projenin elle tasarlanmış pytest test takımını, literatürde öne çıkan otomatik bir REST API test aracıyla,
**Schemathesis** ile aynı sistem üzerinde ve aynı ölçütlerle karşılaştırır.

## 1. Araç seçimi ve gerekçesi

Schemathesis, OpenAPI belirtiminden **özellik tabanlı testler** (*property-based testing*) üreten açık kaynaklı bir kara kutu
araçtır. Python'daki Hypothesis kütüphanesini kullanır [4]. Kullanıcı test senaryosu yazmaz. Araç, belirtimdeki her işlem için
binlerce girdi üretir ve yanıtları belirtimden türettiği genel kurallara (kahinlere) göre denetler: sunucu hatası olmaması,
durum kodu, içerik türü, başlık ve gövde şemasına uygunluk, geçersiz girdinin reddedilmesi, kimlik doğrulama vb.

Seçim gerekçeleri:

- **Literatürdeki yeri.** Kim vd. [2], 10 REST API test aracını 20 gerçek servis üzerinde karşılaştırmış ve *"Schemathesis is the
  next best black-box tool"* sonucuna varmıştır. Yani Schemathesis, kara kutu araçlar arasında EvoMasterBB'den sonra en
  başarılı araçtır. Aynı çalışma, Schemathesis'in `cats` ve `got-swag` araçlarından belirgin şekilde daha başarılı olduğunu
  başka bir rapora dayanarak belirttiği için bu iki aracı karşılaştırmaya almamıştır.
  Golmohammadi vd.'nin derlemesi [1] de Schemathesis'i, REST API'lerin anlamsal özelliklerini belirtimden türeten çalışmalara
  örnek gösterir.
- **Yaklaşım uyumu.** Bu projenin test takımı da kara kutu yaklaşımını kullanır. Beyaz kutu bir araçla (ör. EvoMasterWB)
  yapılacak bir karşılaştırma, kaynak koda erişim gerektirdiği için adil olmazdı.
- **Pratiklik.** Python ile yazılmıştır, `pip` ile kurulur ve yalnızca belirtimle, tek komutla çalışır. Bir diğer kara kutu
  araç olan RESTest [3] ise belirtimin yanında YAML biçiminde ayrı bir test modeli (yapılandırma dosyası) kullanır.

## 2. Deney düzeneği

| Öğe | Değer |
|---|---|
| Test edilen sistem | `swaggerapi/petstore3@sha256:7013040e…` (CI ile aynı, digest ile sabitlenmiş imaj) |
| Başlangıç durumu | Her çalıştırmadan önce konteyner silinip yeniden başlatıldı. Petstore verisi bellekte tutulduğundan her çalıştırma aynı başlangıç verisiyle başlar |
| Araç sürümü | Schemathesis 4.36.4 (`requirements-karsilastirma.txt`) |
| Test aşamaları | `examples`, `coverage`, `fuzzing`, `stateful` (hepsi) |
| Kahinler | `--checks all` |
| Üretim sınırı | `--max-examples 100` (işlem başına) |
| Tekrarlanabilirlik | `--seed` 403, 404, 405 · `--workers 1` · `--generation-database none` |
| Kapsam ölçümü | Schemathesis'in HAR kaydı, **bu projenin kendi** `api/coverage.py` modülüyle işlendi (`karsilastirma/schemathesis_kapsam.py`) |

Çalıştırma komutu (seed 403 için):

```
st run http://localhost:8080/api/v3/openapi.json --wait-for-schema 60 --checks all \
   --phases examples,coverage,fuzzing,stateful --max-examples 100 --seed 403 --workers 1 \
   --generation-database none --report har,junit --report-dir reports/schemathesis/seed-403
python -m karsilastirma.schemathesis_kapsam reports/schemathesis/seed-403
```

**Neden `--generation-database none`?** Schemathesis, bulduğu hatalı girdileri varsayılan olarak `.schemathesis/` klasöründe
saklar ve sonraki çalıştırmalarda bunları yeniden dener. Deneyin ilk denemesinde bu özellik açık kalmıştı. Bu durumda seed 404 ve
405, seed 403'ün bulduklarını hazır almış olabilirdi ve "seed'ler tutarlı sonuç veriyor" gözlemi geçersiz olurdu. Bu fark
edildikten sonra önbellek silindi, üç seed `--generation-database none` ile yeniden çalıştırıldı ve ayrıca seed 404, **tamamen boş**
bir önbellekle bir kez daha çalıştırıldı. Üç durumda da sonuçlar birebir aynı çıktı (aynı istek ve hata sayıları). Önbelleğin bu
deneyde sonuçları etkilemediği böylece doğrulanmıştır. Not: Schemathesis, bu seçenek verilse bile bulduğu hataları
`.schemathesis/default/cache/crashes/` altına yazmaya devam eder. Klasör `.gitignore`'a eklenmiştir.

## 3. Ölçüm sonuçları

| Ölçüt | Elle: temel çizgi ¹ | Elle: son takım ² | Schemathesis seed 403 | seed 404 | seed 405 |
|---|---|---|---|---|---|
| Test sayısı / üretilen test durumu | 56 | 70 | 1451 | 872 | 1080 |
| Gönderilen istek ³ | 94 | 111 | 1451 | 872 | 1080 |
| Çalışma süresi | 2,6 sn | 3,4 sn | 54 sn | 31 sn | 41 sn |
| İşlem kapsamı | 19/19 | 19/19 | 19/19 | 19/19 | 19/19 |
| Durum kodu kapsamı | 22/32 (%69) | 23/32 (%72) | 21/32 (%66) | 23/32 (%72) | 21/32 (%66) |
| Gözlenen ama belgelenmemiş kod | 6 | 9 | 17 | 17 | 17 |
| Araç tarafından bildirilen "benzersiz hata" | — | — | 63 | 59 | 67 |
| Doğrulanmış bulgu | 15 | 23 ⁴ | 15 (üç seed'de aynı, bkz. bölüm 5) | | |

¹ Schemathesis çalıştırılmadan önceki takım (B1–B15). ² Regresyon testleri (R1–R11) eklendikten sonra. ³ Elle tasarlanan takımda test
sonu temizlik çağrıları hariçtir. ⁴ 22'si otomatik testle denetlenir. B19 bilinçli olarak otomatikleştirilmemiştir (bkz. 6.5).

**Seed'e duyarlılık:** Üretilen istek sayısı seed'e göre %40'a varan oranda, durum kodu kapsamı ise 2 kod değişmektedir. Buna karşılık
bildirilen hata kategorileri (10 ST kodu), 500 döndüren uç noktalar (aynı 9 işlem ve durum geçişli aşama) ve eşleşen bulgular üç
seed'de de aynıdır. Yani Schemathesis'in **bulguları** seed'e duyarlı değildir. Rakamları ise duyarlıdır ve tek bir çalıştırmayla
raporlanmamalıdır.

## 4. Ayıklama: "benzersiz hata" sayısından gerçek bulgulara

Schemathesis'in bildirdiği her başarısızlık elle incelendi. Kendiliğinden tekrarlanmayan her durum, temiz bir Petstore konteynerinde
tek başına `curl` ile yeniden üretildi ve sunucu günlüğündeki kök nedenle (`NullPointerException`, `ClassCastException`)
doğrulandı. Sonuçlar dört gruba ayrıldı:

| Grup | İçerik | Sonuç |
|---|---|---|
| **Yeni gerçek hata** | Tek istekle tekrarlanan 500'ler (`id`'siz ekleme, boş form, gövdesiz liste…), iki adımlı durum bozulmaları, kimlik doğrulama, başlık biçimi, belirtim uyumsuzlukları | **B16–B23** olarak `bulgular.md`'ye eklendi |
| **Var olan bulgu** | Eksik `name` kabulü, `name` olmadan form güncellemesinin reddi, belgelenmemiş 400/200 kodları, JSON olmayan gövde, geçersiz `status` | B1, B4, B5, B6, B7, B13, B14 ile eşleştirildi |
| **Yan etki** | Temiz sunucuda normal yanıt veren 500'ler (`GET /user/theUser`, `DELETE /user/0`, garip karakterli `findByTags`) | Ayrı hata değil. B19 ve B20'deki durum bozulmasının sonucu |
| **Yanlış alarm** | `TRACE` metoduna 405 yerine 403 dönmesi (ST204) | TRACE'in kapatılması bilinçli bir güvenlik önlemidir, kayda alınmadı |
| **Doğrulanamadı** | `POST /pet/{petId}/uploadImage` 500 (özel karakterli `additionalMetadata`) | Aynı istek temiz sunucuda 200 döndü. Önceki isteklerin bıraktığı duruma bağlı. Kök neden bulunamadığı için kayda alınmadı |

**Önemli gözlem:** Schemathesis'in "benzersiz hata" sayısı, gerçek kusur sayısının çok üzerindedir. Aynı kök neden farklı
uç noktalarda ve farklı kahinlerle birden çok kez sayılır. Örneğin tek bir kullanıcı adsız kayıt (B19), üç ayrı işlemde "sunucu
hatası" ve "belgelenmemiş durum kodu" olarak raporlanmıştır. Kim vd. [2] de araçları "benzersiz 500 hatası" sayısıyla
karşılaştırır. Bu deney, böyle bir sayının, kök neden ayıklaması yapılmadan yorumlanmasının yanıltıcı olabileceğini göstermektedir.

## 5. Hata kesişimi

| Bulgu | Önem | Elle tasarlanan testler | Schemathesis |
|---|---|---|---|
| B1 Content-Type JSON, gövde metin | Orta | ✅ | ◐ Aynı kusuru login yanıtında buldu (ST109), 404 yanıtında değil |
| B2 Tutarsız hata formatları | Düşük | ✅ | ❌ |
| B3 İç teknoloji bilgisi ifşası | Düşük | ✅ | ❌ Bu türden bir kahini yok |
| B4 Belirtimde başarı kodu yok | Düşük | ✅ | ✅ ST103 |
| B5 Zorunlu alan doğrulanmıyor | Yüksek | ✅ | ✅ ST201, ST108 |
| B6 Enum doğrulanmıyor | Yüksek | ✅ | ◐ Dolaylı: Geçersiz değeri kaydettikten sonra okuma yanıtının şemaya uymadığını buldu |
| B7 Olmayan kaydı silmek 200 | Düşük/Orta | ✅ | ◐ "Belgelenmemiş 200" olarak buldu. Kaydın var olmadığını değerlendirmedi |
| B8 Envanter yanlış şeyi sayıyor | Orta | ✅ (metamorfik) | ❌ |
| B9 Miktar doğrulanmıyor | Yüksek | ✅ | ❌ Belirtimde `minimum` olmadığı için hata sayamaz |
| B10 Sahte bilgilerle giriş | **Kritik** | ✅ | ❌ |
| B11 Şifre yanıtta dönüyor | Yüksek | ✅ | ❌ Şifre çıktıda göründü, hiçbir kahin yakalamadı |
| B12 Kimlik bilgisi URL'de | Orta | ✅ (belirtim incelemesi) | ❌ |
| B13 Geçersiz girdi: 405 yerine 400 | Düşük | ✅ | ✅ ST103 |
| B14 İsteğe bağlı `name` zorunlu | Orta | ✅ | ✅ ST202 |
| B15 Kısmi güncelleme veri siliyor | Yüksek | ✅ | ❌ |
| B16 Kimlik doğrulama uygulanmıyor | **Kritik** | ❌ | ✅ ST401 |
| B17 Geçici dosya yolu ifşası | Düşük | ❌ | ◐ Yanıtta göründü, kahin yakalamadı. Çıktının elle incelenmesiyle bulundu |
| B18 `id`'siz ekleme → 500 | Yüksek | ❌ | ✅ ST101 |
| B19 Kullanıcı adsız kayıt kalıcı bozulma | Yüksek | ❌ | ✅ ST101 (durum geçişli aşama) |
| B20 Tür doğrulaması yok, `findByTags` çöküyor | Yüksek | ❌ | ✅ ST101, ST108, ST201 |
| B21 Boş girdide 500 | Orta | ❌ | ✅ ST101 |
| B22 `X-Expires-After` biçimi | Orta | ❌ (yalnızca varlığına bakılıyordu) | ✅ ST108 |
| B23 Diğer belirtim uyumsuzlukları | Orta | ❌ | ✅ ST202, ST108 |

✅ buldu · ◐ kısmen veya dolaylı · ❌ bulamadı

**Özet (23 bulgu):**

| | Elle tasarlanan testler | Schemathesis |
|---|---|---|
| Tam buldu | 15 | 11 |
| Kısmen veya dolaylı buldu | 0 | 4 |
| Bulamadı | 8 | 8 |
| **Yalnızca bu yöntemin bulduğu** | **8** (B2, B3, B8, B9, B10, B11, B12, B15): 1 Kritik, 3 Yüksek, 2 Orta, 2 Düşük | **8** (B16–B23): 1 Kritik, 3 Yüksek, 3 Orta, 1 Düşük |

İki yöntemin her biri, diğerinin bulamadığı 8 bulgu bulmuştur. Her iki grupta da 1 Kritik ve 3 Yüksek önemli bulgu vardır.
Yöntemlerden herhangi biri tek başına kullanılsaydı, bulguların yaklaşık üçte biri ve iki Kritik bulgudan biri gözden kaçacaktı.

## 6. Tartışma

### 6.1 İki yöntem farklı hata sınıflarını buluyor

Schemathesis'in bulduklarının ortak noktası, **belirtimin biçiminden** türetilebilmeleridir. Belirtim "bu alan tamsayı", "bu alan
zorunlu değil", "bu başlık `date-time`", "bu işlem kimlik doğrulama ister" der ve araç bunların her birini kendiliğinden denetler.
Elle tasarlanan testlerin bulup aracın kaçırdıkları ise **belirtimin anlamından** veya iş mantığından çıkar:

- B8: Envanterin "hayvanları" sayması gerektiği yalnızca açıklama metninde yazar. Yanıt şemaya tamamen uyar
- B9: Eksi adetli siparişin anlamsız olduğu belirtimde yazmaz, iş mantığından çıkar
- B10, B11, B15: Yanıtın biçimi doğrudur. Yanlış olan, davranışın kendisidir

Bu gözlem, Golmohammadi vd.'nin [1] tespitiyle örtüşür: REST API testinde hata bulmanın genel **kahinleri** (*test oracle*),
durum koduna dayalı servis hataları (5xx) ve belirtime göre şema ihlalleridir. Kim vd. [2] de araçların hata bulma yeteneğini
benzersiz 500 hatası ve hata noktası sayısıyla ölçer. Bu ölçüm, sunucu hatası üretmeyen ve şemaya uyan yanıtlarla ortaya çıkan
mantık hatalarını (B8, B9, B10, B11, B15) tanımı gereği dışarıda bırakır. Bu projedeki en yüksek önemli bulguların bir kısmı tam
olarak bu sınıftadır.

### 6.2 Elle tasarlanan testler, tasarımcının varsayımlarıyla sınırlı

Schemathesis'in bulduğu hataların çoğu, test takımımızın **örtük varsayımlarını** ortaya çıkardı:

| Varsayım | Gizlediği hata |
|---|---|
| Test verisi üreticisi (`new_pet()`) her kayda bir `id` ekler | B18 |
| İstemci yalnızca JSON gönderir (belirtim form ve XML de tanımlar) | B20, B21 |
| Hiçbir test kimlik bilgisi göndermez ve göndermemenin sonucunu denetlemez | B16 |
| Başlıkların yalnızca **var olduğu** denetlenir, biçimi denetlenmez (zayıf kahin) | B22, B17 |
| Hatalı veri kaydedildikten sonra **başka** işlemlerin etkilenip etkilenmediği denenmez | B19, B20 |

Son satır özellikle önemlidir. B19 ve B20 iki adımlı hatalardır: Hatalı girdi kabul edilir (bu kısmı B5/B6 ile zaten biliyorduk),
ancak asıl zarar **sonraki, tamamen geçerli** isteklerde görülür. Schemathesis bunları durum geçişli (*stateful*) aşamasında,
API bağlantılarını (*OpenAPI links*) izleyerek bulmuştur.

### 6.3 Kapsam ölçütü üzerine iki gözlem

**(a) Hacim kapsam değildir.** Schemathesis, elle tasarlanan takımın 8–13 katı istek göndermesine rağmen durum kodu kapsamında onu
geçememiştir. İki yöntemin birleşimi 24/32 (%75) koda ulaşır. Farklar öğreticidir:

| Kod | Kim kapsadı | Sebep |
|---|---|---|
| `GET /user/{username}` 404 | Yalnızca elle tasarlanan takım | Schemathesis üç seed'de de belirtimdeki örnek kullanıcıyı (`theUser`) kullandı. Bu kullanıcı var olduğu için 404 hiç üretilmedi. Var olmayan kayıt, bir test tasarımcısının ilk düşündüğü denklik sınıflarından biridir |
| `GET /pet/findByTags` 400 | Önce yalnızca Schemathesis, R11'den sonra ikisi de | Boş etiket listesi. Elle tasarımda kaçırılan bir sınır değer. Senaryo belgesinde bu kod yanlışlıkla "hedeflenemez" olarak sınıflandırılmıştı (düzeltme kaydı ⁴) |
| `GET /user/{username}` 400 | Yalnızca Schemathesis | Bkz. (b) |

**(b) Ölçüt, kodun neden döndüğünü bilmez.** `GET /user/{username}` için belgelenen 400'ün anlamı "geçersiz kullanıcı adı"dır.
Schemathesis bu kodu, `Accept: ;` ve `Content-Type: ;` gibi bozuk başlıklarla gönderdiği isteklerle elde etmiştir. Yanıt, uygulamanın
değil Jetty sunucusunun HTML hata sayfasıdır. Durum kodu kapsamı bu kodu "kapsandı" sayar, oysa belgelenen davranış hiç
denenmemiştir. Bu, belirtim tabanlı kapsam ölçütlerinin bilinen bir sınırıdır: Bir kodun **gözlenmesi**, ilgili davranışın
**sınanması** anlamına gelmez.

İki yöntem birlikte kullanıldığında kapsanmayan 8 kodun 7'si API hatasından kaynaklanır (sunucu bu kodları hiç döndürmez: B5, B6,
B7, B10, B13), 1'i ise (`DELETE /user/{username}` 400) belirtimin "geçersiz kullanıcı adı"nı tanımlamamasından.

### 6.4 Maliyet ve kullanım

| | Elle tasarlanan testler | Schemathesis |
|---|---|---|
| Hazırlık | Senaryo tasarımı, istemci sınıfı, şemalar, fikstürler: proje boyunca | Kurulum ve tek komut: dakikalar |
| Çalışma | Saniyeler. Her push'ta CI'da çalışır | Onlarca saniye. Sonuçlar rastgeleliğe bağlıdır |
| Sonuçların yorumu | Her başarısızlık tek bir bulguya karşılık gelir (`xfail` gerekçesi) | Ayıklama gerekir: yan etki, yanlış alarm ve tekrarlanamayan durumlar elle ayrılmalıdır |
| Belirleyicilik | Deterministik | Seed'e bağlı. Aynı seed ile tekrarlanabilir |

Ayıklama maliyeti, otomatik aracın "ucuz" görünen kullanımının gizli maliyetidir. Bu deneyde ayıklama, aracın çalışma süresinden
çok daha uzun sürmüştür.

### 6.5 Hibrit yaklaşım: araç bulur, test sabitler

Schemathesis'in bulduğu ve elle doğrulanan her hata, test takımına deterministik bir regresyon testi olarak eklendi
(`tests/test_regresyon_schemathesis.py`, R1–R11). Böylece:

- Rastgele bir aracın **bir kez** bulduğu hata, artık her push'ta CI'da yeniden denetlenir
- Hata düzeltildiğinde `xfail(strict=True)` testi `XPASS` vererek bunu bildirir
- Kaçırılan bir sınır değer (boş etiket listesi, R11) takıma eklendi ve durum kodu kapsamı arttı

B19 bu yaklaşımla otomatikleştirilmedi. Test, sunucuyu API üzerinden geri alınamayacak şekilde bozar ve paylaşılan ortamdaki
diğer testleri geçersiz kılar. Bu, **paylaşılan durumun** test tasarımına koyduğu somut bir sınırdır.

## 7. Geçerlilik tehditleri

- **İç geçerlilik.** Petstore bellekte veri tutar ve Schemathesis'in kendi istekleri birbirini etkiler. Bu nedenle bazı başarısızlıklar
  tek başına tekrarlanamamıştır (bkz. `uploadImage`). Bunlar bulgu sayısına katılmamıştır. Ayıklamanın elle yapılması, sınıflandırmada
  yorum farkına açıktır. Bu yüzden her yeni bulgu, yeniden üretme adımları ve sunucu günlüğü kanıtıyla belgelenmiştir.
- **Yapı geçerliliği.** Durum kodu kapsamı, bir kodun **gözlenip gözlenmediğini** ölçer, kodun **belgelenen sebeple** dönüp dönmediğini
  ölçmez (bkz. 6.3). "Benzersiz hata" sayısı kusur sayısı değildir (bkz. 4).
- **Dış geçerlilik.** Deney tek bir sistem (Petstore) ve tek bir araç sürümüyle yapılmıştır. Petstore bir örnek uygulamadır ve gerçek
  bir üretim API'sinden daha fazla kusur içerebilir. Sonuçlar başka sistemlere genellenmeden önce farklı servislerde tekrarlanmalıdır.
  Kim vd. [2] bu nedenle 20 servis kullanmıştır.
- **Araç yapılandırması.** `--max-examples 100` ve üç seed ile sınırlı kalınmıştır. Daha uzun bir çalışma (ör. `--max-time`) daha fazla
  hata bulabilir. Kim vd. [2] araçları 10 dakika, 1 saat ve 24 saat bütçelerle değerlendirmiştir.
- **Elle tasarlanan testlerin yazarı.** Test takımı, Schemathesis çalıştırılmadan **önce** tamamlanmıştır (temel çizgi: 56 test, 15 bulgu).
  Karşılaştırma bu temel çizgiyle yapılmış, araçtan sonra eklenen regresyon testleri ayrıca belirtilmiştir.

## 8. Sonuç

Deneyin sorusu şuydu: Literatürde kara kutu araçlar arasında en başarılılardan biri olarak gösterilen [2] bir otomatik araç, elle
tasarlanan bir test takımının yerini alabilir mi? Bu deneyin cevabı **hayır, ama tamamlayabilir**:

1. Schemathesis, takımımızın hiç bulamadığı 8 bulgu buldu. Bunların arasında bir Kritik (kimlik doğrulama hiç uygulanmıyor) ve
   sunucuyu kalıcı olarak bozan iki durum bozulması var. Bu bulgular, takımımızın örtük varsayımlarından kaynaklanan kör noktalara
   denk geldi (bölüm 6.2)
2. Elle tasarlanan takım da aracın bulamadığı 8 bulgu buldu. Bunların arasında yine bir Kritik (sahte bilgilerle giriş) ve aracın
   kahinlerinin tanımı gereği göremeyeceği mantık hataları var (bölüm 6.1)
3. Aracın ham çıktısı (59–67 "benzersiz hata") doğrudan kullanılabilir değildir. Yan etkilerin, yanlış alarmların ve
   tekrarlanamayan durumların ayıklanması, aracı çalıştırmaktan çok daha fazla emek gerektirdi
4. En verimli kullanım hibrittir: Araç keşfeder, insan ayıklar ve doğrular, bulgu deterministik bir regresyon testi olarak CI'a
   eklenir. Bu projede bu döngü, bulgu sayısını 15'ten 23'e, durum kodu kapsamını 22'den 23'e çıkardı

## Kaynaklar

[1] A. Golmohammadi, M. Zhang, and A. Arcuri, "Testing RESTful APIs: A survey," *ACM Trans. Softw. Eng. Methodol.*, vol. 33, no. 1,
Art. 27, Nov. 2023, doi: 10.1145/3617175.

[2] M. Kim, Q. Xin, S. Sinha, and A. Orso, "Automated test generation for REST APIs: No time to rest yet," in *Proc. 31st ACM SIGSOFT
Int. Symp. Softw. Testing Anal. (ISSTA '22)*, 2022, pp. 289–301, doi: 10.1145/3533767.3534401.

[3] A. Martin-Lopez, S. Segura, and A. Ruiz-Cortés, "RESTest: Automated black-box testing of RESTful web APIs," in *Proc. 30th ACM
SIGSOFT Int. Symp. Softw. Testing Anal. (ISSTA '21)*, 2021, pp. 682–685, doi: 10.1145/3460319.3469082.

[4] "Schemathesis," GitHub. [Çevrimiçi]. Mevcut: https://github.com/schemathesis/schemathesis [Erişim: 20 Aralık 2026].
