# Test Senaryoları

Test edilen sistem: **Swagger Petstore v3** (`swaggerapi/petstore3`), OpenAPI belirtimi: `/api/v3/openapi.json`.
Toplam **19 uç nokta**: Pet 8, Store 4, User 7.

## Tasarım teknikleri

| Kısaltma | Teknik | Kullanım |
|---|---|---|
| **DS** | Denklik sınıfları (*equivalence partitioning*) | Girdiler "aynı davranması beklenen" gruplara ayrılır, her gruptan bir temsilci denenir |
| **SD** | Sınır değer analizi (*boundary value analysis*) | Geçerli aralığın kenarları ve hemen dışı denenir |
| **DG** | Durum geçişi (*state transition*) | Kaydın yaşam döngüsü izlenir: oluştur → oku → güncelle → sil |
| **ŞD** | Şema doğrulama | Yanıt, belirtimden türetilen JSON şemasına karşı denetlenir |
| **GÜ** | Güvenlik | Kimlik doğrulama ve veri ifşası kontrolleri |
| **Metamorfik ilişki** | *Metamorphic relation* | Doğru sonucu bilmeden iki çağrının sonuçları arasındaki ilişki denetlenir |
| **RG** | Regresyon (otomatik araç bulgusundan) | Schemathesis'in rastgele girdilerle bulduğu, elle doğrulanan bir hata tek bir deterministik istek olarak sabitlenir |

**Beklenen** sütunu belirtimdeki yanıt kodlarından alınmıştır. Belirtimin bir durumu tanımlamadığı yerlerde
(❓) makul beklenti yazılmış ve gerekçesi bulgular belgesinde açıklanmıştır.

¹ **Reddedilmeli:** Belirtim geçersiz girdi için 405 tanımlar. HTTP standardında (RFC 9110) ise 405 "Method Not Allowed"
anlamına gelir ve geçersiz veri için doğru kod 400'dür. Olumsuz testlerin asıl sorusu isteğin reddedilip reddedilmediği olduğundan
iki kod da kabul edilir (`api/beklentiler.py` → `GECERSIZ_GIRDI_KODLARI`, bkz. bulgu B13).

² **Düzeltme kaydı:** N5'in beklenen sonucu ilk sürümde "400 (belirtime göre)" olarak yazılmıştı. Belirtim `POST /pet` için
400 tanımlamaz, yalnızca 405 tanımlar. Hata, otomatik kapsam raporunun "belgelenmemiş kod" sütunu sayesinde fark edilmiştir.

³ **Düzeltme kaydı:** N15'in ilk sürümü yalnızca geçersiz `status` gönderiyordu ve geçti. Sunucu isteği reddetmişti, ancak sebep
eksik `name` parametresiydi (B14). `status` kontrolü hiç denenmemişti (**hata maskeleme**). Test, `name` geçerli olacak şekilde
düzeltildi ve B6'nın bu uç noktada da var olduğu ortaya çıktı. Kural: Olumsuz bir testte tek seferde yalnızca bir girdi bozulur.

⁴ **Düzeltme kaydı:** Durum kodu kapsamının yorumunda `GET /pet/findByTags` 400 kodu "belirtim tanımsız, kara kutu yaklaşımıyla
hedeflenemez" olarak sınıflandırılmıştı. Schemathesis bu kodu en basit sınır değerle tetikledi: boş etiket listesi
(`?tags=`). Kod hedeflenebilirmiş, kaçırılan bir **sınır değer** testiydi. R11 eklendi.

Bilinen hatalar nedeniyle başarısız olan testler `@pytest.mark.xfail(strict=True)` ile işaretlenir ve
`reason` alanında bulgu numarası (B1, B2, …) yer alır.
İşaretler ayrıca `raises=AssertionError` içerir: Yalnızca bir doğrulama (`assert`) başarısız olursa test "beklenen başarısızlık"
sayılır. Test kodunun kendisi bozulursa (ör. yanlış yazılmış bir metot adı → `AttributeError`) test `xfailed` değil `failed`
olur. Bu kural olmadan bozuk bir test de `xfailed` görünür ve hiçbir şey denetlemediği fark edilmez. Bu durum deney sırasında
gerçekten yaşanmış, ardından bilerek bozulan bir testle doğrulanmıştır.

