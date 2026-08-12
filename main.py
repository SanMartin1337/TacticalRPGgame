"""
Tactical RPG - Main Entry Point
"""

import pygame
import sys

from game.inventory import Inventory, Item
from game.board import Board
from game.units import Unit
from game.sprites import SpriteLoader
from game.combat import CombatSystem
from game.ai import EnemyAI
from game.turn_manager import TurnManager
from game.camera import Camera

# Константы окна
WINDOW_WIDTH = 1280
WINDOW_HEIGHT = 800
FPS = 60


def initialize_game():
    """
    Создаёт окно игры, возвращает screen и clock.
    """
    pygame.init()

    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    pygame.display.set_caption("Tactical RPG - Turn Based")
    clock = pygame.time.Clock()

    return screen, clock


def handle_interaction(board, player, combat, inventory=None):
    """
    Взаимодействие с объектами: сундуки и двери.
    Проверяет 4 клетки вокруг игрока.
    """
    directions = [(0, -1), (0, 1), (-1, 0), (1, 0)]

    for dx, dy in directions:
        tile = board.get_tile(player.x + dx, player.y + dy)

        if tile is None:
            continue

        # Сундук
        if tile.tile_type == "chest_closed":
            print("Вы открыли сундук!")
            tile.tile_type = "chest_open"

            # Кладём лут в инвентарь
            if inventory is not None:
                loot = Item("Зелье лечения", "potion", "+30 HP", heal_amount=30)
                inventory.add_item(loot)
                print("Лут: зелье лечения")

            combat.add_heal_text(
                tile.x * board.tile_size,
                tile.y * board.tile_size,
                50
            )
            return

        # Дверь
        if tile.tile_type == "door_closed":
            print("Вы открыли дверь!")
            tile.tile_type = "door_open"
            tile.is_walkable = True
            return

    print("Рядом нет объектов для взаимодействия")


def handle_attack(board, player, combat, target=None):
    """
    Атака игроком. Если target не указана - берётся ближайший враг.
    """
    if player.has_attacked:
        print("Вы уже атаковали в этот ход!")
        return

    if target is None:
        targets = board.get_attack_targets(player)
        if not targets:
            print("Нет врагов в радиусе атаки!")
            return
        target = targets[0]

    if not player.can_attack(target):
        print(f"{target.name} слишком далеко "
              f"(дистанция {player.distance_to(target)}, радиус {player.attack_range})")
        return

    # Общий урон: базовый + бонус от меча
    total_damage = player.attack + player.attack_bonus

    if player.attack_bonus > 0:
        print(f"{player.name} атакует {target.name} "
              f"(базовый {player.attack} + меч +{player.attack_bonus})!")
    else:
        print(f"{player.name} атакует {target.name}!")
    print(f"   Урон: {total_damage}")

    # Анимация урона
    combat.add_damage_text(
        target.x * board.tile_size,
        target.y * board.tile_size,
        total_damage
    )

    target.take_damage(total_damage)
    player.has_attacked = True

    if not target.is_alive:
        print(f"{target.name} повержен!")
        board.remove_unit(target)
    else:
        print(f"   У {target.name} осталось HP: {target.hp}/{target.max_hp}")


def process_enemy_turns(board, player, turn_manager, combat):
    """
    Обрабатывает ходы всех врагов.
    Возвращает False если игра окончена.
    """
    alive_enemies = turn_manager.get_alive_enemies()

    if not alive_enemies:
        print("ПОБЕДА! Все враги повержены!")
        return False

    for enemy in alive_enemies:
        events = EnemyAI.take_turn(enemy, board, player)

        for event in events:
            if event["type"] == "attack":
                print(f"{event['attacker'].name} атакует {event['target'].name}!")
                combat.add_damage_text(
                    player.x * board.tile_size,
                    player.y * board.tile_size,
                    event["damage"]
                )
            elif event["type"] == "aggro":
                enemy_unit = event["unit"]
                combat.add_aggro_text(
                    enemy_unit.x * board.tile_size,
                    enemy_unit.y * board.tile_size
                )

        if not player.is_alive:
            print("ВЫ ПОГИБЛИ! Game Over!")
            return False

    turn_manager.end_enemy_turns()
    return True


def check_auto_end_turn(board, player, turn_manager, combat):
    """
    Автоматически завершает ход игрока, когда не осталось действий.
    Возвращает False если игра окончена.
    """
    if not turn_manager.is_player_turn:
        return True

    # Игрок атаковал - ход заканчивается
    if player.has_attacked:
        turn_manager.end_player_turn()
        return process_enemy_turns(board, player, turn_manager, combat)

    # Очки движения потрачены и нет целей - ход заканчивается
    if player.moves_left <= 0:
        targets = board.get_attack_targets(player)
        if not targets:
            turn_manager.end_player_turn()
            return process_enemy_turns(board, player, turn_manager, combat)

    return True


