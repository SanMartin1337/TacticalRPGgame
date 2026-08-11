"""
Tactical RPG - Main Entry Point
"""

import pygame
import sys
from game.board import Board
from game.units import Unit
from game.sprites import SpriteLoader
from game.combat import CombatSystem
from game.ai import EnemyAI
from game.turn_manager import TurnManager


def initialize_game():
    pygame.init()

    WINDOW_WIDTH = 1024
    WINDOW_HEIGHT = 768
    FPS = 60

    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    pygame.display.set_caption("Tactical RPG - Turn Based")
    clock = pygame.time.Clock()

    return screen, clock, FPS


def handle_attack(board: Board, player: Unit, combat: CombatSystem,
                  target: Unit = None):
    """
    Атака игроком. Если target не указан — атакуется ближайший враг.
    """
    if player.has_attacked:
        print("❌ Вы уже атаковали в этот ход!")
        return

    # Если цель не указана — берём первого из доступных
    if target is None:
        targets = board.get_attack_targets(player)
        if not targets:
            print("❌ Нет врагов в радиусе атаки!")
            return
        target = targets[0]

    # Проверяем можно ли атаковать
    if not player.can_attack(target):
        print(f"❌ {target.name} слишком далеко (дистанция {player.distance_to(target)}, "
              f"радиус {player.attack_range})")
        return

    print(f"\n {player.name} атакует {target.name}!")
    print(f"   Урон: {player.attack}")

    # Добавляем анимацию урона
    target_pixel_x = target.x * board.tile_size
    target_pixel_y = target.y * board.tile_size
    combat.add_damage_text(target_pixel_x, target_pixel_y, player.attack)

    # Наносим урон
    target.take_damage(player.attack)
    player.has_attacked = True

    if not target.is_alive:
        print(f" {target.name} повержен!")
        board.remove_unit(target)
    else:
        print(f"   У {target.name} осталось HP: {target.hp}/{target.max_hp}")


def process_enemy_turns(board: Board, player: Unit,
                        turn_manager: TurnManager, combat: CombatSystem):
    """
    Обрабатывает ходы всех врагов.
    """
    alive_enemies = turn_manager.get_alive_enemies()

    if not alive_enemies:
        print("\n ПОБЕДА! Все враги повержены!")
        return False  # Игра окончена

    for enemy in alive_enemies:
        events = EnemyAI.take_turn(enemy, board, player)

        # Обрабатываем события (урон игроку)
        for event in events:
            if event["type"] == "attack":
                print(f"\n {event['attacker'].name} атакует {event['target'].name}!")
                player_pixel_x = player.x * board.tile_size
                player_pixel_y = player.y * board.tile_size
                combat.add_damage_text(player_pixel_x, player_pixel_y, event["damage"])
            elif event["type"] == "aggro":
                enemy = event["unit"]
                combat.add_aggro_text(
                    enemy.x * board.tile_size,
                    enemy.y * board.tile_size
                )

        if not player.is_alive:
            print("\n ВЫ ПОГИБЛИ! Game Over!")
            return False

    # Конец хода врагов — передаём ход игроку
    turn_manager.end_enemy_turns()
    return True


