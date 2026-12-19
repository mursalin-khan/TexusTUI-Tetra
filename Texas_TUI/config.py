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
    GameMode.Marathon: "MARATHON",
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

