"""Store (sipariş) uç noktaları: olumlu (O1–O5) ve olumsuz (ON1–ON5) senaryolar."""

from datetime import datetime

import pytest

from api.beklentiler import GECERSIZ_GIRDI_KODLARI
from api.schema_validator import assert_matches_schema
from api.test_data import new_order, unique_id


def assert_siparisler_ayni(beklenen, gelen):
    """Siparişleri karşılaştırır. shipDate metin olarak değil, zaman anı olarak karşılaştırılır.

    Sunucu "...00.000Z" yerine "...00.000+00:00" döndürebilir; ikisi aynı andır.
    """
    beklenen_diger = {k: v for k, v in beklenen.items() if k != "shipDate"}
    gelen_diger = {k: v for k, v in gelen.items() if k != "shipDate"}
    assert gelen_diger == beklenen_diger

    beklenen_an = datetime.fromisoformat(beklenen["shipDate"])
    gelen_an = datetime.fromisoformat(gelen["shipDate"])
    assert gelen_an == beklenen_an, f"shipDate farklı: {beklenen['shipDate']} != {gelen['shipDate']}"


@pytest.fixture
def temizlenecek_siparisler(client):
    """Olumsuz bir istek yanlışlıkla kabul edilirse oluşan siparişi test sonunda siler."""
    idler = []
    yield idler
    with client.olcum_disi():
        for order_id in idler:
            client.delete_order(order_id)


# ---------- Olumlu senaryolar ----------


# O1
def test_siparis_verilir(client, temizlenecek_siparisler):
    order = new_order()

    response = client.place_order(order)
    temizlenecek_siparisler.append(order["id"])

    assert response.status_code == 200
    gelen = response.json()
    assert_matches_schema(gelen, "order")
    assert_siparisler_ayni(order, gelen)


# O2
def test_siparis_id_ile_getirilir(client, order_factory):
    order = order_factory(status="approved", quantity=3)

    response = client.get_order(order["id"])

    assert response.status_code == 200
    gelen = response.json()
    assert_matches_schema(gelen, "order")
    assert_siparisler_ayni(order, gelen)


# O3
def test_silinen_siparis_artik_bulunamaz(client, order_factory):
    order = order_factory()

    response = client.delete_order(order["id"])

    assert response.status_code == 200
    assert client.get_order(order["id"]).status_code == 404


# O4
def test_envanter_semaya_uyar(client):
    response = client.get_inventory()

    assert response.status_code == 200
    assert_matches_schema(response.json(), "inventory")


# O5
@pytest.mark.xfail(
    reason="B8: envanter hayvanları değil, sipariş miktarlarını sipariş durumuna göre topluyor",
    strict=True, raises=AssertionError,
)
def test_envanter_eklenen_hayvani_sayar(client, pet_factory):
    """Metamorfik ilişki: 'sold' bir hayvan eklenince envanterdeki 'sold' sayısı tam 1 artmalı."""
    once = client.get_inventory().json().get("sold", 0)

    pet_factory(status="sold")

    sonra = client.get_inventory().json().get("sold", 0)
    assert sonra == once + 1, f"'sold' sayısı {once} → {sonra}; 1 artış bekleniyordu"


# ---------- Olumsuz senaryolar ----------


# ON1
def test_olmayan_siparis_404_doner(client):
    response = client.get_order(unique_id())

    assert response.status_code == 404


# ON2
def test_sayisal_olmayan_siparis_id_400_doner(client):
    response = client.get_order("abc")

    assert response.status_code == 400


B9 = pytest.mark.xfail(reason="B9: sipariş miktarı doğrulanmıyor", strict=True, raises=AssertionError)


# ON3
@pytest.mark.parametrize(
    "miktar",
    [
        pytest.param(0, id="ON3-sifir", marks=B9),
        pytest.param(-1, id="ON3-eksi-bir", marks=B9),
    ],
)
def test_gecersiz_miktarla_siparis_verilmez(client, temizlenecek_siparisler, miktar):
    order = new_order(quantity=miktar)

    response = client.place_order(order)
    temizlenecek_siparisler.append(order["id"])

    assert response.status_code in GECERSIZ_GIRDI_KODLARI, (
        f"quantity={miktar} kabul edildi ({response.status_code}): {response.text[:200]}"
    )


# ON4
@pytest.mark.xfail(reason="B6: sipariş status enum değeri doğrulanmıyor", strict=True, raises=AssertionError)
def test_gecersiz_status_ile_siparis_verilmez(client, temizlenecek_siparisler):
    order = new_order(status="shipped")

    response = client.place_order(order)
    temizlenecek_siparisler.append(order["id"])

    assert response.status_code in GECERSIZ_GIRDI_KODLARI, (
        f"Geçersiz status kabul edildi ({response.status_code}): {response.text[:200]}"
    )


# ON5
@pytest.mark.xfail(reason="B7: olmayan siparişi silme 404 yerine 200 döndürüyor", strict=True, raises=AssertionError)
def test_olmayan_siparis_silinemez(client):
    response = client.delete_order(unique_id())

    assert response.status_code == 404, (
        f"Olmayan siparişin silinmesi {response.status_code} döndü: {response.text[:200]}"
    )


# ON6
@pytest.mark.xfail(reason="B9: negatif miktarlı sipariş envanteri negatife düşürüyor", strict=True, raises=AssertionError)
def test_negatif_miktar_envanteri_bozmamali(client, temizlenecek_siparisler):
    """Zincirleme hata: doğrulanmayan miktar (B9), envanter raporunu da bozar."""
    order = new_order(status="approved", quantity=-1_000_000)

    response = client.place_order(order)
    temizlenecek_siparisler.append(order["id"])

    if response.status_code != 200:
        return  # API negatif miktarı reddetti: zincir oluşmaz, test geçer

    envanter = client.get_inventory().json()
    assert_matches_schema(envanter, "inventory")  # şema: her değer >= 0


# ON7: belirtim DELETE /store/order/{orderId} için "400: Invalid ID supplied" tanımlar
def test_sayisal_olmayan_siparis_id_ile_silme_400_doner(client):
    response = client.delete_order("abc")

    assert response.status_code == 400, (
        f"Metin id ile sipariş silme {response.status_code} döndü: {response.text[:200]}"
    )
