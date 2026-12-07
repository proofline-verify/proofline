"""H5: controllable stubs for calls to external functions. The k-th call to g returns a solver-chosen value; the oracle
harness links stubs with the same semantics, so clang's MC/DC must reconcile with 0 unexplained gaps."""
import os
import sys
import tempfile

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from mcdc.cli import analyze  # noqa: E402
from mcdc.symexec import CTypes, FuncModel, Unsupported, collect_typedefs, parse_c_types  # noqa: E402

SRC = r"""
typedef int int32;
int32 sensor_read(int channel);
void log_event(int code, ...);
unsigned short crc16(const unsigned char *buf, unsigned int len);
typedef struct { int id; } rec_t;
int lookup(int id, rec_t *out);

/* status of an external call drives the logic; the same callee is called twice with different results */
int32 sample(int ch, int strict)
{
    int32 a = sensor_read(ch);
    int32 b = sensor_read(ch + 1);
    if (__builtin_expect(a < 0 || b < 0, 0)) { log_event(1, a, b); return -1; }
    if (strict && (a - b > 5 || b - a > 5)) { log_event(2); return -2; }
    return (a + b) / 2;
}

/* nested call in an argument, external call result compared directly, pointer param untouched by the stub */
int check(rec_t *r, int id)
{
    if (r == ((void *)0)) { return -1; }
    if (lookup(sensor_read(id), r) != 0 && r->id != id) { return 1; }
    return 0;
}

static int helper(int x) { return x + 1; }
int uses_helper(int x) { return helper(x) > 3; }
"""


@pytest.fixture(scope="module")
def report():
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "stubs.c")
        open(p, "w").write(SRC)
        yield analyze(p)


def test_stubbed_functions_reconcile_with_oracle(report):
    fn = {f["name"]: f for f in report["functions"]}
    assert set(fn) == {"sample", "check", "helper"}
    assert fn["sample"]["stubbed_callees"] == ["log_event", "sensor_read"]
    assert fn["check"]["stubbed_callees"] == ["lookup", "sensor_read"]
    assert report["oracle"]["gaps_unexplained"] == []
    assert report["oracle"]["model_mismatches"] == []
    assert report["oracle"]["mcdc_pct"] == 100.0
    assert all(o["status"] == "covered" for f in fn.values() for o in f["objectives"])


def test_call_order_drives_values(report):
    # each sample() vector sets two sensor_read results; observed returns must follow the model
    f = next(f for f in report["functions"] if f["name"] == "sample")
    for t, obs in zip(f["tests"], f["observed"]):
        a, b = t.get("stub_sensor_read__0", 0), t.get("stub_sensor_read__1", 0)
        exp = -1 if a < 0 or b < 0 else (-2 if t["strict"] and abs(a - b) > 5 else int((a + b) / 2))
        assert int(obs) == exp, (t, obs)


def test_same_file_callee_is_refused(report):
    assert any(u["function"] == "uses_helper" and "same file" in u["reason"] for u in report["unsupported"])


def test_call_in_short_circuited_operand_refused():
    src = "int g(int); int f(int x){ if (x > 0 && g(x) > 2) return 1; return g(0); }"
    funcs, lines, ast = parse_c_types(src)
    with pytest.raises(Unsupported, match="short-circuited"):
        FuncModel(funcs[0], lines, typedefs=collect_typedefs(ast), types=CTypes(ast)).run()


def test_side_effects_in_two_arguments_refused():
    src = "int g(int); int h(int, int); int f(int x){ return h(g(x), g(x+1)) > 0; }"
    funcs, lines, ast = parse_c_types(src)
    with pytest.raises(Unsupported, match="unspecified order"):
        FuncModel(funcs[0], lines, typedefs=collect_typedefs(ast), types=CTypes(ast)).run()
