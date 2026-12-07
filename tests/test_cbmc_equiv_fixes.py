"""Regression tests for harness bugs in mcdc/cbmc_equiv.py found on the H8 external benchmark (hybrid run).

Each test pins a verdict that used to be wrong (too strong, or spuriously weak) and is now only as strong as what
was shown."""
import os
import shutil
import tempfile

import pytest

from mcdc import cbmc_equiv
from mcdc.cbmc_equiv import check, random_compare

pytestmark = pytest.mark.skipif(not shutil.which("cbmc"), reason="cbmc not installed")


def _pair(old, new, func, **kw):
    with tempfile.TemporaryDirectory() as td:
        o, n = os.path.join(td, "o.c"), os.path.join(td, "n.c")
        open(o, "w").write(old)
        open(n, "w").write(new)
        return check(o, n, func, timeout=kw.pop("timeout", 60), **kw)


def test_exit_in_original_is_not_vacuously_equal():
    # CBMC ends the path at exit(): the input x == 5 used to be silently excluded and the pair reported `proven`.
    r = _pair("void exit(int);\nint f(int x) { if (x == 5) exit(1); return x; }\n",
              "void exit(int);\nint f(int x) { return x + (x == 5); }\n", "f")
    assert r.verdict == "inconclusive" and "terminates the program" in r.note


def test_rewrite_that_exits_is_different():
    r = _pair("void exit(int);\nint f(int x) { return x; }\n",
              "void exit(int);\nint f(int x) { if (x == 6) exit(2); return x; }\n", "f")
    assert r.verdict == "different" and "x=6" in r.counterexample and "terminates" in r.note


def test_empty_self_loop_is_not_an_assumption():
    # By default CBMC turns `while (c) ;` into an assumption, excluding the non-terminating input: was `proven`.
    r = _pair("int g(int x) { while (x == 3) ; return x; }\n", "int g(int x) { return x; }\n", "g")
    assert r.verdict == "bounded"


def test_objects_larger_than_unwind_bound_are_compared_whole():
    # memcmp under --unwind 8 compared only the first 8 bytes of a global (and made every such pair `bounded`).
    old = "int buf[16];\nvoid put(int i, int v) { if (i >= 0 && i < 16) buf[i] = v; }\n"
    new = "int buf[16];\nvoid put(int i, int v) { if (i >= 0 && i < 16) buf[i == 12 ? 13 : i] = v; }\n"
    same = "int buf[16];\nvoid put(int i, int v) { if (i < 16 && i >= 0) buf[i] = v; }\n"
    r = _pair(old, new, "put")
    assert r.verdict == "different" and "globals" in r.note
    assert _pair(old, same, "put").verdict == "proven"


def test_pointer_valued_global_is_not_compared_bytewise():
    # Each version's pointer global points into its own copy of the program: bytewise comparison always differed,
    # and the native replay "confirmed" it.
    old = "static const char *names[2] = {\"a\", \"b\"};\nint first(int i) { return names[i & 1][0]; }\n"
    new = "static const char *names[2] = {\"a\", \"b\"};\nint first(int i) { return *names[i & 1]; }\n"
    r = _pair(old, new, "first")
    assert r.verdict == "proven", r
    mod = "static const char *names[2] = {\"a\", \"b\"};\nint first(int i) { names[0] = names[1]; return names[i & 1][0]; }\n"
    assert _pair(old, mod, "first").verdict != "proven"


def test_vacuous_bounded_is_retried_then_reported():
    # A 16-element pointer input modelled as 4 elements: every input was excluded (invalid access in the original),
    # so `bounded` held vacuously. Now the larger model is tried, and here it finds the real difference.
    old = "void rot(unsigned char *s) { unsigned char t = s[0]; for (int i = 0; i < 15; i++) s[i] = s[i + 1]; s[15] = t; }\n"
    new = "void rot(unsigned char *s) { unsigned char t = s[0]; for (int i = 0; i < 15; i++) s[i] = s[i + 1]; s[14] = t; }\n"
    r = _pair(old, new, "rot", timeout=120)
    assert r.verdict == "different", r


