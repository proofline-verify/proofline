"""H8 external benchmark: run the equivalence checker on public LLM-written C rewrites paired with the original C.

Dataset adapter (v0): SK2Decompile's published BringUpBench inference results (LLM4Decompile repo, MIT) --
each record pairs an original C function from Bringup-Bench (Apache-2.0) with the C function an LLM
decompiler wrote for it from the compiled binary (`infer-out-model2` = final SK2Decompile output,
`infer-out-model1` = its skeleton phase). Bringup-Bench ships a test per program (run the binary, diff stdout
against the reference `.out`), which is the "provided test" for every function of that program.

Per pair:
  1. locate the original function text in the Bringup-Bench file (exact, else whitespace-insensitive match);
  2. build two translation units: the original file, and the file with that function replaced by the rewrite;
     preprocess both with clang (-nostdinc + stub headers, so only project code remains), parse with pycparser,
     and emit a minimal TU per side (typedefs + struct/union/enum tags + the function);
  3. run `python -m mcdc.equiv` on the two minimal TUs (subprocess, timeout);
  4. build the program with the replaced file (gcc as upstream, no make, no repo scripts) and run its provided test.

The downloaded data is treated as untrusted: nothing from it is executed except C compiled here by clang
(libmin programs with no arguments, timeout, temporary directory). No dataset script is run.

Hybrid backend (`--backend cbmc|both`, see mcdc/cbmc_equiv.py): CBMC reasons over the FULL program file, not a minimal
TU. Each version = the program's own files (the original, or the file with the rewrite swapped in, plus the program's
other unchanged files) + the libmin sources it references (closure over symbols, flattened with the same flags)
+ PL_LIBTARG (a stand-in for target/libtarg.c: stdout goes into a per-version buffer, exit goes through the harness,
heap = malloc). libmin is part of each version rather than a shared `extra`: then the program's output and library
state (rand seed, strtok position, ...) are compared like any other global, each version starts from fresh library
state, and memory-safety checks inside the rewrite's copy of libmin stay assertions. CBMC runs in a subprocess
(`python -m mcdc.cbmc_equiv`) with a timeout; native replays and random tests go through mcdc.sandbox.

usage:
  python3 -m mcdc.equiv_external --infer-dir DIR --bench-root DIR [--levels O0 O1 O2 O3] [--models model2]
         [--backend proofline|cbmc|both] [--jobs N] [--offset N] [--limit N] [--no-tests]
         [--md out/equiv_external.md] [--json out/equiv_external.json]
  python3 -m mcdc.equiv_external --rerender a.json [b.json ...] [--md ..] [--json ..]   (merge chunks, re-summarise)
  python3 -m mcdc.equiv_external --rerender r.json --spot-check 20 --infer-dir DIR --bench-root DIR --json r.json
         (native random differential test, 10,000 inputs, on 20 random CBMC-`proven` pairs)
"""
from __future__ import annotations

import argparse
import collections
import concurrent.futures as cf
import glob
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time

from pycparser import c_ast, c_parser
from pycparser.c_generator import CGenerator

from . import sandbox
from .cbmc_equiv import run_group
from .symexec import PRELUDE, TYPE_INFO

CLANG = os.environ.get("CLANG", "clang")
# Bringup-Bench's libtarg.h is gcc-specific (`signed __SIZE_TYPE__`), and its Makefile builds with gcc: tests use gcc.
TEST_CC = os.environ.get("TEST_CC", "gcc")
HERE = os.path.dirname(os.path.abspath(__file__))
PRODUCT = os.path.dirname(HERE)

# Stub system headers: after preprocessing only project code remains (pycparser cannot parse glibc headers).
STUB_HEADERS = {
    "stdbool.h": "#define bool _Bool\n#define true 1\n#define false 0\n",
    "stdint.h": "", "stddef.h": "#define NULL ((void*)0)\n", "stdarg.h": "", "limits.h": "", "stdio.h": "",
    "stdlib.h": "", "string.h": "", "math.h": "", "ctype.h": "", "assert.h": "#define assert(x) ((void)0)\n",
    "inttypes.h": "", "float.h": "", "time.h": "", "unistd.h": "",
}
# Typedefs the stubbed headers would have provided. Spelled exactly as glibc/x86-64 does, so the emitted TU also
# compiles natively next to `-include stdint.h` (identical typedef redefinition is legal C11).
TU_PRELUDE = ("typedef long int64_t; typedef unsigned long uint64_t; typedef unsigned long size_t; "
              "typedef long intptr_t; typedef unsigned long uintptr_t; typedef long ptrdiff_t;")
# For pycparser only (never emitted): names used by declarations we drop (prototypes, externs).
PARSE_ONLY = "typedef void *va_list; typedef long ssize_t; typedef void *FILE;"
PRELUDE_NAMES = set(re.findall(r"(\w+)\s*;", PRELUDE + TU_PRELUDE + PARSE_ONLY))
GNU_DEFS = ["-D__attribute__(x)=", "-D__restrict=", "-D__restrict__=", "-D__inline=inline", "-D__inline__=inline",
            "-D__extension__=", "-D__asm__(x)=", "-Dasm(x)=", "-D__volatile__=volatile", "-D__const=const",
            "-D__signed__=signed"]


# ---------------------------------------------------------------- dataset ----------------------------------------
def load_pairs(infer_dir, levels, models):
    pairs = []
    for lv in levels:
        path = os.path.join(infer_dir, f"merged.{lv}.func_map.infer.jsonl")
        with open(path) as fh:
            for i, line in enumerate(fh):
                r = json.loads(line)
                for m in models:
                    pairs.append({"id": f"{lv}/{m}/{i}", "level": lv, "model": m, "path": r["source"]["path"],
                                  "func": r["source"]["function_name"], "orig": r["source"]["content"],
                                  "new": r.get(f"infer-out-{m}") or ""})
    return pairs


def find_function(text, content):
    """Span of `content` in `text`: exact, else whitespace-insensitive. None if not found."""
    i = text.find(content)
    if i >= 0:
        return i, i + len(content)
    toks = content.split()
    if not toks:
        return None
    m = re.search(r"\s+".join(re.escape(t) for t in toks), text)
    return (m.start(), m.end()) if m else None


def strip_fences(s):
    m = re.search(r"```(?:c|C|cpp)?\n(.*?)```", s, re.S)
    return m.group(1) if m else s


# ---------------------------------------------------------------- TU construction --------------------------------
def write_stubs(d):
    os.makedirs(d, exist_ok=True)
    for n, body in STUB_HEADERS.items():
        with open(os.path.join(d, n), "w") as fh:
            fh.write(body)


