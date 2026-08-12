"""
Игровое поле (Board).
Здесь хранится сетка клеток, юниты и логика отрисовки.
"""

import pygame
import random
from typing import List, Tuple, Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from game.units import Unit


class Tile:
    def __init__(self, x: int, y: int, tile_type: str = "floor1"):
        self.x = x
        self.y = y
        self.tile_type = tile_type
        self.is_walkable = True
        self.unit = None

        # ✅ Свойства для разных типов
        self.damage_on_step = 0
        self.is_interactive = False  # можно взаимодействовать (сундук, дверь)
        self.is_opened = False  # открыт ли сундук/дверь
        self.loot = None  # что внутри сундука

        # Настраиваем свойства в зависимости от типа
        self._setup_properties()

    def _setup_properties(self):
        """Настраивает свойства тайла в зависимости от типа."""
        # Непроходимые тайлы
        if self.tile_type in ["wall", "wall_corner", "water", "pit",
                              "chest_closed", "door_closed", "pillar", "barrel"]:
            self.is_walkable = False

        # Опасные тайлы (проходимые но наносят урон)
        elif self.tile_type == "lava":
            self.damage_on_step = 15
            self.is_walkable = True

        # Интерактивные тайлы
        elif self.tile_type in ["chest_closed", "chest_open", "door_closed", "door_open"]:
            self.is_interactive = True

        # Проходимые декорации
        elif self.tile_type in ["torch", "bones"]:
            self.is_walkable = True

    def get_color(self) -> Tuple[int, int, int]:
        """Fallback цвет если спрайт не найден."""
        colors = {
            "floor1": (124, 204, 25),
            "floor2": (140, 180, 40),
            "floor3": (100, 160, 20),
            "wall": (80, 80, 80),
            "wall_corner": (100, 100, 100),
            "water": (31, 120, 180),
            "lava": (255, 100, 0),
            "pit": (40, 40, 40),
            "torch": (255, 200, 100),
            "pillar": (150, 150, 150),
            "bones": (220, 220, 200),
            "barrel": (139, 90, 43),
            "chest_closed": (160, 82, 45),
            "chest_open": (180, 100, 50),
            "door_closed": (101, 67, 33),
            "door_open": (120, 80, 40),
            "case": (255, 215, 0),
        }
        return colors.get(self.tile_type, (124, 204, 25))

    def get_overlay_color(self) -> Optional[Tuple[int, int, int, int]]:
        """Оверлей для опасных тайлов."""
        if self.tile_type == "lava":
            return (255, 100, 0, 100)
        return None


