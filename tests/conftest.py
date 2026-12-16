"""pytest fixture'ları. pytest bu dosyayı otomatik olarak yükler."""

import os

import pytest

from api.client import PetstoreClient

DEFAULT_BASE_URL = "http://localhost:8080/api/v3"


@pytest.fixture(scope="session")
def client():
    """Tüm test oturumu boyunca paylaşılan tek bir API istemcisi."""
    base_url = os.getenv("PETSTORE_BASE_URL", DEFAULT_BASE_URL)
    return PetstoreClient(base_url)
