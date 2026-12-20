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
        key = raw_key.strip().lower()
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

    def on_key_press(self, raw_key: str) -> InputAction | None:
        
        key = self.normalize_key(raw_key)
        action = DEFAULT_KEY_MAP.get(key)
        if action is None:
            return None

        now = self._clock
        already_held = key in self._held_keys

        if already_held and self.hardware_release_active:
            return action

        if not self.hardware_release_active:
            if (
                already_held
                and action in (InputAction.LEFT, InputAction.RIGHT, InputAction.SOFT_DROP)
       and (now - self._legacy_key_time.get(key, -999.0)) < _LEGACY_INITIAL_HOLD_S
            ):
                
                self._legacy_key_time[key] = now
                self._legacy_key_seen_repeat[key] = True
                if action in (InputAction.LEFT, InputAction.RIGHT):
                    direction = -1 if action == InputAction.LEFT else 1
                    if self._active_dir == direction:
                        self._das_charged = True
                    
                return action
            
            self._legacy_key_time[key] = now
            self._legacy_key_seen_repeat[key] = False

        self._held_keys[key] = action

        if action in (InputAction.LEFT, InputAction.RIGHT):
            direction = -1 if action == InputAction.LEFT else 1
            if direction in self._dir_stack:
                self._dir_stack.remove(direction)
            self._dir_stack.append(direction)
            self._switch_direction(direction, fire_initial=True)
        elif action == InputAction.ROTATE_CW:
            self._queued_rotates.append((1, now + _ROTATE_BUFFER_S))
        elif action == InputAction.ROTATE_CCW:
            self._queued_rotates.append((-1, now + _ROTATE_BUFFER_S))
        elif action == InputAction.ROTATE_180:
            self._queued_rotates.append((2, now + _ROTATE_BUFFER_S))
        elif action == InputAction.HARD_DROP:
            self._queued_hard_drop = True
        elif action == InputAction.HOLD:
            self._queued_hold = True

        return action

    def on_key_repeat(self, raw_key: str) -> None:

        self.hardware_release_active = True
        key = self.normalize_key(raw_key)
        action = DEFAULT_KEY_MAP.get(key)
        if action is None:
            return
        if key not in self._held_keys:
            self.on_key_press(raw_key)

    def on_key_release(self, raw_key: str) -> None:

        self.hardware_release_active = True
        key = self.normalize_key(raw_key)
        action = self._held_keys.pop(key, None)
        self._legacy_key_time.pop(key, None)
        self._legacy_key_seen_repeat.pop(key, None)
        if action is None:
            return

        if action in (InputAction.LEFT, InputAction.RIGHT):
            direction = -1 if action == InputAction.LEFT else 1
                   
            still_held_same = any(
                a == action for a in self._held_keys.values()
            )
            if not still_held_same:
                if direction in self._dir_stack:
                    self._dir_stack.remove(direction)

                new_dir = self._dir_stack[-1] if self._dir_stack else 0
                if new_dir != self._active_dir:
                
                    self._switch_direction(new_dir, fire_initial=(new_dir != 0))

    def _switch_direction(self, direction: int, fire_initial: bool) -> None:
         self._active_dir = direction
         self._das_timer = 0.0
         self._arr_timer = 0.0
         self._das_charged = False
         self._pending_initial_step = fire_initial and direction != 0

    def _expire_legacy_holds(self) -> None:
    
        if self.hardware_release_active:
            return
        now = self._clock
        expired: list[str] = []
        for key, action in list(self._held_keys.items()):
            last_t = self._legacy_key_time.get(key, 0.0)
            seen_rep = self._legacy_key_seen_repeat.get(key, False)
            if action == InputAction.SOFT_DROP:
                timeout = _LEGACY_REPEAT_HOLD_S if seen_rep else _LEGACY_SOFT_DROP_HOLD_S
            elif action in (InputAction.LEFT, InputAction.RIGHT):
                timeout = _LEGACY_REPEAT_HOLD_S if seen_rep else _LEGACY_INITIAL_HOLD_S
            else:
                timeout = _LEGACY_INITIAL_HOLD_S
            if (now-last_t) > timeout:
                expired.append(key)

        for key in expired:
            action = self._held_keys.pop(key, None)
            self._legacy_key_time.pop(key, None)
            self._legacy_key_seen_repeat.pop(key, None)
            if action in (InputAction.LEFT, InputAction.RIGHT):
                direction = -1 if action == InputAction.LEFT else 1


                if not any(a == action for a in self._held_keys.values()):
                    if direction in self._dir_stack:
                        self._dir_stack.remove(direction)


                        if self._active_dir == direction:
                            new_dir = self._dir_stack[-1] if self._dir_stack else 0
                            self._switch_direction(new_dir, fire_initial=False)

    def _is_action_held(self, action: InputAction) -> bool:
        return any(a == action for a in self._held_keys.values())

    def poll(self, dt: float, dcd_active: bool = False) -> TickCommands:
        
        dt = max(0.0, min(0.05, dt))
        self._clock += dt
        self._expire_legacy_holds()

        move_steps = 0
        snap_dir = 0

       
        now = self._clock
        rotates: list[int] = []
        for delta, expires_at in self._queued_rotates:
            if expires_at >= now:
                rotates.append(delta)
        self._queued_rotates.clear()

        hard_drop = self._queued_hard_drop
        self._queued_hard_drop = False

        hold = self._queued_hold
        self._queued_hold = False

        
        if self._pending_initial_step and self._active_dir != 0:
            move_steps += self._active_dir
            self._pending_initial_step = False

        if self._active_dir != 0 and not dcd_active:
            das_s = max(0.001, self.handling.das_ms / 1000.0)
            arr_s = self.handling.arr_ms / 1000.0
            
            legacy_hold_confirmed = any(
                self._legacy_key_seen_repeat.get(k, False)
                and (
                    (a == InputAction.LEFT and self._active_dir == -1)
                    or (a == InputAction.RIGHT and self._active_dir == 1)
                )
                for k, a in self._held_keys.items()
            )
            can_charge_das = self.hardware_release_active or legacy_hold_confirmed
            if can_charge_das:
                if not self._das_charged:
                    self._das_timer += dt
                    if self._das_timer >= das_s:
                        self._das_charged = True
                        overflow = self._das_timer - das_s
                        if arr_s <= 0.0:
                            snap_dir = self._active_dir
                        else:
                            self._arr_timer = overflow
                            move_steps += self._active_dir
                else:
                    if arr_s <= 0.0:
                        snap_dir = self._active_dir
                    else:
                        self._arr_timer += dt
                        repeats = int(self._arr_timer // arr_s)
                        if repeats > 0:
                            self._arr_timer -= repeats * arr_s
                            repeats = min(repeats, 10)
                            move_steps += self._active_dir * repeats

        soft_drop_held = self._is_action_held(InputAction.SOFT_DROP)
        irs_delta = 0
        if self._is_action_held(InputAction.ROTATE_CW):
            irs_delta = 1
        elif self._is_action_held(InputAction.ROTATE_CCW): 
            irs_delta = -1
        elif self._is_action_held(InputAction.ROTATE_180):
            irs_delta = 2
        ihs_requested = self._is_action_held(InputAction.HOLD)

        return TickCommands(
            move_steps=move_steps,
            snap_dir=snap_dir,
            soft_drop_held=soft_drop_held,
            hard_drop=hard_drop,
            rotate_deltas=tuple(rotates),
            hold=hold,
            irs_delta=irs_delta,
            ihs_requested=ihs_requested,
        )

    @property
    def active_direction(self) -> int:
        return self._active_dir

    @property
    def das_progress(self) -> float:
        if self._active_dir == 0:
            return 0.0
        if self._das_charged:
            return 1.0
        das_s = max(0.001, self.handling.das_ms /1000.0)
        return max(0.0, min(1.0, self._das_timer / das_s))

    @property
    def held_actions(self) -> frozenset[InputAction]:
        return frozenset(self._held_keys.values())

   






