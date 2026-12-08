"""Core domain models and enums for the Snake game."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import NamedTuple


class Point(NamedTuple):
    """Discrete 2D grid coordinate."""

    x: int
    y: int


class Direction(Enum):
    """Cardinal movement directions on the grid."""

    UP = (0, -1)
    DOWN = (0, 1)
    LEFT = (-1, 0)
    RIGHT = (1, 0)

    @property
    def dx(self) -> int:
        return self.value[0]

    @property
    def dy(self) -> int:
        return self.value[1]

    def is_opposite(self, other: Direction) -> bool:
        """Return True if *other* points directly opposite to self."""
        return self.dx == -other.dx and self.dy == -other.dy


class GameMode(str, Enum):
    """Border collision behavior mode."""

    CLASSIC = "classic"
    WRAP = "wrap"

    @property
    def label(self) -> str:
        return "CLASSIC WALLS" if self is GameMode.CLASSIC else "WRAP-AROUND"


class Difficulty(str, Enum):
    """Initial game speed tier."""

    SLOW = "slow"
    NORMAL = "normal"
    FAST = "fast"


class GameStatus(str, Enum):
    """High-level game lifecycle state."""

    MENU = "menu"
    PLAYING = "playing"
    PAUSED = "paused"
    GAME_OVER = "game_over"
    VICTORY = "victory"


@dataclass
class StepEvents:
    """Events emitted during an engine update frame."""

    moved: bool = False
    ate_normal: bool = False
    ate_golden: bool = False
    golden_spawned: bool = False
    golden_expired: bool = False
    game_over: bool = False
    victory: bool = False
    new_high_score: bool = False

    def merge(self, other: StepEvents) -> None:
        """Accumulate boolean flags from another StepEvents instance."""
        self.moved = self.moved or other.moved
        self.ate_normal = self.ate_normal or other.ate_normal
        self.ate_golden = self.ate_golden or other.ate_golden
        self.golden_spawned = self.golden_spawned or other.golden_spawned
        self.golden_expired = self.golden_expired or other.golden_expired
        self.game_over = self.game_over or other.game_over
        self.victory = self.victory or other.victory
        self.new_high_score = self.new_high_score or other.new_high_score
