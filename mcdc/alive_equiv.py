"""Second reasoning backend for C-vs-C equivalence: Alive2 (`alive-tv`, MIT), behind Proofline's guards and replay.

Each version: clang -O1 front end without LLVM passes -> opt (inline same-file callees, sroa, mem2reg) ->
`alive-tv --bidirectional` on FUNC. Refinement in both directions = same behaviour under LLVM semantics.

What is ours (Alive2 supplies the reasoning only):
- guards against verdicts Alive2 gives that do not mean "same behaviour of the program":
  * Alive2 reasons within one function. A call left after inlining to a function DEFINED in either file is compared
    by its arguments only, which is unsound when that callee differs between the versions -> no equivalence verdict
    unless both definitions are identical. Calls to undefined (external) functions: stated as an assumption.
  * Alive2 does not read the initial values of mutable globals. If a global the function can see is defined
    differently in the two versions, an equivalence verdict is not used.
- every counterexample is replayed natively (both versions compiled and run, sandboxed); "different" only if the
  outputs differ there, else inconclusive.
- the shared verdict vocabulary: proven / bounded / different / inconclusive / unsupported.
Scope of replay: integer scalar parameters and return values.

usage: python3 -m mcdc.alive_equiv old.c new.c FUNC [--unroll 8] [--timeout 120] [-- clang flags]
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
OPT = os.environ.get("OPT", "opt-18" if shutil.which("opt-18") else "opt")
ALIVE = os.environ.get("ALIVE_TV", "alive-tv")

INT_TYPES = {"char": "char", "signed char": "signed char", "unsigned char": "unsigned char", "short": "short",
             "unsigned short": "unsigned short", "int": "int", "unsigned int": "unsigned int", "unsigned": "unsigned",
             "long": "long", "unsigned long": "unsigned long", "long long": "long long",
             "unsigned long long": "unsigned long long", "_Bool": "_Bool", "int8_t": "signed char",
             "uint8_t": "unsigned char", "int16_t": "short", "uint16_t": "unsigned short", "int32_t": "int",
             "uint32_t": "unsigned int", "int64_t": "long", "uint64_t": "unsigned long", "size_t": "unsigned long"}


@dataclass
class AliveResult:
    func: str
    verdict: str
    note: str = ""
    counterexample: dict | None = None
    old_value: str | None = None
    new_value: str | None = None
    assumptions: list = field(default_factory=list)
    seconds: float | None = None


def available():
    return bool(shutil.which(ALIVE) or os.path.exists(ALIVE))


def _run(cmd, timeout=120, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, **kw)


def _defs(ll):
    """name -> full text of each function definition in an LLVM module."""
    out = {}
    for m in re.finditer(r"^define [^\n]*?@([\w.$]+)\(.*?^}", ll, re.M | re.S):
        out[m.group(1)] = re.sub(r"!\d+", "", re.sub(r"^define [^\n]*", "", m.group(0), count=1))  # body, no metadata ids
    return out


def _globals(ll):
    """name -> definition line of each global variable (metadata stripped)."""
    out = {}
    for m in re.finditer(r"^@([\w.$]+) = ([^\n]*)$", ll, re.M):
        out[m.group(1)] = re.sub(r",?\s*!\w+ !\d+", "", m.group(2))
    return out


def _calls(body):
    return {c for c in re.findall(r"\bcall [^@\n]*@([\w.$]+)\(", body) if not c.startswith("llvm.")}


def _refs(body):
    return set(re.findall(r"@([\w.$]+)", body))


def _loops(ll, func):
    r = _run([OPT, "-disable-output", "-passes=print<loops>", ll], timeout=60)
    if r.returncode:
        return True  # unknown counts as a loop: never claim more than bounded
    cur = None
    for ln in r.stderr.splitlines():
        m = re.match(r"Loop info for function '(.*)':", ln)
        if m:
            cur = m.group(1)
        elif cur == func and "Loop at depth" in ln:
            return True
    return False


def _guards(llo, lln, func):
    """(reasons an equivalence verdict must not be used, assumptions to state)."""
    do, dn = _defs(llo), _defs(lln)
    go, gn = _globals(llo), _globals(lln)
    bo, bn = do.get(func, ""), dn.get(func, "")
    block, assume = [], []
    calls = sorted(_calls(bo) | _calls(bn))
    defined = [c for c in calls if c in do or c in dn]
    changed = [c for c in defined if do.get(c) != dn.get(c)]
    if changed:
        block.append("calls to " + ", ".join(changed[:4]) + " are left after inlining and differ between the versions; "
                     "Alive2 compares such calls by their arguments only")
    same = [c for c in defined if c not in changed]
    ext = [c for c in calls if c not in do and c not in dn]
    if same:
        assume.append("calls to " + ", ".join(same[:4]) + " (same code in both versions) are compared by arguments and memory")
    if ext:
        assume.append("external functions " + ", ".join(ext[:4]) + " behave the same when called with the same arguments "
                      "and memory")
    seen = (_refs(bo) | _refs(bn)) & (set(go) | set(gn))
    for c in same:  # globals reachable through retained same-code callees
        seen |= (_refs(do.get(c, "")) | _refs(dn.get(c, ""))) & (set(go) | set(gn))
    gdiff = sorted(g for g in seen if go.get(g) != gn.get(g))
    if gdiff:
        block.append("global(s) " + ", ".join(gdiff[:4]) + " are defined differently in the two versions; "
                     "Alive2 does not read initial values of globals")
    return block, assume


def _example_args(text, n):
    """Integer inputs from alive-tv's 'Example:' block, in parameter order; None if absent or not integers."""
    m = re.search(r"Example:\n(.*?)\n\n", text, re.S)
    if not m:
        return None
    vals = []
    for ln in m.group(1).splitlines():
        mm = re.match(r"^i\d+ (?:[\w()]+ )*%\S+ = (#x[0-9a-f]+|#b[01]+)\s*(?:\(([^)]*)\))?", ln.strip())
        if not mm:
            if re.match(r"^\S+ (?:[\w()]+ )*%\S+ = ", ln.strip()):
                return None
            continue
        if mm.group(2):
            vals.append(int(mm.group(2).split(",")[-1].strip()))
        else:
            b = mm.group(1)
            vals.append(int(b[2:], 16) if b.startswith("#x") else int(b[2:], 2))
        if len(vals) == n:
            break
    return vals if len(vals) == n else None


