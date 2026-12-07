"""Цены, скидки, форматирование (оптимизировано: параметризация вместо копий тестов)."""
import pytest

from steamstore import Store


@pytest.mark.parametrize("price, percent, expected", [
    (1000, 0, 1000),        # без скидки
    (3399, 25, 2549),       # округление вниз
    (13999, 50, 6999),
    (8999, 80, 1799),
    (5000, 100, 0),         # граница: 100 %
    (0, 50, 0),             # бесплатная игра остаётся бесплатной
])
def test_apply_discount(price, percent, expected):
    assert Store.apply_discount(price, percent) == expected


@pytest.mark.parametrize("price, percent", [(1000, 150), (1000, -1), (-1, 10)])
def test_apply_discount_invalid(price, percent):
    with pytest.raises(ValueError):
        Store.apply_discount(price, percent)


@pytest.mark.parametrize("app_id, expected", [(1091500, 6999), (1245620, 24999), (570, 0), (413150, 2549)])
def test_get_price(store, app_id, expected):
    assert store.get_price(app_id) == expected


@pytest.mark.parametrize("amount, text", [(13999, "13 999 ₸"), (499, "499 ₸"), (0, "Бесплатно"), (250000, "250 000 ₸")])
def test_format_price(amount, text):
    assert Store.format_price(amount) == text


def test_format_price_negative_raises():
    with pytest.raises(ValueError):
        Store.format_price(-5)
