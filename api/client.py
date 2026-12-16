"""Swagger Petstore API için ortak HTTP istemcisi.

Testler HTTP ayrıntılarını (adres, başlıklar, zaman aşımı) bilmez;
tüm istekler bu sınıf üzerinden gönderilir.
"""

import requests


class PetstoreClient:
    def __init__(self, base_url, timeout=10):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        # Session: bağlantıyı istekler arasında yeniden kullanır,
        # ortak başlıkları tek yerde tutar.
        self.session = requests.Session()
        self.session.headers.update({"Accept": "application/json"})

    def _request(self, method, path, **kwargs):
        """Tüm isteklerin geçtiği tek kapı."""
        url = f"{self.base_url}{path}"
        return self.session.request(method, url, timeout=self.timeout, **kwargs)

    # ---------- Pet ----------

    def get_pet(self, pet_id):
        return self._request("GET", f"/pet/{pet_id}")

    def find_pets_by_status(self, status):
        return self._request("GET", "/pet/findByStatus", params={"status": status})

    def add_pet(self, pet):
        return self._request("POST", "/pet", json=pet)

    def update_pet(self, pet):
        return self._request("PUT", "/pet", json=pet)

    def delete_pet(self, pet_id):
        return self._request("DELETE", f"/pet/{pet_id}")
