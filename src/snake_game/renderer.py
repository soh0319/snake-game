"""Retro 8-bit pixel arcade renderer for the Snake game."""

from __future__ import annotations

import pygame

from snake_game.config import (
    BOARD_HEIGHT,
    BOARD_WIDTH,
    CELL_SIZE,
    GOLDEN_BLINK_THRESHOLD_SEC,
    GOLDEN_FOOD_DURATION_SEC,
    GRID_COLS,
    GRID_ROWS,
    HUD_HEIGHT,
    SPEED_PROFILES,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
    Palette,
)
from snake_game.engine import SnakeGameEngine
from snake_game.models import Difficulty, Direction, GameMode, GameStatus, Point

PX = 2  # 2x2 screen pixels per retro pixel art unit (14x14 units per 28px cell)


class PixelRenderer:
    """Draws the 8-bit arcade HUD, playfield, pixel sprites, and overlays."""

    def __init__(self, surface: pygame.Surface) -> None:
        self.surface = surface
        self.font_title = self._load_font(42, bold=True)
        self.font_heading = self._load_font(26, bold=True)
        self.font_hud = self._load_font(20, bold=True)
        self.font_body = self._load_font(16, bold=True)
        self.font_small = self._load_font(13, bold=False)

    @staticmethod
    def _load_font(size: int, bold: bool = False) -> pygame.font.Font:
        for family in ("Menlo", "Monaco", "Courier New", "monospace"):
            matched = pygame.font.match_font(family, bold=bold)
            if matched:
                return pygame.font.Font(matched, size)
        return pygame.font.Font(None, size)

    def render(
        self,
        engine: SnakeGameEngine,
        elapsed_sec: float,
        menu_cursor: int = 0,
        muted: bool = False,
    ) -> None:
        """Render the complete frame for the current engine state."""
        self.surface.fill(Palette.BG_BLACK)
        self._draw_hud(engine, muted)
        self._draw_board_grid_and_border(engine.mode)
        self._draw_foods(engine, elapsed_sec)
        self._draw_snake(engine, elapsed_sec)

        if engine.status is GameStatus.MENU:
            self._draw_menu_overlay(engine, menu_cursor, elapsed_sec)
        elif engine.status is GameStatus.PAUSED:
            self._draw_pause_overlay()
        elif engine.status is GameStatus.GAME_OVER:
            self._draw_end_overlay(engine, victory=False, elapsed_sec=elapsed_sec)
        elif engine.status is GameStatus.VICTORY:
            self._draw_end_overlay(engine, victory=True, elapsed_sec=elapsed_sec)

    def _cell_origin(self, pt: Point) -> tuple[int, int]:
        return pt.x * CELL_SIZE, HUD_HEIGHT + pt.y * CELL_SIZE

    def _draw_hud(self, engine: SnakeGameEngine, muted: bool) -> None:
        pygame.draw.rect(self.surface, Palette.HUD_BG, (0, 0, WINDOW_WIDTH, HUD_HEIGHT))
        pygame.draw.line(
            self.surface,
            Palette.HUD_BORDER,
            (0, HUD_HEIGHT - 2),
            (WINDOW_WIDTH, HUD_HEIGHT - 2),
            2,
        )

        # Left column: Score & High Score
        score_label = self.font_small.render("SCORE", False, Palette.TEXT_MUTED)
        score_val = self.font_hud.render(f"{engine.score:05d}", False, Palette.TEXT_GREEN)
        self.surface.blit(score_label, (18, 12))
        self.surface.blit(score_val, (18, 30))

        best_label = self.font_small.render("BEST", False, Palette.TEXT_MUTED)
        best_val = self.font_hud.render(f"{engine.high_score:05d}", False, Palette.TEXT_GOLD)
        self.surface.blit(best_label, (124, 12))
        self.surface.blit(best_val, (124, 30))

        # Center column: Mode, Speed, and active Golden Apple timer
        mode_color = Palette.BORDER_CLASSIC if engine.mode is GameMode.CLASSIC else Palette.BORDER_WRAP
        mode_text = "MODE: CLASSIC" if engine.mode is GameMode.CLASSIC else "MODE: WRAP"
        speed_label = SPEED_PROFILES[engine.difficulty].label
        info_surf = self.font_body.render(
            f"{mode_text}  |  {speed_label} ({engine.current_tps:.1f}/s)",
            False,
            mode_color,
        )
        self.surface.blit(info_surf, (236, 14))

        if engine.golden_food is not None and engine.golden_timer > 0:
            ratio = max(0.0, min(1.0, engine.golden_timer / GOLDEN_FOOD_DURATION_SEC))
            bar_x, bar_y, bar_w, bar_h = 236, 44, 210, 14
            pygame.draw.rect(self.surface, Palette.BG_BLACK, (bar_x, bar_y, bar_w, bar_h))
            pygame.draw.rect(self.surface, Palette.GOLD_APPLE_DARK, (bar_x, bar_y, bar_w, bar_h), 2)
            fill_w = max(0, int((bar_w - 4) * ratio))
            bar_color = Palette.RED_APPLE if engine.golden_timer <= GOLDEN_BLINK_THRESHOLD_SEC else Palette.GOLD_APPLE
            if fill_w > 0:
                pygame.draw.rect(self.surface, bar_color, (bar_x + 2, bar_y + 2, fill_w, bar_h - 4))
            bonus_txt = self.font_small.render(
                f"GOLD {engine.golden_timer:0.1f}s", False, Palette.TEXT_GOLD
            )
            self.surface.blit(bonus_txt, (bar_x + bar_w + 8, bar_y))
        else:
            controls_txt = self.font_small.render(
                "[P] PAUSE   [R] RESTART   [ESC] MENU", False, Palette.TEXT_MUTED
            )
            self.surface.blit(controls_txt, (236, 44))

        # Right column: Audio status
        sfx_text = "SFX: OFF" if muted else "SFX: ON"
        sfx_color = Palette.TEXT_RED if muted else Palette.TEXT_CYAN
        sfx_surf = self.font_small.render(sfx_text, False, sfx_color)
        mute_hint = self.font_small.render("[M] MUTE", False, Palette.TEXT_MUTED)
        self.surface.blit(sfx_surf, (WINDOW_WIDTH - sfx_surf.get_width() - 18, 16))
        self.surface.blit(mute_hint, (WINDOW_WIDTH - mute_hint.get_width() - 18, 44))

    def _draw_board_grid_and_border(self, mode: GameMode) -> None:
        for col in range(1, GRID_COLS):
            x = col * CELL_SIZE
            pygame.draw.line(
                self.surface,
                Palette.GRID_LINE,
                (x, HUD_HEIGHT),
                (x, WINDOW_HEIGHT),
                1,
            )
        for row in range(1, GRID_ROWS):
            y = HUD_HEIGHT + row * CELL_SIZE
            pygame.draw.line(
                self.surface,
                Palette.GRID_LINE,
                (0, y),
                (BOARD_WIDTH, y),
                1,
            )

        border_rect = pygame.Rect(0, HUD_HEIGHT, BOARD_WIDTH, BOARD_HEIGHT)
        if mode is GameMode.CLASSIC:
            pygame.draw.rect(self.surface, Palette.BORDER_CLASSIC, border_rect, 3)
        else:
            # Dashed cyan border indicates wrap-around edges
            dash = 14
            gap = 10
            for x in range(0, BOARD_WIDTH, dash + gap):
                seg = min(dash, BOARD_WIDTH - x)
                pygame.draw.rect(self.surface, Palette.BORDER_WRAP, (x, HUD_HEIGHT, seg, 3))
                pygame.draw.rect(self.surface, Palette.BORDER_WRAP, (x, WINDOW_HEIGHT - 3, seg, 3))
            for y in range(HUD_HEIGHT, WINDOW_HEIGHT, dash + gap):
                seg = min(dash, WINDOW_HEIGHT - y)
                pygame.draw.rect(self.surface, Palette.BORDER_WRAP, (0, y, 3, seg))
                pygame.draw.rect(self.surface, Palette.BORDER_WRAP, (BOARD_WIDTH - 3, y, 3, seg))

    def _draw_apple_sprite(
        self,
        pt: Point,
        body_color: tuple[int, int, int],
        shade_color: tuple[int, int, int],
        highlight_color: tuple[int, int, int],
    ) -> None:
        x0, y0 = self._cell_origin(pt)
        # Stem + leaf
        pygame.draw.rect(self.surface, Palette.GOLD_APPLE_DARK, (x0 + 6 * PX, y0 + 1 * PX, 2 * PX, 2 * PX))
        pygame.draw.rect(self.surface, Palette.APPLE_LEAF, (x0 + 8 * PX, y0 + 1 * PX, 3 * PX, 2 * PX))

        # Pixel apple body (rounded 8-bit silhouette)
        pygame.draw.rect(self.surface, body_color, (x0 + 3 * PX, y0 + 3 * PX, 8 * PX, 9 * PX))
        pygame.draw.rect(self.surface, body_color, (x0 + 2 * PX, y0 + 4 * PX, 10 * PX, 7 * PX))
        # Bottom shading
        pygame.draw.rect(self.surface, shade_color, (x0 + 3 * PX, y0 + 10 * PX, 8 * PX, 2 * PX))
        pygame.draw.rect(self.surface, shade_color, (x0 + 9 * PX, y0 + 5 * PX, 3 * PX, 5 * PX))
        # Top-left pixel highlight
        pygame.draw.rect(self.surface, highlight_color, (x0 + 4 * PX, y0 + 5 * PX, 2 * PX, 2 * PX))

    def _draw_foods(self, engine: SnakeGameEngine, elapsed_sec: float) -> None:
        if engine.normal_food is not None:
            self._draw_apple_sprite(
                engine.normal_food,
                Palette.RED_APPLE,
                Palette.RED_APPLE_DARK,
                Palette.RED_APPLE_HIGHLIGHT,
            )

        if engine.golden_food is not None:
            # Blink faster right before expiration
            if engine.golden_timer <= GOLDEN_BLINK_THRESHOLD_SEC:
                visible = int(elapsed_sec * 10) % 2 == 0
                if not visible:
                    return
            shimmer = int(elapsed_sec * 6) % 2 == 0
            body = Palette.GOLD_APPLE_BRIGHT if shimmer else Palette.GOLD_APPLE
            self._draw_apple_sprite(
                engine.golden_food,
                body,
                Palette.GOLD_APPLE_DARK,
                Palette.TEXT_WHITE,
            )

    def _draw_snake(self, engine: SnakeGameEngine, elapsed_sec: float) -> None:
        segments = list(engine.snake)
        if not segments:
            return

        # Body & tail first (back to front)
        total = len(segments)
        for idx in range(total - 1, 0, -1):
            pt = segments[idx]
            x0, y0 = self._cell_origin(pt)
            is_tail = idx == total - 1
            color = Palette.SNAKE_BODY_A if idx % 2 == 1 else Palette.SNAKE_BODY_B
            inset = 4 if is_tail else 2
            size = CELL_SIZE - inset * 2
            pygame.draw.rect(self.surface, Palette.SNAKE_OUTLINE, (x0 + inset - 1, y0 + inset - 1, size + 2, size + 2))
            pygame.draw.rect(self.surface, color, (x0 + inset, y0 + inset, size, size))
            if not is_tail:
                pygame.draw.rect(self.surface, Palette.SNAKE_HEAD, (x0 + 5, y0 + 5, 4, 4))

        # Head
        head = segments[0]
        hx, hy = self._cell_origin(head)
        pygame.draw.rect(self.surface, Palette.SNAKE_OUTLINE, (hx + 1, hy + 1, CELL_SIZE - 2, CELL_SIZE - 2))
        pygame.draw.rect(self.surface, Palette.SNAKE_HEAD, (hx + 2, hy + 2, CELL_SIZE - 4, CELL_SIZE - 4))

        # Eyes positioned by heading direction
        eye_offsets: dict[Direction, tuple[tuple[int, int], tuple[int, int]]] = {
            Direction.RIGHT: ((hx + 17, hy + 6), (hx + 17, hy + 17)),
            Direction.LEFT: ((hx + 6, hy + 6), (hx + 6, hy + 17)),
            Direction.UP: ((hx + 6, hy + 6), (hx + 17, hy + 6)),
            Direction.DOWN: ((hx + 6, hy + 17), (hx + 17, hy + 17)),
        }
        for ex, ey in eye_offsets[engine.direction]:
            pygame.draw.rect(self.surface, Palette.SNAKE_EYE, (ex, ey, 5, 5))

        # Flickering pixel tongue while actively playing
        if engine.status is GameStatus.PLAYING and int(elapsed_sec * 4) % 3 == 0:
            dx, dy = engine.direction.dx, engine.direction.dy
            tx = hx + CELL_SIZE // 2 - 2 + dx * 14
            ty = hy + CELL_SIZE // 2 - 2 + dy * 14
            pygame.draw.rect(self.surface, Palette.SNAKE_TONGUE, (tx, ty, 4, 4))

    def _draw_centered_card(self, width: int, height: int, border_color: tuple[int, int, int]) -> pygame.Rect:
        dim = pygame.Surface((BOARD_WIDTH, BOARD_HEIGHT), pygame.SRCALPHA)
        dim.fill(Palette.OVERLAY_BG)
        self.surface.blit(dim, (0, HUD_HEIGHT))

        rect = pygame.Rect(
            (BOARD_WIDTH - width) // 2,
            HUD_HEIGHT + (BOARD_HEIGHT - height) // 2,
            width,
            height,
        )
        # 8-bit hard drop shadow
        pygame.draw.rect(self.surface, Palette.BG_BLACK, rect.move(6, 6))
        pygame.draw.rect(self.surface, Palette.CARD_BG, rect)
        pygame.draw.rect(self.surface, border_color, rect, 3)
        return rect

    def _blit_centered(
        self,
        font: pygame.font.Font,
        text: str,
        color: tuple[int, int, int],
        y: int,
        shadow: bool = False,
    ) -> None:
        if shadow:
            s_surf = font.render(text, False, Palette.BG_BLACK)
            self.surface.blit(s_surf, ((WINDOW_WIDTH - s_surf.get_width()) // 2 + 2, y + 2))
        surf = font.render(text, False, color)
        self.surface.blit(surf, ((WINDOW_WIDTH - surf.get_width()) // 2, y))

    def _draw_menu_overlay(
        self, engine: SnakeGameEngine, menu_cursor: int, elapsed_sec: float
    ) -> None:
        card = self._draw_centered_card(490, 390, Palette.SNAKE_HEAD)
        top = card.top

        self._blit_centered(self.font_title, "8-BIT SNAKE", Palette.SNAKE_HEAD, top + 24, shadow=True)
        self._blit_centered(self.font_small, "RETRO ARCADE EDITION", Palette.TEXT_GOLD, top + 76)

        mode_selected = menu_cursor == 0
        diff_selected = menu_cursor == 1

        mode_prefix = "> " if mode_selected else "  "
        mode_color = Palette.TEXT_CYAN if mode_selected else Palette.TEXT_WHITE
        mode_line = f"{mode_prefix}MODE:  < {engine.mode.label} >"
        self._blit_centered(self.font_body, mode_line, mode_color, top + 128)

        diff_prefix = "> " if diff_selected else "  "
        diff_color = Palette.TEXT_CYAN if diff_selected else Palette.TEXT_WHITE
        diff_label = SPEED_PROFILES[engine.difficulty].label
        diff_line = f"{diff_prefix}SPEED: < {diff_label} >"
        self._blit_centered(self.font_body, diff_line, diff_color, top + 166)

        self._blit_centered(
            self.font_body,
            f"HIGH SCORE: {engine.high_score:05d}",
            Palette.TEXT_GOLD,
            top + 218,
        )

        # Blinking arcade start prompt
        if int(elapsed_sec * 2.5) % 2 == 0:
            self._blit_centered(
                self.font_heading,
                "PRESS ENTER TO START",
                Palette.TEXT_GREEN,
                top + 266,
            )

        self._blit_centered(
            self.font_small,
            "UP/DOWN: SELECT   LEFT/RIGHT: CHANGE",
            Palette.TEXT_MUTED,
            top + 322,
        )
        self._blit_centered(
            self.font_small,
            "WASD / ARROWS: MOVE   P: PAUSE   M: MUTE",
            Palette.TEXT_MUTED,
            top + 346,
        )

    def _draw_pause_overlay(self) -> None:
        card = self._draw_centered_card(380, 190, Palette.TEXT_CYAN)
        top = card.top
        self._blit_centered(self.font_title, "PAUSED", Palette.TEXT_CYAN, top + 30, shadow=True)
        self._blit_centered(self.font_body, "SPACE / P : RESUME", Palette.TEXT_WHITE, top + 96)
        self._blit_centered(self.font_body, "R : RESTART   ESC : MENU", Palette.TEXT_MUTED, top + 130)

    def _draw_end_overlay(
        self, engine: SnakeGameEngine, victory: bool, elapsed_sec: float
    ) -> None:
        border_color = Palette.TEXT_GOLD if victory else Palette.TEXT_RED
        card = self._draw_centered_card(430, 260, border_color)
        top = card.top

        title = "YOU WIN!" if victory else "GAME OVER"
        self._blit_centered(self.font_title, title, border_color, top + 24, shadow=True)

        self._blit_centered(
            self.font_heading,
            f"SCORE: {engine.score:05d}",
            Palette.TEXT_WHITE,
            top + 86,
        )
        self._blit_centered(
            self.font_body,
            f"BEST:  {engine.high_score:05d}",
            Palette.TEXT_GOLD,
            top + 124,
        )

        if engine.is_new_record and int(elapsed_sec * 4) % 2 == 0:
            self._blit_centered(
                self.font_body,
                "* NEW HIGH SCORE! *",
                Palette.TEXT_GREEN,
                top + 160,
            )

        self._blit_centered(
            self.font_body,
            "ENTER / R : PLAY AGAIN",
            Palette.TEXT_CYAN,
            top + 200,
        )
        self._blit_centered(
            self.font_small,
            "ESC : BACK TO MENU",
            Palette.TEXT_MUTED,
            top + 228,
        )
