"""
Загрузчик спрайтов с кэшированием.
Грузит картинки 16x16 и увеличивает их в 4 раза (до 64x64).
"""
import os
import pygame


class SpriteLoader:
    def __init__(self, scale: int = 4):
        # Путь к папке Tiles относительно корня проекта
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.tiles_dir = os.path.join(base_dir, "assets", "tiny-dungeon", "Tiles")
        self.scale = scale
        self.cache = {}

    def get(self, filename: str):
        """
        Возвращает увеличенный спрайт по имени файла.
        Если файла нет — возвращает None (игра нарисует заглушку).
        """
        if not filename:
            return None

        # Кэш: не грузим один файл дважды
        if filename in self.cache:
            return self.cache[filename]

        path = os.path.join(self.tiles_dir, filename)
        if not os.path.exists(path):
            print(f"⚠️ Спрайт не найден: {filename}")
            self.cache[filename] = None
            return None

        img = pygame.image.load(path).convert_alpha()
        # Увеличиваем 16x16 -> 64x64 без сглаживания (пиксель-арт остаётся чётким)
        img = pygame.transform.scale(img, (16 * self.scale, 16 * self.scale))

        self.cache[filename] = img
        return img