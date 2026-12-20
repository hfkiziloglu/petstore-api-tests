"""Pet uç noktaları için olumsuz senaryolar (N1–N8) ve sınır değerler (S1–S3).

Beklenen kodlar OpenAPI belirtiminden alınmıştır.
"""

import pytest

from api.beklentiler import GECERSIZ_GIRDI_KODLARI
from api.test_data import new_pet, unique_id


@pytest.fixture
def temizlenecek_idler(client):
    """Olumsuz bir istek yanlışlıkla kabul edilirse oluşan kaydı test sonunda siler."""
    idler = []
    yield idler
    with client.olcum_disi():
        for pet_id in idler:
            client.delete_pet(pet_id)


B5 = pytest.mark.xfail(reason="B5: zorunlu alanlar doğrulanmıyor", strict=True, raises=AssertionError)


# N1, N2
@pytest.mark.parametrize(
    "eksik_alan",
    [
        pytest.param("name", marks=B5),
        pytest.param("photoUrls", marks=B5),
    ],
)
def test_zorunlu_alan_eksikse_hayvan_eklenmez(client, temizlenecek_idler, eksik_alan):
    pet = new_pet()
    del pet[eksik_alan]

    response = client.add_pet(pet)
    temizlenecek_idler.append(pet["id"])

    assert response.status_code in GECERSIZ_GIRDI_KODLARI, (
        f"'{eksik_alan}' eksik olduğu hâlde {response.status_code} döndü: {response.text[:200]}"
    )


# N3
@pytest.mark.xfail(reason="B6: status enum değeri doğrulanmıyor", strict=True, raises=AssertionError)
def test_gecersiz_status_ile_hayvan_eklenmez(client, temizlenecek_idler):
    pet = new_pet(status="flying")

    response = client.add_pet(pet)
    temizlenecek_idler.append(pet["id"])

    assert response.status_code in GECERSIZ_GIRDI_KODLARI, (
        f"Geçersiz status kabul edildi ({response.status_code}): {response.text[:200]}"
    )


# N4
def test_yanlis_tipte_id_ile_hayvan_eklenmez(client):
    pet = new_pet(id="abc")

    response = client.add_pet(pet)

    assert response.status_code in GECERSIZ_GIRDI_KODLARI, (
        f"Metin id kabul edildi ({response.status_code}): {response.text[:200]}"
    )


# N5
def test_bozuk_json_govde_400_doner(client):
    response = client.add_pet_raw('{"name": "bozuk", ')

    assert response.status_code in GECERSIZ_GIRDI_KODLARI, (
        f"Bozuk JSON için {response.status_code} döndü: {response.text[:200]}"
    )


# N6
def test_olmayan_hayvan_guncellenemez(client, temizlenecek_idler):
    pet = new_pet()  # sunucuya hiç eklenmedi

    response = client.update_pet(pet)
    temizlenecek_idler.append(pet["id"])

    assert response.status_code == 404, (
        f"Olmayan hayvanın güncellemesi {response.status_code} döndü: {response.text[:200]}"
    )


# N7
@pytest.mark.xfail(reason="B7: olmayan hayvanı silme 200 'Pet deleted' döndürüyor", strict=True, raises=AssertionError)
def test_olmayan_hayvan_silinemez(client):
    response = client.delete_pet(unique_id())

    assert response.status_code == 404, (
        f"Olmayan hayvanın silinmesi {response.status_code} döndü: {response.text[:200]}"
    )


# N8
def test_gecersiz_status_ile_listeleme_400_doner(client):
    response = client.find_pets_by_status("flying")

    assert response.status_code == 400, (
        f"Geçersiz status için {response.status_code} döndü: {response.text[:200]}"
    )


# S1–S3
@pytest.mark.parametrize(
    "pet_id, beklenen",
    [
        pytest.param(0, 404, id="S1-sifir"),
        pytest.param(-1, 404, id="S1-eksi-bir"),
        pytest.param(9223372036854775807, 404, id="S2-int64-en-buyuk"),
        pytest.param(9223372036854775808, 400, id="S3-int64-tasma"),
    ],
)
def test_sinir_degerlerde_hayvan_okuma(client, pet_id, beklenen):
    response = client.get_pet(pet_id)

    assert response.status_code == beklenen, (
        f"petId={pet_id}: {beklenen} bekleniyordu, {response.status_code} döndü: {response.text[:200]}"
    )


# ---------- Kapsam raporunun gösterdiği eksik durum kodları ----------


# N12: belirtim PUT /pet için "400: Invalid ID supplied" tanımlar
def test_put_ile_metin_id_400_doner(client):
    response = client.update_pet(new_pet(id="abc"))

    assert response.status_code == 400, (
        f"Metin id ile güncelleme {response.status_code} döndü: {response.text[:200]}"
    )


# N13: belirtim PUT /pet için "405: Validation exception" tanımlar
@pytest.mark.xfail(reason="B5: PUT işleminde de zorunlu alanlar doğrulanmıyor", strict=True, raises=AssertionError)
def test_put_ile_zorunlu_alan_eksikse_guncellenmez(client, created_pet):
    eksik = {k: v for k, v in created_pet.items() if k != "name"}

    response = client.update_pet(eksik)

    assert response.status_code in GECERSIZ_GIRDI_KODLARI, (
        f"'name' eksik güncelleme kabul edildi ({response.status_code}): {response.text[:200]}"
    )


# N14: belirtim DELETE /pet/{petId} için "400: Invalid pet value" tanımlar
def test_sayisal_olmayan_id_ile_silme_400_doner(client):
    response = client.delete_pet("abc")

    assert response.status_code == 400, (
        f"Metin id ile silme {response.status_code} döndü: {response.text[:200]}"
    )


# N15: belirtim POST /pet/{petId} için "405: Invalid input" tanımlar
@pytest.mark.xfail(reason="B6: form ile güncellemede de status enum değeri doğrulanmıyor", strict=True, raises=AssertionError)
def test_form_ile_gecersiz_status_kabul_edilmez(client, created_pet):
    # Tek seferde tek şey bozulur: name geçerli, yalnızca status geçersiz.
    # (İlk sürümde name gönderilmiyordu; sunucu isteği name eksik olduğu için reddediyor,
    # status kontrolü hiç denenmemiş oluyordu. Bkz. senaryo belgesi, düzeltme kaydı ³.)
    response = client.update_pet_with_form(
        created_pet["id"], name=created_pet["name"], status="flying"
    )

    assert response.status_code in GECERSIZ_GIRDI_KODLARI, (
        f"Form ile geçersiz status kabul edildi ({response.status_code}): {response.text[:200]}"
    )
