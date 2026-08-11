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
    """
    Класс, представляющий одну клетку на поле.
    """
    def __init__(self, x: int, y: int, tile_type: str = "floor"):
        """
        Args:
            x: Координата X клетки (номер колонки)
            y: Координата Y клетки (номер строки)
            tile_type: Тип клетки (floor, water, wall, chest_closed и т.д.)
        """
        self.x = x
        self.y = y
        self.tile_type = tile_type
        self.is_walkable = True
        self.unit = None

        # ✅ Свойства для разных типов тайлов
        self.damage_on_step = 0      # урон при наступании (лава)
        self.is_interactive = False  # можно ли взаимодействовать (сундук, дверь)
        self.is_opened = False       # открыт ли сундук/дверь
        self.loot = None             # что внутри сундука (словарь)

        # Настраиваем свойства в зависимости от типа
        self._setup_properties()

    def _setup_properties(self):
        """Настраивает свойства тайла в зависимости от типа."""
        # Непроходимые тайлы (препятствия)
        if self.tile_type in ["water", "mountain", "wall",
                              "chest_closed", "door_closed"]:
            self.is_walkable = False

        # Опасные тайлы (можно пройти, но получишь урон)
        elif self.tile_type == "lava":
            self.damage_on_step = 15
            self.is_walkable = True

        # Интерактивные объекты
        elif self.tile_type in ["chest_closed", "chest_open",
                                "door_closed", "door_open"]:
            self.is_interactive = True

        # Все остальные (пол, открытый сундук, открытая дверь) — проходимы
        else:
            self.is_walkable = True

    def get_color(self) -> Tuple[int, int, int]:
        """Fallback цвет если спрайт не найден."""
        colors = {
            "floor": (124, 204, 25),
            "floor2": (140, 180, 40),
            "water": (31, 120, 180),
            "mountain": (139, 69, 19),
            "wall": (80, 80, 80),
            "lava": (255, 100, 0),
            "chest_closed": (160, 82, 45),
            "chest_open": (180, 100, 50),
            "door_closed": (101, 67, 33),
            "door_open": (120, 80, 40),
        }
        return colors.get(self.tile_type, (124, 204, 25))

    def get_overlay_color(self) -> Optional[Tuple[int, int, int, int]]:
        """Возвращает цвет оверлея для опасных тайлов (лава светится)."""
        if self.tile_type == "lava":
            return (255, 100, 0, 80)  # оранжевое свечение
        return None


