"""Новая функция v1.1 — Зимняя распродажа. Добавлена в регрессионный набор в v1.2."""


def test_sale_price_regular_game(store):
    assert store.sale_price(1245620) == 17499            # Elden Ring 24 999 −30 %, округление вниз до тенге


def test_sale_price_stacks_with_discount(store):
    assert store.sale_price(1091500) == 4899             # Cyberpunk: 13 999 −50 % = 6 999, затем −30 %


def test_sale_price_free_game_stays_free(store):
    assert store.sale_price(570) == 0
