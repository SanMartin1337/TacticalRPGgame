"""
Менеджер ходов. Управляет чей сейчас ход.
"""

from typing import List
from game.units import Unit


class TurnManager:
    """
    Управляет очерёдностью ходов.
    """

    def __init__(self, player: Unit, enemies: List[Unit]):
        self.player = player
        self.enemies = enemies
        self.is_player_turn = True
        self.turn_number = 1

    def end_player_turn(self):
        """
        Завершить ход игрока.
        Сбрасывает его состояние и передаёт ход врагам.
        """
        print(f"\n===== Конец хода игрока (Ход #{self.turn_number}) =====")
        self.player.end_turn()
        self.is_player_turn = False

    def end_enemy_turns(self):
        """
        Завершить ходы всех врагов и начать новый ход игрока.
        """
        for enemy in self.enemies:
            if enemy.is_alive:
                enemy.end_turn()

        self.is_player_turn = True
        self.turn_number += 1
        print(f"\n===== Ход игрока #{self.turn_number} =====")

    def get_alive_enemies(self) -> List[Unit]:
        """Получить список живых врагов."""
        return [e for e in self.enemies if e.is_alive]