import pygame
import sys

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

def handle_events():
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

    return True

def render(screen):
    """
    отрисовка кадров игры
    """
    # Заливаем фон синим
    BLUE = (100, 150, 255)
    screen.fill(BLUE)

    pygame.display.flip()

def main():
    """
    Главная функция - игровой цикл
    """
    screen, clock, FPS = initialize_game()

    running = True
    while running:
        running = handle_events()

        render(screen)

        clock.tick(FPS)

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    # если запущен на прямую - запускаем
    main()