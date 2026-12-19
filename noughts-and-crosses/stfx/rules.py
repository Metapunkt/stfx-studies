"""Declared rules, as data.

Every branch of the field (a cell of a board) is decided by exactly one rule: the FIRST rule in
the declared order whose condition holds. Expansion rules admit the branch and say what it holds;
exclusion rules shut it and say why. If no declared rule matches, the branch is excluded by the
implicit fail-safe X0 ("not licensed by any declared rule"), in the spirit of Open Closure's
"when uncertain, exclude". The rule *semantics* live in field.py (engine) and, separately
re-implemented, in audit.py (auditor); this module only declares them.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Tuple

EXPANSION = "expansion"
EXCLUSION = "exclusion"


@dataclass(frozen=True)
class Rule:
    id: str
    name: str
    kind: str        # EXPANSION | EXCLUSION
    statement: str

    def to_dict(self) -> dict:
        return asdict(self)


R1 = Rule("R1", "forward expansion", EXPANSION,
          "In a live board, each EMPTY cell holds the board after the player to move plays there.")
R2 = Rule("R2", "re-seed", EXPANSION,
          "In a finished board (win or full), each MARKED cell holds a fresh empty game started by that mark.")
R3 = Rule("R3", "remembrance", EXPANSION,
          "In a live board, each mark of the player who JUST MOVED holds the board as it was before that move.")
X1 = Rule("X1", "occupied cell", EXCLUSION,
          "In a live board, an occupied cell cannot be played (illegal move); it holds nothing.")
X2 = Rule("X2", "game finished", EXCLUSION,
          "In a finished board, no further move is allowed; the cell is ghosted.")
X3 = Rule("X3", "remembrance only for last mover", EXCLUSION,
          "In a live board, a mark of the player who did NOT just move holds nothing (removing it "
          "would give a position that never occurred before the last move).")
X0 = Rule("X0", "fail-safe", EXCLUSION,
          "Any branch not licensed by a declared rule is excluded.")

ALL_RULES = {r.id: r for r in (R1, R2, R3, X1, X2, X3, X0)}


@dataclass(frozen=True)
class RuleSet:
    """An ordered declaration of rules. X0 is always appended last."""
    name: str
    rules: Tuple[Rule, ...]

    def __post_init__(self) -> None:
        rs = tuple(r for r in self.rules if r.id != "X0") + (X0,)
        ids = [r.id for r in rs]
        if len(ids) != len(set(ids)):
            raise ValueError(f"duplicate rule ids in {ids}")
        object.__setattr__(self, "rules", rs)

    @property
    def ids(self) -> Tuple[str, ...]:
        return tuple(r.id for r in self.rules)

    def has(self, rule_id: str) -> bool:
        return rule_id in self.ids

    def to_dict(self) -> dict:
        return {"name": self.name, "order": list(self.ids), "rules": [r.to_dict() for r in self.rules]}


# Ordinary play only: one game, finite, acyclic.
FORWARD = RuleSet("forward", (R1, X1, X2))
# Play plus re-seeding: finished games open fresh games, giving unbounded depth (the field is a
# finite graph with cycles; depth is unbounded, the set of positions is not).
RESEED = RuleSet("reseed", (R1, R2, X1, X2))
# Play, re-seed and remembrance (the "forward remembrance" render). X3 precedes X1 so the more
# specific reason is recorded for marks of the player who did not just move.
MEMORY = RuleSet("memory", (R1, R2, R3, X3, X1, X2))
