# Bulgular

Test edilen sistem: **Swagger Petstore v3** (`swaggerapi/petstore3:unstable`, Jetty 9.4.9), yerel Docker konteyneri.
Temel adres: `http://localhost:8080/api/v3`

Her bulgu otomatik bir testle yeniden üretilir. Bu testler `@pytest.mark.xfail(strict=True)` ile işaretlidir:
API düzeltilirse test `XPASS(strict)` vererek kırmızıya döner ve işaretin kaldırılması gerektiğini bildirir.

## Önem dereceleri

| Derece | Tanım |
|---|---|
| **Kritik** | Kimlik doğrulamanın atlatılması veya yetkisiz erişim |
| **Yüksek** | Geçersiz verinin kalıcı olarak kaydedilmesi, veri bütünlüğünün bozulması veya hassas verinin ifşası |
| **Orta** | İstemcilerin yanıtı doğru işleyememesine yol açan sözleşme ihlali |
| **Düşük** | Tutarsızlık, yanıltıcı mesaj, belgeleme eksiği veya düşük riskli bilgi ifşası |

## Özet

| No | Bulgu | Uç nokta | Önem | ISO/IEC 25010 karakteristiği | Test |
|---|---|---|---|---|---|
| B1 | Hata yanıtlarında `Content-Type: application/json` ama gövde düz metin | `GET /pet/{petId}`, `POST /pet/{petId}` | Orta | Uyumluluk – birlikte çalışabilirlik | `test_404_govdesi_gecerli_json_olmali` |
| B2 | Hata yanıt formatları tutarsız (400 JSON, 404 düz metin) | `GET /pet/{petId}` | Düşük | Uyumluluk – birlikte çalışabilirlik | — (gözlem) |
| B3 | Hata mesajı ve `Server` başlığı iç teknoloji bilgisi sızdırıyor | Tüm API | Düşük | Güvenlik – gizlilik | — (gözlem) |
| B4 | Belirtim, başarılı yanıtı (200) tanımlamıyor | `POST /pet/{petId}`, `DELETE /pet/{petId}` | Düşük | Uyumluluk – birlikte çalışabilirlik | `test_hayvan_form_ile_guncellenir`, `test_silinen_hayvan_artik_bulunamaz` |
| B5 | Zorunlu alanlar (`name`, `photoUrls`) doğrulanmıyor | `POST /pet`, `PUT /pet` | Yüksek | İşlevsel uygunluk – işlevsel doğruluk | `test_zorunlu_alan_eksikse_hayvan_eklenmez`, `test_put_ile_zorunlu_alan_eksikse_guncellenmez` |
| B6 | `status` enum değerleri doğrulanmıyor, geçersiz değer kaydediliyor | `POST /pet`, `POST /pet/{petId}`, `POST /store/order` | Yüksek | İşlevsel doğruluk; Güvenlik – bütünlük | `test_gecersiz_status_ile_hayvan_eklenmez`, `test_form_ile_gecersiz_status_kabul_edilmez`, `test_gecersiz_status_ile_siparis_verilmez` |
| B7 | Olmayan kaydı silme isteği 404 yerine 200 döndürüyor (üç kaynakta sistematik) | `DELETE /pet/{petId}`, `DELETE /store/order/{orderId}`, `DELETE /user/{username}` | Düşük (Pet), Orta (Order, User) | İşlevsel uygunluk – işlevsel doğruluk | `test_olmayan_hayvan_silinemez`, `test_olmayan_siparis_silinemez`, `test_olmayan_kullanici_silinemez` |
| B8 | Envanter, belirtimin aksine hayvanları değil sipariş miktarlarını sayıyor | `GET /store/inventory` | Orta | İşlevsel uygunluk – işlevsel doğruluk | `test_envanter_eklenen_hayvani_sayar` |
| B9 | Sipariş miktarı doğrulanmıyor; negatif miktar envanteri negatife düşürüyor | `POST /store/order` → `GET /store/inventory` | Yüksek | İşlevsel doğruluk; Güvenlik – bütünlük | `test_gecersiz_miktarla_siparis_verilmez`, `test_negatif_miktar_envanteri_bozmamali` |
| B10 | Giriş, kimlik bilgilerini doğrulamıyor; her kullanıcı adı ve şifreyle oturum açılıyor | `GET /user/login` | **Kritik** | Güvenlik – özgünlük (authenticity) | `test_yanlis_sifreyle_giris_reddedilir`, `test_olmayan_kullaniciyla_giris_reddedilir` |
| B11 | Kullanıcı yanıtı şifreyi açık metin olarak ifşa ediyor | `GET /user/{username}` | Yüksek | Güvenlik – gizlilik | `test_kullanici_yanitinda_sifre_bulunmaz` |
| B12 | Belirtim, kimlik bilgilerini URL parametresi olarak taşıyor | `GET /user/login` | Orta | Güvenlik – gizlilik | — (belirtim incelemesi) |
| B13 | Belirtim geçersiz girdi için 405 tanımlıyor (anlamsal olarak yanlış); sunucu 400 döndürüyor | `POST /pet` | Düşük | Uyumluluk – birlikte çalışabilirlik | `test_bozuk_json_govde_400_doner`, `test_yanlis_tipte_id_ile_hayvan_eklenmez` (kapsam raporu) |
| B14 | Belirtimde isteğe bağlı olan `name` parametresi sunucuda zorunlu | `POST /pet/{petId}` | Orta | Uyumluluk – birlikte çalışabilirlik | `test_form_ile_yalnizca_status_guncellenir` |
| B15 | Form ile kısmi güncelleme, gönderilmeyen `status` alanını siliyor | `POST /pet/{petId}` | Yüksek | Güvenilirlik; Güvenlik – bütünlük | `test_form_ile_kismi_guncelleme_diger_alanlari_korur` |

