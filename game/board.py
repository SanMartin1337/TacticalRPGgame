"""
Игровое поле (Board).
Здесь хранится сетка клеток, юниты и логика отрисовки.
"""

import pygame
from typing import List, Tuple, Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from game.units import Unit


class Tile:
    """
    Класс, представляющий одну клетку на поле.
    """
    def __init__(self, x: int, y: int, tile_type: str = "grass"):
        self.x = x
        self.y = y
        self.tile_type = tile_type
        self.is_walkable = True
        self.unit = None

        if tile_type == "water":
            self.is_walkable = False
        elif tile_type == "mountain":
            self.is_walkable = False

    def get_color(self) -> Tuple[int, int, int]:
        """Возвращает цвет клетки в зависимости от её типа."""
        colors = {
            "grass": (124, 204, 25),
            "water": (31, 120, 180),
            "mountain": (139, 69, 19),
            "sand": (238, 214, 175),
        }
        return colors.get(self.tile_type, (124, 204, 25))


class Board:
    # Сюда впиши номера спрайтов, которые выбрал в просмотрщике!
    TILE_SPRITES = {
        "grass": "tile_0049.png",     # пол/трава
        "water": "tile_0040.png",     # вода
        "mountain": "tile_0014.png",  # стена/горы
    }

    def __init__(self, width: int = 16, height: int = 12, tile_size: int = 64,
                 sprite_loader=None):
        self.width = width
        self.height = height
        self.tile_size = tile_size
        self.sprite_loader = sprite_loader   #  загрузчик спрайтов

        self.hovered_tile = None
        self.selected_tile = None
        self.units: List['Unit'] = []

        self.tiles: List[List[Tile]] = []
        for y in range(height):
            row = []
            for x in range(width):
                row.append(Tile(x, y, "grass"))
            self.tiles.append(row)

        self._setup_terrain()

    def _setup_terrain(self):
        """Ландшафт для большой карты 16x12."""
        water_positions = [(6, 4), (7, 4), (8, 4), (6, 5), (7, 5), (8, 5)]
        for x, y in water_positions:
            if 0 <= x < self.width and 0 <= y < self.height:
                self.tiles[y][x].tile_type = "water"
                self.tiles[y][x].is_walkable = False

        mountain_positions = [(12, 8), (13, 8), (12, 9), (13, 9)]
        for x, y in mountain_positions:
            if 0 <= x < self.width and 0 <= y < self.height:
                self.tiles[y][x].tile_type = "mountain"
                self.tiles[y][x].is_walkable = False

    # ========== МЕТОДЫ ДЛЯ РАБОТЫ С КЛЕТКАМИ ==========

    def get_tile(self, x: int, y: int) -> Optional[Tile]:
        """Получить клетку по координатам."""
        if 0 <= x < self.width and 0 <= y < self.height:
            return self.tiles[y][x]
        return None

    def get_pixel_coords(self, x: int, y: int) -> Tuple[int, int]:
        """Координаты клетки -> пиксели."""
        return x * self.tile_size, y * self.tile_size

    def get_tile_from_pixel_coords(self, pixel_x: int, pixel_y: int) -> Optional[Tile]:
        """Пиксели -> клетка."""
        tile_x = pixel_x // self.tile_size
        tile_y = pixel_y // self.tile_size
        return self.get_tile(tile_x, tile_y)

    def set_hover(self, tile: Optional[Tile]):
        """ Установить клетку под курсором."""
        self.hovered_tile = tile

    def select_tile(self, tile: Optional[Tile]):
        """ Выделить клетку кликом."""
        self.selected_tile = tile

    # ========== МЕТОДЫ ДЛЯ РАБОТЫ С ЮНИТАМИ ==========

    def add_unit(self, unit: 'Unit'):
        """ Добавить юнита на поле."""
        self.units.append(unit)
        tile = self.get_tile(unit.x, unit.y)
        if tile:
            tile.unit = unit

    def get_unit_at(self, x: int, y: int) -> Optional['Unit']:
        """Получить юнита на указанной клетке."""
        for unit in self.units:
            if unit.x == x and unit.y == y and unit.is_alive:
                return unit
        return None

    def can_move_to(self, x: int, y: int, unit: 'Unit') -> bool:
        """Проверить, может ли юнит пойти на клетку."""
        tile = self.get_tile(x, y)
        if not tile or not tile.is_walkable:
            return False
        if self.get_unit_at(x, y):
            return False
        return True

    def move_unit(self, unit: 'Unit', new_x: int, new_y: int):
        """Переместить юнита."""
        old_tile = self.get_tile(unit.x, unit.y)
        if old_tile:
            old_tile.unit = None

        unit.x = new_x
        unit.y = new_y

        new_tile = self.get_tile(new_x, new_y)
        if new_tile:
            new_tile.unit = unit

        print(f"🚶 {unit.name} переместился на ({new_x}, {new_y})")

    def get_attack_targets(self, unit: 'Unit') -> List['Unit']:
        """
        Найти всех врагов в радиусе атаки юнита.
        """
        targets = []
        for other_unit in self.units:
            if other_unit == unit:
                continue
            if unit.can_attack(other_unit):
                targets.append(other_unit)
        return targets

    def find_path_step(self, start_x: int, start_y: int,
                       target_x: int, target_y: int, unit: 'Unit') -> Optional[Tuple[int, int]]:
        """
        Найти следующий шаг на пути к цели.
        Возвращает (x, y) следующей клетки или None если пути нет.
        Использует жадный алгоритм — идёт в направлении цели.
        """
        best_step = None
        best_distance = float('inf')

        # Проверяем все 8 направлений (включая диагонали)
        directions = [
            (0, -1), (0, 1), (-1, 0), (1, 0),  # 4 основных
            (-1, -1), (-1, 1), (1, -1), (1, 1)  # 4 диагонали
        ]

        for dx, dy in directions:
            new_x = start_x + dx
            new_y = start_y + dy

            # Проверяем, можно ли пойти
            if not self.can_move_to(new_x, new_y, unit):
                continue

            # Расстояние до цели с этой клетки
            distance = max(abs(new_x - target_x), abs(new_y - target_y))

            # Выбираем клетку, которая ближе всего к цели
            if distance < best_distance:
                best_distance = distance
                best_step = (new_x, new_y)

        return best_step

    def remove_unit(self, unit: 'Unit'):
        """
        Удалить юнита с поля (когда он умер).
        """
        tile = self.get_tile(unit.x, unit.y)
        if tile:
            tile.unit = None

            # Удаляем из списка юнитов
        if unit in self.units:
            self.units.remove(unit)

        print(f"🪦 {unit.name} удалён с поля")

    # ========== ОТРИСОВКА ==========

    def render(self, surface: pygame.Surface):
        """Отрисовать поле и всех юнитов."""
        for y in range(self.height):
            for x in range(self.width):
                tile = self.tiles[y][x]
                pixel_x, pixel_y = self.get_pixel_coords(x, y)
                rect = pygame.Rect(pixel_x, pixel_y, self.tile_size, self.tile_size)

                #  Пытаемся нарисовать спрайт клетки
                sprite = None
                if self.sprite_loader:
                    sprite_name = self.TILE_SPRITES.get(tile.tile_type, "")
                    sprite = self.sprite_loader.get(sprite_name)

                if sprite:
                    surface.blit(sprite, (pixel_x, pixel_y))
                else:
                    pygame.draw.rect(surface, tile.get_color(), rect)

                if tile == self.selected_tile:
                    pygame.draw.rect(surface, (255, 255, 0), rect, 4)
                elif tile == self.hovered_tile:
                    highlight = pygame.Surface((self.tile_size, self.tile_size), pygame.SRCALPHA)
                    highlight.fill((255, 255, 255, 80))
                    surface.blit(highlight, (pixel_x, pixel_y))

                pygame.draw.rect(surface, (0, 0, 0), rect, 1)

        for unit in self.units:
            unit.render(surface, self.tile_size)