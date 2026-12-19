from __future__ import annotations

import os
import sys
import time
from typing import Type

from textual import events
from textual.app import App, ComposeResult
from textual.containers import Center, Horizontal, Middle, Vertical
from textual.driver import Driver
from textual.screen import ModalScreen
from textual.widgets import Button, Label, Static


class TetrisTUIApp(App[None]):

    TITLE = "Tetris TUI"
    ENABLE_COMMAND_PALETTE = False


    CSS = """
    Screen {
        background: #0b0f14;
        color: #d7e2f0;
        align: center middle;
    }

    """


    def compose(self) -> ComposeResult:
        yield Static("Tetris TUI-Ready")


def run() -> None:
    app = TetrisTUIApp()
    app.run()