def _signature(path, func, flags):
    """(return type, [param types]) from clang's AST, typedefs resolved; None if unavailable."""
    from . import cbmc_equiv
    try:
        text = cbmc_equiv._flatten(path, list(flags))
        ret, params, _, _, _ = cbmc_equiv._summary(cbmc_equiv._ast(text), func)
        return ret, [re.sub(r"^(const|volatile)\s+", "", t) for _, t in params], [n for n, _ in params]
    except Exception:  # noqa: BLE001
        return None


def replay(old, new, func, args, flags=(), extra=()):
    """Run both versions natively on integer arguments. Returns (differs: bool|None, old_out, new_out, detail)."""
    sig = _signature(old, func, flags)
    if sig is None:
        return None, None, None, "signature unavailable"
    ret, ptypes, _ = sig
    if len(args) != len(ptypes) or any(t not in INT_TYPES for t in ptypes) or ret not in INT_TYPES:
        return None, None, None, "native replay supports integer parameters and return values only"
    proto = ", ".join(f"{INT_TYPES[t]} p{i}" for i, t in enumerate(ptypes)) or "void"
    call = ", ".join(f"p{i}" for i in range(len(ptypes)))
    lits = ", ".join(f"({INT_TYPES[t]})({a}ULL)" if a >= 0 else f"({INT_TYPES[t]})({a}LL)" for t, a in zip(ptypes, args))
    with tempfile.TemporaryDirectory(prefix="pl_areplay_") as td:
        objs = []
        for tag, path in (("a", old), ("b", new)):
            w = os.path.join(td, tag + ".c")
            open(w, "w").write(f'#define main pl_unused_main_{tag}\n#include "{os.path.abspath(path)}"\n'
                               f"long long pl_call_{tag}({proto}) {{ return (long long){func}({call}); }}\n")
            o = os.path.join(td, tag + ".o")
            if _run([CLANG, "-O0", "-w", "-std=gnu11", *flags, "-c", w, "-o", o]).returncode:
                return None, None, None, "native build failed"
            # keep only the entry point global: the two versions define the same names
            _run(["objcopy", "-G", f"pl_call_{tag}", o])
            objs.append(o)
        m = os.path.join(td, "m.c")
        open(m, "w").write(f"#include <stdio.h>\nlong long pl_call_a({proto});\nlong long pl_call_b({proto});\n"
                           f"int main(void){{ long long a = pl_call_a({lits}); printf(\"%lld\\n\", a); fflush(stdout);\n"
                           f" long long b = pl_call_b({lits}); printf(\"%lld\\n\", b); return 0; }}\n")
        exe = os.path.join(td, "x")
        if _run([CLANG, "-O0", "-w", "-no-pie", m, *objs, *extra, *flags, "-lm", "-o", exe]).returncode:
            return None, None, None, "native link failed"
        try:
            out = sandbox.run([exe], capture_output=True, text=True, timeout=10)
        except subprocess.SubprocessError:
            return None, None, None, "native run timed out"
    vals = out.stdout.split()
    if len(vals) == 1 and out.returncode != 0:
        return True, vals[0], "crash", f"old={vals[0]}, new crashes (exit {out.returncode})"
    if len(vals) < 2:
        return None, None, None, f"native run failed (exit {out.returncode})"
    return vals[0] != vals[1], vals[0], vals[1], f"old={vals[0]}, new={vals[1]}"


