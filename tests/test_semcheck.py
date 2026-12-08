"""Semantic validity of counterexamples under CBMC's model of C with all undefined-behaviour checks: a difference
on an input where the original has undefined behaviour is not a behaviour change, whatever the native run shows."""
import shutil

import pytest

from mcdc import cbmc_equiv as C

pytestmark = pytest.mark.skipif(not shutil.which("cbmc"), reason="cbmc not installed")


def _pair(tmp_path, old, new):
    a, b = tmp_path / "o.c", tmp_path / "n.c"
    a.write_text(old)
    b.write_text(new)
    return str(a), str(b)


def test_valid_difference(tmp_path):
    o, n = _pair(tmp_path, "int cnt(int n) { int s = 0; for (int i = 0; i < n; i++) s += 1; return s; }\n",
                 "int cnt(int n) { int s = 0; for (int i = 0; i < n; i++) s += (i < 40); return s; }\n")
    r = C.validate(o, n, "cnt", {"n": 100})
    assert r.status == "valid", r
    assert not r.old_ub


def test_signed_overflow_in_original_is_invalid(tmp_path):
    o, n = _pair(tmp_path, "int up(int x) { return x + 1 < 0 ? 0 : 1; }\n", "int up(int x) { return x < -1 ? 0 : 1; }\n")
    r = C.validate(o, n, "up", {"x": 2147483647})
    assert r.status == "invalid" and any("overflow" in u for u in r.old_ub), r


def test_uninitialised_read_in_original_is_invalid(tmp_path):
    # UBSan does not detect this; CBMC's uninitialised-local check does
    o, n = _pair(tmp_path, "int f(int x) { int y; if (x > 0) y = 1; return y; }\n",
                 "int f(int x) { return x > 0 ? 1 : 7; }\n")
    r = C.validate(o, n, "f", {"x": 0})
    assert r.status == "invalid" and any("uninit" in u.lower() for u in r.old_ub), r


def test_in_object_out_of_bounds_read_in_original_is_invalid(tmp_path):
    old = "struct s { int a[2]; int b; };\nint g(int i) { struct s v = {{1, 2}, 9}; return v.a[i]; }\n"
    new = "int g(int i) { return i == 0 ? 1 : i == 1 ? 2 : 0; }\n"
    o, n = _pair(tmp_path, old, new)
    r = C.validate(o, n, "g", {"i": 2})
    assert r.status == "invalid", r


def test_rewrite_ub_is_recorded(tmp_path):
    o, n = _pair(tmp_path, "int h(int x) { return x > 100 ? 0 : x; }\n",
                 "int h(int x) { int a[4] = {0}; return x > 100 ? a[x] : x; }\n")
    r = C.validate(o, n, "h", {"x": 101})
    assert r.status in ("valid", "unknown") and r.new_ub, r


def test_buffer_argument(tmp_path):
    o, n = _pair(tmp_path, "int sum(int *p) { int s = 0; for (int i = 0; i < 8; i++) s += p[i]; return s; }\n",
                 "int sum(int *p) { int s = 0; for (int i = 0; i < 7; i++) s += p[i]; return s; }\n")
    assert C.validate(o, n, "sum", {"p": [0, 0, 0, 0, 0, 0, 0, 5]}, elems=8).status == "valid"
    assert C.validate(o, n, "sum", {"p": [1, 2]}, elems=4).status == "invalid"  # the original reads past 4 elements
