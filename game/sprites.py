"""
Загрузчик спрайтов с кэшированием.
"""
import os
import sys
import pygame


def get_base_dir():
    """
    Возвращает корень проекта.
    В режиме exe (PyInstaller) - временная папка sys._MEIPASS.
    """
    if getattr(sys, "frozen", False):
        return sys._MEIPASS
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class SpriteLoader:
    def __init__(self, scale: int = 4):
        self.tiles_dir = os.path.join(get_base_dir(), "assets", "tiny-dungeon", "Tiles")
        self.scale = scale
        self.cache = {}

    def get(self, filename: str):
        """
        Возвращает увеличенный спрайт по имени файла.
        Если файла нет - возвращает None.
        """
        if not filename:
            return None

        if filename in self.cache:
            return self.cache[filename]

        path = os.path.join(self.tiles_dir, filename)
        if not os.path.exists(path):
            self.cache[filename] = None
            return None

        img = pygame.image.load(path).convert_alpha()
        img = pygame.transform.scale(img, (16 * self.scale, 16 * self.scale))

        self.cache[filename] = img
        return img