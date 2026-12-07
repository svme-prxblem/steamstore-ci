"""Общие фикстуры регрессионного набора SteamStore: тестовые данные, управляемое время, веб-сервер."""
import datetime as dt
import os
import threading
import time
from pathlib import Path

import pytest
import requests
import uvicorn

DATA = Path(__file__).parent / "data"
os.environ.setdefault("STORE_GAMES", str(DATA / "games.json"))
os.environ.setdefault("STORE_USERS", str(DATA / "users.json"))
os.environ["STORE_TEST_MODE"] = "1"

from steamstore import Store  # noqa: E402  (импорт после настройки окружения)

NOW = dt.datetime(2026, 11, 30, 12, 0)     # «сейчас» для тестов — результаты не зависят от даты запуска
PORT = 8013


class Clock:
    """Управляемые часы: позволяют «перемотать» время для проверки срока возврата."""
    def __init__(self):
        self.t = NOW

    def __call__(self):
        return self.t

    def advance(self, **kw):
        self.t += dt.timedelta(**kw)


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def store(clock):
    """Свежий магазин с тестовыми данными для каждого теста (тесты независимы)."""
    return Store.from_json(DATA / "games.json", DATA / "users.json", now=clock)


@pytest.fixture(scope="session")
def live_server():
    from steamstore.web import app
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=PORT, log_level="warning"))
    threading.Thread(target=server.run, daemon=True).start()
    url = f"http://127.0.0.1:{PORT}"
    for _ in range(100):
        try:
            requests.get(url, timeout=1)
            break
        except requests.ConnectionError:
            time.sleep(0.1)
    yield url
    server.should_exit = True


@pytest.fixture
def web(live_server):
    requests.post(live_server + "/__test/reset", timeout=5)
    return live_server
