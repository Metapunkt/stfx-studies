"""STFX tests. Run with `python -m pytest -q tests` or plainly with `python tests/test_stfx.py`."""
import copy
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import stfx as S  # noqa: E402

GAME_CELLS = [c for c, _ in S.SIX_MOVE_GAME]


# --- known counts -------------------------------------------------------------------------
def test_reachable_positions_5478():
    f = S.expand(S.EMPTY_X, S.FORWARD)
    assert f.complete and len(f.boards()) == 5478


def test_complete_games_255168():
    assert S.count_complete_games(S.EMPTY_X, S.FORWARD) == 255168


def test_o_start_mirror_counts():
    assert len(S.expand(S.EMPTY_O, S.FORWARD).boards()) == 5478
    assert S.count_complete_games(S.EMPTY_O, S.FORWARD) == 255168


def test_reseed_field_covers_both_starters():
    f = S.expand(S.SEED, S.RESEED)
    assert f.complete and len(f.nodes) == 2 * 5478
    assert len(f.boards(S.X)) == 5478 and len(f.boards(S.O)) == 5478


def test_cycle_detected_under_memory():
    try:
        S.count_complete_games(S.SEED, S.MEMORY)
    except ValueError:
        return
    raise AssertionError("expected a cycle under remembrance")


def test_depth_limit():
    f1 = S.expand(S.EMPTY_X, S.FORWARD, depth=1)
    assert len(f1.nodes) == 10 and not f1.complete
    assert S.expand(S.EMPTY_X, S.FORWARD, depth=9).complete


# --- seed validity ------------------------------------------------------------------------
def test_seed_valid():
    assert S.SEED.board == S.parse_board("XOX/O.O/..X")
    assert S.to_move(S.SEED.board, S.X) == S.X and not S.finished(S.SEED.board)


def test_original_seed_rejected():
    try:
        S.Seed.parse("XOX/O.O/O.X")
    except ValueError as e:
        assert "counts" in str(e)
        return
    raise AssertionError("original XOX/O.O/O.X should be illegal (4 O vs 3 X)")


def test_other_illegal_seeds():
    for bad in ("XXX/OOO/...", "OOO/XX./XX.", "XXX/.../XXX"):
        try:
            S.Seed.parse(bad)
        except ValueError:
            continue
        raise AssertionError(bad)


def test_six_move_game_ends_at_seed():
    c = S.close(S.EMPTY_X, S.FORWARD, GAME_CELLS)
    assert c.result == S.SEED.key


# --- trace of the six-move game -----------------------------------------------------------
def test_trace_forward_exclusions():
    t = S.close(S.EMPTY_X, S.FORWARD, GAME_CELLS).to_dict()
    occupied = []
    for st, cell in zip(t["steps"], GAME_CELLS):
        assert {e["cell"] for e in st["excluded"]} == set(occupied)
        assert all(e["rule"] == "X1" for e in st["excluded"])
        assert st["chosen"]["rule"] == "R1"
        occupied.append(cell)


def test_trace_memory_exclusions():
    t = S.close(S.EMPTY_X, S.MEMORY, GAME_CELLS).to_dict()
    marks = {}
    for st, (cell, mark) in zip(t["steps"], S.SIX_MOVE_GAME):
        last = S.O if mark == S.X else S.X     # the player who moved before this step
        exp_r3 = {c for c, m in marks.items() if m == last}
        exp_x3 = {c for c, m in marks.items() if m != last}
        assert {a["cell"] for a in st["admitted_not_chosen"] if a["rule"] == "R3"} == exp_r3
        assert {e["cell"] for e in st["excluded"]} == exp_x3
        assert all(e["rule"] == "X3" for e in st["excluded"])
        marks[cell] = mark
    # at the seed (X to move, O moved last): O marks remember, X marks are excluded by X3
    ds = S.decide_all(S.SEED.board, S.X, S.MEMORY)
    assert {d.cell for d in ds if d.rule_id == "R3"} == {1, 3, 5}
    assert {d.cell for d in ds if d.rule_id == "X3"} == {0, 2, 8}
    assert {d.cell for d in ds if d.rule_id == "R1"} == {4, 6, 7}


def test_finished_board_reseed_and_x2():
    c = S.close(S.SEED, S.RESEED, [4, 0])      # X wins on the diagonal, then re-seed from cell 0
    st = c.to_dict()["steps"][1]
    assert st["state"] == "finished" and st["chosen"]["rule"] == "R2"
    assert {e["cell"] for e in st["excluded"]} == {6, 7}
    assert all(e["rule"] == "X2" for e in st["excluded"])
    assert c.result == (S.EMPTY_BOARD, S.X)
    c2 = S.close(S.SEED, S.RESEED, [4, 1])     # cell 1 holds O: the new game is O-started
    assert c2.result == (S.EMPTY_BOARD, S.O)


