"""Behavioural-equivalence checker (H8): prove or refute that two C functions return the
same value for every input, on the same symbolic core as the MC/DC engine.

Verdicts:
  equivalent          — proved for all inputs (no loop bound reached in either function)
  equivalent-bounded  — proved for all inputs whose executions stay within the loop unroll bound
  different           — counterexample found AND confirmed by compiling and running both functions natively
  unknown             — solver timeout, or counterexample not confirmed natively (reported, never hidden)
  unsupported         — construct outside the engine's subset (reason given)

Every 'different' verdict is checked by an independent oracle (clang-compiled execution); the solver is
never the only evidence for a claimed divergence.
"""
from __future__ import annotations

import os
import subprocess
import tempfile
from dataclasses import asdict, dataclass

import z3

from . import sandbox
from .symexec import CTypes, FuncModel, Unsupported, collect_typedefs, parse_c_types

CLANG = os.environ.get("CLANG", "clang")


@dataclass
class EquivResult:
    old: str
    new: str
    verdict: str
    counterexample: dict | None = None
    old_value: int | None = None
    new_value: int | None = None
    native_confirmed: bool | None = None
    note: str = ""


def _parse(path: str):
    """Parse a C file (plain, or a preprocessed translation unit with GNU extensions)."""
    src = open(path).read()
    try:
        funcs, lines, ast = parse_c_types(src)
        return funcs, lines, ast
    except Exception:  # noqa: BLE001 - fall back to the tolerant corpus parser
        from pycparser import c_ast
        from .corpus import parse_tolerant, sanitize
        ast, _ = parse_tolerant(sanitize(src))
        return [e for e in ast.ext if isinstance(e, c_ast.FuncDef)], src.split("\n"), ast


def _load(path: str, name: str, unroll: int):
    funcs, lines, ast = _parse(path)
    for f in funcs:
        if f.decl.name == name:
            return FuncModel(f, lines, unroll=unroll, typedefs=collect_typedefs(ast), types=CTypes(ast)).run()
    raise KeyError(f"function {name} not found in {path}")


def _ret_term(fm: FuncModel):
    """Single Z3 term for the return value: path-guarded ite over final states. None if void/fall-off."""
    finals = [s for s in fm.finals if s.ret is not None]
    if not finals:
        return None, False
    fell_off = len(finals) != len(fm.finals)
    term = finals[-1].ret.e
    for s in reversed(finals[:-1]):
        term = z3.If(s.pc, s.ret.e, term)
    return term, fell_off


def _signed(v):
    return v - (1 << 32) if v >= (1 << 31) else v


def check(old_path: str, old_name: str, new_path: str, new_name: str, unroll: int = 8, timeout_ms: int = 30000) -> EquivResult:
    try:
        fa, fb = _load(old_path, old_name, unroll), _load(new_path, new_name, unroll)
    except Unsupported as e:
        return EquivResult(old_name, new_name, "unsupported", note=str(e))
    if fa.calls or fb.calls:
        return EquivResult(old_name, new_name, "unsupported", note="calls not yet supported for equivalence (v0)")
    if fa.objs or fb.objs:
        return EquivResult(old_name, new_name, "unsupported", note="pointer parameters not yet supported for equivalence (v0)")
    if [(p.ctype) for p in fa.params] != [(p.ctype) for p in fb.params]:
        return EquivResult(old_name, new_name, "unsupported", note="parameter lists differ")
    if fa.stubs or fb.stubs:
        return EquivResult(old_name, new_name, "unsupported", note="calls/uninitialised reads (stubs) not yet modelled for equivalence")
    ta, offa = _ret_term(fa)
    tb, offb = _ret_term(fb)
    if ta is None or tb is None:
        return EquivResult(old_name, new_name, "unsupported", note="void function or no return value (v0 compares return values only)")
    # rename new function's inputs onto old function's inputs, positionally
    tb = z3.substitute(tb, *[(pb.sym, pa.sym) for pa, pb in zip(fa.params, fb.params)])
    reach_a = z3.Or(*[s.pc for s in fa.finals if s.ret is not None])
    reach_b = z3.substitute(z3.Or(*[s.pc for s in fb.finals if s.ret is not None]), *[(pb.sym, pa.sym) for pa, pb in zip(fa.params, fb.params)])
    s = z3.Solver()
    s.set("timeout", timeout_ms)
    s.add(*fa.assumptions)
    # compare where both functions return within bounds (paths beyond the unroll bound are not modelled)
    s.add(reach_a, reach_b, ta != tb)
    r = s.check()
    bounded = fa.truncated or fb.truncated
    if r == z3.unsat:
        note = "loop bound reached: proof covers executions within the unroll bound only" if bounded else ""
        if offa or offb:
            note += ("; " if note else "") + "some paths fall off the end without return (undefined in C) and were excluded"
        return EquivResult(old_name, new_name, "equivalent-bounded" if bounded else "equivalent", note=note)
    if r == z3.unknown:
        return EquivResult(old_name, new_name, "unknown", note="solver timeout")
    m = s.model()
    cex = {p.name: _signed(m.eval(p.sym, model_completion=True).as_long()) for p in fa.params}
    va, vb = _signed(m.eval(ta, model_completion=True).as_long()), _signed(m.eval(tb, model_completion=True).as_long())
    ok, na, nb = _native(old_path, old_name, new_path, new_name, fa, cex)
    if ok and na != nb:
        return EquivResult(old_name, new_name, "different", cex, na, nb, True)
    return EquivResult(old_name, new_name, "unknown", cex, va, vb, False,
                       note=f"solver counterexample not confirmed natively (native old={na}, new={nb})")


