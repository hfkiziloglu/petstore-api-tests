"""pytest fixture'ları. pytest bu dosyayı otomatik olarak yükler."""

import os

import pytest

from api.client import PetstoreClient
from api.test_data import new_order, new_pet, new_user

DEFAULT_BASE_URL = "http://localhost:8080/api/v3"


@pytest.fixture(scope="session")
def client():
    """Tüm test oturumu boyunca paylaşılan tek bir API istemcisi."""
    base_url = os.getenv("PETSTORE_BASE_URL", DEFAULT_BASE_URL)
    return PetstoreClient(base_url)


@pytest.fixture
def pet_factory(client):
    """Teste, istediği kadar hayvan oluşturabileceği bir fonksiyon verir.

    Örnek: pet_factory(status="sold")
    Test bitince oluşturulan tüm hayvanlar silinir.
    """
    olusturulanlar = []

    def _olustur(**overrides):
        # Hazırlık (setup)
        pet = new_pet(**overrides)
        response = client.add_pet(pet)
        assert response.status_code == 200, (
            f"Hazırlık başarısız: hayvan eklenemedi ({response.status_code}): {response.text}"
        )
        olusturulanlar.append(pet["id"])
        return pet

    yield _olustur  # test burada çalışır

    # Temizlik (teardown): test başarısız olsa bile çalışır
    for pet_id in olusturulanlar:
        client.delete_pet(pet_id)


@pytest.fixture
def created_pet(pet_factory):
    """Test için tek bir hayvan oluşturur (test bitince silinir)."""
    return pet_factory()


@pytest.fixture
def order_factory(client):
    """Teste sipariş oluşturan bir fonksiyon verir; test bitince siparişler silinir."""
    olusturulanlar = []

    def _olustur(**overrides):
        order = new_order(**overrides)
        response = client.place_order(order)
        assert response.status_code == 200, (
            f"Hazırlık başarısız: sipariş verilemedi ({response.status_code}): {response.text}"
        )
        olusturulanlar.append(order["id"])
        return order

    yield _olustur

    for order_id in olusturulanlar:
        client.delete_order(order_id)


@pytest.fixture
def user_factory(client):
    """Teste kullanıcı oluşturan bir fonksiyon verir; test bitince kullanıcılar silinir."""
    olusturulanlar = []

    def _olustur(**overrides):
        user = new_user(**overrides)
        response = client.create_user(user)
        assert response.status_code == 200, (
            f"Hazırlık başarısız: kullanıcı oluşturulamadı ({response.status_code}): {response.text}"
        )
        olusturulanlar.append(user["username"])
        return user

    yield _olustur

    for username in olusturulanlar:
        client.delete_user(username)
