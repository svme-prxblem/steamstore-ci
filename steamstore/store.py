"""
SteamStore — учебный магазин игр в стиле Steam для ПР №13 (регрессионное тестирование).

Бизнес-логика магазина: 20 основных функций (каталог, цены, аккаунт, кошелёк, корзина,
покупка, список желаемого, возрастной фильтр, отзывы, рекомендации, возврат средств).
Цены хранятся в тенге (целые числа).
"""
import hashlib
import math
import json
import random
import re
from copy import deepcopy
from datetime import datetime, timedelta
from pathlib import Path

VERSION = "1.2"

# v1.1: настройки возврата собраны в одну конфигурацию
REFUND_POLICY = {"window": timedelta(days=14), "max_playtime_hours": 2}   # v1.2: исправлено hours → days
SALE_PERCENT = 30                         # Зимняя распродажа Steam — дополнительно −30 %
TOPUP_MIN, TOPUP_MAX = 500, 200_000       # ограничения на одно пополнение кошелька, ₸
WALLET_MAX = 500_000                      # максимальный баланс кошелька, ₸

USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,20}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$")


class StoreError(Exception):
    """Ошибка бизнес-правила магазина (текст показывается пользователю)."""


def _hash(password: str) -> str:
    return hashlib.sha256(("steamstore:" + password).encode()).hexdigest()


