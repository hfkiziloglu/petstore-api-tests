"""Pet uç noktaları için olumlu senaryolar ve CRUD akışları (P1–P5, P7, P8)."""

import pytest

from api.schema_validator import assert_matches_schema
from api.test_data import new_pet, unique_id


# P1
def test_eklenen_hayvan_id_ile_getirilir(client, created_pet):
    response = client.get_pet(created_pet["id"])

    assert response.status_code == 200
    pet = response.json()
    assert_matches_schema(pet, "pet")
    assert pet == created_pet


# P2
def test_hayvan_put_ile_guncellenir(client, created_pet):
    guncel = {**created_pet, "name": created_pet["name"] + "-guncel", "status": "sold"}

    response = client.update_pet(guncel)

    assert response.status_code == 200
    assert response.json() == guncel
    assert client.get_pet(created_pet["id"]).json() == guncel, "Güncelleme kalıcı değil"


# P3
def test_hayvan_form_ile_guncellenir(client, created_pet):
    yeni_ad = created_pet["name"] + "-form"

    response = client.update_pet_with_form(created_pet["id"], name=yeni_ad, status="pending")

    assert response.status_code == 200
    okunan = client.get_pet(created_pet["id"]).json()
    assert okunan["name"] == yeni_ad
    assert okunan["status"] == "pending"


# P4
def test_silinen_hayvan_artik_bulunamaz(client, created_pet):
    response = client.delete_pet(created_pet["id"])

    assert response.status_code == 200
    assert client.get_pet(created_pet["id"]).status_code == 404


# P5
def test_hayvan_yasam_dongusu(client):
    """Ekle → oku → güncelle → oku → sil → oku. Her adım bir öncekinin sonucuna dayanır."""
    pet = new_pet()
    try:
        r = client.add_pet(pet)
        assert r.status_code == 200, f"1. adım (ekle): {r.status_code}"

        r = client.get_pet(pet["id"])
        assert r.status_code == 200, f"2. adım (oku): {r.status_code}"
        assert r.json() == pet, "2. adım (oku): okunan veri eklenenle aynı değil"

        guncel = {**pet, "status": "sold"}
        r = client.update_pet(guncel)
        assert r.status_code == 200, f"3. adım (güncelle): {r.status_code}"

        r = client.get_pet(pet["id"])
        assert r.json()["status"] == "sold", "4. adım (oku): güncelleme görünmüyor"

        r = client.delete_pet(pet["id"])
        assert r.status_code == 200, f"5. adım (sil): {r.status_code}"

        r = client.get_pet(pet["id"])
        assert r.status_code == 404, f"6. adım (oku): silinen hayvan hâlâ dönüyor ({r.status_code})"
    finally:
        with client.olcum_disi():
            client.delete_pet(pet["id"])  # test yarıda kalsa bile çöp bırakma


# P7
def test_etikete_gore_arama_eklenen_hayvani_bulur(client, pet_factory):
    etiket = f"etiket-{unique_id()}"
    pet = pet_factory(tags=[{"id": 1, "name": etiket}])

    response = client.find_pets_by_tags([etiket])

    assert response.status_code == 200
    bulunan_idler = [p["id"] for p in response.json()]
    assert pet["id"] in bulunan_idler


# P8
def test_hayvana_resim_yuklenir(client, created_pet):
    sahte_png = b"\x89PNG\r\n\x1a\n" + b"\x00" * 16

    response = client.upload_image(created_pet["id"], sahte_png)

    assert response.status_code == 200


# P10
@pytest.mark.xfail(reason="B15: form ile kısmi güncelleme gönderilmeyen alanı siliyor", strict=True, raises=AssertionError)
def test_form_ile_kismi_guncelleme_diger_alanlari_korur(client, created_pet):
    response = client.update_pet_with_form(created_pet["id"], name=created_pet["name"] + "-yeni")

    assert response.status_code == 200, f"Güncelleme başarısız ({response.status_code}): {response.text[:200]}"
    okunan = client.get_pet(created_pet["id"]).json()
    assert okunan.get("status") == created_pet["status"], (
        f"Gönderilmeyen 'status' alanı korunmadı: {created_pet['status']!r} → {okunan.get('status')!r}"
    )


# P11: belirtimde name ve status isteğe bağlıdır (required: false)
@pytest.mark.xfail(reason="B14: belirtimde isteğe bağlı olan name parametresi sunucuda zorunlu", strict=True, raises=AssertionError)
def test_form_ile_yalnizca_status_guncellenir(client, created_pet):
    response = client.update_pet_with_form(created_pet["id"], status="sold")

    assert response.status_code == 200, (
        f"Yalnızca status ile güncelleme reddedildi ({response.status_code}): {response.text[:200]}"
    )
    assert client.get_pet(created_pet["id"]).json()["status"] == "sold"
