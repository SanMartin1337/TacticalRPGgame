"""
Главное меню и экран настроек.
"""

import pygame


class Button:
    """
    Кнопка меню с подсветкой при наведении.
    """
    def __init__(self, text, x, y, width, height, action):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.action = action
        self.hovered = False
        self.font = pygame.font.SysFont("arial", 28, bold=True)

    def update_hover(self, mouse_pos):
        """Проверяет, наведена ли мышь на кнопку."""
        self.hovered = self.rect.collidepoint(mouse_pos)

    def handle_event(self, event):
        """Возвращает action если кнопка нажата, иначе None."""
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.hovered:
                return self.action
        return None

    def render(self, surface):
        if self.hovered:
            bg_color = (70, 70, 95)
            border_color = (255, 215, 0)
        else:
            bg_color = (45, 45, 60)
            border_color = (120, 120, 150)

        pygame.draw.rect(surface, bg_color, self.rect, border_radius=8)
        pygame.draw.rect(surface, border_color, self.rect, 3, border_radius=8)

        text_surf = self.font.render(self.text, True, (255, 255, 255))
        text_rect = text_surf.get_rect(center=self.rect.center)
        surface.blit(text_surf, text_rect)


class MainMenu:
    """
    Главное меню: начать игру, настройки, выход.
    """
    def __init__(self, loader, screen_width, screen_height):
        self.screen_width = screen_width
        self.screen_height = screen_height

        # Фон из тайлов пола + тёмный оверлей
        self.background = pygame.Surface((screen_width, screen_height))
        self.background.fill((25, 25, 40))
        tile = loader.get("tile_0049.png")
        if tile:
            for y in range(0, screen_height, 64):
                for x in range(0, screen_width, 64):
                    self.background.blit(tile, (x, y))
            overlay = pygame.Surface((screen_width, screen_height), pygame.SRCALPHA)
            overlay.fill((20, 20, 35, 210))
            self.background.blit(overlay, (0, 0))

        button_width = 320
        button_height = 60
        center_x = screen_width // 2 - button_width // 2
        start_y = screen_height // 2 - 40

        self.buttons = [
            Button("Начать игру", center_x, start_y, button_width, button_height, "start"),
            Button("Настройки", center_x, start_y + 80, button_width, button_height, "settings"),
            Button("Выход", center_x, start_y + 160, button_width, button_height, "quit"),
        ]

        self.title_font = pygame.font.SysFont("arial", 72, bold=True)
        self.subtitle_font = pygame.font.SysFont("arial", 22)
        self.credits_font = pygame.font.SysFont("arial", 20, bold=True)
        self.credits_small_font = pygame.font.SysFont("arial", 18)

    def handle_event(self, event):
        """Возвращает 'start', 'settings', 'quit' или None."""
        for button in self.buttons:
            action = button.handle_event(event)
            if action:
                return action
        return None

    def render(self, surface):
        surface.blit(self.background, (0, 0))

        title = self.title_font.render("TACTICAL RPG", True, (255, 215, 0))
        title_rect = title.get_rect(center=(self.screen_width // 2, self.screen_height // 3))
        surface.blit(title, title_rect)

        subtitle = self.subtitle_font.render("Пошаговая тактика в подземелье", True, (180, 180, 200))
        subtitle_rect = subtitle.get_rect(center=(self.screen_width // 2, self.screen_height // 3 + 55))
        surface.blit(subtitle, subtitle_rect)

        mouse_pos = pygame.mouse.get_pos()
        for button in self.buttons:
            button.update_hover(mouse_pos)
            button.render(surface)

        version = self.subtitle_font.render("v0.1", True, (120, 120, 140))
        surface.blit(version, (10, self.screen_height - 30))
        # Блок автора внизу экрана
        author_line = self.credits_font.render(
            "makro1337  |  TG: @makro1337  |  GH: https://github.com/SanMartin1337",
            True, (255, 215, 0)
        )
        author_rect = author_line.get_rect(
            center=(self.screen_width // 2, self.screen_height - 70)
        )
        surface.blit(author_line, author_rect)

        desc_line = self.credits_small_font.render(
            "Начинающий программист и его пет-проекты",
            True, (160, 160, 180)
        )
        desc_rect = desc_line.get_rect(
            center=(self.screen_width // 2, self.screen_height - 40)
        )
        surface.blit(desc_line, desc_rect)


class SettingsMenu:
    """
    Экран настроек. Пока пустой, только кнопка назад.
    """
    def __init__(self, screen_width, screen_height):
        self.screen_width = screen_width
        self.screen_height = screen_height

        self.back_button = Button(
            "Назад",
            screen_width // 2 - 160,
            screen_height - 160,
            320, 60,
            "back"
        )

        self.title_font = pygame.font.SysFont("arial", 48, bold=True)
        self.font = pygame.font.SysFont("arial", 24)

    def handle_event(self, event):
        """Возвращает 'back' или None."""
        return self.back_button.handle_event(event)

    def render(self, surface):
        surface.fill((25, 25, 40))

        title = self.title_font.render("Настройки", True, (255, 215, 0))
        title_rect = title.get_rect(center=(self.screen_width // 2, 120))
        surface.blit(title, title_rect)

        placeholder = self.font.render("Здесь позже появятся настройки", True, (150, 150, 170))
        placeholder_rect = placeholder.get_rect(center=(self.screen_width // 2, self.screen_height // 2))
        surface.blit(placeholder, placeholder_rect)

        mouse_pos = pygame.mouse.get_pos()
        self.back_button.update_hover(mouse_pos)
        self.back_button.render(surface)