"""pytest fixture'ları. pytest bu dosyayı otomatik olarak yükler."""

import os

import pytest

from api.client import PetstoreClient
from api.test_data import new_pet

DEFAULT_BASE_URL = "http://localhost:8080/api/v3"


@pytest.fixture(scope="session")
def client():
    """Tüm test oturumu boyunca paylaşılan tek bir API istemcisi."""
    base_url = os.getenv("PETSTORE_BASE_URL", DEFAULT_BASE_URL)
    return PetstoreClient(base_url)


@pytest.fixture
def created_pet(client):
    """Test için sunucuda yeni bir hayvan oluşturur, test bitince siler."""
    # Hazırlık (setup)
    pet = new_pet()
    response = client.add_pet(pet)
    assert response.status_code == 200, (
        f"Hazırlık başarısız: hayvan eklenemedi ({response.status_code}): {response.text}"
    )

    yield pet  # test burada çalışır

    # Temizlik (teardown): test başarısız olsa bile çalışır
    client.delete_pet(pet["id"])
