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
Globals that contain pointers cannot be compared across the two versions (each version's pointers point into its
own copy of the program), so for them the harness requires that neither version modifies them; if one does, the
result is at most inconclusive.
Termination: if the original calls exit()/abort()/fails an assert on some input, a "no difference" result is
inconclusive (those inputs cannot be compared); the rewrite terminating the program on an input where the original
returns is a difference.
Entry state: globals and static locals hold their initial values unless listed in `assumptions` as nondet.
Static locals are not compared after the call (only the first call is covered; see `assumptions`).
Shared sources (`extra`) are linked once and their state is NOT reset between the two calls; memory-safety checks
inside them are assumptions for both versions (listed in `assumptions`). To compare library state and output too,
make the library part of each version's file instead.
Semantics: CBMC's (signed overflow wraps as with -fwrapv; reads of uninitialised memory are arbitrary values).

usage: python3 -m mcdc.cbmc_equiv old.c new.c FUNC [-I dir] [-D X] [-f flag] [--extra shared.c] [--unwind 8]
       python3 -m mcdc.cbmc_equiv old.c new.c FUNC ... --random 10000   (native random differential test)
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
import threading
from dataclasses import asdict, dataclass, field

from . import sandbox

CLANG = os.environ.get("CLANG", "clang")
CBMC = os.environ.get("CBMC", "cbmc")
PTR_ELEMS = 4
# Accept what gcc <= 13 accepts with a warning (and what CBMC's front end accepts); clang >= 16 makes these errors.
LENIENT = ["-Wno-error=implicit-function-declaration", "-Wno-error=implicit-int", "-Wno-error=int-conversion",
           "-Wno-error=incompatible-function-pointer-types", "-Wno-error=incompatible-pointer-types",
           "-Wno-error=return-type"]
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
    entry_counterexample: str | None = None  # a difference that needs non-initial entry values of globals
    bounds: list | None = None  # [unwind, pointer-buffer elements] of the attempt the verdict comes from


class Unsupported(Exception):
    pass


def _first_error(stderr):
    lines = stderr.strip().splitlines()
    err = next((ln for ln in lines if "error:" in ln), lines[-1] if lines else "?")
    return re.sub(r"^.*?error:\s*", "", err)[:160]


# preprocess with gcc when present for the CBMC view: glibc headers seen through clang declare types (_Float32...)
# CBMC rejects. The clang view is kept for the AST, symbols and native builds.
PP = os.environ.get("PL_PP") or ("gcc" if shutil.which("gcc") else CLANG)


def _flatten(path, flags, pp=CLANG):
    r = subprocess.run([pp, "-E", "-P", "-w", "-std=gnu11", *flags, path], capture_output=True, text=True)
    if r.returncode:
        raise Unsupported("preprocess failed: " + (r.stderr.strip().splitlines() or ["?"])[-1][:160])
    return r.stdout


def _ast(text):
    r = subprocess.run([CLANG, "-Xclang", "-ast-dump=json", "-fsyntax-only", "-w", "-std=gnu11", *LENIENT, "-x", "c", "-"],
                       input=text, capture_output=True, text=True)
    if r.returncode:
        raise Unsupported("does not compile: " + _first_error(r.stderr))
    ast = json.loads(r.stdout)
    for e in ast.get("inner", []):
        if e.get("kind") == "TypedefDecl" and not e.get("isImplicit"):
            u = e["type"].get("desugaredQualType") or e["type"]["qualType"]
            if not re.search(r"\(|\[|struct \(anonymous|union \(anonymous|enum \(anonymous", u):
                _typedefs()[e["name"]] = u
    return ast


# typedef name -> underlying type, for the check in progress. Per thread and reset by every check: typedef names of
# one program must not leak into another (a name that is a typedef in one file can be a variable in the next).
_TL = threading.local()


def _typedefs():
    if not hasattr(_TL, "typedefs"):
        _TL.typedefs = {}
    return _TL.typedefs


def _ty(t):
    return _resolve((t.get("desugaredQualType") or t["qualType"]).strip())


def _resolve(t):
    """Replace typedef names (collected from the AST being read) by their underlying types."""
    td = _typedefs()
    for _ in range(8):
        n = re.sub(r"\b[A-Za-z_]\w*\b", lambda m: td.get(m.group(0), m.group(0)), t)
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


OUTPUT_FNS = {"printf", "puts", "putchar", "putc", "fputc", "fputs", "fprintf", "vprintf", "vfprintf", "fwrite", "write",
              "perror", "putchar_unlocked", "putc_unlocked", "fputc_unlocked", "dprintf", "vdprintf", "putwchar", "fputws",
              "__printf_chk", "__fprintf_chk", "__builtin_printf", "__builtin_puts", "__builtin_putchar", "__builtin_fwrite"}


def _output_calls(ast, func):
    """Output functions (stdout, files) that `func` can reach through calls in this unit. CBMC models them as
    having no observable effect, and this check compares return value, memory and globals only."""
    graph = {}
    for e in ast.get("inner", []):
        if e.get("kind") == "FunctionDecl" and e.get("name"):
            refs = graph.setdefault(e["name"], set())
            stack = list(e.get("inner", []) or [])
            while stack:
                n = stack.pop()
                d = n.get("referencedDecl") or {}
                if n.get("kind") == "DeclRefExpr" and d.get("kind") == "FunctionDecl":
                    refs.add(d.get("name"))
                stack.extend(n.get("inner", []) or [])
    seen, todo, hit = set(), [func], set()
    while todo:
        f = todo.pop()
        if f in seen:
            continue
        seen.add(f)
        if f in OUTPUT_FNS:
            hit.add(f)
        todo.extend(graph.get(f, ()))
    return hit


_LINKAGE = re.compile(rb"\b(static|inline|__inline__|__inline)\b")


def _unstatic(text, ast, func):
    """Give the rewrite's `func` external linkage (drop `static` from its declarations): the harness lives in the
    other translation unit and must be able to call it. `inline` goes too: a C99 `inline` definition without
    `static` provides no external definition, so the call would not resolve. Neither changes what it computes."""
    b = text.encode()
    spans = []
    for e in ast.get("inner", []):
        if e.get("kind") == "FunctionDecl" and e.get("name") == func and (e.get("storageClass") == "static" or e.get("inline")):
            off = e.get("range", {}).get("begin", {}).get("offset")
            if off is None:
                continue
            m = re.compile(rb"\b" + re.escape(func.encode()) + rb"\s*\(").search(b, off)
            if m:
                spans.append((off, m.start()))
    for lo, hi in sorted(spans, reverse=True):
        b = b[:lo] + _LINKAGE.sub(lambda m: b" " * len(m.group(0)), b[lo:hi]) + b[hi:]
    return b.decode()


def _unstatic_text(text, func):
    """_unstatic for a view without an AST (the gcc-preprocessed one): drop `static`/`inline` from declarations of func."""
    return re.sub(r"\b(static|inline|__inline__|__inline)\b(?=[^;{}()=]*\b" + re.escape(func) + r"\s*\()",
                  lambda m: " " * len(m.group(0)), text)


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


def _has_ptr(t, recs, depth=0):
    """Does a value of type t contain a pointer (or a record we cannot see into)? Its bytes then differ between
    the two versions even when they behave the same, so it cannot be compared bytewise."""
    t = re.sub(r"^((const|volatile)\s+)+", "", t.strip())
    if "*" in t or "(" in t:
        return True
    m = re.match(r"^(.*?)\s*(\[\d*\])+$", t)
    if m:
        return _has_ptr(m.group(1), recs, depth + 1)
    if _scalar(t, recs):
        return False
    if t in recs and depth < 8:
        return any(_has_ptr(f, recs, depth + 1) for f in recs[t])
    return True