def _native(old_path, old_name, new_path, new_name, fa, cex):
    """Run both functions on the counterexample, natively. Each side is its own translation unit with a wrapper
    pl_call_<tag>; every other global symbol is localised (objcopy -G), so two versions of the same file (with the
    same function names, statics included) link side by side."""
    args = ", ".join(f"({cex[p.name]})" for p in fa.params)
    pargs = ", ".join(f"pl_p{i}" for i in range(len(fa.params)))
    try:
        proto = ", ".join(f"{_ctype_text(p)} pl_p{i}" for i, p in enumerate(fa.params)) or "void"
    except Unsupported:
        return False, None, None
    with tempfile.TemporaryDirectory() as td:
        objs = []
        for tag, path, name in (("a", old_path, old_name), ("b", new_path, new_name)):
            w = os.path.join(td, tag + ".c")
            open(w, "w").write(f'#include "{os.path.abspath(path)}"\n'
                               f"long long pl_call_{tag}({proto}) {{ return (long long){name}({pargs}); }}\n")
            o = os.path.join(td, tag + ".o")
            try:
                subprocess.run([CLANG, "-O0", "-w", "-c", "-Dmain=pl_unused_main_" + tag, w, "-o", o], check=True, capture_output=True)
                subprocess.run(["objcopy", "-G", f"pl_call_{tag}", o], check=True, capture_output=True)
            except subprocess.CalledProcessError:
                return False, None, None
            objs.append(o)
        main = (f"#include <stdio.h>\nlong long pl_call_a({proto});\nlong long pl_call_b({proto});\n"
                f"int main(void){{printf(\"%lld %lld\\n\", pl_call_a({args}), pl_call_b({args}));return 0;}}\n")
        mc = os.path.join(td, "m.c")
        open(mc, "w").write(main)
        exe = os.path.join(td, "x")
        try:
            subprocess.run([CLANG, "-O0", "-w", "-no-pie", mc, *objs, "-Wl,--unresolved-symbols=ignore-all", "-o", exe],
                           check=True, capture_output=True)
            out = sandbox.run([exe], capture_output=True, text=True, timeout=10, check=True).stdout.split()
            return True, int(out[0]), int(out[1])
        except Exception:
            return False, None, None


def _ctype_text(p):
    if p.ctype == "ptr":
        raise Unsupported("pointer parameter")
    return _scalar_text(p)


def _scalar_text(p):
    # declare by width/signedness so typedef names from the analysed file are not needed in the driver
    base = {8: "char", 16: "short", 32: "int", 1: "int"}[p.bits]
    return ("signed " if p.signed else "unsigned ") + base if p.bits != 1 else "int"


def main(argv=None):
    import argparse
    import json
    ap = argparse.ArgumentParser(description="Prove or refute equivalence of two C functions")
    ap.add_argument("old", help="FILE.c:function")
    ap.add_argument("new", help="FILE.c:function")
    ap.add_argument("--unroll", type=int, default=8)
    a = ap.parse_args(argv)
    (op, on), (np_, nn) = a.old.rsplit(":", 1), a.new.rsplit(":", 1)
    print(json.dumps(asdict(check(op, on, np_, nn, a.unroll)), indent=1))


if __name__ == "__main__":
    main()
