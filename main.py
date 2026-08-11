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
from game.camera import Camera


def initialize_game():
    pygame.init()

    WINDOW_WIDTH = 1280
    WINDOW_HEIGHT = 800
    FPS = 60

    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    pygame.display.set_caption("Tactical RPG - Turn Based")
    clock = pygame.time.Clock()

    return screen, clock, FPS


def handle_interaction(board: Board, player: Unit, combat: CombatSystem):
    """Взаимодействие с объектами (сундуки, двери) на клавишу E."""
    directions = [(0, -1), (0, 1), (-1, 0), (1, 0)]

    for dx, dy in directions:
        check_x = player.x + dx
        check_y = player.y + dy
        tile = board.get_tile(check_x, check_y)

        if tile and tile.is_interactive:
            if tile.tile_type == "chest_closed":
                print(f"📦 Вы открыли сундук!")
                tile.tile_type = "chest_open"
                tile.is_opened = True

                if tile.loot:
                    coins = tile.loot.get("coins", 0)
                    print(f"💰 Получено {coins} монет!")
                    combat.add_heal_text(
                        tile.x * board.tile_size,
                        tile.y * board.tile_size,
                        coins
                    )
                return

            elif tile.tile_type == "door_closed":
                print(f"🚪 Вы открыли дверь!")
                tile.tile_type = "door_open"
                tile.is_walkable = True
                tile.is_opened = True
                return

    print("❌ Рядом нет объектов для взаимодействия")


def handle_attack(board: Board, player: Unit, combat: CombatSystem, target: Unit = None):
    """Атака игроком. Если target не указана — атакуется ближайший враг."""
    if player.has_attacked:
        print("❌ Вы уже атаковали в этот ход!")
        return

    if target is None:
        targets = board.get_attack_targets(player)
        if not targets:
            print("❌ Нет врагов в радиусе атаки!")
            return
        target = targets[0]

    if not player.can_attack(target):
        print(f"❌ {target.name} слишком далеко (дистанция {player.distance_to(target)}, "
              f"радиус {player.attack_range})")
        return

    print(f"\n⚔️ {player.name} атакует {target.name}!")
    print(f"   Урон: {player.attack}")

    target_pixel_x = target.x * board.tile_size
    target_pixel_y = target.y * board.tile_size
    combat.add_damage_text(target_pixel_x, target_pixel_y, player.attack)

    target.take_damage(player.attack)
    player.has_attacked = True

    if not target.is_alive:
        print(f"💀 {target.name} повержен!")
        board.remove_unit(target)
    else:
        print(f"   У {target.name} осталось HP: {target.hp}/{target.max_hp}")


def process_enemy_turns(board, player, turn_manager, combat):
    """Обрабатывает ходы всех врагов."""
    alive_enemies = turn_manager.get_alive_enemies()

    if not alive_enemies:
        print("\n🎉 ПОБЕДА! Все враги повержены!")
        return False

    for enemy in alive_enemies:
        events = EnemyAI.take_turn(enemy, board, player)

        for event in events:
            if event["type"] == "attack":
                print(f"\n⚔️ {event['attacker'].name} атакует {event['target'].name}!")
                player_pixel_x = player.x * board.tile_size
                player_pixel_y = player.y * board.tile_size
                combat.add_damage_text(player_pixel_x, player_pixel_y, event["damage"])
            elif event["type"] == "aggro":
                enemy_unit = event["unit"]
                combat.add_aggro_text(
                    enemy_unit.x * board.tile_size,
                    enemy_unit.y * board.tile_size
                )

        if not player.is_alive:
            print("\n💀 ВЫ ПОГИБЛИ! Game Over!")
            return False

    turn_manager.end_enemy_turns()
    return True


