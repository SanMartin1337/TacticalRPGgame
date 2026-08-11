import pygame
from typing import List, Tuple, Optional

class Tile:
    def __init__(self, x: int, y: int, tile_type: str = "grass"):
        """
        x - координата клетки на поле (номер колонки)
        y - координата клетки на поле (номер строки)
        tile_type - тип клетки
        """
        self.x = x
        self.y = y
        self.tile_type = tile_type
        self.is_walkable = True # можно ли ходить по этой клетке
        self.unit = None # юнит стоящий на клетке

        if tile_type == "water":
            self.is_walkable = False
        elif tile_type == "mountain":
            self.is_walkable = False

    def get_color(self) -> Tuple[int, int, int]:
        """
        Дает цвет клетки в зависимости от ее типа
        """

        colors = {
            "grass": (124, 204, 25),
            "water": (31, 120, 180),
            "mountain": (139, 214, 175),
            "sand": (238, 214, 175),
        }
        return colors.get(self.tile_type, (124,204,25))


class Board: # setka kletok
    def __init__(self, width: int = 10, height: int= 10, tile_size: int = 64):
        self.width = width
        self.height = height
        self.tile_size = tile_size

        # sozdaem dvumerniy massiv kletok
        self.tiles: List[List[Tile]] = []
        for y in range(height):
            row = []
            for x in range(width):
                #poumolchaniyi vse kletki grass
                tile = Tile(x, y, "grass")
                row.append(tile)
            self.tiles.append(row)

        # prepyatstviya
        self._setup_terrain()

    def _setup_terrain(self):
        """
        добавляем воду и горы как припятсвие
        """
        # добавление озера
        water_positions = [
            (3,3), (3,4), (4,3), (4,4), (5,3), (5,4)
        ]
        for x,y in water_positions:
            if 0<= x < self.width and 0<= y < self.height:
                self.tiles[y][x].tile_type = "water"
                self.tiles[y][x].is_walkable = False

        # добавление гор
        mountain_positions = [
            (7,7), (7,8), (8,7), (8,8)
        ]
        for x,y in mountain_positions:
            if 0<= x < self.width and 0<= y < self.height:
                self.tiles[y][x].tile_type = "mountain"
                self.tiles[y][x].is_walkable = False

    def get_tile(self, x: int, y: int) -> Optional[Tile]:
        if 0<= x < self.width and 0<= y < self.height:
            return self.tiles[y][x]
        return None

    def get_pixel_coords(self, x: int, y: int) -> Tuple[int, int]:
        # преобразовать клекти в пискельные координаты
        pixel_x = x * self.tile_size
        pixel_y = y * self.tile_size
        return pixel_x, pixel_y
        # возвращаем координаты

    def get_tile_from_pixel_coords(self, pixel_x: int, pixel_y: int) -> Optional[Tile]:
        # определение клетки по координатам клика
        tile_x = pixel_x // self.tile_size
        tile_y = pixel_y // self.tile_size

        return self.get_tile(tile_x, tile_y)

    def render(self, surface: pygame.Surface):
        # отрисовываем поле в игре
        for y in range(self.height):
            for x in range(self.width):
                tile = self.tiles[y][x]

                # получаем координаты
                pixel_x, pixel_y = self.get_pixel_coords(x, y)

                # рисуем клетку
                rect = pygame.Rect(pixel_x, pixel_y, self.tile_size, self.tile_size)

                # ✅ ДОБАВЬ ЭТУ СТРОКУ - заливаем клетку цветом
                pygame.draw.rect(surface, tile.get_color(), rect)

                # рисуем рамку для клетки
                pygame.draw.rect(surface, (0, 0, 0), rect, 1)