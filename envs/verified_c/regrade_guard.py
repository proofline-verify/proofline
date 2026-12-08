"""v0.2 re-evaluation with the anti-vacuity guard, without re-running the whole evaluation.

1. calib:  the guard's measurements on the reference alone (ref vs ref) for a split: random-test share of inputs on which
           the reference returns normally (10,000 inputs, 256-element buffers) and location coverage at (8, 4) and
           (33, 32). Run on DEV to fix grader.UB_FREE_MIN (results.md).
2. regrade: re-grade, with the guard on, every candidate the v0.1 grader accepted in eval_test.jsonl (the guard only
           acts on accepts; every other verdict is unchanged by construction).
3. rerandom: re-run the evaluation's native random test (ground truth and fuzz-only baseline) with 256-element pointer
           buffers instead of 4 (the 4-element runs produced harness artefacts, results.md).
4. merge:  eval_test_guarded.jsonl = eval_test.jsonl with (2) and (3) applied; then evaluate.py --summarise on it.

usage (from product/): python3 envs/verified_c/regrade_guard.py calib dev OUT.jsonl
       python3 envs/verified_c/regrade_guard.py regrade OUT.jsonl --infer-dir SK2
       python3 envs/verified_c/regrade_guard.py rerandom OUT.jsonl --infer-dir SK2
       python3 envs/verified_c/regrade_guard.py merge REGRADE.jsonl RERANDOM.jsonl
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
PRODUCT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, PRODUCT)
sys.path.insert(0, HERE)

import evaluate as EV  # noqa: E402
import grader  # noqa: E402
from grader import extract_code, grade  # noqa: E402
from variants import mutants, rename  # noqa: E402
from verified_c import load_tasks  # noqa: E402

EVAL = os.path.join(HERE, "eval_test.jsonl")
JOBS = 2


def key(r):
    return r["task"], r["kind"], r["cid"]


def _write(path, it):
    with open(path, "w") as fh:
        for o in it:
            fh.write(json.dumps(o) + "\n")
            fh.flush()


def _random(t, code, timeout=120):
    with tempfile.TemporaryDirectory(prefix="vc_rr_") as td:
        ref, cand = os.path.join(td, "reference.c"), os.path.join(td, "candidate.c")
        open(ref, "w").write(t["context"] + "\n" + t["reference"])
        open(cand, "w").write(t["context"] + "\n/* candidate */\n" + code)
        return grader._cli([ref, cand, t["func"], "--random", "10000", "--seed", "1",
                            "--elems", "256", "--timeout", str(timeout)], timeout + 60)


def calib(split, out):
    def one(t):
        with tempfile.TemporaryDirectory(prefix="vc_cal_") as td:
            ref = os.path.join(td, "reference.c")
            open(ref, "w").write(t["context"] + "\n" + t["reference"])
            rnd = grader._cli([ref, ref, t["func"], "--random", "10000", "--seed", "1", "--elems", "256",
                               "--timeout", "120"], 180)
            c1, c2 = (grader.reference_coverage(ref, t["func"], u, e) for u, e in ((8, 4), (33, 32)))
        share = (rnd["runs"] - rnd.get("skipped", 0)) / rnd["runs"] if rnd.get("runs") else None
        return {"id": t["id"], "ub_free_share": share, "random_diff": rnd.get("diff"), "random_error": rnd.get("error"),
                "coverage_8_4": c1, "coverage_33_32": c2}
    with ThreadPoolExecutor(JOBS) as ex:
        _write(out, ex.map(one, load_tasks(split)))


def _codes(infer_dir, hybrid):
    tasks = {t["id"]: t for t in load_tasks("test")}
    sk2 = EV.sk2_candidates(infer_dir, hybrid)

    def code_of(r):
        t = tasks[r["task"]]
        if r["kind"] == "trivial":
            return rename(t["context"], t["reference"], t["func"], "all")[0]
        if r["kind"] == "mutant":
            cur = [x for x, _ in mutants(t["context"], t["reference"], t["func"], seed="curate:" + t["id"], n=2)]
            ms = mutants(t["context"], t["reference"], t["func"], seed="eval:" + t["id"], n=EV.N_MUTANTS, exclude=cur)
            return ms[int(r["cid"][1:])][0]
        return next(c["text"] for c in sk2[(t["source"]["path"], t["func"])] if c["id"] == r["cid"])
    return tasks, code_of


def regrade(out, infer_dir, hybrid):
    tasks, code_of = _codes(infer_dir, hybrid)
    acc = [r for r in map(json.loads, open(EVAL)) if r["verdict"] in ("proven", "bounded")]

    def one(r):
        g = grade(tasks[r["task"]], code_of(r))
        return {**{k: r[k] for k in ("task", "kind", "cid", "tests")}, "old_verdict": r["verdict"],
                **{k: g[k] for k in ("verdict", "reward", "seconds", "backend", "detail", "unguarded_verdict", "guard")}}
    with ThreadPoolExecutor(JOBS) as ex:
        _write(out, ex.map(one, acc))


def rerandom(out, infer_dir, hybrid):
    tasks, code_of = _codes(infer_dir, hybrid)
    rr = [r for r in map(json.loads, open(EVAL)) if "random" in r]

    def one(r):
        return {**{k: r[k] for k in ("task", "kind", "cid")},
                "random": _random(tasks[r["task"]], extract_code(code_of(r)))}
    with ThreadPoolExecutor(JOBS) as ex:
        _write(out, ex.map(one, rr))


def merge(regraded, rerandomed, out):
    reg = {key(r): r for r in map(json.loads, open(regraded))}
    rnd = {key(r): r["random"] for r in map(json.loads, open(rerandomed))}
    rows = []
    for r in map(json.loads, open(EVAL)):
        if key(r) in reg:
            g = reg[key(r)]
            r.update({k: g[k] for k in ("verdict", "reward", "seconds", "backend", "detail", "unguarded_verdict",
                                        "guard")})
        if key(r) in rnd:
            r["random_elems4"], r["random"] = r.get("random"), rnd[key(r)]
        rows.append(r)
    _write(out, rows)


def main(argv=None):
    S = os.environ.get("WORK", ".")
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("calib", "regrade", "rerandom", "merge"))
    ap.add_argument("args", nargs="+")
    ap.add_argument("--infer-dir", default=f"{S}/h8data/llm4decompile/sk2decompile/evaluation/bringupbench/data/"
                                           "infer_results")
    ap.add_argument("--hybrid", default=os.path.join(PRODUCT, "out", "equiv_external_hybrid.json"))
    a = ap.parse_args(argv)
    if a.cmd == "calib":
        calib(*a.args)
    elif a.cmd == "merge":
        merge(*a.args, os.path.join(HERE, "eval_test_guarded.jsonl"))
    else:
        {"regrade": regrade, "rerandom": rerandom}[a.cmd](a.args[0], a.infer_dir, a.hybrid)


if __name__ == "__main__":
    main()
