from __future__ import annotations
from dataclasses import dataclass
from enum import Enum
import random
from typing import Final

from .config import GameMode, HandlingConfig
from .srs import (
    PIECE_KINDS,
    SPAWN_OFFSET,
    T_CORNERS,
    T_FRONT_CORNERS,
    PieceKind,
    get_kicks,
    piece_cells,
)

BOARD_WIDTH: Final[int] = 10
VISIBLE_HEIGHT: Final[int] = 20
BUFFER_HEIGHT: Final[int] = 20
TOTAL_HEIGHT: Final[int] = VISIBLE_HEIGHT + BUFFER_HEIGHT


SPRINT_GOAL_LINES: Final[int] = 40
ULTRA_DURATION_S: Final[float] = 120.0
LINES_PER_LEVEL: Final[int] = 10
MAX_LEVEL: Final[int] = 15
LINE_CLEAR_FLASH_S: Final[float] = 0.14
CALLOUT_DURATION_S: Final[float] = 1.6


class GamePhase(str, Enum):
        TITLE = "title"
        PLAYING = "playing"
        PAUSED = "paused"
        GAME_OVER = "game_over"
        VICTORY = "victory"


@dataclass

class ActivePiece:
    kind: PieceKind
    rotation: int
    x: int
    y: int
    lowest_y: int
    lock_timer: float = 0.0
    lock_resets: int = 0
    grounded: bool = False 
    last_action_rotate: bool = False
    last_kick_index: int = 0
    last_rotate_delta: int = 0

    def cells(self) -> tuple[tuple[int, int], ...]:
        return piece_cells(self.kind, self.rotation, self.x, self.y)


@dataclass(frozen=True)

class RunSnapshot:
    mode: GameMode
    won: bool
    score: int
    lines: int
    level: int
    elapsed_s: float
    pieces_locked: int
    pps: float
    tetrises: int
    tspins: int
    tspin_minis: int
    perfect_clears: int
    max_combo: int
    max_b2b: int
    reason: str
    is_new_best: bool = False


def gravity_interval(level: int) -> float:
    lv = max(1, min(MAX_LEVEL, level))
    return (0.8 - ((lv - 1) * 0.007)) ** (lv - 1)



