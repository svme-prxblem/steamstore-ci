"""Каталог, поиск, возрастной фильтр (оптимизировано)."""
import pytest

from steamstore import StoreError


def test_get_game(store):
    assert store.get_game(570)["title"] == "Dota 2"
    with pytest.raises(StoreError):
        store.get_game(999)


def test_list_games(store):
    titles = [g["title"] for g in store.list_games()]
    assert titles == sorted(titles) and len(titles) == 10
    assert {g["title"] for g in store.list_games("rpg")} == {"Cyberpunk 2077", "The Witcher 3: Wild Hunt", "Elden Ring"}


@pytest.mark.parametrize("term, expected", [
    ("TERRARIA", ["Terraria"]),                     # регистр
    ("witcher", ["The Witcher 3: Wild Hunt"]),      # часть названия
    ("  hades ", ["Hades"]),                        # пробелы
    ("   ", []),                                    # пустой запрос
    ("Half-Life 3", []),                            # нет результатов
])
def test_search(store, term, expected):
    assert [g["title"] for g in store.search_games(term)] == expected


@pytest.mark.parametrize("birth_year, allowed", [(2003, True), (2008, True), (2009, False), (2012, False)],
                         ids=["23_years", "exactly_18", "17_years", "14_years"])
def test_age_rating_18(store, birth_year, allowed):
    assert store.is_age_allowed(1091500, birth_year) is allowed