---

## Pet

| ID | Uç nokta | Senaryo | Teknik | Beklenen | Test fonksiyonu |
|---|---|---|---|---|---|
| P1 | `POST /pet` | Geçerli hayvan ekle | DG, ŞD | 200, gövde = gönderilen | `test_eklenen_hayvan_id_ile_getirilir` |
| P2 | `PUT /pet` | Hayvanı güncelle, tekrar oku | DG | 200, değişiklik kalıcı | `test_hayvan_put_ile_guncellenir` |
| P3 | `POST /pet/{petId}` | Form ile güncelle (`name`, `status`) | DG | ❓ 200, değişiklik kalıcı | `test_hayvan_form_ile_guncellenir` (bulgu: B4) |
| P4 | `DELETE /pet/{petId}` | Hayvanı sil, sonra oku | DG | ❓ 200 → 404 | `test_silinen_hayvan_artik_bulunamaz` (bulgu: B4) |
| P5 | Pet uç noktaları | Tam yaşam döngüsü: ekle → oku → güncelle → oku → sil → oku | DG | Her adım doğru | `test_hayvan_yasam_dongusu` |
| P6 | `GET /pet/findByStatus` | Üç durum için ayrı ayrı listele | DS, ŞD | 200, her kayıt istenen durumda | `test_duruma_gore_listelenen_tum_hayvanlar_semaya_uyar` (3 durum, parametrize) |
| P7 | `GET /pet/findByTags` | Eklenen etiketle ara | DS | 200, eklenen hayvan sonuçlarda | `test_etikete_gore_arama_eklenen_hayvani_bulur` |
| P8 | `POST /pet/{petId}/uploadImage` | Hayvana resim yükle | DS | 200 | `test_hayvana_resim_yuklenir` |
| P9 | `GET /pet/{petId}` | Var olan hayvanı oku | DS, ŞD | 200, şemaya uygun | `test_var_olan_hayvan_getirilir` |
| P10 | `POST /pet/{petId}` | Form ile yalnızca `name` güncelle; `status` korunmalı | DG | 200, gönderilmeyen alanlar değişmez | `test_form_ile_kismi_guncelleme_diger_alanlari_korur` (xfail: B15) |
| P11 | `POST /pet/{petId}` | Form ile yalnızca `status` güncelle (`name` belirtimde isteğe bağlı) | DS | 200 | `test_form_ile_yalnizca_status_guncellenir` (xfail: B14) |
| N1 | `POST /pet` | Zorunlu `name` eksik | DS | Reddedilmeli: 405 / 400 ¹ | `test_zorunlu_alan_eksikse_hayvan_eklenmez[name]` (xfail: B5) |
| N2 | `POST /pet` | Zorunlu `photoUrls` eksik | DS | Reddedilmeli: 405 / 400 ¹ | `test_zorunlu_alan_eksikse_hayvan_eklenmez[photoUrls]` (xfail: B5) |
| N3 | `POST /pet` | Geçersiz `status` (`flying`) | DS | Reddedilmeli: 405 / 400 ¹ | `test_gecersiz_status_ile_hayvan_eklenmez` (xfail: B6) |
| N4 | `POST /pet` | Yanlış tip (`"id": "abc"`) | DS | Reddedilmeli: 405 / 400 ¹ | `test_yanlis_tipte_id_ile_hayvan_eklenmez` |
| N5 | `POST /pet` | Bozuk JSON gövde | DS | Reddedilmeli: 405 / 400 ¹ ² | `test_bozuk_json_govde_400_doner` |
| N6 | `PUT /pet` | Olmayan hayvanı güncelle | DS | 404 | `test_olmayan_hayvan_guncellenemez` |
| N7 | `DELETE /pet/{petId}` | Olmayan hayvanı sil | DS | ❓ 404 | `test_olmayan_hayvan_silinemez` (xfail: B7) |
| N8 | `GET /pet/findByStatus` | Geçersiz durum değeri | DS | 400 | `test_gecersiz_status_ile_listeleme_400_doner` |
| N9 | `GET /pet/{petId}` | Olmayan hayvanı oku | DS | 404 | `test_olmayan_hayvan_404_doner` |
| N10 | `GET /pet/{petId}` | 404 yanıtının gövdesi geçerli JSON olmalı | DS | `Content-Type` ile gövde uyumlu | `test_404_govdesi_gecerli_json_olmali` (xfail: B1) |
| N11 | `GET /pet/{petId}` | Sayısal olmayan id (`abc`) | DS | 400 | `test_gecersiz_id_400_doner` |
| N12 | `PUT /pet` | Metin id (`"id": "abc"`) ile güncelle | DS | 400 | `test_put_ile_metin_id_400_doner` |
| N13 | `PUT /pet` | Zorunlu `name` eksik güncelleme | DS | Reddedilmeli: 405 / 400 ¹ | `test_put_ile_zorunlu_alan_eksikse_guncellenmez` (xfail: B5) |
| N14 | `DELETE /pet/{petId}` | Sayısal olmayan id (`abc`) ile sil | DS | 400 | `test_sayisal_olmayan_id_ile_silme_400_doner` |
| N15 | `POST /pet/{petId}` | Form ile geçersiz `status` (`flying`), `name` geçerli ³ | DS | Reddedilmeli: 405 / 400 ¹ | `test_form_ile_gecersiz_status_kabul_edilmez` (xfail: B6) |
| S1 | `GET /pet/{petId}` | `0` ve `-1` | SD | 404 | `test_sinir_degerlerde_hayvan_okuma[S1-*]` |
| S2 | `GET /pet/{petId}` | `9223372036854775807` (int64 en büyük) | SD | 404 | `test_sinir_degerlerde_hayvan_okuma[S2-*]` |
| S3 | `GET /pet/{petId}` | `9223372036854775808` (int64 + 1) | SD | 400 | `test_sinir_degerlerde_hayvan_okuma[S3-*]` |

