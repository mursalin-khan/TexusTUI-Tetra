from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
import json
from pathlib import Path
from typing import Final

STATE_FILE: Final[Path] = Path.home() / ".tetris_tui_state.json"

class GameMode(str, Enum):
    MARATHON = "marathon"
    SPRINT = "sprint"
    ULTRA = "ultra"
    ZEN = "zen"



MODE_LABELS: Final[dict[GameMode, str]] = {
    GameMode.MARATHON: "MARATHON",
    GameMode.SPRINT: "69L SPRINT",
    GameMode.ULTRA: "ULTRA 67",
    GameMode.ZEN: "ZEN PRACTICE",
}

MODE_DESCRIPTIONS: Final[dict[GameMode, str]] = {
    GameMode.MARATHON: "15 Level . Endless High Score",
    GameMode.SPRINT: "Clear 40 lines",
    GameMode.ULTRA: "times is 2min",
    GameMode.ZEN: "NO top out. Undo(U)",
}

@dataclass

class HandlingConfig:

    das_ms: int = 133
    arr_ms: int = 25
    sdf: int = 20
    dcd_ms: int = 0
    lock_delay_ms: int = 500
    max_lock_resets: int = 15
    allow_180: bool = True
    show_ghost: bool = True
    show_grid: bool = True
    irs_ihs: bool = True
    palette: str = "guideline"

    def clamp(self) -> None:
        self.das_ms = max(30, min(300, int(self.das_ms)))
        self.arr_ms = max(0, min(100, int(self.arr_ms)))
        self.sdf = max(0, min(40, int(self.sdf)))
        self.dcd_ms = max(0, min(80, int(self.dcd_ms)))
        self.lock_delay_ms = max(250, min(1000, int(self.lock_delay_ms)))
        self.max_lock_resets = max(5, min(30, int(self.max_lock_resets)))
        if self.palette not in PALETTES:
            self.palette = "guideline"

PRESETS: Final[dict[str, dict[str, int]]] = {
    "guideline": {"das_ms": 167, "arr_ms": 33, "sdf": 20, "dcd_ms": 0},
    "responsive": {"das_ms": 133, "arr_ms": 25, "sdf": 20, "dcd_ms": 0},
    "competitive": {"das_ms": 100, "arr_ms": 10, "sdf": 40, "dcd_ms": 0},
    "instant": {"das_ms": 90, "arr_ms": 0, "sdf": 0, "dcd_ms": 0},
}

PRESET_LABELS: Final[dict[str, str]] = {
    "guideline": "Guideline (167/33)",
    "responsive": "Responsive (133/25)",
    "competitive": "Competitive (100/10)",
    "instant": "Instant (90/0/∞)",
}


PALETTES: Final[dict[str, dict[str, tuple[str, str, str]]]] = {
    "guideline": {
        "I": ("#00c8d7", "#7ef9ff", "#0e5a63"),
        "O": ("#e5c100", "#fff176", "#665600"),
        "T": ("#a64ce6", "#dc9eff", "#4e226e"),
        "S": ("#38c948", "#94ff9d", "#185e20"),
        "Z": ("#e64343", "#ff9696", "#6b1f1f"),
        "J": ("#3a75f0", "#91b7ff", "#1a3673"),
        "L": ("#f08c28", "#ffc478", "#6e4011"),
    },
    "phosphor": {
        "I": ("#74e39a", "#c8ffd9", "#245736"),
        "O": ("#b8e858", "#ecffb0", "#425918"),
        "T": ("#52c9b8", "#a8fff2", "#1c544b"),
        "S": ("#42db6e", "#9affb5", "#195e2d"),
        "Z": ("#e8c448", "#fff09c", "#635116"),
        "J": ("#62b8e8", "#bce8ff", "#214b63"),
        "L": ("#e89c42", "#ffd59e", "#633f14"),
    },
    "pastel": {
        "I": ("#6ed6e0", "#c2f8fc", "#2b5e63"),
        "O": ("#f2dc79", "#fff4c2", "#695e2e"),
        "T": ("#c495f2", "#e7d1fc", "#513a69"),
        "S": ("#80e09b", "#c9f7d6", "#2f633e"),
        "Z": ("#f08c8c", "#ffcccc", "#693535"),
        "J": ("#88aef5", "#ccddff", "#34486b"),
        "L": ("#f2b279", "#ffe0c2", "#6b4b2f"),
    },
    "contrast": {
        "I": ("#00ffff", "#ffffff", "#006b6b"),
        "O": ("#ffff00", "#ffffff", "#6b6b00"),
        "T": ("#ff55ff", "#ffffff", "#6b1f6b"),
        "S": ("#55ff55", "#ffffff", "#1f6b1f"),
        "Z": ("#ff5555", "#ffffff", "#6b1f1f"),
        "J": ("#5599ff", "#ffffff", "#1f3d6b"),
        "L": ("#ffaa00", "#ffffff", "#6b4700"),
    },
}


        
