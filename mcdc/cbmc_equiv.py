"""Equivalence of two versions of a C function, with CBMC as the reasoning backend (hybrid architecture, D-013).

Proofline generates the equivalence harness, decides what may be claimed, and confirms every counterexample by
compiling and running both versions natively; CBMC (bit-precise bounded model checker, BSD-style licence)
does the symbolic reasoning. This reaches C that our own engine does not model yet: arrays, pointers, calls
between functions in the same file, 64-bit and floating-point types, globals.

Verdicts (never stronger than what was shown):
  proven        same outputs for every input, all loops fully unwound (no bound involved)
  bounded       same outputs, but only up to the loop unwind bound and/or for pointer inputs limited to
                buffers of PTR_ELEMS elements (see `assumptions`)
  different     CBMC counterexample, and running both versions natively on it gives different outputs
  inconclusive  counterexample not reproduced natively, solver timeout, or a CBMC failure on supported code
  unsupported   the harness cannot model the function (reason in `note`)
Outputs compared: return value, the memory behind every pointer parameter, and every global of the file.
Entry state: globals and static locals hold their initial values unless listed in `assumptions` as nondet.
Semantics: CBMC's (signed overflow wraps as with -fwrapv; reads of uninitialised memory are arbitrary values).

usage: python3 -m mcdc.cbmc_equiv old.c new.c FUNC [-I dir] [-D X] [--extra shared.c] [--unwind 8]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import asdict, dataclass, field

from . import sandbox

CLANG = os.environ.get("CLANG", "clang")
CBMC = os.environ.get("CBMC", "cbmc")
# preprocess with gcc when present: glibc headers seen through clang declare types (_Float32...) CBMC rejects
PP = os.environ.get("PL_PP") or ("gcc" if shutil.which("gcc") else CLANG)
PTR_ELEMS = 4
SCALAR = re.compile(r"^(const\s+|volatile\s+)*(_Bool|bool|char|signed char|unsigned char|short|unsigned short|int|unsigned int|"
                    r"long|unsigned long|long long|unsigned long long|float|double|long double|__int128|unsigned __int128)$")


@dataclass
class CbmcResult:
    func: str
    verdict: str
    note: str = ""
    assumptions: list = field(default_factory=list)
    counterexample: str | None = None
    seconds: float = 0.0


class Unsupported(Exception):
    pass


def _flatten(path, flags, pp=CLANG):
    r = subprocess.run([pp, "-E", "-P", "-w", "-std=gnu11", *flags, path], capture_output=True, text=True)
    if r.returncode:
        raise Unsupported("preprocess failed: " + (r.stderr.strip().splitlines() or ["?"])[-1][:160])
    return r.stdout


def _ast(text):
    r = subprocess.run([CLANG, "-Xclang", "-ast-dump=json", "-fsyntax-only", "-w", "-std=gnu11", "-x", "c", "-"],
                       input=text, capture_output=True, text=True)
    if r.returncode:
        raise Unsupported("does not compile: " + (r.stderr.strip().splitlines() or ["?"])[-1][:160])
    ast = json.loads(r.stdout)
    for e in ast.get("inner", []):
        if e.get("kind") == "TypedefDecl" and not e.get("isImplicit"):
            u = e["type"].get("desugaredQualType") or e["type"]["qualType"]
            if not re.search(r"\(|\[|struct \(anonymous|union \(anonymous|enum \(anonymous", u):
                TYPEDEFS[e["name"]] = u
    return ast


TYPEDEFS: dict = {}


def _ty(t):
    return _resolve((t.get("desugaredQualType") or t["qualType"]).strip())


def _resolve(t):
    """Replace typedef names (collected from the AST being read) by their underlying types."""
    for _ in range(8):
        n = re.sub(r"\b[A-Za-z_]\w*\b", lambda m: TYPEDEFS.get(m.group(0), m.group(0)), t)
        if n == t:
            break
        t = n
    return t


def _records(ast):
    """record/typedef name -> list of field types (desugared), for checking pointee contents."""
    recs, tdefs, pending = {}, {}, []

    def walk(n):
        k = n.get("kind")
        if k == "RecordDecl" and n.get("completeDefinition"):
            fields = [_ty(c["type"]) for c in n.get("inner", []) if c.get("kind") == "FieldDecl"]
            if n.get("name"):
                recs[f"{n.get('tagUsed', 'struct')} {n['name']}"] = fields
            recs[n["id"]] = fields
        if k == "TypedefDecl":
            tdefs[n["name"]] = n
            for c in n.get("inner", []) or []:
                own = c.get("ownedTagDecl") or (c.get("decl") if c.get("kind") == "RecordType" else None)
                if own and own.get("id"):
                    pending.append((n["name"], own["id"]))
        for c in n.get("inner", []) or []:
            walk(c)
    walk(ast)
    for name, rid in pending:
        if rid in recs:
            recs[name] = recs[rid]
    return recs


def _summary(ast, func):
    fn, globs, statics = None, [], False
    for e in ast.get("inner", []):
        if e.get("kind") == "FunctionDecl" and e.get("name") == func and any(c.get("kind") == "CompoundStmt" for c in e.get("inner", [])):
            fn = e
        if e.get("kind") == "VarDecl" and e.get("storageClass") != "extern" and not e.get("isImplicit"):
            globs.append((e["name"], _ty(e["type"])))
    if fn is None:
        raise Unsupported(f"function {func} not defined")

    def has_static(n):
        return any((c.get("kind") == "VarDecl" and c.get("storageClass") == "static") or has_static(c) for c in n.get("inner", []) or [])
    statics = has_static(fn)
    params = [(p.get("name"), _ty(p["type"])) for p in fn.get("inner", []) if p.get("kind") == "ParmVarDecl"]
    ret = _ty(fn["type"]).split("(")[0].strip()
    variadic = fn["type"]["qualType"].rstrip().endswith("...)")
    return ret, params, globs, statics, variadic


def _scalar(t, recs):
    if SCALAR.match(t) or t.startswith("enum "):
        return True
    return False


def _pointee_ok(t, recs, depth=0):
    """Pointee types we can model as a finite buffer: scalars, and structs/arrays made only of those."""
    t = re.sub(r"^(const|volatile)\s+", "", t.strip())
    if _scalar(t, recs):
        return True
    m = re.match(r"^(.*)\[(\d+)\]$", t)
    if m:
        return _pointee_ok(m.group(1), recs, depth + 1)
    if t in recs and depth < 4:
        return all(_pointee_ok(f, recs, depth + 1) for f in recs[t])
    return False


def _defined_symbols(text, flags):
    with tempfile.TemporaryDirectory() as td:
        c, o = os.path.join(td, "x.c"), os.path.join(td, "x.o")
        open(c, "w").write(text)
        r = subprocess.run([CLANG, "-c", "-w", "-std=gnu11", "-O0", c, "-o", o], capture_output=True, text=True)
        if r.returncode:
            raise Unsupported("does not compile: " + (r.stderr.strip().splitlines() or ["?"])[-1][:160])
        nm = subprocess.run(["nm", "--defined-only", o], capture_output=True, text=True, check=True).stdout
        und = subprocess.run(["nm", "--undefined-only", o], capture_output=True, text=True, check=True).stdout
    names = {ln.split()[-1] for ln in nm.splitlines() if ln.strip() and ln.split()[-2] in "TtDdBbRrCcVvWw"}
    names = {n.split(".")[0] for n in names if not n.startswith(".")}
    return names, {ln.split()[-1] for ln in und.splitlines() if ln.strip()}


def _harness(func, ret, params, globs, recs, native_bytes=None):
    """Harness appended to the old TU. Inputs come from one byte array (nondet under CBMC, the counterexample
    natively), so a counterexample is replayed exactly by copying that array."""
    decls, setup, args, post, sizes, assume = [], [], [], [], [], []
    for i, (_, t) in enumerate(params):
        if _scalar(t, recs):
            decls.append(f"{re.sub(r'^(const|volatile)\\s+', '', t)} pl_a{i};")
            setup.append(f"PL_IN(&pl_a{i}, sizeof pl_a{i});")
            sizes.append(f"sizeof({re.sub(r'^(const|volatile)\s+', '', t)})")
            args.append(f"pl_a{i}")
            continue
        m = re.match(r"^(.*?)\s*\*\s*(const\s*)?$", t)
        if not m or not _pointee_ok(m.group(1), recs) or "void" == m.group(1).strip():
            raise Unsupported(f"parameter type not modelled: {t}")
        base = re.sub(r"^(const|volatile)\s+", "", m.group(1).strip())
        decls.append(f"{base} pl_bo{i}[{PTR_ELEMS}]; {base} pl_bn{i}[{PTR_ELEMS}]; unsigned char pl_z{i};")
        setup.append(f"PL_IN(pl_bo{i}, sizeof pl_bo{i}); memcpy(pl_bn{i}, pl_bo{i}, sizeof pl_bo{i}); PL_IN(&pl_z{i}, 1);")
        sizes += [f"sizeof({base}) * {PTR_ELEMS}", "1"]
        args.append((f"(pl_z{i} == 0 ? ({base} *)0 : pl_bo{i})", f"(pl_z{i} == 0 ? ({base} *)0 : pl_bn{i})"))
        post.append(f"if (memcmp(pl_bo{i}, pl_bn{i}, sizeof pl_bo{i})) pl_diff |= 2;")
        assume.append(f"pointer parameter {i} is NULL or points to a buffer of {PTR_ELEMS} elements")
    gl = []
    for g, t in globs:
        gl.append(g)
        post.append(f"if (!pl_geq_{g}(&{g})) pl_diff |= 4;")
    ao = ", ".join(a if isinstance(a, str) else a[0] for a in args)
    an = ", ".join(a if isinstance(a, str) else a[1] for a in args)
    call = (f"{ret} pl_ro = {func}({ao}); {ret} pl_rn = pl_n_{func}({an}); if (!PL_EQ(pl_ro, pl_rn)) pl_diff |= 1;"
            if ret != "void" else f"{func}({ao}); pl_n_{func}({an});")
    if ret != "void" and not _scalar(ret, recs):
        if ret in recs or ret.startswith("struct ") or ret.startswith("union "):
            call = (f"{ret} pl_ro = {func}({ao}); {ret} pl_rn = pl_n_{func}({an}); "
                    "if (memcmp(&pl_ro, &pl_rn, sizeof pl_ro)) pl_diff |= 1;")
        else:
            raise Unsupported(f"return type not modelled: {ret}")
    nbytes = " + ".join(sizes) or "1"
    src = f"""