def preprocess(src_text, prog_dir, bench_root, stub_dir, extra=()):
    with tempfile.NamedTemporaryFile("w", suffix=".c", delete=False) as fh:
        fh.write(src_text)
        tmp = fh.name
    try:
        r = subprocess.run([CLANG, "-E", "-P", "-nostdinc", "-I", stub_dir, "-I", prog_dir,
                            "-I", os.path.join(bench_root, "common"), "-I", os.path.join(bench_root, "target"),
                            "-DTARGET_HOST", *GNU_DEFS, *extra, tmp], capture_output=True, text=True, timeout=60)
    finally:
        os.unlink(tmp)
    if r.returncode != 0:
        raise RuntimeError("preprocess failed: " + r.stderr.strip().splitlines()[0][:200] if r.stderr.strip() else "preprocess failed")
    return r.stdout


def _typedef_map(ast):
    m = {}
    for e in ast.ext:
        if isinstance(e, c_ast.Typedef) and isinstance(e.type, c_ast.TypeDecl) and isinstance(e.type.type, c_ast.IdentifierType):
            m[e.name] = " ".join(e.type.type.names)
    for ln in PRELUDE.split(";"):
        w = ln.split()
        if len(w) >= 3 and w[0] == "typedef":
            m[w[-1]] = " ".join(w[1:-1])
    return m


def scalar_info(t, tdm):
    """(bits, signed) of a scalar parameter type node, else None."""
    if not (isinstance(t, c_ast.TypeDecl) and isinstance(t.type, c_ast.IdentifierType)):
        return None
    n = " ".join(t.type.names)
    seen = set()
    while n in tdm and n not in TYPE_INFO and n not in seen:
        seen.add(n)
        n = tdm[n]
    return TYPE_INFO.get(n)


def minimal_tu(pp_text, func):
    """Parse preprocessed text; return (TU text, FuncDef, typedef map) keeping only types + the target function."""
    parser = c_parser.CParser()
    ast = parser.parse(PRELUDE + TU_PRELUDE + PARSE_ONLY + "\n" + pp_text, filename="<tu>")
    gen = CGenerator()
    keep, seen, fdef = [], set(), None
    for e in ast.ext:
        if isinstance(e, c_ast.FuncDef):
            if e.decl.name == func:
                fdef = e
            continue
        if isinstance(e, c_ast.Typedef):
            if e.name in PRELUDE_NAMES:
                continue
        elif not (isinstance(e, c_ast.Decl) and e.name is None and isinstance(e.type, (c_ast.Struct, c_ast.Union, c_ast.Enum))):
            continue  # prototypes, globals, externs: the engine does not model them (calls/globals -> unsupported)
        txt = gen.visit(e) + ";"
        if txt not in seen:
            seen.add(txt)
            keep.append(txt)
    if fdef is None:
        raise LookupError(f"function {func} not defined")
    return ast, fdef, keep


def build_tus(pair, bench_root, stub_dir, work):
    """Write old/new minimal TUs. Returns (old_path, new_path, notes) or raises with a funnel reason."""
    src_path = os.path.join(bench_root, pair["path"])
    text = open(src_path, errors="replace").read()
    span = find_function(text, pair["orig"])
    if span is None:
        raise LookupError("source drift: original function text not found in benchmark file")
    new_fn = strip_fences(pair["new"]).strip()
    if not new_fn:
        raise LookupError("empty rewrite")
    new_text = text[:span[0]] + new_fn + "\n" + text[span[1]:]
    prog_dir = os.path.dirname(src_path)
    notes = []
    out = []
    try:
        pp_old = preprocess(text, prog_dir, bench_root, stub_dir)
    except Exception as e:
        raise LookupError(f"original: {e}")
    try:
        pp_new = preprocess(new_text, prog_dir, bench_root, stub_dir)
    except Exception as e:
        raise LookupError(f"rewrite: {e}")
    sides = []
    for tag, pp in (("original", pp_old), ("rewrite", pp_new)):
        try:
            sides.append(minimal_tu(pp, pair["func"]))
        except LookupError as e:
            raise LookupError(f"{tag}: {e}")
        except Exception as e:  # pycparser ParseError and friends
            raise LookupError(f"{tag}: pycparser parse failed ({type(e).__name__})")
    (ast_o, f_o, keep_o), (ast_n, f_n, keep_n) = sides
    # Normalise parameter type spelling (e.g. uint32_t vs unsigned int) when width and signedness are identical:
    # mcdc.equiv compares parameter type strings, and this rename does not change the rewrite's semantics.
    po = f_o.decl.type.args.params if f_o.decl.type.args else []
    pn = f_n.decl.type.args.params if f_n.decl.type.args else []
    tdo, tdn = _typedef_map(ast_o), _typedef_map(ast_n)
    if len(po) == len(pn):
        for a, b in zip(po, pn):
            ia, ib = scalar_info(getattr(a, "type", None), tdo), scalar_info(getattr(b, "type", None), tdn)
            if ia and ib and ia == ib and a.type.type.names != b.type.type.names:
                b.type.type.names = list(a.type.type.names)
                notes.append("param type spelling normalised")
            elif ia and ib and ia != ib:
                notes.append(f"param '{getattr(b, 'name', '?')}' type differs: {ia} vs {ib}")
    gen = CGenerator()
    for tag, keep, f in (("old", keep_o, f_o), ("new", keep_n, f_n)):
        p = os.path.join(work, f"{tag}.c")
        with open(p, "w") as fh:
            fh.write(TU_PRELUDE + "\n" + "\n".join(keep) + "\n" + gen.visit(f) + "\n")
        out.append(p)
    return out[0], out[1], notes, new_text


# ---------------------------------------------------------------- hybrid backend: full-program files -------------
PL_LIBTARG = r"""
/* Proofline stand-in for Bringup-Bench target/libtarg.c (TARGET_HOST), part of each version's file.
   Output: a per-version buffer compared like any global (longer output reaches a loop that CBMC cannot unwind, so a
   verdict is then at most bounded). Termination: exit(), which the equivalence harness models. Heap: malloc. */
#define PL_STDOUT_MAX 256
char pl_stdout[PL_STDOUT_MAX];
unsigned int pl_stdout_len;
static volatile int pl_stdout_spin;
void exit(int);
void *malloc(size_t); void free(void *); void *calloc(size_t, size_t); void *realloc(void *, size_t);
void libtarg_putc(char c) {
  while (pl_stdout_len >= PL_STDOUT_MAX) pl_stdout_spin++;
  pl_stdout[pl_stdout_len++] = c;
}
void libtarg_success(void) { exit(0); }
void libtarg_fail(int code) { exit(code); }
void *libtarg_sbrk(size_t inc) { return (void *)-1; }
void *libmin_malloc(size_t size) { return size ? malloc(size) : NULL; }
void libmin_free(void *p) { if (p) free(p); }
void *libmin_calloc(size_t m, size_t n) { return (m && n) ? calloc(m, n) : NULL; }
void *libmin_realloc(void *b, size_t s) { return (!b || !s) ? libmin_malloc(s) : realloc(b, s); }
"""
_LIBMIN_INDEX = {}
_LIBMIN_LOCK = __import__("threading").Lock()


