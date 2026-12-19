"""pytest fixture'ları. pytest bu dosyayı otomatik olarak yükler."""

import os
from pathlib import Path

import pytest
import requests

from api.client import PetstoreClient
from api.coverage import kapsam_hesapla, ozet_satiri, raporlari_yaz
from api.test_data import new_order, new_pet, new_user

DEFAULT_BASE_URL = "http://localhost:8080/api/v3"
RAPOR_KLASORU = Path(__file__).parent.parent / "reports"
KAPSAM_ANAHTARI = pytest.StashKey[dict]()


@pytest.fixture(scope="session")
def client(request):
    """Tüm test oturumu boyunca paylaşılan tek bir API istemcisi.

    Oturum sonunda yapılan çağrılar belirtimle karşılaştırılır ve kapsam raporu yazılır.
    """
    base_url = os.getenv("PETSTORE_BASE_URL", DEFAULT_BASE_URL)
    istemci = PetstoreClient(base_url)

    yield istemci

    # Oturum sonu: kapsam raporu
    try:
        spec = istemci.session.get(f"{istemci.base_url}/openapi.json", timeout=istemci.timeout).json()
    except (requests.RequestException, ValueError) as hata:
        print(f"\nKapsam raporu üretilemedi, belirtim okunamadı: {hata}")
        return
    sonuc = kapsam_hesapla(spec, istemci.cagrilar)
    raporlari_yaz(sonuc, RAPOR_KLASORU)
    request.config.stash[KAPSAM_ANAHTARI] = sonuc


def pytest_terminal_summary(terminalreporter, config):
    """pytest çıktısının sonuna kapsam özetini ekler."""
    sonuc = config.stash.get(KAPSAM_ANAHTARI, None)
    if sonuc is None:
        return
    terminalreporter.write_sep("-", "API kapsamı")
    terminalreporter.write_line(ozet_satiri(sonuc))
    terminalreporter.write_line(f"Ayrıntı: {RAPOR_KLASORU / 'coverage.md'}")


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
    with client.olcum_disi():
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

    with client.olcum_disi():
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

    with client.olcum_disi():
        for username in olusturulanlar:
            client.delete_user(username)
