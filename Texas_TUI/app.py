from __future__ import annotations

import time

from textual import events
from textual.app import App, ComposeResult
from textual.containers import Center, Horizontal, Middle, Vertical
from textual.widgets import Label, Static

from .engine import GamePhase, TetrisEngine
from .input_controller import InputController
from .widgets import BoardWidget, NextQueueWidget, PiecePreviewWidget


class TetrisTUIApp(App[None]):
    TITLE = "Tetris TUI"
    ENABLE_COMMAND_PALETTE = False

    CSS = """
    Screen {
        background: #0b0f14;
        color: #d7e2f0;
        align: center middle;
    }
    #game-grid {
        width: auto;
        height: auto;
        align: center middle;
    }
    #left-panel {
        width: 20;
        height: 23;
        padding: 0 1;
        margin-right: 1;
    }
    .box-panel {
        border: round #2e3e52;
        background: #0f141b;
        padding: 0 1;
        height: auto;
    }
    #hold-box {
        height: 5;
        align: center middle;
        margin-bottom: 1;
    }
    #hold-preview { width: 8; height: 2; }
    .stat-k { color: #677c96; height: 1; }
    .stat-v { color: #eef5fc; text-style: bold; height: 1; }
    #board-frame {
        width: 22;
        height: 23;
        border: heavy #3a4c63;
        background: #0b0f14;
    }
    #board-frame.-grounded { border: heavy #8a7338; }
    #board { width: 20; height: 21; }
    #right-panel {
        width: 21;
        height: 23;
        padding: 0 1;
        margin-left: 1;
    }
    #next-box {
        height: 16;
        align: center middle;
        margin-bottom: 1;
    }
    #next-queue { width: 10; height: 14; }
    #keys-panel { height: auto; color: #6b8099; padding: 0 1; }
    """

    def __init__(self) -> None:
        super().__init__()
        self.engine = TetrisEngine()
        self.controller = InputController(handling=self.engine.handling)
        self._last_tick_time = time.monotonic()

    def compose(self) -> ComposeResult:
        with Middle():
            with Center():
                with Horizontal(id="game-grid"):
                    with Vertical(id="left-panel"):
                        with Vertical(id="hold-box", classes="box-panel") as hb:
                            hb.border_title = "HOLD (C)"
                            yield PiecePreviewWidget(self.engine, id="hold-preview")
                        with Vertical(id="stats-panel", classes="box-panel") as sp:
                            sp.border_title = "STATS"
                            yield Label("SCORE", classes="stat-k")
                            yield Label("0", id="val-score", classes="stat-v")
                            yield Label("LEVEL / LINES", classes="stat-k")
                            yield Label("1 / 0", id="val-lv-lines", classes="stat-v")
                    with Vertical(id="board-frame"):
                        yield BoardWidget(self.engine, id="board")
                    with Vertical(id="right-panel"):
                        with Vertical(id="next-box", classes="box-panel") as nb:
                            nb.border_title = "NEXT"
                            yield NextQueueWidget(self.engine, count=5, id="next-queue")
                        with Vertical(id="keys-panel"):
                            yield Static(
                                "←→ Move  ↑/X CW\n"
                                "Z  CCW   F  180°\n"
                                "↓  Soft  SPC Drop\n"
                                "C  Hold  R  Reset\n"
                                "Q  Quit"
                            )

    def on_mount(self) -> None:
        self._board = self.query_one("#board", BoardWidget)
        self._hold = self.query_one("#hold-preview", PiecePreviewWidget)
        self._next = self.query_one("#next-queue", NextQueueWidget)
        self._frame = self.query_one("#board-frame")
        self._score_lbl = self.query_one("#val-score", Label)
        self._lv_lbl = self.query_one("#val-lv-lines", Label)
        self.engine.start_game()
        self.set_interval(1.0 / 60.0, self._on_tick)

    def _sync_hud(self) -> None:
        self._hold.set_piece(self.engine.hold_kind, dimmed=(not self.engine.can_hold))
        self._next.sync()
        self._score_lbl.update(f"{self.engine.score:,}")
        self._lv_lbl.update(f"{self.engine.level} / {self.engine.lines}")
        grounded = (
            self.engine.active is not None
            and self.engine.active.grounded
            and self.engine.phase == GamePhase.PLAYING
        )
        self._frame.set_class(grounded, "-grounded")

    def _on_tick(self) -> None:
        now = time.monotonic()
        dt = max(0.0, min(0.05, now - self._last_tick_time))
        self._last_tick_time = now
        if self.engine.phase != GamePhase.PLAYING:
            return
        cmds = self.controller.poll(dt, dcd_active=(self.engine.dcd_timer > 0.0))
        if cmds.snap_dir != 0:
            self.engine.snap_horizontal(cmds.snap_dir)
        elif cmds.move_steps != 0:
            step = 1 if cmds.move_steps > 0 else -1
            for _ in range(abs(cmds.move_steps)):
                if not self.engine.move_horizontal(step):
                    break
        for delta in cmds.rotate_deltas:
            self.engine.rotate(delta)
        if cmds.hold and hasattr(self.engine, "hold"):
            self.engine.hold()
        if cmds.hard_drop:
            self.engine.hard_drop()

        self.engine.tick(
            dt,
            soft_drop_held=cmds.soft_drop_held,
            irs_delta=cmds.irs_delta,
            ihs_requested=cmds.ihs_requested,
        )
        self._board.refresh()
        self._sync_hud()

    def on_key(self, event: events.Key) -> None:
        k = event.key.lower()
        if k in ("q", "ctrl+c"):
            self.exit()
        elif k == "r":
            self.controller.clear_all()
            self.engine.start_game()
            self._sync_hud()
        elif k == "g":
            self.engine.handling.show_ghost = not self.engine.handling.show_ghost
            self._board.refresh()
        else:
            self.controller.on_key_press(event.key)


def run() -> None:
    app = TetrisTUIApp()
    app.run()