#undef main
void *memcpy(void *, const void *, unsigned long); int memcmp(const void *, const void *, unsigned long);
int printf(const char *, ...);
extern __typeof__({func}) pl_n_{func};
{''.join(f'int pl_geq_{g}(const void *);' for g in gl)}
#define PL_EQ(a, b) ((a) == (b) || ((a) != (a) && (b) != (b)))
static unsigned long pl_pos;
#ifdef PL_NATIVE
static const unsigned char pl_bytes[] = {{ {", ".join(map(str, native_bytes or [0]))} }};
#define PL_IN(p, n) (memcpy((p), pl_bytes + pl_pos, (n)), pl_pos += (n))
#else
#define PL_DECL_BYTES unsigned char pl_bytes[{nbytes}];
#define PL_IN(p, n) (memcpy((p), pl_bytes + pl_pos, (n)), pl_pos += (n))
#endif
#ifndef PL_DECL_BYTES
#define PL_DECL_BYTES
#endif
int main(void) {{
  PL_DECL_BYTES
  int pl_diff = 0;
  {' '.join(decls)}
  {' '.join(setup)}
  {call}
  {' '.join(post)}
#ifdef PL_NATIVE
  printf("%d\\n", pl_diff);
#else
  if (pl_diff) {{ PL_ERR: pl_pos = 0; }}
  PL_REACH: pl_pos = 1;
#endif
  return 0;
}}
"""
    return src, assume, nbytes


def _new_tu(text, rename, globs):
    head = "".join(f"#define {n} pl_n_{n}\n" for n in sorted(rename))
    head += "int memcmp(const void *, const void *, unsigned long);\n" if globs else ""
    tail = "".join(f"int pl_geq_{g}(const void *v) {{ return memcmp(&{g}, v, sizeof {g}) == 0; }}\n"
                   for g, _ in globs)
    return head + text + "\n" + tail


def check(old_path, new_path, func, flags=(), extra=(), unwind=8, timeout=120):
    import time
    t0 = time.time()
    try:
        r = _check(old_path, new_path, func, list(flags), list(extra), unwind, timeout)
    except Unsupported as e:
        r = CbmcResult(func, "unsupported", note=str(e))
    r.seconds = round(time.time() - t0, 2)
    return r


CHECKS = ["--pointer-check", "--bounds-check", "--div-by-zero-check"]


def _link(fo, fn, extra, td):
    """old side (+ shared sources): memory-safety checks become assumptions, i.e. only inputs on which the original
    has defined behaviour are considered; new side: the same checks stay assertions, so a rewrite that adds an
    invalid access or a division by zero on such an input is reported."""
    def gc(srcs, out):
        r = subprocess.run(["goto-cc", *srcs, "-o", out], capture_output=True, text=True)
        if r.returncode:
            raise Unsupported("cbmc front end: " + ((r.stdout + r.stderr).strip().splitlines() or ["?"])[-1][:160])
    o, o2, n, n2, a = (os.path.join(td, x) for x in ("o.gb", "o2.gb", "n.gb", "n2.gb", "all.gb"))
    gc([fo, *extra], o)
    gc([fn], n)
    for args in ([*CHECKS, "--assert-to-assume", o, o2], [*CHECKS, n, n2]):
        r = subprocess.run(["goto-instrument", *args], capture_output=True, text=True)
        if r.returncode:
            raise Unsupported("goto-instrument failed")
    gc([o2, n2], a)
    # program termination ends a path before the comparison; without this, inputs on which either version calls
    # exit/abort would silently drop out of a "no difference" result (found by the competitor benchmark: fy_shuffle)
    a2 = os.path.join(td, "all2.gb")
    r = subprocess.run(["goto-instrument", "--generate-function-body", "(exit|_exit|_Exit|abort|__assert_fail|quick_exit)",
                        "--generate-function-body-options", "assert-false-assume-false", a, a2], capture_output=True, text=True)
    return a2 if r.returncode == 0 else a


def _cbmc(files, unwind, timeout, assertions, solver=()):
    # library loops (memcpy/memcmp/memset models) iterate over byte counts fixed by sizeof: give them their own,
    # generous bound so the user-facing unwind bound applies to the analysed code only
    lib = ",".join(f"{f}.{i}:1000000" for f in ("memcpy", "memcmp", "memset", "memmove", "__builtin_memcpy", "__builtin_memset") for i in range(2))
    cmd = [CBMC, *files, "--error-label", "PL_ERR", "--error-label", "PL_REACH", "--unwind", str(unwind),
           "--unwindset", lib, "--json-ui", "--trace", *solver] \
        + (["--unwinding-assertions"] if assertions else [])
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return None, "timeout"
    try:
        msgs = json.loads(p.stdout)
    except json.JSONDecodeError:
        return None, "cbmc: " + ((p.stderr or p.stdout).strip().splitlines() or ["no output"])[-1][:160]
    return msgs, None


def _status(msgs):
    """property name -> (status, trace)"""
    out, errs, nobody = {}, [], set()
    for m in msgs:
        if "result" in m:
            for r in m["result"]:
                out[r["property"]] = (r["status"], r.get("trace"))
        if m.get("messageType") == "ERROR":
            errs.append(m.get("messageText", ""))
        t = m.get("messageText", "")
        mm = re.search(r"no body for (?:function|callee) (\S+)", t)
        if mm:
            nobody.add(mm.group(1).strip("'\""))
    return out, errs, nobody


def _bytes_from_trace(trace, n):
    vals = {}
    for st in trace or []:
        lhs = st.get("lhs", "")
        m = re.match(r"^pl_bytes\[(\d+)l*\]$", lhs)
        if st.get("stepType") == "assignment" and m:
            vals[int(m.group(1))] = int(st["value"].get("data", "0"), 0) & 0xFF
        elif st.get("stepType") == "assignment" and lhs == "pl_bytes" and "elements" in st.get("value", {}):
            for e in st["value"]["elements"]:
                vals[int(e["index"])] = int(e["value"].get("data", "0"), 0) & 0xFF
    return [vals.get(i, 0) for i in range(n)]


SIZES = {"_Bool": 1, "bool": 1, "char": 1, "signed char": 1, "unsigned char": 1, "short": 2, "unsigned short": 2, "int": 4,
         "unsigned int": 4, "long": 8, "unsigned long": 8, "long long": 8, "unsigned long long": 8}


def _decode(params, data):
    """Readable counterexample for leading scalar integer parameters (x86-64 sizes); hex for the rest."""
    out, pos = [], 0
    for name, t in params:
        b = re.sub(r"^(const|volatile)\s+", "", t)
        n = SIZES.get(b)
        pm = re.match(r"^(?:const\s+|volatile\s+)*(.*?)\s*\*\s*(const\s*)?$", t)
        if n is None and pm and SIZES.get(pm.group(1).strip()):
            m = SIZES[pm.group(1).strip()]
            sg = not pm.group(1).strip().startswith("unsigned")
            vals = [int.from_bytes(bytes(data[pos + k * m:pos + (k + 1) * m]), "little", signed=sg) for k in range(PTR_ELEMS)]
            null = data[pos + PTR_ELEMS * m] == 0
            out.append(f"{name or '?'}=NULL" if null else f"{name or '?'}={{{', '.join(map(str, vals))}}}")
            pos += PTR_ELEMS * m + 1
            continue
        if n is None:
            out.append(f"bytes[{pos}:]={bytes(data[pos:]).hex()}")
            break
        v = int.from_bytes(bytes(data[pos:pos + n]), "little", signed=not b.startswith("unsigned") and b not in ("_Bool", "bool"))
        out.append(f"{name or '?'}={v}")
        pos += n
    return ", ".join(out)


def _check(old_path, new_path, func, flags, extra, unwind, timeout):
    old_text, new_text = _flatten(old_path, flags), _flatten(new_path, flags)   # clang view: AST, symbols, native
    try:  # gcc view of the same sources for CBMC (glibc through clang declares types CBMC rejects)
        old_cb, new_cb = _flatten(old_path, flags, PP), _flatten(new_path, flags, PP)
    except Unsupported:
        old_cb, new_cb = old_text, new_text
    ao, an = _ast(old_text), _ast(new_text)
    ro, po, go, so, vo = _summary(ao, func)
    rn, pn, gn, sn, vn = _summary(an, func)
    if vo or vn:
        raise Unsupported("variadic function")
    if [t for _, t in po] != [t for _, t in pn] or ro != rn:
        raise Unsupported("signatures differ")
    if sorted(go) != sorted(gn):
        raise Unsupported("the two versions define different globals")
    recs = _records(ao)
    defs_o, und_o = _defined_symbols(old_text, flags)
    defs_n, und_n = _defined_symbols(new_text, flags)
    harness, assume, nexpr = _harness(func, ro, po, go, recs)
    if so or sn:
        assume.append("static locals start at their initial values (first call)")
    if go:
        assume.append("globals start at their initial values; their final values are compared")
    with tempfile.TemporaryDirectory(prefix="pl_cbmc_") as td:
        fo, fn = os.path.join(td, "old.c"), os.path.join(td, "new.c")
        open(fo, "w").write("#define main pl_old_main\n" + old_cb + "\n" + harness)
        open(fn, "w").write(_new_tu(new_cb, defs_n, go))
        files = [_link(fo, fn, extra, td)]
        # SAT backend first (fast on control-heavy code); Z3 on timeout (wide multiplication, where SAT stalls)
        msgs, err = _cbmc(files, unwind, max(10, timeout // 3), True)
        if err == "timeout" and shutil.which("z3"):
            msgs, err = _cbmc(files, unwind, timeout - max(10, timeout // 3), True, ("--z3",))
        if err:
            return CbmcResult(func, "inconclusive" if err == "timeout" else "unsupported", note=err, assumptions=assume)
        props, errs, nobody = _status(msgs)
        if errs and not props:
            return CbmcResult(func, "unsupported", note="cbmc: " + errs[-1][:160], assumptions=assume)
        nobody -= {"__CPROVER_assert"}
        terminates = sorted({k.split(".")[0] for k, (st, _) in props.items() if st == "FAILURE" and
                             k.split(".")[0] in ("exit", "_exit", "_Exit", "abort", "__assert_fail", "quick_exit")})
        labels = [v for k, v in props.items() if "error_label" in k]
        # property order follows source order: PL_ERR first, PL_REACH second
        eq = labels[0] if labels else None
        reach = labels[1] if len(labels) > 1 else None
        if reach is None or reach[0] != "FAILURE":
            # the end of the harness is unreachable within the bounds: any "no difference" would be vacuous
            why = (f"every execution terminates the program ({', '.join(terminates)}) before outputs can be compared"
                   if terminates else f"no complete execution within the unwind bound ({unwind}); raise --unwind")
            return CbmcResult(func, "inconclusive", note=why, assumptions=assume)
        if eq is None:
            return CbmcResult(func, "inconclusive", note="no equivalence property in CBMC output", assumptions=assume)
        assume.append("inputs on which the original performs an invalid memory access or division by zero are excluded")
        ub_new = [(k, v) for k, v in props.items() if v[0] == "FAILURE" and k.startswith("pl_n_")
                  and any(w in k for w in ("pointer", "bounds", "division", "array"))]
        ub_hit = ub_new[0][0] if ub_new else None
        if eq[0] == "SUCCESS" and ub_new:
            eq = ("FAILURE", ub_new[0][1][1])
            assume.append(f"new version: {ub_new[0][0]} can fail")
        unwound = all(s == "SUCCESS" for k, (s, _) in props.items() if "unwind" in k)
        if eq[0] == "SUCCESS" and terminates:
            return CbmcResult(func, "inconclusive", note="no difference found, but on some inputs a version terminates the "
                              f"program ({', '.join(terminates)}) before outputs can be compared", assumptions=assume)
        if eq[0] == "SUCCESS":
            if nobody:
                return CbmcResult(func, "unsupported", note="calls functions without a body: " + ", ".join(sorted(nobody))[:160],
                                  assumptions=assume)
            if unwound:
                return CbmcResult(func, "bounded" if any("buffer" in a for a in assume) else "proven", assumptions=assume)
            return CbmcResult(func, "bounded", assumptions=assume + [f"loops unwound at most {unwind} times"])
        if eq[0] != "FAILURE":
            return CbmcResult(func, "inconclusive", note=f"equivalence property {eq[0]}", assumptions=assume)
        # counterexample: replay natively
        nbytes = _native_size(fo, fn, td, nexpr)
        data = _bytes_from_trace(eq[1], nbytes) if nbytes is not None else None
        cex = None if data is None else _decode(po, data)
        if data is None:
            return CbmcResult(func, "inconclusive", note="counterexample could not be replayed natively", assumptions=assume)
        diff = _native_run(old_text, new_text, defs_n, go, func, ro, po, recs, data, td, extra, flags)
        if diff is None:
            return CbmcResult(func, "inconclusive", note="native replay did not build", counterexample=cex, assumptions=assume)
        if diff == "crash" and ub_hit:
            return CbmcResult(func, "different", note=f"the rewrite crashes natively on an input the original handles "
                              f"({ub_hit})", counterexample=cex, assumptions=assume)
        if diff == "crash":
            return CbmcResult(func, "inconclusive", note="counterexample input crashes natively (undefined behaviour, e.g. NULL "
                              "or out-of-bounds access)", counterexample=cex, assumptions=assume)
        if diff == 0:
            note = "CBMC counterexample not reproduced natively"
            if nobody:
                note += " (calls functions without a body: " + ", ".join(sorted(nobody))[:120] + ")"
            return CbmcResult(func, "inconclusive", note=note, counterexample=cex, assumptions=assume)
        what = [w for b, w in ((1, "return value"), (2, "pointer outputs"), (4, "globals")) if diff & b]
        return CbmcResult(func, "different", note="differs in " + ", ".join(what), counterexample=cex, assumptions=assume)


def _native_size(fo, fn, td, nexpr):
    """Total input bytes: compile a probe that prints the size expression in the old TU's type context."""
    probe = os.path.join(td, "probe.c")
    src = open(fo).read().replace("int main(void) {", "int pl_unused_main(void) {", 1)
    open(probe, "w").write(src + f'\nint main(void){{ printf("%lu\\n", (unsigned long)({nexpr})); return 0; }}\n')
    exe = os.path.join(td, "probe")
    r = subprocess.run([CLANG, "-w", "-std=gnu11", "-D__CPROVER_assert(a,b)=0", probe, fn, "-o", exe,
                        "-Wl,--unresolved-symbols=ignore-all", "-no-pie", "-lm"], capture_output=True, text=True)
    if r.returncode:
        return None
    try:
        return int(sandbox.run([exe], capture_output=True, text=True, timeout=10).stdout.strip())
    except (ValueError, subprocess.SubprocessError):
        return None


