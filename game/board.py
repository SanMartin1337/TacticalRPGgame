import pygame
from typing import List, Tuple, Optional

class Tile:
    def __init__(self, x: int, y: int, tile_type: str = "grass"):
        self.x = x
        self.y = y