class Board:
    #  Все типы тайлов из пака Kenney
    TILE_SPRITES = {
        # Полы (разные варианты для разнообразия)
        "floor1": "tile_0049.png",
        "floor2": "tile_0050.png",
        "floor3": "tile_0051.png",

        # Препятствия
        "wall": "tile_0014.png",
        "wall_corner": "tile_0015.png",

        # Опасные зоны
        "water": "tile_0040.png",
        "lava": "tile_0041.png",
        "pit": "tile_0042.png",  # яма

        # Декорации (проходимые но красивые)
        "torch": "tile_0060.png",
        "pillar": "tile_0061.png",
        "bones": "tile_0062.png",
        "barrel": "tile_0063.png",

        # Интерактивные объекты
        "chest_closed": "tile_0080.png",
        "chest_open": "tile_0081.png",
        "door_closed": "tile_0082.png",
        "door_open": "tile_0083.png",
        "case": "tile_0100.png",
    }

    def __init__(self, width: int = 32, height: int = 24, tile_size: int = 64,
                 sprite_loader=None):
        """
        Args:
            width: Ширина поля в клетках
            height: Высота поля в клетках
            tile_size: Размер одной клетки в пикселях
            sprite_loader: Загрузчик спрайтов (SpriteLoader)
        """
        self.width = width
        self.height = height
        self.tile_size = tile_size
        self.sprite_loader = sprite_loader

        # Состояния выделения
        self.hovered_tile = None
        self.selected_tile = None

        # Список всех юнитов на поле
        self.units: List['Unit'] = []

        # ✅ ВСЕ КЛЕТКИ ПО УМОЛЧАНИЮ — ПОЛ
        self.tiles: List[List[Tile]] = []
        for y in range(height):
            row = []
            for x in range(width):
                row.append(Tile(x, y, "floor"))
            self.tiles.append(row)

        # Поверх пола расставляем препятствия
        self._setup_terrain()

    def _setup_terrain(self):
        """
        Генерирует большую карту 32x24 с разнообразными зонами.
        """
        import random
        random.seed(42)

        # === ЗОНА 1: Стартовая комната (левый верх) ===
        # Стены комнаты
        for x in range(0, 8):
            self.tiles[0][x].tile_type = "wall"
            self.tiles[0][x].is_walkable = False
            self.tiles[5][x].tile_type = "wall"
            self.tiles[5][x].is_walkable = False

        for y in range(0, 6):
            self.tiles[y][0].tile_type = "wall"
            self.tiles[y][0].is_walkable = False
            self.tiles[y][7].tile_type = "wall"
            self.tiles[y][7].is_walkable = False

        # Дверь из стартовой комнаты
        self.tiles[3][7].tile_type = "door_closed"
        self.tiles[3][7].is_walkable = False
        self.tiles[3][7].is_interactive = True

        # Факелы в стартовой комнате
        self.tiles[1][1].tile_type = "torch"
        self.tiles[4][6].tile_type = "torch"

        # === ЗОНА 2: Коридор с ловушками ===
        # Лава в коридоре
        for x in range(10, 15):
            self.tiles[3][x].tile_type = "lava"
            self.tiles[3][x].damage_on_step = 15

        # Кости на полу
        self.tiles[3][9].tile_type = "bones"
        self.tiles[3][16].tile_type = "bones"

        # === ЗОНА 3: Большое озеро (центр) ===
        for x in range(16, 24):
            for y in range(8, 14):
                if 0 <= x < self.width and 0 <= y < self.height:
                    # Делаем берег неровным
                    if random.random() > 0.2:
                        self.tiles[y][x].tile_type = "water"
                        self.tiles[y][x].is_walkable = False

        # Колонны вокруг озера
        pillar_positions = [(15, 8), (15, 13), (24, 8), (24, 13)]
        for px, py in pillar_positions:
            if 0 <= px < self.width and 0 <= py < self.height:
                self.tiles[py][px].tile_type = "pillar"
                self.tiles[py][px].is_walkable = False

        # === ЗОНА 4: Сокровищница (правый верх) ===
        # Стены сокровищницы
        for x in range(26, 32):
            self.tiles[2][x].tile_type = "wall"
            self.tiles[2][x].is_walkable = False
            self.tiles[7][x].tile_type = "wall"
            self.tiles[7][x].is_walkable = False

        for y in range(2, 8):
            self.tiles[y][26].tile_type = "wall"
            self.tiles[y][26].is_walkable = False
            self.tiles[y][31].tile_type = "wall"
            self.tiles[y][31].is_walkable = False

        # Дверь в сокровищницу
        self.tiles[5][26].tile_type = "door_closed"
        self.tiles[5][26].is_walkable = False
        self.tiles[5][26].is_interactive = True

        case_positions = [(5, 8), (20, 4), (27, 18), (10, 16)]
        for cx, cy in case_positions:
            if 0 <= cx < self.width and 0 <= cy < self.height:
                self.tiles[cy][cx].tile_type = "case"
                self.tiles[cy][cx].is_walkable = False

        # Сундуки с сокровищами
        chest_positions = [(27, 3), (29, 3), (28, 6), (30, 6)]
        for cx, cy in chest_positions:
            if 0 <= cx < self.width and 0 <= cy < self.height:
                self.tiles[cy][cx].tile_type = "chest_closed"
                self.tiles[cy][cx].is_walkable = False
                self.tiles[cy][cx].is_interactive = True
                self.tiles[cy][cx].loot = {"coins": 50, "item": "potion"}

        # === ЗОНА 5: Лавовая река (низ) ===
        for x in range(5, 27):
            for y in range(18, 21):
                if 0 <= x < self.width and 0 <= y < self.height:
                    self.tiles[y][x].tile_type = "lava"
                    self.tiles[y][x].damage_on_step = 15

        # Мост через лаву
        for x in range(14, 18):
            for y in range(18, 21):
                if 0 <= x < self.width and 0 <= y < self.height:
                    self.tiles[y][x].tile_type = "floor1"
                    self.tiles[y][x].damage_on_step = 0

        # === ЗОНА 6: Лабиринт (левый низ) ===
        # Вертикальные стены
        for y in range(12, 22):
            if y % 2 == 0:
                for x in range(2, 10):
                    if x % 3 == 0:
                        self.tiles[y][x].tile_type = "wall"
                        self.tiles[y][x].is_walkable = False

        # Горизонтальные стены
        for x in range(2, 10):
            if x % 2 == 0:
                for y in range(13, 21):
                    if y % 4 == 0:
                        self.tiles[y][x].tile_type = "wall"
                        self.tiles[y][x].is_walkable = False

        # Бочки в лабиринте
        barrel_positions = [(3, 13), (7, 15), (5, 19), (8, 17)]
        for bx, by in barrel_positions:
            if 0 <= bx < self.width and 0 <= by < self.height:
                self.tiles[by][bx].tile_type = "barrel"
                self.tiles[by][bx].is_walkable = False

        # === РАЗНООБРАЗИЕ ПОЛОВ ===
        # Случайно меняем типы полов для визуального разнообразия
        for y in range(self.height):
            for x in range(self.width):
                if self.tiles[y][x].tile_type == "floor1":
                    if random.random() < 0.3:
                        self.tiles[y][x].tile_type = random.choice(["floor1", "floor2", "floor3"])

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
        """Установить клетку под курсором."""
        self.hovered_tile = tile

    def select_tile(self, tile: Optional[Tile]):
        """Выделить клетку кликом."""
        self.selected_tile = tile

    # ========== МЕТОДЫ ДЛЯ РАБОТЫ С ЮНИТАМИ ==========

    def add_unit(self, unit: 'Unit'):
        """Добавить юнита на поле."""
        self.units.append(unit)
        tile = self.get_tile(unit.x, unit.y)
        if tile:
            tile.unit = unit

    def remove_unit(self, unit: 'Unit'):
        """Удалить юнита с поля (когда он умер)."""
        tile = self.get_tile(unit.x, unit.y)
        if tile:
            tile.unit = None

        if unit in self.units:
            self.units.remove(unit)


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


    def get_attack_targets(self, unit: 'Unit') -> List['Unit']:
        """Найти всех врагов в радиусе атаки юнита."""
        targets = []
        for other_unit in self.units:
            if other_unit == unit:
                continue
            if unit.can_attack(other_unit):
                targets.append(other_unit)
        return targets

    def get_adjacent_enemies(self, unit: 'Unit') -> List['Unit']:
        """Найти всех врагов на соседних клетках (4 направления)."""
        enemies = []
        directions = [(0, -1), (0, 1), (-1, 0), (1, 0)]

        for dx, dy in directions:
            target_x = unit.x + dx
            target_y = unit.y + dy
            target_unit = self.get_unit_at(target_x, target_y)

            if target_unit and target_unit.team != unit.team:
                enemies.append(target_unit)

        return enemies

    def find_path_step(self, start_x: int, start_y: int,
                       target_x: int, target_y: int, unit: 'Unit') -> Optional[Tuple[int, int]]:
        """
        Найти следующий шаг на пути к цели.
        Использует жадный алгоритм — идёт в направлении цели.
        """
        best_step = None
        best_distance = float('inf')

        # Проверяем все 8 направлений (включая диагонали)
        directions = [
            (0, -1), (0, 1), (-1, 0), (1, 0),   # 4 основных
            (-1, -1), (-1, 1), (1, -1), (1, 1)   # 4 диагонали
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

    # ========== ОТРИСОВКА ==========

    def render(self, surface: pygame.Surface, camera=None):
        """Отрисовать поле и всех юнитов."""
        for y in range(self.height):
            for x in range(self.width):
                tile = self.tiles[y][x]
                pixel_x, pixel_y = self.get_pixel_coords(x, y)
                # Применяем смещение камеры если она передана
                if camera:
                    pixel_x, pixel_y = camera.apply(pixel_x, pixel_y)
                rect = pygame.Rect(pixel_x, pixel_y, self.tile_size, self.tile_size)

                # 1. Пытаемся нарисовать спрайт клетки
                sprite = None
                if self.sprite_loader:
                    sprite_name = self.TILE_SPRITES.get(tile.tile_type, "")
                    sprite = self.sprite_loader.get(sprite_name)

                if sprite:
                    surface.blit(sprite, (pixel_x, pixel_y))
                else:
                    # Если спрайт не найден — fallback цвет
                    pygame.draw.rect(surface, tile.get_color(), rect)

                # 2. Оверлей для опасных тайлов (лава светится)
                overlay = tile.get_overlay_color()
                if overlay:
                    overlay_surface = pygame.Surface(
                        (self.tile_size, self.tile_size),
                        pygame.SRCALPHA
                    )
                    overlay_surface.fill(overlay)
                    surface.blit(overlay_surface, (pixel_x, pixel_y))

                # 3. Подсветка выделенной клетки
                if tile == self.selected_tile:
                    pygame.draw.rect(surface, (255, 255, 0), rect, 4)
                # 4. Подсветка под курсором
                elif tile == self.hovered_tile:
                    highlight = pygame.Surface(
                        (self.tile_size, self.tile_size),
                        pygame.SRCALPHA
                    )
                    highlight.fill((255, 255, 255, 80))
                    surface.blit(highlight, (pixel_x, pixel_y))

                # 5. Тонкая сетка
                pygame.draw.rect(surface, (0, 0, 0), rect, 1)

        # 6. Рисуем всех юнитов поверх
        for unit in self.units:
            unit.render(surface, self.tile_size, camera)