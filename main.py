"""
Tactical RPG - Main Entry Point
"""
from game.sprites import SpriteLoader
import pygame
import sys
from game.board import Board
from game.units import Unit

#  Глобальная переменная: текущий выбранный юнит игрока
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


def handle_attack(board: Board, player: Unit):
    """
    Обработка атаки игрока (нажатие Space).
    """
    # Ищем врагов на соседних клетках
    enemies = board.get_adjacent_enemies(player)

    if not enemies:
        print(" Нет врагов рядом для атаки!")
        return

    # Атакуем первого найденного врага
    target = enemies[0]

    print(f"⚔️ {player.name} атакует {target.name}!")
    print(f"   Урон: {player.attack}")

    # Наносим урон
    target.take_damage(player.attack)

    # Проверяем, умер ли враг
    if not target.is_alive:
        print(f"💀 {target.name} повержен!")
        board.remove_unit(target)
    else:
        print(f"   У {target.name} осталось HP: {target.hp}/{target.max_hp}")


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

            # Атака пробелом
            if event.key == pygame.K_SPACE:
                handle_attack(board, player)

            # Движение стрелками
            dx, dy = 0, 0

            if event.key == pygame.K_UP or event.key == pygame.K_w:
                dy = -1
            elif event.key == pygame.K_DOWN or event.key == pygame.K_s:
                dy = 1
            elif event.key == pygame.K_LEFT or event.key == pygame.K_a:
                dx = -1
            elif event.key == pygame.K_RIGHT or event.key == pygame.K_d:
                dx = 1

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


from game.sprites import SpriteLoader


def main():
    screen, clock, FPS = initialize_game()

    #  Создаём загрузчик спрайтов
    loader = SpriteLoader()

    #  Большая карта 16x12 = 1024x768 — окно заполнено полностью!
    board = Board(width=16, height=12, tile_size=64, sprite_loader=loader)

    #  Впиши сюда номера спрайтов из просмотрщика!
    player = Unit(
        x=0, y=0, name="Игрок-Воин", hp=100, attack=20, move_range=3,
        team="player", unit_type="warrior",
        sprite=loader.get("tile_0085.png")  # твой персонаж
    )
    board.add_unit(player)

    enemy1 = Unit(
        x=14, y=2, name="Гоблин-Лучник", hp=50, attack=15, move_range=2,
        team="enemy", unit_type="archer",
        sprite=loader.get("tile_0109.png")  # враг 1
    )
    board.add_unit(enemy1)

    enemy2 = Unit(
        x=10, y=10, name="Тёмный Маг", hp=40, attack=25, move_range=1,
        team="enemy", unit_type="mage",
        sprite=loader.get("tile_0111.png")  # враг 2
    )
    board.add_unit(enemy2)

    running = True
    while running:
        running = handle_events(board, player)
        render(screen, board)
        clock.tick(FPS)

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()