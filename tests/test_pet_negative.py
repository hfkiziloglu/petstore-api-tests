"""Pet uç noktaları için olumsuz senaryolar (N1–N8) ve sınır değerler (S1–S3).

Beklenen kodlar OpenAPI belirtiminden alınmıştır.
"""

import pytest

from api.test_data import new_pet, unique_id


@pytest.fixture
def temizlenecek_idler(client):
    """Olumsuz bir istek yanlışlıkla kabul edilirse oluşan kaydı test sonunda siler."""
    idler = []
    yield idler
    with client.olcum_disi():
        for pet_id in idler:
            client.delete_pet(pet_id)


B5 = pytest.mark.xfail(reason="B5: zorunlu alanlar doğrulanmıyor", strict=True)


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

    assert response.status_code == 405, (
        f"'{eksik_alan}' eksik olduğu hâlde {response.status_code} döndü: {response.text[:200]}"
    )


# N3
@pytest.mark.xfail(reason="B6: status enum değeri doğrulanmıyor", strict=True)
def test_gecersiz_status_ile_hayvan_eklenmez(client, temizlenecek_idler):
    pet = new_pet(status="flying")

    response = client.add_pet(pet)
    temizlenecek_idler.append(pet["id"])

    assert response.status_code == 405, (
        f"Geçersiz status kabul edildi ({response.status_code}): {response.text[:200]}"
    )


# N4
def test_yanlis_tipte_id_ile_hayvan_eklenmez(client):
    pet = new_pet(id="abc")

    response = client.add_pet(pet)

    assert response.status_code in (400, 405), (
        f"Metin id kabul edildi ({response.status_code}): {response.text[:200]}"
    )


# N5
def test_bozuk_json_govde_400_doner(client):
    response = client.add_pet_raw('{"name": "bozuk", ')

    assert response.status_code == 400, (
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
@pytest.mark.xfail(reason="B7: olmayan hayvanı silme 200 'Pet deleted' döndürüyor", strict=True)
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