def test_partially_excluded_bounded_is_retried_with_larger_buffers():
    # frac-calc misto: every branch of the original writes a[6..9], so with 4-element buffers all those inputs were
    # excluded as invalid accesses and only the do-nothing path was compared: `bounded` for a clearly different
    # rewrite (not vacuous, so it was not retried). A bounded verdict with pointer buffers is now retried larger.
    old = "void m(int k, int *a) { if (k == 1) { a[9] = a[0]; a[8] = a[1]; } }\n"
    new = "void m(int k, int *a) { if (k == 1) { a[9] = a[1]; a[8] = a[0]; } }\n"
    r = _pair(old, new, "m", timeout=120)
    assert r.verdict == "different" and "pointer outputs" in r.note, r
    assert _pair(old, old, "m", timeout=120).verdict == "bounded"


def test_static_rewrite_is_reachable_from_the_harness():
    # A rewrite that made the function `static` was invisible to the harness (other unit): "calls functions without
    # a body".
    r = _pair("int sq(int x) { return x * x; }\n", "static int sq(int x) { return x * x; }\nint use(void) { return sq(2); }\n",
              "sq")
    assert r.verdict == "proven", r


def test_typedefs_do_not_leak_between_checks():
    # Typedef names were collected into one module-level dict for the life of the process: a typedef `word` of one
    # program turned `struct word *` of the next into `struct unsigned char *` (-> "parameter type not modelled").
    cbmc_equiv._typedefs()["word"] = "unsigned char"  # left over from an earlier check
    src = "struct word { int a, b; };\nint f(struct word *p) { return p ? p->a : 0; }\n"
    r = _pair(src, src, "f")
    assert r.verdict == "bounded", r


def test_multidimensional_global_compares_equal():
    # array_equal through a `const void *` reported an untouched 2-D global as different (spurious counterexample,
    # "not reproduced natively" -> inconclusive). Also: bounded only because of the unwind bound -> retried deeper.
    src = "int tri[30][30];\nint nd(int n) { int d = 1; while ((n = n / 10) != 0) d++; return d; }\n"
    new = "int tri[30][30];\nint nd(int n) { int d = 1; while (n /= 10) d++; return d; }\n"
    r = _pair(src, new, "nd", timeout=120)
    assert r.verdict == "proven", r


def test_main_and_qualifiers():
    # func == "main": the harness called itself (its own main) -> CBMC front-end error. Top-level `const` on a
    # parameter made the signatures "differ".
    old = "int main(void) { return 3; }\nint m(const int a) { return a + 1; }\n"
    new = "int main(void) { return 2 + 1; }\nint m(int a) { return 1 + a; }\n"
    assert _pair(old, new, "main").verdict in ("proven", "bounded")
    assert _pair(old, new, "m").verdict == "proven"


def test_timeout_kills_the_whole_process_group():
    # cbmc's z3 child survived cbmc's timeout and kept running (CPU + memory) for the rest of the benchmark.
    import subprocess
    import time
    tag = f"pl_orphan_probe_{os.getpid()}"
    with pytest.raises(subprocess.TimeoutExpired):
        cbmc_equiv.run_group(["bash", "-c", f"bash -c 'exec -a {tag} sleep 60' & wait"], 1)
    time.sleep(0.5)
    left = subprocess.run(["pgrep", "-f", tag], capture_output=True, text=True).stdout.strip()
    assert left == ""


def test_random_compare_finds_divergence_and_accepts_equal():
    with tempfile.TemporaryDirectory() as td:
        o, n, m = (os.path.join(td, x) for x in ("o.c", "n.c", "m.c"))
        open(o, "w").write("int h(int a) { return a / 2; }\n")
        open(n, "w").write("int h(int a) { return a >> 1; }\n")
        open(m, "w").write("int h(int a) { return a / 2 + 0; }\n")
        bad = random_compare(o, n, "h", n=500)
        good = random_compare(o, m, "h", n=500)
    assert bad["error"] is None and bad["diff"] > 0 and bad["first"]
    assert good["error"] is None and good["diff"] == 0 and good["ok"] == 500