def handle_events(board: Board, player: Unit, combat: CombatSystem,
                  turn_manager: TurnManager):
    """Обработка событий."""
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            return False

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                return False

            # Проверка что сейчас ход игрока
            if not turn_manager.is_player_turn:
                # Во время хода врагов блокируем ввод
                if event.key != pygame.K_ESCAPE:
                    print("⏳ Сейчас ход врагов...")
                return True

            #  Атака пробелом
            if event.key == pygame.K_SPACE:
                handle_attack(board, player, combat)

            #  Завершить ход (Enter)
            elif event.key == pygame.K_RETURN:
                turn_manager.end_player_turn()
                # После хода игрока запускаем ход врагов
                # Вернёт False если игра окончена
                if not process_enemy_turns(board, player, turn_manager, combat):
                    return False

            # Движение стрелками
            elif not player.has_moved:
                dx, dy = 0, 0

                if event.key in (pygame.K_UP, pygame.K_w):
                    dy = -1
                elif event.key in (pygame.K_DOWN, pygame.K_s):
                    dy = 1
                elif event.key in (pygame.K_LEFT, pygame.K_a):
                    dx = -1
                elif event.key in (pygame.K_RIGHT, pygame.K_d):
                    dx = 1

                if dx != 0 or dy != 0:
                    new_x = player.x + dx
                    new_y = player.y + dy

                    if board.can_move_to(new_x, new_y, player):
                        board.move_unit(player, new_x, new_y)
                        player.has_moved = True
                    else:
                        print(f" Нельзя пойти на ({new_x}, {new_y})")
            else:
                if event.key in (pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT,
                                pygame.K_w, pygame.K_a, pygame.K_s, pygame.K_d):
                    print("⚠️ Вы уже двигались в этот ход! Нажмите Enter для завершения хода.")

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

    return True


def render(screen, board: Board, combat: CombatSystem, turn_manager: TurnManager):
    """Отрисовка кадра."""
    BACKGROUND_COLOR = (50, 50, 50)
    screen.fill(BACKGROUND_COLOR)

    board.render(screen)

    #  Рисуем эффекты (всплывающие цифры)
    combat.render(screen)

    #  Рисуем интерфейс хода
    render_ui(screen, turn_manager)

    pygame.display.flip()


def render_ui(screen, turn_manager: TurnManager):
    """
    Отображает UI: чей ход, номер хода, подсказки.
    """
    font = pygame.font.SysFont("arial", 20)

    # Фон панели
    panel_height = 50
    panel_rect = pygame.Rect(0, 0, 1024, panel_height)
    pygame.draw.rect(screen, (20, 20, 20), panel_rect)

    # Индикатор хода
    if turn_manager.is_player_turn:
        turn_text = f" ВАШ ХОД #{turn_manager.turn_number}"
        hint = "Стрелки - движение | Space - атака | Enter - конец хода"
        color = (100, 255, 100)
    else:
        turn_text = f" ХОД ВРАГОВ..."
        hint = "Подождите..."
        color = (255, 100, 100)

    # Текст хода
    turn_surface = font.render(turn_text, True, color)
    screen.blit(turn_surface, (20, 15))

    # Подсказка
    hint_surface = font.render(hint, True, (200, 200, 200))
    screen.blit(hint_surface, (1024 - hint_surface.get_width() - 20, 15))


def main():
    screen, clock, FPS = initialize_game()

    loader = SpriteLoader()
    board = Board(width=16, height=12, tile_size=64, sprite_loader=loader)
    combat = CombatSystem()

    # Игрок
    player = Unit(
        x=1, y=1, name="Игрок-Воин", hp=150, attack=30, move_range=3,
        team="player", unit_type="warrior",
        sprite=loader.get("tile_0085.png")
    )
    board.add_unit(player)

    # Враги (теперь список для turn_manager)
    enemies = [
        Unit(
            x=14, y=2, name="Гоблин-Лучник", hp=50, attack=15, move_range=2,
            team="enemy", unit_type="archer",
            sprite=loader.get("tile_0109.png")
        ),
        Unit(
            x=10, y=10, name="Тёмный Маг", hp=40, attack=25, move_range=1,
            team="enemy", unit_type="mage",
            sprite=loader.get("tile_0111.png")
        ),
        Unit(
            x=13, y=7, name="Гоблин-Воин", hp=60, attack=18, move_range=2,
            team="enemy", unit_type="warrior",
            sprite=loader.get("tile_0109.png")  # можно другой спрайт
        ),
    ]
    for enemy in enemies:
        board.add_unit(enemy)

    #  Менеджер ходов
    turn_manager = TurnManager(player, enemies)

    running = True
    while running:
        running = handle_events(board, player, combat, turn_manager)
        combat.update()  # Обновляем анимации
        render(screen, board, combat, turn_manager)
        clock.tick(FPS)

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()