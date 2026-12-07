"""
Веб-витрина SteamStore (FastAPI) поверх бизнес-логики store.py — для UI-тестов (Playwright).

Запуск:  uvicorn steamstore.web:app --port 8000
Данные:  каталог steamstore/data/catalog.json; пользователи — STORE_USERS (путь к JSON).
"""
import html
import os
from pathlib import Path

from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from .store import VERSION, Store, StoreError

DATA = Path(__file__).parent / "data"
store = Store.from_json(os.environ.get("STORE_GAMES", DATA / "catalog.json"), os.environ.get("STORE_USERS"))
app = FastAPI(title="SteamStore", docs_url=None, redoc_url=None)


CSS = (
    "body{font-family:Arial,sans-serif;background:#1b2838;color:#c7d5e0;margin:0}"
    "header{background:#171a21;padding:12px 24px;display:flex;justify-content:space-between;align-items:center}"
    "header a{color:#66c0f4}"
    ".logo{font-size:22px;font-weight:bold;color:#fff;text-decoration:none}"
    "main{max-width:960px;margin:20px auto;padding:0 16px}"
    ".game{background:#2a475e;margin:8px 0;padding:12px 16px;border-radius:4px;"
    "display:flex;justify-content:space-between;align-items:center}"
    ".game a{color:#fff;text-decoration:none;font-size:17px}"
    ".price{font-weight:bold}"
    ".disc{background:#4c6b22;color:#beee11;padding:2px 6px;margin-right:8px}"
    "input,button{padding:7px 10px;font-size:15px}"
    "button{background:#66c0f4;border:0;border-radius:3px;cursor:pointer}"
    ".err{background:#8b2b2b;padding:10px;border-radius:4px}"
    ".ok{background:#4c6b22;padding:10px;border-radius:4px}"
    "footer{text-align:center;color:#556;padding:20px;font-size:12px}"
)


def page(title, body, user=None):
    who = (f"<span data-testid='user'>{html.escape(user)}</span> · <a href='/cart' data-testid='nav-cart'>Корзина</a>"
           f" · <a href='/logout'>Выйти</a>") if user else "<a href='/login' data-testid='nav-login'>Войти</a>"
    return HTMLResponse(
        f'<!DOCTYPE html><html lang="ru"><head><meta charset="utf-8">'
        f"<title>{html.escape(title)} — SteamStore</title><style>{CSS}</style></head>"
        f'<body><header><a class="logo" href="/">STEAMSTORE</a><form action="/search" style="margin:0">'
        f'<input name="q" placeholder="Поиск по магазину" data-testid="search-input">'
        f'<button data-testid="search-btn">Найти</button></form><div>{who}</div></header>'
        f"<main>{body}</main><footer>SteamStore v{VERSION} · учебный проект ПР №13–14</footer></body></html>"
    )


def game_row(g):
    price = store.get_price(g["app_id"])
    disc = f"<span class='disc'>-{g['discount']}%</span>" if g["discount"] else ""
    return (f"<div class='game' data-testid='game-row'>"
            f"<a href='/app/{g['app_id']}' data-testid='game-title'>{html.escape(g['title'])}</a>"
            f"<span>{disc}<span class='price' data-testid='game-price'>{store.format_price(price)}</span></span></div>")


def current(request):
    return request.cookies.get("user")


if os.environ.get("STORE_TEST_MODE") == "1":
    @app.post("/__test/reset")
    def _test_reset():
        """Тестовый хук: вернуть магазин к исходным тестовым данным (только в тестовом режиме)."""
        global store
        store = Store.from_json(os.environ.get("STORE_GAMES", DATA / "catalog.json"), os.environ.get("STORE_USERS"))
        return {"status": "reset"}


@app.get("/")
def home(request: Request):
    return page("Магазин", "<h2>Все игры</h2>" + "".join(game_row(g) for g in store.list_games()), current(request))


@app.get("/search")
def search(request: Request, q: str = ""):
    found = store.search_games(q)
    body = (f"<h2>Поиск: «{html.escape(q)}»</h2><p data-testid='result-count'>Найдено: {len(found)}</p>"
            + ("".join(game_row(g) for g in found) or "<p data-testid='no-results'>Ничего не найдено</p>"))
    return page("Поиск", body, current(request))


@app.get("/app/{app_id}")
def game_page(request: Request, app_id: int):
    try:
        g = store.get_game(app_id)
    except StoreError as e:
        return page("Ошибка", f"<p class='err'>{html.escape(str(e))}</p>", current(request))
    btn = (f"<form method='post' action='/cart/add'><input type='hidden' name='app_id' value='{app_id}'>"
           f"<button data-testid='add-to-cart'>В корзину</button></form>") if current(request) else ""
    return page(g["title"], f"<h2 data-testid='app-name'>{html.escape(g['title'])}</h2><p>Жанр: {g['genre']} · "
                f"Возраст: {g['age_rating']}+</p>{game_row(g)}{btn}", current(request))


@app.get("/login")
def login_form(request: Request, error: str = ""):
    err = f"<p class='err' data-testid='login-error'>{html.escape(error)}</p>" if error else ""
    return page("Вход", f"""<h2>Вход</h2>{err}<form method="post" action="/login">
<p><input name="username" placeholder="Логин" data-testid="login-username"></p>
<p><input name="password" type="password" placeholder="Пароль" data-testid="login-password"></p>
<button data-testid="login-submit">Войти</button></form>""")


@app.post("/login")
def login(username: str = Form(""), password: str = Form("")):
    try:
        user = store.login(username, password)
    except StoreError as e:
        return RedirectResponse(f"/login?error={e}", status_code=303)
    resp = RedirectResponse("/", status_code=303)
    resp.set_cookie("user", user["username"], httponly=True, samesite="strict")
    return resp


@app.get("/logout")
def logout():
    resp = RedirectResponse("/", status_code=303)
    resp.delete_cookie("user")
    return resp


@app.post("/cart/add")
def cart_add(request: Request, app_id: int = Form(...)):
    user = current(request)
    if not user:
        return RedirectResponse("/login", status_code=303)
    try:
        store.add_to_cart(user, app_id)
    except StoreError as e:
        return page("Корзина", f"<p class='err' data-testid='cart-error'>{html.escape(str(e))}</p>", user)
    return RedirectResponse("/cart", status_code=303)


@app.get("/cart")
def cart(request: Request):
    user = current(request)
    if not user:
        return RedirectResponse("/login", status_code=303)
    p = store.profile(user)
    rows = "".join(game_row(store.get_game(a)) for a in store._user(user)["cart"]) or "<p>Корзина пуста</p>"
    total = store.format_price(store.cart_total(user))
    return page("Корзина", f"<h2>Корзина</h2>{rows}<p>Итого: <b data-testid='cart-total'>{total}</b></p>"
                f"<p>Кошелёк: <b data-testid='wallet'>{store.format_price(p['wallet'])}</b></p>", user)
