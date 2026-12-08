"""Hybrid backend (CBMC reasoning, Proofline harness + native confirmation): verdict taxonomy on small pairs."""
import os
import shutil
import tempfile

import pytest

from mcdc.cbmc_equiv import check

pytestmark = pytest.mark.skipif(not shutil.which("cbmc"), reason="cbmc not installed")

OLD = r"""
#include <stdint.h>
typedef struct { int32_t x, y; } pt_t;
static int counter;
static int helper(int v) { return v * 3 + 1; }
int use_helper(int v) { return helper(v) + helper(v + 1); }
int norm(pt_t *p) { if (!p) return -1; if (p->x < 0) p->x = -p->x; return p->x + p->y; }
int bump(int k) { counter += k; return counter; }
int get(const int *p) { return p ? *p : 0; }
int16_t half(int16_t a) { return a / 2; }
int add(int a, unsigned char b) { return a + b; }
"""
NEW = r"""
#include <stdint.h>
typedef struct { int32_t x, y; } pt_t;
static int counter;
static int helper(int v) { return 3 * v + 1; }
int use_helper(int v) { return 6 * v + 5; }
int norm(pt_t *p) { if (!p) return -1; p->x = p->x < 0 ? -p->x : p->x; return p->y + p->x; }
int bump(int k) { counter = counter + k; return counter + (k == 7); }
int get(const int *p) { return *p; }
int16_t half(int16_t a) { return a >> 1; }
int add(int a, unsigned char b) { return b + a; }
"""


def test_verdicts():
    with tempfile.TemporaryDirectory() as td:
        o, n = os.path.join(td, "o.c"), os.path.join(td, "n.c")
        open(o, "w").write(OLD)
        open(n, "w").write(NEW)
        v = {f: check(o, n, f, timeout=60) for f in ("use_helper", "norm", "bump", "get", "half", "add")}
        assert v["use_helper"].verdict == "proven"          # calls into same-file helper, wraparound arithmetic
        assert v["add"].verdict == "proven"
        assert v["norm"].verdict == "bounded"               # pointer input modelled as a finite buffer
        assert v["bump"].verdict == "different" and "k=7" in v["bump"].counterexample   # global state
        assert v["half"].verdict == "different"             # / 2 vs >> 1 on negative odd values
        assert v["get"].verdict == "different" and "crash" in v["get"].note   # rewrite drops the NULL check


CLAMP_OLD = r"""
int clamp(short *s, int count, short lo, short hi) {
  int changed = 0;
  if (s == 0 || count <= 0) return 0;
  if (count > 4) count = 4;
  for (int i = 0; i < count; i++) { if (s[i] < lo) { s[i] = lo; changed++; } else if (s[i] > hi) { s[i] = hi; changed++; } }
  return changed;
}
"""
CLAMP_NEW = CLAMP_OLD.replace("s[i] > hi", "s[i] >= hi")


def test_no_vacuous_bounded_verdict():
    """Regression: the unwind bound used to cut the harness's own memcpy loops, making every path unreachable and
    a real difference look 'bounded' equivalent. Library loops now have their own bound, and a reachability label
    turns a vacuous result into 'inconclusive'."""
    with tempfile.TemporaryDirectory() as td:
        o, n = os.path.join(td, "o.c"), os.path.join(td, "n.c")
        open(o, "w").write(CLAMP_OLD)
        open(n, "w").write(CLAMP_NEW)
        r = check(o, n, "clamp", timeout=60)
        assert r.verdict == "different" and "s={" in r.counterexample
        assert check(o, o, "clamp", timeout=60).verdict == "bounded"
        low = check(o, n, "clamp", unwind=1, timeout=60, escalate=False, beyond_check=False)  # too few unwindings: says so
        assert low.verdict == "bounded" and any("unwound at most 1" in a for a in low.assumptions)
        low = check(o, n, "clamp", unwind=1, timeout=60, escalate=False)  # and the native check beyond the bound finds it
        assert low.verdict == "different" and "beyond them" in low.note


EXIT_OLD = r"""
#include <stdlib.h>
static int seeded;
int draw(int n) { if (!seeded) exit(1); return n; }
"""
EXIT_NEW = EXIT_OLD.replace("return n;", "return n + 1;")


def test_exit_paths_are_not_silently_dropped():
    """Regression: paths that call exit() never reach the comparison; a difference hidden behind them used to come
    out 'proven'. Now such a result is inconclusive with the reason."""
    with tempfile.TemporaryDirectory() as td:
        o, n = os.path.join(td, "o.c"), os.path.join(td, "n.c")
        open(o, "w").write(EXIT_OLD)
        open(n, "w").write(EXIT_NEW)
        r = check(o, n, "draw", timeout=60)
        assert r.verdict == "inconclusive" and "exit" in r.note