def libmin_index(bench_root, work_root):
    """libmin source -> (external symbols defined, symbols used, file-local symbols), from the compiled objects
    (sees through macros)."""
    with _LIBMIN_LOCK:
        if bench_root in _LIBMIN_INDEX:
            return _LIBMIN_INDEX[bench_root]
        idx = {}
        hdr = set()  # static inline functions of the headers appear as local symbols but must keep their names
        for h in (os.path.join(bench_root, "common", "libmin.h"), os.path.join(bench_root, "target", "libtarg.h")):
            hdr |= set(re.findall(r"static\s+(?:__)?inline\b[^;{(]*?\b(\w+)\s*\(", open(h, errors="replace").read()))
        d = os.path.join(work_root, "libmin_nm")
        os.makedirs(d, exist_ok=True)
        for c in sorted(glob.glob(os.path.join(bench_root, "common", "libmin_*.c"))):
            if os.path.basename(c) == "libmin_malloc.c":  # replaced by PL_LIBTARG (heap = malloc)
                continue
            o = os.path.join(d, os.path.basename(c)[:-2] + ".o")
            subprocess.run([TEST_CC, "-c", "-w", "-O0", "-DTARGET_HOST", "-I", os.path.join(bench_root, "common"), "-I",
                            os.path.join(bench_root, "target"), c, "-o", o], check=True, capture_output=True)
            rows = [ln.split() for ln in subprocess.run(["nm", o], capture_output=True, text=True,
                                                        check=True).stdout.splitlines() if ln.strip()]
            ext = {r[-1] for r in rows if len(r) == 3 and r[1] in "TDBRCVW"}
            loc = {r[-1] for r in rows if len(r) == 3 and r[1] in "tdbr" and "." not in r[-1] and r[-1] not in hdr}
            und = {r[-1] for r in rows if len(r) == 2 and r[0] == "U"}
            idx[c] = (ext, und, loc)
        _LIBMIN_INDEX[bench_root] = idx
        return idx


def cbmc_flags(bench_root, prog_dir):
    _, cflags, _ = makefile_vars(prog_dir)
    return ["-I" + prog_dir, "-I" + os.path.join(bench_root, "common"), "-I" + os.path.join(bench_root, "target"),
            "-DTARGET_HOST", "-U__clang__", *cflags]  # libtarg.h: its __clang__ branch does not compile (signed __SIZE_TYPE__)


def full_files(pair, bench_root, work_root, work, new_text):
    """Write the two full-program files for the hybrid backend. Returns (old_path, new_path, flags, libmin files)."""
    src = os.path.join(bench_root, pair["path"])
    prog_dir = os.path.dirname(src)
    objs, _, _ = makefile_vars(prog_dir)
    flags = cbmc_flags(bench_root, prog_dir)
    others = [os.path.join(prog_dir, o[:-2] + ".c") for o in objs if o[:-2] + ".c" != os.path.basename(src)]
    new_src = os.path.join(work, os.path.basename(src))
    with open(new_src, "w") as fh:
        fh.write(new_text)
    shim = os.path.join(work_root, "pl_libtarg.c")
    with _LIBMIN_LOCK:  # (threads: one writer)
        if not os.path.exists(shim):
            with open(shim + ".tmp", "w") as fh:
                fh.write('#include "libmin.h"\n' + PL_LIBTARG)
            os.replace(shim + ".tmp", shim)
    # symbols the program needs (preprocessed text, so macros such as isdigit -> _pctype count), closed over libmin
    # (only lines that come from the program's own files: libmin.h declares every libmin function)
    need = set()
    for f in (src, new_src, *others):
        r = subprocess.run([CLANG, "-E", "-w", *flags, f], capture_output=True, text=True, timeout=60)
        own = True
        for ln in r.stdout.splitlines():
            m = re.match(r'^# \d+ "([^"]*)"', ln)
            if m:
                own = os.path.abspath(m.group(1)) == os.path.abspath(f)
            elif own:
                need |= set(re.findall(r"\b[A-Za-z_]\w*\b", ln))
    idx = libmin_index(bench_root, work_root)
    chosen, frontier = set(), set(need)
    while frontier:
        add = {c for c, (defs, _, _) in idx.items() if c not in chosen and defs & frontier}
        chosen |= add
        frontier = set().union(*(idx[c][1] for c in add)) if add else set()
    libs = sorted(chosen)
    paths = []
    for tag, main_src in (("old", src), ("new", new_src)):
        p = os.path.join(work, f"pl_{tag}_full.c")
        with open(p, "w") as fh:
            fh.write("".join(f'#include "{f}"\n' for f in (main_src, *others)))
            for c in libs:  # file-local (static) names of different libmin files clash in one TU: give each a prefix
                tag_ = os.path.basename(c)[:-2]
                loc = sorted(idx[c][2])
                fh.write("".join(f"#define {n} pl_{tag_}_{n}\n" for n in loc) + f'#include "{c}"\n'
                         + "".join(f"#undef {n}\n" for n in loc))
            fh.write(f'#include "{shim}"\n')
        paths.append(p)
    return paths[0], paths[1], flags, [os.path.basename(c) for c in libs]


def run_cbmc(old_full, new_full, func, flags, timeout):
    cmd = [sys.executable, "-m", "mcdc.cbmc_equiv", old_full, new_full, func, "--timeout", str(timeout),
           *[f"-f{f}" for f in flags]]
    try:
        r = run_group(cmd, timeout + 180, cwd=PRODUCT)  # whole process group: no orphaned cbmc/z3
    except subprocess.TimeoutExpired:
        return {"verdict": "inconclusive", "note": f"hybrid harness timeout ({timeout + 180}s)", "assumptions": [],
                "counterexample": None}
    if r.returncode != 0:
        last = (r.stderr.strip().splitlines() or ["?"])[-1]
        return {"verdict": "unsupported", "note": f"harness error: {last[:200]}", "assumptions": [], "counterexample": None}
    return json.loads(r.stdout)


