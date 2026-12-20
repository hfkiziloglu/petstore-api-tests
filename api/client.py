"""Swagger Petstore API için ortak HTTP istemcisi.

Testler HTTP ayrıntılarını (adres, başlıklar, zaman aşımı) bilmez;
tüm istekler bu sınıf üzerinden gönderilir.
"""

from contextlib import contextmanager

import requests

# Form gövdesi boş olsa bile içerik türü açıkça gönderilir
FORM = {"Content-Type": "application/x-www-form-urlencoded"}


class PetstoreClient:
    def __init__(self, base_url, timeout=10):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        # Session: bağlantıyı istekler arasında yeniden kullanır,
        # ortak başlıkları tek yerde tutar.
        self.session = requests.Session()
        self.session.headers.update({"Accept": "application/json"})
        # Kapsam ölçümü için her çağrının (metot, yol şablonu, durum kodu) kaydı
        self.cagrilar = []
        self._kayit_acik = True

    def _request(self, method, template, path_params=None, **kwargs):
        """Tüm isteklerin geçtiği tek kapı.

        template, belirtimdeki yol şablonudur (ör. "/pet/{petId}"). Böylece /pet/1 ve
        /pet/999 çağrıları kapsam ölçümünde aynı uç noktaya sayılır.
        """
        url = self.base_url + template.format(**(path_params or {}))
        response = self.session.request(method, url, timeout=self.timeout, **kwargs)
        if self._kayit_acik:
            self.cagrilar.append((method, template, response.status_code))
        return response

    @contextmanager
    def olcum_disi(self):
        """Bu blok içindeki çağrılar kapsama sayılmaz (ör. test sonu temizliği)."""
        onceki = self._kayit_acik
        self._kayit_acik = False
        try:
            yield
        finally:
            self._kayit_acik = onceki

    # ---------- Pet ----------

    def get_pet(self, pet_id):
        return self._request("GET", "/pet/{petId}", {"petId": pet_id})

    def find_pets_by_status(self, status=None):
        # status verilmezse parametre hiç gönderilmez (belirtimdeki varsayılan: available)
        params = {} if status is None else {"status": status}
        return self._request("GET", "/pet/findByStatus", params=params)

    def add_pet(self, pet):
        return self._request("POST", "/pet", json=pet)

    def add_pet_raw(self, body):
        """Gövdeyi olduğu gibi gönderir; bozuk JSON gibi olumsuz senaryolar için."""
        return self._request(
            "POST", "/pet", data=body, headers={"Content-Type": "application/json"}
        )

    def add_pet_form(self, fields):
        """Hayvanı application/x-www-form-urlencoded gövdeyle ekler (belirtimde tanımlı içerik türü)."""
        return self._request("POST", "/pet", data=fields, headers=FORM)

    def update_pet(self, pet):
        return self._request("PUT", "/pet", json=pet)

    def delete_pet(self, pet_id):
        return self._request("DELETE", "/pet/{petId}", {"petId": pet_id})

    def update_pet_with_form(self, pet_id, name=None, status=None):
        params = {}
        if name is not None:
            params["name"] = name
        if status is not None:
            params["status"] = status
        return self._request("POST", "/pet/{petId}", {"petId": pet_id}, params=params)

    def find_pets_by_tags(self, tags):
        # Liste verilirse requests bunu ?tags=a&tags=b biçiminde gönderir
        return self._request("GET", "/pet/findByTags", params={"tags": tags})

    def upload_image(self, pet_id, data):
        return self._request(
            "POST",
            "/pet/{petId}/uploadImage",
            {"petId": pet_id},
            data=data,
            headers={"Content-Type": "application/octet-stream"},
        )

    # ---------- Store ----------

    def get_inventory(self):
        return self._request("GET", "/store/inventory")

    def place_order(self, order):
        return self._request("POST", "/store/order", json=order)

    def place_order_form(self, fields):
        return self._request("POST", "/store/order", data=fields, headers=FORM)

    def get_order(self, order_id):
        return self._request("GET", "/store/order/{orderId}", {"orderId": order_id})

    def delete_order(self, order_id):
        return self._request("DELETE", "/store/order/{orderId}", {"orderId": order_id})

    # ---------- User ----------

    def create_user(self, user):
        return self._request("POST", "/user", json=user)

    def create_users_with_list(self, users):
        return self._request("POST", "/user/createWithList", json=users)

    def create_users_with_list_raw(self, body):
        """Gövdeyi olduğu gibi gönderir; boş veya bozuk gövde senaryoları için."""
        return self._request(
            "POST", "/user/createWithList", data=body, headers={"Content-Type": "application/json"}
        )

    def get_user(self, username):
        return self._request("GET", "/user/{username}", {"username": username})

    def update_user(self, username, user):
        return self._request("PUT", "/user/{username}", {"username": username}, json=user)

    def update_user_form(self, username, fields):
        return self._request(
            "PUT", "/user/{username}", {"username": username}, data=fields, headers=FORM
        )

    def delete_user(self, username):
        return self._request("DELETE", "/user/{username}", {"username": username})

    def login(self, username, password):
        # Belirtim gereği kimlik bilgileri URL parametresi olarak gönderilir (bkz. B12)
        return self._request(
            "GET", "/user/login", params={"username": username, "password": password}
        )

    def logout(self):
        return self._request("GET", "/user/logout")
