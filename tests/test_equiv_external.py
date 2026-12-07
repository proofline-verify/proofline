"""H8 external-benchmark harness: on a synthetic Bringup-Bench-shaped tree (no network), a divergent rewrite must be
found and natively confirmed while the provided test still passes; a correct rewrite must be proved equivalent;
an out-of-subset rewrite must be reported unsupported with a reason."""
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from mcdc import equiv_external  # noqa: E402

ORIG = "int clampv(int x)\n{\n  if (x > 100)\n    return 100;\n  return x;\n}\n"
LEN = "int slen(char *s)\n{\n  int n = 0;\n  while (s[n]) n++;\n  return n;\n}\n"
TOY = ('#include "libmin.h"\n\n' + ORIG + "\n" + LEN +
       '\nint main(void)\n{\n  libmin_printf("%d %d\\n", clampv(5), slen("ab"));\n  return 0;\n}\n')


def _w(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as fh:
        fh.write(text)


def _tree(root):
    b = os.path.join(root, "bench")
    _w(os.path.join(b, "common", "libmin.h"), '#include "libtarg.h"\nint libmin_printf(const char *fmt, ...);\n')
    _w(os.path.join(b, "common", "libmin_printf.c"),
       '#include <stdio.h>\n#include <stdarg.h>\nint libmin_printf(const char *f, ...)'
       '{ va_list a; va_start(a, f); int r = vprintf(f, a); va_end(a); return r; }\n')
    _w(os.path.join(b, "target", "libtarg.h"), "#include <stdint.h>\n")
    _w(os.path.join(b, "target", "libtarg.c"), "int libtarg_dummy;\n")
    _w(os.path.join(b, "toy", "Makefile"), "LOCAL_CFLAGS=\nLOCAL_OBJS=toy.o\n\nPROG=toy\n")
    _w(os.path.join(b, "toy", "toy.c"), TOY)
    _w(os.path.join(b, "toy", "toy.out"), "5 2\n")
    rows = [
        # divergent for 101..1000; the provided test only exercises clampv(5)
        ("clampv", ORIG, "int clampv(unsigned int v) {\n  return (int)v > 1000 ? 100 : (int)v;\n}"),
        # same behaviour, different shape and type spelling of the parameter
        ("clampv", ORIG, "int clampv(signed int v) { return v > 100 ? 100 : v; }"),
        ("slen", LEN, "int slen(char *p) { int i; for (i = 0; p[i]; i++); return i; }"),
    ]
    inf = os.path.join(root, "infer")
    _w(os.path.join(inf, "merged.O0.func_map.infer.jsonl"), "".join(
        json.dumps({"source": {"path": "toy/toy.c", "function_name": f, "content": c}, "infer-out-model2": n}) + "\n"
        for f, c, n in rows))
    return b, inf


def test_external_harness_on_synthetic_pairs():
    with tempfile.TemporaryDirectory() as td:
        bench, inf = _tree(td)
        js = os.path.join(td, "r.json")
        equiv_external.main(["--infer-dir", inf, "--bench-root", bench, "--levels", "O0", "--jobs", "2",
                             "--work", os.path.join(td, "w"), "--json", js, "--md", os.path.join(td, "r.md")])
        d = json.load(open(js))
        rows, s = d["rows"], d["summary"]
        assert d["baseline"] == {"toy/toy.c": "pass"}
        # unsigned vs int parameter: different width/signedness spelling is NOT normalised -> refused, not guessed
        assert rows[0]["verdict"] == "unsupported" and "parameter lists differ" in rows[0]["reason"], rows[0]
        assert rows[0]["tests"] == "pass"
        assert rows[1]["verdict"] == "equivalent" and rows[1]["tests"] == "pass", rows[1]
        assert "normalised" in rows[1]["note"]
        assert rows[2]["verdict"] == "unsupported" and "char" in rows[2]["reason"]
        assert s["pairs"] == 3 and s["equivalent"] == 1


def test_divergence_missed_by_tests_is_counted():
    with tempfile.TemporaryDirectory() as td:
        bench, inf = _tree(td)
        p = os.path.join(inf, "merged.O0.func_map.infer.jsonl")
        _w(p, json.dumps({"source": {"path": "toy/toy.c", "function_name": "clampv", "content": ORIG},
                          "infer-out-model2": "int clampv(int v) {\n  return v > 1000 ? 100 : v;\n}"}) + "\n")
        js = os.path.join(td, "r.json")
        equiv_external.main(["--infer-dir", inf, "--bench-root", bench, "--levels", "O0", "--jobs", "1",
                             "--work", os.path.join(td, "w"), "--json", js])
        d = json.load(open(js))
        r = d["rows"][0]
        assert r["verdict"] == "different" and r["native_confirmed"], r
        assert 100 < r["counterexample"]["x"] <= 1000
        assert r["tests"] == "pass"
        assert d["summary"]["different_confirmed"] == 1 and d["summary"]["different_tests_pass"] == 1
