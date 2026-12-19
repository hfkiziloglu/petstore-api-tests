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

    def add_pet_raw(self, body):
        """Gövdeyi olduğu gibi gönderir; bozuk JSON gibi olumsuz senaryolar için."""
        return self._request(
            "POST", "/pet", data=body, headers={"Content-Type": "application/json"}
        )

    def update_pet(self, pet):
        return self._request("PUT", "/pet", json=pet)

    def delete_pet(self, pet_id):
        return self._request("DELETE", f"/pet/{pet_id}")

    def update_pet_with_form(self, pet_id, name=None, status=None):
        params = {}
        if name is not None:
            params["name"] = name
        if status is not None:
            params["status"] = status
        return self._request("POST", f"/pet/{pet_id}", params=params)

    def find_pets_by_tags(self, tags):
        # Liste verilirse requests bunu ?tags=a&tags=b biçiminde gönderir
        return self._request("GET", "/pet/findByTags", params={"tags": tags})

    def upload_image(self, pet_id, data):
        return self._request(
            "POST",
            f"/pet/{pet_id}/uploadImage",
            data=data,
            headers={"Content-Type": "application/octet-stream"},
        )

    # ---------- Store ----------

    def get_inventory(self):
        return self._request("GET", "/store/inventory")

    def place_order(self, order):
        return self._request("POST", "/store/order", json=order)

    def get_order(self, order_id):
        return self._request("GET", f"/store/order/{order_id}")

    def delete_order(self, order_id):
        return self._request("DELETE", f"/store/order/{order_id}")

    # ---------- User ----------

    def create_user(self, user):
        return self._request("POST", "/user", json=user)

    def create_users_with_list(self, users):
        return self._request("POST", "/user/createWithList", json=users)

    def get_user(self, username):
        return self._request("GET", f"/user/{username}")

    def update_user(self, username, user):
        return self._request("PUT", f"/user/{username}", json=user)

    def delete_user(self, username):
        return self._request("DELETE", f"/user/{username}")

    def login(self, username, password):
        # Belirtim gereği kimlik bilgileri URL parametresi olarak gönderilir (bkz. B12)
        return self._request(
            "GET", "/user/login", params={"username": username, "password": password}
        )

    def logout(self):
        return self._request("GET", "/user/logout")
