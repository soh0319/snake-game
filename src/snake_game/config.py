"""Configuration constants, grid dimensions, speed curves, and 8-bit color palette."""

from dataclasses import dataclass

from snake_game.models import Difficulty

GRID_COLS = 24
GRID_ROWS = 20
CELL_SIZE = 28

HUD_HEIGHT = 80
BOARD_WIDTH = GRID_COLS * CELL_SIZE  # 672
BOARD_HEIGHT = GRID_ROWS * CELL_SIZE  # 560
WINDOW_WIDTH = BOARD_WIDTH  # 672
WINDOW_HEIGHT = HUD_HEIGHT + BOARD_HEIGHT  # 640

FPS = 60
MAX_INPUT_QUEUE = 2

NORMAL_FOOD_POINTS = 10
GOLDEN_FOOD_POINTS = 50
GOLDEN_TRIGGER_INTERVAL = 5
GOLDEN_FOOD_DURATION_SEC = 8.0
GOLDEN_BLINK_THRESHOLD_SEC = 2.5

HIGH_SCORE_FILENAME = "highscores.json"


@dataclass(frozen=True)
class SpeedProfile:
    """Movement speed curve parameters (in grid steps per second)."""

    label: str
    base_tps: float
    accel_per_food: float
    max_tps: float


SPEED_PROFILES: dict[Difficulty, SpeedProfile] = {
    Difficulty.SLOW: SpeedProfile(
        label="SLOW",
        base_tps=6.5,
        accel_per_food=0.18,
        max_tps=13.5,
    ),
    Difficulty.NORMAL: SpeedProfile(
        label="NORMAL",
        base_tps=9.0,
        accel_per_food=0.22,
        max_tps=16.5,
    ),
    Difficulty.FAST: SpeedProfile(
        label="FAST",
        base_tps=12.0,
        accel_per_food=0.25,
        max_tps=20.0,
    ),
}


class Palette:
    """Classic 8-bit arcade high-contrast color palette."""

    BG_BLACK = (10, 10, 16)
    HUD_BG = (18, 20, 32)
    HUD_BORDER = (62, 74, 110)
    GRID_LINE = (22, 25, 36)

    BORDER_CLASSIC = (255, 68, 84)
    BORDER_WRAP = (41, 220, 255)

    SNAKE_HEAD = (48, 255, 112)
    SNAKE_BODY_A = (0, 214, 72)
    SNAKE_BODY_B = (0, 174, 56)
    SNAKE_OUTLINE = (8, 54, 24)
    SNAKE_EYE = (10, 10, 16)
    SNAKE_TONGUE = (255, 64, 80)

    RED_APPLE = (255, 46, 64)
    RED_APPLE_DARK = (180, 20, 38)
    RED_APPLE_HIGHLIGHT = (255, 178, 184)
    APPLE_LEAF = (88, 238, 88)

    GOLD_APPLE = (255, 212, 0)
    GOLD_APPLE_DARK = (196, 136, 0)
    GOLD_APPLE_BRIGHT = (255, 248, 176)

    TEXT_WHITE = (244, 244, 248)
    TEXT_MUTED = (146, 156, 186)
    TEXT_GREEN = (48, 255, 112)
    TEXT_GOLD = (255, 212, 0)
    TEXT_RED = (255, 68, 84)
    TEXT_CYAN = (41, 220, 255)

    OVERLAY_BG = (8, 10, 18, 216)
    CARD_BG = (20, 24, 38)
    CARD_BORDER = (82, 96, 140)