# ---------------------------------------------------------------- equivalence ------------------------------------
def run_equiv(old_c, new_c, func, timeout):
    try:
        r = subprocess.run([sys.executable, "-m", "mcdc.equiv", f"{old_c}:{func}", f"{new_c}:{func}"], cwd=PRODUCT,
                           capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return {"verdict": "unknown", "note": f"checker timeout ({timeout}s)"}
    if r.returncode != 0:
        last = (r.stderr.strip().splitlines() or ["?"])[-1]
        return {"verdict": "unsupported", "note": f"checker error: {last[:200]}"}
    return json.loads(r.stdout)


# ---------------------------------------------------------------- provided tests ---------------------------------
def makefile_vars(prog_dir):
    mk = open(os.path.join(prog_dir, "Makefile")).read()
    get = lambda k: (re.search(rf"^{k}\s*=(.*)$", mk, re.M).group(1).split() if re.search(rf"^{k}\s*=(.*)$", mk, re.M) else [])
    return get("LOCAL_OBJS"), get("LOCAL_CFLAGS"), (get("PROG") or [os.path.basename(prog_dir)])[0]


def build_libmin(bench_root, work):
    lib = os.path.join(work, "libmin.a")
    if os.path.exists(lib):
        return lib
    objs = []
    for c in sorted(glob.glob(os.path.join(bench_root, "common", "libmin_*.c"))) + [os.path.join(bench_root, "target", "libtarg.c")]:
        o = os.path.join(work, os.path.basename(c)[:-2] + ".o")
        subprocess.run([TEST_CC, "-O0", "-w", "-DTARGET_HOST", "-DTARGET_PERFHOOKS", "-I", os.path.join(bench_root, "common"), "-I",
                        os.path.join(bench_root, "target"), "-c", c, "-o", o], check=True, capture_output=True)
        objs.append(o)
    subprocess.run(["ar", "rcs", lib, *objs], check=True, capture_output=True)
    return lib


def run_test(bench_root, rel_path, replaced_text, lib, timeout=20):
    """Build the program with `replaced_text` substituted for file rel_path (None = unmodified) and run its test.
    Returns 'pass' | 'fail' (output differs / crash / timeout) | 'build-fail'."""
    prog_dir = os.path.join(bench_root, os.path.dirname(rel_path))
    objs, cflags, prog = makefile_vars(prog_dir)
    ref = os.path.join(prog_dir, f"{prog}.out")
    with tempfile.TemporaryDirectory() as td:
        os.symlink(ref, os.path.join(td, "ref.out"))
        ofiles = []
        for o in objs:
            c = os.path.join(prog_dir, o[:-2] + ".c")
            if replaced_text is not None and os.path.basename(c) == os.path.basename(rel_path):
                c = os.path.join(td, os.path.basename(rel_path))
                with open(c, "w") as fh:
                    fh.write(replaced_text)
            of = os.path.join(td, os.path.basename(o))
            r = subprocess.run([TEST_CC, "-O0", "-w", "-DTARGET_HOST", "-DTARGET_PERFHOOKS", *cflags, "-I", prog_dir, "-I",
                                os.path.join(bench_root, "common"), "-I", os.path.join(bench_root, "target"), "-c", c, "-o", of],
                               capture_output=True, text=True)
            if r.returncode != 0:
                return "build-fail"
            ofiles.append(of)
        exe = os.path.join(td, "prog")
        if subprocess.run([TEST_CC, "-O0", "-w", *ofiles, lib, "-lm", "-o", exe], capture_output=True).returncode != 0:
            return "build-fail"
        try:
            r = sandbox.run([exe], cwd=td, capture_output=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            return "fail"
        return "pass" if r.stdout == open(ref, "rb").read() else "fail"


# ---------------------------------------------------------------- driver -----------------------------------------
def replaced_text(pair, bench_root):
    """(original file text, file text with the rewrite swapped in); raises LookupError with a funnel reason."""
    text = open(os.path.join(bench_root, pair["path"]), errors="replace").read()
    span = find_function(text, pair["orig"])
    if span is None:
        raise LookupError("source drift: original function text not found in benchmark file")
    new_fn = strip_fences(pair["new"]).strip()
    if not new_fn:
        raise LookupError("empty rewrite")
    return text, text[:span[0]] + new_fn + "\n" + text[span[1]:]


def process(pair, bench_root, stub_dir, work_root, lib, do_tests, timeout, backend="proofline"):
    res = {k: pair[k] for k in ("id", "level", "model", "path", "func")}
    res.update(verdict=None, reason="", stage="", tests=None, note="", counterexample=None, old_value=None, new_value=None)
    work = os.path.join(work_root, hashlib.sha1(pair["id"].encode()).hexdigest()[:12])
    os.makedirs(work, exist_ok=True)
    new_text, extract_err = None, None
    t0 = time.time()
    try:
        _, new_text = replaced_text(pair, bench_root)
    except LookupError as e:
        extract_err = str(e)
    if backend in ("proofline", "both", "all"):
        try:
            old_c, new_c, notes, _ = build_tus(pair, bench_root, stub_dir, work)
            res["note"] = "; ".join(notes)
            r = run_equiv(old_c, new_c, pair["func"], timeout)
            res["verdict"] = r["verdict"]
            res["stage"] = "checker"
            res["reason"] = r.get("note", "")
            for k in ("counterexample", "old_value", "new_value", "native_confirmed"):
                res[k] = r.get(k)
        except LookupError as e:
            res["verdict"], res["stage"], res["reason"] = "unsupported", "extract", str(e).strip("'\"")
        res["pl_seconds"] = round(time.time() - t0, 2)
    if backend in ("cbmc", "both", "all"):
        t1 = time.time()
        if extract_err:
            c = {"verdict": "unsupported", "note": extract_err, "assumptions": [], "counterexample": None, "stage": "extract"}
        else:
            try:
                old_f, new_f, flags, libs = full_files(pair, bench_root, work_root, work, new_text)
                c = run_cbmc(old_f, new_f, pair["func"], flags, timeout)
                c["libmin"] = libs
                c["stage"] = "checker"
            except (subprocess.SubprocessError, OSError) as e:
                c = {"verdict": "unsupported", "note": f"harness setup failed: {type(e).__name__}", "assumptions": [],
                     "counterexample": None, "stage": "setup"}
        c["seconds"] = round(time.time() - t1, 2)
        res["cbmc"] = {k: c.get(k) for k in ("verdict", "note", "assumptions", "counterexample", "seconds", "libmin", "stage")}
    if backend in ("alive2", "all"):
        t2 = time.time()
        if extract_err:
            a2 = {"verdict": "unsupported", "note": extract_err, "assumptions": [], "counterexample": None, "stage": "extract"}
        else:
            try:
                from . import alive_equiv
                old_f, new_f, flags, libs = full_files(pair, bench_root, work_root, work, new_text)
                # the full-program files already include the libmin sources they need
                r2 = alive_equiv.check(old_f, new_f, pair["func"], flags, timeout=timeout)
                a2 = {"verdict": r2.verdict, "note": r2.note, "assumptions": r2.assumptions,
                      "counterexample": r2.counterexample, "old_value": r2.old_value, "new_value": r2.new_value,
                      "stage": "checker"}
            except (subprocess.SubprocessError, OSError) as e:
                a2 = {"verdict": "unsupported", "note": f"harness setup failed: {type(e).__name__}", "assumptions": [],
                      "counterexample": None, "stage": "setup"}
        a2["seconds"] = round(time.time() - t2, 2)
        res["alive2"] = a2
    if do_tests:
        res["tests"] = run_test(bench_root, pair["path"], new_text, lib) if new_text is not None else None
    res["seconds"] = round(time.time() - t0, 2)
    return res


REASON_BUCKETS = [  # (regex on reason, bucket) - first match wins; used only for the funnel summary
    (r"source drift", "source drift (original text not found at benchmark commit)"),
    (r"^original: .*(pycparser|preprocess)", "original not parseable by pycparser after preprocessing"),
    (r"^rewrite: .*(pycparser|preprocess)", "rewrite not parseable C (syntax or undeclared type names)"),
    (r"function .* not defined", "rewrite does not define the function name"),
    (r"pointer parameters", "pointer parameter (equiv v0 refuses pointer params)"),
    (r"pointer to char", "char*/buffer parameter"),
    (r"pointer to void", "void* parameter"),
    (r"pointer to|unmodelled pointer|pointer arith|address-of|PtrDecl", "other pointer use (pointer return, pointer-to-pointer)"),
    (r"64-bit|scalar type '(size_t|u?int64_t|int128|ssize_t)'", "64-bit / 128-bit integer type"),
    (r"Illegal character '\"'|invalid literal for int\(\) .*'\"", "string literal (engine parse/eval error, see note)"),
    (r"call|stub", "function calls"),
    (r"ArrayDecl|ArrayRef|array|assignment to non-variable", "arrays / writes through non-variables"),
    (r"unknown identifier", "globals / unknown identifiers"),
    (r"float|double", "floating point"),
    (r"void function|no return value", "void function (equiv compares return values only)"),
    (r"parameter lists differ", "parameter lists differ (count or width/signedness)"),
    (r"Switch|switch", "switch"),
    (r"timeout", "checker timeout"),
    (r"unsupported scalar type", "other non-scalar type name (typedef'd struct/array/pointer)"),
]


def bucket(reason):
    for rx, b in REASON_BUCKETS:
        if re.search(rx, reason):
            return b
    return "other: " + reason[:80]


def baseline_tests(pairs, bench_root, lib):
    out = {}
    for p in sorted({p["path"] for p in pairs}):
        out[p] = run_test(bench_root, p, None, lib)
    return out


def summarise(rows, baseline):
    s = {"pairs": len(rows)}
    s["verdicts"] = dict(collections.Counter(r["verdict"] for r in rows))
    s["unsupported_funnel"] = dict(collections.Counter(bucket(r["reason"]) for r in rows if r["verdict"] == "unsupported").most_common())
    sup = [r for r in rows if r["verdict"] != "unsupported"]
    s["supported"] = len(sup)
    s["equivalent"] = sum(r["verdict"] in ("equivalent", "equivalent-bounded") for r in rows)
    s["equivalent_bounded"] = sum(r["verdict"] == "equivalent-bounded" for r in rows)
    diff = [r for r in rows if r["verdict"] == "different" and r.get("native_confirmed")]
    s["different_confirmed"] = len(diff)
    valid = lambda r: baseline.get(r["path"]) == "pass"
    s["different_tests_pass"] = sum(r["tests"] == "pass" for r in diff if valid(r))
    s["different_tests_fail"] = sum(r["tests"] == "fail" for r in diff if valid(r))
    s["different_tests_buildfail"] = sum(r["tests"] == "build-fail" for r in diff if valid(r))
    s["different_tests_no_baseline"] = sum(not valid(r) for r in diff)
    eq = [r for r in rows if r["verdict"] in ("equivalent", "equivalent-bounded")]
    s["equivalent_tests_fail"] = sum(r["tests"] == "fail" for r in eq if valid(r))
    tested = [r for r in rows if valid(r) and r["tests"]]
    s["tests_all"] = dict(collections.Counter(r["tests"] for r in tested))
    s["baseline_programs"] = dict(collections.Counter(baseline.values()))
    s["tests_by_level"] = {lv: dict(collections.Counter(r["tests"] for r in tested if r["level"] == lv))
                           for lv in sorted({r["level"] for r in rows})}
    return s


def to_md(rows, s, meta):
    L = ["# H8 external benchmark: equivalence checker on public LLM-written C rewrites", "",
         f"Generated {meta['date']} by `{meta['command']}`.", ""] + ([meta["note"], ""] if meta.get("note") else []) + [
         "## Data", "",
         "- Rewrites: SK2Decompile inference results on BringUpBench, "
         "https://github.com/albertan017/LLM4Decompile `sk2decompile/evaluation/bringupbench/data/infer_results/` "
         f"(MIT), commit `{meta.get('infer_commit', '?')}`. Each record = original C function + C written by an LLM decompiler "
         "(SK2Decompile, 6.7B) from the compiled binary.",
         "- Originals + provided tests: Bringup-Bench, https://github.com/toddmaustin/bringup-bench (Apache-2.0), "
         f"commit `{meta.get('bench_commit', '?')}` (last commit before the inference results were produced). "
         "Provided test = run the program, diff stdout against the shipped `.out`.",
         f"- Levels: {', '.join(meta['levels'])}; models: {', '.join(meta['models'])} "
         "(model2 = final SK2Decompile output, the one the paper evaluates; model1 = skeleton phase).", "",
         "Caveat: decompilation is a rewrite from a binary, not from source; the pairs are real LLM-written C next to the C it is "
         "meant to reproduce, which is the property the checker tests.", "",
         "## Numbers", "",
         f"- Pairs: **{s['pairs']}**; supported by the checker (verdict other than unsupported): **{s['supported']}**",
         f"- Equivalent: **{s['equivalent']}** (of which bounded: {s['equivalent_bounded']})",
         f"- Different, natively confirmed: **{s['different_confirmed']}**",
         f"  - provided tests PASS on the rewrite (divergence missed by tests): **{s['different_tests_pass']}**",
         f"  - provided tests FAIL (tests also caught it): {s['different_tests_fail']}",
         f"  - rewrite does not build in the program: {s['different_tests_buildfail']}; program baseline test not passing in this harness: {s['different_tests_no_baseline']}",
         f"- Equivalent but provided tests fail (would indicate a checker/harness problem): {s['equivalent_tests_fail']}",
         f"- Verdicts: {json.dumps(s['verdicts'])}",
         f"- Provided tests over all pairs whose program baseline passes: {json.dumps(s['tests_all'])}",
         f"- Program baselines (unmodified program, this harness): {json.dumps(s['baseline_programs'])}",
         "- Provided tests by level (build-fail / fail / pass): " + "; ".join(
             f"{lv}: {c.get('build-fail', 0)}/{c.get('fail', 0)}/{c.get('pass', 0)}" for lv, c in s["tests_by_level"].items()), "",
         "Cross-check against the dataset's own report (`reports/O*_results.md`, model2: compilable 50.3/40.9/37.8/31.8%, "
         "executable 49.5/39.1/34.2/29.5% for O0..O3): their evaluation script substitutes a field `pseudo.content-fix` that is "
         "not in the published JSONL, so this harness substitutes the raw `infer-out-*` text instead; "
         "the published rates are therefore not expected to match exactly.", "",
         "## Funnel: unsupported pairs by reason", "", "| Reason | Pairs |", "|---|---|"]
    for k, v in s["unsupported_funnel"].items():
        L.append(f"| {k} | {v} |")
    L += ["", "## Supported pairs", "", "| Pair | Function | Verdict | Counterexample (orig -> rewrite) | Provided tests on rewrite | Note |",
          "|---|---|---|---|---|---|"]
    for r in rows:
        if r["verdict"] == "unsupported":
            continue
        cex = (f"{r['counterexample'] or '(no inputs)'} ({r['old_value']} -> {r['new_value']})"
               if r.get("counterexample") is not None and r["verdict"] in ("different", "unknown") else "")
        note = "; ".join(x for x in (r["reason"], r["note"]) if x)
        L.append(f"| {r['id']} | `{r['path']}:{r['func']}` | {r['verdict']} | {cex} | {r['tests']} | {note} |")
    return "\n".join(L) + "\n"


# ---------------------------------------------------------------- hybrid report ----------------------------------
VERDICTS = ["proven", "bounded", "different", "inconclusive", "unsupported"]
CBMC_BUCKETS = [
    (r"source drift", "source drift (original text not found at benchmark commit)"),
    (r"empty rewrite", "empty rewrite"),
    (r"preprocess failed", "rewrite does not preprocess"),
    (r"does not compile", "rewrite does not compile in its program (undeclared names, syntax)"),
    (r"function .* not defined", "rewrite does not define the function name"),
    (r"signatures differ", "signature differs from the original (parameter or return types)"),
    (r"different globals", "rewrite adds or removes globals"),
    (r"variadic", "variadic function"),
    (r"parameter type not modelled: .*\*\*|parameter type not modelled: .*\(\*\)", "pointer-to-pointer / array-pointer parameter"),
    (r"parameter type not modelled: (const )?void \*", "void* parameter"),
    (r"parameter type not modelled", "other parameter type (struct with pointers, function pointer, by-value struct)"),
    (r"return type not modelled", "pointer (or pointer-containing) return type"),
    (r"without a body", "calls functions without a body"),
    (r"cbmc front end|goto-instrument|^cbmc", "CBMC front end / tool error"),
    (r"harness error|harness setup", "harness error"),
]


def cbmc_bucket(note):
    for rx, b in CBMC_BUCKETS:
        if re.search(rx, note or ""):
            return b
    return "other: " + (note or "")[:80]


def pl_norm(r):
    v = r.get("verdict")
    if v == "equivalent":
        return "proven"
    if v == "equivalent-bounded":
        return "bounded"
    if v == "different":
        return "different" if r.get("native_confirmed") else "inconclusive"
    if v == "unknown":
        return "inconclusive"
    return "unsupported"


DECIDED = ("proven", "bounded", "different")


def union_verdict(vs):
    vs = [v for v in vs if v]
    for v in ("different", "proven", "bounded", "inconclusive"):
        if v in vs:
            return v
    return "unsupported"


def backend_verdicts(r):
    out = {}
    if "pl_seconds" in r:
        out["proofline"] = pl_norm(r)
    if r.get("cbmc"):
        out["cbmc"] = r["cbmc"]["verdict"]
    if r.get("alive2"):
        out["alive2"] = r["alive2"]["verdict"]
    out["union"] = union_verdict(list(out.values()))
    return out


def _pct(xs, q):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(round(q * (len(xs) - 1))))] if xs else None


