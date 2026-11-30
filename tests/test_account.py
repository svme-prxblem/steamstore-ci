"""Регистрация, вход, кошелёк."""
import pytest
from steamstore import StoreError


def test_register_valid(store):
    assert store.register_user("new_gamer", "gamer@mail.kz", "Steam2026")["wallet"] == 0


def test_register_short_username(store):
    with pytest.raises(StoreError):
        store.register_user("ab", "a@mail.kz", "Steam2026")


def test_register_bad_chars_username(store):
    with pytest.raises(StoreError):
        store.register_user("игрок!", "a@mail.kz", "Steam2026")


def test_register_duplicate(store):
    with pytest.raises(StoreError, match="занят"):
        store.register_user("Sanzhar", "x@mail.kz", "Steam2026")


def test_register_bad_email(store):
    with pytest.raises(StoreError):
        store.register_user("player1", "player.mail.kz", "Steam2026")


def test_register_short_password(store):
    with pytest.raises(StoreError):
        store.register_user("player1", "p@mail.kz", "St1")


def test_register_password_no_digit(store):
    with pytest.raises(StoreError):
        store.register_user("player1", "p@mail.kz", "SteamSteam")


def test_login_ok(store):
    assert store.login("sanzhar", "Qwerty123")["wallet"] == 20000


def test_login_wrong_password(store):
    with pytest.raises(StoreError):
        store.login("sanzhar", "qwerty123")


def test_login_username_case_insensitive(store):
    assert store.login("SANZHAR", "Qwerty123")["username"] == "sanzhar"


def test_add_funds_ok(store):
    assert store.add_funds("alice", 5000) == 6000


def test_add_funds_below_min(store):
    with pytest.raises(StoreError):
        store.add_funds("alice", 499)


def test_add_funds_above_max(store):
    with pytest.raises(StoreError):
        store.add_funds("alice", 200_001)


def test_add_funds_wallet_limit(store):
    with pytest.raises(StoreError, match="превышать"):
        store.add_funds("rich", 10_000)                       # 495 000 + 10 000 > 500 000
