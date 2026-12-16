from api.schema_validator import assert_matches_schema


def test_eklenen_hayvan_id_ile_getirilir(client, created_pet):
    response = client.get_pet(created_pet["id"])

    assert response.status_code == 200
    pet = response.json()
    assert_matches_schema(pet, "pet")
    assert pet == created_pet
