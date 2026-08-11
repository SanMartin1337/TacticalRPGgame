"""
Искусственный интеллект для вражеских юнитов.
Простой ИИ: идёт к игроку, атакует если может.
"""

from typing import List, Optional
from game.units import Unit
from game.board import Board


class EnemyAI:
    """
    ИИ для управления врагами.
    """

    @staticmethod
    def take_turn(enemy: Unit, board: Board, player: Unit) -> List[dict]:
        """
        Выполняет ход врага.

        Args:
            enemy: Враг, который ходит
            board: Игровое поле
            player: Игрок (цель атаки)

        Returns:
            Список событий (для анимации)
        """
        events = []
        # LEASH-механика: враг заагрен, но игрок убежал далеко — враг успокаивается
        if enemy.is_aggro:
            if enemy.distance_to(player) > enemy.aggro_range + 3:
                enemy.is_aggro = False
                print(f" {enemy.name} успокоился и потерял вас из виду")
                enemy.end_turn()
                return events

        if not enemy.is_alive or not player.is_alive:
            return events

        @staticmethod
        def take_turn(enemy: Unit, board: Board, player: Unit) -> List[dict]:
            events = []

            if not enemy.is_alive or not player.is_alive:
                return events

            #  ПРОВЕРКА АГГРО: враг действует только если заметил игрока
            if not enemy.is_aggro:
                if enemy.distance_to(player) <= enemy.aggro_range:
                    # Игрок подошёл близко — враг замечает его!
                    enemy.is_aggro = True
                    print(f"⚠️ {enemy.name} заметил вас!")
                    events.append({"type": "aggro", "unit": enemy})
                else:
                    # Игрок далеко — враг просто стоит и ничего не делает
                    enemy.end_turn()
                    return events

        # 1. Пробуем атаковать игрока если можем
        if enemy.can_attack(player):
            events.append({
                "type": "attack",
                "attacker": enemy,
                "target": player,
                "damage": enemy.attack
            })
            player.take_damage(enemy.attack)
            enemy.has_attacked = True

            if not player.is_alive:
                events.append({"type": "death", "unit": player})
                return events

        # 2. Если не атаковали — двигаемся к игроку
        if not enemy.has_moved and not enemy.has_attacked:
            # Ищем путь к игроку (идём по move_range клеток)
            for _ in range(enemy.move_range):
                next_step = board.find_path_step(
                    enemy.x, enemy.y,
                    player.x, player.y,
                    enemy
                )

                if next_step:
                    board.move_unit(enemy, next_step[0], next_step[1])
                else:
                    break  # Путь не найден

            enemy.has_moved = True

            # 3. После движения — снова пробуем атаковать
            if enemy.can_attack(player):
                events.append({
                    "type": "attack",
                    "attacker": enemy,
                    "target": player,
                    "damage": enemy.attack
                })
                player.take_damage(enemy.attack)
                enemy.has_attacked = True

                if not player.is_alive:
                    events.append({"type": "death", "unit": player})

        # Сбрасываем состояние хода
        enemy.end_turn()

        return events