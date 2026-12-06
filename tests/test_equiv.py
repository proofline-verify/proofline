"""H8 gate: equivalence verdicts must be correct on the benchmark, every 'different' must be confirmed
natively, and bounded proofs must be labelled as bounded."""
import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from mcdc.equiv import check  # noqa: E402
from mcdc.equiv_bench import run  # noqa: E402

EX = os.path.join(os.path.dirname(__file__), "..", "examples")


def test_benchmark_all_correct_and_confirmed():
    rows = run(os.path.join(EX, "flight_logic.c"), os.path.join(EX, "equiv", "variants.c"), n_random=500)
    assert all(r["correct"] for r in rows), [r for r in rows if not r["correct"]]
    assert all(r["native_confirmed"] for r in rows if r["verdict"] == "different")


def _pair(src):
    f = tempfile.NamedTemporaryFile("w", suffix=".c", delete=False)
    f.write(src)
    f.close()
    return f.name


def test_unbounded_loop_proof_is_marked_bounded():
    p = _pair("""
    int a(unsigned n){ unsigned s = 0; while (n > 0) { s += 2; n--; } return (int)s; }
    int b(unsigned n){ unsigned s = 0; while (n > 0) { s = s + 2; n = n - 1; } return (int)s; }
    """)
    try:
        r = check(p, "a", p, "b", unroll=3)
        assert r.verdict == "equivalent-bounded"
    finally:
        os.unlink(p)


def test_signedness_divergence_is_found():
    p = _pair("""
    int a(int x){ return x / 2; }
    int b(int x){ return x >> 1; }
    """)
    try:
        r = check(p, "a", p, "b")
        assert r.verdict == "different" and r.native_confirmed and r.counterexample["x"] < 0
    finally:
        os.unlink(p)