class Store:
    def __init__(self, games, users=(), now=None):
        self.games = {g["app_id"]: dict(g) for g in games}
        self.users = {}
        self.orders = {}
        self.reviews = {}                  # app_id -> {username: {"rating", "text"}}
        self._next_order = 1
        self._now = now or datetime.now    # источник времени можно подменить в тестах
        for u in users:
            self._add_user(
                u["username"], u.get("email", f"{u['username']}@test.kz"), u["password"],
                wallet=u.get("wallet", 0), library=u.get("library", []), birth_year=u.get("birth_year", 2000),
            )

    @classmethod
    def from_json(cls, games_path, users_path=None, now=None):
        games = json.loads(Path(games_path).read_text(encoding="utf-8"))
        users = json.loads(Path(users_path).read_text(encoding="utf-8")) if users_path else []
        return cls(games, users, now=now)

    def _add_user(self, username, email, password, wallet=0, library=(), birth_year=2000):
        self.users[username.lower()] = {
            "username": username, "email": email, "password_hash": _hash(password), "wallet": wallet,
            "library": {app_id: 0.0 for app_id in library},   # app_id -> наиграно часов
            "cart": [], "wishlist": [], "birth_year": birth_year,
        }

    def _user(self, username):
        u = self.users.get(username.lower())
        if u is None:
            raise StoreError("Пользователь не найден")
        return u

    # ------------------------------------------------------------ каталог
    def get_game(self, app_id):                                   # 1
        """Карточка игры по app_id."""
        if app_id not in self.games:
            raise StoreError(f"Игра {app_id} не найдена")
        return deepcopy(self.games[app_id])

    def list_games(self, genre=None):                             # 2
        """Список игр по алфавиту, с необязательным фильтром по жанру."""
        games = self.games.values()
        if genre:
            games = [g for g in games if g["genre"].lower() == genre.lower()]
        return sorted((deepcopy(g) for g in games), key=lambda g: g["title"])

    def search_games(self, term):                                 # 3
        """Поиск по названию без учёта регистра; пустой запрос — пустой результат."""
        term = (term or "").strip().lower()
        if not term:
            return []
        found = [g for g in self.games.values() if term in g["title"].lower()]
        return sorted((deepcopy(g) for g in found), key=lambda g: g["title"])

    # ------------------------------------------------------------ цены
    @staticmethod
    def apply_discount(price, percent):                           # 4
        """Цена со скидкой в процентах (0–100), округление вниз до тенге.
        v1.2: возвращён прежний контракт (проценты) и проверка диапазона — регрессия v1.1 исправлена."""
        if price < 0:
            raise ValueError("Цена не может быть отрицательной")
        if not 0 <= percent <= 100:
            raise ValueError("Скидка должна быть от 0 до 100 %")
        return price * (100 - percent) // 100

    def sale_price(self, app_id):                                 # 21 — новая функция v1.1
        """Цена во время Зимней распродажи: дополнительно −30 % к текущей цене игры."""
        return self.apply_discount(self.get_price(app_id), SALE_PERCENT)

    def get_price(self, app_id):                                  # 5
        """Итоговая цена игры с учётом её текущей скидки."""
        g = self.get_game(app_id)
        return self.apply_discount(g["price"], g["discount"])

    @staticmethod
    def format_price(amount):                                     # 6
        """Цена для витрины: «13 999 ₸» или «Бесплатно»."""
        if amount < 0:
            raise ValueError("Цена не может быть отрицательной")
        if amount == 0:
            return "Бесплатно"
        return f"{amount:,}".replace(",", " ") + " ₸"

    # ------------------------------------------------------------ аккаунт и кошелёк
    def register_user(self, username, email, password, birth_year=2000):   # 7
        """Регистрация с проверкой логина, почты и сложности пароля."""
        if not USERNAME_RE.match(username or ""):
            raise StoreError("Логин: 3–20 символов, латиница, цифры и _")
        if username.lower() in self.users:
            raise StoreError("Такой логин уже занят")
        if not EMAIL_RE.match(email or ""):
            raise StoreError("Некорректный email")
        if len(password or "") < 8 or not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
            raise StoreError("Пароль: минимум 8 символов, буквы и цифры")
        self._add_user(username, email, password, birth_year=birth_year)
        return self.profile(username)

    def login(self, username, password):                          # 8
        """Вход по логину и паролю (пароли хранятся в виде хэша)."""
        u = self.users.get((username or "").lower())
        if u is None or u["password_hash"] != _hash(password or ""):
            raise StoreError("Неверный логин или пароль")
        return self.profile(username)

    def profile(self, username):
        u = self._user(username)
        return {"username": u["username"], "email": u["email"], "wallet": u["wallet"],
                "library": sorted(u["library"]), "birth_year": u["birth_year"]}

    def add_funds(self, username, amount):                        # 9
        """Пополнение кошелька Steam с лимитами на сумму и баланс."""
        u = self._user(username)
        if not TOPUP_MIN <= amount <= TOPUP_MAX:
            raise StoreError(f"Сумма пополнения: от {TOPUP_MIN} до {TOPUP_MAX} ₸")
        if u["wallet"] + amount > WALLET_MAX:
            raise StoreError(f"Баланс кошелька не может превышать {WALLET_MAX} ₸")
        u["wallet"] += amount
        return u["wallet"]

    # ------------------------------------------------------------ корзина и покупка
    def add_to_cart(self, username, app_id):                      # 10
        """Добавить игру в корзину (нельзя: купленную, повторно, не по возрасту)."""
        u = self._user(username)
        self.get_game(app_id)
        if app_id in u["library"]:
            raise StoreError("Игра уже есть в библиотеке")
        if app_id in u["cart"]:
            raise StoreError("Игра уже в корзине")
        if not self.is_age_allowed(app_id, u["birth_year"]):
            raise StoreError("Игра недоступна по возрастному рейтингу")
        u["cart"].append(app_id)
        return list(u["cart"])

    def remove_from_cart(self, username, app_id):                 # 11
        u = self._user(username)
        if app_id not in u["cart"]:
            raise StoreError("Игры нет в корзине")
        u["cart"].remove(app_id)
        return list(u["cart"])

    def cart_total(self, username):                               # 12
        """Сумма корзины с учётом скидок."""
        return sum(self.get_price(app_id) for app_id in self._user(username)["cart"])

    def checkout(self, username):                                 # 13
        """Оплата корзины из кошелька: игры в библиотеку, по заказу на каждую игру."""
        u = self._user(username)
        if not u["cart"]:
            raise StoreError("Корзина пуста")
        total = self.cart_total(username)
        if total > u["wallet"]:
            raise StoreError("Недостаточно средств в кошельке")
        u["wallet"] -= total
        order_ids = []
        for app_id in u["cart"]:
            oid = self._next_order
            self._next_order += 1
            self.orders[oid] = {"id": oid, "username": u["username"], "app_id": app_id,
                                "amount": self.get_price(app_id), "purchased_at": self._now(), "refunded": False}
            u["library"][app_id] = 0.0
            if app_id in u["wishlist"]:
                u["wishlist"].remove(app_id)
            order_ids.append(oid)
        u["cart"] = []
        return order_ids

    # ------------------------------------------------------------ список желаемого
    def add_to_wishlist(self, username, app_id):                  # 14
        u = self._user(username)
        self.get_game(app_id)
        if app_id in u["library"]:
            raise StoreError("Игра уже куплена")
        if app_id not in u["wishlist"]:
            u["wishlist"].append(app_id)
        return list(u["wishlist"])

    def remove_from_wishlist(self, username, app_id):             # 15
        u = self._user(username)
        if app_id in u["wishlist"]:
            u["wishlist"].remove(app_id)
        return list(u["wishlist"])

    # ------------------------------------------------------------ возраст, отзывы, рекомендации
    def is_age_allowed(self, app_id, birth_year):                 # 16
        """Возрастной фильтр: возраст покупателя ≥ рейтинга игры."""
        return self._now().year - birth_year >= self.get_game(app_id)["age_rating"]

    def add_review(self, username, app_id, rating, text=""):      # 17
        """Отзыв: только владелец игры, одна оценка 1–5 на игру."""
        u = self._user(username)
        if app_id not in u["library"]:
            raise StoreError("Отзыв может оставить только владелец игры")
        if not isinstance(rating, int) or not 1 <= rating <= 5:
            raise StoreError("Оценка — целое число от 1 до 5")
        if len(text) > 1000:
            raise StoreError("Текст отзыва не длиннее 1000 символов")
        reviews = self.reviews.setdefault(app_id, {})
        if u["username"] in reviews:
            raise StoreError("Вы уже оставили отзыв на эту игру")
        reviews[u["username"]] = {"rating": rating, "text": text}

    def average_rating(self, app_id):                             # 18
        """Средняя оценка игры (1 знак после запятой) или None, если отзывов нет."""
        reviews = self.reviews.get(app_id)
        if not reviews:
            return None
        return round(sum(r["rating"] for r in reviews.values()) / len(reviews), 1)

    def get_recommendations(self, username, limit=3):             # 19
        """Игры из любимых жанров пользователя, которых у него нет.
        Для разнообразия витрины порядок рекомендаций случайный (как на главной Steam)."""
        u = self._user(username)
        genres = {self.games[a]["genre"] for a in u["library"] if a in self.games}
        candidates = [g for a, g in self.games.items() if g["genre"] in genres and a not in u["library"]]
        # random здесь не для криптографии, а для порядка витрины — предупреждение bandit B311 не относится к делу
        return [deepcopy(g) for g in random.sample(candidates, min(limit, len(candidates)))]  # nosec B311

    # ------------------------------------------------------------ подарочные коды кошелька
    WALLET_CODES = {"STEAM-5000-WNTR": 5000, "STEAM-10000-GIFT": 10000, "STEAM-20000-NEWY": 20000}

    def redeem_wallet_code(self, username, code):                 # 22 — новая функция
        """Активация подарочного кода Steam Wallet: сумма зачисляется на кошелёк, код одноразовый."""
        u = self._user(username)
        code = (code or "").strip().upper()
        used = getattr(self, "_used_codes", set())
        if code not in self.WALLET_CODES:
            raise StoreError("Код не найден")
        if code in used:
            raise StoreError("Код уже активирован")
        if u["wallet"] + self.WALLET_CODES[code] > WALLET_MAX:
            raise StoreError(f"Баланс кошелька не может превышать {WALLET_MAX} ₸ — активируйте код после покупки игр или обратитесь в поддержку")
        u["wallet"] += self.WALLET_CODES[code]
        used.add(code)
        self._used_codes = used
        return u["wallet"]

    # ------------------------------------------------------------ возврат средств
    def record_playtime(self, username, app_id, hours):
        self._user(username)["library"][app_id] += hours

    def refund(self, username, order_id):                         # 20
        """Возврат по правилу Steam: не позже 14 дней и меньше 2 часов в игре."""
        u = self._user(username)
        o = self.orders.get(order_id)
        if o is None or o["username"] != u["username"]:
            raise StoreError("Заказ не найден")
        if o["refunded"]:
            raise StoreError("Возврат уже оформлен")
        if self._now() - o["purchased_at"] > REFUND_POLICY["window"]:
            raise StoreError("Срок возврата (14 дней) истёк")
        if u["library"].get(o["app_id"], 0) >= REFUND_POLICY["max_playtime_hours"]:
            raise StoreError("Наиграно 2 часа или больше — возврат невозможен")
        u["wallet"] += o["amount"]
        del u["library"][o["app_id"]]
        o["refunded"] = True
        return u["wallet"]
