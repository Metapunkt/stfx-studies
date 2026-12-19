"""STFX demo: seed -> declared rules -> field -> closure -> trace -> audit.

Run:  python demo.py            (no dependencies beyond the standard library)
Writes demo_trace.json next to this file.
"""
import json
import os

import stfx as S

print("== Field sizes under each declared rule set ==")
for seed, rules in ((S.EMPTY_X, S.FORWARD), (S.SEED, S.FORWARD), (S.SEED, S.RESEED), (S.SEED, S.MEMORY)):
    f = S.expand(seed, rules)
    s = f.summary()
    print(f"  seed {s['seed']['board']} rules={rules.name:8s} nodes={s['nodes']:6d} "
          f"admitted={s['admitted_branches']:6d} excluded={s['excluded_branches_by_rule']}")
print("  complete games from the empty board (FORWARD):", S.count_complete_games(S.EMPTY_X, S.FORWARD))
print("  complete games from the seed (FORWARD):       ", S.count_complete_games(S.SEED, S.FORWARD))

print("\n== Closure: the six-move game to the seed, X wins at the centre, re-seed from cell 0 ==")
path = [c for c, _ in S.SIX_MOVE_GAME] + [4, 0]
field = S.expand(S.EMPTY_X, S.MEMORY)
closure = S.close(S.EMPTY_X, S.MEMORY, path, field=field, label="six-move game -> seed -> X wins -> re-seed")
print(S.explain(closure))

trace = closure.to_dict()
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "demo_trace.json")
with open(out, "w") as fh:
    json.dump(trace, fh, indent=2)

print("\n== Independent audit of the JSON trace ==")
a = S.audit(json.load(open(out)))
print(f"  verified={a['verified']} steps={a['steps']} branches_checked={a['branches_checked']} "
      f"exclusions_rederived={a['exclusions_rederived']} failures={a['failures']}")
print("  proves:");          [print("   -", p) for p in a["proves"]]
print("  does not prove:");  [print("   -", p) for p in a["does_not_prove"]]

print("\n== Tampered trace: claim an excluded branch was used ==")
bad = json.load(open(out))
st = bad["steps"][2]
st["excluded"] = [e for e in st["excluded"] if e["cell"] != 0]
st["chosen"]["cell"] = 0
bad["path"][2] = 0
a2 = S.audit(bad)
print(f"  verified={a2['verified']}")
for f_ in a2["failures"]:
    print("   -", f_)

print("\n== Trying to close through an excluded branch is refused ==")
try:
    S.close(S.SEED, S.RESEED, [0])
except S.ExcludedBranchError as e:
    print("  ", e)
