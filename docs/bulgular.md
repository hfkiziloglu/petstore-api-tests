# Bulgular

Test edilen sistem: **Swagger Petstore v3** (`swaggerapi/petstore3:unstable`, Jetty 9.4.9), yerel Docker konteyneri.
Temel adres: `http://localhost:8080/api/v3`

Her bulgu otomatik bir testle yeniden üretilir. Bu testler `@pytest.mark.xfail(strict=True)` ile işaretlidir:
API düzeltilirse test `XPASS(strict)` vererek kırmızıya döner ve işaretin kaldırılması gerektiğini bildirir.

## Önem dereceleri

| Derece | Tanım |
|---|---|
| **Yüksek** | Geçersiz verinin kalıcı olarak kaydedilmesi veya veri bütünlüğünün bozulması |
| **Orta** | İstemcilerin yanıtı doğru işleyememesine yol açan sözleşme ihlali |
| **Düşük** | Tutarsızlık, yanıltıcı mesaj, belgeleme eksiği veya düşük riskli bilgi ifşası |

## Özet

| No | Bulgu | Uç nokta | Önem | ISO/IEC 25010 karakteristiği | Test |
|---|---|---|---|---|---|
| B1 | 404 yanıtında `Content-Type: application/json` ama gövde düz metin | `GET /pet/{petId}` | Orta | Uyumluluk – birlikte çalışabilirlik | `test_404_govdesi_gecerli_json_olmali` |
| B2 | Hata yanıt formatları tutarsız (400 JSON, 404 düz metin) | `GET /pet/{petId}` | Düşük | Uyumluluk – birlikte çalışabilirlik | — (gözlem) |
| B3 | Hata mesajı ve `Server` başlığı iç teknoloji bilgisi sızdırıyor | Tüm API | Düşük | Güvenlik – gizlilik | — (gözlem) |
| B4 | Belirtim, başarılı yanıtı (200) tanımlamıyor | `POST /pet/{petId}`, `DELETE /pet/{petId}` | Düşük | Uyumluluk – birlikte çalışabilirlik | `test_hayvan_form_ile_guncellenir`, `test_silinen_hayvan_artik_bulunamaz` |
| B5 | Zorunlu alanlar (`name`, `photoUrls`) doğrulanmıyor | `POST /pet` | Yüksek | İşlevsel uygunluk – işlevsel doğruluk | `test_zorunlu_alan_eksikse_hayvan_eklenmez` |
| B6 | `status` enum değeri doğrulanmıyor, geçersiz değer kaydediliyor | `POST /pet` | Yüksek | İşlevsel doğruluk; Güvenlik – bütünlük | `test_gecersiz_status_ile_hayvan_eklenmez` |
| B7 | Olmayan hayvanı silme isteği 200 "Pet deleted" döndürüyor | `DELETE /pet/{petId}` | Düşük | İşlevsel uygunluk – işlevsel doğruluk | `test_olmayan_hayvan_silinemez` |

---

## B1: 404 yanıtının gövdesi `Content-Type` ile uyumsuz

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

---

## B6: `status` enum değeri doğrulanmıyor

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

---

## B7: Olmayan hayvanı silme başarılı görünüyor

**Önem:** Düşük

**Yeniden üretme**
```http
DELETE /api/v3/pet/<var olmayan rastgele id>
```
**Gerçekleşen:** **200**, gövde `Pet deleted`

**Beklenen:** 404. Belirtim bu uç nokta için 404 tanımlamaz (bkz. B4). Ancak aynı API'deki `DELETE /store/order/{orderId}` ve `DELETE /user/{username}` uç noktaları için 404 tanımlıdır, beklenti bu iç tutarlılığa dayanır.

**Etki:** İstemci, silmek istediği kaydın hiç var olmadığını öğrenemez. Örneğin yanlış id ile yapılan bir silme işlemi başarılı görünür.

---

## Genel değerlendirme

Sunucu **sözdizimi** hatalarını yakalamaktadır: Bozuk JSON gövde (N5) ve sayısal olmayan id (N4, N11) doğru şekilde reddedilir.
Ancak **anlam** hatalarını yakalamamaktadır: Zorunlu alan (B5) ve izin verilen değer (B6) kontrolleri yapılmaz.
Kısacası, ayrıştırılabilen her JSON gövde içeriği denetlenmeden kaydedilmektedir.