def summarise_hybrid(rows, baseline):
    valid = lambda r: baseline.get(r["path"]) == "pass"
    backends = [b for b in ("proofline", "cbmc", "alive2") if any(b in backend_verdicts(r) for r in rows)] + ["union"]
    s = {"pairs": len(rows), "backends": {}}
    for b in backends:
        vs = {r["id"]: backend_verdicts(r).get(b) for r in rows}
        c = collections.Counter(vs.values())
        d = {"counts": {v: c.get(v, 0) for v in VERDICTS}}
        if b == "proofline":
            d["unsupported_top"] = collections.Counter(bucket(r["reason"]) for r in rows
                                                       if vs[r["id"]] == "unsupported").most_common(12)
            secs = [r["pl_seconds"] for r in rows if "pl_seconds" in r]
            secs_sup = [r["pl_seconds"] for r in rows if "pl_seconds" in r and r.get("stage") == "checker"]
        elif b in ("cbmc", "alive2"):
            d["unsupported_top"] = collections.Counter(cbmc_bucket(r[b]["note"]) for r in rows
                                                       if vs[r["id"]] == "unsupported").most_common(12)
            secs = [r[b]["seconds"] for r in rows if r.get(b)]
            secs_sup = [r[b]["seconds"] for r in rows if r.get(b) and r[b]["verdict"] != "unsupported"]
        else:
            secs, secs_sup = [], []
        d["seconds_all"] = {"median": _pct(secs, .5), "p95": _pct(secs, .95), "n": len(secs)}
        d["seconds_supported"] = {"median": _pct(secs_sup, .5), "p95": _pct(secs_sup, .95), "n": len(secs_sup)}
        diff = [r for r in rows if vs[r["id"]] == "different"]
        d["different_tests"] = dict(collections.Counter((r["tests"] if valid(r) else "no-baseline") for r in diff))
        d["different_tests_pass"] = [r["id"] for r in diff if valid(r) and r["tests"] == "pass"]
        eq = [r for r in rows if vs[r["id"]] in ("proven", "bounded")]
        d["equivalent_tests"] = dict(collections.Counter((r["tests"] if valid(r) else "no-baseline") for r in eq))
        d["equivalent_tests_fail"] = [r["id"] for r in eq if valid(r) and r["tests"] == "fail"]
        s["backends"][b] = d
    def conflict(r):
        v = {k: x for k, x in backend_verdicts(r).items() if k != "union"}
        return "different" in v.values() and bool({"proven", "bounded"} & set(v.values()))
    s["conflicts"] = [r["id"] for r in rows if conflict(r)]
    s["alive2_only_decided"] = [r["id"] for r in rows if r.get("alive2") and r["alive2"]["verdict"] in DECIDED
                                and all(backend_verdicts(r).get(b) not in DECIDED for b in ("proofline", "cbmc"))]
    tested = [r for r in rows if valid(r) and r["tests"]]
    s["tests_all"] = dict(collections.Counter(r["tests"] for r in tested))
    s["baseline_programs"] = dict(collections.Counter(baseline.values()))
    return s


