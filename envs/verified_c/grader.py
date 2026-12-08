"""Grader for the verified C rewrite environment: candidate function vs the task's reference, by equivalence checking.

grade(task, candidate_source) -> {"reward", "verdict", "detail", "seconds", "backend", "counterexample", "assumptions"}

Pipeline (stops at the first decisive verdict):
  0. extract the C code (markdown fences stripped); static screen (no #include outside a small allowlist of standard
     headers, no other file-reaching directive, no inline asm, no __CPROVER/_Pragma tokens);
  1. compile the candidate TU (task context + candidate) with clang, INSIDE mcdc.sandbox (rlimits, no network,
     scratch cwd). Compile failure -> reward 0;
  2. symbol screen: the candidate object may only reference external symbols the reference itself references, plus
     memcpy/memset/memmove/memcmp (emitted by compilers for aggregate copies). Anything else (I/O, files, system
     calls, randomness) -> reward 0, verdict "rejected";
  3. (D-020) native lockstep differential first (diffstage.py: mcdc.differential inside mcdc.sandbox, ~10 s CPU); a
     difference that the semantic check (mcdc.cbmc_equiv.validate) calls valid -> "different", reward 0, done;
  4. only candidates with no valid find: Alive2 backend (python -m mcdc.alive_equiv), then the CBMC backend
     (python -m mcdc.cbmc_equiv), each in its own process group with a hard wall-clock limit. Both backends compile the two versions as separate translation
     units with the candidate's symbols renamed, and run native code (counterexample replay, differential testing)
     only through mcdc.sandbox.

Reward (mode="default"): proven -> 1; bounded -> `bounded_reward` (default 1, flagged "bounded"). mode="strict":
proven -> 1, bounded -> None (not accepted). A bounded accept can be wrong beyond the bound (EqBench REVE/triangularMod
is such a case; the engine's beyond-bound differential reduces but does not remove this). different -> 0 (with the
counterexample the engine confirmed natively and checked for undefined behaviour under CBMC's model); compile error or
rejected -> 0; inconclusive / unsupported -> None (no decision: excluded from scoring, never a pass).

The reference and the grader are never placed where the candidate is compiled or run: every grade uses a fresh
private temporary directory holding only the two TUs, and native runs execute in another scratch directory.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PRODUCT = os.path.dirname(os.path.dirname(HERE))
if PRODUCT not in sys.path:
    sys.path.insert(0, PRODUCT)

from mcdc import sandbox  # noqa: E402
from mcdc.cbmc_equiv import LENIENT, run_group  # noqa: E402

CLANG = os.environ.get("CLANG", "clang")
DECIDED = ("proven", "bounded", "different")
ALLOWED_HEADERS = {"stdint.h", "stddef.h", "stdbool.h", "limits.h", "string.h", "stdlib.h", "math.h", "float.h",
                   "inttypes.h"}
ALLOWED_EXTERNS = {"memcpy", "memset", "memmove", "memcmp"}
FORBIDDEN = [
    (re.compile(r"^\s*#\s*include\b\s*([<\"]?)([^>\"\n]*)", re.M), "include"),
    (re.compile(r"^\s*#\s*(embed|line|pragma|import|include_next)\b", re.M), "directive"),
    (re.compile(r"\b(asm|__asm|__asm__|_Pragma|__has_include|__has_include_next|__has_embed)\b"), "token"),
    (re.compile(r"__CPROVER"), "token"),
]


_TOKENS = re.compile(r'"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'|/\*.*?\*/|//[^\n]*', re.S)


def extract_code(text):
    """The C code of a model completion: the last ```c fenced block if any, else the whole text."""
    blocks = re.findall(r"```(?:c|C|cpp|c\+\+)?[ \t]*\n(.*?)```", text or "", re.S)
    return (blocks[-1] if blocks else (text or "")).strip() + "\n"


def screen(code):
    """None if acceptable, else the reason for rejection."""
    # see what the preprocessor sees: line splices removed, comments replaced by a space (so `/**/#include` is
    # caught), the %: digraph and the ??= trigraph read as #
    code = re.sub(r"\\[ \t]*\n", "", code)
    code = _TOKENS.sub(lambda m: " " if m.group(0).startswith("/") else m.group(0), code)
    code = code.replace("%:", "#").replace("??=", "#")
    for rx, kind in FORBIDDEN:
        for m in rx.finditer(code):
            if kind == "include":
                if m.group(1) == "<" and m.group(2).strip() in ALLOWED_HEADERS:
                    continue
                return f"#include {m.group(1)}{m.group(2)} is not allowed (standard headers: {', '.join(sorted(ALLOWED_HEADERS))})"
            return f"'{m.group(0).strip()}' is not allowed"
    return None


