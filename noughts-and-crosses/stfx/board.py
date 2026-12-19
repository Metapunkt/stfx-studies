"""Noughts-and-crosses board primitives and the Seed type.

A board is a tuple of 9 ints, row-major: 0 = empty, 1 = X, 2 = O.
A seed is a board plus the mark that started the game it belongs to (the starter).
The starter matters because the re-seed rule (R2) creates games that O starts.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Tuple

Board = Tuple[int, ...]
EMPTY_BOARD: Board = (0,) * 9
X, O = 1, 2
SYMBOL = {0: ".", 1: "X", 2: "O"}
LINES = ((0, 1, 2), (3, 4, 5), (6, 7, 8), (0, 3, 6), (1, 4, 7), (2, 5, 8), (0, 4, 8), (2, 4, 6))


def other(mark: int) -> int:
    return 3 - mark


def parse_board(text: str) -> Board:
    """'XOX/O.O/..X' (slashes and spaces optional) -> board tuple."""
    chars = [c for c in text.upper() if c in "XO."]
    if len(chars) != 9:
        raise ValueError(f"board needs 9 cells, got {len(chars)} from {text!r}")
    return tuple({".": 0, "X": 1, "O": 2}[c] for c in chars)


def format_board(b: Board) -> str:
    s = "".join(SYMBOL[v] for v in b)
    return f"{s[0:3]}/{s[3:6]}/{s[6:9]}"


def winners(b: Board) -> set:
    return {b[l[0]] for l in LINES if b[l[0]] and b[l[0]] == b[l[1]] == b[l[2]]}


def win_line(b: Board) -> Optional[Tuple[int, int, int]]:
    for l in LINES:
        if b[l[0]] and b[l[0]] == b[l[1]] == b[l[2]]:
            return l
    return None


def finished(b: Board) -> bool:
    """A board is finished (closed) if someone has three in a row or it is full."""
    return win_line(b) is not None or all(b)


def to_move(b: Board, starter: int) -> int:
    """The mark that moves next in a game started by `starter`."""
    return starter if b.count(starter) == b.count(other(starter)) else other(starter)


def last_mover(b: Board, starter: int) -> Optional[int]:
    """The mark that made the most recent move (None on the empty board)."""
    if not any(b):
        return None
    return other(to_move(b, starter))


def legality_problem(b: Board, starter: int) -> Optional[str]:
    """None if `b` is reachable by legal play in a game started by `starter`, else the reason."""
    if len(b) != 9 or any(v not in (0, 1, 2) for v in b):
        return "board must be 9 cells of 0/1/2"
    if starter not in (X, O):
        return "starter must be X (1) or O (2)"
    s, o = b.count(starter), b.count(other(starter))
    if s not in (o, o + 1):
        return (f"mark counts impossible: starter {SYMBOL[starter]} has {s}, "
                f"{SYMBOL[other(starter)]} has {o} (starter must have the same or one more)")
    w = winners(b)
    if len(w) == 2:
        return "both players have three in a row"
    if w:
        (wm,) = w
        if wm != last_mover(b, starter):
            return f"{SYMBOL[wm]} has a line but did not make the last move (play would have stopped)"
        # a winner's last move must be on every winning line; >2 lines through one move is impossible,
        # and two disjoint lines for the same player cannot be completed by one move.
        lines = [set(l) for l in LINES if all(b[c] == wm for c in l)]
        if len(lines) > 1 and not set.intersection(*lines):
            return "two disjoint winning lines cannot be completed by a single move"
    return None


@dataclass(frozen=True)
class Seed:
    """A seed: a legal board plus who started its game. Validated on construction."""
    board: Board
    starter: int = X
    name: str = ""

    def __post_init__(self) -> None:
        object.__setattr__(self, "board", tuple(self.board))
        p = legality_problem(self.board, self.starter)
        if p:
            raise ValueError(f"invalid seed {format_board(self.board)}: {p}")

    @classmethod
    def parse(cls, text: str, starter: int = X, name: str = "") -> "Seed":
        return cls(parse_board(text), starter, name)

    @property
    def key(self) -> Tuple[Board, int]:
        return (self.board, self.starter)

    def to_dict(self) -> dict:
        return {"board": format_board(self.board), "cells": list(self.board),
                "starter": SYMBOL[self.starter], "name": self.name}


# The worked example used throughout (Ayodele Arigbabu's noughts-and-crosses seed, made legal by
# removing one O from the original XOX/O.O/O.X, which had four O and three X).
SEED = Seed.parse("XOX/O.O/..X", X, name="Arigbabu seed (legal version)")
# The six-move game that ends in the seed, as (cell, mark); cells are 0..8 row-major.
SIX_MOVE_GAME = ((0, X), (1, O), (2, X), (3, O), (8, X), (5, O))
EMPTY_X = Seed(EMPTY_BOARD, X, name="empty board, X starts")
EMPTY_O = Seed(EMPTY_BOARD, O, name="empty board, O starts")