def _cex(r, b):
    if b == "cbmc":
        return r["cbmc"].get("counterexample") or ""
    if b == "alive2":
        x = r["alive2"]
        return f"{x.get('counterexample')} ({x.get('old_value')} -> {x.get('new_value')})"
    if r.get("counterexample") is not None:
        return f"{r['counterexample'] or '(no inputs)'} ({r['old_value']} -> {r['new_value']})"
    return ""


def to_md_hybrid(rows, s, meta):
    byid = {r["id"]: r for r in rows}
    L = ["# H8 external benchmark, hybrid backend: CBMC reasoning + Proofline harness on public LLM-written C rewrites", "",
         f"Generated {meta['date']}. Reproduction: `{meta['command']}`", ""]
    if meta.get("note"):
        L += [meta["note"], ""]
    L += ["## Data", "",
          "- Rewrites: SK2Decompile inference results on BringUpBench, https://github.com/albertan017/LLM4Decompile "
          f"`sk2decompile/evaluation/bringupbench/data/infer_results/` (MIT), commit `{meta.get('infer_commit', '?')}`.",
          "- Originals + provided tests: Bringup-Bench, https://github.com/toddmaustin/bringup-bench (Apache-2.0), "
          f"commit `{meta.get('bench_commit', '?')}`. Provided test = build the program with the rewrite swapped in (gcc), "
          "run it, diff stdout against the shipped `.out`.",
          f"- Levels: {', '.join(meta['levels'])}; models: {', '.join(meta['models'])} (model2 = final SK2Decompile output; "
          "model1 = skeleton phase).", "",
          "## What the verdicts mean", "",
          "- **proven**: same return value, pointer-parameter memory, globals (including the program's stdout buffer and "
          "libmin state) for every input, all loops fully unwound; entry state = the program's initial globals; inputs on "
          "which the original has an invalid memory access / division by zero are excluded.",
          "- **bounded**: the same, but only for pointer inputs of at most 4 elements (or NULL) and/or executions within "
          "the unwind bound (8); executions where the original exits are not compared.",
          "- **different**: counterexample found by the backend AND reproduced by compiling and running both versions "
          "natively (sandboxed).",
          "- **inconclusive**: timeout, or a counterexample that did not reproduce natively.",
          "- **unsupported**: the backend cannot model the pair (reason buckets below).",
          "- Proofline engine verdicts are mapped: equivalent -> proven, equivalent-bounded -> bounded, different + "
          "native_confirmed -> different, unknown / unconfirmed different -> inconclusive.",
          "- **union**: different if any backend has a natively confirmed difference, else the strongest equivalence "
          "verdict of any backend.",
          "- **alive2** (where run): Alive2 `alive-tv --bidirectional` on the same full-program files, behind Proofline's "
          "guards (equivalence not used when a differing callee is left after inlining or a visible global is defined "
          "differently) and native replay of every counterexample (mcdc/alive_equiv.py). Semantics: LLVM (clang 18).", "",
          "## Numbers", "", "| Backend | proven | bounded | different (confirmed) | inconclusive | unsupported | "
          "s/pair median | s/pair p95 | s/pair median (supported) | s/pair p95 (supported) |", "|---|---|---|---|---|---|---|---|---|---|"]
    for b, d in s["backends"].items():
        c = d["counts"]
        sa, ss = d["seconds_all"], d["seconds_supported"]
        f = lambda x: "" if x is None else f"{x:.1f}"
        L.append(f"| {b} | {c['proven']} | {c['bounded']} | {c['different']} | {c['inconclusive']} | {c['unsupported']} | "
                 f"{f(sa['median'])} | {f(sa['p95'])} | {f(ss['median'])} | {f(ss['p95'])} |")
    L += ["", f"Pairs: {s['pairs']}. Provided tests over pairs whose unmodified program passes: {json.dumps(s['tests_all'])}. "
          f"Program baselines: {json.dumps(s['baseline_programs'])}. Seconds = wall time of the backend per pair "
          "(4 pairs in parallel; CBMC: SAT then Z3 within a 120 s budget, plus native replay).", ""]
    for b, d in s["backends"].items():
        L += [f"- {b}: different -> provided tests {json.dumps(d['different_tests'])}; proven/bounded -> provided tests "
              f"{json.dumps(d['equivalent_tests'])}"]
    L += ["", f"Backend conflicts (one backend proves/bounds equivalence, the other has a confirmed difference): "
          f"{len(s['conflicts'])} {s['conflicts'] if s['conflicts'] else ''}", ""]
    if "alive2_only_decided" in s:
        L += [f"Pairs only Alive2 decides (proven, bounded or confirmed different; no verdict from the other backends): "
              f"{len(s['alive2_only_decided'])}", ""]
    for b, d in s["backends"].items():
        if b == "union":
            continue
        L += [f"## Unsupported, top reasons ({b})", "", "| Reason | Pairs |", "|---|---|"]
        L += [f"| {k} | {v} |" for k, v in d["unsupported_top"]]
        L.append("")
    u = s["backends"]["union"]
    L += ["## Divergences the provided tests missed (confirmed different, provided test PASSES)", "",
          "| Pair | Function | Level | Model | Backend(s) | Counterexample | Checker note |", "|---|---|---|---|---|---|---|"]
    for i in u["different_tests_pass"]:
        r = byid[i]
        bv = backend_verdicts(r)
        bs = [b for b in ("proofline", "cbmc", "alive2") if bv.get(b) == "different"]
        L.append(f"| {i} | `{r['path']}:{r['func']}` | {r['level']} | {r['model']} | {', '.join(bs)} | "
                 f"{'; '.join(_cex(r, b) for b in bs)} | {(r[bs[0]]['note'] if bs[0] != 'proofline' else r['reason'])[:120]} |")
    L += ["", "## Proven/bounded equivalent but the provided test FAILS", "",
          "| Pair | Function | Backend verdicts | Assumptions (cbmc) |", "|---|---|---|---|"]
    for i in u["equivalent_tests_fail"] + [x for b, d in s["backends"].items() if b != "union"
                                            for x in d["equivalent_tests_fail"] if x not in u["equivalent_tests_fail"]]:
        r = byid[i]
        L.append(f"| {i} | `{r['path']}:{r['func']}` | {json.dumps({k: v for k, v in backend_verdicts(r).items() if k != 'union'})} | "
                 f"{'; '.join((r.get('cbmc') or {}).get('assumptions') or [])[:300]} |")
    if meta.get("spot_check"):
        sc = meta["spot_check"]
        L += ["", "## Soundness spot-check: native random differential test on random `proven` pairs (cbmc)", "",
              sc.get("how", ""), "", "| Pair | Function | runs | ok | diff | ptr-global modified | skipped (original did not return) | "
              "rewrite failed after original returned | error |", "|---|---|---|---|---|---|---|---|---|"]
        for x in sc["rows"]:
            L.append(f"| {x['id']} | `{x['func']}` | {x.get('runs', '')} | {x.get('ok', '')} | {x.get('diff', '')} | "
                     f"{x.get('ptrmod', '')} | {x.get('skipped', '')} | {x.get('newfail', '')} | {x.get('error') or ''} |")
    L += ["", "## All pairs with a verdict other than unsupported", "",
          "| Pair | Function | proofline | cbmc | tests | cbmc note / counterexample |", "|---|---|---|---|---|---|"]
    for r in rows:
        bv = backend_verdicts(r)
        if bv["union"] == "unsupported":
            continue
        c = r.get("cbmc") or {}
        L.append(f"| {r['id']} | `{r['path']}:{r['func']}` | {bv.get('proofline', '')} | {bv.get('cbmc', '')} | {r['tests']} | "
                 f"{(c.get('note') or '')[:100]} {c.get('counterexample') or ''} |")
    return "\n".join(L) + "\n"


