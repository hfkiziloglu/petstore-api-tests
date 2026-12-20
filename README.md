# Petstore REST API Test Otomasyonu

[![API Testleri](https://github.com/hfkiziloglu/petstore-api-tests/actions/workflows/tests.yml/badge.svg)](https://github.com/hfkiziloglu/petstore-api-tests/actions/workflows/tests.yml)

**pytest** ve **GitHub Actions** ile geliştirilmiş, yeniden kullanılabilir bir REST API test çerçevesi.
Test edilen sistem, OpenAPI belirtimi açık olarak yayımlanan [Swagger Petstore v3](https://github.com/swagger-api/swagger-petstore) servisidir.

Çerçeve; olumlu ve olumsuz senaryoları, CRUD akışlarını, sınır değerleri ve güvenlik kontrollerini kapsar.
Yanıtları belirtimden türetilen JSON şemalarına karşı doğrular ve her çalıştırmada **belirtim tabanlı API kapsamını** otomatik olarak ölçer.
Testler her push işleminde GitHub Actions üzerinde, temiz bir Petstore konteynerine karşı çalışır.
Ayrıca, literatürdeki otomatik test aracı **Schemathesis** ile aynı sistem ve aynı ölçütlerle bir karşılaştırma deneyi yapılmıştır.

> Yazılım Kalite Güvencesi ve Testi dersi dönem projesi.

## Sonuçlar

| Ölçüt | Değer |
|---|---|
| Test sayısı | **70** (38 geçen, 32 bilinen API hatası, `xfail`) |
| Test senaryosu | 64, tamamı bir testle eşleşmiş ([senaryolar](docs/test-senaryolari.md)) |
| İşlem (uç nokta) kapsamı | **19/19 (%100)** |
| Durum kodu kapsamı | **23/32 (%72)**; sunucu belirtime uysaydı ulaşılabilir üst sınır %94 |
| Bulgu | **23**: 2 Kritik · 8 Yüksek · 7 Orta · 6 Düşük ([bulgular](docs/bulgular.md)) |

Öne çıkan bulgular:

- **B10 (Kritik):** Giriş uç noktası kimlik bilgilerini doğrulamıyor; var olmayan bir kullanıcı adıyla bile oturum açılabiliyor (OWASP API2:2023)
- **B11 (Yüksek):** Kullanıcı bilgisi istendiğinde şifre açık metin olarak döndürülüyor (OWASP API3:2023)
- **B9 (Yüksek):** Negatif miktarlı tek bir sipariş, envanter raporunu negatife düşürüyor (hata zinciri: B9 + B8)
- **B15 (Yüksek):** Form ile kısmi güncelleme, gönderilmeyen `status` alanını sessizce siliyor
- **B16 (Kritik):** Belirtimde tanımlı kimlik doğrulama (OAuth2, `api_key`) hiç uygulanmıyor
- **B19 (Yüksek):** Kullanıcı adı olmayan tek bir kayıt, kullanıcı aramalarını sunucu yeniden başlatılana kadar 500'e düşürüyor

Bilinen API hataları testlerde `@pytest.mark.xfail(strict=True)` ile işaretlidir. Böylece CI yeşil kalırken hiçbir bulgu
gözden kaybolmaz. Bir hata düzeltilirse ilgili test `XPASS(strict)` vererek kırmızıya döner ve işaretin kaldırılması gerektiğini bildirir.

## Otomatik araçla karşılaştırma

Aynı Petstore sürümü, [Schemathesis](https://github.com/schemathesis/schemathesis) 4.36.4 ile üç bağımsız seed kullanılarak test
edilmiş, sonuçlar bu projenin kapsam modülüyle ölçülmüş ve her bildirim elle ayıklanmıştır ([ayrıntılar](docs/karsilastirma.md)).

| | Elle tasarlanan testler | Schemathesis |
|---|---|---|
| İstek sayısı | 94 | 872–1451 |
| Durum kodu kapsamı | 22/32 | 21–23/32 |
| Doğrulanmış bulgu | 15 | 15 (11 tam, 4 kısmen) |
| Yalnızca bu yöntemin bulduğu | 8, Kritik B10 dahil | 8, Kritik B16 dahil |

İki yöntem farklı hata sınıflarını buldu. Araç belirtimin **biçiminden** türetilebilen hataları (500'ler, tür ve başlık uyumsuzlukları,
kimlik doğrulama) buldu. Elle tasarlanan testler ise **anlamdan** ve iş mantığından çıkan hataları (envanter hesabı, sahte giriş,
kısmi güncellemede veri kaybı) buldu. Aracın bulduğu hatalar regresyon testlerine dönüştürülerek
([`test_regresyon_schemathesis.py`](tests/test_regresyon_schemathesis.py)) CI'a eklenmiştir.

## Mimari

```mermaid
flowchart TB
    subgraph T["Test katmanı: tests/ (NE test ediliyor?)"]
        tests["test_pet_*.py · test_store.py · test_user.py<br/>test_regresyon_schemathesis.py"]
        conftest["conftest.py<br/>fixture'lar: client, pet/order/user_factory<br/>kapsam raporu ve HTML raporu hook'ları"]
    end
    subgraph A["İstemci katmanı: api/ (NASIL istek atılır?)"]
        client["client.py · PetstoreClient<br/>tek kapı: _request() + çağrı kaydı"]
        schemas["schema_validator.py + schemas/*.json"]
        data["test_data.py · new_pet / new_order / new_user"]
        coverage["coverage.py · işlem ve durum kodu kapsamı"]
    end
    sut[("Swagger Petstore v3<br/>Docker konteyneri")]

    tests --> conftest
    tests --> schemas
    conftest --> client
    conftest --> data
    conftest --> coverage
    client -- HTTP --> sut
    coverage -. "/openapi.json" .-> sut
```

Her katman yalnızca bir alttakini bilir: Petstore'un adresi değişirse yalnızca bir ortam değişkeni,
API'nin bir yolu değişirse yalnızca `client.py` değişir.

## Klasör yapısı

```
petstore-api-tests/
├── api/
│   ├── client.py            # Ortak HTTP istemcisi (tüm istekler buradan geçer)
│   ├── schema_validator.py  # JSON Schema doğrulama (tarih biçimi denetimi dahil)
│   ├── schemas/             # Belirtimden türetilen şemalar: pet, order, user, inventory
│   ├── test_data.py         # Benzersiz test verisi üreten fabrikalar
│   ├── coverage.py          # Belirtim tabanlı kapsam ölçümü ve raporu
│   └── beklentiler.py       # Ortak test kahini kararları
├── tests/
│   ├── conftest.py          # Fixture'lar, kapsam ve HTML raporu hook'ları
│   ├── test_pet_get.py      # Okuma, listeleme, şema
│   ├── test_pet_crud.py     # Pet olumlu senaryolar ve yaşam döngüsü
│   ├── test_pet_negative.py # Pet olumsuz senaryolar ve sınır değerler
│   ├── test_store.py        # Sipariş ve envanter
│   ├── test_user.py         # Kullanıcı ve güvenlik senaryoları
│   └── test_regresyon_schemathesis.py  # Schemathesis bulgularından regresyon testleri
├── karsilastirma/
│   └── schemathesis_kapsam.py  # Schemathesis HAR kaydından kapsam hesabı
├── docs/
│   ├── test-senaryolari.md  # Senaryo tablosu, tasarım teknikleri, kapsam yorumu
│   ├── bulgular.md          # Bulgu kataloğu (B1–B23)
│   └── karsilastirma.md     # Schemathesis karşılaştırma deneyi
├── .github/workflows/
│   └── tests.yml            # GitHub Actions iş akışı
├── pytest.ini
├── requirements.txt
└── requirements-karsilastirma.txt  # Yalnızca karşılaştırma deneyi için (Schemathesis)
```

## Yerelde çalıştırma

Gereksinimler: Python 3.13, Docker.

```bash
# 1. Test edilen sistemi başlat
docker run -d --name petstore -p 8080:8080 swaggerapi/petstore3:unstable

# 2. Sanal ortam ve bağımlılıklar
python -m venv .venv
source .venv/bin/activate        # Windows (cmd): .venv\Scripts\activate.bat
pip install -r requirements.txt

# 3. Testleri çalıştır
pytest
```

Çıktılar `reports/` klasörüne yazılır:

| Dosya | İçerik |
|---|---|
| `reports/report.html` | HTML test raporu (ortam bilgisi, kapsam özeti, test ayrıntıları) |
| `reports/coverage.md` | Uç nokta bazında kapsam tablosu ve belgelenmemiş yanıt kodları |
| `reports/coverage.json` | Aynı kapsam verisi, makine tarafından okunabilir biçimde |

Farklı bir Petstore adresine karşı çalıştırmak için:

```bash
PETSTORE_BASE_URL=http://baska-bir-adres:8080/api/v3 pytest
```

Yalnızca bir grubu çalıştırmak için: `pytest tests/test_store.py`

Karşılaştırma deneyini tekrarlamak için (her çalıştırmadan önce Petstore konteynerini yeniden başlatın):

```bash
pip install -r requirements-karsilastirma.txt
st run http://localhost:8080/api/v3/openapi.json --checks all --phases examples,coverage,fuzzing,stateful \
   --max-examples 100 --seed 403 --workers 1 --generation-database none \
   --report har,junit --report-dir reports/schemathesis/seed-403
python -m karsilastirma.schemathesis_kapsam reports/schemathesis/seed-403
```

## Sürekli entegrasyon

[`.github/workflows/tests.yml`](.github/workflows/tests.yml) her push, pull request ve elle tetiklemede:

1. Petstore'u servis konteyneri olarak başlatır. İmaj, bulguların tespit edildiği sürüme **digest** ile sabitlenmiştir
2. Python 3.13 ve bağımlılıkları kurar, Petstore hazır olana kadar bekler
3. `pytest` çalıştırır
4. Kapsam raporunu çalışmanın özet sayfasına yazar
5. `reports/` klasörünü **test-raporlari** adıyla indirilebilir dosya (artifact) olarak yükler

İş akışı yalnızca okuma yetkisiyle (`contents: read`) çalışır.

## Kullanılan teknolojiler

| Araç | Sürüm | Kullanım |
|---|---|---|
| pytest | 9.2.0 | Test çerçevesi, fixture'lar, parametrize, xfail |
| requests | 2.34.2 | HTTP istemcisi |
| jsonschema | 4.26.0 | Yanıt şeması doğrulama (Draft 2020-12) |
| rfc3339-validator | 0.1.4 | `date-time` biçim denetimi |
| pytest-html | 4.2.0 | HTML test raporu |
| Schemathesis | 4.36.4 | Karşılaştırma deneyi: özellik tabanlı otomatik test üretimi |
| GitHub Actions | — | Sürekli entegrasyon |
| Docker | — | Test edilen sistemin yalıtılmış çalıştırılması |
