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

from .symexec import FuncModel, Unsupported, parse_c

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


def _load(path: str, name: str, unroll: int):
    src = open(path).read()
    funcs, lines = parse_c(src)
    for f in funcs:
        if f.decl.name == name:
            return FuncModel(f, lines, unroll=unroll).run()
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
    """Compile both functions in separate translation units and run them on the counterexample."""
    args = ", ".join(f"({cex[p.name]})" for p in fa.params)
    proto = ", ".join(p.ctype for p in fa.params)
    ret = "long long"
    with tempfile.TemporaryDirectory() as td:
        objs = []
        for tag, path, name in (("a", old_path, old_name), ("b", new_path, new_name)):
            o = os.path.join(td, tag + ".o")
            subprocess.run([CLANG, "-O0", "-w", "-c", "-include", "stdint.h", f"-D{name}=pl_fn_{tag}", "-Dmain=pl_unused_main_" + tag,
                            os.path.abspath(path), "-o", o], check=True, capture_output=True)
            objs.append(o)
        hdr = "#include <stdint.h>\n#include <stdio.h>\ntypedef int bool;\n"
        main = (hdr + f"{fa.ret_type} pl_fn_a({proto});\n{fa.ret_type} pl_fn_b({proto});\n"
                f"int main(void){{printf(\"%lld %lld\\n\", ({ret})pl_fn_a({args}), ({ret})pl_fn_b({args}));return 0;}}\n")
        mc = os.path.join(td, "m.c")
        open(mc, "w").write(main)
        exe = os.path.join(td, "x")
        try:
            subprocess.run([CLANG, "-O0", "-w", mc, *objs, "-o", exe], check=True, capture_output=True)
            out = subprocess.run([exe], capture_output=True, text=True, timeout=10, check=True).stdout.split()
            return True, int(out[0]), int(out[1])
        except Exception:
            return False, None, None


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
