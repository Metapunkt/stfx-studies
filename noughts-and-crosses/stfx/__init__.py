"""STFX - Seed To Field Expansion (noughts-and-crosses reference implementation).

seed -> declared rules -> field -> closure -> trace (+ independent audit).
"""
from .board import (EMPTY_BOARD, EMPTY_O, EMPTY_X, O, SEED, SIX_MOVE_GAME, X, Seed, finished,
                    format_board, legality_problem, parse_board, to_move, win_line)
from .rules import (ALL_RULES, FORWARD, MEMORY, RESEED, R1, R2, R3, X0, X1, X2, X3, Rule, RuleSet)
from .field import Decision, Field, count_complete_games, decide, decide_all, expand
from .closure import Closure, ExcludedBranchError, Step, close, explain
from .audit import audit

__version__ = "0.1.0"
__all__ = [n for n in dir() if not n.startswith("_")]
