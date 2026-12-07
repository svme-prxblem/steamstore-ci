"""Корзина и покупка."""
import pytest

from steamstore import StoreError


def test_add_to_cart(store):
    assert store.add_to_cart("sanzhar", 105600) == [105600]


def test_add_owned_game_rejected(store):
    with pytest.raises(StoreError, match="библиотеке"):
        store.add_to_cart("sanzhar", 1091500)


def test_add_duplicate_rejected(store):
    store.add_to_cart("sanzhar", 105600)
    with pytest.raises(StoreError):
        store.add_to_cart("sanzhar", 105600)


def test_add_age_restricted_rejected(store):
    with pytest.raises(StoreError, match="возраст"):
        store.add_to_cart("alice", 292030)                    # 14 лет, игра 18+


def test_remove_from_cart(store):
    store.add_to_cart("sanzhar", 105600)
    assert store.remove_from_cart("sanzhar", 105600) == []


def test_cart_total_with_discounts(store):
    store.add_to_cart("sanzhar", 292030)                      # 8 999 −80 % = 1 799
    store.add_to_cart("sanzhar", 413150)                      # 3 399 −25 % = 2 549
    assert store.cart_total("sanzhar") == 4348


def test_checkout_success(store):
    store.add_to_cart("sanzhar", 292030)
    store.add_to_cart("sanzhar", 105600)
    orders = store.checkout("sanzhar")
    p = store.profile("sanzhar")
    assert len(orders) == 2
    assert p["wallet"] == 20000 - 1799 - 2299
    assert {292030, 105600} <= set(p["library"])
    assert store.cart_total("sanzhar") == 0


def test_checkout_insufficient_funds(store):
    store.add_to_cart("alice", 105600)                        # 2 299 ₸ при балансе 1 000 ₸
    with pytest.raises(StoreError, match="Недостаточно"):
        store.checkout("alice")
    assert store.profile("alice")["wallet"] == 1000


def test_checkout_empty_cart(store):
    with pytest.raises(StoreError, match="пуста"):
        store.checkout("sanzhar")


def test_checkout_removes_from_wishlist(store):
    store.add_to_wishlist("sanzhar", 105600)
    store.add_to_cart("sanzhar", 105600)
    store.checkout("sanzhar")
    assert store.remove_from_wishlist("sanzhar", 999) == []      # список желаемого пуст: купленная игра удалена
