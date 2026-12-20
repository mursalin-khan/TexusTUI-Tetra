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
        self.max_combo = 0      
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

      
    def is_cell_blocked(self, x: int, y: int) -> bool:
        if x < 0 or x >= BOARD_WIDTH or y >= TOTAL_HEIGHT:
            return True
        if y < 0:
            return False
        return self.board[y][x] is not None

    def collides(self, kind: PieceKind, rotation: int, x: int, y: int) -> bool:
        for cx, cy in piece_cells(kind, rotation, x, y):          
            if self.is_cell_blocked(cx, cy):     
                return True        
        return False


    def is_grounded(self, piece: ActivePiece | None = None) -> bool:         
        p = piece if piece is not None else self.active
        if p is None:
            return False
        return self.collides(p.kind, p.rotation, p.x, p.y + 1)

    def ghost_y(self, piece: ActivePiece | None = None) -> int:
        p = piece if piece is not None else self.active
        if p is None:
            return 0
        gy = p.y
        while not self.collides(p.kind, p.rotation, p.x, gy + 1):
            gy += 1
        return gy
    
    def _spawn_next(
        self,
        irs_delta: int = 0,
        ihs_requested: bool = False,
        forced_kind: PieceKind | None = None,

    ) -> bool:
        if forced_kind is None:           
            self._fill_queue()
            kind = self.queue.pop(0)
            self._fill_queue()
        else:
            kind = forced_kind

        if ihs_requested and self.handling.irs_ihs and self.can_hold and forced_kind is None:
            prev_hold = self.hold_kind
            self.hold_kind = kind
            self.can_hold = False
            self._set_callout("IHS HOLD", f"Stashed {kind}", "#a0e8ff", 0.7)
            if prev_hold is None:
                self._fill_queue()
                kind = self.queue.pop(0)
                self._fill_queue()
            else:
                kind = prev_hold    
                
        sx, sy = SPAWN_OFFSET[kind]
        rotation = 0

        if self.collides(kind, rotation, sx, sy):
            if self.mode == GameMode.ZEN:
                self.board = self._empty_board()
                self._set_callout("BOARD RESET", "Zen overflow cleared", "#94ff9d", 1.2)
            else:
                self.active = ActivePiece(kind, rotation, sx, sy, sy)
                self._finish_game(won=False, reason="Block OuT")   
                
            return False
            

        piece = ActivePiece(kind=kind, rotation=rotation, x=sx, y=sy, lowest_y=sy)
        self.active = piece
        self.gravity_accum = 0.0

        if irs_delta != 0 and self.handling.irs_ihs:
            if irs_delta!= 2 or self.handling.allow_180:
                res = self.rotate(irs_delta)
                if res.success:
                    self._set_callout("IRS", f"Pre-rotated {kind}", "#dc9eff", 0.6)

        if not self.collides(piece.kind, piece.rotation, piece.x, piece.y + 1):
            piece.y += 1
            piece.lowest_y = piece.y

        piece.grounded = self.is_grounded(piece)
        if forced_kind is None:
            self.can_hold = True
        return True

    def _on_successful_manipulation(self, piece: ActivePiece) -> None:    
        was_grounded = piece.grounded
        now_grounded = self.is_grounded(piece)
        piece.grounded = now_grounded
        if was_grounded or now_grounded:
            if piece.lock_resets < self.handling.max_lock_resets:
                piece.lock_timer = 0.0
                piece.lock_resets += 1

    def move_horizontal(self, dx: int) -> bool:
        if self.phase != GamePhase.PLAYING or self.active is None or self.clearing_rows:
            return False
        if dx == 0:
            return False
        step = 1 if dx > 0 else -1
        p = self.active
        if self.collides(p.kind, p.rotation, p.x + step, p.y):
            return False
        p.x += step
        p.last_action_rotate = False
        self._on_successful_manipulation(p)
        return True

    def snap_horizontal(self, dx: int) -> int:
        moved = 0
        while self.move_horizontal(dx):
            moved += 1
        return moved

    def soft_drop_step(self, award_point: bool = True) -> bool:
        if self.phase != GamePhase.PLAYING or self.active is None or self.clearing_rows:
            return False
        p = self.active
        if self.collides(p.kind, p.rotation, p.x, p.y + 1):
            p.grounded = True
            return False
        p.y += 1
        p.last_action_rotate = False
        if p.y > p.lowest_y:
            p.lowest_y = p.y
            p.lock_resets = 0
            p.lock_timer = 0.0
        p.grounded = self.is_grounded(p)
        if award_point:
            self.score += 1
        return True

    def hard_drop(self) -> int:
        if self.phase !=GamePhase.PLAYING or self.active is None or self.clearing_rows:
            return 0
        p = self.active
        dist = 0
        while not self.collides(p.kind, p.rotation, p.x, p.y + 1):
            p.y += 1
            dist += 1
        if dist > 0:
            p.last_action_rotate = False
            self.score += dist * 2
        self._lock_active()
        return dist


    def tick(
        self,
        dt: float,
        soft_drop_held: bool = False,
        irs_delta: int = 0,
        ihs_requested: bool = False,
    ) -> None:
        #gotta sleep brain fog killing rn slow af



