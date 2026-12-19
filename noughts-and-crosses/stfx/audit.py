"""Independent audit of an STFX trace.

The auditor reads ONLY the JSON trace. It does not import the engine (field.py, rules.py,
board.py); it re-implements noughts-and-crosses legality and the meaning of each rule id from
scratch, re-derives every branch decision, and compares.

What a passing audit shows:
  - the seed is a legal position for its declared starter;
  - every step's board is the previous step's result (the path is connected);
  - every board on the path is a legal position;
  - for every branch of every step, the rule the trace records is the rule the auditor derives
    from the declared rule order, so every exclusion is attributed to the right rule;
  - the chosen branch at each step is admitted, i.e. no excluded branch was used;
  - each chosen child is exactly what its rule produces, and the result matches the last child.

What it does NOT show:
  - that the declared rules are good, meaningful or the right ones for the work;
  - that the selection (which admitted branch was chosen) was justified; selection is a choice;
  - that the whole field was enumerated correctly (the count tests check that separately);
  - full independence: engine and auditor were written by the same author, so a shared
    misreading of a rule would pass both; the known-count tests are the external anchor;
  - anything about an image rendered from the field, or about any domain other than this toy one.
"""
from __future__ import annotations

from typing import List, Optional

_LINES = [(0, 1, 2), (3, 4, 5), (6, 7, 8), (0, 3, 6), (1, 4, 7), (2, 5, 8), (0, 4, 8), (2, 4, 6)]
_MARK = {"X": 1, "O": 2}
_KNOWN = {"R1": "expansion", "R2": "expansion", "R3": "expansion",
          "X0": "exclusion", "X1": "exclusion", "X2": "exclusion", "X3": "exclusion"}

PROVES = [
    "seed and every board on the path are legal positions (re-derived from mark counts and lines)",
    "the path is connected: each step starts from the previous step's result",
    "every branch's recorded rule equals the rule re-derived from the declared order",
    "no excluded branch was used: each chosen branch is admitted by its rule",
    "each chosen child is exactly what its rule produces; the result equals the last child",
]
DOES_NOT_PROVE = [
    "that the declared rules are the right or meaningful ones",
    "that the choice among admitted branches was justified (selection is a choice)",
    "that the full field enumeration is correct (covered by the known-count tests instead)",
    "independence from a misreading shared by engine and auditor (same author)",
    "anything about rendered images or other domains",
]


def _lines_of(b, m):
    return [l for l in _LINES if b[l[0]] == b[l[1]] == b[l[2]] == m]


def _done(b):
    return bool(_lines_of(b, 1) or _lines_of(b, 2)) or 0 not in b


def _next(b, s):
    o = 3 - s
    return s if sum(v == s for v in b) == sum(v == o for v in b) else o


def _illegal(b, s) -> Optional[str]:
    if not isinstance(b, (list, tuple)) or len(b) != 9 or any(v not in (0, 1, 2) for v in b):
        return "malformed board"
    o = 3 - s
    ns, no = sum(v == s for v in b), sum(v == o for v in b)
    if ns - no not in (0, 1):
        return "impossible mark counts"
    wx, wo = _lines_of(b, 1), _lines_of(b, 2)
    if wx and wo:
        return "both players have a line"
    for m, ls in ((1, wx), (2, wo)):
        if ls:
            last = 3 - _next(b, s)
            if m != last:
                return "winner did not make the last move"
            common = set(ls[0])
            for l in ls[1:]:
                common &= set(l)
            if not common:
                return "disjoint winning lines"
    return None


def _derive(b, s, c, order):
    """Auditor's own reading of the rules: returns (rule_id, child_cells, child_starter)."""
    done = _done(b)
    last = None if not any(b) else 3 - _next(b, s)
    for rid in order:
        if rid == "R1" and not done and b[c] == 0:
            nb = list(b); nb[c] = _next(b, s); return rid, nb, s
        if rid == "R2" and done and b[c] != 0:
            return rid, [0] * 9, b[c]
        if rid == "R3" and not done and b[c] != 0 and b[c] == last:
            nb = list(b); nb[c] = 0; return rid, nb, s
        if rid == "X1" and not done and b[c] != 0:
            return rid, None, None
        if rid == "X2" and done:
            return rid, None, None
        if rid == "X3" and not done and b[c] != 0 and b[c] != last:
            return rid, None, None
        if rid == "X0":
            return rid, None, None
    return "X0", None, None


