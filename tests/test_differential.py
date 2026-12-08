"""Native lockstep differential after bounded verdicts: finds differences beyond the bounds; never reports a
difference that only appears through undefined behaviour."""
import shutil

import pytest

from mcdc import cbmc_equiv as C
from mcdc.differential import differential

OLD = "int cnt(int n) { int s = 0; for (int i = 0; i < n; i++) s += 1; return s; }\n"
NEW = "int cnt(int n) { int s = 0; for (int i = 0; i < n; i++) s += (i < 40); return s; }\n"


def _pair(tmp_path, old, new):
    a, b = tmp_path / "o.c", tmp_path / "n.c"
    a.write_text(old)
    b.write_text(new)
    return str(a), str(b)


@pytest.mark.skipif(not shutil.which("cbmc"), reason="cbmc not installed")
def test_cbmc_bounded_then_difference_beyond_the_bound(tmp_path):
    r = C.check(*_pair(tmp_path, OLD, NEW), "cnt", timeout=120)
    assert r.verdict == "different" and "beyond them" in r.note


@pytest.mark.skipif(not shutil.which("cbmc"), reason="cbmc not installed")
def test_cbmc_bounded_keeps_evidence_note(tmp_path):
    r = C.check(*_pair(tmp_path, OLD, OLD.replace("s += 1", "s = s + 1")), "cnt", timeout=120)
    assert r.verdict == "bounded" and any("native lockstep calls" in a for a in r.assumptions)


def test_difference_only_through_undefined_behaviour_is_not_reported(tmp_path):
    d = differential(*_pair(tmp_path, "int h(int x) { return x * 2 / 2; }\n", "int h(int x) { return x; }\n"), "h")
    assert d is not None and d[0] == "same"


def test_stateful_function_compared_in_lockstep(tmp_path):
    old = "static int c; int tick(void) { return ++c; }\n"
    new = "static int c; int tick(void) { c++; return c > 5000 ? 0 : c; }\n"
    d = differential(*_pair(tmp_path, old, new), "tick")
    assert d[0] == "diff" and d[1] == 5000


def test_buffer_contents_compared_for_void_function(tmp_path):
    old = "void fill(unsigned char *b, unsigned long n) { for (unsigned long i = 0; i < n; i++) b[i] ^= 0x5a; }\n"
    new = "void fill(unsigned char *b, unsigned long n) { for (unsigned long i = 0; i < n && i < 40; i++) b[i] ^= 0x5a; }\n"
    d = differential(*_pair(tmp_path, old, new), "fill")
    assert d[0] == "diff" and d[3].startswith("*b={") and d[2]["n"] > 40


def test_write_past_the_buffer_traps_instead_of_differing(tmp_path):
    # both versions write one element past the buffer: trapped by the guard page, so no claim either way
    old = "void z(int *a, int n) { for (int i = 0; i <= n; i++) a[i] = 0; }\n"
    new = "void z(int *a, int n) { for (int i = n; i >= 0; i--) a[i] = 0; }\n"
    d = differential(*_pair(tmp_path, old, new), "z")
    assert d is None or d[0] == "same"


def test_equal_buffer_functions_give_evidence(tmp_path):
    old = "int sum(const int *a, int n) { int s = 0; for (int i = 0; i < n; i++) s += a[i] & 255; return s; }\n"
    new = "int sum(const int *a, int n) { int s = 0; while (n-- > 0) s += a[n] & 255; return s; }\n"
    d = differential(*_pair(tmp_path, old, new), "sum")
    assert d[0] == "same" and d[1] > 100


@pytest.mark.skipif(not shutil.which("cbmc"), reason="cbmc not installed")
def test_difference_only_through_signed_overflow_of_the_original_is_not_reported(tmp_path):
    # original: x + 1 overflows at INT_MAX (undefined); the rewrite guards it. Only that input differs.
    old = "int up(int x) { return x + 1 < 0 ? 0 : 1; }\n"   # wraps to negative only at INT_MAX (undefined in C)
    new = "int up(int x) { return x < -1 ? 0 : 1; }\n"
    r = C.check(*_pair(tmp_path, old, new), "up", timeout=60)
    assert r.verdict == "inconclusive" and "undefined behaviour" in r.note


def test_rewrite_crash_after_original_returns_is_a_difference(tmp_path):
    old = "int g(int x) { return x & 1; }\n"
    new = "int g(int x) { volatile int *q = 0; if (x > 2) return *q; return x & 1; }\n"
    d = differential(*_pair(tmp_path, old, new), "g")
    assert d and d[0] == "diff" and d[4] == "crash", d
    r = C.validate(*_pair(tmp_path, old, new), "g", d[2])
    assert r.status == "valid" and r.new_ub, r


def test_cpu_timer_in_rewrite_is_not_a_crash(tmp_path):
    # n = INT_MAX makes each version run ~2^31 iterations: the CPU timer can fire inside the rewrite; that is a
    # resource limit, not a behaviour change
    d = differential(*_pair(tmp_path, OLD, OLD.replace("s += 1", "s = s + 1")), "cnt")
    assert d is not None and d[0] == "same", d
