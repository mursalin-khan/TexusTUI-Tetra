from __future__ import annotations

from rich.style import Style
from rich.text import Text
from textual.widget import Widget
from .config import PALETTES
from .engine import BOARD_WIDTH, BUFFER_HEIGHT, GamePhase, TetrisEngine
from .srs import PieceKind, preview_cells

CELL_FILLED = "██"
CELL_EMPTY_DOT = "· "
CELL_EMPTY_BLANK = "  "
CELL_GHOST = "[]"
CELL_CLEAR = "▓▓"
CELL_LOCK_FLASH = "██"

BG_CELL = "#0f141b"
BG_CELL_ALT = "#121821"
FG_GRID = "#263140"


def _palette(engine: TetrisEngine) -> dict[str, tuple[str, str, str]]:
    return PALETTES.get(engine.handling.palette, PALETTES["guideline"])


class BoardWidget(Widget):
    can_focus = False

    def __init__(self, engine: TetrisEngine, **kwargs) -> None:
        super().__init__(**kwargs)
        self.engine = engine

    def render(self) -> Text:
        eng = self.engine
        pal = _palette(eng)
        vis = eng.visible_board
        clear_set = {r - BUFFER_HEIGHT for r in eng.clearing_rows if r >= BUFFER_HEIGHT}
        flash_set = {
            (cx, cy - BUFFER_HEIGHT)
            for cx, cy in eng.lock_flash_cells
            if cy >= BUFFER_HEIGHT
        } if eng.lock_flash_timer > 0.0 else set()

        active_cells: dict[tuple[int, int], PieceKind] = {}
        ghost_cells:  dict[tuple[int, int], PieceKind] = {}

        if eng.active is not None and eng.phase in (GamePhase.PLAYING, GamePhase.PAUSED, GamePhase.GAME_OVER):
            a = eng.active
            if eng.handling.show_ghost and eng.phase == GamePhase.PLAYING and not eng.clearing_rows:
                gy = eng.ghost_y(a)
                if gy > a.y:
                    for cx, cy in a.cells():
                        vy = (cy + (gy - a.y)) - BUFFER_HEIGHT
                        if 0 <= vy < 20 and 0 <= cx < BOARD_WIDTH:
                            ghost_cells[(cx, vy)] = a.kind
            for cx, cy in a.cells():
                vy = cy - BUFFER_HEIGHT
                if 0 <= vy < 20 and 0 <= cx < BOARD_WIDTH:
                    active_cells[(cx, vy)] = a.kind


        out = Text(no_wrap = True)

        for vy in range(20):
            row_clearing = vy in clear_set
            for vx in range(BOARD_WIDTH):
                bg = BG_CELL if (vx + vy) % 2 == 0 else BG_CELL_ALT

                if row_clearing:
                    pulse_color = "#ffffff" if eng.clear_flash_timer > 0.07 else "#7ef9ff"
                    out.append(CELL_CLEAR, Style(color=pulse_color, bgcolor="#233a4f", bold=True))
                elif (vx, vy) in active_cells:
                    kind = active_cells[(vx, vy)]
                    fill, hi, _ = pal[kind]
                    if eng.phase ==GamePhase.GAME_OVER:
                        out.append(CELL_FILLED, Style(color="#545e6e", bgcolor=bg))
                    elif eng.active is not None and eng.active.grounded and eng.lock_progress > 0.65:
                        out.append("▐▌", Style(color=hi, bgcolor=fill, bold=True))
                    else:
                        out.append("██", Style(color=fill, bgcolor=hi))
                elif (vx, vy) in ghost_cells:
                    kind = ghost_cells[(vx, vy)]
                    _, hi, dim = pal[kind]
                    out.append(CELL_GHOST, Style(color=hi, bgcolor=dim))
                elif (cell_kind := vis[vy][vx]) is not None:
                    if eng.phase == GamePhase.GAME_OVER:
                        out.append("▓▓", Style(color="#434d5c", bgcolor="#202630"))
                    elif (vx, vy) in flash_set:
                        _, hi, _ = pal[cell_kind]
                        out.append(CELL_LOCK_FLASH, Style(color=hi, bgcolor=hi, bold=True))
                    else:
                        fill, _, dim = pal[cell_kind]
                        out.append("▓▓", Style(color=fill, bgcolor=dim))
                else:
                    glyph = CELL_EMPTY_DOT if eng.handling.show_grid else CELL_EMPTY_BLANK
                    out.append(glyph, Style(color=FG_GRID, bgcolor=bg))

            out.append("\n")

        # Small lock-delay meter under the board.
        total_w = BOARD_WIDTH * 2
        if eng.phase == GamePhase.PLAYING and eng.active is not None and eng.active.grounded:
            filled = max(1, int(round(eng.lock_progress * total_w)))
            bar_color = "#ff6b6b" if eng.lock_progress > 0.72 else "#ffd166"
            resets_left = max(0, eng.handling.max_lock_resets - eng.active.lock_resets)
            out.append("━" * filled, Style(color=bar_color, bold=True))
            out.append("─" * (total_w - filled), Style(color="#2a3444"))
            if resets_left <= 5:
                out.append("")  # keep exact width; resets shown in HUD
        else:
            out.append("━" * total_w, Style(color="#263140"))

        return out


