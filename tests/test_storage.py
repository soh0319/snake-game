"""Unit tests for HighScoreStore JSON persistence."""

from __future__ import annotations

from pathlib import Path

from snake_game.models import Difficulty, GameMode
from snake_game.storage import HighScoreStore


def test_high_scores_are_isolated_per_mode_and_difficulty(tmp_path: Path) -> None:
    path = tmp_path / "highscores.json"
    store = HighScoreStore(path)

    assert store.get(GameMode.CLASSIC, Difficulty.NORMAL) == 0
    assert store.update(GameMode.CLASSIC, Difficulty.NORMAL, 120) is True
    assert store.update(GameMode.CLASSIC, Difficulty.NORMAL, 80) is False
    assert store.update(GameMode.WRAP, Difficulty.NORMAL, 50) is True

    reloaded = HighScoreStore(path)
    assert reloaded.get(GameMode.CLASSIC, Difficulty.NORMAL) == 120
    assert reloaded.get(GameMode.WRAP, Difficulty.NORMAL) == 50
    assert reloaded.get(GameMode.CLASSIC, Difficulty.FAST) == 0


def test_corrupted_json_falls_back_gracefully(tmp_path: Path) -> None:
    path = tmp_path / "highscores.json"
    path.write_text("{broken json", encoding="utf-8")

    store = HighScoreStore(path)
    assert store.get(GameMode.CLASSIC, Difficulty.SLOW) == 0
    assert store.update(GameMode.CLASSIC, Difficulty.SLOW, 30) is True
    assert HighScoreStore(path).get(GameMode.CLASSIC, Difficulty.SLOW) == 30