def _defined_symbols(text, flags):
    with tempfile.TemporaryDirectory() as td:
        c, o = os.path.join(td, "x.c"), os.path.join(td, "x.o")
        open(c, "w").write(text)
        r = subprocess.run([CLANG, "-c", "-w", "-std=gnu11", *LENIENT, "-O0", c, "-o", o], capture_output=True, text=True)
        if r.returncode:
            raise Unsupported("does not compile: " + _first_error(r.stderr))
        nm = subprocess.run(["nm", "--defined-only", o], capture_output=True, text=True, check=True).stdout
        und = subprocess.run(["nm", "--undefined-only", o], capture_output=True, text=True, check=True).stdout
    names = {ln.split()[-1] for ln in nm.splitlines() if ln.strip() and ln.split()[-2] in "TtDdBbRrCcVvWw"}
    names = {n.split(".")[0] for n in names if not n.startswith(".")}
    return names, {ln.split()[-1] for ln in und.splitlines() if ln.strip()}


ENTRY_TIMEOUT = 60  # seconds for the arbitrary-entry-state recheck
class _ThreadDict:
    """A dict per thread (the benchmark checks pairs in threads; per-check state must not leak between them)."""

    def __init__(self, name, default):
        self._name, self._default = name, default

    def _d(self):
        if not hasattr(_TL, self._name):
            setattr(_TL, self._name, dict(self._default))
        return getattr(_TL, self._name)

    def __getitem__(self, k):
        return self._d()[k]

    def __setitem__(self, k, v):
        self._d()[k] = v

    def __contains__(self, k):
        return k in self._d()

    def __bool__(self):
        return bool(self._d())

    def get(self, k, default=None):
        return self._d().get(k, default)

    def update(self, other):
        self._d().update(other)

    def clear(self):
        self._d().clear()


_ENTRY = _ThreadDict("entry", {"nondet": False})  # True: mutable non-pointer globals start at arbitrary (equal) values instead of initial ones


def _entry_free(t):
    """Globals whose entry value may be arbitrary: not const (lookup tables keep their contents)."""
    return not re.match(r"^\s*const\b", t)

_ADAPT = _ThreadDict("adapt", {})  # how the rewrite's signature is adapted to the original's (set per check by _adapt_signature)
_INTS = {"char": 1, "short": 2, "int": 4, "long": 8, "long long": 8, "int8_t": 1, "int16_t": 2, "int32_t": 4,
         "int64_t": 8, "short int": 2, "long int": 8, "long long int": 8}


def _norestrict(t):
    return re.sub(r"\s*\b(restrict|__restrict__|__restrict)\b", "", t).strip()


def _unq(t):
    return re.sub(r"\b(const|volatile)\b\s*", "", _norestrict(t)).strip()  # qualifiers do not change what is passed


def _int_width(t):
    """(width, signed) of a plain integer type name, else None."""
    t = _unq(t)
    signed = not t.startswith("unsigned")
    base = re.sub(r"^(un)?signed\s*", "", t) or "int"
    if t.startswith("u") and t.endswith("_t") and t[1:] in _INTS:
        return _INTS[t[1:]], False
    return (_INTS[base], signed) if base in _INTS else None


def _adapt_signature(func, ro, po, rn, pn):
    """Signatures must match after dropping qualifiers, except two adaptations that are stated as assumptions:
    a return type of the same width that differs only in signedness (the returned bits are compared), and a
    program `main` whose one version takes no parameters (it is called as a program invoked without arguments)."""
    ad = {}
    if func == "main" and [_unq(t) for _, t in po] != [_unq(t) for _, t in pn]:
        if po or [_unq(t) for _, t in pn] not in (["int", "char **"], ["int", "char *[]"]):
            raise Unsupported("signatures differ (parameters)")
        ad["new_params"] = "int, char **"
        ad["new_args"] = "1, pl_argv"
        ad["assume"] = ["main is called as a program invoked without arguments (argc 1)"]
    elif [_unq(t) for _, t in po] != [_unq(t) for _, t in pn]:
        raise Unsupported("signatures differ (parameters)")
    if _unq(ro) != _unq(rn):
        wo, wn = _int_width(ro), _int_width(rn)
        if not (wo and wn and wo[0] == wn[0]):
            raise Unsupported(f"signatures differ (return {_unq(ro)} vs {_unq(rn)})")
        ad["new_ret"] = _unq(rn)
        ad.setdefault("assume", []).append(f"return types differ only in signedness ({_unq(ro)} vs {_unq(rn)}); "
                                           "the returned bits are compared")
    return ad


