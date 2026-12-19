"""Seed-to-field expansion: apply declared rules to a seed and enumerate the field."""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field as dc_field
from typing import Dict, List, Optional, Tuple

from .board import Board, EMPTY_BOARD, Seed, finished, last_mover, to_move
from .rules import RuleSet

Node = Tuple[Board, int]   # (board, starter)


@dataclass(frozen=True)
class Decision:
    """What the declared rules say about one cell (branch) of one board."""
    cell: int
    rule_id: str
    admitted: bool
    child: Optional[Node]   # the node the cell holds, if admitted


def _condition(rule_id: str, b: Board, s: int, c: int) -> bool:
    live = not finished(b)
    if rule_id == "R1":
        return live and b[c] == 0
    if rule_id == "R2":
        return (not live) and b[c] != 0
    if rule_id == "R3":
        return live and b[c] != 0 and b[c] == last_mover(b, s)
    if rule_id == "X1":
        return live and b[c] != 0
    if rule_id == "X2":
        return not live
    if rule_id == "X3":
        return live and b[c] != 0 and b[c] != last_mover(b, s)
    if rule_id == "X0":
        return True
    raise KeyError(f"no semantics for rule {rule_id}")


def _child(rule_id: str, b: Board, s: int, c: int) -> Node:
    nb = list(b)
    if rule_id == "R1":
        nb[c] = to_move(b, s)
        return (tuple(nb), s)
    if rule_id == "R2":
        return (EMPTY_BOARD, b[c])
    if rule_id == "R3":
        nb[c] = 0
        return (tuple(nb), s)
    raise KeyError(rule_id)


def decide(board: Board, starter: int, cell: int, rules: RuleSet) -> Decision:
    for r in rules.rules:
        if _condition(r.id, board, starter, cell):
            if r.kind == "expansion":
                return Decision(cell, r.id, True, _child(r.id, board, starter, cell))
            return Decision(cell, r.id, False, None)
    raise AssertionError("unreachable: X0 always matches")


def decide_all(board: Board, starter: int, rules: RuleSet) -> List[Decision]:
    return [decide(board, starter, c, rules) for c in range(9)]


@dataclass
class Field:
    seed: Seed
    rules: RuleSet
    depth_limit: Optional[int]
    depth: Dict[Node, int] = dc_field(default_factory=dict)        # node -> first depth reached
    decisions: Dict[Node, List[Decision]] = dc_field(default_factory=dict)  # expanded nodes only
    complete: bool = False   # True if no admitted branch leads outside the enumerated nodes

    @property
    def nodes(self):
        return self.depth.keys()

    def boards(self, starter: Optional[int] = None) -> set:
        return {b for (b, s) in self.depth if starter is None or s == starter}

    def exclusions(self) -> Dict[str, int]:
        out: Dict[str, int] = {}
        for ds in self.decisions.values():
            for d in ds:
                if not d.admitted:
                    out[d.rule_id] = out.get(d.rule_id, 0) + 1
        return out

    def summary(self) -> dict:
        n_edges = sum(1 for ds in self.decisions.values() for d in ds if d.admitted)
        return {"seed": self.seed.to_dict(), "rules": self.rules.name, "depth_limit": self.depth_limit,
                "nodes": len(self.depth), "expanded_nodes": len(self.decisions),
                "admitted_branches": n_edges, "excluded_branches_by_rule": self.exclusions(),
                "complete": self.complete}


def expand(seed: Seed, rules: RuleSet, depth: Optional[int] = None) -> Field:
    """Breadth-first enumeration of the field grown from `seed` under `rules`.

    depth=None expands until nothing new appears (the field is finite: at most 2 x 5,478 nodes).
    Nodes are deduplicated by (board, starter), so under R2/R3 the field is a graph with cycles,
    not a tree; `depth` records the first level at which a node is reached.
    """
    f = Field(seed, rules, depth)
    f.depth[seed.key] = 0
    q = deque([seed.key])
    frontier_open = False
    while q:
        n = q.popleft()
        d = f.depth[n]
        if depth is not None and d >= depth:
            frontier_open = frontier_open or any(x.admitted and x.child not in f.depth
                                                 for x in decide_all(*n, rules))
            continue
        ds = decide_all(n[0], n[1], rules)
        f.decisions[n] = ds
        for x in ds:
            if x.admitted and x.child not in f.depth:
                f.depth[x.child] = d + 1
                q.append(x.child)
    f.complete = not frontier_open
    return f


def count_complete_games(seed: Seed, rules: RuleSet) -> int:
    """Number of distinct admitted paths from the seed to a finished board.

    Only meaningful when the field is acyclic (e.g. FORWARD). Raises ValueError on a cycle,
    because then the number of paths is unbounded.
    """
    memo: Dict[Node, int] = {}
    on_stack = set()

    def walk(n: Node) -> int:
        if n in memo:
            return memo[n]
        if finished(n[0]):
            memo[n] = 1
            return 1
        if n in on_stack:
            raise ValueError("field has a cycle under these rules; path count is unbounded")
        on_stack.add(n)
        total = sum(walk(x.child) for x in decide_all(*n, rules) if x.admitted)
        on_stack.discard(n)
        memo[n] = total
        return total

    return walk(seed.key)