DIFF_N = 20000


def differential(old, new, func, flags=(), extra=(), n=DIFF_N):
    """Bounded results only hold within the loop bound. Run both versions natively, in lockstep, on boundary values then
    pseudo-random integers. Returns ("diff", k, args, old, new) for the first call k whose results differ, ("same", runs)
    or None when it cannot run (non-integer signature, build failure, crash, timeout). Stateful functions are called
    in the same sequence in both versions, so a difference at k > 0 depends on the k earlier calls."""
    sig = _signature(old, func, flags)
    if sig is None or func == "main":
        return None
    ret, pt, _ = sig
    if ret not in INT_TYPES or any(t not in INT_TYPES for t in pt) or len(pt) > 8:
        return None
    k = len(pt)
    proto = ", ".join(f"{INT_TYPES[t]} p{i}" for i, t in enumerate(pt)) or "void"
    call = ", ".join(f"p{i}" for i in range(k))
    args = ", ".join(f"({INT_TYPES[t]})v[{i}]" for i, t in enumerate(pt))
    fmt = " ".join(["%lld"] * k)
    pv = "".join(f", v[{i}]" for i in range(k))
    with tempfile.TemporaryDirectory(prefix="pl_adiff_") as td:
        objs = []
        for tag, path in (("a", old), ("b", new)):
            w = os.path.join(td, tag + ".c")
            open(w, "w").write(f'#define main pl_unused_main_{tag}\n#include "{os.path.abspath(path)}"\n'
                               f"long long pl_call_{tag}({proto}) {{ return (long long){func}({call}); }}\n")
            o = os.path.join(td, tag + ".o")
            if _run([CLANG, "-O0", "-w", "-std=gnu11", *flags, "-c", w, "-o", o]).returncode:
                return None
            _run(["objcopy", "-G", f"pl_call_{tag}", o])
            objs.append(o)
        m = os.path.join(td, "m.c")
        open(m, "w").write(f"""#include <stdio.h>
long long pl_call_a({proto}); long long pl_call_b({proto});
static unsigned long long s = 88172645463325252ULL;
static unsigned long long nx(void) {{ s ^= s << 13; s ^= s >> 7; s ^= s << 17; return s; }}
static const long long B[] = {{0, 1, -1, 2, -2, 7, 10, 31, 32, 100, 127, -128, 255, 1000, 65535, 2147483647LL, -2147483648LL}};
int main(void) {{ long long v[8] = {{0}};
  for (long k = 0; k < {n}; k++) {{
    for (int i = 0; i < {k}; i++) v[i] = k < 1000 ? B[(k / (i ? 17 * i : 1)) % 17]
                                       : (long long)(nx() % (k % 2 ? 64 : 200000)) - (k % 3 ? 0 : 100000);
    long long a = pl_call_a({args}); long long b = pl_call_b({args});
    if (a != b) {{ printf("DIFF %ld %lld %lld{(' ' + fmt) if k else ''}\\n", k, a, b{pv}); return 0; }}
  }}
  printf("SAME %d\\n", {n}); return 0; }}
""")
        exe = os.path.join(td, "x")
        if _run([CLANG, "-O0", "-w", "-no-pie", m, *objs, *extra, *flags, "-lm", "-o", exe]).returncode:
            return None
        try:
            out = sandbox.run([exe], capture_output=True, text=True, timeout=60)
        except subprocess.SubprocessError:
            return None
    w = (out.stdout.strip().splitlines() or [""])[-1].split()
    if out.returncode == 0 and w[:1] == ["DIFF"]:
        return "diff", int(w[1]), dict(zip(sig[2], map(int, w[4:]))), w[2], w[3]
    if out.returncode == 0 and w[:1] == ["SAME"]:
        return "same", int(w[1])
    return None


