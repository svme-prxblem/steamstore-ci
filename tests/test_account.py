"""Регистрация, вход, кошелёк (оптимизировано: параметризация негативных случаев)."""
import pytest

from steamstore import StoreError


def test_register_valid(store):
    assert store.register_user("new_gamer", "gamer@mail.kz", "Steam2026")["wallet"] == 0


@pytest.mark.parametrize("username, email, password", [
    ("ab", "a@mail.kz", "Steam2026"),               # логин короче 3 символов
    ("игрок!", "a@mail.kz", "Steam2026"),           # недопустимые символы
    ("Sanzhar", "x@mail.kz", "Steam2026"),          # логин занят (без учёта регистра)
    ("player1", "player.mail.kz", "Steam2026"),     # email без @
    ("player1", "p@mail.kz", "St1"),                # короткий пароль
    ("player1", "p@mail.kz", "SteamSteam"),         # пароль без цифр
], ids=["short_login", "bad_chars", "duplicate", "bad_email", "short_password", "no_digit"])
def test_register_invalid(store, username, email, password):
    with pytest.raises(StoreError):
        store.register_user(username, email, password)


@pytest.mark.parametrize("username", ["sanzhar", "SANZHAR"])
def test_login_ok(store, username):
    assert store.login(username, "Qwerty123")["username"] == "sanzhar"


def test_login_wrong_password(store):
    with pytest.raises(StoreError):
        store.login("sanzhar", "qwerty123")


@pytest.mark.parametrize("amount, expected", [(500, 1500), (5000, 6000), (200_000, 201_000)])
def test_add_funds_ok(store, amount, expected):
    assert store.add_funds("alice", amount) == expected


@pytest.mark.parametrize("user, amount", [("alice", 499), ("alice", 200_001), ("rich", 10_000)],
                         ids=["below_min", "above_max", "wallet_limit"])
def test_add_funds_invalid(store, user, amount):
    with pytest.raises(StoreError):
        store.add_funds(user, amount)
