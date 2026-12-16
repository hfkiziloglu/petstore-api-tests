import pytest
import requests

BASE_URL = "http://localhost:8080/api/v3"


def test_var_olan_hayvan_getirilir():
    response = requests.get(f"{BASE_URL}/pet/1")

    assert response.status_code == 200
    pet = response.json()
    assert pet["id"] == 1
    assert pet["status"] in ["available", "pending", "sold"]


def test_olmayan_hayvan_404_doner():
    response = requests.get(f"{BASE_URL}/pet/999999")

    assert response.status_code == 404


@pytest.mark.xfail(reason="B1: 404 yanıtı Content-Type JSON ama gövde düz metin", strict=True)
def test_404_govdesi_gecerli_json_olmali():
    # B1: Content-Type JSON diyor, gövde de JSON olmalı
    response = requests.get(f"{BASE_URL}/pet/999999")

    assert response.headers["Content-Type"] == "application/json"
    try:
        response.json()
        govde_json_mu = True
    except ValueError:
        govde_json_mu = False

    if not govde_json_mu:
        pytest.fail(
            f"Content-Type 'application/json' ama gövde geçerli JSON değil: {response.text!r}"
        )


def test_gecersiz_id_400_doner():
    response = requests.get(f"{BASE_URL}/pet/abc")

    assert response.status_code == 400