def check(old, new, func, flags=(), extra=(), unroll=8, timeout=120):
    import time
    t0 = time.time()
    res = _check(old, new, func, list(flags), list(extra), unroll, timeout)
    res.seconds = round(time.time() - t0, 2)
    return res


def _check(old, new, func, flags, extra, unroll, timeout):
    if not available():
        return AliveResult(func, "unsupported", note="alive-tv not available")
    with tempfile.TemporaryDirectory(prefix="pl_alive_") as td:
        lls = []
        for tag, src in (("old", old), ("new", new)):
            raw, ll = os.path.join(td, tag + ".raw.ll"), os.path.join(td, tag + ".ll")
            r = _run([CLANG, "-w", "-std=gnu11", *flags, "-O1", "-Xclang", "-disable-llvm-passes", "-fno-discard-value-names",
                      "-fno-strict-aliasing", "-S", "-emit-llvm", src, "-o", raw])
            if r.returncode:
                err = next((ln for ln in r.stderr.splitlines() if "error:" in ln), r.stderr.strip() or "?")
                return AliveResult(func, "unsupported", note=f"{tag} version does not compile with clang: "
                                   + err.split("error:", 1)[-1].strip()[:160])
            if _run([OPT, "-S", "-passes=always-inline,inline,sroa,mem2reg", raw, "-o", ll]).returncode:
                return AliveResult(func, "unsupported", note="opt failed")
            lls.append(ll)
        llo, lln = open(lls[0]).read(), open(lls[1]).read()
        if func not in _defs(llo) or func not in _defs(lln):
            return AliveResult(func, "unsupported", note="function not defined in both versions")
        block, assume = _guards(llo, lln, func)
        assume = ["same behaviour under LLVM semantics (clang 18 -O1 front end): refinement in both directions; "
                  "inputs on which both versions have undefined behaviour are not distinguished"] + assume
        loops = _loops(lls[0], func) or _loops(lls[1], func)
        if loops:
            assume.append(f"loops unrolled {unroll} times")
        try:
            r = _run([ALIVE, "--bidirectional", "--disable-undef-input", "--disable-poison-input", f"--src-unroll={unroll}",
                      f"--tgt-unroll={unroll}", f"--smt-to={max(1, timeout * 1000 // 2)}", f"--func={func}", *lls],
                     timeout=timeout)
        except subprocess.TimeoutExpired:
            return AliveResult(func, "inconclusive", note="alive-tv timeout", assumptions=assume)
        out = r.stdout + r.stderr
        if "These functions seem to be equivalent!" in out:
            if block:
                return AliveResult(func, "inconclusive", note="Alive2 reports equivalence, not used: " + "; ".join(block),
                                   assumptions=assume)
            if loops:
                d = differential(old, new, func, flags, extra)
                if d and d[0] == "diff":
                    _, k, args, a, b = d
                    when = "on the first call" if k == 0 else f"on call {k + 1} of a sequence run in lockstep"
                    return AliveResult(func, "different", note=f"Alive2: equivalent within {unroll} loop iterations; "
                                       f"native differential testing found a difference beyond that bound, {when}: "
                                       f"old={a}, new={b}", counterexample=args, old_value=a, new_value=b,
                                       assumptions=assume)
                if d:
                    assume.append(f"beyond the loop bound: no difference in {d[1]} native lockstep calls on boundary and "
                                  "pseudo-random inputs (evidence, not proof)")
                return AliveResult(func, "bounded", assumptions=assume)
            return AliveResult(func, "proven", assumptions=assume)
        if "doesn't verify!" in out:
            why = next((ln for ln in out.splitlines() if ln.startswith("ERROR:")), "ERROR: refinement fails").strip()
            sig = _signature(old, func, flags)
            args = _example_args(out, len(sig[1])) if sig else None
            if args is None:
                return AliveResult(func, "inconclusive", note=f"Alive2: {why[7:]}; counterexample not replayable",
                                   assumptions=assume)
            cex = {n or f"arg{i}": a for i, (n, a) in enumerate(zip(sig[2], args))}
            differs, a, b, det = replay(old, new, func, args, flags, extra)
            if differs:
                return AliveResult(func, "different", note=f"Alive2: {why[7:]}; confirmed natively: {det}",
                                   counterexample=cex, old_value=a, new_value=b, assumptions=assume)
            return AliveResult(func, "inconclusive", note=f"Alive2: {why[7:]}; not reproduced natively ({det})",
                               counterexample=cex, assumptions=assume)
        if "doesn't reach a return instruction" in out:
            return AliveResult(func, "inconclusive", note=f"Alive2: no return reached within {unroll} loop iterations",
                               assumptions=assume)
        if "doesn't type check" in out:
            return AliveResult(func, "unsupported", note="Alive2: program doesn't type check")
        if "Timeout" in out or "timedout" in out:
            return AliveResult(func, "inconclusive", note="Alive2: SMT timeout", assumptions=assume)
        err = next((ln for ln in out.splitlines() if "ERROR" in ln), (out.strip().splitlines() or ["no output"])[-1])
        if "Couldn't prove" in out or "Failed to verify" in out or "approximat" in err.lower() \
                or "out of memory" in err.lower():  # resource limits give no verdict; they are not language limits
            return AliveResult(func, "inconclusive", note="Alive2: " + err.strip()[:160], assumptions=assume)
        return AliveResult(func, "unsupported", note="Alive2: " + err.strip()[:160])


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("old")
    ap.add_argument("new")
    ap.add_argument("func")
    ap.add_argument("--unroll", type=int, default=8)
    ap.add_argument("--timeout", type=int, default=120)
    ap.add_argument("flags", nargs="*")
    a = ap.parse_args(argv)
    print(json.dumps(asdict(check(a.old, a.new, a.func, a.flags, unroll=a.unroll, timeout=a.timeout)), indent=1))


if __name__ == "__main__":
    main()