def _harness(func, ret, params, globs, recs, native_bytes=None, elems=PTR_ELEMS):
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
        decls.append(f"{base} pl_bo{i}[{elems}]; {base} pl_bn{i}[{elems}]; unsigned char pl_z{i};")
        setup.append(f"PL_IN(pl_bo{i}, sizeof pl_bo{i}); memcpy(pl_bn{i}, pl_bo{i}, sizeof pl_bo{i}); PL_IN(&pl_z{i}, 1);")
        sizes += [f"sizeof({base}) * {elems}", "1"]
        args.append((f"(pl_z{i} == 0 ? ({base} *)0 : pl_bo{i})", f"(pl_z{i} == 0 ? ({base} *)0 : pl_bn{i})"))
        post.append(f"if (!PL_SAME(pl_bo{i}, pl_bn{i}, sizeof pl_bo{i})) pl_diff |= 2;")
        assume.append(f"pointer parameter {i} is NULL or points to a buffer of {elems} elements")
    gl, gp, pre, gset = [], [], [], []
    for g, t in globs:
        if _has_ptr(t, recs):
            # pointer-valued: not comparable across versions; require both versions to leave it unchanged (bit 8)
            gp.append(g)
            decls.append(f"PL_SNAPDECL(pl_gs_{g}, {g});")
            pre.append(f"memcpy(&pl_gs_{g}, &{g}, sizeof {g}); pl_gsnap_{g}();")
            post.append(f"if (!PL_SAME(&pl_gs_{g}, &{g}, sizeof {g}) || !pl_gsame_{g}()) pl_diff |= 8;")
        else:
            gl.append(g)
            post.append(f"memcpy(pl_oslot_{g}(), &{g}, sizeof {g}); if (!pl_geq_{g}()) pl_diff |= 4;")
            if _ENTRY["nondet"] and _entry_free(t):
                # arbitrary entry value, the same in both versions (read after the parameters: same byte order natively)
                setup.append(f"PL_IN(&{g}, sizeof {g}); pl_gset_{g}(&{g});")
                sizes.append(f"sizeof({g})")
                gset.append(g)
    fo = "pl_old_main" if func == "main" else func  # the old unit renames the program's main (the harness has its own)
    ao = ", ".join(a if isinstance(a, str) else a[0] for a in args)
    an = ", ".join(a if isinstance(a, str) else a[1] for a in args)
    if ret == "void":
        call_o, call_n, cmp = f"{fo}({ao});", f"pl_n_{func}({an});", ""
    elif _scalar(ret, recs):
        call_o, call_n = f"{ret} pl_ro = {fo}({ao});", f"{ret} pl_rn = pl_n_{func}({an});"
        cmp = "if (!PL_EQ(pl_ro, pl_rn)) pl_diff |= 1;"
    elif (ret in recs or ret.startswith("struct ") or ret.startswith("union ")) and not _has_ptr(ret, recs):
        call_o, call_n = f"{ret} pl_ro = {fo}({ao});", f"{ret} pl_rn = pl_n_{func}({an});"
        cmp = "if (!PL_SAME(&pl_ro, &pl_rn, sizeof pl_ro)) pl_diff |= 1;"
    else:
        raise Unsupported(f"return type not modelled: {ret}")
    if _ADAPT:
        nret = _ADAPT.get("new_ret", ret)
        nparams = _ADAPT.get("new_params") or ", ".join(t for _, t in params) or "void"
        newdecl = f"{nret} pl_n_{func}({nparams});"
        if "new_args" in _ADAPT:
            newdecl += ' static char pl_arg0[] = "prog"; static char *pl_argv[] = { pl_arg0, 0 };'
            an = _ADAPT["new_args"]
            call_n = call_n.replace(f"pl_n_{func}()", f"pl_n_{func}({an})")
        if "new_ret" in _ADAPT:
            call_n = call_n.replace(f"= pl_n_{func}(", f"= ({ret}) pl_n_{func}(")
        assume = assume + _ADAPT.get("assume", [])
    else:
        newdecl = f"extern __typeof__({fo}) pl_n_{func};"
    nbytes = " + ".join(sizes) or "1"
    src = f"""
#undef main
void *memcpy(void *, const void *, unsigned long); int memcmp(const void *, const void *, unsigned long);
{PL_SAME_DEF}
int printf(const char *, ...); int fflush(); /* unprototyped: compatible with <stdio.h> */
{newdecl}
{''.join(f'int pl_geq_{g}(void); void *pl_oslot_{g}(void);' for g in gl)}
{''.join(f'void pl_gset_{g}(const void *);' for g in gset)}
{''.join(f'void pl_gsnap_{g}(void); int pl_gsame_{g}(void);' for g in gp)}
void pl_reach(void);
#define PL_EQ(a, b) ((a) == (b) || ((a) != (a) && (b) != (b)))
static unsigned long pl_pos;
static int pl_phase;
#if defined(PL_NATIVE)
static const unsigned char pl_bytes[] = {{ {", ".join(map(str, native_bytes or [0]))} }};
#elif defined(PL_RANDOM)
static unsigned char pl_bytes[{nbytes}];
static int pl_pfd = -1;
long write(int, const void *, unsigned long);
#else
#define PL_DECL_BYTES unsigned char pl_bytes[{nbytes}];
/* Program termination under CBMC (its own models end the path silently, which would make those executions
   vacuously equal). In the original (phase 0): never returns, so the unwinding assertion of pl_halt fails and a
   "no difference" result is reported inconclusive. In the rewrite after the original returned (phase 1): a difference. */
static void pl_report(int d) {{ if (d) {{ PL_ERR: pl_pos = 0; }} }}
static volatile int pl_spin; /* a loop body: CBMC turns empty self-loops into assume(false) */
static void pl_halt(void) {{ if (pl_phase) pl_report(16); for (;;) pl_spin++; }}
void exit(int c) {{ pl_halt(); }}
void _Exit(int c) {{ pl_halt(); }}
void abort(void) {{ pl_halt(); }}
void _exit(int c) {{ pl_halt(); }}
void quick_exit(int c) {{ pl_halt(); }}
void __assert_fail(const char *a, const char *f, unsigned int l, const char *fn) {{ pl_halt(); }}
#endif
#ifndef PL_DECL_BYTES
#define PL_DECL_BYTES
#endif
#define PL_IN(p, n) (memcpy((p), pl_bytes + pl_pos, (n)), pl_pos += (n))
static int pl_compare(void) {{
  PL_DECL_BYTES
  int pl_diff = 0;
  {' '.join(decls)}
  {' '.join(setup)}
  {' '.join(pre)}
  {call_o}
  pl_phase = 1;
#ifdef PL_SEMCHECK
  __CPROVER_assert(0, "pl_semreach");
#endif
#if defined(PL_NATIVE)
  printf("pl_phase1\\n"); fflush(0);
#elif defined(PL_RANDOM)
  if (pl_pfd >= 0) write(pl_pfd, "p", 1);
#endif
  {call_n}
  {cmp}
  {' '.join(post)}
#if !defined(PL_NATIVE) && !defined(PL_RANDOM)
  pl_reach();
#endif
  return pl_diff;
}}
#if defined(PL_RANDOM)
{RANDOM_MAIN}
#else
int main(void) {{
  int pl_diff = pl_compare();
#ifdef PL_SEMCHECK
  __CPROVER_assert(pl_diff == 0, "pl_semdiff");
#endif
#ifdef PL_NATIVE
  printf("%d\\n", pl_diff);
#else
  pl_report(pl_diff);
#endif
  return 0;
}}
#endif
"""
    return src, assume, nbytes


# Native random differential test (PL_RANDOM): each input runs in a forked child (fresh globals, alarm); the child
# signals through a pipe once the original has returned, and exits with 100 + the difference bits.
RANDOM_MAIN = r"""
int pipe(int *); int fork(void); int waitpid(int, int *, int); void _exit(int); unsigned alarm(unsigned);
long read(int, void *, unsigned long); int close(int);
int main(int argc, char **argv) {
  unsigned long n = 0, seed = 0, i, j, ok = 0, diff = 0, ptrmod = 0, skipped = 0, newfail = 0;
  const char *p;
  for (p = argv[1]; *p; p++) n = n * 10 + (unsigned long)(*p - '0');
  for (p = argv[2]; *p; p++) seed = seed * 10 + (unsigned long)(*p - '0');
  unsigned long long s = seed * 2654435761ull + 88172645463325252ull;
  int first = 1;
  for (i = 0; i < n; i++) {
    for (j = 0; j < sizeof pl_bytes; j++) {
      s ^= s << 13; s ^= s >> 7; s ^= s << 17;
      unsigned r = (unsigned)(s >> 24) % 100;
      pl_bytes[j] = r < 25 ? 0 : r < 35 ? 0xff : r < 50 ? (unsigned char)(1 + (s >> 40) % 10) : (unsigned char)(s >> 48);
    }
    int fd[2], st = 0;
    if (pipe(fd)) return 2;
    int pid = fork();
    if (pid == 0) { close(fd[0]); pl_pfd = fd[1]; alarm(5); pl_pos = 0; _exit(100 + pl_compare()); }
    close(fd[1]);
    char c; long got = read(fd[0], &c, 1);
    close(fd[0]);
    waitpid(pid, &st, 0);
    int exited = (st & 0x7f) == 0, code = (st >> 8) & 0xff;
    if (exited && code >= 100 && code < 132) {
      int d = code - 100;
      if (d & 7) diff++; else if (d & 8) ptrmod++; else { ok++; continue; }
    } else if (got != 1) { skipped++; continue; }
    else newfail++;
    if (first) {
      first = 0; printf("first ");
      for (j = 0; j < sizeof pl_bytes; j++) printf("%02x", pl_bytes[j]);
      printf(" status %d\n", st); fflush(0);
    }
  }
  printf("runs %lu ok %lu diff %lu ptrmod %lu skipped %lu newfail %lu\n", n, ok, diff, ptrmod, skipped, newfail);
  return 0;
}
"""


# Object comparison: memcmp both natively and under CBMC, whose memcmp/memcpy models are loops: they get their own
# unwind bound (--unwindset in _cbmc), so a big object is compared whole instead of its first `unwind` bytes (the
# old harness: everything past them was cut, which made results vacuous). __CPROVER_array_equal was tried and is
# not used: through pointers it reported equal 2-D arrays, and equal local buffers written via memcpy, as different.
PL_SAME_DEF = """#define PL_SAME(a, b, n) (memcmp((a), (b), (n)) == 0)
#define PL_SNAPDECL(name, g) unsigned char name[sizeof(g)]"""


