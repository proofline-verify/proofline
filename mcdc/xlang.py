"""Cross-language equivalence: a C function vs its (AI-)translated Rust version (H10).

Both are compiled to LLVM IR with the same LLVM major version (clang 18; rustc pinned to a toolchain on LLVM 18),
checked with Alive2 (`alive-tv`, MIT; Rust must refine C: wherever C is defined, Rust returns the same value), and
every counterexample is replayed natively by linking the C object and the Rust static library side by side.

Verdicts: proven (Alive2 "seems to be correct" on loop-free code), bounded (code with loops: Alive2 unrolls them
`unroll` times), different (Alive2 counterexample reproduced natively), inconclusive, unsupported.
Scope v0: functions whose parameters and return are fixed-width integers, Rust side `#[no_mangle] extern "C"`.

usage: python3 -m mcdc.xlang file.c file.rs FUNC [--unroll 8] [--timeout 120]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import tempfile
from dataclasses import asdict, dataclass, field

from . import sandbox

CLANG = os.environ.get("CLANG", "clang")
ALIVE = os.environ.get("ALIVE_TV", "alive-tv")
RUST_TOOLCHAIN = os.environ.get("PL_RUST_TOOLCHAIN", "1.81.0")   # LLVM 18.1, matches clang 18 / Alive2 build


@dataclass
class XResult:
    func: str
    verdict: str
    note: str = ""
    counterexample: dict | None = None
    c_value: int | None = None
    rust_value: int | None = None
    assumptions: list = field(default_factory=list)


INT = {"i8": ("int8_t", "i8"), "i16": ("int16_t", "i16"), "i32": ("int32_t", "i32"), "i64": ("int64_t", "i64")}


def _sig(ll, fn):
    m = re.search(rf"^define [^@]*?\b(i\d+|void)\s+@{re.escape(fn)}\((.*?)\)", ll, re.M)
    if not m:
        raise LookupError(f"{fn} not found in IR")
    params = []
    for p in [x.strip() for x in m.group(2).split(",") if x.strip()]:
        t = p.split()[0]
        name = p.split()[-1].lstrip("%")
        params.append((t, "zeroext" in p, name))
    return m.group(1), params


def _run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def check(c_path, rs_path, func, unroll=8, timeout=120):
    if not shutil.which(ALIVE) and not os.path.exists(ALIVE):
        return XResult(func, "unsupported", note="alive-tv not available")
    with tempfile.TemporaryDirectory(prefix="pl_x_") as td:
        cll, rll = os.path.join(td, "c.ll"), os.path.join(td, "r.ll")
        r = _run([CLANG, "-O1", "-S", "-emit-llvm", "-fno-discard-value-names", "-w", c_path, "-o", cll])
        if r.returncode:
            return XResult(func, "unsupported", note="C does not compile: " + r.stderr.strip()[-160:])
        r = _run(["rustc", f"+{RUST_TOOLCHAIN}", "--crate-type=cdylib", "-C", "opt-level=1", "-C", "panic=abort",
                  "-C", "debug-assertions=off", "-C", "overflow-checks=off", "--emit=llvm-ir", "-o", rll, rs_path])
        if r.returncode:
            return XResult(func, "unsupported", note="Rust does not compile: " + r.stderr.strip()[-160:])
        c_ir, r_ir = open(cll).read(), open(rll).read()
        try:
            cret, cps = _sig(c_ir, func)
            rret, rps = _sig(r_ir, func)
        except LookupError as e:
            return XResult(func, "unsupported", note=str(e))
        if cret != rret or [p[0] for p in cps] != [p[0] for p in rps] or cret not in INT or any(p[0] not in INT for p in cps):
            return XResult(func, "unsupported", note="v0 needs identical fixed-width integer signatures")
        for k in ("target triple", "target datalayout"):  # same machine; rustc and clang spell the triple differently
            m = re.search(rf"^{k} = .*$", c_ir, re.M)
            r_ir = re.sub(rf"^{k} = .*$", m.group(0), r_ir, flags=re.M) if m else r_ir
        open(rll, "w").write(r_ir)
        loops = bool(re.search(r"br .*label %\w+.*\n(?s:.*?)^\w+:.*preds", c_ir, re.M)) and "llvm.loop" in (c_ir + r_ir)
        try:
            a = _run([ALIVE, cll, rll, f"--src-fn={func}", f"--tgt-fn={func}", f"--src-unroll={unroll}",
                      f"--tgt-unroll={unroll}", "--smt-to=60000"], timeout=timeout)
        except subprocess.TimeoutExpired:
            return XResult(func, "inconclusive", note="alive-tv timeout")
        full = a.stdout + a.stderr
        # alive-tv checks every function pair present in both modules; take only the block for `func`
        blocks = [b for b in re.split(r"^-{20,}$", full, flags=re.M) if re.search(rf"^define [^\n]*@{re.escape(func)}\(", b, re.M)]
        if not blocks:
            return XResult(func, "inconclusive", note="alive-tv produced no result for this function")
        out = blocks[0]
        assume = ["Rust refines C: inputs on which the C function has undefined behaviour are excluded",
                  "C compiled by clang 18 -O1, Rust by rustc 1.81 -O1, overflow checks off (wrapping, as in release builds)"]
        def body(ir):
            m = re.search(rf"^define [^\n]*@{re.escape(func)}\(.*?^}}", ir, re.M | re.S)
            return m.group(0) if m else ""
        bounded = any("!llvm.loop" in body(x) or re.search(r"\bphi\b", body(x)) and re.search(r"br i1 .*label %\w+, label %\w+", body(x))
                      and "!llvm.loop" in body(x) for x in (c_ir, r_ir))
        if bounded:
            assume.append(f"loops unrolled {unroll} times")
        if "seems to be correct" in out and "doesn't verify" not in out:
            return XResult(func, "bounded" if bounded else "proven", assumptions=assume)
        if "doesn't verify" not in out:
            last = [ln for ln in out.splitlines() if ln.strip()][-1:] or ["?"]
            return XResult(func, "inconclusive", note="alive-tv: " + last[0][:160], assumptions=assume)
        ex = out.split("Example:", 1)[1] if "Example:" in out else ""
        # the first len(params) example lines are the source function's arguments, in order
        ex_head = ex.split("Source:", 1)[0]
        nums = [int(m.group(2) if m.group(2) is not None else m.group(1))
                for m in re.finditer(r"^i\d+ [^=\n]*= #x[0-9a-f]+ \((-?\d+)(?:, (-?\d+))?\)", ex_head, re.M)]
        names = [p[2] for p in cps]
        vals = dict(zip(names, nums))
        if len(nums) < len(names):
            return XResult(func, "inconclusive", note="counterexample incomplete (" + out.split("ERROR:", 1)[-1].splitlines()[0].strip()[:80] + ")",
                           assumptions=assume)
        cex = {n: vals[n] for n in names}
        got = _native(c_path, rs_path, func, cret, cps, cex, td)
        if got is None:
            return XResult(func, "inconclusive", note="native replay failed", counterexample=cex, assumptions=assume)
        cv, rv = got
        if cv == rv:
            return XResult(func, "inconclusive", note="Alive2 counterexample not reproduced natively (" +
                           out.split("ERROR:", 1)[-1].splitlines()[0].strip()[:80] + ")", counterexample=cex, assumptions=assume)
        return XResult(func, "different", counterexample=cex, c_value=cv, rust_value=rv, assumptions=assume)


def _native(c_path, rs_path, func, ret, params, cex, td):
    lib = os.path.join(td, "libpl_rs.a")
    # every exported Rust function would clash with its C namesake at link time: prefix them all
    src = re.sub(r'(extern\s+"C"\s+fn\s+)(\w+)\s*\(', r"\1pl_rs_\2(", open(rs_path).read())
    rs2 = os.path.join(td, "r2.rs")
    open(rs2, "w").write(src)
    if _run(["rustc", f"+{RUST_TOOLCHAIN}", "--crate-type=staticlib", "-C", "opt-level=1", "-C", "panic=abort",
             "-C", "overflow-checks=off", "-o", lib, rs2]).returncode:
        return None
    ct = INT[ret][0]
    args = ", ".join(f"({INT[t][0]}){cex[n]}" for t, _, n in params)
    proto = ", ".join(INT[t][0] for t, _, _ in params)
    main = os.path.join(td, "m.c")
    open(main, "w").write(f"#include <stdint.h>\n#include <stdio.h>\n{ct} {func}({proto});\n{ct} pl_rs_{func}({proto});\n"
                          f"int main(void){{ printf(\"%lld %lld\\n\", (long long){func}({args}), (long long)pl_rs_{func}({args})); return 0; }}\n")
    exe = os.path.join(td, "x")
    if _run([CLANG, "-O0", "-w", main, c_path, lib, "-o", exe, "-lpthread", "-ldl", "-lm"]).returncode:
        return None
    try:
        r = sandbox.run([exe], capture_output=True, text=True, timeout=10)
        a, b = r.stdout.split()
        return int(a), int(b)
    except (ValueError, subprocess.SubprocessError):
        return None


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("c")
    ap.add_argument("rs")
    ap.add_argument("func")
    ap.add_argument("--unroll", type=int, default=8)
    ap.add_argument("--timeout", type=int, default=120)
    a = ap.parse_args(argv)
    print(json.dumps(asdict(check(a.c, a.rs, a.func, a.unroll, a.timeout)), indent=1))


if __name__ == "__main__":
    main()
