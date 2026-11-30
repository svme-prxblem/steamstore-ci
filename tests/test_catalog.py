"""Каталог, поиск, возрастной фильтр."""
import pytest
from steamstore import StoreError


def test_get_game_existing(store):
    assert store.get_game(570)["title"] == "Dota 2"


def test_get_game_missing_raises(store):
    with pytest.raises(StoreError):
        store.get_game(999)


def test_list_games_sorted(store):
    titles = [g["title"] for g in store.list_games()]
    assert titles == sorted(titles)


def test_list_games_by_genre(store):
    assert {g["title"] for g in store.list_games("rpg")} == {"Cyberpunk 2077", "The Witcher 3: Wild Hunt", "Elden Ring"}


def test_search_case_insensitive(store):
    assert [g["title"] for g in store.search_games("TERRARIA")] == ["Terraria"]


def test_search_partial(store):
    assert [g["title"] for g in store.search_games("witcher")] == ["The Witcher 3: Wild Hunt"]


def test_search_strips_spaces(store):
    assert [g["title"] for g in store.search_games("  hades ")] == ["Hades"]


def test_search_empty_returns_empty(store):
    assert store.search_games("   ") == []


def test_search_no_results(store):
    assert store.search_games("Half-Life 3") == []


def test_age_allowed_adult(store):
    assert store.is_age_allowed(1091500, 2003) is True        # 23 года, игра 18+


def test_age_blocked_minor(store):
    assert store.is_age_allowed(1091500, 2012) is False       # 14 лет, игра 18+


def test_age_boundary_exactly_18(store):
    assert store.is_age_allowed(1091500, 2008) is True        # ровно 18 лет в 2026 году
