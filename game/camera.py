"""
Камера игры. Следует за игроком и применяет смещение при отрисовке.
"""


class Camera:
    """
    Камера следует за целевым юнитом (обычно игроком).
    Применяет смещение (offset) ко всем координатам при отрисовке.
    """
    def __init__(self, width: int, height: int):
        """
        Args:
            width: Ширина карты в пикселях
            height: Высота карты в пикселях
        """
        self.width = width
        self.height = height
        self.offset_x = 0
        self.offset_y = 0

    def update(self, target, screen_width: int, screen_height: int):
        """
        Обновляет позицию камеры, чтобы target был в центре экрана.

        Args:
            target: Объект с атрибутами x, y (в клетках)
            screen_width: Ширина экрана в пикселях
            screen_height: Высота экрана в пикселях
        """
        tile_size = 64  # Размер клетки

        # Целевая позиция - центр target на экране
        target_x = target.x * tile_size + tile_size // 2
        target_y = target.y * tile_size + tile_size // 2

        # Смещение чтобы target был в центре
        self.offset_x = screen_width // 2 - target_x
        self.offset_y = screen_height // 2 - target_y

        # Ограничиваем камеру границами карты
        self.offset_x = min(0, self.offset_x)  # Не показываем пустоту слева
        self.offset_y = min(0, self.offset_y)  # Не показываем пустоту сверху
        self.offset_x = max(-(self.width - screen_width), self.offset_x)  # Не показываем пустоту справа
        self.offset_y = max(-(self.height - screen_height), self.offset_y)  # Не показываем пустоту снизу

    def apply(self, x: int, y: int) -> tuple:
        """
        Применяет смещение камеры к координатам.

        Args:
            x, y: Исходные координаты

        Returns:
            (x + offset_x, y + offset_y) - координаты с учётом камеры
        """
        return x + self.offset_x, y + self.offset_y