---

## B1: Hata yanıtlarının gövdesi `Content-Type` ile uyumsuz

**Önem:** Orta

**Yeniden üretme**
```http
GET /api/v3/pet/999999
Accept: application/json
```
**Gerçekleşen yanıt**
```
HTTP 404
Content-Type: application/json
Content-Length: 13

Pet not found
```
**Beklenen:** Başlık JSON bildiriyorsa gövde geçerli JSON olmalıdır, ör. `{"code":404,"message":"Pet not found"}`.

**Etki:** Başlığa güvenerek yanıtı JSON olarak ayrıştıran istemciler hata verir. Swagger arayüzü de "can't parse JSON" uyarısı gösterir. İstemci, `Accept: application/json` başlığını açıkça gönderse bile sonuç değişmez.

**Başka bir örnek:** `POST /pet/{petId}?status=sold` (`name` olmadan, bkz. B14) isteği `400` döndürür. `Content-Type: application/json` başlığına rağmen gövde düz metindir: `No Name provided. Try again?`. Bu da sorunun tek bir uç noktaya özgü olmadığını gösterir.

---

## B2: Hata yanıt formatları tutarsız

**Önem:** Düşük

**Yeniden üretme**

| İstek | Kod | Gövde |
|---|---|---|
| `GET /pet/abc` | 400 | `{"code":400,"message":"Input error: ..."}` (JSON) |
| `GET /pet/999999` | 404 | `Pet not found` (düz metin) |

**Beklenen:** Aynı API'deki tüm hata yanıtları tek bir formatta olmalıdır.

**Etki:** İstemciler her hata türü için ayrı işleme kodu yazmak zorunda kalır. Sunucuda JSON hata formatının zaten var olması, 404 yanıtında kullanılmamasının bir tutarsızlık olduğunu gösterir.

---

## B3: İç teknoloji bilgisinin ifşası

**Önem:** Düşük · **OWASP API Security Top 10 (2023):** API8 – Security Misconfiguration

