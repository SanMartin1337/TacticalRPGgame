"""
Юниты игры (Warrior, Archer, Mage и т.д.)
"""

import pygame
import os
from typing import Tuple, Optional

# Кэш шрифта для "!"
_aggro_font = None

def _get_aggro_font():
    global _aggro_font
    if _aggro_font is None:
        _aggro_font = pygame.font.SysFont("arial", 28, bold=True)
    return _aggro_font

class Unit:
    """
    Базовый класс для всех юнитов.
    """

    def __init__(self, x: int, y: int, name: str, hp: int, attack: int,
                 move_range: int, team: str, unit_type: str = "warrior",
                 color: Tuple[int, int, int] = (150, 150, 150),
                 sprite: Optional[pygame.Surface] = None):
        self.x = x
        self.y = y
        self.name = name
        self.max_hp = hp
        self.hp = hp
        self.attack = attack
        self.move_range = move_range
        self.team = team
        self.unit_type = unit_type
        self.color = color
        self.move_range = move_range
        self.moves_left = move_range
        # Запоминаем "дом" врага — его начальную позицию
        self.home_x = x
        self.home_y = y

        # Дальность атаки зависит от типа юнита
        attack_ranges = {
            "warrior": 1,  # воин бьёт в ближнем бою
            "archer": 3,  # лучник стреляет далеко
            "mage": 2,  # маг бьёт на средней дистанции
        }
        self.attack_range = attack_ranges.get(unit_type, 1)

        # Радиус агрессии: на каком расстоянии враг замечает игрока
        aggro_ranges = {
            "warrior": 2,  # воин замечает только в упор
            "archer": 3,  # лучник зоркий, но не настолько
            "mage": 2,
        }
        self.aggro_range = aggro_ranges.get(unit_type, 2)

        # Заагрен ли враг (заметил ли игрока)
        self.is_aggro = False
        # Состояние юнита (для пошаговой системы)
        self.has_moved = False
        self.has_attacked = False
        self.is_alive = True
        self.hit_flash_timer = 0

        # Готовый спрайт
        self.sprite = sprite
        # Эффекты
        self.hit_flash_timer = 0  # Таймер мигания при получении урона
        # Бонусы от предметов (меч даёт +урон)
        self.attack_bonus = 0
        self.attack_bonus_turns = 0

    def distance_to(self, other: 'Unit') -> int:
        """
        Расстояние до другого юнита в клетках (Манхэттенское).
        Для diagonal movement используем max(|dx|, |dy|) — Chebyshev.
        """
        dx = abs(self.x - other.x)
        dy = abs(self.y - other.y)
        return max(dx, dy)  # Chebyshev distance (можно ходить по диагонали)

    def can_attack(self, target: 'Unit') -> bool:
        """Может ли этот юнит атаковать цель."""
        if not target.is_alive:
            return False
        if target.team == self.team:
            return False
        if self.has_attacked:
            return False
        return self.distance_to(target) <= self.attack_range


    def take_damage(self, damage: int):
        """Нанести урон юниту."""
        self.hp -= damage
        self.hit_flash_timer = 10  # Мигать 10 кадров

        if self.hp <= 0:
            self.hp = 0
            self.is_alive = False
            print(f'💀 {self.name} погиб!')

    def heal(self, amount: int):
        """Полечить юнита."""
        self.hp = min(self.max_hp, self.hp + amount)

    def end_turn(self):
        """Сбросить состояние в начале нового хода."""
        self.has_moved = False
        self.has_attacked = False
        self.moves_left = self.move_range

        # Уменьшаем длительность бонуса атаки
        if self.attack_bonus_turns > 0:
            self.attack_bonus_turns -= 1
            if self.attack_bonus_turns == 0:
                print(f" Бонус атаки {self.name} истёк")
                self.attack_bonus = 0

    def render(self, surface: pygame.Surface, tile_size: int, camera=None):
        """Отрисовка юнита."""
        if not self.is_alive:
            return

        pixel_x = self.x * tile_size
        pixel_y = self.y * tile_size
        # Применяем смещение камеры
        if camera:
            pixel_x, pixel_y = camera.apply(pixel_x, pixel_y)

        # Если есть спрайт — рисуем его
        if self.sprite is not None:
            img = self.sprite
            if self.team == "enemy":
                img = pygame.transform.flip(img, True, False)

            # Если мигаем — рисуем красный оверлей
            if self.hit_flash_timer > 0:
                # Создаём красную полупрозрачную поверхность
                red_overlay = pygame.Surface((tile_size, tile_size), pygame.SRCALPHA)
                red_overlay.fill((255, 0, 0, 128))  # Красный, прозрачность 50%

                # Рисуем спрайт
                surface.blit(img, (pixel_x, pixel_y))
                # Поверх рисуем красный слой
                surface.blit(red_overlay, (pixel_x, pixel_y))

                self.hit_flash_timer -= 1  # Уменьшаем таймер
            else:
                surface.blit(img, (pixel_x, pixel_y))
        else:
            self._render_programmatic(surface, tile_size)

        self._render_hp_bar(surface, pixel_x, pixel_y, tile_size)
        self._render_team_outline(surface, tile_size)

        # Если враг заагрен — рисуем жёлтый "!" над головой
        if self.is_aggro and self.team == "enemy":
            font = _get_aggro_font()
            excl = font.render("!", True, (255, 255, 0))
            surface.blit(excl, (pixel_x + tile_size // 2 - 4, pixel_y - 22))

    def _render_programmatic(self, surface: pygame.Surface, tile_size: int):
        """
        Рисует стилизованную фигурку программно.
        """
        pixel_x = self.x * tile_size
        pixel_y = self.y * tile_size
        center_x = pixel_x + tile_size // 2
        center_y = pixel_y + tile_size // 2

        # Основной цвет зависит от команды
        if self.team == "player":
            body_color = (50, 100, 200)  # Синий для игрока
        else:
            body_color = (180, 50, 50)  # Красный для врага

        if self.unit_type == "warrior":
            self._draw_warrior(surface, center_x, center_y, tile_size, body_color)
        elif self.unit_type == "archer":
            self._draw_archer(surface, center_x, center_y, tile_size, body_color)
        elif self.unit_type == "mage":
            self._draw_mage(surface, center_x, center_y, tile_size, body_color)
        else:
            # По умолчанию просто круг
            pygame.draw.circle(surface, body_color, (center_x, center_y), tile_size // 3)

    def _draw_warrior(self, surface, cx, cy, tile_size, color):
        """
        Рисует воина: тело + меч + щит.
        """
        body_r = tile_size // 3

        # Тело (круг)
        pygame.draw.circle(surface, color, (cx, cy), body_r)

        # Шлем (меньший круг сверху)
        pygame.draw.circle(surface, (100, 100, 100), (cx, cy - body_r + 5), body_r // 2)

        # Меч (прямоугольник справа)
        sword_rect = pygame.Rect(cx + body_r - 2, cy - 5, 4, 25)
        pygame.draw.rect(surface, (200, 200, 200), sword_rect)
        # Рукоятка меча
        pygame.draw.rect(surface, (80, 50, 20), (cx + body_r - 5, cy + 18, 10, 4))

        # Щит (овал слева)
        pygame.draw.ellipse(surface, (150, 80, 30),
                            (cx - body_r - 8, cy - 8, 16, 20))
        pygame.draw.ellipse(surface, (200, 120, 50),
                            (cx - body_r - 5, cy - 4, 10, 12))

    def _draw_archer(self, surface, cx, cy, tile_size, color):
        """
        Рисует лучника: тело + лук.
        """
        body_r = tile_size // 3

        # Тело
        pygame.draw.circle(surface, color, (cx, cy), body_r)

        # Капюшон
        pygame.draw.polygon(surface, (50, 100, 50), [
            (cx - body_r + 3, cy - body_r + 5),
            (cx + body_r - 3, cy - body_r + 5),
            (cx, cy - body_r - 10)
        ])

        # Лук (дуга)
        pygame.draw.arc(surface, (139, 69, 19),
                        (cx + body_r - 5, cy - 15, 20, 30),
                        3.14 / 2, 3 * 3.14 / 2, 3)

        # Стрела
        pygame.draw.line(surface, (150, 150, 150),
                         (cx + body_r + 5, cy), (cx + body_r + 20, cy), 2)
        # Наконечник
        pygame.draw.polygon(surface, (200, 200, 200), [
            (cx + body_r + 20, cy - 3),
            (cx + body_r + 20, cy + 3),
            (cx + body_r + 26, cy)
        ])

    def _draw_mage(self, surface, cx, cy, tile_size, color):
        """
        Рисует мага: тело + шляпа + посох.
        """
        body_r = tile_size // 3

        # Тело
        pygame.draw.circle(surface, color, (cx, cy), body_r)

        # Остроконечная шляпа
        pygame.draw.polygon(surface, (80, 30, 120), [
            (cx - body_r, cy - body_r + 8),
            (cx + body_r, cy - body_r + 8),
            (cx, cy - body_r - 20)
        ])
        # Звезда на шляпе
        pygame.draw.circle(surface, (255, 255, 100), (cx, cy - body_r - 5), 3)

        # Посох
        pygame.draw.line(surface, (100, 60, 30),
                         (cx - body_r - 5, cy - 15),
                         (cx - body_r - 5, cy + 20), 3)
        # Магический шар
        pygame.draw.circle(surface, (150, 100, 255), (cx - body_r - 5, cy - 18), 6)
        pygame.draw.circle(surface, (200, 150, 255), (cx - body_r - 7, cy - 20), 2)

    def _render_team_outline(self, surface, tile_size):
        """
        Рисует контур вокруг юнита цветом команды.
        """
        pixel_x = self.x * tile_size
        pixel_y = self.y * tile_size

        outline_color = (0, 255, 0) if self.team == "player" else (255, 0, 0)
        rect = pygame.Rect(pixel_x + 2, pixel_y + 2, tile_size - 4, tile_size - 4)
        pygame.draw.rect(surface, outline_color, rect, 2)

    def _render_hp_bar(self, surface: pygame.Surface, pixel_x: int,
                       pixel_y: int, tile_size: int):
        """Рисуем полоску HP."""
        bar_width = tile_size - 10
        bar_height = 5
        bar_x = pixel_x + 5
        bar_y = pixel_y + 3

        pygame.draw.rect(surface, (50, 50, 50),
                         (bar_x, bar_y, bar_width, bar_height))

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