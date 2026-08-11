"""
Камера — следует за игроком и скроллит большую карту.
"""
import pygame


class Camera:
    def __init__(self, screen_width: int, screen_height: int,
                 map_pixel_width: int, map_pixel_height: int):
        """
        Args:
            screen_width/height: размер окна
            map_pixel_width/height: размер карты в пикселях (32*64, 24*64)
        """
        self.offset_x = 0
        self.offset_y = 0
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.map_width = map_pixel_width
        self.map_height = map_pixel_height

    def update(self, target_x: int, target_y: int):
        """
        Центрирует камеру на цели (игроке).
        target_x/y — пиксельные координаты цели в мире.
        """
        # Хотим, чтобы цель была в центре экрана
        self.offset_x = target_x - self.screen_width // 2
        self.offset_y = target_y - self.screen_height // 2

        # Не даём камере выйти за границы карты
        self.offset_x = max(0, min(self.offset_x, self.map_width - self.screen_width))
        self.offset_y = max(0, min(self.offset_y, self.map_height - self.screen_height))

    def apply(self, x: int, y: int):
        """Мировые координаты -> экранные."""
        return (x - self.offset_x, y - self.offset_y)

    def screen_to_world(self, x: int, y: int):
        """Экранные координаты -> мировые (для кликов мыши)."""
        return (x + self.offset_x, y + self.offset_y)