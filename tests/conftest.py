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
    sonuc["istek_sayisi"] = len(istemci.cagrilar)  # temizlik çağrıları hariç
    raporlari_yaz(sonuc, RAPOR_KLASORU)
    request.config.stash[KAPSAM_ANAHTARI] = sonuc


# ---------- HTML raporu (pytest-html) ----------
# optionalhook=True: pytest-html kurulu değilse bu hook'lar hata vermeden yok sayılır.


@pytest.hookimpl(optionalhook=True)
def pytest_metadata(metadata):
    """Rapordaki 'Environment' tablosuna test ortamı bilgilerini ekler (pytest-metadata)."""
    # pytest-metadata bazı ortam değişkenlerini kendiliğinden ekler; makineye özgü
    # yollar paylaşılan raporda yer almamalı.
    metadata.pop("JAVA_HOME", None)
    metadata["Test edilen adres"] = os.getenv("PETSTORE_BASE_URL", DEFAULT_BASE_URL)
    metadata["Petstore imajı"] = os.getenv("PETSTORE_IMAGE", "swaggerapi/petstore3:unstable")


@pytest.hookimpl(optionalhook=True)
def pytest_html_report_title(report):
    report.title = "Swagger Petstore REST API Test Raporu"


# pytest-html 4.2.0, adres çubuğunu güncellerken window.history.pushState(..., unescape(url.href))
# çağırır. unescape() UTF-8 bilmediği için yol Türkçe karakter içerdiğinde ("Yazılım") adres çift
# kodlanır, tarayıcı bunu farklı bir dosya sayıp SecurityError fırlatır ve rapor boş kalır.
# Bu script eklentinin kodundan önce çalışır: pushState başarısız olursa çağrıyı yalnızca
# sorgu kısmıyla (?sort=...) tekrarlar; göreli adres her zaman geçerlidir.
PUSHSTATE_DUZELTMESI = """<script>
(function () {
  var asil = window.history.pushState.bind(window.history);
  window.history.pushState = function (durum, baslik, adres) {
    try {
      return asil(durum, baslik, adres);
    } catch (hata) {
      var s = String(adres), i = s.indexOf("?");
      return asil(durum, baslik, i >= 0 ? s.slice(i) : undefined);
    }
  };
})();
</script>"""


@pytest.hookimpl(optionalhook=True)
def pytest_html_results_summary(prefix, summary, postfix, session):
    prefix.append(PUSHSTATE_DUZELTMESI)
    sonuc = session.config.stash.get(KAPSAM_ANAHTARI, None)
    if sonuc is not None:
        prefix.append(f"<p><strong>API kapsamı:</strong> {ozet_satiri(sonuc)}</p>")
    prefix.append(
        "<p>Bilinen API hataları <em>Expected failures (xfail)</em> olarak gösterilir; "
        "gerekçedeki B-numaraları <code>docs/bulgular.md</code> belgesine karşılık gelir.</p>"
    )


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
