from __future__ import annotations

from typing import Final

PieceKind = str
Coord = tuple[int, int]
KickTable = dict[tuple[int, int], tuple[Coord, ...]]

PIECE_KINDS: Final[tuple[PieceKind, ...]] = ("I", "O", "T", "S", "Z", "J", "L")

SHAPES: Final[dict[PieceKind, tuple[tuple[Coord, ...], ...]]] = {
    "I": (
        # 4x4 
        ((0, 1), (1, 1), (2, 1), (3, 1)),  
        ((2, 0), (2, 1), (2, 2), (2, 3)),  
        ((0, 2), (1, 2), (2, 2), (3, 2)),  
        ((1, 0), (1, 1), (1, 2), (1, 3)),  
    ),
    "O": (
        # 4x3 centered
        ((1, 0), (2, 0), (1, 1), (2, 1)),
        ((1, 0), (2, 0), (1, 1), (2, 1)),
        ((1, 0), (2, 0), (1, 1), (2, 1)),
        ((1, 0), (2, 0), (1, 1), (2, 1)),
    ),
    "T": (
        # 3x3 pivot at (1, 1)
        ((1, 0), (0, 1), (1, 1), (2, 1)),  
        ((1, 0), (1, 1), (2, 1), (1, 2)),  
        ((0, 1), (1, 1), (2, 1), (1, 2)),  
        ((1, 0), (0, 1), (1, 1), (1, 2)),  
    ),
    "S": (
        ((1, 0), (2, 0), (0, 1), (1, 1)),  
        ((1, 0), (1, 1), (2, 1), (2, 2)),  
        ((1, 1), (2, 1), (0, 2), (1, 2)),  
        ((0, 0), (0, 1), (1, 1), (1, 2)),  
    ),
    "Z": (
        ((0, 0), (1, 0), (1, 1), (2, 1)),  
        ((2, 0), (1, 1), (2, 1), (1, 2)),  
        ((0, 1), (1, 1), (1, 2), (2, 2)),  
        ((1, 0), (0, 1), (1, 1), (0, 2)),  
    ),
    "J": (
        ((0, 0), (0, 1), (1, 1), (2, 1)),  
        ((1, 0), (2, 0), (1, 1), (1, 2)),  
        ((0, 1), (1, 1), (2, 1), (2, 2)),  
        ((1, 0), (1, 1), (0, 2), (1, 2)),  
    ),
    "L": (
        ((2, 0), (0, 1), (1, 1), (2, 1)),  
        ((1, 0), (1, 1), (1, 2), (2, 2)),  
        ((0, 1), (1, 1), (2, 1), (0, 2)),  
        ((0, 0), (1, 0), (1, 1), (1, 2)),  
    ),
}

SPAWN_OFFSET: Final[dict[PieceKind, Coord]] = {
    "I": (3, 18),  # horizontal bar occupies row 19
    "O": (3, 18),  # 2x2 occupies cols 4..5, rows 18..19
    "T": (3, 18), 
    "S": (3, 18),
    "Z": (3, 18),
    "J": (3, 18),
    "L": (3, 18),
}

def piece_cells(kind: PieceKind, rotation: int, x: int, y: int) -> tuple[Coord, ...]:
    
    return tuple((x + dx, y + dy) for dx, dy in SHAPES[kind][rotation % 4])


def preview_cells(kind: PieceKind) -> tuple[Coord, ...]:
 
    raw = SHAPES[kind][0]
    min_x = min(dx for dx, _ in raw)
    min_y = min(dy for _, dy in raw)
    return tuple((dx - min_x, dy - min_y) for dx, dy in raw)
