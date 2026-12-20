"""Schemathesis karşılaştırma deneyinde bulunan hatalar için regresyon testleri (R1–R11).

Otomatik araç bir hatayı rastgele girdilerle bir kez bulur. Burada her bulgu, elle doğrulanmış
tek bir deterministik istek olarak sabitlenir. Böylece her push'ta yeniden denetlenir.
Ayrıntılar: docs/bulgular.md (B16–B23) ve docs/karsilastirma.md.

B19 bilerek otomatikleştirilmemiştir: Kullanıcı adı olmayan bir kayıt sunucuyu, API üzerinden
geri alınamayacak şekilde bozar ve aynı oturumdaki diğer testleri yanlış yere kırmızıya
döndürür. Böyle yıkıcı bir test ancak kendine ait bir konteynerde çalıştırılabilir.
"""

import pytest
from rfc3339_validator import validate_rfc3339

from api.beklentiler import GECERSIZ_GIRDI_KODLARI
from api.test_data import new_order, new_pet, new_user, unique_id

YETKISIZ_KODLARI = (401, 403)


@pytest.fixture
def temizlik(client):
    """Yanlışlıkla kabul edilen kayıtları test sonunda siler: temizlik("pet", id) gibi."""
    silinecekler = []
    yield lambda tur, anahtar: silinecekler.append((tur, anahtar))
    silme = {"pet": client.delete_pet, "order": client.delete_order, "user": client.delete_user}
    with client.olcum_disi():
        for tur, anahtar in silinecekler:
            silme[tur](anahtar)


# ---------- B16: kimlik doğrulama uygulanmıyor ----------


# R1a
@pytest.mark.xfail(reason="B16: belirtimde tanımlı kimlik doğrulama uygulanmıyor", strict=True, raises=AssertionError)
def test_kimlik_bilgisi_olmadan_hayvan_eklenemez(client, temizlik):
    pet = new_pet()

    response = client.add_pet(pet)  # istemci hiçbir kimlik bilgisi göndermez
    temizlik("pet", pet["id"])

    assert response.status_code in YETKISIZ_KODLARI, (
        f"Kimlik bilgisi olmadan {response.status_code} döndü (belirtim: petstore_auth)"
    )


# R1b
@pytest.mark.xfail(reason="B16: belirtimde tanımlı kimlik doğrulama uygulanmıyor", strict=True, raises=AssertionError)
def test_api_anahtari_olmadan_envanter_okunamaz(client):
    response = client.get_inventory()

    assert response.status_code in YETKISIZ_KODLARI, (
        f"api_key olmadan {response.status_code} döndü (belirtim: api_key)"
    )


# ---------- B17: geçici dosya yolu ifşası ----------


# R2
@pytest.mark.xfail(reason="B17: yüklenen dosyanın sunucudaki geçici yolu ifşa ediliyor", strict=True, raises=AssertionError)
def test_resim_yukleme_yaniti_sunucu_yolu_icermez(client, created_pet):
    response = client.upload_image(created_pet["id"], b"\x89PNG\r\n\x1a\n" + b"\x00" * 16)
    assert response.status_code == 200

    sizan = [u for u in response.json().get("photoUrls", []) if u.startswith("/tmp/")]
    assert not sizan, f"Yanıt sunucunun dosya yolunu içeriyor: {sizan}"


# ---------- B18: id olmadan ekleme ve güncelleme ----------


# R3
@pytest.mark.xfail(reason="B18: id alanı olmadan hayvan eklemek 500 döndürüyor", strict=True, raises=AssertionError)
def test_id_olmadan_hayvan_eklenir(client, temizlik):
    pet = new_pet()
    del pet["id"]  # belirtimde id zorunlu değildir

    response = client.add_pet(pet)

    assert response.status_code == 200, f"{response.status_code}: {response.text[:200]}"
    atanan_id = response.json().get("id")
    temizlik("pet", atanan_id)
    assert atanan_id is not None, "Sunucu kayda bir id atamadı"


# R4
@pytest.mark.xfail(reason="B18: id alanı olmadan güncelleme 500 döndürüyor", strict=True, raises=AssertionError)
def test_id_olmadan_guncelleme_istemci_hatasi_doner(client):
    pet = new_pet()
    del pet["id"]

    response = client.update_pet(pet)

    assert response.status_code in (400, 404, 405), (
        f"Beklenen bir istemci hatası (4xx), gelen {response.status_code}: {response.text[:200]}"
    )


