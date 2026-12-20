import pytest

from api.schema_validator import assert_matches_schema, schema_errors


def test_var_olan_hayvan_getirilir(client):
    response = client.get_pet(1)

    assert response.status_code == 200
    pet = response.json()
    assert_matches_schema(pet, "pet")
    assert pet["id"] == 1


# P6
@pytest.mark.parametrize("status", ["available", "pending", "sold"])
def test_duruma_gore_listelenen_tum_hayvanlar_semaya_uyar(client, pet_factory, status):
    # Hazır veriye güvenmek yerine bu durumda kendi hayvanımızı ekliyoruz
    bizim_pet = pet_factory(status=status)

    response = client.find_pets_by_status(status)

    assert response.status_code == 200
    pets = response.json()
    assert bizim_pet["id"] in [p.get("id") for p in pets], "Eklenen hayvan sonuçlarda yok"

    hatalar = []
    for pet in pets:
        for hata in schema_errors(pet, "pet"):
            hatalar.append(f"id={pet.get('id')} -> {hata}")
        if pet.get("status") != status:
            hatalar.append(f"id={pet.get('id')} -> status '{pet.get('status')}', '{status}' bekleniyordu")

    assert not hatalar, f"{len(pets)} hayvandan bazıları beklentiye uymuyor:\n" + "\n".join(hatalar)


def test_olmayan_hayvan_404_doner(client):
    response = client.get_pet(999999)

    assert response.status_code == 404


@pytest.mark.xfail(reason="B1: 404 yanıtı Content-Type JSON ama gövde düz metin", strict=True, raises=AssertionError)
def test_404_govdesi_gecerli_json_olmali(client):
    # B1: Content-Type JSON diyor, gövde de JSON olmalı
    response = client.get_pet(999999)

    assert response.headers["Content-Type"] == "application/json"
    try:
        response.json()
        govde_json_mu = True
    except ValueError:
        govde_json_mu = False

    # pytest.fail() yerine assert: xfail(raises=AssertionError) yalnızca doğrulama başarısızlığını bekler
    assert govde_json_mu, (
        f"Content-Type 'application/json' ama gövde geçerli JSON değil: {response.text!r}"
    )


def test_gecersiz_id_400_doner(client):
    response = client.get_pet("abc")

    assert response.status_code == 400