def _native_run(old_text, new_text, defs_n, globs, func, ret, params, recs, data, td, extra, flags):
    harness, _, _ = _harness(func, ret, params, globs, recs, native_bytes=data)
    fo, fn = os.path.join(td, "old_nat.c"), os.path.join(td, "new_nat.c")
    open(fo, "w").write("#define main pl_old_main\n" + old_text + "\n" + harness)
    open(fn, "w").write(_new_tu(new_text, defs_n, globs))
    exe = os.path.join(td, "nat")
    r = subprocess.run([CLANG, "-w", "-std=gnu11", "-O0", "-DPL_NATIVE", fo, fn, *extra, "-o", exe, "-lm",
                        "-no-pie", "-Wl,--unresolved-symbols=ignore-all"], capture_output=True, text=True)
    if r.returncode:
        return None
    try:
        out = sandbox.run([exe], capture_output=True, text=True, timeout=10)
        if out.returncode != 0:
            return "crash"
        return int(out.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError, subprocess.SubprocessError):
        return None


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("old")
    ap.add_argument("new")
    ap.add_argument("func")
    ap.add_argument("-I", dest="inc", action="append", default=[])
    ap.add_argument("-D", dest="defs", action="append", default=[])
    ap.add_argument("--extra", action="append", default=[], help="shared source linked once for both versions")
    ap.add_argument("--unwind", type=int, default=8)
    ap.add_argument("--timeout", type=int, default=120)
    a = ap.parse_args(argv)
    flags = [f"-I{i}" for i in a.inc] + [f"-D{d}" for d in a.defs]
    print(json.dumps(asdict(check(a.old, a.new, a.func, flags, a.extra, a.unwind, a.timeout)), indent=1))


if __name__ == "__main__":
    main()
