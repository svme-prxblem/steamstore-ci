"""UI-тесты витрины через браузер (Playwright).
Первая версия: каждый тест сам запускает браузер (позже оптимизировано)."""
import pytest
from playwright.sync_api import expect, sync_playwright

pytestmark = pytest.mark.ui


def open_page(url):
    pw = sync_playwright().start()
    browser = pw.chromium.launch()
    page = browser.new_page()
    page.goto(url)
    return pw, browser, page


def test_ui_catalog_prices(web):
    pw, browser, page = open_page(web + "/")
    row = page.get_by_test_id("game-row").filter(has_text="Cyberpunk 2077")
    expect(row.get_by_test_id("game-price")).to_have_text("6 999 ₸")
    expect(page.get_by_test_id("game-row").filter(has_text="Dota 2").get_by_test_id("game-price")).to_have_text("Бесплатно")
    browser.close(); pw.stop()


def test_ui_search(web):
    pw, browser, page = open_page(web + "/")
    page.get_by_test_id("search-input").fill("valheim")
    page.get_by_test_id("search-btn").click()
    expect(page.get_by_test_id("result-count")).to_have_text("Найдено: 1")
    expect(page.get_by_test_id("game-title")).to_have_text("Valheim")
    browser.close(); pw.stop()


def test_ui_search_no_results(web):
    pw, browser, page = open_page(web + "/search?q=zzz")
    expect(page.get_by_test_id("no-results")).to_be_visible()
    browser.close(); pw.stop()


def test_ui_login_wrong_password(web):
    pw, browser, page = open_page(web + "/login")
    page.get_by_test_id("login-username").fill("sanzhar")
    page.get_by_test_id("login-password").fill("wrong")
    page.get_by_test_id("login-submit").click()
    expect(page.get_by_test_id("login-error")).to_have_text("Неверный логин или пароль")
    browser.close(); pw.stop()


def test_ui_login_add_to_cart_total(web):
    pw, browser, page = open_page(web + "/login")
    page.get_by_test_id("login-username").fill("sanzhar")
    page.get_by_test_id("login-password").fill("Qwerty123")
    page.get_by_test_id("login-submit").click()
    expect(page.get_by_test_id("user")).to_have_text("sanzhar")
    page.goto(web + "/app/292030")
    page.get_by_test_id("add-to-cart").click()
    expect(page.get_by_test_id("cart-total")).to_have_text("1 799 ₸")
    expect(page.get_by_test_id("wallet")).to_have_text("20 000 ₸")
    browser.close(); pw.stop()