## Store

| ID | Uç nokta | Senaryo | Teknik | Beklenen | Test fonksiyonu |
|---|---|---|---|---|---|
| O1 | `POST /store/order` | Sipariş ver | DG, ŞD | 200, `order` şemasına uygun | `test_siparis_verilir` |
| O2 | `GET /store/order/{orderId}` | Siparişi id ile oku | DG | 200, gönderilenle aynı | `test_siparis_id_ile_getirilir` |
| O3 | `DELETE /store/order/{orderId}` | Siparişi sil, sonra oku | DG | ❓ 200 → 404 | `test_silinen_siparis_artik_bulunamaz` |
| O4 | `GET /store/inventory` | Envanteri al | DS, ŞD | 200, `{durum: tamsayı}` nesnesi | `test_envanter_semaya_uyar` |
| O5 | `GET /store/inventory` | `sold` hayvan eklenince `sold` sayısı tam 1 artar | Metamorfik ilişki | Sayı +1 | `test_envanter_eklenen_hayvani_sayar` (xfail: B8) |
| ON1 | `GET /store/order/{orderId}` | Olmayan sipariş | DS | 404 | `test_olmayan_siparis_404_doner` |
| ON2 | `GET /store/order/{orderId}` | Sayısal olmayan id (`abc`) | DS | 400 | `test_sayisal_olmayan_siparis_id_400_doner` |
| ON3 | `POST /store/order` | `quantity` = `-1` ve `0` | SD | ❓ Reddedilmeli: 405 / 400 ¹ (belirtim sınır tanımlamıyor; sıfır ve negatif miktar iş mantığına aykırı) | `test_gecersiz_miktarla_siparis_verilmez[ON3-*]` (xfail: B9) |
| ON4 | `POST /store/order` | Geçersiz `status` (`shipped`) | DS | Reddedilmeli: 405 / 400 ¹ | `test_gecersiz_status_ile_siparis_verilmez` (xfail: B6) |
| ON5 | `DELETE /store/order/{orderId}` | Olmayan siparişi sil | DS | 404 | `test_olmayan_siparis_silinemez` (xfail: B7) |
| ON6 | `POST /store/order` → `GET /store/inventory` | Negatif miktarlı sipariş sonrası envanter negatife düşmemeli | SD, ŞD (zincirleme) | Envanter değerleri ≥ 0 | `test_negatif_miktar_envanteri_bozmamali` (xfail: B9) |
| ON7 | `DELETE /store/order/{orderId}` | Sayısal olmayan id (`abc`) ile sil | DS | 400 | `test_sayisal_olmayan_siparis_id_ile_silme_400_doner` |