class Board:
    """
    Игровое поле — сетка клеток с юнитами и препятствиями.
    """

    # ✅ Все типы тайлов. Замени номера на те, что выбрал в sprite_viewer!
    TILE_SPRITES = {
        # === ПОЛЫ ===
        "floor": "tile_0049.png",      # основной пол
        "floor2": "tile_0050.png",     # альтернативный пол

        # === ПРЕПЯТСТВИЯ ===
        "water": "tile_0040.png",      # вода (непроходима)
        "mountain": "tile_0014.png",   # горы (непроходимы)
        "wall": "tile_0015.png",       # стены подземелья

        # === ИНТЕРАКТИВНЫЕ ===
        "chest_closed": "tile_0080.png",   # закрытый сундук
        "chest_open": "tile_0081.png",     # открытый сундук
        "door_closed": "tile_0082.png",    # закрытая дверь
        "door_open": "tile_0083.png",      # открытая дверь

        # === ОПАСНЫЕ ===
        "lava": "tile_0041.png",       # лава (наносит урон)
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
        Генерирует карту 32x24 с разнообразными зонами:
        - Стартовая комната (безопасно)
        - Озеро в центре (обход)
        - Горная гряда (препятствие)
        - Лавовая река с мостом (опасно)
        - Лабиринт из стен
        - Сундуки с лутом (4 шт)
        - Двери в ключевых точках
        """
        random.seed(42)  # Фиксируем seed — карта одинаковая при каждом запуске

        # ============================================
        # ЗОНА 1: Стартовая комната (левый верх, безопасно)
        # Координаты: x=0..7, y=0..5
        # ============================================

        # Стены стартовой комнаты (коробка 8x6)
        for x in range(0, 8):
            self.tiles[0][x].tile_type = "wall"
            self.tiles[5][x].tile_type = "wall"

        for y in range(0, 6):
            self.tiles[y][0].tile_type = "wall"
            self.tiles[y][7].tile_type = "wall"

        # Дверь в правой стене (выход из стартовой комнаты)
        self.tiles[3][7].tile_type = "door_closed"

        # ============================================
        # ЗОНА 2: Озеро в центре (большой водоём)
        # Координаты: x=14..18, y=9..13
        # ============================================

        # Основное озеро
        for x in range(14, 19):
            for y in range(9, 14):
                self.tiles[y][x].tile_type = "water"

        # Неровные берега (делаем озеро более естественным)
        extra_water = [(13, 10), (13, 11), (19, 11), (19, 12),
                       (15, 8), (16, 8), (15, 14), (16, 14)]
        for x, y in extra_water:
            if 0 <= x < self.width and 0 <= y < self.height:
                self.tiles[y][x].tile_type = "water"

        # ============================================
        # ЗОНА 3: Горная гряда (правая часть карты)
        # Координаты: x=25..30, y=2..6
        # ============================================

        for x in range(25, 31):
            for y in range(2, 7):
                # Делаем гряду неровной — не все клетки горы
                if random.random() > 0.3:  # 70% клеток — горы
                    self.tiles[y][x].tile_type = "mountain"

        # ============================================
        # ЗОНА 4: Лавовая река (горизонтально через карту)
        # Координаты: x=5..27, y=18..19 (две полосы)
        # ============================================

        # Создаём лавовую реку
        for x in range(5, 28):
            # Прерывистая лава (с дырками для разнообразия)
            if random.random() > 0.1:  # 90% заполнение
                self.tiles[18][x].tile_type = "lava"
                self.tiles[19][x].tile_type = "lava"

        # МОСТ через лаву (проходимая секция)
        for x in range(15, 18):
            for y in range(18, 20):
                self.tiles[y][x].tile_type = "floor"

        # ============================================
        # ЗОНА 5: Лабиринт (правый нижний угол)
        # Координаты: x=22..30, y=12..17
        # ============================================

        # Горизонтальные стены лабиринта
        for x in range(22, 31):
            if x % 2 == 0:  # Через одну клетку
                self.tiles[13][x].tile_type = "wall"
                self.tiles[16][x].tile_type = "wall"

        # Вертикальные стены лабиринта
        for y in range(12, 18):
            if y % 2 == 0:
                self.tiles[y][25].tile_type = "wall"
                self.tiles[y][28].tile_type = "wall"

        # Вход в лабиринт
        self.tiles[13][22].tile_type = "door_closed"

        # ============================================
        # ЗОНА 6: Сундуки с сокровищами (разбросаны по карте)
        # ============================================

        chest_positions = [
            (2, 2),     # В стартовой комнате (стартовый лут)
            (20, 3),    # Вверху справа (за озером)
            (28, 14),   # В лабиринте (трудно добраться)
            (10, 22),   # За лавовой рекой (через мост)
        ]

        for cx, cy in chest_positions:
            if 0 <= cx < self.width and 0 <= cy < self.height:
                self.tiles[cy][cx].tile_type = "chest_closed"
                self.tiles[cy][cx].loot = {
                    "coins": random.randint(30, 80),
                }

        # ============================================
        # ЗОНА 7: Случайное разнообразие полов
        # ============================================

        for y in range(self.height):
            for x in range(self.width):
                if self.tiles[y][x].tile_type == "floor":
                    # 15% клеток — альтернативный пол
                    if random.random() < 0.15:
                        self.tiles[y][x].tile_type = "floor2"

        print(f"✅ Карта сгенерирована: {self.width}x{self.height}")
        print(f"   Сундуков: {len(chest_positions)}")
        print(f"   Озеро в центре, лава внизу, лабиринт справа")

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

        print(f"🪦 {unit.name} удалён с поля")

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

    def render(self, surface: pygame.Surface):
        """Отрисовать поле и всех юнитов."""
        for y in range(self.height):
            for x in range(self.width):
                tile = self.tiles[y][x]
                pixel_x, pixel_y = self.get_pixel_coords(x, y)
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
            unit.render(surface, self.tile_size)