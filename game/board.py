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
    # ✅ Сюда впиши номера спрайтов, которые выбрал в просмотрщике!
    TILE_SPRITES = {
        "grass": "tile_0049.png",  # пол/трава
        "water": "tile_0040.png",  # вода
        "mountain": "tile_0014.png",  # стена/горы
    }

    def __init__(self, width: int = 16, height: int = 12, tile_size: int = 64,
                 sprite_loader=None):
        self.width = width
        self.height = height
        self.tile_size = tile_size
        self.sprite_loader = sprite_loader  # ✅ загрузчик спрайтов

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

    # ... (get_tile, get_pixel_coords, get_tile_from_pixel_coords,
    #      set_hover, select_tile, add_unit, get_unit_at,
    #      can_move_to, move_unit — остаются БЕЗ ИЗМЕНЕНИЙ) ...

    def render(self, surface: pygame.Surface):
        for y in range(self.height):
            for x in range(self.width):
                tile = self.tiles[y][x]
                pixel_x, pixel_y = self.get_pixel_coords(x, y)
                rect = pygame.Rect(pixel_x, pixel_y, self.tile_size, self.tile_size)

                # ✅ Пытаемся нарисовать спрайт клетки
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