def handle_events(board, player, combat, turn_manager, camera):
    """Обработка событий: клавиатура и мышь."""
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            return False

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                return False

            # Во время хода врагов блокируем ввод
            if not turn_manager.is_player_turn:
                if event.key != pygame.K_ESCAPE:
                    print("⏳ Сейчас ход врагов...")
                continue

            # Атака пробелом
            if event.key == pygame.K_SPACE:
                handle_attack(board, player, combat)

            # Завершить ход (Enter)
            elif event.key == pygame.K_RETURN:
                turn_manager.end_player_turn()
                if not process_enemy_turns(board, player, turn_manager, combat):
                    return False

            # Взаимодействие (E)
            elif event.key == pygame.K_e:
                handle_interaction(board, player, combat)

            # Движение стрелками/WASD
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

                        # Урон от лавы при наступании
                        current_tile = board.get_tile(player.x, player.y)
                        if current_tile and current_tile.damage_on_step > 0:
                            print(f"🔥 Вы наступили на {current_tile.tile_type}!")
                            player.take_damage(current_tile.damage_on_step)
                            combat.add_damage_text(
                                player.x * board.tile_size,
                                player.y * board.tile_size,
                                current_tile.damage_on_step
                            )
                            if not player.is_alive:
                                print("\n💀 ВЫ СГОРЕЛИ! Game Over!")
                                return False
                    else:
                        print(f"❌ Нельзя пойти на ({new_x}, {new_y})")
            else:
                if event.key in (pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT,
                                pygame.K_w, pygame.K_a, pygame.K_s, pygame.K_d):
                    print("⚠️ Вы уже двигались в этот ход! Нажмите Enter для завершения хода.")

        # ✅ ОДИН блок для мыши с учётом камеры
        elif event.type == pygame.MOUSEMOTION:
            mouse_x, mouse_y = event.pos
            world_x, world_y = camera.screen_to_world(mouse_x, mouse_y)
            hovered_tile = board.get_tile_from_pixel_coords(world_x, world_y)
            board.set_hover(hovered_tile)

        elif event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:
                mouse_x, mouse_y = event.pos
                world_x, world_y = camera.screen_to_world(mouse_x, mouse_y)
                clicked_tile = board.get_tile_from_pixel_coords(world_x, world_y)
                if clicked_tile:
                    board.select_tile(clicked_tile)

    return True


def render(screen, board, combat, turn_manager, camera):
    """Отрисовка кадра с камерой."""
    BACKGROUND_COLOR = (50, 50, 50)
    screen.fill(BACKGROUND_COLOR)

    board.render(screen, camera)
    combat.render(screen, camera)
    render_ui(screen, turn_manager)

    pygame.display.flip()


def render_ui(screen, turn_manager):
    """UI: чей ход, подсказки."""
    font = pygame.font.SysFont("arial", 20)

    panel_height = 50
    panel_rect = pygame.Rect(0, 0, 1280, panel_height)
    pygame.draw.rect(screen, (20, 20, 20), panel_rect)

    if turn_manager.is_player_turn:
        turn_text = f"🟢 ВАШ ХОД #{turn_manager.turn_number}"
        hint = "WASD/Стрелки - движение | Space - атака | E - взаимодействие | Enter - конец хода"
        color = (100, 255, 100)
    else:
        turn_text = "🔴 ХОД ВРАГОВ..."
        hint = "Подождите..."
        color = (255, 100, 100)

    turn_surface = font.render(turn_text, True, color)
    screen.blit(turn_surface, (20, 15))

    hint_surface = font.render(hint, True, (200, 200, 200))
    screen.blit(hint_surface, (1280 - hint_surface.get_width() - 20, 15))


def main():
    screen, clock, FPS = initialize_game()

    loader = SpriteLoader()

    # ✅ БОЛЬШАЯ КАРТА 32x24
    board = Board(width=32, height=24, tile_size=64, sprite_loader=loader)
    combat = CombatSystem()

    # ✅ Камера следит за игроком
    camera = Camera(1280, 800, 32 * 64, 24 * 64)

    # Игрок в стартовой комнате
    player = Unit(
        x=2, y=2,
        name="Игрок-Воин",
        hp=150, attack=30, move_range=3,
        team="player", unit_type="warrior",
        sprite=loader.get("tile_0085.png")
    )
    board.add_unit(player)

    # ✅ Враги расставлены по разным зонам карты
    enemies = [
        Unit(
            x=25, y=10, name="Гоблин-Воин",
            hp=60, attack=18, move_range=2,
            team="enemy", unit_type="warrior",
            sprite=loader.get("tile_0109.png")
        ),
        Unit(
            x=29, y=5, name="Гоблин-Лучник",
            hp=50, attack=15, move_range=2,
            team="enemy", unit_type="archer",
            sprite=loader.get("tile_0109.png")
        ),
        Unit(
            x=16, y=22, name="Тёмный Маг",
            hp=40, attack=25, move_range=1,
            team="enemy", unit_type="mage",
            sprite=loader.get("tile_0111.png")
        ),
    ]
    for enemy in enemies:
        board.add_unit(enemy)

    turn_manager = TurnManager(player, enemies)

    running = True
    while running:
        running = handle_events(board, player, combat, turn_manager, camera)

        # ✅ Камера следует за игроком каждый кадр
        camera.update(player.x * 64 + 32, player.y * 64 + 32)

        combat.update()
        render(screen, board, combat, turn_manager, camera)
        clock.tick(FPS)

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()