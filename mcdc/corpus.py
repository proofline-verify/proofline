"""Real-world corpus harness (H5 north-star metric).

Question answered: what fraction of the functions in a public C code base can the
engine analyse END-TO-END — parsed, symbolically executed, MC/DC objectives solved,
vectors executed under clang's MC/DC instrumentation — with 0 unexplained oracle gaps?

Pipeline per source file (all inputs are untrusted public code; nothing is executed
except the generated harness, which calls only the analysed function):
  1. clang -E with the project's include dirs/defines -> one flat translation unit.
     Line markers record which flat lines come from the .c file itself (denominator =
     function definitions in the .c file, not header inlines). Markers are then blanked,
     so the oracle (clang) and our parser (pycparser) see byte-identical line numbers.
  2. sanitize GNU extensions for pycparser (length-preserving) and parse; any top-level
     declaration pycparser rejects is blanked and parsing retried ("parse_failed").
  3. per function: FuncModel + solve, then harness.measure() on that function alone,
     with gaps restricted to the function's line span and reconciled against proofs.

Each function ends in exactly one funnel bucket (see BUCKETS). Usage:
  python3 -m mcdc.corpus --root CLONE --name osal --src 'src/os/shared/src/*.c' \
      -I src/os/inc ... --json out/corpus_osal.json --md out/corpus_osal.md
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import glob
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from collections import Counter

BUCKETS = ["ok", "ok_trivial", "preprocess_failed", "parse_failed", "unsupported", "stubbed_calls", "model_mismatch",
           "solver_unknown", "oracle_error", "unexplained_gaps", "timeout"]
OK = ("ok", "ok_trivial")

CLANG = os.environ.get("CLANG", "clang")

# ---------------------------------------------------------------- preprocessing

_MARK = re.compile(r'^#\s*(\d+)\s+"((?:[^"\\]|\\.)*)"')


def preprocess(src_path: str, includes: list[str], defines: list[str]) -> tuple[str, set[int]]:
    """Return (flat_text_without_markers, set of 1-based flat lines that belong to src_path)."""
    cmd = [CLANG, "-E", "-w", "-std=gnu11"] + [f"-I{i}" for i in includes] + [f"-D{d}" for d in defines] + [src_path]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        raise RuntimeError((r.stderr.strip().splitlines() or ["clang -E failed"])[0][:200])
    own, out, cur = set(), [], None
    target = os.path.abspath(src_path)
    for i, ln in enumerate(r.stdout.split("\n"), 1):
        m = _MARK.match(ln)
        if m:
            cur = os.path.abspath(m.group(2)) == target
            out.append("")
            continue
        if ln.lstrip().startswith("#"):  # #pragma etc.
            out.append("")
            continue
        if cur:
            own.add(i)
        out.append(ln)
    return "\n".join(out), own


# ---------------------------------------------------------------- sanitizing / chunking

_BLANK_WORDS = ["__extension__", "__restrict__", "__restrict", "_Noreturn", "__inline__", "__inline",
                "__volatile__", "__signed__", "__const", "_Thread_local", "__thread"]
_REPL = {"__inline__": "inline", "__inline": "inline", "__volatile__": "volatile", "__signed__": "signed",
         "__const": "const", "__builtin_va_list": "int"}
_PAREN_KW = ["__attribute__", "__asm__", "__asm", "__declspec", "_Alignas", "__alignof__"]


def _pad(word: str, repl: str) -> str:
    return repl + " " * (len(word) - len(repl))


def sanitize(text: str) -> str:
    """Length- and newline-preserving removal of GNU extensions pycparser cannot parse."""
    for w in _BLANK_WORDS + ["__builtin_va_list"]:
        text = re.sub(rf"\b{w}\b", lambda m: _pad(m.group(0), _REPL.get(m.group(0), "")), text)
    for kw in _PAREN_KW:
        out, i = [], 0
        for m in re.finditer(rf"\b{kw}\b", text):
            if m.start() < i:
                continue
            j = m.end()
            while j < len(text) and text[j] in " \t\n":
                j += 1
            if j >= len(text) or text[j] != "(":
                continue
            depth, k = 0, j
            while k < len(text):
                depth += text[k] == "("
                depth -= text[k] == ")"
                k += 1
                if depth == 0:
                    break
            out.append(text[i:m.start()])
            out.append(re.sub(r"[^\n]", " ", text[m.start():k]))
            i = k
        out.append(text[i:])
        text = "".join(out)
    return text


def chunks(text: str) -> list[dict]:
    """Split a flat TU into top-level declarations: [{start, end (1-based lines), func: bool, a, b (offsets)}]."""
    res, depth, paren, start, i, n = [], 0, 0, 0, 0, len(text)
    func_body = False
    line_at = _line_index(text)
    while i < n:
        c = text[i]
        if c in "\"'":
            q, i = c, i + 1
            while i < n and text[i] != q:
                i += 2 if text[i] == "\\" else 1
        elif c == "(":
            paren += 1
        elif c == ")":
            paren -= 1
        elif c == "{":
            if depth == 0 and paren == 0:
                prev = text[start:i].rstrip()
                func_body = prev.endswith(")")
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0 and func_body:
                res.append(_mk(text, start, i + 1, True, line_at))
                start, func_body = i + 1, False
        elif c == ";" and depth == 0 and paren == 0:
            res.append(_mk(text, start, i + 1, False, line_at))
            start = i + 1
        i += 1
    return [c for c in res if c["text"].strip()]


def _line_index(text):
    starts = [0] + [m.end() for m in re.finditer("\n", text)]
    import bisect
    return lambda off: bisect.bisect_right(starts, off)


def _mk(text, a, b, func, line_at):
    seg = text[a:b]
    lead = len(seg) - len(seg.lstrip())
    return {"a": a + lead, "b": b, "start": line_at(a + lead), "end": line_at(b - 1), "func": func, "text": seg}


def func_name(chunk_text: str) -> str:
    head = chunk_text.split("{", 1)[0]
    m = re.findall(r"([A-Za-z_]\w*)\s*\(", head)
    return m[0] if m else "?"


def parse_tolerant(text: str, max_iters: int = 400):
    """Parse with pycparser; blank any top-level chunk it rejects and retry.
    Returns (ast, dropped_chunks)."""
    from pycparser import c_parser
    try:
        from pycparser.c_parser import ParseError
    except ImportError:  # pycparser < 3
        from pycparser.plyparser import ParseError
    from .symexec import PRELUDE
    cs = chunks(text)
    dropped = []
    buf = list(text)
    for _ in range(max_iters):
        cur = "".join(buf)
        try:
            ast = c_parser.CParser().parse(PRELUDE.replace("\n", " ") + "\n#line 1\n" + cur, filename="<src>")
            return ast, dropped
        except ParseError as e:
            m = re.search(r":(\d+):(\d+)", str(e))
            if not m:
                raise
            ln = int(m.group(1))
            hit = [c for c in cs if c["start"] <= ln <= c["end"] and c not in dropped]
            if not hit:  # error just after a chunk (e.g. at its first token): take the next chunk
                hit = [c for c in cs if c["start"] >= ln and c not in dropped][:1]
            if not hit:
                raise
            c = hit[0]
            c["error"] = str(e).split(": ", 1)[-1][:120]
            dropped.append(c)
            for k in range(c["a"], c["b"]):
                if buf[k] != "\n":
                    buf[k] = " "
    raise RuntimeError("parse retry budget exhausted")


# ---------------------------------------------------------------- per-file analysis

def _norm_reason(r: str) -> str:
    r = re.sub(r"'[^']*'", "'X'", r)
    r = re.sub(r"unknown identifier \S+", "unknown identifier (global/macro/enum)", r)
    return r


def analyze_file(src_path: str, includes: list[str], defines: list[str], unroll: int = 4, emit=None) -> list[dict]:
    """Analyse every function defined in src_path. emit(rec) is called per function (streaming)."""
    from . import harness
    from .mcdc import solve
    from .symexec import CTypes, FuncModel, Unsupported, collect_typedefs
    recs = []

    def put(rec):
        rec["file"] = src_path
        recs.append(rec)
        if emit:
            emit(rec)

    try:
        flat, own = preprocess(src_path, includes, defines)
    except Exception as e:  # noqa: BLE001
        put({"function": "*", "bucket": "preprocess_failed", "reason": str(e)})
        return recs
    clean = sanitize(flat)
    own_funcs = [c for c in chunks(clean) if c["func"] and c["start"] in own]
    try:
        ast, dropped = parse_tolerant(clean)
    except Exception as e:  # noqa: BLE001
        for c in own_funcs:
            put({"function": func_name(c["text"]), "bucket": "parse_failed", "reason": str(e)[:160], "line": c["start"]})
        return recs
    from pycparser import c_ast
    tdefs = collect_typedefs(ast)
    types = CTypes(ast)
    spans = {c["start"]: c for c in own_funcs}
    parsed = {f.decl.coord.line: f for f in ast.ext if isinstance(f, c_ast.FuncDef) and f.decl.coord}
    dropped_starts = {c["start"]: c for c in dropped}
    lines = flat.split("\n")
    with tempfile.TemporaryDirectory() as td:
        flat_path = os.path.join(td, os.path.basename(src_path))
        with open(flat_path, "w") as fh:
            fh.write(flat)
        for start, c in sorted(spans.items()):
            name = func_name(c["text"])
            if start in dropped_starts:
                put({"function": name, "bucket": "parse_failed", "reason": dropped_starts[start].get("error", ""), "line": start})
                continue
            f = next((parsed[ln] for ln in range(c["start"], c["end"] + 1) if ln in parsed), None)
            if f is None:
                put({"function": name, "bucket": "parse_failed", "reason": "function not found in AST", "line": start})
                continue
            put(_analyze_func(f, c, lines, (tdefs, types), flat_path, unroll, FuncModel, Unsupported, solve, harness))
    return recs


def _analyze_func(f, span, lines, tdefs, flat_path, unroll, FuncModel, Unsupported, solve, harness) -> dict:
    t0 = time.time()
    rec = {"function": f.decl.name, "line": span["start"]}
    try:
        tdefs, types = tdefs if isinstance(tdefs, tuple) else (tdefs, None)
        fm = FuncModel(f, lines, unroll=unroll, typedefs=tdefs, types=types).run()
        res = solve(fm, timeout_ms=5000)
    except Unsupported as e:
        return {**rec, "bucket": "unsupported", "reason": _norm_reason(str(e)), "detail": str(e)[:160]}
    except RecursionError:
        return {**rec, "bucket": "unsupported", "reason": "recursion depth (expression too deep)"}
    rec.update(decisions=len(fm.order), objectives=len(res.objectives), tests=len(res.tests),
               truncated=res.truncated,
               status=dict(Counter(o.status for o in res.objectives)))
    if fm.stubs or any(ct == "stub" for _, ct in res.params):
        # any call (even with unused result) or uninitialised read: executing it would run real,
        # uncontrolled code. Controllable stubs are backlog item 3.
        return {**rec, "bucket": "stubbed_calls", "reason": "calls / uninitialised reads modelled as free inputs; not executable without stubs", "seconds": round(time.time() - t0, 2)}
    if any(o.status == "unknown" for o in res.objectives):
        return {**rec, "bucket": "solver_unknown", "seconds": round(time.time() - t0, 2)}
    if not fm.order:
        return {**rec, "bucket": "ok_trivial", "seconds": round(time.time() - t0, 2)}
    calls = [(res.func, fm.ret_type, fm.call_args(t), fm.stub_setup(t)) for t in res.tests]
    rec["stubbed_callees"] = sorted(fm.calls)
    try:
        m = harness.measure(flat_path, calls, link_unresolved=True, run_timeout=20, prelude=fm.stub_prelude())
    except Exception as e:  # noqa: BLE001
        err = getattr(e, "stderr", "") or str(e)
        return {**rec, "bucket": "oracle_error", "reason": (str(err).strip().splitlines() or [""])[-1][:160], "seconds": round(time.time() - t0, 2)}
    mism = []
    if fm.ret_type != "void" and fm.paths <= 512:
        for t, o in zip(res.tests, m["outputs"]):
            exp = fm.predict(t)
            if exp is not None and int(o[1]) != _as_ret(exp, fm):
                mism.append({"test": t, "model": exp, "observed": o[1]})
    if mism:
        return {**rec, "bucket": "model_mismatch", "detail": str(mism[0])[:200], "seconds": round(time.time() - t0, 2)}
    gaps = [g for g in m["gaps"] if span["start"] <= g["line"] <= span["end"]]
    unexplained = []
    by_line = {}
    for d in fm.order:
        by_line.setdefault(d.line, []).append(d)
    for g in gaps:
        hit = None
        for d in by_line.get(g["line"], []):
            if len(d.leaves) > g["cond"]:
                objs = [o for o in res.objectives if o.decision == d.id]
                hit = objs[g["cond"]]
        if not (hit and hit.status != "covered"):
            unexplained.append(g)
    rec.update(oracle_gaps=len(gaps), unexplained=unexplained, seconds=round(time.time() - t0, 2))
    return {**rec, "bucket": "unexplained_gaps" if unexplained else "ok"}


def _as_ret(v, fm):
    """Model value narrowed to the C return type, as printed by the harness via (long long)."""
    try:
        bits, signed = fm._tinfo(fm.ret_type)
    except Exception:  # noqa: BLE001
        return v
    v &= (1 << bits) - 1
    return v - (1 << bits) if signed and v >= (1 << (bits - 1)) else v


# ---------------------------------------------------------------- project configuration

def configure_file(template: str, cmake_defaults: str, out: str, extra: dict | None = None):
    """Minimal CMake configure_file(): values from `set(NAME VALUE ...)` lines of a defaults file
    (+ `extra`), substituting @NAME@ and #cmakedefine NAME. Used to build e.g. OSAL's osconfig.h."""
    vals = {}
    for m in re.finditer(r"^\s*set\((\w+)\s+(\"[^\"]*\"|\S+)", open(cmake_defaults).read(), re.M):
        vals[m.group(1)] = m.group(2).strip('"').rstrip(")")
    vals.update(extra or {})
    txt = open(template).read()
    txt = re.sub(r"@(\w+)@", lambda m: str(vals.get(m.group(1), "")), txt)

    def cmdef(m):
        v = vals.get(m.group(1), "")
        on = str(v).upper() not in ("", "0", "FALSE", "OFF", "NO", "N")
        return f"#define {m.group(1)}" if on else f"/* #undef {m.group(1)} */"
    txt = re.sub(r"^#cmakedefine\s+(\w+).*$", cmdef, txt, flags=re.M)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    open(out, "w").write(txt)