def test_excluded_branch_cannot_be_chosen():
    for rules, path, rid in ((S.FORWARD, [0, 0], "X1"), (S.FORWARD, [4, 0], "X2"),
                             (S.MEMORY, [0, 1, 0], "X3"), (S.RESEED, [4, 6], "X2")):
        start = S.EMPTY_X if path[:2] in ([0, 0], [0, 1]) else S.SEED
        try:
            S.close(start, rules, path)
        except S.ExcludedBranchError as e:
            assert rid in str(e), (e, rid)
            continue
        raise AssertionError((rules.name, path))


def test_failsafe_x0():
    rs = S.RuleSet("bare", (S.R1,))            # no exclusion rules declared
    ds = S.decide_all(S.SEED.board, S.X, rs)
    assert {d.cell for d in ds if d.rule_id == "X0"} == {0, 1, 2, 3, 5, 8}


# --- explain / JSON / audit ---------------------------------------------------------------
def _trace():
    return S.close(S.EMPTY_X, S.MEMORY, GAME_CELLS + [4, 0], label="test").to_dict()


def test_json_roundtrip_and_explain():
    t = _trace()
    t2 = json.loads(json.dumps(t))
    assert t2 == t
    txt = S.explain(t2)
    assert "EXCLUDED by X3" in txt and "EXCLUDED by X2" in txt and "R2 (re-seed)" in txt


def test_audit_passes_on_honest_trace():
    for rules in (S.FORWARD, S.RESEED, S.MEMORY):
        path = GAME_CELLS + ([4, 0] if rules is not S.FORWARD else [4])
        a = S.audit(S.close(S.EMPTY_X, rules, path).to_dict())
        assert a["verified"], a["failures"]


def test_audit_catches_tampering():
    base = _trace()
    tampers = []
    t = copy.deepcopy(base)       # 1) relabel an exclusion's rule
    t["steps"][3]["excluded"][0]["rule"] = "X1"; tampers.append(t)
    t = copy.deepcopy(base)       # 2) use an excluded branch: claim cell 0 was chosen at step 2
    st = t["steps"][2]; st["excluded"] = [e for e in st["excluded"] if e["cell"] != 0]
    st["chosen"]["cell"] = 0; t["path"][2] = 0; tampers.append(t)
    t = copy.deepcopy(base)       # 3) hide an exclusion entirely
    t["steps"][4]["excluded"].pop(); tampers.append(t)
    t = copy.deepcopy(base)       # 4) break the path (child changed)
    t["steps"][1]["chosen"]["child"]["cells"][7] = 1; tampers.append(t)
    t = copy.deepcopy(base)       # 5) illegal seed
    t["seed"]["cells"] = list(S.parse_board("XOX/O.O/O.X")); tampers.append(t)
    t = copy.deepcopy(base)       # 6) a rule id the auditor cannot read
    t["rules"]["order"].insert(0, "R9"); tampers.append(t)
    for i, t in enumerate(tampers, 1):
        a = S.audit(t)
        assert not a["verified"], f"tamper {i} not caught"


def test_audit_states_its_limits():
    a = S.audit(_trace())
    assert a["proves"] and a["does_not_prove"]


# --- optional cross-checks ----------------------------------------------------------------
def test_crosscheck_seed_recursion_games_py():
    path = "/workspace/seed_recursion"
    if not os.path.exists(os.path.join(path, "games.py")):
        return  # not available outside the original box
    sys.path.insert(0, path)
    try:
        import games
    except ImportError:
        return  # games.py needs numpy, which this harness does not require
    for memory, rules in ((False, S.RESEED), (True, S.MEMORY)):
        g = games.Graph(); g.memory = memory; g.build([(S.SEED.board, 1)])
        f = S.expand(S.SEED, rules)
        assert set(g.keys) == set(f.nodes)
        for n, kd in zip(g.keys, g.kind):
            ours = [games_kind(d) for d in f.decisions[n]]
            assert ours == list(kd), n


def games_kind(d):
    return {"R1": 1, "R2": 2, "R3": 3}.get(d.rule_id, 0)


def test_open_closure_bridge():
    try:
        import torch  # noqa: F401
    except ImportError:
        return  # bridge needs Open Closure's torch environment
    from stfx.oc_bridge import to_closure_items
    c = S.close(S.EMPTY_X, S.MEMORY, GAME_CELLS)
    items = to_closure_items(c, 5, oc_repo="/workspace/oc")
    roles = [it.role for it in items]
    assert roles.count("selected") == 1 and roles.count("blocked") == 2
    assert all(it.forbidden == (it.role == "blocked") for it in items)


if __name__ == "__main__":
    fns = [(n, f) for n, f in sorted(globals().items()) if n.startswith("test_") and callable(f)]
    for n, f in fns:
        f(); print("ok", n)
    print(f"{len(fns)} tests passed")
