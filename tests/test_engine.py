"""Unit tests for the pure SnakeGameEngine rules and edge cases."""

from __future__ import annotations

import random
from collections import deque
from pathlib import Path

from snake_game.config import (
    GOLDEN_FOOD_DURATION_SEC,
    GOLDEN_FOOD_POINTS,
    GOLDEN_TRIGGER_INTERVAL,
    NORMAL_FOOD_POINTS,
    SPEED_PROFILES,
)
from snake_game.engine import SnakeGameEngine
from snake_game.models import Difficulty, Direction, GameMode, GameStatus, Point
from snake_game.storage import HighScoreStore


def make_engine(
    cols: int = 10,
    rows: int = 10,
    mode: GameMode = GameMode.CLASSIC,
    difficulty: Difficulty = Difficulty.NORMAL,
    store: HighScoreStore | None = None,
) -> SnakeGameEngine:
    engine = SnakeGameEngine(cols=cols, rows=rows, score_store=store, rng=random.Random(123))
    engine.set_mode(mode)
    engine.set_difficulty(difficulty)
    engine.start_game()
    return engine


def test_classic_wall_collision_ends_game() -> None:
    engine = make_engine(cols=6, rows=6, mode=GameMode.CLASSIC)
    engine.snake = deque([Point(5, 2), Point(4, 2), Point(3, 2)])
    engine.direction = Direction.RIGHT
    engine.normal_food = Point(0, 0)

    events = engine.step()
    assert events.game_over is True
    assert engine.status is GameStatus.GAME_OVER


def test_wrap_mode_teleports_across_all_borders() -> None:
    engine = make_engine(cols=6, rows=6, mode=GameMode.WRAP)
    engine.normal_food = Point(3, 3)

    # Right -> Left
    engine.snake = deque([Point(5, 2), Point(4, 2), Point(3, 2)])
    engine.direction = Direction.RIGHT
    engine.step()
    assert engine.status is GameStatus.PLAYING
    assert engine.snake[0] == Point(0, 2)

    # Up -> Bottom
    engine.snake = deque([Point(2, 0), Point(2, 1), Point(2, 2)])
    engine.direction = Direction.UP
    engine.step()
    assert engine.snake[0] == Point(2, 5)


def test_input_queue_buffers_two_turns_and_blocks_180_reversal() -> None:
    engine = make_engine(cols=10, rows=10)
    engine.snake = deque([Point(5, 5), Point(4, 5), Point(3, 5), Point(2, 5)])
    engine.direction = Direction.RIGHT
    engine.normal_food = Point(0, 0)

    # Direct opposite reversal is rejected
    assert engine.enqueue_direction(Direction.LEFT) is False

    # Rapid UP then LEFT within one tick is buffered cleanly (not 180 vs RIGHT->UP)
    assert engine.enqueue_direction(Direction.UP) is True
    assert engine.enqueue_direction(Direction.LEFT) is True
    # Queue full (max 2)
    assert engine.enqueue_direction(Direction.DOWN) is False

    engine.step()
    assert engine.direction is Direction.UP
    assert engine.snake[0] == Point(5, 4)

    engine.step()
    assert engine.direction is Direction.LEFT
    assert engine.snake[0] == Point(4, 4)
    assert engine.status is GameStatus.PLAYING


def test_moving_into_vacating_tail_tip_is_legal() -> None:
    engine = make_engine(cols=6, rows=6)
    # 4-cell loop where head moves into the tail's current cell
    engine.snake = deque([Point(2, 2), Point(3, 2), Point(3, 3), Point(2, 3)])
    engine.direction = Direction.DOWN
    engine.normal_food = Point(0, 0)

    events = engine.step()
    assert events.game_over is False
    assert engine.status is GameStatus.PLAYING
    assert engine.snake[0] == Point(2, 3)


def test_self_collision_ends_game() -> None:
    engine = make_engine(cols=8, rows=8)
    engine.snake = deque(
        [Point(3, 3), Point(4, 3), Point(4, 4), Point(3, 4), Point(2, 4), Point(2, 3)]
    )
    engine.direction = Direction.DOWN
    engine.normal_food = Point(0, 0)

    events = engine.step()
    assert events.game_over is True
    assert engine.status is GameStatus.GAME_OVER


def test_normal_food_and_golden_apple_lifecycle(tmp_path: Path) -> None:
    store = HighScoreStore(tmp_path / "hs.json")
    engine = make_engine(cols=16, rows=10, mode=GameMode.WRAP, store=store)

    for i in range(GOLDEN_TRIGGER_INTERVAL):
        head = engine.snake[0]
        engine.direction = Direction.RIGHT
        engine.normal_food = Point((head.x + 1) % engine.cols, head.y)
        events = engine.step()
        assert events.ate_normal is True
        if i < GOLDEN_TRIGGER_INTERVAL - 1:
            assert events.golden_spawned is False
        else:
            assert events.golden_spawned is True

    assert engine.score == GOLDEN_TRIGGER_INTERVAL * NORMAL_FOOD_POINTS
    assert engine.golden_food is not None
    assert engine.golden_timer == GOLDEN_FOOD_DURATION_SEC

    # Eat golden apple right away
    head = engine.snake[0]
    engine.golden_food = Point((head.x + 1) % engine.cols, head.y)
    engine.normal_food = Point(0, 0)
    if engine.golden_food == engine.normal_food:
        engine.normal_food = Point(1, 1)

    events = engine.step()
    assert events.ate_golden is True
    assert engine.golden_food is None
    assert engine.score == GOLDEN_TRIGGER_INTERVAL * NORMAL_FOOD_POINTS + GOLDEN_FOOD_POINTS
    assert store.get(GameMode.WRAP, Difficulty.NORMAL) == engine.score


def test_golden_apple_expires_after_duration() -> None:
    engine = make_engine(cols=10, rows=10)
    engine.golden_food = Point(0, 0)
    engine.golden_timer = 1.0
    engine.normal_food = Point(9, 9)

    events = engine.update(1.05)
    assert events.golden_expired is True
    assert engine.golden_food is None
    assert engine.golden_timer == 0.0


def test_speed_increases_with_foods_eaten_up_to_cap() -> None:
    engine = make_engine(cols=10, rows=10, difficulty=Difficulty.SLOW)
    profile = SPEED_PROFILES[Difficulty.SLOW]
    assert engine.current_tps == profile.base_tps

    engine.foods_eaten = 5
    assert engine.current_tps > profile.base_tps

    engine.foods_eaten = 1000
    assert engine.current_tps == profile.max_tps


def test_victory_when_board_is_completely_filled() -> None:
    engine = make_engine(cols=2, rows=2, mode=GameMode.CLASSIC)
    engine.snake = deque([Point(0, 0), Point(0, 1), Point(1, 1)])
    engine.direction = Direction.RIGHT
    engine.normal_food = Point(1, 0)

    events = engine.step()
    assert events.victory is True
    assert engine.status is GameStatus.VICTORY
    assert engine.normal_food is None


def test_pause_freezes_movement_and_golden_timer() -> None:
    engine = make_engine(cols=10, rows=10)
    engine.golden_food = Point(0, 0)
    engine.golden_timer = 5.0
    initial_head = engine.snake[0]

    engine.toggle_pause()
    assert engine.status is GameStatus.PAUSED
    engine.update(2.0)
    assert engine.snake[0] == initial_head
    assert engine.golden_timer == 5.0

    engine.toggle_pause()
    assert engine.status is GameStatus.PLAYING