**Yeniden üretme**
```http
GET /api/v3/pet/abc
```
**Gerçekleşen yanıt**
```
HTTP 400
Server: Jetty(9.4.9.v20180320)

{"code":400,"message":"Input error: couldn't convert `abc` to type `class java.lang.Long`"}
```
**Beklenen:** Hata mesajı kullanıcıya yönelik olmalıdır (ör. "petId bir tamsayı olmalıdır"). `Server` başlığı sürüm bilgisi içermemelidir.

**Etki:** Saldırgan, uygulamanın Java ile yazıldığını, kimliklerin `Long` tipinde tutulduğunu ve sunucunun 2018 tarihli bir Jetty sürümü olduğunu öğrenir. Bu bilgi, bilinen güvenlik açıklarını hedeflemeyi kolaylaştırır.

---

## B4: Belirtimde başarılı yanıt tanımlı değil

**Önem:** Düşük

**Gözlem**

| Uç nokta | Belirtimde tanımlı kodlar | Sunucunun döndürdüğü |
|---|---|---|
| `POST /pet/{petId}` | yalnızca 405 | 200 |
| `DELETE /pet/{petId}` | yalnızca 400 | 200 |

**Beklenen:** Belirtim, uç noktanın başarılı yanıtını (kod ve gövde) tanımlamalıdır.

**Etki:** Belirtim, test kahini (*test oracle*) olarak eksik kalır. Bu uç noktalarda doğru davranışın ne olduğu belirtimden çıkarılamaz. Belirtimden otomatik istemci kodu üreten araçlar da 200 yanıtını tanımayabilir.

**Not:** Testlerde makul beklenti (güncelleme ve silme için 200) kullanılmış ve sunucu bu beklentiyi karşılamıştır. Bu nedenle B4 bir uygulama hatası değil, **belirtim hatasıdır**.

---

## B5: Zorunlu alanlar doğrulanmıyor

**Önem:** Yüksek

**Belirtimdeki dayanak:** `components.schemas.Pet.required: ["name", "photoUrls"]`, `POST /pet` için `405: Invalid input`

**Yeniden üretme (a): `name` eksik**
```http
POST /api/v3/pet
Content-Type: application/json

{"id": 508082162275, "category": {"id": 1, "name": "Dogs"},
 "photoUrls": ["https://example.com/pet.jpg"], "tags": [...], "status": "available"}
```
Gerçekleşen: **200**, kayıt `name` alanı olmadan oluşturulur.

**Yeniden üretme (b): `photoUrls` eksik**
Gerçekleşen: **200**, sunucu eksik alanı sessizce `"photoUrls": []` ile doldurur.

**Beklenen:** 405

**Etki:**
- (a) Sunucunun kendi döndürdüğü yanıt, kendi şemasına aykırıdır. Bu kaydı okuyan istemciler zorunlu alanı bulamaz
- (b) Sunucunun varsayılan değer ataması hatayı gizler. İstemci, verisinin eksik gittiğini öğrenemez

**Aynı hata, güncellemede:** `PUT /pet` ile var olan bir hayvan `name` alanı olmadan gönderildiğinde de yanıt **200** olur. Belirtim bu durum için `405: Validation exception` tanımlar.

---

## B6: `status` enum değerleri doğrulanmıyor

**Önem:** Yüksek

**Belirtimdeki dayanak:** `Pet.status.enum: ["available", "pending", "sold"]`, `POST /pet` için `405: Invalid input`

**Yeniden üretme**
```http
POST /api/v3/pet
Content-Type: application/json

{"id": 34951466160, "name": "test-pet-34951466160", "photoUrls": [...], "status": "flying"}
```
**Gerçekleşen:** **200**, kayıt `"status": "flying"` ile kalıcı olarak saklanır.

**Beklenen:** 405

**Etki:** Veritabanına geçersiz veri girer (veri bütünlüğü ihlali). Kayıt hiçbir `findByStatus` sorgusunda görünmez, yani sistemde "kayıp" hâle gelir.