# ---------------------------------------------------------------- driver

def _worker_cmd(src, includes, defines, unroll):
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return [sys.executable, "-I", "-c",
            f"import sys; sys.path.insert(0, {here!r}); from mcdc.corpus import _worker_main; _worker_main()",
            json.dumps({"src": src, "includes": includes, "defines": defines, "unroll": unroll})]


def _worker_main():
    cfg = json.loads(sys.argv[1])
    analyze_file(cfg["src"], cfg["includes"], cfg["defines"], cfg["unroll"],
                 emit=lambda r: print(json.dumps(r), flush=True))


def run_file_isolated(src, includes, defines, unroll=4, timeout=300) -> list[dict]:
    """Analyse one file in a child process; on timeout keep the functions already reported."""
    try:
        r = subprocess.run(_worker_cmd(src, includes, defines, unroll), capture_output=True, text=True, timeout=timeout)
        out, err = r.stdout, r.stderr if r.returncode else ""
    except subprocess.TimeoutExpired as e:
        out = e.stdout.decode() if isinstance(e.stdout, bytes) else (e.stdout or "")
        err = "timeout"
    recs = [json.loads(ln) for ln in out.splitlines() if ln.startswith("{")]
    if err:
        # count unreported functions of this file as timeout / crash
        try:
            flat, own = preprocess(src, includes, defines)
            seen = {r.get("line") for r in recs}
            for c in chunks(sanitize(flat)):
                if c["func"] and c["start"] in own and c["start"] not in seen:
                    recs.append({"file": src, "function": func_name(c["text"]), "line": c["start"],
                                 "bucket": "timeout" if err == "timeout" else "oracle_error",
                                 "reason": "file timeout" if err == "timeout" else err.strip().splitlines()[-1][:160]})
        except Exception:  # noqa: BLE001
            pass
    return recs


