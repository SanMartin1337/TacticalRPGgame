import pygame
from typing import Tuple


class Unit:
    """
    Базовый класс для всех юнитов
    """

    def __init__(self, x: int, y: int, name: str, hp: int, attack: int,
                 move_range: int, team: str, color: Tuple[int, int, int]):
        self.x = x
        self.y = y
        self.name = name
        self.max_hp = hp
        self.hp = hp
        self.attack = attack
        self.move_range = move_range
        self.team = team
        self.color = color

        # Состояние юнита
        self.has_moved = False
        self.has_attacked = False
        self.is_alive = True


    def take_damage(self, damage: int):
        """
        Нанести урон HP. Если HP <= 0 юнит умирает.
        """
        self.hp -= damage
        if self.hp <= 0:
            self.hp = 0
            self.is_alive = False
            print(f'💀 {self.name} погиб!')

    def heal(self, amount: int):
        """
        Полечить юнита.
        """
        self.hp = min(self.max_hp, self.hp + amount)

    def end_turn(self):
        """
        Сбросить состояние в начале нового хода.
        """
        self.has_moved = False
        self.has_attacked = False

    def render(self, surface: pygame.Surface, tile_size: int):
        """
        Отрисовка юнита на поле.
        """
        if not self.is_alive:
            return

        pixel_x = self.x * tile_size
        pixel_y = self.y * tile_size

        margin = 8
        center_x = pixel_x + tile_size // 2
        center_y = pixel_y + tile_size // 2
        radius = (tile_size - margin * 2) // 2

        # Основной круг
        pygame.draw.circle(surface, self.color, (center_x, center_y), radius)

        # Контур (ИСПРАВЛЕНО: draw.circle вместо draw.rect)
        outline_color = (0, 255, 0) if self.team == "player" else (255, 0, 0)
        pygame.draw.circle(surface, outline_color, (center_x, center_y), radius, 3)

        # Полоска HP
        self._render_hp_bar(surface, pixel_x, pixel_y, tile_size)

    def _render_hp_bar(self, surface: pygame.Surface, pixel_x: int,
                       pixel_y: int, tile_size: int):
        """
        Рисуем полоску HP над юнитом.
        """
        bar_width = tile_size - 10
        bar_height = 5
        bar_x = pixel_x + 5
        bar_y = pixel_y + 3

        # Фон (серый)
        pygame.draw.rect(surface, (50, 50, 50),
                         (bar_x, bar_y, bar_width, bar_height))

        # Заполнение
        hp_ratio = self.hp / self.max_hp
        fill_width = int(bar_width * hp_ratio)

        if hp_ratio > 0.6:
            hp_color = (0, 255, 0)
        elif hp_ratio > 0.3:
            hp_color = (255, 255, 0)
        else:
            hp_color = (255, 0, 0)

        pygame.draw.rect(surface, hp_color,
                         (bar_x, bar_y, fill_width, bar_height))