**Aynı hata, sipariş kaynağında:** `POST /store/order` gövdesinde `"status": "shipped"` (izin verilenler: `placed`, `approved`, `delivered`) gönderildiğinde de yanıt **200** olur ve değer kaydedilir. Belirtim bu durum için `405: Invalid input` tanımlar.

**Aynı hata, form ile güncellemede:** `POST /pet/{petId}?name=...&status=flying` isteği **200** döndürür ve kayıt `"status": "flying"` olarak güncellenir.

Kök sebep ortak olduğundan üç durum tek bulgu olarak kaydedilmiştir.

---

## B7: Olmayan kaydı silme başarılı görünüyor (sistematik)

**Önem:** Düşük

**Yeniden üretme**
```http
DELETE /api/v3/pet/<var olmayan rastgele id>
```
**Gerçekleşen:** **200**, gövde `Pet deleted`

**Beklenen:** 404. Belirtim bu uç nokta için 404 tanımlamaz (bkz. B4). Ancak aynı API'deki `DELETE /store/order/{orderId}` ve `DELETE /user/{username}` uç noktaları için 404 tanımlıdır, beklenti bu iç tutarlılığa dayanır.

**Etki:** İstemci, silmek istediği kaydın hiç var olmadığını öğrenemez. Örneğin yanlış id ile yapılan bir silme işlemi başarılı görünür.

**Aynı hata, sipariş kaynağında (Orta):**
```http
DELETE /api/v3/store/order/<var olmayan rastgele id>
```
Gerçekleşen: **200**, boş gövde. Bu uç nokta için belirtimde `404: Order not found` **açıkça tanımlıdır**. Bu nedenle sipariş kısmı, makul beklentiden sapma değil, doğrudan **sözleşme ihlalidir** ve önemi Orta olarak belirlenmiştir.

**Aynı hata, kullanıcı kaynağında (Orta):** `DELETE /user/<var olmayan kullanıcı adı>` isteği de **200** ve boş gövde döndürür. Belirtimde `404: User not found` açıkça tanımlıdır.

**Değerlendirme:** Hatanın üç kaynağın üçünde de görülmesi, bunun tekil bir kusur değil, API genelinde silme işlemlerinin varlık kontrolü yapmadan uygulandığını gösteren **sistematik** bir sorun olduğunu ortaya koyar.

---

## B8: Envanter, belirtimin tarif ettiği şeyi saymıyor

**Önem:** Orta

**Belirtimdeki dayanak:** `GET /store/inventory`: *"Returns pet inventories by status"*

**Gözlem**

| Adım | Envanter yanıtı |
|---|---|
| Başlangıç | `{"approved":50, "placed":100, "delivered":50}` |
| `status: sold` olan bir hayvan eklendi | Değişmedi, `sold` anahtarı yok |
| `quantity: 5`, `status: placed` olan bir sipariş verildi | `placed`: 100 → **105** |
| Sipariş silindi | `placed`: 105 → 100 |

**Gerçekleşen:** Uç nokta, hayvanları hayvan durumuna göre (`available`, `pending`, `sold`) saymak yerine **sipariş miktarlarını sipariş durumuna göre** toplamaktadır.

**Beklenen:** Belirtimdeki tanıma uygun olarak hayvan durumlarına göre sayım.

**Nasıl bulundu:** Yanıt, envanter şemasına (`{metin: negatif olmayan tamsayı}`) tamamen uyduğu için şema doğrulama bu hatayı **yakalayamaz**. Hata, metamorfik ilişki testiyle bulunmuştur: *"`sold` durumunda bir hayvan eklenince `sold` sayısı tam 1 artmalıdır."*

---

## B9: Sipariş miktarı doğrulanmıyor ve envanter bozulabiliyor

**Önem:** Yüksek

