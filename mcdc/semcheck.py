"""Semantic validity of a counterexample, independent of the compiler and of sanitizers.

A native replay shows that two compiled programs behave differently on an input. That is not yet a behaviour change
under C semantics: if the ORIGINAL has undefined behaviour on that input (signed overflow, out-of-bounds access,
uninitialised read, ...), C allows any result, so nothing could be preserved there, and UBSan/ASan can miss many such
cases (e.g. an in-object out-of-bounds read, an uninitialised local).

This module re-executes the exact counterexample input under CBMC's model of C with every undefined-behaviour check
enabled, fully unwound (the input is concrete, so this is one execution, not a search):

  valid    : the original executes to completion with no failed check, and the two versions' outputs differ in
             CBMC's model too (a second semantics, besides the native run, agrees on the difference). If the rewrite
             fails a check, that is recorded: the rewrite introduces undefined behaviour where the original has none.
  invalid  : the original fails an undefined-behaviour check on this input: the difference is not a behaviour change.
  unknown  : the check could not be completed (time, memory, front end, an execution that does not reach the
             comparison) or CBMC's model does not show the difference. No claim either way.

CBMC's model is itself a model (x86-64 data model, its library models, experimental uninitialised-local check); a
"valid" result says no check in that model failed, not that the code is free of every kind of undefined behaviour
(e.g. strict-aliasing and sequencing rules are not checked)."""
from __future__ import annotations

import json
import os
import re
import subprocess
from dataclasses import dataclass, field

CHECKS = ["--bounds-check", "--pointer-check", "--div-by-zero-check", "--signed-overflow-check",
          "--undefined-shift-check", "--pointer-overflow-check", "--pointer-primitive-check", "--uninitialized-check"]
UNWIND = int(os.environ.get("PL_SEM_UNWIND", "20000"))
TIMEOUT = int(os.environ.get("PL_SEM_TIMEOUT", "300"))
UNCHECKED = ("strict aliasing, unsequenced side effects and the lifetime of returned local addresses are not checked; "
             "library code (libc models, libmin) is not checked")


@dataclass
class SemResult:
    status: str  # valid | invalid | unknown
    detail: str = ""
    old_ub: list = field(default_factory=list)
    new_ub: list = field(default_factory=list)


_HARNESS = re.compile(r"^(pl_|libmin_|main\b|__CPROVER|<builtin)")


def _owner(prop, trace, user_funcs):
    """Function whose code fails the property: the property's own function if it is user code, else (a library model
    such as memcpy's precondition) the innermost user function on the call stack at the failure."""
    fn = prop.split(".")[0]
    if fn in user_funcs or fn.startswith("pl_n_"):
        return fn
    stack = []
    for st in trace or []:
        t = st.get("stepType")
        if t == "function-call":
            stack.append(st.get("function", {}).get("identifier", ""))
        elif t == "function-return" and stack:
            stack.pop()
    for f in reversed(stack):
        if f in user_funcs or f.startswith("pl_n_"):
            return f
    return fn


