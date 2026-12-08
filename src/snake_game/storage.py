"""Local JSON persistence for per-(mode, difficulty) high scores."""

from __future__ import annotations

import json
from pathlib import Path

from snake_game.models import Difficulty, GameMode


class HighScoreStore:
    """Persist and query high scores keyed by game mode and difficulty."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self._scores: dict[str, int] = self._load()

    @staticmethod
    def make_key(mode: GameMode, difficulty: Difficulty) -> str:
        """Build the canonical storage key for a (mode, difficulty) pair."""
        return f"{mode.value}:{difficulty.value}"

    def _load(self) -> dict[str, int]:
        if not self.path.exists():
            return {}
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return {}
        if not isinstance(raw, dict):
            return {}
        cleaned: dict[str, int] = {}
        for key, value in raw.items():
            if isinstance(key, str) and isinstance(value, int) and not isinstance(value, bool) and value >= 0:
                cleaned[key] = value
        return cleaned

    def _save(self) -> None:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(
                json.dumps(self._scores, indent=2, sort_keys=True) + "\n",
                encoding="utf-8",
            )
        except OSError:
            # Non-fatal if filesystem is read-only.
            pass

    def get(self, mode: GameMode, difficulty: Difficulty) -> int:
        """Return the saved high score for the given mode and difficulty."""
        return self._scores.get(self.make_key(mode, difficulty), 0)

    def update(self, mode: GameMode, difficulty: Difficulty, score: int) -> bool:
        """Record *score* if it beats the current record. Return True on a new record."""
        key = self.make_key(mode, difficulty)
        current = self._scores.get(key, 0)
        if score > current:
            self._scores[key] = score
            self._save()
            return True
        return False