**Belirtimdeki dayanak:** Belirtim `quantity` için bir alt sınır tanımlamaz (yalnızca `int32`). Beklenti, iş mantığına dayanır: Sıfır veya negatif adetli sipariş anlamsızdır. `POST /store/order` için `405: Invalid input` tanımlıdır.

**Yeniden üretme (a): Geçersiz miktar kabul ediliyor**
```http
POST /api/v3/store/order
Content-Type: application/json

{"id": 931461043041, "petId": 424783056753, "quantity": -1, "status": "placed", "complete": false}
```
Gerçekleşen: **200**, sipariş kaydedilir. `quantity: 0` için de sonuç aynıdır.

**Yeniden üretme (b): Zincirleme etki (B8 ile birlikte)**

| Adım | Envanter yanıtı |
|---|---|
| Başlangıç | `{"approved":50, ...}` |
| `quantity: -1000`, `status: approved` olan bir sipariş verildi | `"approved": -950` |

**Etki:** Doğrulanmayan tek bir alan, raporlama uç noktasının ürettiği rakamları bozar. Envanter **negatif** değer gösterir ve envanter şemasındaki `minimum: 0` kuralını ihlal eder. Gerçek bir sistemde stok raporları sahte siparişlerle manipüle edilebilir.

Bu bulgu, tek başına düşük önemli görünen iki davranışın (doğrulanmayan miktar ve envanterin sipariş miktarlarını toplaması) birleşerek yüksek önemli bir soruna dönüştüğünü gösteren bir **hata zincirleme** (*bug chaining*) örneğidir.

---

## B10: Giriş uç noktası kimlik bilgilerini doğrulamıyor

**Önem:** Kritik · **OWASP API Security Top 10 (2023):** API2 – Broken Authentication

**Belirtimdeki dayanak:** `GET /user/login` için `400: Invalid username/password supplied`

**Yeniden üretme (a): Var olan kullanıcı, yanlış şifre**
```http
GET /api/v3/user/login?username=test-user-<id>&password=kesinlikle-yanlis-sifre
```
Gerçekleşen: **200**, `Logged in user session: 6983876361303117824`

**Yeniden üretme (b): Var olmayan kullanıcı**
```http
GET /api/v3/user/login?username=yok-<rastgele>&password=herhangi-bir-sifre
```
Gerçekleşen: **200**, `Logged in user session: 7673812369147791360`

**Beklenen:** Her iki durumda da 400, oturum açılmaması.

**Etki:** Kimlik doğrulama fiilen devre dışıdır. Herhangi bir kullanıcı adı ve şifreyle oturum açılabilir. (b) durumunda saldırganın geçerli bir kullanıcı adı bilmesine bile gerek yoktur. Başarılı girişte gönderilen `X-Rate-Limit: 5000` başlığı da, doğrulama yapılmadığı için anlamını yitirir.

---

## B11: Kullanıcı yanıtı şifreyi açık metin olarak ifşa ediyor

**Önem:** Yüksek · **OWASP API Security Top 10 (2023):** API3 – Broken Object Property Level Authorization

**Belirtimdeki dayanak:** `components.schemas.User` şeması `password` alanını içerir ve `GET /user/{username}` bu şemayı döndürür. Yani ifşa, belirtimin kendisinde de tanımlıdır.

**Yeniden üretme**
```http
GET /api/v3/user/test-user-719965276547
```
**Gerçekleşen**
```json
{"id": 719965276547, "username": "test-user-719965276547", ..., "password": "test-sifre-719965276547", ...}
```
**Beklenen:** Yanıt `password` alanını içermemelidir. Şifre yalnızca yazma işlemlerinde kabul edilmeli (`writeOnly`), okuma işlemlerinde asla döndürülmemelidir.

