"""User uç noktaları: olumlu (U1–U6), olumsuz (UN1, UN4) ve güvenlik (UN2, UN2b, UN3) senaryoları."""

import pytest

from api.schema_validator import assert_matches_schema
from api.test_data import new_user, unique_id


def sifresiz(user):
    """Karşılaştırmada password alanını dışarıda bırakır.

    Şifrenin yanıtta dönüp dönmediği ayrı bir güvenlik testinin (UN3) konusudur;
    CRUD testleri bu davranışa bağımlı olmamalıdır.
    """
    return {k: v for k, v in user.items() if k != "password"}


@pytest.fixture
def temizlenecek_kullanicilar(client):
    """Fabrika dışında oluşturulan kullanıcıları test sonunda siler."""
    adlar = []
    yield adlar
    with client.olcum_disi():
        for username in adlar:
            client.delete_user(username)


# ---------- Olumlu senaryolar ----------


# U1
def test_kullanici_olusturulur(client, temizlenecek_kullanicilar):
    user = new_user()

    response = client.create_user(user)
    temizlenecek_kullanicilar.append(user["username"])

    assert response.status_code == 200
    okunan = client.get_user(user["username"])
    assert okunan.status_code == 200
    assert_matches_schema(okunan.json(), "user")
    assert sifresiz(okunan.json()) == sifresiz(user)


# U2
def test_kullanicilar_liste_ile_toplu_olusturulur(client, temizlenecek_kullanicilar):
    users = [new_user(), new_user()]

    response = client.create_users_with_list(users)
    temizlenecek_kullanicilar.extend(u["username"] for u in users)

    assert response.status_code == 200
    for user in users:
        okunan = client.get_user(user["username"])
        assert okunan.status_code == 200, f"{user['username']} okunamadı ({okunan.status_code})"
        assert sifresiz(okunan.json()) == sifresiz(user)


# U3
def test_kullanici_guncellenir(client, user_factory):
    user = user_factory()
    guncel = {**user, "firstName": "Guncel", "email": f"guncel-{user['username']}@example.com"}

    response = client.update_user(user["username"], guncel)

    assert response.status_code == 200
    okunan = client.get_user(user["username"]).json()
    assert sifresiz(okunan) == sifresiz(guncel), "Güncelleme kalıcı değil"


# U4
def test_silinen_kullanici_artik_bulunamaz(client, user_factory):
    user = user_factory()

    response = client.delete_user(user["username"])

    assert response.status_code == 200
    assert client.get_user(user["username"]).status_code == 404


# U5
def test_dogru_bilgilerle_giris_yapilir(client, user_factory):
    user = user_factory()

    response = client.login(user["username"], user["password"])

    assert response.status_code == 200
    # Belirtim, başarılı girişte iki yanıt başlığı vaat ediyor
    assert "X-Rate-Limit" in response.headers, "X-Rate-Limit başlığı yok"
    assert response.headers["X-Rate-Limit"].isdigit(), (
        f"X-Rate-Limit tamsayı değil: {response.headers['X-Rate-Limit']!r}"
    )
    assert "X-Expires-After" in response.headers, "X-Expires-After başlığı yok"


# U6
def test_cikis_yapilir(client):
    response = client.logout()

    assert response.status_code == 200


# ---------- Olumsuz senaryolar ----------


# UN1
def test_olmayan_kullanici_404_doner(client):
    response = client.get_user(f"yok-{unique_id()}")

    assert response.status_code == 404


# UN4
@pytest.mark.xfail(reason="B7: olmayan kullanıcıyı silme 404 yerine 200 döndürüyor", strict=True, raises=AssertionError)
def test_olmayan_kullanici_silinemez(client):
    response = client.delete_user(f"yok-{unique_id()}")

    assert response.status_code == 404, (
        f"Olmayan kullanıcının silinmesi {response.status_code} döndü: {response.text[:200]}"
    )


# ---------- Güvenlik senaryoları ----------


# UN2
@pytest.mark.xfail(reason="B10: giriş, kimlik bilgilerini doğrulamıyor", strict=True, raises=AssertionError)
def test_yanlis_sifreyle_giris_reddedilir(client, user_factory):
    user = user_factory()

    response = client.login(user["username"], "kesinlikle-yanlis-sifre")

    assert response.status_code == 400, (
        f"Yanlış şifreyle giriş kabul edildi ({response.status_code}): {response.text[:200]}"
    )


# UN2b
@pytest.mark.xfail(reason="B10: giriş, kimlik bilgilerini doğrulamıyor", strict=True, raises=AssertionError)
def test_olmayan_kullaniciyla_giris_reddedilir(client):
    response = client.login(f"yok-{unique_id()}", "herhangi-bir-sifre")

    assert response.status_code == 400, (
        f"Var olmayan kullanıcıyla giriş kabul edildi ({response.status_code}): {response.text[:200]}"
    )


# UN3
@pytest.mark.xfail(reason="B11: kullanıcı yanıtı şifreyi ifşa ediyor", strict=True, raises=AssertionError)
def test_kullanici_yanitinda_sifre_bulunmaz(client, user_factory):
    user = user_factory()

    response = client.get_user(user["username"])

    assert response.status_code == 200
    govde = response.json()
    assert "password" not in govde, (
        f"Yanıt şifreyi ifşa ediyor: password={govde['password']!r}"
    )