def run(old_file, new_file, extra, user_funcs, td, unwind=UNWIND, timeout=TIMEOUT, native_diff=None):
    """old_file / new_file: the PL_NATIVE replay translation units (old one with the harness, the input baked in).
    user_funcs: names of functions defined by the original program (not harness, not libmin)."""
    from .cbmc_equiv import run_group, CBMC, CBMC_MEM
    gb, gi = os.path.join(td, "sem.gb"), os.path.join(td, "sem_i.gb")
    r = subprocess.run(["goto-cc", "-DPL_NATIVE", "-DPL_SEMCHECK", old_file, new_file, *extra, "-o", gb],
                       capture_output=True, text=True)
    if r.returncode:
        return SemResult("unknown", "semantic check: front end failed: " + ((r.stdout + r.stderr).strip().splitlines() or ["?"])[-1][:120])
    r = subprocess.run(["goto-instrument", *CHECKS, gb, gi], capture_output=True, text=True)
    caveat = ""
    if r.returncode:  # the uninitialised-local check is experimental in CBMC and fails on some programs
        r = subprocess.run(["goto-instrument", *[c for c in CHECKS if c != "--uninitialized-check"], gb, gi],
                           capture_output=True, text=True)
        if r.returncode:
            return SemResult("unknown", "semantic check: instrumentation failed")
        caveat = " (CBMC's uninitialised-local check could not be applied to this program)"
    lib = ",".join(f"{f}.{i}:1000000" for f in ("memcpy", "memcmp", "memset", "memmove") for i in range(2))
    cmd = [CBMC, gi, "--unwind", str(unwind), "--unwindset", lib, "--unwinding-assertions", "--json-ui", "--trace",
           "--no-self-loops-to-assumptions", "--object-bits", "12"]
    try:
        p = run_group(cmd, timeout, mem=CBMC_MEM)
    except subprocess.TimeoutExpired:
        return SemResult("unknown", f"semantic check timed out ({timeout} s)")
    try:
        msgs = json.loads(p.stdout)
    except json.JSONDecodeError:
        return SemResult("unknown", "semantic check: cbmc failed (" + ((p.stderr or p.stdout).strip().splitlines() or ["no output"])[-1][:100] + ")")
    props = {}
    for m in msgs:
        for res in m.get("result", []) if isinstance(m, dict) else []:
            props[res["property"]] = (res["status"], res.get("trace"), res.get("description", ""))
    if not props:
        errs = [m.get("messageText", "") for m in msgs if isinstance(m, dict) and m.get("messageType") == "ERROR"]
        why = ("out of memory" if any("out of memory" in e.lower() for e in errs) else (errs[-1][:100] if errs else
               "no properties in CBMC output"))
        return SemResult("unknown", f"semantic check: {why}")
    failed = {k: v for k, v in props.items() if v[0] == "FAILURE"}
    old_ub, new_ub, cut = [], [], []
    for k, (s, tr, desc) in failed.items():
        if desc in ("pl_semreach", "pl_semdiff"):
            continue
        if ".unwind." in k or ".recursion" in k or "unwinding assertion" in desc:
            cut.append(k)
            continue
        own = _owner(k, tr, user_funcs)
        tag = f"{k} ({desc})" if desc else k
        if own.startswith("pl_n_"):
            new_ub.append(tag)
        elif own in user_funcs:
            old_ub.append(tag)
    if old_ub:
        return SemResult("invalid", "the original has undefined behaviour on this input under C semantics "
                         f"(CBMC: {', '.join(sorted(old_ub)[:3])})", old_ub, new_ub)
    if cut:
        return SemResult("unknown", f"semantic check incomplete: execution longer than {unwind} loop iterations "
                         f"({', '.join(sorted(cut)[:2])})", old_ub, new_ub)
    semreach = [v[0] for v in props.values() if v[2] == "pl_semreach"]
    semdiff = [v[0] for v in props.values() if v[2] == "pl_semdiff"]
    if not semreach or semreach[0] != "FAILURE":
        return SemResult("unknown", "semantic check: the comparison is not reached in CBMC's model "
                         "(the original terminates or the input could not be modelled)", old_ub, new_ub)
    if new_ub:
        return SemResult("valid", "the original is free of undefined behaviour on this input (CBMC, all checks); the "
                         f"rewrite is not ({', '.join(sorted(new_ub)[:2])})" + caveat, old_ub, new_ub)
    if isinstance(native_diff, int) and native_diff & 16:
        return SemResult("valid", "the original is free of undefined behaviour on this input and returns (CBMC, all "
                         "checks)" + caveat, old_ub, new_ub)
    if not semdiff or semdiff[0] != "FAILURE":
        return SemResult("unknown", "semantic check: CBMC's model of C does not show the difference seen natively "
                         "(implementation-specific behaviour or a model gap)", old_ub, new_ub)
    return SemResult("valid", "the original is free of undefined behaviour on this input and the difference also "
                     "holds in CBMC's model of C (all checks)" + caveat, old_ub, new_ub)
