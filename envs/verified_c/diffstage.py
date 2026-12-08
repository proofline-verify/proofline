"""Stage 1 of the grader (D-020): native lockstep differential testing of candidate vs reference, then the semantic
check of any difference. Run as a subprocess by grader.py (hard wall-clock limit, own process group).

Both versions are compiled with UBSan and run in lockstep inside mcdc.sandbox (mcdc.differential: boundary values then
pseudo-random inputs, integer parameters and integer buffers, ~10 s CPU). A difference counts only if the semantic
check (mcdc.cbmc_equiv.validate: the reference is free of undefined behaviour on that input and the difference also
holds in CBMC's model of C) says "valid"; otherwise the candidate goes on to the proof backends.

usage: python3 diffstage.py reference.c candidate.c FUNC   -> JSON on stdout
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from mcdc.cbmc_equiv import validate  # noqa: E402
from mcdc.differential import DIFF_ELEMS, differential  # noqa: E402


def run(ref, cand, func):
    d = differential(ref, cand, func)
    if d is None:
        return {"status": "not-run", "note": "signature not supported by the native differential, or build failed"}
    if d[0] == "same":
        return {"status": "no-find", "calls": d[1]}
    _, k, args, a, b = d
    sem = validate(ref, cand, func, args, elems=DIFF_ELEMS, call_index=k)
    when = "first call" if k == 0 else f"call {k + 1} of a lockstep sequence"
    cut = lambda v: v if not isinstance(v, str) or len(v) <= 160 else v[:160] + "...}"
    cex = ", ".join(f"{n}={cut(v)}" for n, v in args.items())
    where = ""
    ma, mb = re.match(r"^(\*\w+=)\{(.*)\}$", str(a)), re.match(r"^(\*\w+=)\{(.*)\}$", str(b))
    if ma and mb:  # buffer outputs: show the first differing element instead of the whole buffer
        xa, xb = ma.group(2).split(","), mb.group(2).split(",")
        i = next((j for j in range(min(len(xa), len(xb))) if xa[j] != xb[j]), 0)
        a, b = f"{ma.group(1)}[{i}]={xa[i]}", f"{mb.group(1)}[{i}]={xb[i]}"
    return {"status": "find" if sem.status == "valid" else "unvalidated-find", "call_index": k,
            "counterexample": f"{cex or '(no inputs)'} -> reference {a}, candidate {b} ({when}){where}",
            "semantic_check": sem.status, "note": sem.detail[:300]}


if __name__ == "__main__":
    print(json.dumps(run(*sys.argv[1:4])))
