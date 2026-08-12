"""
Кейсы со случайным лутом.
Лут выпадает по весам: чем круче меч, тем реже падает.
"""

import random
from game.inventory import Item


# Цена открытия кейса
CASE_PRICE = 30

# Таблица лута: (имя, тип, описание, параметры, вес, цвет редкости)
LOOT_TABLE = [
    ("Зелье лечения", "potion", "+30 HP", {"heal_amount": 30}, 40, (200, 200, 200)),
    ("Ржавый меч", "weapon", "+3 урона", {"damage_bonus": 3}, 25, (200, 200, 200)),
    ("Железный меч", "weapon", "+7 урона", {"damage_bonus": 7}, 18, (100, 200, 100)),
    ("Стальной меч", "weapon", "+12 урона", {"damage_bonus": 12}, 10, (100, 150, 255)),
    ("Пламенный клинок", "weapon", "+18 урона", {"damage_bonus": 18}, 5, (200, 100, 255)),
    ("Легендарный клинок", "weapon", "+25 урона", {"damage_bonus": 25}, 2, (255, 200, 50)),
]


def roll_loot():
    """
    Случайный лут с учётом весов.
    Возвращает (Item, цвет редкости).
    """
    total = sum(entry[4] for entry in LOOT_TABLE)
    roll = random.randint(1, total)
    current = 0

    for name, item_type, desc, kwargs, weight, color in LOOT_TABLE:
        current += weight
        if roll <= current:
            return Item(name, item_type, desc, **kwargs), color

    # На всякий случай
    return Item("Зелье лечения", "potion", "+30 HP", heal_amount=30), (200, 200, 200)