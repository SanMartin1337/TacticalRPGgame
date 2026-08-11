"""
Tactical RPG - Main Entry Point
"""
from game.inventory import Inventory, Item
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


def handle_interaction(board, player, combat, inventory):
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

                # ✅ Добавляем лут в инвентарь
                if tile.loot:
                    coins = tile.loot.get("coins", 0)
                    if coins > 0:
                        inventory.add_coins(coins)

                    # Случайный предмет
                    import random
                    loot_table = [
                        Item("Малое зелье", "potion", "Лечит 30 HP", heal_amount=30),
                        Item("Большое зелье", "potion", "Лечит 60 HP", heal_amount=60),
                        Item("Железный меч", "weapon", "+5 урона на 3 хода", damage_bonus=5),
                        Item("Стальной меч", "weapon", "+10 урона на 3 хода", damage_bonus=10),
                        Item("Огненный меч", "weapon", "+15 урона на 3 хода", damage_bonus=15),
                    ]
                    random_item = random.choice(loot_table)
                    inventory.add_item(random_item)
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

    print("❌ Рядом нет объектов")

def handle_attack(board: Board, player: Unit, combat: CombatSystem, target: Unit = None):
    """
    Атака игроком. Если target не указана — атакуется ближайший враг.

    Args:
        board: Игровое поле
        player: Игрок, который атакует
        combat: Боевая система (для анимаций)
        target: Цель атаки (опционально, если None — берётся ближайший враг)
    """
    # 1. Проверяем, не атаковал ли игрок уже в этот ход
    if player.has_attacked:
        print("❌ Вы уже атаковали в этот ход!")
        return

    # 2. Если цель не указана — ищем ближайшего врага в радиусе атаки
    if target is None:
        targets = board.get_attack_targets(player)
        if not targets:
            print("❌ Нет врагов в радиусе атаки!")
            return
        target = targets[0]  # Берём первого из списка

    # 3. Проверяем, можно ли атаковать эту цель
    if not player.can_attack(target):
        print(f"❌ {target.name} слишком далеко (дистанция {player.distance_to(target)}, "
              f"радиус {player.attack_range})")
        return

    # 4. ✅ Считаем общий урон: базовый + бонус от экипированного меча
    total_damage = player.attack + player.attack_bonus

    # 5. Выводим сообщение в консоль (с указанием бонуса, если он есть)
    if player.attack_bonus > 0:
        print(f"\n⚔️ {player.name} атакует {target.name} "
              f"(базовый {player.attack} + меч +{player.attack_bonus})!")
    else:
        print(f"\n⚔️ {player.name} атакует {target.name}!")
    print(f"   Урон: {total_damage}")

    # 6. Добавляем анимацию урона (всплывающая цифра над врагом)
    target_pixel_x = target.x * board.tile_size
    target_pixel_y = target.y * board.tile_size
    combat.add_damage_text(target_pixel_x, target_pixel_y, total_damage)

    # 7. Наносим урон врагу
    target.take_damage(total_damage)

    # 8. Отмечаем, что игрок атаковал в этот ход
    player.has_attacked = True

    # 9. Проверяем, умер ли враг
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


