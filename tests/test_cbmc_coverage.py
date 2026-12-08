"""Anti-vacuity evidence from the engine: location coverage of the original under the equivalence harness
(mcdc.cbmc_equiv.coverage), the random test's pointer-buffer length, and the entry-state recheck's assumption text."""
import shutil

import pytest

from mcdc import cbmc_equiv as C

pytestmark = pytest.mark.skipif(not (shutil.which("cbmc") and shutil.which("clang")), reason="cbmc/clang not installed")

# a global pointer that is NULL at program start: every input that reaches the dereference is excluded (the
# original's invalid access becomes an assumption), so an equivalence result says nothing about that branch
NULLPTR = "static int *p;\nint f(int x)\n{\n  if (x > 0)\n    return *p;\n  return 0;\n}\n"


def _w(tmp_path, name, text):
    f = tmp_path / name
    f.write_text(text)
    return str(f)


def test_coverage_lists_reference_lines_no_admitted_execution_reaches(tmp_path):
    a = _w(tmp_path, "a.c", NULLPTR)
    r = C.coverage(a, a, "f", timeout=60)
    assert r["error"] is None and r["uncovered"] == ["return *p;"] and r["covered"] == r["goals"] - 1


def test_coverage_complete_for_if_return_and_fast_for_multiplication(tmp_path):
    # `if (c) return 1; else return 0;` leaves a dead jump on the return's line: not reported as uncovered
    a = _w(tmp_path, "a.c", "int e(int r)\n{\n  if (r == -1)\n    return 1;\n  else\n    return 0;\n}\n")
    r = C.coverage(a, a, "e", timeout=60)
    assert r["error"] is None and r["uncovered"] == [] and r["goals"] == r["covered"] > 0
    # the harness's output comparisons are dropped: a multiplication must not turn into an equivalence proof
    m = _w(tmp_path, "m.c", "int fix_mpy(int a, int b)\n{\n  a = (((int) a) * ((int) b)) >> 15;\n  return a;\n}\n")
    r = C.coverage(m, m, "fix_mpy", timeout=30)
    assert r["error"] is None and r["uncovered"] == []


def test_coverage_depends_on_pointer_buffer_bound(tmp_path):
    a = _w(tmp_path, "a.c", "void ark(unsigned char *s, const unsigned char *k)\n{\n  for (int i = 0; i < 16; i++)\n"
           "    s[i] ^= k[i];\n}\n")
    assert C.coverage(a, a, "ark", unwind=8, elems=4, timeout=60)["uncovered"]
    assert C.coverage(a, a, "ark", unwind=33, elems=32, timeout=60)["uncovered"] == []


def test_random_compare_pointer_buffers_long_enough_for_the_function(tmp_path):
    # identical versions writing 16 elements: with 4-element buffers the original's out-of-bounds writes land in
    # the other version's buffer and show up as differences (harness artefact); with 256 elements there are none
    a = _w(tmp_path, "a.c", "void ark(unsigned char *s, const unsigned char *k)\n{\n  for (int i = 0; i < 16; i++)\n"
           "    s[i] ^= k[i];\n}\n")
    r = C.random_compare(a, a, "ark", n=300, seed=1, elems=256)
    assert r["error"] is None and r["diff"] == 0 and r["ok"] > 0


def test_successful_entry_recheck_is_not_reported_as_unchecked(tmp_path):
    a = _w(tmp_path, "a.c", "int g = 3;\nint f(int x) { return x + g; }\n")
    b = _w(tmp_path, "b.c", "int g = 3;\nint f(int y) { return g + y; }\n")
    r = C.check(a, b, "f")
    assert r.verdict == "proven"
    assert not any(s.startswith("not checked from arbitrary entry values") for s in r.assumptions)
