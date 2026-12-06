"""Verification gate. Invariant under test: every MC/DC gap reported by the
independent oracle (clang/llvm-cov) is an objective our solver proved
non-unique-cause-coverable. Zero unexplained gaps, on curated and random code."""
import os
import random
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from mcdc.cli import analyze  # noqa: E402

HERE = os.path.dirname(__file__)


def _run(src: str, **kw):
    with tempfile.NamedTemporaryFile("w", suffix=".c", delete=False) as f:
        f.write(src)
    try:
        return analyze(f.name, **kw)
    finally:
        os.unlink(f.name)


def test_flight_logic_reconciles():
    rep = analyze(os.path.join(HERE, "..", "examples", "flight_logic.c"), baseline=200)
    assert rep["oracle"]["gaps_unexplained"] == []
    st = {(o["decision"], o["condition"]): o["status"] for f in rep["functions"] for o in f["objectives"]}
    assert st[("overspeed:D1", "ias_kt > 300")] == "invariant"
    assert st[("triplex_select:D6", "b <= a")] == "covered-masking"
    assert rep["oracle"]["mcdc_pct"] > rep["random_baseline"]["mcdc_pct"]
    assert not rep["unsupported"]


def test_unsigned_and_narrow_types():
    rep = _run("""
    #include <stdint.h>
    int f(uint8_t a, unsigned b, int16_t c) {
        if ((a > 200 && b < 5u) || c == -32768) return 1;
        return 0;
    }""")
    assert rep["oracle"]["gaps_unexplained"] == []
    assert all(o["status"] == "covered" for o in rep["functions"][0]["objectives"])
    for t in rep["functions"][0]["tests"]:
        assert 0 <= t["a"] <= 255 and -32768 <= t["c"] <= 32767


def test_dead_branch_is_reported_unreachable():
    rep = _run("int f(int x){ if (x > 10) { if (x < 5 && x != 0) return 2; return 1; } return 0; }")
    st = {o["condition"]: o["status"] for o in rep["functions"][0]["objectives"]}
    assert st == {"x > 10": "covered", "x < 5": "invariant", "x != 0": "unreachable"}
    assert rep["oracle"]["gaps_unexplained"] == []


def _rand_expr(rnd, params, depth):
    if depth == 0 or rnd.random() < 0.35:
        p = rnd.choice(params)
        op = rnd.choice(["<", ">", "<=", ">=", "==", "!="])
        return f"({p} {op} {rnd.randint(-50, 50)})"
    if rnd.random() < 0.15:
        return f"!{_rand_expr(rnd, params, depth - 1)}"
    return f"({_rand_expr(rnd, params, depth - 1)} {rnd.choice(['&&', '||'])} {_rand_expr(rnd, params, depth - 1)})"


def test_random_differential_against_clang():
    """Differential test: random nested decisions; oracle gaps must all be explained."""
    rnd = random.Random(int(os.environ.get("MCDC_SEED", "7")))
    params = ["a", "b", "c", "d"]
    funcs = []
    for i in range(12):
        body = []
        for _ in range(rnd.randint(1, 3)):
            body.append(f"  if ({_rand_expr(rnd, params, 3)}) r += {rnd.randint(1, 9)};")
        funcs.append(f"int g{i}(int a, int b, int c, int d) {{\n  int r = 0;\n" + "\n".join(body) + "\n  return r;\n}")
    rep = _run("\n".join(funcs))
    assert not rep["unsupported"]
    assert rep["oracle"]["gaps_unexplained"] == [], rep["oracle"]["gaps_unexplained"]