**Etki:**
- Kullanıcı adını bilen herkes, kimlik doğrulaması gerekmeden o kullanıcının şifresini okuyabilir
- Şifrenin gönderildiği hâliyle geri dönmesi, sunucunun şifreleri özetlenmiş (*hash*) değil **açık metin** olarak sakladığını gösterir. Veritabanı sızıntısında tüm şifreler doğrudan ele geçer. Kullanıcılar aynı şifreyi başka sistemlerde de kullanıyorsa etki bu API'nin dışına taşar

---

## B12: Belirtim kimlik bilgilerini URL parametresi olarak taşıyor

**Önem:** Orta · Tür: **belirtim tasarım hatası** (test ile değil, belirtim incelemesiyle bulunmuştur)

**Belirtimdeki dayanak:** `GET /user/login`, `username` ve `password` değerlerini `in: query` parametresi olarak tanımlar.

**Etki:** URL'ler; sunucu erişim loglarına, ara sunucu (proxy) kayıtlarına, tarayıcı geçmişine ve `Referer` başlıklarına düşer. Şifre bu kayıtlarda açık metin olarak birikir.

**Öneri:** Giriş, kimlik bilgilerini istek gövdesinde taşıyan bir `POST` isteği olarak tanımlanmalıdır.

---

## B13: Geçersiz girdi için belirtim ile sunucu farklı kod kullanıyor

**Önem:** Düşük · Tür: **belirtim hatası + belirtim/uygulama uyumsuzluğu**

**Belirtimdeki dayanak:** `POST /pet` için yalnızca `200` ve `405: Invalid input` tanımlıdır.

**Gözlem**

| İstek | Belirtime göre | Gerçekleşen |
|---|---|---|
| Bozuk JSON gövde (`{"name": "bozuk", `) | 405 | **400** |
| Metin id (`"id": "abc"`) | 405 | **400** |

**Değerlendirme:** Bu durumda sunucunun davranışı HTTP standardına daha uygundur. RFC 9110'a göre **405 Method Not Allowed**, hedef kaynağın istek metodunu desteklemediğini bildirir; geçersiz veri için doğru kod **400 Bad Request**'tir. Hata belirtimdedir: Doğrulama hataları için 405 kullanılması anlamsal olarak yanlıştır ve belirtim ile uygulama birbirini tutmamaktadır.

**Nasıl bulundu:** Otomatik kapsam raporunun "belgelenmemiş kod" sütunu, `POST /pet` için gözlenen 400 kodunu işaretlemiştir.

**Testlere etkisi:** Olumsuz testler isteğin **reddedildiğini** doğrular ve 400 ile 405'i birlikte kabul eder (`api/beklentiler.py`). Aksi hâlde, örneğin B5 ileride HTTP standardına uygun şekilde (400 ile) düzeltildiğinde, test 405 beklediği için kırmızı kalır ve düzeltme fark edilmezdi.

---

## B14: Belirtimde isteğe bağlı olan `name` parametresi sunucuda zorunlu

**Önem:** Orta

**Belirtimdeki dayanak:** `POST /pet/{petId}` parametreleri: `name` (`required: false`), `status` (`required: false`)

**Yeniden üretme**
```http
POST /api/v3/pet/<var olan id>?status=sold
```
**Gerçekleşen:** **400**, gövde `No Name provided. Try again?` (JSON başlığıyla düz metin, bkz. B1)

**Beklenen:** 200, yalnızca `status` alanının güncellenmesi.

**Etki:** Belirtime güvenerek yalnızca durum güncellemesi yapmak isteyen istemciler başarısız olur. Hayvanın durumunu değiştirmek için adını da göndermek zorunda kalırlar.

---

## B15: Form ile kısmi güncelleme gönderilmeyen alanı siliyor

**Önem:** Yüksek

**Yeniden üretme**
```http
POST /api/v3/pet/<status değeri "available" olan bir hayvan>?name=yeni-ad
```
**Gerçekleşen:** **200**, yanıt ve kayıt: `{"id": ..., "name": "yeni-ad", "photoUrls": [], "tags": []}`. **`status` alanı kaybolmuştur.**

