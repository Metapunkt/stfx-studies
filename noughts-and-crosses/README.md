# STFX — Seed To Field Expansion

> **Credit.** STFX descends from Artrhythmetic, which was inspired by and builds on Moyo Okediji's
> Artrithmetic; this work credits Okediji's Artrithmetic explicitly.

STFX is the new name for Ayodele Arigbabu's Artrhythmetic line of work. This package is a small,
checkable reference implementation of its five stages in a deliberately toy domain, noughts and
crosses:

| Stage | Meaning | In this package |
| --- | --- | --- |
| **Seed** | A starting state | `Seed` — a legal board plus who started its game (validated on construction) |
| **Declared rules** | Rules fixed *before* expansion, each with an id and a name | `Rule`, `RuleSet` (`FORWARD`, `RESEED`, `MEMORY`) in `stfx/rules.py` |
| **Field** | Everything the rules let the seed grow into | `expand(seed, rules, depth)` → `Field` |
| **Closure** | One path selected through the field | `close(seed, rules, path)` → `Closure` |
| **Trace** | The path, plus every branch the rules excluded and by which rule | `explain()`, `Closure.to_dict()/to_json()`, `audit(trace)` |

The point is that the field means something only because the rules are declared in advance, and
the trace records not just what was chosen but what was *excluded and why*.

## Declared rules

Every branch (a cell of a board) is decided by the **first** rule in the declared order whose
condition holds. Anything no rule licenses falls to the fail-safe `X0` (exclude when nothing
admits it).

| id | name | kind | statement |
| --- | --- | --- | --- |
| R1 | forward expansion | expansion | In a live board, each empty cell holds the board after the player to move plays there. |
| R2 | re-seed | expansion | In a finished board, each marked cell holds a fresh empty game started by that mark. |
| R3 | remembrance | expansion | In a live board, each mark of the player who just moved holds the board before that move. |
| X1 | occupied cell | exclusion | In a live board, an occupied cell cannot be played (illegal move). |
| X2 | game finished | exclusion | In a finished board, no further move is allowed; the cell is ghosted. |
| X3 | remembrance only for last mover | exclusion | In a live board, a mark of the player who did not just move holds nothing. |
| X0 | fail-safe | exclusion | Any branch not licensed by a declared rule is excluded. |

Rule sets: `FORWARD = R1, X1, X2` (one ordinary game); `RESEED = R1, R2, X1, X2`;
`MEMORY = R1, R2, R3, X3, X1, X2` (the "forward remembrance" version). `X0` is always appended.

The worked seed is `XOX / O.O / ..X` with X to move: the original `XOX / O.O / O.X` with one O
removed, because the original has four O and three X and so is not a legal position (the package
rejects it). It is the end of the six-move game X(0,0) O(0,1) X(0,2) O(1,0) X(2,2) O(1,2), i.e.
cells `0, 1, 2, 3, 8, 5`.

## Usage

```python
import stfx as S

field = S.expand(S.EMPTY_X, S.FORWARD)          # whole game tree from the empty board
len(field.boards())                              # 5478 reachable positions
S.count_complete_games(S.EMPTY_X, S.FORWARD)    # 255168 complete games

# Close the field along the six-move game, let X win at the centre, then re-seed from cell 0
c = S.close(S.EMPTY_X, S.MEMORY, [0, 1, 2, 3, 8, 5, 4, 0])
print(S.explain(c))                              # readable trace
trace = c.to_dict()                              # JSON-serialisable
S.audit(trace)["verified"]                       # True; independent re-check of the trace

S.close(S.SEED, S.RESEED, [0])                   # ExcludedBranchError: ... excluded by rule X1
```

Run `python demo.py` for the full walk-through (writes `demo_trace.json`), and
`python -m pytest -q tests` (or `python tests/test_stfx.py`) for the tests. The core package uses
only the Python standard library.

## The audit, and what it does and does not prove

`audit(trace)` reads only the JSON trace. It does not import the engine; it re-implements board
legality and the meaning of each rule id, re-derives every branch of every step, and compares.

It **shows**: the seed and every board on the path are legal; the path is connected; every
branch's recorded rule is the rule the declared order gives; no excluded branch was used; each
chosen child is what its rule produces. Tampered traces (relabelled or hidden exclusions, an
excluded branch used, a broken path, an illegal seed, an unknown rule id) are rejected in the tests.

It **does not show**: that the rules are the right or meaningful ones; that the choice among
admitted branches was justified (selection is a choice, not a derivation); that the whole field
was enumerated correctly (the known-count tests anchor that separately); independence from a
misreading shared by engine and auditor, since both were written by the same author; or anything
about images rendered from a field.

## How this maps onto Open Closure

[Open Closure](https://github.com/Metapunkt/Open_Closure) already has the **closure and trace**
layer: `ClosureConstructor` keeps a descriptive relevance axis (selected / complement / latent)
separate from a normative admissibility axis (blocked, from `AdmissibilityRules` such as
`ProvenanceRule`, with a fail-safe "when uncertain, exclude"), and `ClosureRouter.explain()` /
`audit()` report what was used versus provably ignored.

STFX reuses that shape rather than the code:

- admissibility ↔ the declared rules (admitted vs excluded, with a rule id as the reason);
- relevance/selection ↔ the chosen path, kept separate and never allowed to override admissibility;
- roles: `Closure.roles()` labels each branch `selected` / `complement` / `blocked`, Open Closure's
  vocabulary; the fail-safe `X0` mirrors Open Closure's exclude-by-default stance;
- `stfx/oc_bridge.py` optionally converts a closure step into Open Closure `ClosureItem`s. It needs
  the Open Closure repo and torch, because `closure_router.closure` imports `core.py`, which imports
  torch. STFX itself needs neither.

The **seed-to-field expansion** is the new part. Open Closure's notes (88b, 90) assign that side
to BSE (named there "Bounded Symbolic Expander"), but the public repository contains no BSE
generator code: the `bse_*` experiment folders are the SciFact routing experiments, and the repo's
`.gitignore` says the public repo tracks only a selected subset of a larger local archive.

## Limits

- Noughts and crosses is a toy domain, chosen because it is small enough to enumerate exactly and
  check against known counts. Nothing here is evidence about any other domain.
- The field is finite: at most 5,478 positions per starter, 10,956 nodes in all. Under `FORWARD`
  it is an acyclic tree of games of at most 9 moves. Unbounded depth comes only from the re-seed
  rule R2 (and R3), which make the field a finite graph with cycles: depth can grow without limit,
  but positions recur rather than new ones appearing. Nodes are deduplicated by (board, starter).
- R3 treats any mark of the last mover as "possibly the last move", so it remembers positions that
  may not have occurred in this particular game, only ones consistent with it.
- The closure step does not choose a path; you supply it. STFX records and audits the choice.
- Visual renders made from this logic are separate (`/workspace/seed_recursion`) and are not
  covered by the audit.
