"""Evaluate the grader on the frozen test split (no tuning on it).

Per test task:
  (a) the reference rewritten trivially (every local and parameter renamed, a dead local added): expected equivalent;
  (b) >= 3 seeded mutants (eval seed, curation mutants excluded): mostly behaviour changes, some may be equivalent;
  (c) the public SK2Decompile outputs for the same function (LLM4Decompile repo, BringUpBench inference results,
      levels O0-O3, model1 = skeleton phase, model2 = final), with the Bringup-Bench test verdict recorded for them in
      product/out/equiv_external_hybrid.json.
For mutants, the program's own Bringup-Bench test is run with the mutant substituted (built with gcc as upstream,
run in mcdc.sandbox). Every proven/bounded verdict on (b) or (c) is cross-checked by a native random differential
test (python -m mcdc.cbmc_equiv --random 10000, sandboxed): a difference there, or a failing program test, on a
candidate the grader accepted is a potential critical grader error and is listed for inspection.

usage (from product/): python3 envs/verified_c/evaluate.py --bench-root BB --infer-dir SK2 --out rows.jsonl [--jobs 2]
       python3 envs/verified_c/evaluate.py --summarise rows.jsonl
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import os
import statistics
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PRODUCT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, PRODUCT)
sys.path.insert(0, HERE)

from grader import DECIDED, extract_code, grade  # noqa: E402
from variants import mutants, rename  # noqa: E402
from verified_c import load_tasks  # noqa: E402

LEVELS = ("O0", "O1", "O2", "O3")
MODELS = ("model1", "model2")
N_MUTANTS = 4


def sk2_candidates(infer_dir, hybrid_json):
    tests = {}
    for r in json.load(open(hybrid_json))["rows"]:
        tests[r["id"]] = r.get("tests")
    out = {}
    for lv in LEVELS:
        with open(os.path.join(infer_dir, f"merged.{lv}.func_map.infer.jsonl")) as fh:
            for i, line in enumerate(fh):
                r = json.loads(line)
                k = (r["source"]["path"], r["source"]["function_name"])
                for m in MODELS:
                    txt = r.get(f"infer-out-{m}") or ""
                    out.setdefault(k, []).append({"id": f"{lv}/{m}/{i}", "text": txt,
                                                  "tests": tests.get(f"{lv}/{m}/{i}"), "orig": r["source"]["content"]})
    return out


def random_check(task, code, n=10000):
    with tempfile.TemporaryDirectory(prefix="vc_rand_") as td:
        ref, cand = os.path.join(td, "reference.c"), os.path.join(td, "candidate.c")
        open(ref, "w").write(task["context"] + "\n" + task["reference"])
        open(cand, "w").write(task["context"] + "\n/* candidate */\n" + code)
        try:
            r = subprocess.run([sys.executable, "-m", "mcdc.cbmc_equiv", ref, cand, task["func"], "--random", str(n),
                                "--seed", "1", "--elems", "256"], cwd=PRODUCT, capture_output=True, text=True, timeout=600)
            return json.loads(r.stdout) if r.returncode == 0 else {"error": (r.stderr.strip().splitlines() or ["?"])[-1][:200]}
        except (subprocess.TimeoutExpired, json.JSONDecodeError) as e:
            return {"error": type(e).__name__}


def program_test(task, code, bench_root, lib, orig_text):
    from mcdc.equiv_external import find_function, run_test
    path = task["source"]["path"]
    text = open(os.path.join(bench_root, path), errors="replace").read()
    span = find_function(text, orig_text)
    if span is None:
        return "no-span"
    return run_test(bench_root, path, text[:span[0]] + code + "\n" + text[span[1]:], lib)


def eval_task(args):
    task, cands, bench_root, lib = args
    rows = []

    def add(kind, cid, code, tests=None, desc=None):
        g = grade(task, code)
        row = {"task": task["id"], "task_type": task["task_type"], "kind": kind, "cid": cid, "desc": desc,
               "tests": tests, **{k: g[k] for k in ("reward", "verdict", "seconds", "backend", "counterexample",
                                                    "detail", "differential")}}
        # second, independent native tool for the fuzz-only baseline and the cross-check of accepts: 10,000 biased
        # random inputs (mcdc.cbmc_equiv --random, sandboxed) on every candidate the differential stage did not reject
        if g["verdict"] not in ("compile_error", "rejected") and g["backend"] != "differential":
            import time
            t0 = time.time()
            row["random"] = random_check(task, extract_code(code))
            row["random_seconds"] = round(time.time() - t0, 2)
        rows.append(row)
        print(json.dumps({k: row[k] for k in ("task", "kind", "cid", "verdict", "seconds", "tests")}), flush=True)

    orig_text = cands[0]["orig"] if cands else None
    ok, _ = rename(task["context"], task["reference"], task["func"], "all")
    add("trivial", "rename-all", ok)
    cur = [t for t, _ in mutants(task["context"], task["reference"], task["func"], seed="curate:" + task["id"], n=2)]
    for j, (txt, desc) in enumerate(mutants(task["context"], task["reference"], task["func"], seed="eval:" + task["id"],
                                            n=N_MUTANTS, exclude=cur)):
        t = program_test(task, txt, bench_root, lib, orig_text) if orig_text else None
        add("mutant", f"m{j}", txt, tests=t, desc=desc)
    for c in cands:
        if c["text"].strip():
            add("sk2", c["id"], c["text"], tests=c["tests"])
    return rows


def pct(xs, q):
    xs = sorted(xs)
    return xs[int(q * (len(xs) - 1))] if xs else None


def non_equivalent(r):
    """Ground truth used for the accept-side metric: a semantically valid difference from the grader (differential
    stage or a proof backend; counterexamples are natively confirmed and checked for undefined behaviour) or a
    difference from the 10,000-input native random test. Candidates with neither are treated as equivalent; for those
    the grader did not prove, that is an assumption (stated in results.md)."""
    return r["verdict"] == "different" or bool((r.get("random") or {}).get("diff"))


DEGENERATE = ("bb/life/get", "bb/bit-kernels/count_bits_table")  # found in the v0.1 test evaluation; see results.md

GRADERS = {
    "test-only (accept if the program's own test passes)": lambda r: r.get("tests") == "pass",
    "fuzz-only (accept if the native differential stage and the 10,000-input random test find nothing)":
        lambda r: r.get("differential") in ("no-find", "unvalidated-find", "not-run") and r["backend"] != "differential"
        and r.get("random") is not None and not (r.get("random") or {}).get("diff") and not (r.get("random") or {}).get("error"),
    "ours, default (accept proven or bounded)": lambda r: r["verdict"] in ("proven", "bounded"),
    "ours, strict (accept proven only)": lambda r: r["verdict"] == "proven",
}


def summarise(rows):
    s = {}
    for kind in ("trivial", "mutant", "sk2", "all"):
        rs = [r for r in rows if kind == "all" or r["kind"] == kind]
        comp = [r for r in rs if r["verdict"] not in ("compile_error", "rejected")]
        dec = [r for r in comp if r["verdict"] in DECIDED]
        secs = [r["seconds"] for r in comp]
        vc = {}
        for r in rs:
            vc[r["verdict"]] = vc.get(r["verdict"], 0) + 1
        s[kind] = {"graded": len(rs), "verdicts": vc, "compiled": len(comp), "decided": len(dec),
                   "decided_pct_of_compiled": round(100 * len(dec) / len(comp), 1) if comp else None,
                   "decided_pct_incl_compile_errors": round(100 * (len(dec) + len(rs) - len(comp)) / len(rs), 1) if rs else None,
                   "median_s": round(statistics.median(secs), 2) if secs else None, "p90_s": pct(secs, .9),
                   "tasks": len({r["task"] for r in rs}),
                   "rejected_by_differential_stage": sum(r["backend"] == "differential" for r in rs)}
        tp = [r for r in dec if r.get("tests") == "pass"]
        s[kind]["tests_pass_decided"] = len(tp)
        s[kind]["tests_pass_but_different"] = sum(r["verdict"] == "different" for r in tp)
        s[kind]["false_accept_pct_of_tests"] = round(100 * s[kind]["tests_pass_but_different"] / len(tp), 1) if tp else None
    # accept side (headline, D-020): among the candidates each grader ACCEPTS, the share that is non-equivalent.
    # Population: mutants + SK2Decompile candidates that compile in the task context (trivial rewrites excluded:
    # they are equivalent by construction).
    pop = [r for r in rows if r["kind"] in ("mutant", "sk2") and r["verdict"] not in ("compile_error", "rejected")]
    acc = {}
    for name, f in GRADERS.items():
        a = [r for r in pop if f(r)]
        bad = [r for r in a if non_equivalent(r)]
        acc[name] = {"accepts": len(a), "non_equivalent": len(bad),
                     "pct": round(100 * len(bad) / len(a), 1) if a else None,
                     "examples": [f"{r['task']}:{r['cid']}" for r in bad[:6]]}
    # sensitivity (results.md): ground truth also counting a failing program test, with and without the degenerate
    # tasks (globals filled at run time; see results.md "Critical issue")
    for label, P in (("all", pop), ("excluding_degenerate", [r for r in pop if not r["task"].startswith(DEGENERATE)])):
        acc[f"with_program_test_fails/{label}"] = {
            name: {"accepts": len(a := [r for r in P if f(r)]),
                   "non_equivalent": sum(non_equivalent(r) or r.get("tests") == "fail" for r in a)}
            for name, f in GRADERS.items()}
    tested = [r for r in pop if r.get("tests") in ("pass", "fail")]
    s["accept_side"] = {"population": len(pop), "with_program_test": len(tested), "graders": acc,
                        "budget_s": {"ours_median": round(statistics.median([r["seconds"] for r in pop]), 2) if pop else None,
                                     "ours_p90": pct([r["seconds"] for r in pop], .9),
                                     "random_test_median": round(statistics.median([r["random_seconds"] for r in pop if "random_seconds" in r]), 2)
                                     if any("random_seconds" in r for r in pop) else None}}
    # potential grader errors: accepted, but a native run disagrees
    errs = []
    for r in rows:
        if r["verdict"] in ("proven", "bounded"):
            rd = r.get("random") or {}
            if rd.get("diff"):
                errs.append({"why": "native random differential found a difference", **{k: r[k] for k in ("task", "kind", "cid", "verdict")}, "random": rd})
            if r.get("tests") == "fail":
                errs.append({"why": "program test fails", **{k: r[k] for k in ("task", "kind", "cid", "verdict", "desc")}})
        if r["kind"] == "trivial" and r["verdict"] == "different":
            errs.append({"why": "trivial rewrite reported different", **{k: r[k] for k in ("task", "cid", "counterexample")}})
    s["potential_grader_errors"] = errs
    acc_mut = [r for r in rows if r["kind"] == "mutant" and r["verdict"] in ("proven", "bounded")]
    s["mutants_accepted"] = {"n": len(acc_mut), "random_checked": sum(1 for r in acc_mut if "runs" in (r.get("random") or {})),
                             "random_no_diff": sum(1 for r in acc_mut if (r.get("random") or {}).get("diff") == 0)}
    return s


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--bench-root")
    ap.add_argument("--infer-dir")
    ap.add_argument("--hybrid", default=os.path.join(PRODUCT, "out", "equiv_external_hybrid.json"))
    ap.add_argument("--out")
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--split", default="test")
    ap.add_argument("--summarise")
    a = ap.parse_args(argv)
    if a.summarise:
        rows = [json.loads(ln) for ln in open(a.summarise)]
        print(json.dumps(summarise(rows), indent=1))
        return
    from mcdc.equiv_external import build_libmin
    work = tempfile.mkdtemp(prefix="vc_eval_")
    lib = build_libmin(a.bench_root, work)
    tasks = load_tasks(a.split)
    sk2 = sk2_candidates(a.infer_dir, a.hybrid)
    done = set()
    if os.path.exists(a.out):
        done = {json.loads(ln)["task"] for ln in open(a.out)}
    todo = [(t, sk2.get((t["source"]["path"], t["func"]), []), a.bench_root, lib) for t in tasks if t["id"] not in done]
    with cf.ProcessPoolExecutor(a.jobs) as ex, open(a.out, "a") as fh:
        for rows in ex.map(eval_task, todo):
            for r in rows:
                fh.write(json.dumps(r) + "\n")
            fh.flush()


if __name__ == "__main__":
    main()
