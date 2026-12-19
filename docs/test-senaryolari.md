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

**Beklenen** sütunu belirtimdeki yanıt kodlarından alınmıştır. Belirtimin bir durumu tanımlamadığı yerlerde
(❓) makul beklenti yazılmış ve gerekçesi bulgular belgesinde açıklanmıştır.

Bilinen hatalar nedeniyle başarısız olan testler `@pytest.mark.xfail(strict=True)` ile işaretlenir ve
`reason` alanında bulgu numarası (B1, B2, …) yer alır.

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
| N1 | `POST /pet` | Zorunlu `name` eksik | DS | 405 | `test_zorunlu_alan_eksikse_hayvan_eklenmez[name]` (xfail: B5) |
| N2 | `POST /pet` | Zorunlu `photoUrls` eksik | DS | 405 | `test_zorunlu_alan_eksikse_hayvan_eklenmez[photoUrls]` (xfail: B5) |
| N3 | `POST /pet` | Geçersiz `status` (`flying`) | DS | 405 | `test_gecersiz_status_ile_hayvan_eklenmez` (xfail: B6) |
| N4 | `POST /pet` | Yanlış tip (`"id": "abc"`) | DS | 400 / 405 | `test_yanlis_tipte_id_ile_hayvan_eklenmez` |
| N5 | `POST /pet` | Bozuk JSON gövde | DS | 400 | `test_bozuk_json_govde_400_doner` |
| N6 | `PUT /pet` | Olmayan hayvanı güncelle | DS | 404 | `test_olmayan_hayvan_guncellenemez` |
| N7 | `DELETE /pet/{petId}` | Olmayan hayvanı sil | DS | ❓ 404 | `test_olmayan_hayvan_silinemez` (xfail: B7) |
| N8 | `GET /pet/findByStatus` | Geçersiz durum değeri | DS | 400 | `test_gecersiz_status_ile_listeleme_400_doner` |
| N9 | `GET /pet/{petId}` | Olmayan hayvanı oku | DS | 404 | `test_olmayan_hayvan_404_doner` |
| N10 | `GET /pet/{petId}` | 404 yanıtının gövdesi geçerli JSON olmalı | DS | `Content-Type` ile gövde uyumlu | `test_404_govdesi_gecerli_json_olmali` (xfail: B1) |
| N11 | `GET /pet/{petId}` | Sayısal olmayan id (`abc`) | DS | 400 | `test_gecersiz_id_400_doner` |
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
| ON3 | `POST /store/order` | `quantity` = `-1` ve `0` | SD | ❓ 405 (belirtim sınır tanımlamıyor; sıfır ve negatif miktar iş mantığına aykırı) | `test_gecersiz_miktarla_siparis_verilmez[ON3-*]` (xfail: B9) |
| ON4 | `POST /store/order` | Geçersiz `status` (`shipped`) | DS | 405 | `test_gecersiz_status_ile_siparis_verilmez` (xfail: B6) |
| ON5 | `DELETE /store/order/{orderId}` | Olmayan siparişi sil | DS | 404 | `test_olmayan_siparis_silinemez` (xfail: B7) |
| ON6 | `POST /store/order` → `GET /store/inventory` | Negatif miktarlı sipariş sonrası envanter negatife düşmemeli | SD, ŞD (zincirleme) | Envanter değerleri ≥ 0 | `test_negatif_miktar_envanteri_bozmamali` (xfail: B9) |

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

## Uç nokta kapsamı (gerçekleşen)

| Grup | Uç nokta | Senaryo ile kapsanan |
|---|---|---|
| Pet | 8 | 8 |
| Store | 4 | 4 |
| User | 7 | 7 |
| **Toplam** | **19** | **19 (%100)** |

Her uç nokta en az bir otomatik testle çalıştırılmaktadır. Kapsamın test çalıştırması sırasında otomatik ölçümü Aşama B'de eklenecektir.
