"""Smoke-тесты SteamStore: критичные функции. Если они падают — дальнейший прогон не нужен."""
import pytest
import requests

pytestmark = pytest.mark.smoke


def test_smoke_catalog_loaded(store):
    assert len(store.list_games()) == 10


def test_smoke_login(store):
    assert store.login("sanzhar", "Qwerty123")["username"] == "sanzhar"


def test_smoke_search(store):
    assert [g["title"] for g in store.search_games("dota")] == ["Dota 2"]


def test_smoke_purchase(store):
    store.add_to_cart("sanzhar", 105600)
    store.checkout("sanzhar")
    assert 105600 in store.profile("sanzhar")["library"]


def test_smoke_web_home(web):
    r = requests.get(web + "/", timeout=5)
    assert r.status_code == 200 and "Cyberpunk 2077" in r.text
