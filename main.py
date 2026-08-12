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
from game.cases import roll_loot, CASE_PRICE
from game.menu import MainMenu, SettingsMenu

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


def create_game(loader):
    """
    Создаёт все объекты игры заново.
    Возвращает словарь с объектами.
    """
    board = Board(width=32, height=24, tile_size=64, sprite_loader=loader)
    camera = Camera(32 * 64, 24 * 64)
    combat = CombatSystem()

    inventory = Inventory()

    starter_sword = Item("Ржавый меч", "weapon", "+3 урона", damage_bonus=3)
    inventory.add_item(starter_sword)

    starter_potion = Item("Зелье лечения", "potion", "+30 HP", heal_amount=30)
    starter_potion.count = 3
    inventory.add_item(starter_potion)

    player = Unit(
        x=2, y=2, name="Игрок-Воин", hp=150, attack=30, move_range=3,
        team="player", unit_type="warrior",
        sprite=loader.get("tile_0085.png")
    )
    if not hasattr(player, "attack_bonus"):
        player.attack_bonus = 0
    player.coins = 0
    board.add_unit(player)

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

    return {
        "board": board,
        "camera": camera,
        "combat": combat,
        "inventory": inventory,
        "player": player,
        "turn_manager": turn_manager,
    }


def handle_case(board, player, combat, inventory, tile):
    """
    Открытие кейса за монеты.
    """
    px = tile.x * board.tile_size
    py = tile.y * board.tile_size

    if player.coins < CASE_PRICE:
        combat.add_loot_text(px, py, f"Нужно {CASE_PRICE} монет", (200, 200, 200))
        return

    player.coins -= CASE_PRICE
    item, color = roll_loot()
    inventory.add_item(item)

    tile.tile_type = "floor1"
    tile.is_walkable = True

    combat.add_loot_text(px, py, item.name, color)


def handle_interaction(board, player, combat, inventory=None):
    """
    Взаимодействие с объектами: сундуки, двери, кейсы.
    """
    directions = [(0, -1), (0, 1), (-1, 0), (1, 0)]

    for dx, dy in directions:
        tile = board.get_tile(player.x + dx, player.y + dy)

        if tile is None:
            continue

        px = tile.x * board.tile_size
        py = tile.y * board.tile_size

        if tile.tile_type == "chest_closed":
            tile.tile_type = "chest_open"
            player.coins += 50
            combat.add_loot_text(px, py, "+50 монет", (255, 215, 0))

            if inventory is not None:
                loot = Item("Зелье лечения", "potion", "+30 HP", heal_amount=30)
                inventory.add_item(loot)
            return

        if tile.tile_type == "case":
            handle_case(board, player, combat, inventory, tile)
            return

        if tile.tile_type == "door_closed":
            tile.tile_type = "door_open"
            tile.is_walkable = True
            return

    return


def handle_attack(board, player, combat, target=None):
    """
    Атака игроком. Если target не указана - берётся ближайший враг.
    """
    if player.has_attacked:
        return

    if target is None:
        targets = board.get_attack_targets(player)
        if not targets:
            return
        target = targets[0]

    if not player.can_attack(target):
        return

    total_damage = player.attack + player.attack_bonus

    combat.add_damage_text(
        target.x * board.tile_size,
        target.y * board.tile_size,
        total_damage
    )

    target.take_damage(total_damage)
    player.has_attacked = True

    if not target.is_alive:
        board.remove_unit(target)


def process_enemy_turns(board, player, turn_manager, combat):
    """
    Обрабатывает ходы всех врагов.
    Возвращает False если игра окончена.
    """
    alive_enemies = turn_manager.get_alive_enemies()

    if not alive_enemies:
        return False

    for enemy in alive_enemies:
        events = EnemyAI.take_turn(enemy, board, player)

        for event in events:
            if event["type"] == "attack":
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

    if player.has_attacked:
        turn_manager.end_player_turn()
        return process_enemy_turns(board, player, turn_manager, combat)

    if player.moves_left <= 0:
        targets = board.get_attack_targets(player)
        if not targets:
            turn_manager.end_player_turn()
            return process_enemy_turns(board, player, turn_manager, combat)

    return True


