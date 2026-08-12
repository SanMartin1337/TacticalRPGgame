"""
Боевая система: всплывающие цифры урона, эффекты.
"""

import pygame
from typing import List

class FloatingText:
    """
    Всплывающий текст (урон, лечение).
    Поднимается вверх и исчезает.
    """

    def __init__(self, x: int, y: int, text: str, color: tuple,
                 duration: int = 60, rise_speed: float = 1.5):
        """
        Args:
            x, y: Начальные координаты (в пикселях)
            text: Текст для отображения (например "-25")
            color: Цвет текста (RGB)
            duration: Сколько кадров показывать
            rise_speed: Скорость подъёма
        """
        self.x = float(x)
        self.y = float(y)
        self.text = text
        self.color = color
        self.duration = duration
        self.rise_speed = rise_speed
        self.age = 0

        # Шрифт
        self.font = pygame.font.SysFont("arial", 28, bold=True)
        self.surface = self.font.render(text, True, color)
        # Тень для читаемости
        self.shadow_surface = self.font.render(text, True, (0, 0, 0))

    def update(self) -> bool:
        """
        Обновить позицию.
        Возвращает False когда текст нужно удалить.
        """
        self.y -= self.rise_speed
        self.age += 1
        return self.age < self.duration

    def render_at(self, surface: pygame.Surface, x: int, y: int):
        """Нарисовать текст в указанных экранных координатах."""
        alpha = max(0, 255 - int(self.age * (255 / self.duration)))

        shadow_copy = self.shadow_surface.copy()
        shadow_copy.set_alpha(alpha)
        text_copy = self.surface.copy()
        text_copy.set_alpha(alpha)

        surface.blit(shadow_copy, (x + 2, y + 2))
        surface.blit(text_copy, (x, y))

    def render(self, surface: pygame.Surface, camera=None):
        """
        Нарисовать текст с тенью.
        """
        alpha = max(0, 255 - int(self.age * (255 / self.duration)))

        shadow_copy = self.shadow_surface.copy()
        shadow_copy.set_alpha(alpha)

        text_copy = self.surface.copy()
        text_copy.set_alpha(alpha)

        # Применяем смещение камеры
        x, y = int(self.x), int(self.y)
        if camera:
            x, y = camera.apply(x, y)

        # Рисуем тень
        surface.blit(shadow_copy, (x + 2, y + 2))
        # Рисуем текст
        surface.blit(text_copy, (x, y))


class CombatSystem:

    def __init__(self):
        self.floating_texts: List[FloatingText] = []

    def add_damage_text(self, x: int, y: int, damage: int):
        """Добавить текст урона."""
        text = FloatingText(
            x=x + 20,  # Смещение чтобы не перекрывало юнита
            y=y,
            text=f"-{damage}",
            color=(255, 50, 50)  # Красный
        )
        self.floating_texts.append(text)

    def add_loot_text(self, x: int, y: int, text: str, color: tuple):
        """Всплывающий текст с названием лута."""
        self.floating_texts.append(
            FloatingText(x + 8, y - 5, text, color, duration=90)
        )

    def add_heal_text(self, x: int, y: int, amount: int):
        """Добавить текст лечения."""
        text = FloatingText(
            x=x + 20,
            y=y,
            text=f"+{amount}",
            color=(50, 255, 50)  # Зелёный
        )
        self.floating_texts.append(text)

    def add_miss_text(self, x: int, y: int):
        """Добавить текст промаха."""
        text = FloatingText(
            x=x + 20,
            y=y,
            text="MISS",
            color=(200, 200, 200)  # Серый
        )
        self.floating_texts.append(text)

    def update(self):
        """Обновить все эффекты."""
        # Удаляем устаревшие тексты
        self.floating_texts = [t for t in self.floating_texts if t.update()]

    def render(self, surface: pygame.Surface, camera=None):
        """Нарисовать все эффекты."""
        for text in self.floating_texts:
            if camera:
                screen_x, screen_y = camera.apply(int(text.x), int(text.y))
                text.render_at(surface, screen_x, screen_y)
            else:
                text.render(surface)

    def add_aggro_text(self, x: int, y: int):
        """Добавить всплывающий '!' когда враг заметил игрока."""
        text = FloatingText(
            x=x + 24,
            y=y - 10,
            text="!",
            color=(255, 255, 0),  # Жёлтый
            duration=45
        )
        self.floating_texts.append(text)