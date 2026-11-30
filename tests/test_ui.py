"""UI-тесты витрины (оптимизировано): фикстура page из pytest-playwright —
один браузер на весь прогон, отдельная вкладка на тест и автоматическое закрытие даже при падении
(раньше упавший тест не закрывал браузер и «ронял» следующие UI-тесты)."""
import pytest
from playwright.sync_api import expect

pytestmark = pytest.mark.ui


@pytest.fixture
def ui(page, web):
    page.set_default_timeout(5000)
    page.goto(web + "/")
    return page


def login(page, web, user="sanzhar", password="Qwerty123"):
    page.goto(web + "/login")
    page.get_by_test_id("login-username").fill(user)
    page.get_by_test_id("login-password").fill(password)
    page.get_by_test_id("login-submit").click()


@pytest.mark.parametrize("title, price", [("Cyberpunk 2077", "6 999 ₸"), ("Dota 2", "Бесплатно"), ("Elden Ring", "24 999 ₸")])
def test_ui_catalog_prices(ui, title, price):
    expect(ui.get_by_test_id("game-row").filter(has_text=title).get_by_test_id("game-price")).to_have_text(price)


def test_ui_search(ui):
    ui.get_by_test_id("search-input").fill("valheim")
    ui.get_by_test_id("search-btn").click()
    expect(ui.get_by_test_id("result-count")).to_have_text("Найдено: 1")
    expect(ui.get_by_test_id("game-title")).to_have_text("Valheim")


def test_ui_search_no_results(ui, web):
    ui.goto(web + "/search?q=zzz")
    expect(ui.get_by_test_id("no-results")).to_be_visible()


def test_ui_login_wrong_password(ui, web):
    login(ui, web, password="wrong")
    expect(ui.get_by_test_id("login-error")).to_have_text("Неверный логин или пароль")


def test_ui_add_to_cart_total(ui, web):
    login(ui, web)
    expect(ui.get_by_test_id("user")).to_have_text("sanzhar")
    ui.goto(web + "/app/292030")
    ui.get_by_test_id("add-to-cart").click()
    expect(ui.get_by_test_id("cart-total")).to_have_text("1 799 ₸")
    expect(ui.get_by_test_id("wallet")).to_have_text("20 000 ₸")
