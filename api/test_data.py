"""Test verisi fabrikası: her çağrıda benzersiz ve geçerli veri üretir.

Testler sabit id'ler (ör. 12345) kullanmaz; böylece aynı sunucuda
çalışan testler ve kişiler birbirinin verisiyle çakışmaz.
"""

import random
from datetime import datetime, timezone


def unique_id():
    """Petstore'un hazır kayıtlarıyla (küçük id'ler) çakışmayacak büyük bir id."""
    return random.randint(10**9, 10**12)


def new_pet(**overrides):
    """Geçerli bir Pet sözlüğü döndürür. İstenen alanlar parametreyle değiştirilebilir.

    Örnek: new_pet(status="sold")
    """
    pet_id = unique_id()
    pet = {
        "id": pet_id,
        "name": f"test-pet-{pet_id}",
        "category": {"id": 1, "name": "Dogs"},
        "photoUrls": ["https://example.com/pet.jpg"],
        "tags": [{"id": 1, "name": "otomasyon"}],
        "status": "available",
    }
    pet.update(overrides)
    return pet


def new_order(**overrides):
    """Geçerli bir Order sözlüğü döndürür. Örnek: new_order(status="approved")"""
    order = {
        "id": unique_id(),
        "petId": unique_id(),
        "quantity": 1,
        # Milisaniye hassasiyetinde, UTC (Z) bir tarih: 2026-12-19T10:00:00.000Z
        "shipDate": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z"),
        "status": "placed",
        "complete": False,
    }
    order.update(overrides)
    return order


def new_user(**overrides):
    """Benzersiz kullanıcı adıyla geçerli bir User sözlüğü döndürür.

    Şifre yalnızca test ortamı için üretilmiş sahte bir değerdir.
    """
    user_id = unique_id()
    username = f"test-user-{user_id}"
    user = {
        "id": user_id,
        "username": username,
        "firstName": "Test",
        "lastName": "Kullanici",
        "email": f"{username}@example.com",
        "password": f"test-sifre-{user_id}",
        "phone": "555-000-0000",
        "userStatus": 1,
    }
    user.update(overrides)
    return user
