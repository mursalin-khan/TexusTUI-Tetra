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

class TetrisEngine:
    def __init__(
              self,
              handling: HandlingConfig | None = None,
              seed: int | None = None,
    ) -> None:
    
        self.handling: HandlingConfig = handling if handling is not None else HandlingConfig()
        self._base_seed = seed
        self._rng = random.Random(seed)

        self.mode: GameMode = GameMode.MARATHON       
        self.phase: GamePhase = GamePhase.TITLE 
        self.board: list[list[PieceKind | None]] = self._empty_board()
        self.active: ActivePiece | None = None
        self.hold_kind: PieceKind | None = None
        self.can_hold: bool = True       
        self.bag: list[PieceKind] = []
        self.queue: list[PieceKind] = []

        self.score: int = 0
        self.lines: int = 0
        self.level: int = 1
        self.combo: int = -1
        self.b2b_count: int = 0
        self.max_combo: int = 0
        self.max_b2b: int = 0
        self.pieces_locked: int = 0
        self.tetrises: int = 0
        self.tspins: int = 0
        self.tspin_minis: int = 0
        self.perfect_clears: int = 0
        self.elapsed_s: float = 0.0

        self.gravity_accum: float = 0.0
        self.clearing_rows: list[int] = []
        self.clear_flash_timer: float = 0.0
        self.dcd_timer: float = 0.0

        self.callout_text: str = ""
        self.callout_sub: str = ""
        self.callout_timer: float = 0.0
        self.callout_accent: str = "#ffd166"

        self.lock_flash_cells: list[tuple[int, int]] = []
        self.lock_flash_timer: float = 0.0

        self.last_kick_badge: str = ""
        self.last_kick_timer: float = 0.0

        self.end_reason: str = ""    
        self.snapshot: RunSnapshot | None = None 
        self._undo_stack: list[_UndoEntry] = []
        self._fill_queue()

    @staticmethod    
    def _empty_board() -> list[list[PieceKind | None]]:
        return [[None for _ in range(BOARD_WIDTH)] for _ in range(TOTAL_HEIGHT)]
    
    
    def start_game(self, mode: GameMode = None, seed: int | None = None) -> None:

              
        if mode is not None:
            self.mode = mode
        if seed is not None:
            self._base_seed = seed
        self._rng = random.Random(self._base_seed)

        self.board = self._empty_board()
        self.active = None
        self.hold_kind = None
        self.can_hold = True
        self.bag = []
        self._fill_queue()

        self.score = 0
        self.lines = 0
        self.level = 1
        self.combo = -1
        self.b2b_count = 0
        self.max_comb      
        self.pieces_locked = 0
        self.tetrises = 0
        self.tspins = 0
        self.tspin_minis = 0
        self.perfect_clears = 0
        self.elapsed_s = 0.0

        self.gravity_accum = 0.0
        self.clearing_rows = []
        self.clear_flash_timer = 0.0
        self.dcd_timer = 0.0
        self.callout_text = ""
        self.callout_sub = ""
        self.callout_timer = 0.0
        self.lock_flash_cells = []
        self.lock_flash_timer = 0.0
        self.last_kick_badge = ""
        self.last_kick_timer = 0.0
        self.end_reason = ""
        self.snapshot = None
        self._undo_stack = []

        self.phase = GamePhase.PLAYING
        self._spawn_next()