def spot_check(d, bench_root, infer_dir, work_root, n, inputs=10000, seed=0, timeout=900):
    """Native random differential test (sandboxed) on n random CBMC-`proven` pairs."""
    import random
    proven = [r for r in d["rows"] if (r.get("cbmc") or {}).get("verdict") == "proven"]
    pick = random.Random(seed).sample(proven, min(n, len(proven)))
    pairs = {p["id"]: p for p in load_pairs(infer_dir, sorted({r["level"] for r in pick}), sorted({r["model"] for r in pick}))}
    out = []
    for r in pick:
        p = pairs[r["id"]]
        work = os.path.join(work_root, "spot_" + hashlib.sha1(p["id"].encode()).hexdigest()[:12])
        os.makedirs(work, exist_ok=True)
        _, new_text = replaced_text(p, bench_root)
        old_f, new_f, flags, _ = full_files(p, bench_root, work_root, work, new_text)
        cmd = [sys.executable, "-m", "mcdc.cbmc_equiv", old_f, new_f, p["func"], "--random", str(inputs), "--seed", "1",
               *[f"-f{f}" for f in flags]]
        try:
            pr = subprocess.run(cmd, cwd=PRODUCT, capture_output=True, text=True, timeout=timeout + 60)
            res = json.loads(pr.stdout) if pr.returncode == 0 else {"error": (pr.stderr.strip().splitlines() or ["?"])[-1]}
        except subprocess.TimeoutExpired:
            res = {"error": "timeout"}
        res.update(id=r["id"], func=f"{r['path']}:{r['func']}")
        print(json.dumps(res), flush=True)
        out.append(res)
    return {"how": f"{len(pick)} pairs drawn with random.Random({seed}) from the {len(proven)} CBMC-proven pairs; "
                   f"{inputs} biased random inputs each (25% zero bytes, 10% 0xff, 15% small, 50% uniform), each input in a "
                   "forked child of one sandboxed process (fresh globals), built with -fwrapv -fsanitize=bounds; inputs on "
                   "which the original does not return normally are skipped.", "rows": out}