def audit(trace: dict) -> dict:
    fails: List[str] = []
    n_checked = n_excl = 0
    try:
        order = list(trace["rules"]["order"])
        unknown = [r for r in order if r not in _KNOWN]
        if unknown:
            fails.append(f"auditor has no reading of rule ids {unknown}; cannot verify")
        if order[-1:] != ["X0"]:
            fails.append("declared order must end with the fail-safe X0")
        declared_kind = {r["id"]: r["kind"] for r in trace["rules"]["rules"]}
        for rid, k in declared_kind.items():
            if rid in _KNOWN and _KNOWN[rid] != k:
                fails.append(f"rule {rid} declared as {k}, auditor reads it as {_KNOWN[rid]}")
        b, s = list(trace["seed"]["cells"]), _MARK[trace["seed"]["starter"]]
        p = _illegal(b, s)
        if p:
            fails.append(f"seed illegal: {p}")
        if [st["chosen"]["cell"] for st in trace["steps"]] != list(trace["path"]):
            fails.append("path does not match the chosen cells of the steps")
        for st in trace["steps"]:
            i = st["index"]
            if list(st["cells"]) != b or _MARK[st["starter"]] != s:
                fails.append(f"step {i}: board is not the previous result (path broken)")
                b, s = list(st["cells"]), _MARK[st["starter"]]
            p = _illegal(b, s)
            if p:
                fails.append(f"step {i}: illegal board: {p}")
            recorded = {}
            for e in st["excluded"]:
                recorded[e["cell"]] = ("excluded", e["rule"])
            for a in st["admitted_not_chosen"]:
                recorded[a["cell"]] = ("admitted", a["rule"])
            ch = st["chosen"]
            if ch["cell"] in recorded:
                fails.append(f"step {i}: chosen cell {ch['cell']} also listed as {recorded[ch['cell']][0]}")
            recorded[ch["cell"]] = ("chosen", ch["rule"])
            if sorted(recorded) != list(range(9)):
                fails.append(f"step {i}: trace does not account for all 9 branches")
            for c in range(9):
                rid, child, cs = _derive(b, s, c, order)
                n_checked += 1
                admitted = _KNOWN.get(rid) == "expansion"
                if not admitted:
                    n_excl += 1
                got = recorded.get(c)
                if got is None:
                    continue
                if got[1] != rid:
                    fails.append(f"step {i} cell {c}: trace says {got[1]}, auditor derives {rid}")
                if got[0] == "excluded" and admitted:
                    fails.append(f"step {i} cell {c}: recorded excluded but rules admit it ({rid})")
                if got[0] in ("admitted", "chosen") and not admitted:
                    fails.append(f"step {i} cell {c}: {got[0]} but excluded by {rid}")
                if got[0] == "chosen" and admitted:
                    if list(ch["child"]["cells"]) != child or _MARK[ch["child"]["starter"]] != cs:
                        fails.append(f"step {i}: chosen child does not match what {rid} produces")
            b, s = list(ch["child"]["cells"]), _MARK[ch["child"]["starter"]]
        if list(trace["result"]["cells"]) != b or _MARK[trace["result"]["starter"]] != s:
            fails.append("result does not equal the last chosen child")
    except (KeyError, TypeError, IndexError) as exc:
        fails.append(f"malformed trace: {exc!r}")
    return {"verified": not fails, "failures": fails, "steps": len(trace.get("steps", [])),
            "branches_checked": n_checked, "exclusions_rederived": n_excl,
            "proves": PROVES, "does_not_prove": DOES_NOT_PROVE}