def summarize(recs: list[dict]) -> dict:
    funcs = [r for r in recs if r["function"] != "*"]
    b = Counter(r["bucket"] for r in funcs)
    n = len(funcs)
    ok = b["ok"] + b["ok_trivial"]
    reasons = Counter(r.get("reason", "") for r in funcs if r["bucket"] == "unsupported")
    parse_err = Counter(r.get("reason", "")[:60] for r in funcs if r["bucket"] == "parse_failed")
    return {
        "functions": n,
        "files_preprocess_failed": sum(1 for r in recs if r["bucket"] == "preprocess_failed"),
        "buckets": {k: b[k] for k in BUCKETS if b[k]},
        "analyzable_pct": round(100.0 * ok / n, 1) if n else None,
        "analyzable_nontrivial_pct": round(100.0 * b["ok"] / n, 1) if n else None,
        "unexplained_gap_functions": b["unexplained_gaps"],
        "ok_with_stubs": sum(1 for r in funcs if r["bucket"] in ("ok", "ok_trivial") and r.get("stubbed_callees")),
        "model_mismatch_functions": b["model_mismatch"],
        "top_unsupported": reasons.most_common(12),
        "top_parse_errors": parse_err.most_common(5),
    }


def run_corpus(root, name, src_globs, includes, defines, exclude=None, unroll=4, jobs=4, timeout=300):
    files = sorted({p for g in src_globs for p in glob.glob(os.path.join(root, g), recursive=True)})
    if exclude:
        files = [p for p in files if not re.search(exclude, os.path.relpath(p, root))]
    incs = [i if os.path.isabs(i) else os.path.join(root, i) for i in includes]
    recs = []
    t0 = time.time()
    with cf.ThreadPoolExecutor(jobs) as ex:
        for rs in ex.map(lambda p: run_file_isolated(p, incs, defines, unroll, timeout), files):
            recs += rs
    for r in recs:
        r["file"] = os.path.relpath(r["file"], root)
    rev = subprocess.run(["git", "-C", root, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    return {"corpus": name, "commit": rev or "unknown", "files": len(files), "seconds": round(time.time() - t0, 1),
            "summary": summarize(recs), "records": recs}


def to_markdown(rep: dict) -> str:
    s = rep["summary"]
    out = [f"# Corpus run: {rep['corpus']} @ {rep['commit'][:12]}", "",
           f"{rep['files']} files, {s['functions']} functions defined in them, {rep['seconds']} s.", "",
           f"**Analyzable end-to-end with 0 unexplained oracle gaps: {s['analyzable_pct']}%** "
           f"(non-trivial, i.e. with >= 1 decision: {s['analyzable_nontrivial_pct']}%). "
           f"Functions with unexplained gaps: {s['unexplained_gap_functions']}.", "",
           "| Bucket | Functions |", "|---|---|"]
    out += [f"| {k} | {v} |" for k, v in s["buckets"].items()]
    out += ["", "## Top unsupported constructs", "", "| Reason | Functions |", "|---|---|"]
    out += [f"| {r} | {n} |" for r, n in s["top_unsupported"]]
    if s["top_parse_errors"]:
        out += ["", "## Top parse errors", ""] + [f"- {n} x `{r}`" for r, n in s["top_parse_errors"]]
    oks = [r for r in rep["records"] if r["bucket"] == "ok"]
    if oks:
        out += ["", "## Verified non-trivial functions", "", "| File | Function | Decisions | Tests | Oracle gaps (all explained) |", "|---|---|---|---|---|"]
        out += [f"| {r['file']} | `{r['function']}` | {r['decisions']} | {r['tests']} | {r['oracle_gaps']} |" for r in oks]
    return "\n".join(out) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("--src", action="append", required=True, help="glob relative to root (repeatable)")
    ap.add_argument("-I", dest="inc", action="append", default=[])
    ap.add_argument("-D", dest="defs", action="append", default=[])
    ap.add_argument("--exclude", help="regex on relative path")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--timeout", type=int, default=300)
    ap.add_argument("--json")
    ap.add_argument("--md")
    a = ap.parse_args(argv)
    rep = run_corpus(a.root, a.name, a.src, a.inc, a.defs, a.exclude, jobs=a.jobs, timeout=a.timeout)
    if a.json:
        json.dump(rep, open(a.json, "w"), indent=1)
    md = to_markdown(rep)
    if a.md:
        open(a.md, "w").write(md)
    print(json.dumps(rep["summary"], indent=1))


if __name__ == "__main__":
    main()
