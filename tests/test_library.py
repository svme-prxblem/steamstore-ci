"""Список желаемого, отзывы, рекомендации, возврат средств."""
import pytest

from steamstore import StoreError


def test_wishlist_add_remove(store):
    assert store.add_to_wishlist("sanzhar", 1245620) == [1245620]
    assert store.remove_from_wishlist("sanzhar", 1245620) == []


def test_wishlist_owned_rejected(store):
    with pytest.raises(StoreError):
        store.add_to_wishlist("sanzhar", 1091500)


def test_review_and_average(store):
    store.add_review("sanzhar", 1091500, 5, "Отличная игра")
    store.add_to_cart("rich", 1091500)
    store.checkout("rich")
    store.add_review("rich", 1091500, 4)
    assert store.average_rating(1091500) == 4.5


def test_review_not_owner_rejected(store):
    with pytest.raises(StoreError, match="владелец"):
        store.add_review("alice", 1091500, 5)


def test_review_invalid_rating(store):
    with pytest.raises(StoreError):
        store.add_review("sanzhar", 1091500, 6)


def test_review_duplicate_rejected(store):
    store.add_review("sanzhar", 1091500, 5)
    with pytest.raises(StoreError, match="уже"):
        store.add_review("sanzhar", 1091500, 1)


def test_average_no_reviews(store):
    assert store.average_rating(570) is None


def test_recommendations_same_genre(store):
    recs = store.get_recommendations("sanzhar")
    assert recs and all(g["genre"] == "RPG" and g["app_id"] != 1091500 for g in recs)


def test_recommendations_content(store):
    # Было (flaky): assert recs[0]["title"] == "The Witcher 3: Wild Hunt" — порядок рекомендаций
    # случайный по замыслу, поэтому проверяем состав без учёта порядка.
    recs = store.get_recommendations("sanzhar")
    assert {g["title"] for g in recs} == {"The Witcher 3: Wild Hunt", "Elden Ring"}


def test_refund_within_window(store, clock):
    [oid] = (store.add_to_cart("sanzhar", 105600), store.checkout("sanzhar"))[1]
    clock.advance(days=3)
    store.record_playtime("sanzhar", 105600, 0.5)
    assert store.refund("sanzhar", oid) == 20000
    assert 105600 not in store.profile("sanzhar")["library"]


def test_refund_after_window_rejected(store, clock):
    [oid] = (store.add_to_cart("sanzhar", 105600), store.checkout("sanzhar"))[1]
    clock.advance(days=20)
    with pytest.raises(StoreError, match="14 дней"):
        store.refund("sanzhar", oid)


def test_refund_too_much_playtime_rejected(store, clock):
    [oid] = (store.add_to_cart("sanzhar", 105600), store.checkout("sanzhar"))[1]
    store.record_playtime("sanzhar", 105600, 3)
    with pytest.raises(StoreError, match="2 часа"):
        store.refund("sanzhar", oid)


def test_refund_twice_rejected(store):
    [oid] = (store.add_to_cart("sanzhar", 105600), store.checkout("sanzhar"))[1]
    store.refund("sanzhar", oid)
    with pytest.raises(StoreError, match="уже"):
        store.refund("sanzhar", oid)
