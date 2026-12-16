"""Test verisi fabrikası: her çağrıda benzersiz ve geçerli veri üretir.

Testler sabit id'ler (ör. 12345) kullanmaz; böylece aynı sunucuda
çalışan testler ve kişiler birbirinin verisiyle çakışmaz.
"""

import random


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
