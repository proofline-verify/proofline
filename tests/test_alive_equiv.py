"""Alive2 as a second C-vs-C backend: verdicts, native replay, and the guards against Alive2 equivalences that do not
mean the programs behave the same (differently initialised globals; a differing callee left after inlining).
Needs alive-tv (ALIVE_TV)."""
import pytest

from mcdc import alive_equiv as A

pytestmark = pytest.mark.skipif(not A.available(), reason="alive-tv not installed")

OLD = """int g = 3;
static int helper(int x) { return x * 2; }
int f(int x) { return helper(x) + 1; }
int sat(int x) { if (x > 100) return 100; return x; }
int loop(int n) { int s = 0; for (int i = 0; i < n && i < 4; i++) s += i; return s; }
int usesg(int x) { return x + g; }
int rec(int n) { return n <= 0 ? 0 : 1 + rec(n - 1); }
int callrec(int n) { return rec(n & 3); }
"""
NEW = """int g = 4;
static int helper(int x) { return x + x; }
int f(int x) { return 1 + helper(x); }
int sat(int x) { if (x >= 100) return 100; if (x == 7) return 8; return x; }
int loop(int n) { int s = 0; for (int i = 0; i < n && i < 4; i++) s = s + i; return s; }
int usesg(int x) { return x + g; }
int rec(int n) { return n <= 0 ? 0 : 2 + rec(n - 1); }
int callrec(int n) { return rec(n & 3); }
"""


@pytest.fixture
def pair(tmp_path):
    a, b = tmp_path / "o.c", tmp_path / "n.c"
    a.write_text(OLD)
    b.write_text(NEW)
    return str(a), str(b)


def test_inlined_refactor_is_proven(pair):
    assert A.check(*pair, "f", timeout=60).verdict == "proven"


def test_counterexample_is_replayed_natively(pair):
    r = A.check(*pair, "sat", timeout=60)
    assert r.verdict == "different" and r.counterexample == {"x": 7} and (r.old_value, r.new_value) == ("7", "8")


def test_loops_give_bounded(pair):
    r = A.check(*pair, "loop", timeout=60)
    assert r.verdict == "bounded" and any("unrolled" in a for a in r.assumptions)


def test_differently_initialised_global_blocks_equivalence(pair):
    r = A.check(*pair, "usesg", timeout=60)
    assert r.verdict == "inconclusive" and "global(s) g" in r.note


def test_differing_callee_left_after_inlining_blocks_equivalence(pair):
    r = A.check(*pair, "callrec", timeout=60)
    assert r.verdict == "inconclusive" and "calls to rec" in r.note


def test_difference_beyond_loop_bound_found_natively(tmp_path):
    # equal within 8 iterations; the versions differ from the 20th iteration on
    a, b = tmp_path / "o.c", tmp_path / "n.c"
    a.write_text("int cnt(int n) { int s = 0; for (int i = 0; i < n; i++) s += 1; return s; }\n")
    b.write_text("int cnt(int n) { int s = 0; for (int i = 0; i < n; i++) s += (i < 20); return s; }\n")
    r = A.check(str(a), str(b), "cnt", timeout=60)
    assert r.verdict == "different" and "beyond that bound" in r.note