def _undefined(path, td):
    """(compile error or None, set of undefined external symbols) for a TU; compiled inside the sandbox."""
    o = os.path.join(td, os.path.basename(path)[:-2] + ".o")
    try:
        r = sandbox.run([CLANG, "-c", "-w", "-std=gnu11", *LENIENT, "-O0", path, "-o", o], capture_output=True,
                        text=True, timeout=60, env={"PATH": "/usr/bin:/bin"})
    except subprocess.TimeoutExpired:
        return "compiler timeout", set()
    if r.returncode:
        err = next((ln for ln in r.stderr.splitlines() if "error" in ln), r.stderr.strip()[:200] or "?")
        return err.replace(td + "/", "")[:300], set()
    nm = subprocess.run(["nm", "--undefined-only", o], capture_output=True, text=True)
    return None, {ln.split()[-1] for ln in nm.stdout.splitlines() if ln.strip()}


def _backend(mod, ref, cand, func, timeout, extra_args=()):
    cmd = [sys.executable, "-m", mod, ref, cand, func, "--timeout", str(timeout), *extra_args]
    try:
        r = run_group(cmd, timeout + 60, cwd=PRODUCT)
    except subprocess.TimeoutExpired:
        return {"verdict": "inconclusive", "note": f"{mod}: hard timeout ({timeout + 60}s)"}
    if r.returncode != 0:
        return {"verdict": "unsupported", "note": f"{mod} error: {(r.stderr.strip().splitlines() or ['?'])[-1][:200]}"}
    try:
        return json.loads(r.stdout)
    except json.JSONDecodeError:
        return {"verdict": "unsupported", "note": f"{mod}: unreadable output"}


def _cex(res):
    c = res.get("counterexample")
    if isinstance(c, dict):
        c = ", ".join(f"{k}={v}" for k, v in c.items())
    if res.get("old_value") is not None:
        c = f"{c or ''} -> reference={res.get('old_value')}, candidate={res.get('new_value')}".strip()
    return c


DIFF_TIMEOUT = 90  # wall-clock limit of the differential stage (its own CPU budget is ~10 s plus the semantic check)


def _diffstage(ref, cand, func):
    cmd = [sys.executable, os.path.join(HERE, "diffstage.py"), ref, cand, func]
    try:
        r = run_group(cmd, DIFF_TIMEOUT, cwd=PRODUCT)
    except subprocess.TimeoutExpired:
        return {"status": "not-run", "note": f"differential stage: hard timeout ({DIFF_TIMEOUT}s)"}
    try:
        return json.loads(r.stdout)
    except json.JSONDecodeError:
        return {"status": "not-run", "note": "differential stage error: "
                + ((r.stderr.strip().splitlines() or ["?"])[-1])[:200]}


# ------------------------------------------------------------------------------------------ anti-vacuity guard
# Minimum share of the guard's random inputs on which the reference returns normally. Fixed on the DEV split only
# (results.md): dev references that are not vacuous go down to 0.15% (weekday/dayOfWeek: valid dates only) and 0%
# (graph-tests/addEdge_DFS: indices must be in range, which random 32-bit values almost never are), so the share does
# not separate narrow input domains from vacuity; the threshold only requires that the native cross-check executed
# the reference at least once (1 in 10,000). Coverage (step 1) is the actual anti-vacuity check.
UB_FREE_MIN = 1e-4
GUARD_RANDOM_N, GUARD_RANDOM_ELEMS, GUARD_RANDOM_TIMEOUT = 10000, 256, 120
LADDER = (33, 32)  # bounds used for the coverage of accepts that come from Alive2 (no bounds of its own)
_COV_CACHE = {}


