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