# ---------- B20: tür doğrulaması yapılmıyor ----------


# R5
@pytest.mark.xfail(reason="B20: metin etiket kabul ediliyor ve findByTags'i çökertiyor", strict=True, raises=AssertionError)
def test_metin_etiketli_hayvan_kabul_edilmez(client, temizlik):
    pet_id = unique_id()
    alanlar = {"id": pet_id, "name": f"test-pet-{pet_id}", "photoUrls": "u", "tags": "abc"}

    response = client.add_pet_form(alanlar)
    # Kabul edilirse kayıt test biter bitmez silinir: var olduğu sürece findByTags herkes için 500 verir
    temizlik("pet", pet_id)

    assert response.status_code in GECERSIZ_GIRDI_KODLARI, (
        f"Tag nesnesi yerine metin kabul edildi ({response.status_code}): {response.text[:200]}"
    )


# R6
@pytest.mark.xfail(reason="B20: tamsayı alana metin verilen sipariş kabul ediliyor", strict=True, raises=AssertionError)
def test_metin_petid_ile_siparis_verilmez(client, temizlik):
    order = new_order(petId="")

    response = client.place_order(order)
    temizlik("order", order["id"])

    assert response.status_code in GECERSIZ_GIRDI_KODLARI, (
        f"petId için boş metin kabul edildi ({response.status_code}): {response.text[:200]}"
    )


# ---------- B21: işlenmeyen istisnalar ----------


def _bos_siparis_formu(client, user_factory):
    return client.place_order_form({})


def _govdesiz_kullanici_listesi(client, user_factory):
    return client.create_users_with_list_raw(None)


def _form_ile_kullanici_guncelleme(client, user_factory):
    user = user_factory()
    alanlar = {"id": user["id"], "username": user["username"], "firstName": "Form"}
    return client.update_user_form(user["username"], alanlar)


# R7
@pytest.mark.xfail(reason="B21: eksik veya boş girdide işlenmeyen istisna (500)", strict=True, raises=AssertionError)
@pytest.mark.parametrize(
    "istek",
    [
        pytest.param(_bos_siparis_formu, id="bos-siparis-formu"),
        pytest.param(_govdesiz_kullanici_listesi, id="govdesiz-kullanici-listesi"),
        pytest.param(_form_ile_kullanici_guncelleme, id="form-ile-kullanici-guncelleme"),
    ],
)
def test_sunucu_hatasi_olusmaz(client, user_factory, istek):
    response = istek(client, user_factory)

    assert response.status_code < 500, f"Sunucu hatası: {response.status_code} {response.text[:200]}"


# ---------- B22: başlık biçimi ----------


# R8
@pytest.mark.xfail(reason="B22: X-Expires-After başlığı date-time biçiminde değil", strict=True, raises=AssertionError)
def test_oturum_bitis_basligi_rfc3339_bicimindedir(client, user_factory):
    user = user_factory()

    response = client.login(user["username"], user["password"])
    assert response.status_code == 200

    deger = response.headers.get("X-Expires-After", "")
    assert validate_rfc3339(deger), f"X-Expires-After RFC 3339 değil: {deger!r}"


# ---------- B23: belirtim/uygulama uyumsuzlukları ----------


# R9
@pytest.mark.xfail(reason="B23 (a): isteğe bağlı status parametresi sunucuda zorunlu", strict=True, raises=AssertionError)
def test_status_parametresi_olmadan_varsayilan_kullanilir(client):
    response = client.find_pets_by_status()

    assert response.status_code == 200, f"{response.status_code}: {response.text[:200]}"
    assert all(p.get("status") == "available" for p in response.json())


# R11 (hata değil, elle tasarımda kaçırılan sınır değer: boş etiket listesi)
def test_bos_etiketle_arama_400_doner(client):
    response = client.find_pets_by_tags("")

    assert response.status_code == 400, f"{response.status_code}: {response.text[:200]}"


# R10
@pytest.mark.xfail(reason="B23 (b): createWithList yanıtı belirtimdeki türde değil", strict=True, raises=AssertionError)
def test_toplu_kullanici_yaniti_belirtime_uyar(client, temizlik):
    user = new_user()

    response = client.create_users_with_list([user])
    temizlik("user", user["username"])

    assert response.status_code == 200
    govde = response.json()
    assert isinstance(govde, dict), (
        f"Belirtim tek bir User nesnesi tanımlıyor, gelen: {type(govde).__name__}"
    )