class PiecePreviewWidget(Widget):

    can_focus = False

    def __init__(
        self,
        engine: TetrisEngine,
        kind: PieceKind | None = None,
        dimmed: bool = False,
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)
        self.engine = engine
        self.kind: PieceKind | None = kind
        self.dimmed: bool = dimmed

    def set_piece(self, kind: PieceKind | None, dimmed: bool = False) -> None:
        if kind != self.kind or dimmed != self.dimmed:
            self.kind = kind
            self.dimmed = dimmed
            self.refresh()

    def render(self) -> Text:
        out = Text(no_wrap=True)
        if self.kind is None:
            out.append("        \n        ", Style(color="#303b4d"))
            return out

        cells = set(preview_cells(self.kind))
        max_x = max(x for x, _ in cells)
        pal = _palette(self.engine)
        fill, hi, dim = pal[self.kind]
        fg = "#4d596b" if self.dimmed else fill
        bg_piece = "#1b222c" if self.dimmed else dim

        # Center pieces in the little 8-column preview area.
        pad_left = " " if max_x == 2 else ("  " if max_x == 1 else "")
        for r in range(2):
            out.append(pad_left)
            for c in range(max_x + 1):
                if (c, r) in cells:
                    out.append("██" if not self.dimmed else "▒▒", Style(color=fg, bgcolor=bg_piece))
                else:
                    out.append("  ")
            if r == 0:
                out.append("\n")
        return out


class NextQueueWidget(Widget):

    can_focus = False

    def __init__(self, engine: TetrisEngine, count: int = 5, **kwargs) -> None:
        super().__init__(**kwargs)
        self.engine = engine
        self.count = count
        self._last_snapshot: tuple[str, ...] = ()
        self._last_palette: str = ""

    def sync(self) -> None:
        snap = tuple(self.engine.queue[: self.count])
        pal = self.engine.handling.palette
        if snap != self._last_snapshot or pal != self._last_palette:
            self._last_snapshot = snap
            self._last_palette = pal
            self.refresh()

    def render(self) -> Text:
        pal = _palette(self.engine)
        out = Text(no_wrap=True)
        items = self.engine.queue[: self.count]

        for idx, kind in enumerate(items):
            cells = set(preview_cells(kind))
            max_x = max(x for x, _ in cells)
            fill, hi, dim = pal[kind]
            is_next = idx == 0
            piece_cols = (max_x + 1) * 2
            left_pad = " " * max(0, (10 - piece_cols) // 2)
            right_pad = " " * max(0, 10 - len(left_pad) - piece_cols)

            for r in range(2):
                out.append(left_pad)
                for c in range(max_x + 1):
                    if (c, r) in cells:
                        if is_next:
                            out.append("██", Style(color=fill, bgcolor=hi))
                        else:
                            out.append("▓▓", Style(color=fill, bgcolor=dim))
                    else:
                        out.append("  ")
                out.append(right_pad)
                out.append("\n")
            if idx < len(items) - 1:
                out.append("\n")

        return out