def _cli(args, timeout):
    try:
        r = run_group([sys.executable, "-m", "mcdc.cbmc_equiv", *args], timeout, cwd=PRODUCT)
    except subprocess.TimeoutExpired:
        return {"error": f"hard timeout ({timeout}s)"}
    try:
        return json.loads(r.stdout)
    except json.JSONDecodeError:
        return {"error": ((r.stderr.strip().splitlines() or ["?"])[-1])[:200]}


def reference_coverage(ref, func, unwind, elems, timeout=90):
    """Location coverage of the reference under the equivalence harness (mcdc.cbmc_equiv.coverage, reference as both
    versions); depends on the reference and the bounds only, so it is cached."""
    import hashlib
    key = (hashlib.sha256(open(ref, "rb").read()).hexdigest(), func, unwind, elems)
    if key not in _COV_CACHE:
        _COV_CACHE[key] = _cli([ref, ref, func, "--coverage", "--unwind", str(unwind), "--elems", str(elems),
                                "--timeout", str(timeout)], timeout + 30)
    return _COV_CACHE[key]


def guard(ref, cand, func, backend, res):
    """Checks an accept (proven/bounded) must pass before it can pay. Returns (None, info) to keep the accept, or
    ((verdict, note), info) to withhold it (reward None):
      1. coverage: every location of the reference is reached, under the harness assumptions and the verdict's bounds,
         by an execution on which the reference returns normally; else "vacuous" (the uncovered lines are listed);
      2. entry state (CBMC accepts): the result must also hold from arbitrary entry values of the globals (the engine's
         recheck); if that recheck found a difference or did not run, "inconclusive" (Alive2 proofs do not use the
         initial values of globals);
      3. native random test (10,000 inputs, 256-element buffers, sandboxed): any difference -> "inconclusive"
         (an accept contradicted by a native run never pays); the share of inputs on which the reference returns
         normally must be at least UB_FREE_MIN, else "vacuous"."""
    info = {}
    unwind, elems = (res.get("bounds") or LADDER) if backend == "cbmc" else LADDER
    cov = reference_coverage(ref, func, unwind, elems)
    info["coverage"] = {k: cov.get(k) for k in ("goals", "covered", "uncovered", "error")}
    if cov.get("error"):
        return ("inconclusive", f"anti-vacuity: coverage of the reference not established ({cov['error'][:120]})"), info
    if cov.get("uncovered"):
        return ("vacuous", f"anti-vacuity: {len(cov['uncovered'])} location(s) of the reference are not reached by any "
                f"execution that the comparison covers (unwind {unwind}, buffers of {elems}): "
                + " | ".join(cov["uncovered"])[:300]), info
    if backend == "cbmc":
        ent = [a for a in res.get("assumptions") or [] if a.startswith("not checked from arbitrary entry values")]
        if res.get("entry_counterexample") or "holds only from the program's initial globals" in (res.get("note") or ""):
            return ("inconclusive", "holds only from the program's initial globals: " + (res.get("note") or "")[:200]), info
        if ent:
            return ("inconclusive", "the result was not re-checked from arbitrary entry values of the globals ("
                    + ent[0][:120] + ")"), info
    # the random harness runs in its own session (mcdc.sandbox), so its own timeout must end it before the hard limit
    rnd = _cli([ref, cand, func, "--random", str(GUARD_RANDOM_N), "--seed", "1", "--elems", str(GUARD_RANDOM_ELEMS),
                "--timeout", str(GUARD_RANDOM_TIMEOUT)], GUARD_RANDOM_TIMEOUT + 60)
    info["random"] = rnd
    if not rnd.get("error") and rnd.get("runs"):
        if rnd.get("diff"):
            return ("inconclusive", f"accept contradicted by the native random test: {rnd['diff']} of {rnd['runs']} "
                    f"inputs differ (first input bytes {str(rnd.get('first'))[:80]})"), info
        share = (rnd["runs"] - rnd.get("skipped", 0)) / rnd["runs"]
        info["ub_free_share"] = round(share, 4)
        if share < UB_FREE_MIN:
            return ("vacuous", f"anti-vacuity: the reference returns normally on only {share:.2%} of random inputs "
                    f"(threshold {UB_FREE_MIN:.2%})"), info
    return None, info


