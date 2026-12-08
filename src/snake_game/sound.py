"""Programmatic 8-bit chiptune sound synthesizer using pygame.mixer."""

from __future__ import annotations

import array
import math
import random
from typing import Optional

import pygame

SAMPLE_RATE = 22050
MAX_AMP = 32767


def _square_tone(
    freq_hz: float,
    duration_sec: float,
    volume: float = 0.25,
    duty: float = 0.5,
) -> list[int]:
    """Generate a single square-wave note with a short decay envelope."""
    total_samples = max(1, int(SAMPLE_RATE * duration_sec))
    samples: list[int] = []
    fade_len = max(1, int(total_samples * 0.2))
    for i in range(total_samples):
        if freq_hz <= 0:
            val = 0.0
        else:
            phase = (i * freq_hz / SAMPLE_RATE) % 1.0
            val = 1.0 if phase < duty else -1.0
        env = 1.0
        if i >= total_samples - fade_len:
            env = (total_samples - i) / fade_len
        samples.append(int(val * env * volume * MAX_AMP))
    return samples


def _noise_burst(duration_sec: float, volume: float = 0.22) -> list[int]:
    """Generate a decaying retro noise burst."""
    total_samples = max(1, int(SAMPLE_RATE * duration_sec))
    rng = random.Random(42)
    samples: list[int] = []
    for i in range(total_samples):
        env = 1.0 - (i / total_samples)
        val = rng.uniform(-1.0, 1.0)
        samples.append(int(val * env * volume * MAX_AMP))
    return samples


def _build_sound(notes: list[tuple[float, float]], volume: float = 0.24) -> pygame.mixer.Sound:
    """Concatenate (freq_hz, duration_sec) notes into a pygame Sound."""
    pcm: list[int] = []
    for freq, dur in notes:
        pcm.extend(_square_tone(freq, dur, volume=volume))
    buf = array.array("h", pcm)
    return pygame.mixer.Sound(buffer=buf.tobytes())


def _build_game_over_sound() -> pygame.mixer.Sound:
    """Build a classic descending 8-bit game-over cue."""
    pcm = _noise_burst(0.06, volume=0.22)
    for freq, dur in [(392.0, 0.11), (349.23, 0.11), (311.13, 0.12), (261.63, 0.26)]:
        pcm.extend(_square_tone(freq, dur, volume=0.22))
    buf = array.array("h", pcm)
    return pygame.mixer.Sound(buffer=buf.tobytes())


class SoundEffects:
    """Manages synthesized 8-bit sound effects with safe fallback if audio fails."""

    def __init__(self, enabled: bool = True) -> None:
        self.muted: bool = not enabled
        self.available: bool = False
        self._sounds: dict[str, pygame.mixer.Sound] = {}

        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=SAMPLE_RATE, size=-16, channels=1, buffer=512)
            self._sounds = {
                "eat_normal": _build_sound([(523.25, 0.045), (659.25, 0.06)], volume=0.20),
                "eat_golden": _build_sound(
                    [(523.25, 0.045), (659.25, 0.045), (783.99, 0.045), (1046.50, 0.09)],
                    volume=0.22,
                ),
                "golden_spawn": _build_sound(
                    [(392.0, 0.05), (493.88, 0.05), (587.33, 0.08)],
                    volume=0.18,
                ),
                "menu_move": _build_sound([(440.0, 0.03)], volume=0.14),
                "menu_confirm": _build_sound([(523.25, 0.05), (783.99, 0.08)], volume=0.20),
                "game_over": _build_game_over_sound(),
                "victory": _build_sound(
                    [
                        (523.25, 0.08),
                        (659.25, 0.08),
                        (783.99, 0.08),
                        (1046.50, 0.18),
                    ],
                    volume=0.22,
                ),
            }
            self.available = True
        except pygame.error:
            self.available = False

    def toggle_mute(self) -> bool:
        """Toggle mute state and return the new muted boolean."""
        self.muted = not self.muted
        return self.muted

    def play(self, name: str) -> None:
        """Play a named sound effect if audio is available and unmuted."""
        if self.muted or not self.available:
            return
        sound: Optional[pygame.mixer.Sound] = self._sounds.get(name)
        if sound is not None:
            sound.play()
