"""Equivalence benchmark: solver verdicts vs. random differential testing on the same pairs.

usage: python -m mcdc.equiv_bench ORIG.c VARIANTS.c [--random N] [--md OUT.md]
Variants are named <orig>__ok_* (expected equivalent) or <orig>__bug_* (expected different).
"""
from __future__ import annotations

import argparse
import os
import random
import subprocess
import tempfile
import time

from . import sandbox
from .equiv import check
from .harness import random_vectors
from .symexec import parse_c, FuncModel


def _random_detects(orig, oname, var, vname, params, ret_type, n, seed=1):
    """Random differential testing with n vectors (same input mixture as the MC/DC baseline)."""
    rows = random_vectors(params, n, seed)
    proto = ", ".join(t for _, t in params)
    with tempfile.TemporaryDirectory() as td:
        objs = []
        for tag, path, name in (("a", orig, oname), ("b", var, vname)):
            o = os.path.join(td, tag + ".o")
            subprocess.run(["clang", "-O0", "-w", "-c", "-include", "stdint.h", f"-D{name}=pl_fn_{tag}", os.path.abspath(path), "-o", o],
                           check=True, capture_output=True)
            objs.append(o)
        body = "\n".join(f"  if ((long long)pl_fn_a({', '.join(f'({v})' for v in r)}) != (long long)pl_fn_b({', '.join(f'({v})' for v in r)})) {{ printf(\"1\\n\"); return 0; }}" for r in rows)
        mc = os.path.join(td, "m.c")
        open(mc, "w").write(f"#include <stdint.h>\n#include <stdio.h>\ntypedef int bool;\n{ret_type} pl_fn_a({proto});\n{ret_type} pl_fn_b({proto});\nint main(void){{\n{body}\n  printf(\"0\\n\"); return 0;\n}}\n")
        exe = os.path.join(td, "x")
        subprocess.run(["clang", "-O0", "-w", mc, *objs, "-o", exe], check=True, capture_output=True)
        return sandbox.run([exe], capture_output=True, text=True, check=True, timeout=30).stdout.strip() == "1"


def run(orig: str, variants: str, n_random: int = 10000):
    vfuncs, _ = parse_c(open(variants).read())
    ofuncs, olines = parse_c(open(orig).read())
    omodels = {f.decl.name: FuncModel(f, olines) for f in ofuncs}
    rows = []
    for f in vfuncs:
        vname = f.decl.name
        oname, _, kind = vname.partition("__")
        expected = "equivalent" if kind.startswith("ok") else "different"
        t0 = time.time()
        r = check(orig, oname, variants, vname)
        dt = time.time() - t0
        om = omodels[oname]
        params = [(p.name, p.ctype) for p in om.params]
        rnd = _random_detects(orig, oname, variants, vname, params, om.ret_type, n_random)
        got = "equivalent" if r.verdict.startswith("equivalent") else r.verdict
        rows.append({"pair": f"{oname} vs {vname}", "expected": expected, "verdict": r.verdict, "correct": got == expected,
                     "cex": r.counterexample, "values": (r.old_value, r.new_value), "native_confirmed": r.native_confirmed,
                     "random_found_diff": rnd, "seconds": round(dt, 2), "note": r.note})
    return rows


def to_md(rows, n_random):
    bugs = [r for r in rows if r["expected"] == "different"]
    oks = [r for r in rows if r["expected"] == "equivalent"]
    out = ["# Equivalence benchmark (synthetic AI-style rewrites of examples/flight_logic.c)", "",
           f"- Solver verdicts correct: **{sum(r['correct'] for r in rows)}/{len(rows)}**",
           f"- Seeded regressions caught by solver (natively confirmed): **{sum(r['verdict'] == 'different' and r['native_confirmed'] for r in bugs)}/{len(bugs)}**",
           f"- Seeded regressions caught by {n_random:,} random differential tests: **{sum(r['random_found_diff'] for r in bugs)}/{len(bugs)}**",
           f"- Correct refactors proved equivalent: **{sum(r['verdict'].startswith('equivalent') for r in oks)}/{len(oks)}** (random testing cannot prove equivalence)",
           "", "> Synthetic benchmark written in-house; external benchmark on public LLM translations is the next step (H8).", "",
           "| Pair | Expected | Verdict | Counterexample (old -> new) | Random found it | s |", "|---|---|---|---|---|---|"]
    for r in rows:
        cex = f"{r['cex']} ({r['values'][0]} -> {r['values'][1]})" if r["cex"] else (r["note"] or "")
        out.append(f"| `{r['pair']}` | {r['expected']} | {r['verdict']} | {cex} | {'yes' if r['random_found_diff'] else 'no'} | {r['seconds']} |")
    return "\n".join(out) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("orig")
    ap.add_argument("variants")
    ap.add_argument("--random", type=int, default=10000)
    ap.add_argument("--md")
    a = ap.parse_args(argv)
    rows = run(a.orig, a.variants, a.random)
    md = to_md(rows, a.random)
    if a.md:
        open(a.md, "w").write(md)
    print(md)


if __name__ == "__main__":
    main()
