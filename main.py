import pygame
import sys

from game import board
from game.board import Board
from pygame import event


def initialize_game():
    """
    создание окна игры
    возвращает surface(поверхность для рисования
    """
    pygame.init()

    # константы окна
    WINDOW_WIDTH = 1024
    WINDOW_HEIGHT = 768
    FPS = 60

    # создание окна игры
    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))

    # аголовок окна
    pygame.display.set_caption("TacticalRPG")

    #объект клок для котроля фпс
    clock = pygame.time.Clock()

    return screen, clock, FPS

def handle_events(board: Board):
    """
    обработчик событий/действий
    """
    for event in pygame.event.get():
        # если нажали на крестик - выходим
        if event.type == pygame.QUIT:
            return False

        # если escape - выходим
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                return False

        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:
                mouse_x, mouse_y =  event.pos
                clicked_tile = board.get_tile_from_pixel_coords(mouse_x, mouse_y)

                if clicked_tile:
                    print(f"кликнули на клетку: {clicked_tile.x}, {clicked_tile.y}")
                    print(f"тип клетки: {clicked_tile.tile_type}")
                    print(f"проходима: {clicked_tile.is_walkable}")
                    print('---')

    return True

def render(screen, board: Board):
    """
    отрисовка кадров игры
    """
    # Заливаем фон синим
    BACKGROUND_COLOR = (50,50,50)
    screen.fill(BACKGROUND_COLOR)

    board.render(screen)
    pygame.display.flip()

def main():
    """
    Главная функция - игровой цикл
    """
    screen, clock, FPS = initialize_game()

    board = Board(width=10, height=10, tile_size=64)

    running = True
    while running:
        running = handle_events(board)

        render(screen, board)

        clock.tick(FPS)

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    # если запущен на прямую - запускаем
    main()