def handle_events(game, events):
    """
    Обработка событий ввода в режиме игры.
    Возвращает "continue", "menu" или "quit".
    """
    board = game["board"]
    player = game["player"]
    combat = game["combat"]
    turn_manager = game["turn_manager"]
    inventory = game["inventory"]
    camera = game["camera"]

    for event in events:
        if event.type == pygame.QUIT:
            return "quit"

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                return "menu"

            if not turn_manager.is_player_turn:
                continue

            # Выбор слота инвентаря (1-9)
            if pygame.K_1 <= event.key <= pygame.K_9:
                inventory.selected_slot = event.key - pygame.K_1

            # Использовать предмет (F)
            elif event.key == pygame.K_f:
                inventory.use_selected(player, combat, board)

            # Атака (Space)
            elif event.key == pygame.K_SPACE:
                handle_attack(board, player, combat)
                if not check_auto_end_turn(board, player, turn_manager, combat):
                    return "menu"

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
                            player.take_damage(current_tile.damage_on_step)
                            combat.add_damage_text(
                                player.x * board.tile_size,
                                player.y * board.tile_size,
                                current_tile.damage_on_step
                            )
                            if not player.is_alive:
                                return "menu"

                        # Автоатака если враг в радиусе
                        if not player.has_attacked:
                            targets = board.get_attack_targets(player)
                            if targets:
                                handle_attack(board, player, combat, targets[0])

                        # Автозавершение хода
                        if not check_auto_end_turn(board, player, turn_manager, combat):
                            return "menu"

        elif event.type == pygame.MOUSEMOTION:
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

    return "continue"


def render(screen, game):
    """
    Отрисовка кадра в режиме игры.
    """
    screen.fill((50, 50, 50))

    game["board"].render(screen, game["camera"])
    game["combat"].render(screen, game["camera"])
    render_ui(screen, game["turn_manager"], game["player"])

    game["inventory"].render(screen, WINDOW_WIDTH, WINDOW_HEIGHT)


def render_ui(screen, turn_manager, player):
    """
    Верхняя панель: номер хода, монеты, подсказки.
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

    coins_surface = font.render(f"Монеты: {player.coins}", True, (255, 215, 0))
    screen.blit(coins_surface, (WINDOW_WIDTH // 2 - coins_surface.get_width() // 2, 15))

    hint_surface = font.render(hint, True, (200, 200, 200))
    screen.blit(hint_surface, (WINDOW_WIDTH - hint_surface.get_width() - 20, 15))


def main():
    screen, clock = initialize_game()

    loader = SpriteLoader()

    main_menu = MainMenu(loader, WINDOW_WIDTH, WINDOW_HEIGHT)
    settings_menu = SettingsMenu(WINDOW_WIDTH, WINDOW_HEIGHT)

    # Состояние игры: "menu", "settings" или "game"
    state = "menu"
    game = None

    running = True
    while running:
        events = pygame.event.get()

        # Крестик закрывает игру из любого состояния
        for event in events:
            if event.type == pygame.QUIT:
                running = False

        if state == "menu":
            for event in events:
                action = main_menu.handle_event(event)
                if action == "start":
                    game = create_game(loader)
                    state = "game"
                elif action == "settings":
                    state = "settings"
                elif action == "quit":
                    running = False
            main_menu.render(screen)

        elif state == "settings":
            for event in events:
                action = settings_menu.handle_event(event)
                if action == "back":
                    state = "menu"
            settings_menu.render(screen)

        elif state == "game":
            result = handle_events(game, events)

            if result == "quit":
                running = False
            elif result == "menu":
                state = "menu"
                game = None
            else:
                game["camera"].update(game["player"], WINDOW_WIDTH, WINDOW_HEIGHT)
                game["combat"].update()
                render(screen, game)

        pygame.display.flip()
        clock.tick(FPS)

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()