"""
Tactical RPG - Main Entry Point
"""

import pygame
import sys
from game.board import Board
from game.units import Unit

# ✅ Глобальная переменная: текущий выбранный юнит игрока
player_unit = None


def initialize_game():
    pygame.init()

    WINDOW_WIDTH = 1024
    WINDOW_HEIGHT = 768
    FPS = 60

    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    pygame.display.set_caption("Tactical RPG")
    clock = pygame.time.Clock()

    return screen, clock, FPS


def handle_events(board: Board, player: Unit):
    """
    Обработка событий: клавиатура и мышь.
    """
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            return False

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                return False

            # Управление стрелками (движение игрока)
            dx, dy = 0, 0

            if event.key == pygame.K_UP or event.key == pygame.K_w:
                dy = -1
            elif event.key == pygame.K_DOWN or event.key == pygame.K_s:
                dy = 1
            elif event.key == pygame.K_LEFT or event.key == pygame.K_a:
                dx = -1
            elif event.key == pygame.K_RIGHT or event.key == pygame.K_d:
                dx = 1

            # Если была нажата стрелка - пробуем двигаться
            if dx != 0 or dy != 0:
                new_x = player.x + dx
                new_y = player.y + dy

                if board.can_move_to(new_x, new_y, player):
                    board.move_unit(player, new_x, new_y)
                else:
                    print(f" Нельзя пойти на ({new_x}, {new_y})")

        if event.type == pygame.MOUSEMOTION:
            mouse_x, mouse_y = event.pos
            hovered_tile = board.get_tile_from_pixel_coords(mouse_x, mouse_y)
            board.set_hover(hovered_tile)

        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:
                mouse_x, mouse_y = event.pos
                clicked_tile = board.get_tile_from_pixel_coords(mouse_x, mouse_y)
                if clicked_tile:
                    board.select_tile(clicked_tile)
                    print(f"Клетка: ({clicked_tile.x}, {clicked_tile.y}), тип: {clicked_tile.tile_type}")

    return True


def render(screen, board: Board):
    BACKGROUND_COLOR = (50, 50, 50)
    screen.fill(BACKGROUND_COLOR)
    board.render(screen)
    pygame.display.flip()


def main():
    screen, clock, FPS = initialize_game()

    # Создаём поле
    board = Board(width=10, height=10, tile_size=64)

    # ✅ НОВОЕ: Создаём игрока
    player = Unit(
        x=0, y=0,
        name="Игрок",
        hp=100,
        attack=20,
        move_range=3,
        team="player",
        color=(50, 150, 255)  # Синий
    )
    board.add_unit(player)

    # Создаём врага для теста
    enemy = Unit(
        x=8, y=2,
        name="Гоблин",
        hp=50,
        attack=10,
        move_range=2,
        team="enemy",
        color=(255, 100, 100)  # Красный
    )
    board.add_unit(enemy)

    running = True
    while running:
        running = handle_events(board, player)
        render(screen, board)
        clock.tick(FPS)

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()