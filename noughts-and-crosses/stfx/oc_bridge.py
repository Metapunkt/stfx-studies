"""Optional bridge to Open Closure (github.com/Metapunkt/Open_Closure).

Converts an STFX closure step into Open Closure `ClosureItem`s, so the same role vocabulary
(selected / complement / blocked, with `forbidden` and `reason`) can be read by Open Closure
tooling. STFX itself does not need Open Closure, torch or numpy. Importing closure_router pulls
in torch (closure.py imports core.py), so this bridge needs that environment.

Note: `salience` is set to 1.0 for the chosen branch and 0.0 otherwise. It is a marker of the
selection, not a learned or computed relevance score.
"""
from __future__ import annotations

import sys
from typing import List, Optional

from .board import format_board


def to_closure_items(closure, step_index: int, oc_repo: Optional[str] = None) -> List[object]:
    if oc_repo and oc_repo not in sys.path:
        sys.path.insert(0, oc_repo)
    from closure_router.closure import ClosureItem, SELECTED, COMPLEMENT, BLOCKED  # needs torch

    st = closure.steps[step_index]
    names = {r.id: r.name for r in closure.rules.rules}
    items = []
    for d in st.decisions:
        if d.cell == st.chosen.cell:
            role = SELECTED
        elif d.admitted:
            role = COMPLEMENT
        else:
            role = BLOCKED
        text = f"cell {d.cell} of {format_board(st.node[0])}"
        if d.child is not None:
            text += f" -> {format_board(d.child[0])}"
        items.append(ClosureItem(text=text, source=d.rule_id, role=role,
                                 salience=1.0 if role == SELECTED else 0.0,
                                 forbidden=not d.admitted,
                                 reason=f"{d.rule_id} {names[d.rule_id]}"))
    return items
