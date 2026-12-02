"""Shared movement directions for single-agent and competitive Sokoban."""

MOVES = {
    "North": (0, -1),
    "East": (1, 0),
    "South": (0, 1),
    "West": (-1, 0),
}

COMPETITIVE_MOVES = {
    **MOVES,
    "Stay": (0, 0),
}
