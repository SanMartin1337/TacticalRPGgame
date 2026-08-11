"""
Инвентарь игрока — слоты, предметы, монеты.
"""

import pygame
from typing import List, Optional


class Item:
    """
    Предмет в инвентаре.
    """

    def __init__(self, name: str, item_type: str, description: str,
                 damage_bonus: int = 0, heal_amount: int = 0,
                 sprite: Optional[pygame.Surface] = None):
        """
        Args:
            name: Название предмета
            item_type: "weapon" (оружие), "potion" (зелье), "misc" (прочее)
            description: Описание
            damage_bonus: Бонус к урону (для оружия)
            heal_amount: Лечение (для зелий)
            sprite: Картинка предмета
        """
        self.name = name
        self.item_type = item_type
        self.description = description
        self.damage_bonus = damage_bonus
        self.heal_amount = heal_amount
        self.sprite = sprite
        self.count = 1


class Inventory:
    """
    Инвентарь игрока с 9 слотами.
    """

    def __init__(self, slots_count: int = 9):
        self.slots: List[Optional[Item]] = [None] * slots_count
        self.selected_slot = 0
        self.coins = 0

    def add_item(self, item: Item) -> bool:
        """Добавить предмет. Складывает одинаковые."""
        # Стакать одинаковые
        for slot_item in self.slots:
            if slot_item and slot_item.name == item.name:
                slot_item.count += item.count
                print(f" {item.name} добавлен (всего: {slot_item.count})")
                return True

        # Свободный слот
        for i, slot_item in enumerate(self.slots):
            if slot_item is None:
                self.slots[i] = item
                print(f" {item.name} добавлен в слот {i + 1}")
                return True

        print(" Инвентарь полон!")
        return False

    def add_coins(self, amount: int):
        """Добавить монеты."""
        self.coins += amount
        print(f" Получено {amount} монет (всего: {self.coins})")

    def use_selected(self, player, combat, board):
        """
        Использовать выбранный предмет.
        """
        item = self.slots[self.selected_slot]
        if item is None:
            print("❌ Слот пуст!")
            return

        if item.item_type == "potion":
            player.heal(item.heal_amount)
            print(f"💊 Использовано {item.name}: +{item.heal_amount} HP")
            combat.add_heal_text(
                player.x * board.tile_size,
                player.y * board.tile_size,
                item.heal_amount
            )
            item.count -= 1
            if item.count <= 0:
                self.slots[self.selected_slot] = None

        elif item.item_type == "weapon":
            # Бонус к атаке на 3 хода
            player.attack_bonus = item.damage_bonus
            player.attack_bonus_turns = 3
            print(f"⚔️ Экипирован {item.name}: +{item.damage_bonus} урона на 3 хода")

    def render(self, surface: pygame.Surface, screen_width: int, screen_height: int):
        """
        Отрисовать панель инвентаря снизу.
        """
        slot_size = 64
        padding = 4
        total_width = len(self.slots) * (slot_size + padding) + padding
        start_x = (screen_width - total_width) // 2
        start_y = screen_height - slot_size - 20

        # Фон панели
        panel_rect = pygame.Rect(start_x - 10, start_y - 10,
                                 total_width + 20, slot_size + 20)
        pygame.draw.rect(surface, (30, 30, 30, 200), panel_rect)
        pygame.draw.rect(surface, (80, 80, 80), panel_rect, 2)

        font = pygame.font.SysFont("arial", 18, bold=True)

        for i, item in enumerate(self.slots):
            x = start_x + padding + i * (slot_size + padding)
            y = start_y

            slot_rect = pygame.Rect(x, y, slot_size, slot_size)

            # Выбранный слот — жёлтая рамка
            if i == self.selected_slot:
                pygame.draw.rect(surface, (60, 60, 60), slot_rect)
                pygame.draw.rect(surface, (255, 255, 100), slot_rect, 3)
            else:
                pygame.draw.rect(surface, (60, 60, 60), slot_rect)
                pygame.draw.rect(surface, (120, 120, 120), slot_rect, 1)

            if item:
                if item.sprite:
                    # Масштабируем под слот
                    scaled = pygame.transform.scale(item.sprite,
                                                    (slot_size - 16, slot_size - 16))
                    surface.blit(scaled, (x + 8, y + 8))
                else:
                    # Цветной кружок
                    colors = {
                        "weapon": (200, 200, 200),
                        "potion": (255, 100, 100),
                        "misc": (150, 150, 255),
                    }
                    pygame.draw.circle(surface, colors.get(item.item_type, (200, 200, 200)),
                                       (x + slot_size // 2, y + slot_size // 2),
                                       slot_size // 3)

                # Количество (если > 1)
                if item.count > 1:
                    count_text = font.render(str(item.count), True, (255, 255, 255))
                    surface.blit(count_text, (x + slot_size - 22, y + slot_size - 22))

            # Номер слота
            num_text = font.render(str(i + 1), True, (200, 200, 200))
            surface.blit(num_text, (x + 4, y + 2))

        # Монеты справа
        coins_text = font.render(f"💰 {self.coins}", True, (255, 215, 0))
        surface.blit(coins_text, (start_x + total_width + 30, start_y + slot_size // 2 - 10))