def handle_events(board, player, combat, turn_manager, inventory, camera):
    """
    Обработка событий ввода.
    """
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            return False

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                return False

            if not turn_manager.is_player_turn:
                if event.key != pygame.K_ESCAPE:
                    print("Сейчас ход врагов...")
                continue

            # Выбор слота инвентаря (1-9)
            if pygame.K_1 <= event.key <= pygame.K_9:
                inventory.selected_slot = event.key - pygame.K_1
                item = inventory.slots[inventory.selected_slot]
                if item:
                    print(f"Выбран слот {inventory.selected_slot + 1}: {item.name}")
                else:
                    print(f"Выбран пустой слот {inventory.selected_slot + 1}")

            # Использовать предмет (F)
            elif event.key == pygame.K_f:
                inventory.use_selected(player, combat, board)

            # Атака (Space)
            elif event.key == pygame.K_SPACE:
                handle_attack(board, player, combat)
                if not check_auto_end_turn(board, player, turn_manager, combat):
                    return False

            # Взаимодействие (E)
            elif event.key == pygame.K_e:
                handle_interaction(board, player, combat, inventory)

            # Движение (стрелки / WASD)
            elif player.moves_left > 0:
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
                        player.moves_left -= 1

                        # Урон от лавы
                        current_tile = board.get_tile(player.x, player.y)
                        if current_tile and current_tile.damage_on_step > 0:
                            print("Вы наступили на лаву!")
                            player.take_damage(current_tile.damage_on_step)
                            combat.add_damage_text(
                                player.x * board.tile_size,
                                player.y * board.tile_size,
                                current_tile.damage_on_step
                            )
                            if not player.is_alive:
                                print("ВЫ СГОРЕЛИ! Game Over!")
                                return False

                        # Автоатака если враг в радиусе
                        if not player.has_attacked:
                            targets = board.get_attack_targets(player)
                            if targets:
                                print("Автоатака!")
                                handle_attack(board, player, combat, targets[0])

                        # Автозавершение хода
                        if not check_auto_end_turn(board, player, turn_manager, combat):
                            return False
                    else:
                        print(f"Нельзя пойти на ({new_x}, {new_y})")

            # Очки движения закончились
            else:
                if event.key in (pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT,
                                 pygame.K_w, pygame.K_a, pygame.K_s, pygame.K_d):
                    print("Очки движения закончились")

        elif event.type == pygame.MOUSEMOTION:
            # Учитываем камеру при наведении
            mouse_x, mouse_y = event.pos
            world_x = mouse_x - camera.offset_x
            world_y = mouse_y - camera.offset_y
            hovered_tile = board.get_tile_from_pixel_coords(world_x, world_y)
            board.set_hover(hovered_tile)

        elif event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:
                mouse_x, mouse_y = event.pos
                world_x = mouse_x - camera.offset_x
                world_y = mouse_y - camera.offset_y
                clicked_tile = board.get_tile_from_pixel_coords(world_x, world_y)
                if clicked_tile:
                    board.select_tile(clicked_tile)

    return True


def render(screen, board, combat, turn_manager, inventory, camera):
    """
    Отрисовка кадра.
    """
    screen.fill((50, 50, 50))

    board.render(screen, camera)
    combat.render(screen, camera)
    render_ui(screen, turn_manager)

    # Инвентарь поверх всего, без камеры
    inventory.render(screen, WINDOW_WIDTH, WINDOW_HEIGHT)

    pygame.display.flip()


def render_ui(screen, turn_manager):
    """
    Верхняя панель с информацией о ходе.
    """
    font = pygame.font.SysFont("arial", 20)

    panel_height = 50
    panel_rect = pygame.Rect(0, 0, WINDOW_WIDTH, panel_height)
    pygame.draw.rect(screen, (20, 20, 20), panel_rect)

    if turn_manager.is_player_turn:
        turn_text = f"ВАШ ХОД #{turn_manager.turn_number}"
        hint = "WASD - движение | SPACE - атака | E - открыть | F - использовать | 1-9 - слоты"
        color = (100, 255, 100)
    else:
        turn_text = "ХОД ВРАГОВ..."
        hint = "Подождите..."
        color = (255, 100, 100)

    turn_surface = font.render(turn_text, True, color)
    screen.blit(turn_surface, (20, 15))

    hint_surface = font.render(hint, True, (200, 200, 200))
    screen.blit(hint_surface, (WINDOW_WIDTH - hint_surface.get_width() - 20, 15))


def main():
    screen, clock = initialize_game()

    loader = SpriteLoader()
    board = Board(width=32, height=24, tile_size=64, sprite_loader=loader)

    # Камера размером с карту
    camera = Camera(32 * 64, 24 * 64)

    combat = CombatSystem()

    # Инвентарь игрока
    inventory = Inventory()

    starter_sword = Item("Ржавый меч", "weapon", "+3 урона", damage_bonus=3)
    inventory.add_item(starter_sword)

    starter_potion = Item("Зелье лечения", "potion", "+30 HP", heal_amount=30)
    starter_potion.count = 3
    inventory.add_item(starter_potion)

    # Игрок
    player = Unit(
        x=2, y=2, name="Игрок-Воин", hp=150, attack=30, move_range=3,
        team="player", unit_type="warrior",
        sprite=loader.get("tile_0085.png")
    )
    # Бонус от оружия, если инвентарь его не выставил сам
    if not hasattr(player, "attack_bonus"):
        player.attack_bonus = 0
    board.add_unit(player)

    # Враги
    enemies = [
        Unit(x=25, y=10, name="Гоблин-Воин", hp=60, attack=18, move_range=2,
             team="enemy", unit_type="warrior", sprite=loader.get("tile_0109.png")),
        Unit(x=29, y=5, name="Гоблин-Лучник", hp=50, attack=15, move_range=2,
             team="enemy", unit_type="archer", sprite=loader.get("tile_0109.png")),
        Unit(x=16, y=22, name="Тёмный Маг", hp=40, attack=25, move_range=1,
             team="enemy", unit_type="mage", sprite=loader.get("tile_0111.png")),
    ]
    for enemy in enemies:
        board.add_unit(enemy)

    turn_manager = TurnManager(player, enemies)

    running = True
    while running:
        running = handle_events(board, player, combat, turn_manager, inventory, camera)

        # Камера следует за игроком каждый кадр
        camera.update(player, WINDOW_WIDTH, WINDOW_HEIGHT)

        combat.update()
        render(screen, board, combat, turn_manager, inventory, camera)
        clock.tick(FPS)

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()