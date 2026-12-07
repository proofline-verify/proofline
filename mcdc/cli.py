"""proofline-mcdc: generate an MC/DC test suite + trace matrix for C functions,
then verify it independently with clang's MC/DC instrumentation.

usage: python -m mcdc.cli FILE.c [--json OUT.json] [--md OUT.md] [--baseline N]
"""
from __future__ import annotations

import argparse
import json
import sys
import time

from . import harness
from .mcdc import solve
from .symexec import CTypes, FuncModel, Unsupported, collect_typedefs, parse_c_types


def analyze(path: str, baseline: int = 0, unroll: int = 4) -> dict:
    src = open(path).read()
    funcs, lines, ast = parse_c_types(src)
    tdefs, types = collect_typedefs(ast), CTypes(ast)
    report = {"file": path, "functions": [], "unsupported": []}
    for f in funcs:
        t0 = time.time()
        try:
            fm = FuncModel(f, lines, unroll=unroll, typedefs=tdefs, types=types).run()
            res = solve(fm)
        except Unsupported as e:
            report["unsupported"].append({"function": f.decl.name, "reason": str(e)})
            continue
        report["functions"].append({
            "name": res.func, "ret": fm.ret_type, "params": res.params, "tests": res.tests,
            "objectives": [o.__dict__ for o in res.objectives], "paths": res.paths,
            "loop_bound_truncated": res.truncated, "stubs": res.stubs,
            "decisions": [{"id": d.id, "line": d.line, "kind": d.kind, "text": d.text, "conditions": len(d.leaves), "reqs": d.reqs} for d in fm.order],
            "seconds": round(time.time() - t0, 2),
            "call_args": [fm.call_args(t) for t in res.tests], "has_ptr": bool(fm.objs) or bool(fm.calls),
            "stub_setup": [fm.stub_setup(t) for t in res.tests], "stub_defs": fm.stub_defs(),
            "predicted": [fm.predict(t) if fm.ret_type != "void" else None for t in res.tests], "stubbed_callees": sorted(fm.calls),
        })
    _verify(path, report, baseline)
    return report


def _verify(path, report, baseline):
    calls, rcalls = [], []
    for fn in report["functions"]:
        if fn["stubs"] or any(ct == "stub" for _, ct in fn["params"]):
            fn["oracle_note"] = "contains stubbed calls/uninitialised reads: not executable without stubs"
            continue
        for args, setup in zip(fn["call_args"], fn["stub_setup"]):
            calls.append((fn["name"], fn["ret"], args, setup))
        if baseline and not fn["has_ptr"]:
            for row in harness.random_vectors(fn["params"], baseline, seed=1):
                rcalls.append((fn["name"], fn["ret"], row))
    if not calls:
        return
    defs = {}
    for fn in report["functions"]:
        defs.update(fn.get("stub_defs", {}))
    prelude = "\n".join(defs.values())
    m = harness.measure(path, calls, prelude=prelude)
    report["oracle"] = {"tool": "clang -fcoverage-mcdc / llvm-cov", "tests": len(calls),
                        "mcdc_pct": harness.pct(m["summary"], "mcdc"), "branch_pct": harness.pct(m["summary"], "branches"),
                        "line_pct": harness.pct(m["summary"], "lines")}
    # reconcile: every oracle gap must be an objective we proved non-unique-cause-coverable
    unexplained, explained = [], []
    for g in m["gaps"]:
        hit = None
        for fn in report["functions"]:
            for d in fn["decisions"]:
                if d["line"] == g["line"] and d["conditions"] > g["cond"]:
                    objs = [o for o in fn["objectives"] if o["decision"] == d["id"]]
                    hit = objs[g["cond"]]
        if hit and hit["status"] != "covered":
            explained.append({**g, "status": hit["status"], "condition": hit["condition"]})
        else:
            unexplained.append(g)
    report["oracle"]["gaps_explained"] = explained
    report["oracle"]["gaps_unexplained"] = unexplained
    # observed outputs per test (expected results must still come from requirements)
    i = 0
    for fn in report["functions"]:
        if "oracle_note" in fn:
            continue
        fn["observed"] = [m["outputs"][i + k][1] for k in range(len(fn["tests"]))]
        i += len(fn["tests"])
        for t, p, o in zip(fn["tests"], fn["predicted"], fn["observed"]):
            if p is not None and o != "void" and int(o) != p:
                report["oracle"].setdefault("model_mismatches", []).append({"function": fn["name"], "test": t, "model": p, "observed": o})
    report["oracle"].setdefault("model_mismatches", [])
    if rcalls:
        r = harness.measure(path, rcalls, prelude=prelude)
        report["random_baseline"] = {"tests": len(rcalls), "mcdc_pct": harness.pct(r["summary"], "mcdc"),
                                     "branch_pct": harness.pct(r["summary"], "branches")}


