"""Main Pygame application loop and input controller."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional

import pygame

from snake_game.config import (
    FPS,
    HIGH_SCORE_FILENAME,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
)
from snake_game.engine import SnakeGameEngine
from snake_game.models import Difficulty, Direction, GameMode, GameStatus, StepEvents
from snake_game.renderer import PixelRenderer
from snake_game.sound import SoundEffects
from snake_game.storage import HighScoreStore

DIRECTION_KEY_MAP: dict[int, Direction] = {
    pygame.K_UP: Direction.UP,
    pygame.K_w: Direction.UP,
    pygame.K_DOWN: Direction.DOWN,
    pygame.K_s: Direction.DOWN,
    pygame.K_LEFT: Direction.LEFT,
    pygame.K_a: Direction.LEFT,
    pygame.K_RIGHT: Direction.RIGHT,
    pygame.K_d: Direction.RIGHT,
}

MODES = (GameMode.CLASSIC, GameMode.WRAP)
DIFFICULTIES = (Difficulty.SLOW, Difficulty.NORMAL, Difficulty.FAST)


def default_highscore_path() -> Path:
    """Resolve a writable path for highscores.json across source and frozen builds."""
    if getattr(sys, "frozen", False):
        return Path.home() / ".8bit-snake" / HIGH_SCORE_FILENAME
    repo_root = Path(__file__).resolve().parents[2]
    if (repo_root / "pyproject.toml").exists():
        return repo_root / HIGH_SCORE_FILENAME
    return Path.cwd() / HIGH_SCORE_FILENAME


class SnakeApp:
    """Coordinates Pygame window lifecycle, inputs, engine updates, audio, and rendering."""

    def __init__(self, score_path: Optional[Path] = None) -> None:
        pygame.init()
        pygame.display.set_caption("8-BIT SNAKE")
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        self.clock = pygame.time.Clock()

        self.store = HighScoreStore(score_path or default_highscore_path())
        self.engine = SnakeGameEngine(score_store=self.store)
        self.sound = SoundEffects(enabled=True)
        self.renderer = PixelRenderer(self.screen)

        self.menu_cursor: int = 0
        self.running: bool = True
        self.elapsed_sec: float = 0.0

    def _cycle_option(self, delta: int) -> None:
        if self.menu_cursor == 0:
            idx = MODES.index(self.engine.mode)
            self.engine.set_mode(MODES[(idx + delta) % len(MODES)])
        else:
            idx = DIFFICULTIES.index(self.engine.difficulty)
            self.engine.set_difficulty(DIFFICULTIES[(idx + delta) % len(DIFFICULTIES)])
        self.sound.play("menu_move")

    def _handle_menu_key(self, key: int) -> None:
        if key in (pygame.K_UP, pygame.K_w, pygame.K_DOWN, pygame.K_s):
            self.menu_cursor = 1 - self.menu_cursor
            self.sound.play("menu_move")
        elif key in (pygame.K_LEFT, pygame.K_a):
            self._cycle_option(-1)
        elif key in (pygame.K_RIGHT, pygame.K_d):
            self._cycle_option(1)
        elif key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            self.sound.play("menu_confirm")
            self.engine.start_game()
        elif key == pygame.K_ESCAPE:
            self.running = False

    def _handle_playing_key(self, key: int) -> None:
        if key in DIRECTION_KEY_MAP:
            self.engine.enqueue_direction(DIRECTION_KEY_MAP[key])
        elif key in (pygame.K_SPACE, pygame.K_p):
            self.engine.toggle_pause()
            self.sound.play("menu_move")
        elif key == pygame.K_r:
            self.sound.play("menu_confirm")
            self.engine.start_game()
        elif key == pygame.K_ESCAPE:
            self.sound.play("menu_move")
            self.engine.return_to_menu()

    def _handle_paused_key(self, key: int) -> None:
        if key in (pygame.K_SPACE, pygame.K_p):
            self.engine.toggle_pause()
            self.sound.play("menu_move")
        elif key == pygame.K_r:
            self.sound.play("menu_confirm")
            self.engine.start_game()
        elif key == pygame.K_ESCAPE:
            self.sound.play("menu_move")
            self.engine.return_to_menu()

    def _handle_end_key(self, key: int) -> None:
        if key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE, pygame.K_r):
            self.sound.play("menu_confirm")
            self.engine.start_game()
        elif key == pygame.K_ESCAPE:
            self.sound.play("menu_move")
            self.engine.return_to_menu()

    def handle_keydown(self, key: int) -> None:
        """Dispatch a single keydown event based on current game status."""
        if key == pygame.K_m:
            self.sound.toggle_mute()
            return

        status = self.engine.status
        if status is GameStatus.MENU:
            self._handle_menu_key(key)
        elif status is GameStatus.PLAYING:
            self._handle_playing_key(key)
        elif status is GameStatus.PAUSED:
            self._handle_paused_key(key)
        elif status in (GameStatus.GAME_OVER, GameStatus.VICTORY):
            self._handle_end_key(key)

    def _play_step_sounds(self, events: StepEvents) -> None:
        if events.victory:
            self.sound.play("victory")
            return
        if events.game_over:
            self.sound.play("game_over")
            return
        if events.ate_golden:
            self.sound.play("eat_golden")
        elif events.ate_normal:
            self.sound.play("eat_normal")
        if events.golden_spawned:
            self.sound.play("golden_spawn")

    def run(self) -> None:
        """Run the main fixed-cap frame loop until the user quits."""
        while self.running:
            dt = self.clock.tick(FPS) / 1000.0
            self.elapsed_sec += dt

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                elif event.type == pygame.KEYDOWN:
                    self.handle_keydown(event.key)

            events = self.engine.update(dt)
            self._play_step_sounds(events)

            self.renderer.render(
                self.engine,
                elapsed_sec=self.elapsed_sec,
                menu_cursor=self.menu_cursor,
                muted=self.sound.muted,
            )
            pygame.display.flip()

        pygame.quit()


def main() -> None:
    """Entry point for the `snake-game` console script."""
    SnakeApp().run()


if __name__ == "__main__":
    main()