## User

| ID | Uç nokta | Senaryo | Teknik | Beklenen | Test fonksiyonu |
|---|---|---|---|---|---|
| U1 | `POST /user` | Kullanıcı oluştur | DG, ŞD | 200, `user` şemasına uygun | `test_kullanici_olusturulur` |
| U2 | `POST /user/createWithList` | İki kullanıcıyı toplu oluştur | DG | 200, ikisi de okunabilir | `test_kullanicilar_liste_ile_toplu_olusturulur` |
| U3 | `PUT /user/{username}` | Kullanıcıyı güncelle | DG | Değişiklik kalıcı | `test_kullanici_guncellenir` |
| U4 | `DELETE /user/{username}` | Kullanıcıyı sil, sonra oku | DG | ❓ 200 → 404 | `test_silinen_kullanici_artik_bulunamaz` |
| U5 | `GET /user/login` | Doğru bilgilerle giriş | DS | 200 + `X-Rate-Limit`, `X-Expires-After` başlıkları | `test_dogru_bilgilerle_giris_yapilir` |
| U6 | `GET /user/logout` | Çıkış | DS | 200 | `test_cikis_yapilir` |
| UN1 | `GET /user/{username}` | Olmayan kullanıcı | DS | 404 | `test_olmayan_kullanici_404_doner` |
| UN2 | `GET /user/login` | Yanlış şifreyle giriş | DS, GÜ | 400 | `test_yanlis_sifreyle_giris_reddedilir` (xfail: B10) |
| UN2b | `GET /user/login` | Var olmayan kullanıcıyla giriş | DS, GÜ | 400 | `test_olmayan_kullaniciyla_giris_reddedilir` (xfail: B10) |
| UN3 | `GET /user/{username}` | Yanıtta `password` alanı bulunmamalı | GÜ | Alan yok (OWASP API3:2023) | `test_kullanici_yanitinda_sifre_bulunmaz` (xfail: B11) |
| UN4 | `DELETE /user/{username}` | Olmayan kullanıcıyı sil | DS | 404 | `test_olmayan_kullanici_silinemez` (xfail: B7) |

---

## Regresyon: Schemathesis bulguları

Karşılaştırma deneyinde (bkz. `docs/karsilastirma.md`) bulunan hatalar, elle doğrulandıktan sonra deterministik testlere
dönüştürülmüştür (`tests/test_regresyon_schemathesis.py`).

| ID | Uç nokta | Senaryo | Teknik | Beklenen | Test fonksiyonu |
|---|---|---|---|---|---|
| R1a | `POST /pet` | Kimlik bilgisi olmadan ekleme | GÜ, RG | 401 / 403 | `test_kimlik_bilgisi_olmadan_hayvan_eklenemez` (xfail: B16) |
| R1b | `GET /store/inventory` | `api_key` olmadan envanter | GÜ, RG | 401 / 403 | `test_api_anahtari_olmadan_envanter_okunamaz` (xfail: B16) |
| R2 | `POST /pet/{petId}/uploadImage` | Yanıtta sunucu dosya yolu bulunmamalı | GÜ, RG | `photoUrls` içinde `/tmp/` yok | `test_resim_yukleme_yaniti_sunucu_yolu_icermez` (xfail: B17) |
| R3 | `POST /pet` | `id` olmadan ekleme (belirtimde zorunlu değil) | DS, RG | 200, sunucu `id` atar | `test_id_olmadan_hayvan_eklenir` (xfail: B18) |
| R4 | `PUT /pet` | `id` olmadan güncelleme | DS, RG | 400 / 404 / 405 | `test_id_olmadan_guncelleme_istemci_hatasi_doner` (xfail: B18) |
| R5 | `POST /pet` (form) | `tags` için nesne yerine metin | DS, RG | Reddedilmeli ¹ | `test_metin_etiketli_hayvan_kabul_edilmez` (xfail: B20) |
| R6 | `POST /store/order` | `petId` için boş metin | DS, RG | Reddedilmeli ¹ | `test_metin_petid_ile_siparis_verilmez` (xfail: B20) |
| R7 | `POST /store/order`, `POST /user/createWithList`, `PUT /user/{username}` | Boş form, gövdesiz liste, form ile güncelleme | DS, RG | 500 olmamalı | `test_sunucu_hatasi_olusmaz` ×3 (xfail: B21) |
| R8 | `GET /user/login` | `X-Expires-After` biçimi | ŞD, RG | RFC 3339 `date-time` | `test_oturum_bitis_basligi_rfc3339_bicimindedir` (xfail: B22) |
| R9 | `GET /pet/findByStatus` | `status` parametresi olmadan | DS, RG | 200, varsayılan `available` | `test_status_parametresi_olmadan_varsayilan_kullanilir` (xfail: B23) |
| R10 | `POST /user/createWithList` | Yanıt türü | ŞD, RG | Belirtimdeki gibi tek `User` nesnesi | `test_toplu_kullanici_yaniti_belirtime_uyar` (xfail: B23) |
| R11 | `GET /pet/findByTags` | Boş etiket listesi ⁴ | SD, RG | 400 | `test_bos_etiketle_arama_400_doner` |

