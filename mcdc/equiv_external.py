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

usage:
  python3 -m mcdc.equiv_external --infer-dir DIR --bench-root DIR [--levels O0 O1 O2 O3] [--models model2]
         [--jobs N] [--limit N] [--no-tests] [--md out/equiv_external.md] [--json out/equiv_external.json]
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
def process(pair, bench_root, stub_dir, work_root, lib, do_tests, timeout):
    res = {k: pair[k] for k in ("id", "level", "model", "path", "func")}
    res.update(verdict=None, reason="", stage="", tests=None, note="", counterexample=None, old_value=None, new_value=None)
    work = os.path.join(work_root, hashlib.sha1(pair["id"].encode()).hexdigest()[:12])
    os.makedirs(work, exist_ok=True)
    new_text = None
    t0 = time.time()
    try:
        old_c, new_c, notes, new_text = build_tus(pair, bench_root, stub_dir, work)
        res["note"] = "; ".join(notes)
        r = run_equiv(old_c, new_c, pair["func"], timeout)
        res["verdict"] = r["verdict"]
        res["stage"] = "checker"
        res["reason"] = r.get("note", "")
        for k in ("counterexample", "old_value", "new_value", "native_confirmed"):
            res[k] = r.get(k)
    except LookupError as e:
        res["verdict"], res["stage"], res["reason"] = "unsupported", "extract", str(e).strip("'\"")
    if do_tests:
        if new_text is None:
            span = find_function(open(os.path.join(bench_root, pair["path"]), errors="replace").read(), pair["orig"])
            if span is not None and strip_fences(pair["new"]).strip():
                text = open(os.path.join(bench_root, pair["path"]), errors="replace").read()
                new_text = text[:span[0]] + strip_fences(pair["new"]).strip() + "\n" + text[span[1]:]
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
    ap.add_argument("--jobs", type=int, default=os.cpu_count() or 4)
    ap.add_argument("--limit", type=int)
    ap.add_argument("--timeout", type=int, default=120)
    ap.add_argument("--no-tests", action="store_true")
    ap.add_argument("--work", default=None)
    ap.add_argument("--md")
    ap.add_argument("--json")
    ap.add_argument("--rerender", help="re-summarise an existing --json result (no checking, no tests)")
    a = ap.parse_args(argv)
    if a.rerender:
        d = json.load(open(a.rerender))
        s = summarise(d["rows"], d["baseline"])
        d["summary"] = s
        md = to_md(d["rows"], s, d["meta"])
        if a.md:
            with open(a.md, "w") as fh:
                fh.write(md)
        if a.json:
            with open(a.json, "w") as fh:
                json.dump(d, fh, indent=1)
        print(md.split("## Supported pairs")[0])
        return
    bench_root, infer_dir = os.path.abspath(a.bench_root), os.path.abspath(a.infer_dir)
    pairs = load_pairs(infer_dir, a.levels, a.models)[: a.limit]
    work_root = a.work or tempfile.mkdtemp(prefix="equiv_external_")
    stub_dir = os.path.join(work_root, "stubs")
    write_stubs(stub_dir)
    lib = None if a.no_tests else build_libmin(bench_root, work_root)
    baseline = {} if a.no_tests else baseline_tests(pairs, bench_root, lib)
    with cf.ThreadPoolExecutor(a.jobs) as ex:
        rows = list(ex.map(lambda p: process(p, bench_root, stub_dir, work_root, lib, not a.no_tests, a.timeout), pairs))
    s = summarise(rows, baseline)
    meta = {"date": time.strftime("%Y-%m-%d"), "levels": a.levels, "models": a.models,
            "command": "python3 -m mcdc.equiv_external " + " ".join(argv if argv is not None else sys.argv[1:]),
            "infer_commit": git_head(infer_dir), "bench_commit": git_head(bench_root)}
    md = to_md(rows, s, meta)
    if a.md:
        with open(a.md, "w") as fh:
            fh.write(md)
    if a.json:
        with open(a.json, "w") as fh:
            json.dump({"meta": meta, "summary": s, "baseline": baseline, "rows": rows}, fh, indent=1)
    print(md.split("## Supported pairs")[0])


if __name__ == "__main__":
    main()