def handle_events(board, player, combat, turn_manager, inventory):
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            return False

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                return False

            if not turn_manager.is_player_turn:
                if event.key != pygame.K_ESCAPE:
                    print("⏳ Сейчас ход врагов...")
                continue

            # ✅ Выбор слота инвентаря (1-9)
            if pygame.K_1 <= event.key <= pygame.K_9:
                inventory.selected_slot = event.key - pygame.K_1
                item = inventory.slots[inventory.selected_slot]
                if item:
                    print(f"🎒 Выбран слот {inventory.selected_slot + 1}: {item.name}")
                else:
                    print(f"🎒 Выбран пустой слот {inventory.selected_slot + 1}")

            # ✅ Использовать предмет (F)
            elif event.key == pygame.K_f:
                inventory.use_selected(player, combat, board)

            # Атака пробелом (можно оставить на всякий случай)
            elif event.key == pygame.K_SPACE:
                handle_attack(board, player, combat)

            # Завершить ход
            elif event.key == pygame.K_RETURN:
                turn_manager.end_player_turn()
                if not process_enemy_turns(board, player, turn_manager, combat):
                    return False

            # Взаимодействие (E)
            elif event.key == pygame.K_e:
                handle_interaction(board, player, combat, inventory)

            # Движение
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

                        # Урон от лавы
                        current_tile = board.get_tile(player.x, player.y)
                        if current_tile and current_tile.damage_on_step > 0:
                            print(f"🔥 Вы наступили на лаву!")
                            player.take_damage(current_tile.damage_on_step)
                            combat.add_damage_text(
                                player.x * board.tile_size,
                                player.y * board.tile_size,
                                current_tile.damage_on_step
                            )
                            if not player.is_alive:
                                print("\n💀 ВЫ СГОРЕЛИ! Game Over!")
                                return False

                        # ✅ АВТОАТАКА: если после движения есть враг в радиусе — бьём
                        if not player.has_attacked:
                            targets = board.get_attack_targets(player)
                            if targets:
                                print("\n⚡ Автоатака!")
                                handle_attack(board, player, combat, targets[0])
                    else:
                        print(f"❌ Нельзя пойти на ({new_x}, {new_y})")
            else:
                if event.key in (pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT,
                                 pygame.K_w, pygame.K_a, pygame.K_s, pygame.K_d):
                    print("⚠️ Вы уже двигались! Нажмите Enter для конца хода.")

        elif event.type == pygame.MOUSEMOTION:
            mouse_x, mouse_y = event.pos
            hovered_tile = board.get_tile_from_pixel_coords(mouse_x, mouse_y)
            board.set_hover(hovered_tile)

        elif event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:
                mouse_x, mouse_y = event.pos
                clicked_tile = board.get_tile_from_pixel_coords(mouse_x, mouse_y)
                if clicked_tile:
                    board.select_tile(clicked_tile)

    return True


def render(screen, board, combat, turn_manager, inventory):
    screen.fill((50, 50, 50))

    board.render(screen)
    combat.render(screen)
    render_ui(screen, turn_manager)

    # ✅ Инвентарь ПОВЕРХ всего
    inventory.render(screen, 1280, 800)

    pygame.display.flip()


def render_ui(screen, turn_manager):
    font = pygame.font.SysFont("arial", 20)

    panel_height = 50
    panel_rect = pygame.Rect(0, 0, 1280, panel_height)
    pygame.draw.rect(screen, (20, 20, 20), panel_rect)

    if turn_manager.is_player_turn:
        turn_text = f"🟢 ВАШ ХОД #{turn_manager.turn_number}"
        hint = "WASD - движение | E - открыть | F - использовать | 1-9 - слоты | Enter - конец"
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
    board = Board(width=32, height=24, tile_size=64, sprite_loader=loader)
    combat = CombatSystem()

    # ✅ Инвентарь игрока
    inventory = Inventory()

    # ✅ Стартовый предмет в инвентаре — маленький меч
    starter_sword = Item("Ржавый меч", "weapon", "+3 урона", damage_bonus=3)
    inventory.add_item(starter_sword)

    # Стартовое зелье
    starter_potion = Item("Зелье лечения", "potion", "+30 HP", heal_amount=30)
    starter_potion.count = 3
    inventory.add_item(starter_potion)

    # Игрок
    player = Unit(
        x=2, y=2, name="Игрок-Воин", hp=150, attack=30, move_range=3,
        team="player", unit_type="warrior",
        sprite=loader.get("tile_0085.png")
    )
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
        running = handle_events(board, player, combat, turn_manager, inventory)
        combat.update()
        render(screen, board, combat, turn_manager, inventory)
        clock.tick(FPS)

    pygame.quit()
    sys.exit()