**B19 otomatikleştirilmemiştir.** Kullanıcı adı olmayan kayıt, sunucuyu API üzerinden geri alınamayacak şekilde bozar ve
aynı oturumdaki diğer testlerin (ör. UN1) yanlış sebeple başarısız olmasına yol açar. Paylaşılan bir test ortamında
**yıkıcı** bir test, takımın geri kalanının sonuçlarını geçersiz kılar. Böyle bir test ancak kendine ait, test sonunda
atılan bir konteynerde çalıştırılabilir.

---

## Uç nokta kapsamı (gerçekleşen)

Kapsam, her test çalıştırmasında otomatik olarak ölçülür (`api/coverage.py`, çıktı: `reports/coverage.md`).
Test sonundaki temizlik çağrıları ölçüme dahil edilmez, çünkü sonuçları doğrulanmaz.

| Ölçüt | Değer |
|---|---|
| İşlem kapsamı | **19/19 (%100)** |
| Durum kodu kapsamı | **23/32 (%72)** (Schemathesis öncesi: 22/32) |
| Gözlenen ama belgelenmemiş kod | 9 (Schemathesis öncesi: 6; artış R3, R4, R7'nin gözlediği 500'lerden) |

### Durum kodu kapsamının yorumu

Kapsanmayan 9 belgelenmiş kodun sebepleri:

| Sebep | Kodlar | Sayı |
|---|---|---|
| **API hatası engelliyor:** Testi var, ancak sunucu bu kodu hiç döndürmüyor (testler xfail) | `POST /pet` 405 (B5, B6) · `PUT /pet` 405 (B5) · `POST /pet/{petId}` 405 (B6) · `POST /store/order` 405 (B6, B9) · `DELETE /store/order/{orderId}` 404 (B7) · `DELETE /user/{username}` 404 (B7) · `GET /user/login` 400 (B10) | 7 |
| **Belirtim tanımsız:** Belirtim "geçersiz kullanıcı adı"nın ne olduğunu tanımlamıyor | `GET /user/{username}` 400 ve `DELETE /user/{username}` 400 | 2 |
| **Eksik test** | — (`GET /pet/findByTags` 400 önceden "belirtim tanımsız" sayılıyordu, R11 ile kapsandı, bkz. ⁴) | 0 |

Durum kodu kapsamı yalnızca test takımının eksiklerini değil, **test edilen sistemin hatalarını da** yansıtır.
Sunucu belirtime uygun davransaydı, mevcut testler **30/32 (%94)** kapsama ulaşırdı.

Schemathesis, `GET /user/{username}` 400 kodunu bozuk `Accept` başlığıyla (Jetty'nin hata sayfası) gözlemiştir. Bu, kodun belgelenen
anlamını ("geçersiz kullanıcı adı") sınamaz ve burada kapsanmış sayılmamıştır (bkz. `docs/karsilastirma.md`, bölüm 6.3).