def _new_tu(text, rename, globs, recs):
    head = "".join(f"#define {n} pl_n_{n}\n" for n in sorted(rename))
    head += ("int memcmp(const void *, const void *, unsigned long); "
             "void *memcpy(void *, const void *, unsigned long);\n" + PL_SAME_DEF + "\n") if globs else ""
    tail = ""
    for g, t in globs:
        if _has_ptr(t, recs):
            tail += (f"static PL_SNAPDECL(pl_gs_{g}, {g});\n"
                     f"void pl_gsnap_{g}(void) {{ memcpy(&pl_gs_{g}, &{g}, sizeof {g}); }}\n"
                     f"int pl_gsame_{g}(void) {{ return PL_SAME(&pl_gs_{g}, &{g}, sizeof {g}); }}\n")
        else:
            # the original's final value is copied into a slot of this unit, so the comparison names both objects
            # directly (CBMC's array_equal through a void pointer is unreliable for multi-dimensional arrays)
            tail += (f"static PL_SNAPDECL(pl_os_{g}, {g});\n"
                     f"void *pl_oslot_{g}(void) {{ return &pl_os_{g}; }}\n"
                     f"int pl_geq_{g}(void) {{ return PL_SAME(&pl_os_{g}, &{g}, sizeof {g}); }}\n"
                     f"void pl_gset_{g}(const void *s) {{ memcpy(&{g}, s, sizeof {g}); }}\n")
    # witness that some execution reaches the comparison (asserted in the rewrite's unit, which is not turned into
    # assumptions): if it cannot fail, every execution was excluded or cut and an equivalence verdict would be vacuous
    tail += '#if !defined(PL_NATIVE) && !defined(PL_RANDOM)\nvoid pl_reach(void) { __CPROVER_assert(0, "pl_reach"); }\n#endif\n'
    return head + text + "\n" + tail


def check(old_path, new_path, func, flags=(), extra=(), unwind=8, timeout=120, escalate=True, entry_check=True,
          beyond_check=True):
    """escalate=False: use exactly `unwind` and the default pointer-buffer size (no retry with larger bounds)."""
    import time
    t0 = time.time()
    try:
        r = _check(old_path, new_path, func, list(flags), list(extra), unwind, timeout, escalate, entry_check, beyond_check)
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
    return a


CBMC_MEM = int(os.environ.get("PL_CBMC_MEM_GB", "3")) << 30


def run_group(cmd, timeout, mem=None, **kw):
    """subprocess.run in a new process group, killed as a whole on timeout: CBMC's z3 child would otherwise outlive
    a timed-out cbmc and keep eating CPU and memory. Optional address-space limit (inherited by children)."""
    import resource
    import signal

    def pre():
        if mem:
            resource.setrlimit(resource.RLIMIT_AS, (mem, mem))
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, start_new_session=True,
                         preexec_fn=pre, **kw)
    try:
        out, err = p.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)
        p.communicate()
        raise
    return subprocess.CompletedProcess(cmd, p.returncode, out, err)


def _cbmc(files, unwind, timeout, assertions, solver=()):
    # --no-self-loops-to-assumptions: by default CBMC turns `while (c) ;` into assume(!c)-like cuts, which would
    # silently exclude non-terminating executions instead of failing the unwinding assertion
    # --object-bits 12: whole programs + libmin exceed CBMC's default 256 objects ("too many addressed objects");
    # 12 bits for objects still leaves 52 offset bits.
    # library loops (memcpy/memcmp/memset models) iterate over byte counts fixed by sizeof: give them their own,
    # generous bound so the user-facing unwind bound applies to the analysed code only (cut library loops made
    # results vacuous; the pl_reach witness reports any remaining vacuity)
    lib = ",".join(f"{f}.{i}:1000000" for f in ("memcpy", "memcmp", "memset", "memmove", "__builtin_memcpy",
                                                 "__builtin_memset") for i in range(2))
    cmd = [CBMC, *files, "--error-label", "PL_ERR", "--unwind", str(unwind), "--unwindset", lib, "--json-ui", "--trace",
           "--no-self-loops-to-assumptions", "--object-bits", "12", *solver] \
        + (["--unwinding-assertions"] if assertions else [])
    try:
        p = run_group(cmd, timeout, mem=CBMC_MEM)
    except subprocess.TimeoutExpired:
        return None, "timeout"
    try:
        msgs = json.loads(p.stdout)
    except json.JSONDecodeError:
        if p.returncode < 0 or "bad_alloc" in p.stderr or "out of memory" in (p.stderr + p.stdout).lower():
            return None, f"out of memory ({CBMC_MEM >> 30} GB limit)"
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


def _decode(params, data, elems=PTR_ELEMS):
    """Readable counterexample for leading scalar integer / pointer-to-integer parameters (x86-64 sizes); hex for
    the rest."""
    out, pos = [], 0
    for name, t in params:
        b = re.sub(r"^(const|volatile)\s+", "", t)
        n = SIZES.get(b)
        pm = re.match(r"^(?:const\s+|volatile\s+)*(.*?)\s*\*\s*(const\s*)?$", t)
        if n is None and pm and SIZES.get(pm.group(1).strip()):
            m = SIZES[pm.group(1).strip()]
            sg = not pm.group(1).strip().startswith("unsigned")
            vals = [int.from_bytes(bytes(data[pos + k * m:pos + (k + 1) * m]), "little", signed=sg) for k in range(elems)]
            null = data[pos + elems * m] == 0
            out.append(f"{name or '?'}=NULL" if null else f"{name or '?'}={{{', '.join(map(str, vals))}}}")
            pos += elems * m + 1
            continue
        if n is None:
            out.append(f"bytes[{pos}:]={bytes(data[pos:]).hex()}")
            break
        v = int.from_bytes(bytes(data[pos:pos + n]), "little", signed=not b.startswith("unsigned") and b not in ("_Bool", "bool"))
        out.append(f"{name or '?'}={v}")
        pos += n
    return ", ".join(out)


# Attempts: (unwind, pointer buffer elements). The second one is used, within the remaining time, when the first is
# vacuous (no execution of the original reaches the comparison: e.g. a 16-iteration loop with unwind 8, or a 16-byte
# state behind a pointer modelled as 4 elements) or bounded at all (loops cut, or pointer buffers of 4 elements:
# inputs on which the original writes past a 4-element buffer are excluded as invalid accesses, which can leave only
# a trivial path compared, e.g. a function that always writes frac[6..9]). Its result replaces the first one only if
# it is not weaker (a timeout keeps the first result).
LADDER_UNWIND, LADDER_ELEMS = 33, 32