**Beklenen:** Gönderilmeyen alanlar değişmeden kalmalıdır (`status: "available"`). Form ile güncelleme, doğası gereği **kısmi** bir güncellemedir.

**Etki:** Sessiz veri kaybı. İstemci yalnızca adı değiştirdiğini düşünürken hayvanın satış durumu silinir. Durumu silinen hayvan hiçbir `findByStatus` sorgusunda görünmez (B6'daki "kayıp kayıt" sonucunun aynısı). İstek başarılı yanıt aldığı için hata fark edilmez.

---

## Hata zincirleri

Bazı bulgular tek başına değerlendirildiğinde olduğundan daha az önemli görünür. Birleştiklerinde ise etkileri büyür:

| Zincir | Birleşik etki |
|---|---|
| **B9 + B8** | Doğrulanmayan sipariş miktarı (B9) ile sipariş miktarlarını toplayan envanter (B8) birleşince, tek bir istekle envanter raporu negatife düşürülebilir |
| **B11 + B10** | Şifre okunabilir (B11), üstelik giriş zaten şifre kontrolü yapmaz (B10). Kullanıcı hesapları fiilen korumasızdır |

---

## Genel değerlendirme

Sunucu **sözdizimi** hatalarını yakalamaktadır: Bozuk JSON gövde (N5) ve sayısal olmayan id (N4, N11) doğru şekilde reddedilir.
Ancak **anlam** hatalarını yakalamamaktadır: Zorunlu alan (B5) ve izin verilen değer (B6) kontrolleri yapılmaz.
Kısacası, ayrıştırılabilen her JSON gövde içeriği denetlenmeden kaydedilmektedir.
Bu kalıp Pet ve Order kaynaklarında aynıdır (B5, B6, B9). Aynı "kontrol eksikliği" giriş uç noktasında da görülür: Kimlik bilgileri de denetlenmez (B10).

Farklı test teknikleri farklı hata türlerini yakalamıştır:

| Teknik | Yakaladığı bulgular |
|---|---|
| Denklik sınıfları (olumsuz senaryolar) | B5, B6, B7 |
| Sınır değer analizi | B9 |
| İçerik türü ve başlık kontrolleri | B1, B2, B3 |
| Belirtim incelemesi | B4, B12 |
| Otomatik kapsam ölçümü (belgelenmemiş kod tespiti) | B13; B4 ve B7'yi de bağımsız olarak doğruladı |
| Metamorfik ilişki | B8 |
| Güvenlik senaryoları | B10, B11 |
| Şema doğrulama (zincirleme senaryoda) | B9 (b) |

Şema doğrulama yanıtın **biçimini** denetler, **anlamını** denetleyemez. B8'deki yanıt şemaya tamamen uymasına rağmen yanlıştır ve yalnızca metamorfik test tarafından yakalanmıştır.

### Hata maskeleme: geçen ama hiçbir şey kanıtlamayan test

`test_form_ile_gecersiz_status_kabul_edilmez` testinin ilk sürümü yalnızca geçersiz `status` gönderiyordu ve **geçti**. Sunucu isteği gerçekten reddetmişti, ancak sebep `status` değil, eksik `name` parametresiydi (B14). Yani test, doğrulamak istediği kontrolü hiç denemeden "başarılı" sonuç verdi. Bir hata (B14), başka bir hatanın (B6) görülmesini engelledi. Bu durum literatürde **hata maskeleme** (*error masking*) olarak bilinir.

Durum, otomatik kapsam raporunun `POST /pet/{petId}` için işaretlediği belgelenmemiş `400` kodu sayesinde fark edildi. Test, yalnızca `status` alanı geçersiz olacak şekilde düzeltildi ve B6'nın bu uç noktada da var olduğu ortaya çıktı. Bu vakadan çıkan tasarım kuralı: **Olumsuz bir testte tek seferde yalnızca bir girdi bozulmalı, diğer tüm girdiler geçerli olmalıdır.**
