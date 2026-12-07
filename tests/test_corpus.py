"""Corpus harness (H5): preprocessing, tolerant parsing, typedef resolution, funnel buckets,
and the oracle path on a flattened translation unit that includes real system headers."""
import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from mcdc import corpus  # noqa: E402
from mcdc.symexec import FuncModel, Unsupported, collect_typedefs, parse_c  # noqa: E402

import pytest  # noqa: E402

HDR = """
#ifndef T_H
#define T_H
#include <stdint.h>
#include <stdio.h>
typedef int32_t int32;
typedef int32 status_t;
typedef struct { int a; } obj_t;
#define NULL ((void *)0)
typedef enum { MODE_OFF, MODE_ARMED, MODE_ACTIVE } mode_t;
typedef struct { mode_t mode; obj_t inner; uint16_t limit; } ctl_t;
static inline int hdr_helper(int x) { return x > 1 ? x : 0; }
int ext_call(int);
#endif
"""

SRC = """
#include "t.h"
#define LIMIT 100
/* scalar logic through two typedef levels + a macro: must be fully verified */
status_t clamp_ok(int32 v, uint8_t en) __attribute__((unused));
status_t clamp_ok(int32 v, uint8_t en)
{
    if (en && (v > LIMIT || v < -LIMIT)) { return 1; }
    return 0;
}
int uses_ptr(obj_t *o) { return o->a; }
/* pointer params: NULL guard, nested member, enum member, write through pointer */
int ptr_logic(const ctl_t *c, unsigned int *out)
{
    if (c == NULL || out == NULL) { return -1; }
    if (c->mode == MODE_ACTIVE && (c->inner.a > (int)c->limit || c->inner.a < 0)) { *out = 1u; return 1; }
    *out = 0u;
    return 0;
}
int calls_ext(int x) { if (x > 2) return ext_call(x); return 0; }
long wide(long x) { return x > 0; }
void nothing(void) { }
"""


def test_sanitize_preserves_layout():
    s = 'int f(int) __attribute__((noreturn, x("a)b")));\n__extension__ typedef __builtin_va_list v;'
    out = corpus.sanitize(s)
    assert len(out) == len(s) and out.count("\n") == s.count("\n")
    assert "__attribute__" not in out and "__extension__" not in out
    assert "typedef int" in out


def test_chunks_split_functions_and_decls():
    cs = corpus.chunks("typedef struct { int a; } T;\nint g = 3;\nint f(int x)\n{\n  if (x) { return 1; }\n  return 0;\n}\nstruct S { int b; };\n")
    assert [c["func"] for c in cs] == [False, False, True, False]
    f = cs[2]
    assert (f["start"], f["end"]) == (3, 7) and corpus.func_name(f["text"]) == "f"


def test_typedef_resolution_and_lp64_long():
    src = "typedef int int32; typedef int32 st;\nst f(st a){ if (a > 3) return 1; return 0; }\nlong g(long a){ return a; }\n"
    from pycparser import c_parser
    ast = c_parser.CParser().parse(src)
    td = collect_typedefs(ast)
    funcs, lines = parse_c(src)
    fm = FuncModel(funcs[0], lines, typedefs=td).run()
    assert fm.params[0].bits == 32 and len(fm.order) == 1
    with pytest.raises(Unsupported):
        FuncModel(funcs[0], lines)  # without typedef info the type is unknown
    with pytest.raises(Unsupported, match="64-bit"):
        FuncModel(funcs[1], lines, typedefs=td)


def test_configure_file():
    with tempfile.TemporaryDirectory() as td:
        tpl, cm, out = (os.path.join(td, n) for n in ("c.h.in", "d.cmake", "c.h"))
        open(tpl, "w").write("#cmakedefine A_ON\n#cmakedefine B_OFF\n#define N @N_VAL@\n")
        open(cm, "w").write("set(A_ON TRUE)\nset(B_OFF FALSE)\nset(N_VAL 64\n  CACHE STRING x)\n")
        corpus.configure_file(tpl, cm, out)
        txt = open(out).read()
        assert "#define A_ON" in txt and "#define B_OFF" not in txt and "#define N 64" in txt


def test_mini_corpus_end_to_end():
    with tempfile.TemporaryDirectory() as td:
        os.makedirs(os.path.join(td, "inc"))
        open(os.path.join(td, "inc", "t.h"), "w").write(HDR)
        open(os.path.join(td, "m.c"), "w").write(SRC)
        rep = corpus.run_corpus(td, "mini", ["*.c"], ["inc"], [], jobs=1, timeout=120)
    b = {r["function"]: r for r in rep["records"]}
    assert set(b) == {"clamp_ok", "uses_ptr", "ptr_logic", "calls_ext", "wide", "nothing"}  # header inline not counted
    assert b["clamp_ok"]["bucket"] == "ok", b["clamp_ok"]
    assert b["clamp_ok"]["unexplained"] == [] and b["clamp_ok"]["decisions"] == 1
    assert b["uses_ptr"]["bucket"] == "ok_trivial"
    assert b["ptr_logic"]["bucket"] == "ok", b["ptr_logic"]
    assert b["ptr_logic"]["unexplained"] == [] and b["ptr_logic"]["decisions"] == 2
    assert b["calls_ext"]["bucket"] == "ok" and b["calls_ext"]["stubbed_callees"] == ["ext_call"]
    assert b["wide"]["bucket"] == "unsupported"
    assert b["nothing"]["bucket"] == "ok_trivial"
    s = rep["summary"]
    assert s["functions"] == 6 and s["analyzable_pct"] == 83.3 and s["analyzable_nontrivial_pct"] == 50.0
    assert "clamp_ok" in corpus.to_markdown(rep)


def test_preprocess_failure_is_reported():
    with tempfile.TemporaryDirectory() as td:
        open(os.path.join(td, "bad.c"), "w").write('#include "missing.h"\nint f(void){return 0;}\n')
        rep = corpus.run_corpus(td, "bad", ["*.c"], [], [], jobs=1)
    assert rep["summary"]["files_preprocess_failed"] == 1 and rep["summary"]["functions"] == 0