def to_markdown(rep: dict) -> str:
    out = [f"# MC/DC evidence: `{rep['file']}`", ""]
    if "oracle" in rep:
        o = rep["oracle"]
        out.append(f"**Independent check** ({o['tool']}): {o['tests']} generated tests -> MC/DC {o['mcdc_pct']}%, branch {o['branch_pct']}%, line {o['line_pct']}%.")
        out.append(f"**Reconciliation**: {len(o['gaps_explained'])} oracle gaps, all proven by the solver as not unique-cause coverable; {len(o['gaps_unexplained'])} unexplained.")
        for g in o["gaps_explained"]:
            out.append(f"- line {g['line']} `{g['condition']}`: {g['status']}")
    if "random_baseline" in rep:
        b = rep["random_baseline"]
        out.append(f"**Random baseline**: {b['tests']} random tests -> MC/DC {b['mcdc_pct']}%, branch {b['branch_pct']}%.")
    out.append("")
    out.append("> Observed outputs are the code's behaviour, not expected results. Under DO-178C expected results must be derived from requirements and reviewed.")
    for fn in rep["functions"]:
        out += ["", f"## `{fn['name']}` ({len(fn['tests'])} tests, {fn['paths']} paths, {fn['seconds']}s)", ""]
        if fn["loop_bound_truncated"]:
            out.append("_Loop bound reached: objectives beyond the unroll bound are not explored._\n")
        names = [p for p, _ in fn["params"]]
        out.append("| Test | " + " | ".join(names) + " | observed |")
        out.append("|---|" + "---|" * (len(names) + 1))
        for i, t in enumerate(fn["tests"]):
            obs = fn.get("observed", ["n/a"] * len(fn["tests"]))[i]
            out.append(f"| T{i+1} | " + " | ".join(str(t.get(n, "-")) for n in names) + f" | {obs} |")
        out += ["", "| Decision | Line | Condition | Requirement | Status | Pair / note |", "|---|---|---|---|---|---|"]
        for o in fn["objectives"]:
            pair = f"T{o['pair'][0]+1} / T{o['pair'][1]+1}" if o["pair"] else o["note"]
            out.append(f"| {o['decision']} | {o['line']} | `{o['condition']}` | {', '.join(o['reqs']) or 'UNTRACED'} | {o['status']} | {pair} |")
    for u in rep["unsupported"]:
        out.append(f"\n- Unsupported `{u['function']}`: {u['reason']}")
    return "\n".join(out) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--json")
    ap.add_argument("--md")
    ap.add_argument("--baseline", type=int, default=0)
    ap.add_argument("--unroll", type=int, default=4)
    a = ap.parse_args(argv)
    rep = analyze(a.file, a.baseline, a.unroll)
    if a.json:
        json.dump(rep, open(a.json, "w"), indent=1)
    md = to_markdown(rep)
    if a.md:
        open(a.md, "w").write(md)
    else:
        sys.stdout.write(md)


if __name__ == "__main__":
    main()
