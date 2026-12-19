"""Closure: select one path through the field and record what the declared rules excluded.

Two axes, kept apart as in Open Closure's ClosureConstructor:
  admissibility (normative, from the declared rules): admitted vs EXCLUDED, with the rule id;
  selection     (descriptive, a choice made by whoever closes the field): the chosen branch.
The selection never overrides admissibility: choosing an excluded branch raises an error.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from typing import List, Optional, Sequence

from .board import SYMBOL, Seed, finished, format_board, to_move, win_line
from .field import Decision, Field, Node, decide_all
from .rules import RuleSet

STFX_TRACE_VERSION = "stfx-trace/0.1"

# Open Closure role vocabulary (closure_router/closure.py), reused for the trace.
SELECTED, COMPLEMENT, BLOCKED = "selected", "complement", "blocked"


class ExcludedBranchError(ValueError):
    pass


@dataclass(frozen=True)
class Step:
    index: int
    node: Node
    chosen: Decision
    decisions: tuple   # all 9 Decisions for this board

    @property
    def state(self) -> str:
        return "finished" if finished(self.node[0]) else "live"

    def to_dict(self) -> dict:
        b, s = self.node
        return {
            "index": self.index,
            "board": format_board(b), "cells": list(b), "starter": SYMBOL[s],
            "state": self.state,
            "to_move": SYMBOL[to_move(b, s)] if self.state == "live" else None,
            "chosen": {"cell": self.chosen.cell, "rule": self.chosen.rule_id,
                       "child": {"board": format_board(self.chosen.child[0]),
                                 "cells": list(self.chosen.child[0]),
                                 "starter": SYMBOL[self.chosen.child[1]]}},
            "admitted_not_chosen": [{"cell": d.cell, "rule": d.rule_id} for d in self.decisions
                                    if d.admitted and d.cell != self.chosen.cell],
            "excluded": [{"cell": d.cell, "rule": d.rule_id} for d in self.decisions if not d.admitted],
        }


@dataclass
class Closure:
    seed: Seed
    rules: RuleSet
    steps: List[Step]
    label: str = ""

    @property
    def result(self) -> Node:
        return self.steps[-1].chosen.child if self.steps else self.seed.key

    def to_dict(self) -> dict:
        rb, rs = self.result
        return {
            "version": STFX_TRACE_VERSION,
            "domain": "noughts-and-crosses",
            "label": self.label,
            "seed": self.seed.to_dict(),
            "rules": self.rules.to_dict(),
            "path": [s.chosen.cell for s in self.steps],
            "steps": [s.to_dict() for s in self.steps],
            "result": {"board": format_board(rb), "cells": list(rb), "starter": SYMBOL[rs],
                       "state": "finished" if finished(rb) else "live",
                       "win_line": list(win_line(rb)) if win_line(rb) else None},
        }

    def to_json(self, **kw) -> str:
        return json.dumps(self.to_dict(), **kw)

    def roles(self) -> List[List[dict]]:
        """Per step, every branch with an Open Closure-style role (selected/complement/blocked)."""
        out = []
        for st in self.steps:
            row = []
            for d in st.decisions:
                role = SELECTED if d.cell == st.chosen.cell else (COMPLEMENT if d.admitted else BLOCKED)
                row.append({"cell": d.cell, "role": role, "rule": d.rule_id, "forbidden": not d.admitted})
            out.append(row)
        return out


def close(seed: Seed, rules: RuleSet, path: Sequence[int], field: Optional[Field] = None,
          label: str = "") -> Closure:
    """Follow `path` (a list of cells 0..8) from the seed, one cell per step.

    Each chosen cell must be ADMITTED by the declared rules; otherwise ExcludedBranchError names
    the excluding rule. If `field` is given, every visited node must also lie in that field.
    """
    node = seed.key
    steps: List[Step] = []
    for i, cell in enumerate(path):
        if not 0 <= int(cell) <= 8:
            raise ValueError(f"step {i}: cell {cell} out of range 0..8")
        if field is not None and node not in field.depth:
            raise ValueError(f"step {i}: board {format_board(node[0])} is not in the given field")
        ds = tuple(decide_all(node[0], node[1], rules))
        chosen = ds[int(cell)]
        if not chosen.admitted:
            raise ExcludedBranchError(
                f"step {i}: cell {cell} of {format_board(node[0])} is excluded by rule {chosen.rule_id}")
        steps.append(Step(i, node, chosen, ds))
        node = chosen.child
    if field is not None and node not in field.depth:
        raise ValueError(f"result {format_board(node[0])} is not in the given field")
    return Closure(seed, rules, steps, label)


def explain(closure) -> str:
    """Readable account of a closure (accepts a Closure or its JSON dict)."""
    t = closure.to_dict() if isinstance(closure, Closure) else closure
    names = {r["id"]: r["name"] for r in t["rules"]["rules"]}
    lines = [f"STFX closure{(' - ' + t['label']) if t.get('label') else ''}",
             f"seed {t['seed']['board']} (starter {t['seed']['starter']}); "
             f"rules '{t['rules']['name']}' in order {', '.join(t['rules']['order'])}",
             f"path (cells): {t['path']}"]
    for st in t["steps"]:
        ch = st["chosen"]
        who = f"{st['to_move']} to move" if st["state"] == "live" else "finished"
        lines.append(f"  step {st['index']}: {st['board']} ({who}) -> cell {ch['cell']} "
                     f"by {ch['rule']} ({names[ch['rule']]}) -> {ch['child']['board']}"
                     + (f" [new game, {ch['child']['starter']} starts]" if ch["rule"] == "R2" else ""))
        if st["admitted_not_chosen"]:
            alts = ", ".join(f"{a['cell']}:{a['rule']}" for a in st["admitted_not_chosen"])
            lines.append(f"      admitted, not chosen: {alts}")
        by_rule = {}
        for e in st["excluded"]:
            by_rule.setdefault(e["rule"], []).append(e["cell"])
        for rid, cells in by_rule.items():
            lines.append(f"      EXCLUDED by {rid} ({names[rid]}): cells {cells}")
    r = t["result"]
    lines.append(f"result: {r['board']} ({r['state']}"
                 + (f", line {r['win_line']}" if r["win_line"] else "") + ")")
    return "\n".join(lines)
