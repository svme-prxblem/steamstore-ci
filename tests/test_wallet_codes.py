"""Подарочные коды Steam Wallet (новая функция redeem_wallet_code)."""
import pytest

from steamstore import StoreError


def test_redeem_code_adds_funds(store):
    assert store.redeem_wallet_code("alice", "STEAM-5000-WNTR") == 6000


def test_redeem_code_normalizes_input(store):
    assert store.redeem_wallet_code("alice", "  steam-10000-gift ") == 11000      # пробелы и регистр


def test_redeem_unknown_code(store):
    with pytest.raises(StoreError, match="не найден"):
        store.redeem_wallet_code("alice", "STEAM-0000-FAKE")


def test_redeem_code_only_once(store):
    store.redeem_wallet_code("alice", "STEAM-5000-WNTR")
    with pytest.raises(StoreError, match="уже активирован"):
        store.redeem_wallet_code("sanzhar", "STEAM-5000-WNTR")              # код одноразовый для всех


def test_redeem_code_wallet_limit(store):
    with pytest.raises(StoreError, match="превышать"):
        store.redeem_wallet_code("rich", "STEAM-10000-GIFT")               # 495 000 + 10 000 > 500 000
    assert store.profile("rich")["wallet"] == 495_000