def _check(old_path, new_path, func, flags, extra, unwind, timeout, escalate=True, entry_check=True, beyond_check=True):
    import time
    t0 = time.time()
    _typedefs().clear()
    old_text, new_text = _flatten(old_path, flags), _flatten(new_path, flags)
    ao, an = _ast(old_text), _ast(new_text)
    ro, po, go, so, vo = _summary(ao, func)
    rn, pn, gn, sn, vn = _summary(an, func)
    if vo or vn:
        raise Unsupported("variadic function")
    po = [(n, _norestrict(t)) for n, t in po]
    pn = [(n, _norestrict(t)) for n, t in pn]
    _ADAPT.clear()
    _ENTRY["nondet"] = False
    _ADAPT.update(_adapt_signature(func, ro, po, rn, pn))
    if sorted(go) != sorted(gn):
        raise Unsupported("the two versions define different globals")
    recs = _records(ao)
    new_text = _unstatic(new_text, an, func)
    try:  # gcc view of the same sources for CBMC
        old_cb, new_cb = _flatten(old_path, flags, PP), _unstatic_text(_flatten(new_path, flags, PP), func)
    except Unsupported:
        old_cb, new_cb = old_text, new_text
    defs_n, _ = _defined_symbols(new_text, flags)
    _defined_symbols(old_text, flags)  # the original must compile too
    attempts = [(unwind, PTR_ELEMS)]
    if escalate and (LADDER_UNWIND, LADDER_ELEMS) != (unwind, PTR_ELEMS):
        attempts.append((max(unwind, LADDER_UNWIND), LADDER_ELEMS))
    res, retry = None, True
    for k, (uw, elems) in enumerate(attempts):
        left = timeout - (time.time() - t0)
        if k and (left < 20 or not retry):
            break
        r, vacuous = _attempt(func, old_text, new_text, old_cb, new_cb, defs_n, ro, po, go, so or sn, recs, extra, flags, uw, elems,
                              int(left))
        if res is None or vacuous is False and (r.verdict in ("proven", "bounded", "different") or res.verdict == "inconclusive"):
            res, res_bounds = r, (uw, elems)  # larger bounds: a bounded verdict covers strictly more executions
        # retry with larger bounds when the first result is vacuous or bounded (by loops or by pointer buffer size)
        retry = vacuous or (r.verdict == "bounded" and any(a.startswith("loops unwound") or "points to a buffer" in a
                                                            for a in r.assumptions))
    if res is not None and res.verdict == "bounded" and beyond_check:
        # bounded covers only executions within the bounds: look for a difference beyond them by running both natively
        from .differential import differential
        d = differential(old_path, new_path, func, flags, extra)
        sem = None
        if d and d[0] == "diff":
            from .differential import DIFF_ELEMS
            data = _encode(po, d[2], DIFF_ELEMS) if (d[1] == 0 or not (go or so or sn)) and not _ADAPT else None
            if data is None:
                sem = None
            else:
                with tempfile.TemporaryDirectory(prefix="pl_sem_") as std:
                    sem = _sem(old_cb, new_cb, old_text, defs_n, go, func, ro, po, recs, data, std, extra, DIFF_ELEMS)
            if sem is None or sem.status != "valid":
                why = (sem.detail if sem else "the input could not be re-executed under CBMC's model (a call sequence, "
                       "or parameter types the semantic check does not encode)")
                res.assumptions = res.assumptions + [f"beyond the bounds: native differential testing found a difference "
                                                     f"({d[3]} vs {d[4]}) whose validity under C semantics was not established: {why[:200]}"]
                d = ("unvalidated",)
        if d and d[0] == "diff":
            _, k, args, a, b = d
            res.assumptions = res.assumptions + ["semantic check: " + sem.detail]
            when = "on the first call" if k == 0 else f"on call {k + 1} of a sequence run in lockstep"
            return CbmcResult(func, "different", note=f"equivalent within the bounds ({'; '.join(res.assumptions)[:160]}); "
                              f"native differential testing found a difference beyond them, {when}: old={a}, new={b}",
                              counterexample=", ".join(f"{n}={v}" for n, v in args.items()) or "(no inputs)",
                              assumptions=res.assumptions)
        if d and d[0] == "same":
            res.assumptions = res.assumptions + [f"beyond the bounds: no difference in {d[1]} native lockstep calls on "
                                                 "boundary and pseudo-random inputs (evidence, not proof)"]
    free = [g for g, t in go if not _has_ptr(t, recs) and _entry_free(t)]
    left = timeout - (time.time() - t0)
    if free and res is not None and res.verdict in ("proven", "bounded") and entry_check and left >= 20:
        # the result holds from the program's initial globals; check it from arbitrary entry values too
        _ENTRY["nondet"] = True
        try:
            r2, vac2 = _attempt(func, old_text, new_text, old_cb, new_cb, defs_n, ro, po, go, so or sn, recs, extra, flags,
                                *res_bounds, int(min(left, ENTRY_TIMEOUT)))
        except Unsupported:
            r2, vac2 = None, True
        finally:
            _ENTRY["nondet"] = False
        checked = r2 is not None and not vac2 and r2.verdict == res.verdict
        if checked:
            res = r2  # same verdict for every entry state: the stronger statement
        elif r2 is not None and r2.verdict == "different":
            res.note = ((res.note + "; ") if res.note else "") + (
                "holds only from the program's initial globals: with other entry values of "
                f"{', '.join(free[:6])} the versions differ ({r2.note}; {r2.counterexample or 'see entry values'})")
            res.entry_counterexample = r2.counterexample
        if r2 is not None and r2.verdict == "different":
            res.note = res.note.replace("; see entry values)", ")")
        elif not checked:
            res.assumptions = res.assumptions + [f"not checked from arbitrary entry values of globals ({(r2.verdict + ': ' + r2.note[:80]) if r2 else 'error'})"]
    elif free and res is not None and res.verdict in ("proven", "bounded") and entry_check:
        res.assumptions = res.assumptions + ["not checked from arbitrary entry values of globals (time budget used)"]
    outs = sorted(_output_calls(ao, func) | _output_calls(an, func))
    if outs and res is not None and res.verdict in ("proven", "bounded"):
        # output is not compared: "proven" would state more than was shown
        res.note = (f"was {res.verdict} for return value, memory and globals, but the function writes output "
                    f"({', '.join(outs[:4])}), which is not compared")
        res.verdict = "inconclusive"
    if res is not None:
        res.bounds = list(res_bounds)
    return res