def merge_results(paths):
    ds = [json.load(open(p)) for p in paths]
    d = ds[0]
    rows = {r["id"]: r for r in d["rows"]}
    for e in ds[1:]:
        for k, v in e["baseline"].items():
            if d["baseline"].get(k, v) != v:
                raise SystemExit(f"baseline mismatch for {k}")
            d["baseline"][k] = v
        rows.update((r["id"], r) for r in e["rows"])  # a later file (e.g. an --ids rerun) replaces earlier rows
        for k in ("levels", "models"):
            d["meta"][k] = sorted(set(d["meta"][k]) | set(e["meta"][k]), key=lambda x: (x != "model2", x))
    d["rows"] = list(rows.values())
    if len(ds) > 1:
        d["meta"]["command"] = "` + `".join(dict.fromkeys(e["meta"]["command"] for e in ds)) + \
            f"` (chunks merged with `--rerender {' '.join(os.path.basename(p) for p in paths)}`)"
    return d


def git_head(d):
    try:
        return subprocess.run(["git", "-C", d, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()[:12]
    except Exception:
        return "?"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--infer-dir")
    ap.add_argument("--bench-root")
    ap.add_argument("--levels", nargs="+", default=["O0", "O1", "O2", "O3"])
    ap.add_argument("--models", nargs="+", default=["model2"])
    ap.add_argument("--backend", choices=["proofline", "cbmc", "both", "alive2", "all"], default="proofline")
    ap.add_argument("--jobs", type=int, default=os.cpu_count() or 4)
    ap.add_argument("--offset", type=int, default=0)
    ap.add_argument("--limit", type=int)
    ap.add_argument("--ids", nargs="+", help="only these pair ids (e.g. O3/model2/123); merge with --rerender old new")
    ap.add_argument("--timeout", type=int, default=120)
    ap.add_argument("--no-tests", action="store_true")
    ap.add_argument("--work", default=None)
    ap.add_argument("--md")
    ap.add_argument("--json")
    ap.add_argument("--rerender", nargs="+", help="re-summarise (and merge) existing --json results (no checking, no tests)")
    ap.add_argument("--spot-check", type=int, help="with --rerender: random differential test on N CBMC-proven pairs")
    ap.add_argument("--note", help="with --rerender: analyst note to put in the report (text or @file)")
    a = ap.parse_args(argv)
    if a.rerender:
        d = merge_results(a.rerender)
        if a.note:
            d["meta"]["note"] = open(a.note[1:]).read().strip() if a.note.startswith("@") else a.note
        if a.spot_check:
            work_root = a.work or tempfile.mkdtemp(prefix="equiv_external_")
            d["meta"]["spot_check"] = spot_check(d, os.path.abspath(a.bench_root), os.path.abspath(a.infer_dir),
                                                 work_root, a.spot_check)
        hybrid = any(r.get("cbmc") for r in d["rows"])
        s = summarise_hybrid(d["rows"], d["baseline"]) if hybrid else summarise(d["rows"], d["baseline"])
        d["summary"] = s
        md = to_md_hybrid(d["rows"], s, d["meta"]) if hybrid else to_md(d["rows"], s, d["meta"])
        if a.md:
            with open(a.md, "w") as fh:
                fh.write(md)
        if a.json:
            with open(a.json, "w") as fh:
                json.dump(d, fh, indent=1)
        print(md.split("## Supported pairs")[0].split("## Divergences")[0])
        return
    bench_root, infer_dir = os.path.abspath(a.bench_root), os.path.abspath(a.infer_dir)
    pairs = load_pairs(infer_dir, a.levels, a.models)
    pairs = pairs[a.offset: a.offset + a.limit if a.limit else None]
    if a.ids:
        pairs = [p for p in pairs if p["id"] in set(a.ids)]
    work_root = a.work or tempfile.mkdtemp(prefix="equiv_external_")
    stub_dir = os.path.join(work_root, "stubs")
    write_stubs(stub_dir)
    lib = None if a.no_tests else build_libmin(bench_root, work_root)
    baseline = {} if a.no_tests else baseline_tests(pairs, bench_root, lib)
    with cf.ThreadPoolExecutor(a.jobs) as ex:
        rows = list(ex.map(lambda p: process(p, bench_root, stub_dir, work_root, lib, not a.no_tests, a.timeout,
                                             a.backend), pairs))
    meta = {"date": time.strftime("%Y-%m-%d"), "levels": a.levels, "models": a.models, "backend": a.backend,
            "command": "python3 -m mcdc.equiv_external " + " ".join(argv if argv is not None else sys.argv[1:]),
            "infer_commit": git_head(infer_dir), "bench_commit": git_head(bench_root)}
    if a.backend == "proofline":
        s = summarise(rows, baseline)
        md = to_md(rows, s, meta)
    else:
        s = summarise_hybrid(rows, baseline)
        md = to_md_hybrid(rows, s, meta)
    if a.md:
        with open(a.md, "w") as fh:
            fh.write(md)
    if a.json:
        with open(a.json, "w") as fh:
            json.dump({"meta": meta, "summary": s, "baseline": baseline, "rows": rows}, fh, indent=1)
    print(md.split("## Supported pairs")[0].split("## Divergences")[0])


if __name__ == "__main__":
    main()
