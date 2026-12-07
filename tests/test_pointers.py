"""H5: pointer-to-struct / pointer-to-scalar params, enums, struct members. Every generated vector is executed under
clang's MC/DC instrumentation and every oracle gap must be explained by a proof (same gate as scalar code)."""
import os
import sys
import tempfile

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from mcdc.cli import analyze  # noqa: E402
from mcdc.symexec import CTypes, FuncModel, Unsupported, collect_typedefs, parse_c_types  # noqa: E402

SRC = r"""
typedef unsigned short uint16_t;
typedef enum { ST_IDLE, ST_RUN = 4, ST_FAULT } state_t;
typedef struct { int temp; uint16_t limit; } sensor_t;
struct axis { int pos; sensor_t s; state_t st; };

/* short-circuit NULL guard: vectors with p == NULL must not dereference p */
int guarded(const sensor_t *p, int en)
{
    if (p != NULL && en && p->temp > (int)p->limit) { return 1; }
    return 0;
}

/* unguarded dereference: NULL executions are undefined, so they are excluded */
int unguarded(struct axis *a)
{
    if (a->st == ST_FAULT || (a->pos > 100 && a->s.temp < -40)) { return 2; }
    return 0;
}

/* writes through pointers, aliasing local pointer, (*p).f syntax, enum constants */
int update(struct axis *a, unsigned int *count)
{
    struct axis *q = a;
    if (a == NULL || count == NULL) { return -1; }
    if ((*q).st == ST_RUN && q->pos >= 0) { q->pos = q->pos + 1; *count = *count + 1u; }
    if (a->pos > 10 && *count > 3u) { a->st = ST_FAULT; }
    return a->st == ST_FAULT;
}
"""


@pytest.fixture(scope="module")
def report():
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "ptr.c")
        open(p, "w").write(SRC.replace("NULL", "((void *)0)"))  # cli path has no preprocessor
        yield analyze(p)


def test_all_supported_and_oracle_reconciled(report):
    assert report["unsupported"] == []
    assert {f["name"] for f in report["functions"]} == {"guarded", "unguarded", "update"}
    assert report["oracle"]["gaps_unexplained"] == []
    assert report["oracle"]["model_mismatches"] == []
    assert report["oracle"]["mcdc_pct"] is not None


def test_null_vectors_generated_only_where_safe(report):
    fn = {f["name"]: f for f in report["functions"]}
    assert any(a[0]["expr"] == "0" for a in fn["guarded"]["call_args"])       # guard exercised with NULL
    assert all(a[0]["expr"] != "0" for a in fn["unguarded"]["call_args"])     # never NULL into a dereference
    assert all(o["status"].startswith("covered") for o in fn["guarded"]["objectives"])


def _fm(src, name):
    funcs, lines, ast = parse_c_types(src)
    f = next(f for f in funcs if f.decl.name == name)
    return FuncModel(f, lines, typedefs=collect_typedefs(ast), types=CTypes(ast))


def test_enum_underlying_type_matches_clang():
    t = CTypes(parse_c_types("typedef enum {A, B=-1} se; typedef enum {C, D} ue; int f(se a, ue b){return a < 0 || b > 0;}")[2])
    assert t.enum_typedefs == {"se": "int", "ue": "unsigned int"}
    assert t.enum_consts["B"] == -1 and t.enum_consts["D"] == 1


@pytest.mark.parametrize("src,name,msg", [
    ("int f(const char *s){ return s != 0; }", "f", "char"),
    ("int f(void *p){ return p != 0; }", "f", "void"),
    ("typedef union { int a; } u_t; int f(u_t *u){ return u->a; }", "f", "union"),
    ("typedef struct { int a; } s_t; int f(s_t *p){ return p + 1 != 0; }", "f", "pointer arithmetic"),
])
def test_out_of_scope_constructs_are_refused(src, name, msg):
    with pytest.raises(Unsupported, match=msg):
        _fm(src, name).run()
