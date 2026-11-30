"""Цены, скидки, форматирование."""
import pytest
from steamstore import Store


def test_apply_discount_zero():
    assert Store.apply_discount(1000, 0) == 1000


def test_apply_discount_25():
    assert Store.apply_discount(3399, 25) == 2549


def test_apply_discount_50():
    assert Store.apply_discount(13999, 50) == 6999


def test_apply_discount_100():
    assert Store.apply_discount(5000, 100) == 0


def test_apply_discount_free_game():
    assert Store.apply_discount(0, 50) == 0


def test_apply_discount_invalid_percent():
    with pytest.raises(ValueError):
        Store.apply_discount(1000, 150)


def test_apply_discount_negative_price():
    with pytest.raises(ValueError):
        Store.apply_discount(-1, 10)


def test_get_price_discounted(store):
    assert store.get_price(1091500) == 6999                   # Cyberpunk 2077: 13 999 −50 %


def test_get_price_full(store):
    assert store.get_price(1245620) == 24999                  # Elden Ring без скидки


def test_get_price_free(store):
    assert store.get_price(570) == 0


def test_format_price_thousands():
    assert Store.format_price(13999) == "13 999 ₸"


def test_format_price_free():
    assert Store.format_price(0) == "Бесплатно"


def test_format_price_negative_raises():
    with pytest.raises(ValueError):
        Store.format_price(-5)