def grade(task, candidate_source, mode="default", bounded_reward=1.0, alive_timeout=30, cbmc_timeout=60, unwind=8,
          backends=("differential", "alive2", "cbmc"), use_guard=True):
    """mode "default": proven -> 1, bounded -> bounded_reward (flagged); mode "strict": only proven is accepted,
    bounded -> None (not accepted, not a difference either)."""
    if mode not in ("default", "strict"):
        raise ValueError("mode must be 'default' or 'strict'")
    t0 = time.time()
    func = task["func"]
    out = {"reward": None, "verdict": None, "detail": "", "seconds": 0.0, "backend": None, "counterexample": None,
           "assumptions": [], "bounded": False, "differential": None,
           "guard": None, "unguarded_verdict": None}

    def done(**kw):
        out.update(kw)
        out["seconds"] = round(time.time() - t0, 2)
        return out

    code = extract_code(candidate_source)
    why = screen(code)
    if why:
        return done(reward=0.0, verdict="rejected", detail=why)
    if not re.search(rf"\b{re.escape(func)}\s*\([^;]*\)\s*\{{", code):
        return done(reward=0.0, verdict="compile_error", detail=f"no definition of {func}()")
    with tempfile.TemporaryDirectory(prefix="vc_grade_") as td:
        os.chmod(td, 0o700)
        ref, cand = os.path.join(td, "reference.c"), os.path.join(td, "candidate.c")
        with open(ref, "w") as fh:
            fh.write(task["context"] + "\n" + task["reference"])
        with open(cand, "w") as fh:
            fh.write(task["context"] + "\n/* candidate */\n" + code)
        err_r, und_r = _undefined(ref, td)
        if err_r:
            return done(verdict="unsupported", detail="reference does not compile: " + err_r)
        err_c, und_c = _undefined(cand, td)
        if err_c:
            return done(reward=0.0, verdict="compile_error", detail=err_c)
        extra = sorted(und_c - und_r - ALLOWED_EXTERNS)
        if extra:
            return done(reward=0.0, verdict="rejected",
                        detail="candidate references external symbols the reference does not use: " + ", ".join(extra[:8]))
        notes = []
        for b in backends:
            if b == "differential":
                res = _diffstage(ref, cand, func)
                out["differential"] = res["status"]
                notes.append(f"differential: {res['status']}" + (f" ({res.get('note', '')[:200]})" if res.get("note") else ""))
                if res["status"] == "find":
                    return done(reward=0.0, verdict="different", backend="differential",
                                counterexample=res.get("counterexample"),
                                assumptions=["semantic check: " + res.get("note", "")], detail="; ".join(notes))
                continue
            if b == "alive2":
                res = _backend("mcdc.alive_equiv", ref, cand, func, alive_timeout, ["--unroll", str(unwind)])
            else:
                res = _backend("mcdc.cbmc_equiv", ref, cand, func, cbmc_timeout, ["--unwind", str(unwind)])
            v = res.get("verdict")
            notes.append(f"{b}: {v}" + (f" ({res.get('note', '')[:200]})" if res.get("note") else ""))
            if v in ("proven", "bounded") and use_guard:
                withheld, info = guard(ref, cand, func, b, res)
                out["guard"] = info
                if withheld:
                    notes.append(f"guard: {withheld[0]} ({withheld[1]})")
                    return done(reward=None, verdict=withheld[0], backend=b, bounded=v == "bounded",
                                assumptions=res.get("assumptions") or [], detail="; ".join(notes),
                                unguarded_verdict=v)
            if v in DECIDED:
                rw = 1.0 if v == "proven" else (0.0 if v == "different" else
                                                 (None if mode == "strict" else bounded_reward))
                return done(reward=rw, verdict=v, backend=b, bounded=v == "bounded",
                            counterexample=_cex(res) if v == "different" else None,
                            assumptions=res.get("assumptions") or [], detail="; ".join(notes))
        verdicts = [n.split(": ")[1].split(" ")[0] for n in notes if not n.startswith("differential")]
        v = "inconclusive" if "inconclusive" in verdicts else "unsupported"
        return done(verdict=v, detail="; ".join(notes))
