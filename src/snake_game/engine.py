"""Pure, framework-agnostic game engine for Snake."""

from __future__ import annotations

import random
from collections import deque
from typing import Optional

from snake_game.config import (
    GOLDEN_FOOD_DURATION_SEC,
    GOLDEN_FOOD_POINTS,
    GOLDEN_TRIGGER_INTERVAL,
    GRID_COLS,
    GRID_ROWS,
    MAX_INPUT_QUEUE,
    NORMAL_FOOD_POINTS,
    SPEED_PROFILES,
)
from snake_game.models import (
    Difficulty,
    Direction,
    GameMode,
    GameStatus,
    Point,
    StepEvents,
)
from snake_game.storage import HighScoreStore


class SnakeGameEngine:
    """Encapsulates all Snake gameplay rules, timing, and state transitions."""

    def __init__(
        self,
        cols: int = GRID_COLS,
        rows: int = GRID_ROWS,
        score_store: Optional[HighScoreStore] = None,
        rng: Optional[random.Random] = None,
    ) -> None:
        self.cols = cols
        self.rows = rows
        self.score_store = score_store
        self.rng = rng or random.Random()

        self.mode: GameMode = GameMode.CLASSIC
        self.difficulty: Difficulty = Difficulty.NORMAL
        self.status: GameStatus = GameStatus.MENU

        self.snake: deque[Point] = deque()
        self.direction: Direction = Direction.RIGHT
        self.input_queue: deque[Direction] = deque()

        self.normal_food: Optional[Point] = None
        self.golden_food: Optional[Point] = None
        self.golden_timer: float = 0.0

        self.score: int = 0
        self.foods_eaten: int = 0
        self.high_score: int = 0
        self.is_new_record: bool = False
        self._tick_accumulator: float = 0.0

        self._reset_board(keep_menu=True)

    @property
    def current_tps(self) -> float:
        """Current movement rate in grid steps per second."""
        profile = SPEED_PROFILES[self.difficulty]
        return min(
            profile.max_tps,
            profile.base_tps + self.foods_eaten * profile.accel_per_food,
        )

    @property
    def step_interval(self) -> float:
        """Seconds per grid step."""
        return 1.0 / self.current_tps

    def _load_high_score(self) -> int:
        if self.score_store is None:
            return 0
        return self.score_store.get(self.mode, self.difficulty)

    def _reset_board(self, keep_menu: bool = False) -> None:
        center_x = self.cols // 2
        center_y = self.rows // 2
        self.snake = deque(
            [
                Point(center_x, center_y),
                Point(center_x - 1, center_y),
                Point(center_x - 2, center_y),
            ]
        )
        self.direction = Direction.RIGHT
        self.input_queue.clear()
        self.score = 0
        self.foods_eaten = 0
        self.golden_food = None
        self.golden_timer = 0.0
        self._tick_accumulator = 0.0
        self.is_new_record = False
        self.high_score = self._load_high_score()
        self.normal_food = self._spawn_food()
        self.status = GameStatus.MENU if keep_menu else GameStatus.PLAYING

    def set_mode(self, mode: GameMode) -> None:
        """Select border mode and refresh displayed high score."""
        self.mode = mode
        self.high_score = self._load_high_score()

    def set_difficulty(self, difficulty: Difficulty) -> None:
        """Select initial speed tier and refresh displayed high score."""
        self.difficulty = difficulty
        self.high_score = self._load_high_score()

    def start_game(self) -> None:
        """Start a fresh round with the currently selected mode and difficulty."""
        self._reset_board(keep_menu=False)

    def return_to_menu(self) -> None:
        """Return to the start menu and reset the preview board."""
        self._reset_board(keep_menu=True)

    def toggle_pause(self) -> None:
        """Toggle between PLAYING and PAUSED states."""
        if self.status is GameStatus.PLAYING:
            self.status = GameStatus.PAUSED
        elif self.status is GameStatus.PAUSED:
            self.status = GameStatus.PLAYING

    def enqueue_direction(self, new_dir: Direction) -> bool:
        """Buffer a turn command (up to MAX_INPUT_QUEUE) preventing 180-degree reversals."""
        if self.status is not GameStatus.PLAYING:
            return False
        if len(self.input_queue) >= MAX_INPUT_QUEUE:
            return False
        reference = self.input_queue[-1] if self.input_queue else self.direction
        if new_dir == reference or new_dir.is_opposite(reference):
            return False
        self.input_queue.append(new_dir)
        return True

    def _free_cells(self) -> list[Point]:
        occupied = set(self.snake)
        if self.normal_food is not None:
            occupied.add(self.normal_food)
        if self.golden_food is not None:
            occupied.add(self.golden_food)
        return [
            Point(x, y)
            for y in range(self.rows)
            for x in range(self.cols)
            if Point(x, y) not in occupied
        ]

    def _spawn_food(self) -> Optional[Point]:
        free = self._free_cells()
        if not free:
            return None
        return self.rng.choice(free)

    def _finalize_score(self) -> bool:
        if self.score > self.high_score:
            self.high_score = self.score
            self.is_new_record = True
        if self.score_store is not None:
            saved_new = self.score_store.update(self.mode, self.difficulty, self.score)
            self.is_new_record = self.is_new_record or saved_new
        return self.is_new_record

    def update(self, dt: float) -> StepEvents:
        """Advance timers and step movement according to elapsed seconds *dt*."""
        events = StepEvents()
        if self.status is not GameStatus.PLAYING or dt <= 0:
            return events

        if self.golden_food is not None:
            self.golden_timer -= dt
            if self.golden_timer <= 0:
                self.golden_food = None
                self.golden_timer = 0.0
                events.golden_expired = True

        self._tick_accumulator += dt
        while self._tick_accumulator >= self.step_interval and self.status is GameStatus.PLAYING:
            self._tick_accumulator -= self.step_interval
            events.merge(self.step())

        return events

    def step(self) -> StepEvents:
        """Execute one discrete grid movement tick."""
        events = StepEvents()
        if self.status is not GameStatus.PLAYING:
            return events

        if self.input_queue:
            self.direction = self.input_queue.popleft()

        head = self.snake[0]
        next_x = head.x + self.direction.dx
        next_y = head.y + self.direction.dy

        if self.mode is GameMode.WRAP:
            next_x %= self.cols
            next_y %= self.rows
        elif not (0 <= next_x < self.cols and 0 <= next_y < self.rows):
            self.status = GameStatus.GAME_OVER
            events.game_over = True
            events.new_high_score = self._finalize_score()
            return events

        next_head = Point(next_x, next_y)
        ate_normal = next_head == self.normal_food
        ate_golden = next_head == self.golden_food

        # Tail vacates its cell on non-eating moves, so stepping into the tail tip is legal.
        body_to_check = self.snake if (ate_normal or ate_golden) else list(self.snake)[:-1]
        if next_head in body_to_check:
            self.status = GameStatus.GAME_OVER
            events.game_over = True
            events.new_high_score = self._finalize_score()
            return events

        self.snake.appendleft(next_head)
        events.moved = True

        if not (ate_normal or ate_golden):
            self.snake.pop()
            return events

        if ate_normal:
            self.score += NORMAL_FOOD_POINTS
            self.foods_eaten += 1
            events.ate_normal = True
            self.normal_food = self._spawn_food()

            if self.normal_food is None and len(self.snake) >= self.cols * self.rows:
                self.status = GameStatus.VICTORY
                events.victory = True
                events.new_high_score = self._finalize_score()
                return events

            if (
                self.foods_eaten % GOLDEN_TRIGGER_INTERVAL == 0
                and self.golden_food is None
            ):
                spawned = self._spawn_food()
                if spawned is not None:
                    self.golden_food = spawned
                    self.golden_timer = GOLDEN_FOOD_DURATION_SEC
                    events.golden_spawned = True

        if ate_golden:
            self.score += GOLDEN_FOOD_POINTS
            self.golden_food = None
            self.golden_timer = 0.0
            events.ate_golden = True
            if self.normal_food is None and len(self.snake) >= self.cols * self.rows:
                self.status = GameStatus.VICTORY
                events.victory = True
                events.new_high_score = self._finalize_score()
                return events

        if self.score > self.high_score:
            self.high_score = self.score
            self.is_new_record = True
            events.new_high_score = True
            if self.score_store is not None:
                self.score_store.update(self.mode, self.difficulty, self.score)

        return events