def _attempt(func, old_text, new_text, old_cb, new_cb, defs_n, ro, po, go, statics, recs, extra, flags, unwind, elems, timeout):
    """One CBMC run. Returns (result, vacuous)."""
    harness, assume, nexpr = _harness(func, ro, po, go, recs, elems=elems)
    if statics:
        assume.append("static locals start at their initial values (first call); their final values are not compared")
    if go and _ENTRY["nondet"]:
        assume.append("mutable non-pointer globals start at arbitrary values, the same in both versions (const and "
                      "pointer-valued globals at their initial values); their final values are compared")
    elif go:
        assume.append("globals start at their initial values; their final values are compared")
    gptr = [g for g, t in go if _has_ptr(t, recs)]
    if gptr:
        assume.append("pointer-valued globals must be left unchanged by both versions: " + ", ".join(gptr)[:200])
    if extra:
        assume.append("shared sources: invalid memory accesses and divisions by zero inside them are excluded for both "
                      "versions, and their state is not reset between the two calls")
    with tempfile.TemporaryDirectory(prefix="pl_cbmc_") as td:
        fo, fn = os.path.join(td, "old.c"), os.path.join(td, "new.c")
        open(fo, "w").write("#define main pl_old_main\n" + old_cb + "\n" + harness)
        open(fn, "w").write(_new_tu(new_cb, defs_n, go, recs))
        files = [_link(fo, fn, extra, td)]
        # SAT backend first (fast on control-heavy code); Z3 on timeout (wide multiplication, where SAT stalls)
        msgs, err = _cbmc(files, unwind, max(10, timeout // 3), True)
        if err == "timeout" and shutil.which("z3"):
            msgs, err = _cbmc(files, unwind, max(10, timeout - max(10, timeout // 3)), True, ("--z3",))
        if err:
            v = "inconclusive" if err == "timeout" or err.startswith("out of memory") else "unsupported"
            return CbmcResult(func, v, note=err, assumptions=assume), False
        props, errs, nobody = _status(msgs)
        if errs and not props:  # resource exhaustion is not a language limit: no verdict, but not "unsupported"
            v = "inconclusive" if "out of memory" in errs[-1].lower() else "unsupported"
            return CbmcResult(func, v, note="cbmc: " + errs[-1][:160], assumptions=assume), False
        nobody -= {"__CPROVER_assert"}
        eq = next((v for k, v in props.items() if "error_label" in k), None)
        reach = next((v[0] for k, v in props.items() if k.startswith("pl_reach.")), None)
        if eq is None:
            return CbmcResult(func, "inconclusive", note="no equivalence property in CBMC output", assumptions=assume), False
        assume.append("inputs on which the original performs an invalid memory access or division by zero are excluded")
        ub_new = [(k, v) for k, v in props.items() if v[0] == "FAILURE" and k.startswith("pl_n_")
                  and any(w in k for w in ("pointer", "bounds", "division", "array"))]
        ub_hit = ub_new[0][0] if ub_new else None  # CBMC: the rewrite can fail a memory-safety check
        if eq[0] == "SUCCESS" and ub_new:
            eq = ("FAILURE", ub_new[0][1][1])
            assume.append(f"new version: {ub_new[0][0]} can fail")
        cut = sorted({k.split(".")[0] for k, (s, _) in props.items()
                      if ("unwind" in k or "recursion" in k) and s != "SUCCESS"})
        if eq[0] == "SUCCESS":
            if nobody:
                return CbmcResult(func, "unsupported", note="calls functions without a body: " + ", ".join(sorted(nobody))[:160],
                                  assumptions=assume), False
            if reach != "FAILURE":
                why = []
                if "pl_halt" in cut:
                    why.append("the original always terminates the program (exit/abort/assert)")
                if [c for c in cut if c != "pl_halt"]:
                    why.append(f"loops need more than {unwind} unwindings")
                if any("buffer" in a for a in assume):
                    why.append(f"pointer inputs need more than {elems} elements")
                return CbmcResult(func, "inconclusive", note="vacuous: no execution of the original reaches the comparison "
                                  f"within the modelled inputs and bounds ({'; '.join(why) or 'every input excluded'})",
                                  assumptions=assume), True
            if not cut:
                return CbmcResult(func, "bounded" if any("buffer" in a for a in assume) else "proven",
                                  assumptions=assume), False
            if "pl_halt" in cut:
                # some inputs make the original terminate before the comparison: those inputs are not covered
                return CbmcResult(func, "inconclusive", note="no difference found, but on some inputs the original "
                                  "terminates the program (exit/abort/assert) before outputs can be compared",
                                  assumptions=assume), False
            loops = [c for c in cut if c != "pl_halt"]
            if loops:
                assume.append(f"loops unwound at most {unwind} times (in {', '.join(loops)[:160]})")
            return CbmcResult(func, "bounded", assumptions=assume), False
        if eq[0] != "FAILURE":
            return CbmcResult(func, "inconclusive", note=f"equivalence property {eq[0]}", assumptions=assume), False
        # counterexample: replay natively
        # size probe in the clang view (the gcc-preprocessed view CBMC reads may carry gcc-only attributes)
        hz, _, _ = _harness(func, ro, po, go, recs, native_bytes=None, elems=elems)
        fzo, fzn = os.path.join(td, "old_sz.c"), os.path.join(td, "new_sz.c")
        open(fzo, "w").write("#define main pl_old_main\n" + old_text + "\n" + hz)
        open(fzn, "w").write(_new_tu(new_text, defs_n, go, recs))
        nbytes = _native_size(fzo, fzn, td, nexpr)
        data = _bytes_from_trace(eq[1], nbytes) if nbytes is not None else None
        entry = [(f"entry {g}", t) for g, t in go if not _has_ptr(t, recs) and _entry_free(t)] if _ENTRY["nondet"] else []
        cex = None if data is None else _decode(po + entry, data, elems)
        if data is None:
            return CbmcResult(func, "inconclusive", note="counterexample could not be replayed natively",
                              assumptions=assume), False
        diff = _native_run(old_text, new_text, defs_n, go, func, ro, po, recs, data, td, extra, flags, elems=elems)
        def R(v, note):
            if v == "different":
                sem = _sem(old_cb, new_cb, old_text, defs_n, go, func, ro, po, recs, data, td, extra, elems,
                           native_diff=diff if isinstance(diff, int) else None)
                if sem.status == "invalid":
                    v, note = "inconclusive", f"native difference ({note}), but {sem.detail}"
                elif sem.status != "valid":
                    v, note = "inconclusive", f"native difference ({note}), but its validity under C semantics was not established: {sem.detail}"
                else:
                    assume.append("semantic check: " + sem.detail + "; " + __import__("mcdc.semcheck", fromlist=["x"]).UNCHECKED)
            return CbmcResult(func, v, note=note, counterexample=cex, assumptions=assume), False
        if diff is None:
            return R("inconclusive", "native replay did not build")
        if diff == "timeout":
            return R("inconclusive", "native replay timed out")
        if diff == "crash-new" and ub_hit:
            return R("different", f"the rewrite crashes natively on an input the original handles ({ub_hit})")
        if diff in ("crash-new", "crash-old"):
            who = "the rewrite" if diff == "crash-new" else "the original"
            return R("inconclusive", f"counterexample input crashes {who} natively (undefined behaviour, e.g. NULL or "
                     "out-of-bounds access, or a CBMC/native semantics gap)")
        if isinstance(diff, int) and diff & 23 and _old_ub(old_text, new_text, defs_n, go, func, ro, po, recs, data, td,
                                                              extra, elems):
            # CBMC wraps signed overflow; in C it is undefined, so nothing can be "preserved" on this input
            return R("inconclusive", "the versions differ only on an input where the original has undefined behaviour "
                     "(signed integer overflow or out-of-range shift, detected natively with UBSan)")
        if diff & 16:
            return R("different", "the rewrite terminates the program (exit/abort) where the original returns")
        if diff & 7:
            what = [w for b, w in ((1, "return value"), (2, "pointer outputs"), (4, "globals")) if diff & b]
            return R("different", "differs in " + ", ".join(what))
        if diff & 8:
            return R("inconclusive", "a pointer-valued global is modified (not comparable across versions)")
        note = "CBMC counterexample not reproduced natively"
        if nobody:
            note += " (calls functions without a body: " + ", ".join(sorted(nobody))[:120] + ")"
        return R("inconclusive", note)


def _native_size(fo, fn, td, nexpr):
    """Total input bytes: compile a probe that prints the size expression in the old TU's type context."""
    probe = os.path.join(td, "probe.c")
    src = open(fo).read()
    i = src.rfind("int main(void) {")  # the harness main (the program's own main may be spelled the same way)
    src = src[:i] + "int pl_unused_main(void) {" + src[i + len("int main(void) {"):]
    open(probe, "w").write(src + f'\nint main(void){{ printf("%lu\\n", (unsigned long)({nexpr})); return 0; }}\n')
    exe = os.path.join(td, "probe")
    r = subprocess.run([CLANG, "-w", "-std=gnu11", *LENIENT, "-DPL_NATIVE", "-D__CPROVER_assert(a,b)=0", probe, fn, "-o", exe,
                        "-Wl,--unresolved-symbols=ignore-all", "-no-pie", "-lm"], capture_output=True, text=True)
    if r.returncode:
        return None
    try:
        return int(sandbox.run([exe], capture_output=True, text=True, timeout=10).stdout.strip())
    except (ValueError, subprocess.SubprocessError):
        return None


def _native_build(old_text, new_text, defs_n, globs, func, ret, params, recs, td, extra, mode, data=None, cflags=(),
                  elems=PTR_ELEMS):
    harness, _, _ = _harness(func, ret, params, globs, recs, native_bytes=data, elems=elems)
    fo, fn = os.path.join(td, f"old_{mode}.c"), os.path.join(td, f"new_{mode}.c")
    open(fo, "w").write("#define main pl_old_main\n" + old_text + "\n" + harness)
    open(fn, "w").write(_new_tu(new_text, defs_n, globs, recs))
    exe = os.path.join(td, mode)
    r = subprocess.run([CLANG, "-w", "-std=gnu11", *LENIENT, "-O0", f"-DPL_{mode.upper()}", *cflags, fo, fn, *extra, "-o", exe,
                        "-lm", "-no-pie", "-Wl,--unresolved-symbols=ignore-all"], capture_output=True, text=True)
    return None if r.returncode else exe


def _native_run(old_text, new_text, defs_n, globs, func, ret, params, recs, data, td, extra, flags, elems=PTR_ELEMS):
    """Difference bits of the native replay, or 'crash-old' (the original did not return), 'crash-new' (the rewrite
    crashed after the original returned), 'timeout', None (did not build)."""
    exe = _native_build(old_text, new_text, defs_n, globs, func, ret, params, recs, td, extra, "native", data, elems=elems)
    if exe is None:
        return None
    try:
        out = sandbox.run([exe], capture_output=True, text=True, timeout=10)
    except subprocess.TimeoutExpired:
        return "timeout"
    except subprocess.SubprocessError:
        return None
    lines = out.stdout.strip().splitlines()
    phase = "pl_phase1" in lines
    if out.returncode == 0 and phase and lines and re.fullmatch(r"-?\d+", lines[-1]):
        return int(lines[-1])
    if not phase:
        return "crash-old"
    if out.returncode >= 0:  # normal process exit after the original returned: the rewrite called exit()
        return 16
    return "crash-new"


def _sem(old_cb, new_cb, old_text, defs_n, globs, func, ret, params, recs, data, td, extra, elems, native_diff=None, timeout=None):
    """Re-execute the concrete counterexample under CBMC's model of C with every undefined-behaviour check (see
    semcheck.py). Returns a SemResult."""
    from . import semcheck
    from pycparser import c_ast
    harness, _, _ = _harness(func, ret, params, globs, recs, native_bytes=data, elems=elems)
    fo, fn = os.path.join(td, "sem_old.c"), os.path.join(td, "sem_new.c")
    open(fo, "w").write("#define main pl_old_main\n" + old_cb + "\n" + harness)
    open(fn, "w").write(_new_tu(new_cb, defs_n, globs, recs))
    try:
        user = {e.decl.name for e in _ast(old_text).ext if isinstance(e, c_ast.FuncDef)}
    except Exception:  # noqa: BLE001
        user = {func}
    # libmin_* stands in for the C library (as in the benchmark): treated like libc, not as the original's own code
    user = {("pl_old_main" if u == "main" else u) for u in user if not u.startswith("libmin_")}
    return semcheck.run(fo, fn, list(extra), user, td, native_diff=native_diff, timeout=timeout or semcheck.TIMEOUT)


def _encode(params, args, elems):
    """Inverse of _decode for integer / pointer-to-integer parameters: harness input bytes from argument values
    (ints, or lists of ints for buffers, which are never NULL here). None if a parameter type is not handled."""
    out = bytearray()
    for name, t in params:
        b = re.sub(r"^(const|volatile)\s+", "", t)
        n = SIZES.get(b)
        pm = re.match(r"^(?:const\s+|volatile\s+)*(.*?)\s*\*\s*(const\s*)?$", t)
        v = args.get(name)
        if n is None and pm and SIZES.get(pm.group(1).strip()):
            m = SIZES[pm.group(1).strip()]
            null = v is None or (isinstance(v, str) and v.strip() == "NULL")
            vals = [] if null else [int(x) for x in re.findall(r"-?\d+", v)] if isinstance(v, str) else list(v)
            vals = (vals + [0] * elems)[:elems]
            for x in vals:
                out += (x & ((1 << (8 * m)) - 1)).to_bytes(m, "little")
            out.append(0 if null else 1)
        elif n is not None and v is not None:
            out += (int(v) & ((1 << (8 * n)) - 1)).to_bytes(n, "little")
        else:
            return None
    return list(out)


def validate(old_path, new_path, func, args, flags=(), extra=(), elems=None, call_index=0, raw=None, timeout=None):
    """Semantic validity (semcheck.py) of a difference found by another backend, given its argument values (ints, or
    int lists for buffers). Returns a SemResult; status 'unknown' when the signature or input cannot be encoded."""
    from . import semcheck
    from .differential import DIFF_ELEMS
    elems = elems or DIFF_ELEMS
    try:
        _typedefs().clear()
        old_text, new_text = _flatten(old_path, list(flags)), _flatten(new_path, list(flags))
        ao, an = _ast(old_text), _ast(new_text)
        ro, po, go, so, vo = _summary(ao, func)
        rn, pn, gn, sn, vn = _summary(an, func)
        po = [(n, _norestrict(t)) for n, t in po]
        pn = [(n, _norestrict(t)) for n, t in pn]
        _ADAPT.clear()
        _ENTRY["nondet"] = False
        if vo or vn or sorted(go) != sorted(gn) or _adapt_signature(func, ro, po, rn, pn):
            return semcheck.SemResult("unknown", "semantic check: signature not encodable")
        if call_index and (go or so or sn):
            return semcheck.SemResult("unknown", f"the difference appears on call {call_index + 1} of a sequence of a "
                                      "stateful function; sequences are not re-executed by the semantic check")
        recs = _records(ao)
        new_text = _unstatic(new_text, an, func)
        try:
            old_cb, new_cb = _flatten(old_path, list(flags), PP), _unstatic_text(_flatten(new_path, list(flags), PP), func)
        except Unsupported:
            old_cb, new_cb = old_text, new_text
        defs_n, _ = _defined_symbols(new_text, list(flags))
        data = list(raw) if raw is not None else _encode(po, {k: v for k, v in args.items()}, elems)
        if data is None:
            return semcheck.SemResult("unknown", "semantic check: input not encodable")
        with tempfile.TemporaryDirectory(prefix="pl_sem_") as td:
            return _sem(old_cb, new_cb, old_text, defs_n, go, func, ro, po, recs, data, td, list(extra), elems,
                        timeout=timeout)
    except Unsupported as e:
        return semcheck.SemResult("unknown", f"semantic check: {str(e)[:120]}")


def _old_ub(old_text, new_text, defs_n, globs, func, ret, params, recs, data, td, extra, elems=PTR_ELEMS):
    """True if, natively on the counterexample input, the ORIGINAL's own code (not the harness, not libmin/library
    code, not the rewrite) overflows a signed integer or shifts out of range before it returns. UBSan in trap mode:
    the process stops with SIGILL at the first such operation, before the harness prints its phase marker."""
    ign = os.path.join(td, "ubsan_ignore.txt")
    # harness and library helpers are pl_* / libmin_*; the rewrite is renamed pl_n_* (also ignored)
    open(ign, "w").write("fun:pl_*\nfun:libmin_*\nfun:main\n")
    exe = _native_build(old_text, new_text, defs_n, globs, func, ret, params, recs, td, extra, "ubcheck", data,
                        cflags=("-DPL_NATIVE", "-fsanitize=signed-integer-overflow,shift",
                                "-fsanitize-trap=signed-integer-overflow,shift",
                                f"-fsanitize-ignorelist={ign}"), elems=elems)
    if exe is None:
        return False
    try:
        out = sandbox.run([exe], capture_output=True, text=True, timeout=10)
    except subprocess.SubprocessError:
        return False
    return out.returncode == -4 and "pl_phase1" not in out.stdout  # SIGILL from a trap, inside the original


def coverage(old_path, new_path, func, flags=(), extra=(), unwind=8, elems=PTR_ELEMS, timeout=120):
    """Anti-vacuity evidence for an equivalence verdict: which parts of a function the comparison can reach on
    executions where the ORIGINAL returned normally. Builds the same harness goto program as an equivalence attempt
    with these bounds (original's memory-safety checks turned into assumptions, entry state = initial globals, pointer
    buffers of `elems` elements, loops unwound `unwind` times without unwinding assertions) and runs
    `cbmc --cover location`, counting only the location goals of the NEW version's function. The new version is
    called after the original has returned, so every assumption made during the original's call (inputs with
    undefined behaviour excluded) already constrains those goals; CBMC checks a cover goal against the assumptions
    met before it, which is why goals inside the original itself would be reported reachable on executions that the
    harness later excludes. Call it with the original as BOTH versions to get the original's coverage.
    Returns {"goals", "covered", "uncovered": [source lines], "error"} (goals/covered count source lines of the new
    version's function); error is set when no answer was obtained."""
    _typedefs().clear()
    flags, extra = list(flags), list(extra)
    try:
        old_text, new_text = _flatten(old_path, flags), _flatten(new_path, flags)
        ao, an = _ast(old_text), _ast(new_text)
        ro, po, go, so, vo = _summary(ao, func)
        rn, pn, gn, sn, vn = _summary(an, func)
        if vo or vn:
            raise Unsupported("variadic function")
        po = [(n, _norestrict(t)) for n, t in po]
        pn = [(n, _norestrict(t)) for n, t in pn]
        _ADAPT.clear()
        _ENTRY["nondet"] = False
        _ADAPT.update(_adapt_signature(func, ro, po, rn, pn))
        if sorted(go) != sorted(gn):
            raise Unsupported("the two versions define different globals")
        recs = _records(ao)
        new_text = _unstatic(new_text, an, func)
        try:
            old_cb, new_cb = _flatten(old_path, flags, PP), _unstatic_text(_flatten(new_path, flags, PP), func)
        except Unsupported:
            old_cb, new_cb = old_text, new_text
        defs_n, _ = _defined_symbols(new_text, flags)
        harness, _, _ = _harness(func, ro, po, go, recs, elems=elems)
        # drop the output comparisons: their "difference" locations are cover goals too, and proving those
        # unreachable is the full equivalence problem (minutes for a multiplication); they are not counted anyway
        harness = re.sub(r"if \(.*\) pl_diff \|= (\d+);", r"if (0) pl_diff |= \1;", harness)
        with tempfile.TemporaryDirectory(prefix="pl_cover_") as td:
            fo, fn = os.path.join(td, "old.c"), os.path.join(td, "new.c")
            open(fo, "w").write("#define main pl_old_main\n" + old_cb + "\n" + harness)
            open(fn, "w").write(_new_tu(new_cb, defs_n, go, recs))
            gb = _link(fo, fn, extra, td)
            lib = ",".join(f"{f}.{i}:1000000" for f in ("memcpy", "memcmp", "memset", "memmove", "__builtin_memcpy",
                                                         "__builtin_memset") for i in range(2))
            cmd = [CBMC, gb, "--cover", "location", "--unwind", str(unwind), "--unwindset", lib, "--json-ui",
                   "--no-self-loops-to-assumptions", "--object-bits", "12"]
            src_lines = open(fn).read().splitlines()
            try:
                p = run_group(cmd, timeout, mem=CBMC_MEM)
            except subprocess.TimeoutExpired:
                return {"goals": None, "covered": None, "uncovered": [], "error": "timeout"}
    except Unsupported as e:
        return {"goals": None, "covered": None, "uncovered": [], "error": str(e)[:200]}
    try:
        msgs = json.loads(p.stdout)
    except json.JSONDecodeError:
        return {"goals": None, "covered": None, "uncovered": [], "error": "cbmc: " + ((p.stderr or p.stdout).strip().splitlines() or ["no output"])[-1][:160]}
    goals = [g for m in msgs if isinstance(m, dict) for g in (m.get("goals") or [])]
    mine = [g for g in goals if (g.get("sourceLocation") or {}).get("function") == f"pl_n_{func}"
            and os.path.basename((g.get("sourceLocation") or {}).get("file", "")) == "new.c"]
    if not mine:
        return {"goals": 0, "covered": 0, "uncovered": [], "error": "no coverage goals in the function"}
    # per source line: goto conversion leaves statically dead jumps (e.g. the "goto end-of-else" after a `return` in
    # an if-branch) whose location goals can never be covered; they share the line of the reachable statement, so a
    # line counts as uncovered only when none of its goals is covered
    by_line = {}
    for g in mine:
        ln = int((g.get("sourceLocation") or {}).get("line", 0))
        by_line[ln] = by_line.get(ln, False) or g.get("status") == "satisfied"
    nums = sorted(ln for ln, cov in by_line.items() if not cov)
    lines = [src_lines[i - 1].strip()[:120] if 0 < i <= len(src_lines) else f"line {i}" for i in nums]
    return {"goals": len(by_line), "covered": len(by_line) - len(nums), "uncovered": lines, "error": None}


def random_compare(old_path, new_path, func, flags=(), extra=(), n=10000, seed=0, timeout=900, elems=PTR_ELEMS):
    """Native random differential test of the same harness (evidence, not a proof): n biased random inputs, each run
    in a forked child of one sandboxed process (fresh globals per input). Inputs on which the original does not return
    normally are skipped. Built with -fwrapv (CBMC's overflow semantics) and -fsanitize=bounds (out-of-bounds array
    indexing traps instead of reading the other version's memory).
    elems: pointer-parameter buffer length. With the default (4, CBMC's first bound), a function that accesses more
    elements than that through a pointer parameter reads and writes past its buffer into the other version's buffer
    (not trapped: -fsanitize=bounds only checks array indexing), which shows up as differences between identical
    versions; pass a length at least as large as the function's accesses (e.g. 256) for a meaningful result."""
    _typedefs().clear()
    flags, extra = list(flags), list(extra)
    old_text, new_text = _flatten(old_path, flags), _flatten(new_path, flags)
    ao = _ast(old_text)
    ro, po, go, _, _ = _summary(ao, func)
    an = _ast(new_text)
    rn, pn, _, _, _ = _summary(an, func)
    po = [(n, _norestrict(t)) for n, t in po]
    _ADAPT.clear()
    _ADAPT.update(_adapt_signature(func, ro, po, rn, [(n, _norestrict(t)) for n, t in pn]))
    recs = _records(ao)
    new_text = _unstatic(new_text, an, func)
    defs_n, _ = _defined_symbols(new_text, flags)
    with tempfile.TemporaryDirectory(prefix="pl_rand_") as td:
        exe = _native_build(old_text, new_text, defs_n, go, func, ro, po, recs, td, extra, "random",
                            cflags=("-fwrapv", "-fsanitize=bounds", "-fsanitize-trap=bounds"), elems=elems)
        if exe is None:
            return {"error": "random harness did not build"}
        try:
            out = sandbox.run([exe, str(n), str(seed)], capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            return {"error": "timeout"}
    res = {"error": None, "first": None}
    for ln in out.stdout.splitlines():
        if ln.startswith("runs "):
            w = ln.split()
            res.update({w[i]: int(w[i + 1]) for i in range(0, len(w) - 1, 2)})
        elif ln.startswith("first "):
            res["first"] = ln[6:]
    if "runs" not in res:
        res["error"] = f"no summary (exit {out.returncode})"
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("old")
    ap.add_argument("new")
    ap.add_argument("func")
    ap.add_argument("-I", dest="inc", action="append", default=[])
    ap.add_argument("-D", dest="defs", action="append", default=[])
    ap.add_argument("--extra", action="append", default=[], help="shared source linked once for both versions")
    ap.add_argument("--unwind", type=int, default=8)
    ap.add_argument("-f", dest="flag", action="append", default=[], help="other preprocessor flag (repeatable)")
    ap.add_argument("--timeout", type=int, default=None, help="seconds (default 120; --random: 900)")
    ap.add_argument("--random", type=int, help="instead of checking: native random differential test with N inputs")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--elems", type=int, default=PTR_ELEMS, help="pointer buffer length for --random / --coverage")
    ap.add_argument("--coverage", action="store_true", help="instead of checking: location coverage of the original "
                    "function under the harness assumptions (anti-vacuity evidence)")
    a = ap.parse_args(argv)
    flags = [f"-I{i}" for i in a.inc] + [f"-D{d}" for d in a.defs] + a.flag
    if a.random:
        print(json.dumps(random_compare(a.old, a.new, a.func, flags, a.extra, a.random, a.seed,
                                          timeout=a.timeout or 900, elems=a.elems), indent=1))
        return
    if a.coverage:
        print(json.dumps(coverage(a.old, a.new, a.func, flags, a.extra, a.unwind, a.elems, a.timeout or 120), indent=1))
        return
    print(json.dumps(asdict(check(a.old, a.new, a.func, flags, a.extra, a.unwind, a.timeout or 120)), indent=1))


if __name__ == "__main__":
    main()
