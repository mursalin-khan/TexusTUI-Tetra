from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Final

from .config import HandlingConfig


class InputAction(str, Enum):
    LEFT = "left"
    RIGHT = "right"
    SOFT_DROP = "soft_drop"
    HARD_DROP = "hard_drop"
    ROTATE_CW = "rotate_cw"
    ROTATE_CCW = "rotate_ccw"
    ROTATE_180 = "rotate_180"
    HOLD = "hold"


DEFAULT_KEY_MAP: Final[dict[str, InputAction]] = {
    "left": InputAction.LEFT,
    "a": InputAction.LEFT,
    "right": InputAction.RIGHT,
    "d": InputAction.RIGHT,
    "down": InputAction.SOFT_DROP,
    "s": InputAction.SOFT_DROP,
    "space": InputAction.HARD_DROP,
    "up": InputAction.ROTATE_CW,
    "x": InputAction.ROTATE_CW,
    "w": InputAction.ROTATE_CW,
    "z": InputAction.ROTATE_CCW,
    "f": InputAction.ROTATE_180,
    "e": InputAction.ROTATE_180,
    "c": InputAction.HOLD,
    "shift": InputAction.HOLD,
    "left_shift": InputAction.HOLD,
    "right_shift": InputAction.HOLD,
}


_LEGACY_INITIAL_HOLD_S: Final[float] = 0.56
_LEGACY_REPEAT_HOLD_S: Final[float] = 0.14
_LEGACY_SOFT_DROP_HOLD_S: Final[float] = 0.24
_ROTATE_BUFFER_S: Final[float] = 0.085


@dataclass
class TickCommands:
    

    move_steps: int = 0       
    snap_dir: int = 0          
    soft_drop_held: bool = False
    hard_drop: bool = False
    rotate_deltas: tuple[int, ...] = ()
    hold: bool = False
    irs_delta: int = 0
    ihs_requested: bool = False


class InputController:

    def __init__(self, handling: HandlingConfig | None = None) -> None:
        self.handling: HandlingConfig = handling if handling is not None else HandlingConfig()
        self.hardware_release_active: bool = False
       
        self._held_keys: dict[str, InputAction] = {}

        self._legacy_key_time: dict[str, float] = {}
        self._legacy_key_seen_repeat: dict[str, bool] = {}

        
        self._dir_stack: list[int] = []
        self._active_dir: int = 0
        self._das_timer: float = 0.0
        self._arr_timer: float = 0.0
        self._das_charged: bool = False
        self._pending_initial_step: bool = False


        self._queued_rotates: list[tuple[int, float]] = []
        self._queued_hard_drop: bool = False
        self._queued_hold: bool = False

        self._clock: float = 0.0
    @staticmethod
    def normalize_key(raw_key: str) -> str:
        """Normalie Textual/Kitty key strings to canonical action keys."""
        key = raw_key.strp().lower()
        if key in ("left_shift", "right_shift", "shift_l", "shift_r"):
           return "shift"
        if key.startswith("shift+") and len(key) == 7:
            return key[-1]
        if key == " ":
            return "space"
        return key

    def map_key(self, raw_key: str) -> InputAction | None:
        return DEFAULT_KEY_MAP.get(self.normalize_key(raw_key))

    def clear_all(self) -> None:
        self._held_keys.clear()
        self._legacy_key_time.clear()
        self._legacy_key_seen_repeat.clear()
        self._dir_stack.clear()
        self._active_dir = 0
        self._das_timer = 0.0
        self._arr_timer = 0.0
        self._das_charged = False
        self._pending_initial_step = False
        self._queued_rotates.clear()
        self._queued_hard_drop = False
        self._queued_hold = False

def reset_for_new_run(self) -> None:
    self.clear_all()

   






