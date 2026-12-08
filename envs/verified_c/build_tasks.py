"""Build, curate and freeze the task set of the verified C rewrite environment.

usage (from product/):
  python3 envs/verified_c/build_tasks.py pool    --bench-root BB --infer-dir SK2 [--out POOL.jsonl]
  python3 envs/verified_c/build_tasks.py curate  --pool POOL.jsonl --out CUR.jsonl [--jobs 2]
  python3 envs/verified_c/build_tasks.py freeze  --pool POOL.jsonl --curation CUR.jsonl

pool:   every Bringup-Bench function that SK2Decompile evaluated (with --extra: plus a sample of the program's other
        functions, rewrite task types only) whose dependency closure is self-contained
        (envs/verified_c/slice.py), from files under a permissive licence (Apache-2.0 repository default, or a
        file header naming MIT / BSD); excluded files are listed in EXCLUDED with the reason.
curate: grade the reference against (1) itself with one local renamed (must be proven/bounded) and (2) up to two
        seeded curation mutants (one must be different), each within CURATE_S seconds. Only the curation variants
        are graded; nothing of the evaluation (variants.py eval seeds, SK2Decompile candidates) is looked at.
freeze: write tasks.jsonl (curated tasks, dev/test split by program so no program spans both), and tasks.sha256.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import hashlib
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, HERE)

from slice import SliceError, parse_program, slice_function  # noqa: E402

BB_REPO = "https://github.com/toddmaustin/bringup-bench"
SK2_REPO = "https://github.com/albertan017/LLM4Decompile"
CURATE_S = 60
EXTRA_PER_PROGRAM, EXTRA_MAX = 12, 600
EXCLUDED = {  # program dir -> reason (file header licence is not permissive or not stated)
    "avl-tree": "GPL-2.0-or-later (file header)",
    "frac-calc": "GPL-2.0 (file header)",
    "mersenne": "LGPL (file header)",
    "primal-test": "GPL-3.0 (file header)",
    "anagram": "copyright notice without a licence (file header)",
    "murmur-hash": "copyright notice without a licence (file header)",
    "tiny-NN": "copyright notice without a licence (file header)",
}
FILE_LICENCE = {"banner": "BSD-3-Clause (file header)", "bloom-filter": "MIT (file header)",
                "fuzzy-match": "MIT (file header)"}
TYPES = ("rewrite-for-performance", "rewrite-for-readability", "decompile-to-source")

PROMPT_HEAD = {
    "rewrite-for-performance":
        "Rewrite the C function `{func}` below so that it runs faster, without changing its behaviour.",
    "rewrite-for-readability":
        "Rewrite the C function `{func}` below so that it is easier to read and maintain, without changing its "
        "behaviour.",
    "decompile-to-source":
        "Below is decompiler output (Hex-Rays style pseudo-code of an x86-64 binary built with -O0) for the C "
        "function `{func}`. Write the C source code of `{func}`.",
}
PROMPT_RULES = (
    "Behaviour must be identical to the original for every input on which the original has defined behaviour: the "
    "same return value, the same final contents of memory reachable from pointer parameters, the same final values "
    "of globals. The declarations under 'Context' are already in scope before your code: use them, do not repeat or "
    "change them. You may add new static helper functions. Do not use #include (except standard headers), inline "
    "assembly, I/O, or any function not declared in the context.\n"
    "Answer with one ```c code block containing the definition of `{func}` (and any new helpers).")


def git_head(d):
    return subprocess.run(["git", "-C", d, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()


def make_prompt(t):
    head = PROMPT_HEAD[t["task_type"]].format(func=t["func"])
    body = "Context:\n```c\n" + t["context"] + "```\n"
    if t["task_type"] == "decompile-to-source":
        body += "Decompiler output:\n```c\n" + t["pseudo"] + "```\n"
    else:
        body += "Original:\n```c\n" + t["reference"] + "```\n"
    return head + "\n\n" + body + "\n" + PROMPT_RULES.format(func=t["func"])


def cmd_pool(a):
    bb_commit, sk2_commit = git_head(a.bench_root), git_head(os.path.dirname(os.path.dirname(os.path.dirname(
        os.path.dirname(os.path.dirname(a.infer_dir.rstrip("/")))))))
    funcs = {}
    with open(os.path.join(a.infer_dir, "merged.O0.func_map.infer.jsonl")) as fh:
        for line in fh:
            r = json.loads(line)
            k = (r["source"]["path"], r["source"]["function_name"])
            funcs.setdefault(k, r["pseudo"].get("content-fix") or r["pseudo"]["content"])
    asts, pool, skipped = {}, [], {}
    stub = os.path.join(a.work, "stubs")
    for (path, func), pseudo in sorted(funcs.items()):
        prog = path.split("/")[0]
        if prog in EXCLUDED:
            skipped[f"{path}:{func}"] = "licence: " + EXCLUDED[prog]
            continue
        try:
            if path not in asts:
                try:
                    asts[path] = parse_program(os.path.join(a.bench_root, path), a.bench_root, stub)
                except Exception as e:  # noqa: BLE001
                    asts[path] = SliceError(str(e)[:100])
            if isinstance(asts[path], Exception):
                raise asts[path]
            context, ref = slice_function(asts[path], func)
        except SliceError as e:
            skipped[f"{path}:{func}"] = str(e)[:120]
            continue
        tid = f"bb/{prog}/{func}"
        ttype = TYPES[int(hashlib.sha256(tid.encode()).hexdigest(), 16) % 3]
        pool.append({"id": tid, "func": func, "task_type": ttype, "context": context, "reference": ref,
                     "pseudo": pseudo,
                     "source": {"repo": BB_REPO, "commit": bb_commit, "path": path,
                                "licence": FILE_LICENCE.get(prog, "Apache-2.0 (repository licence)"),
                                "pseudo_from": f"{SK2_REPO} @ {sk2_commit} (MIT), "
                                               "sk2decompile/evaluation/bringupbench/data/infer_results/"
                                               "merged.O0.func_map.infer.jsonl"}})
    if a.extra:
        # functions SK2Decompile did not evaluate (rewrite task types only: no decompiler input exists for them),
        # a deterministic sample: at most EXTRA_PER_PROGRAM per program, EXTRA_MAX in all, ordered by sha256(id)
        import glob
        from pycparser import c_ast
        have = {t["id"] for t in pool}
        # static inline functions of the shared headers (libmin.h, libtarg.h) are library code, not the program's:
        # they would appear once per program
        header_fns = set()
        for h in (os.path.join(a.bench_root, "common", "libmin.h"), os.path.join(a.bench_root, "target", "libtarg.h")):
            header_fns |= set(re.findall(r"static\s+(?:__)?inline\b[^;{(]*?\b(\w+)\s*\(", open(h, errors="replace").read()))
        extra = []
        for f in sorted(glob.glob(os.path.join(a.bench_root, "*", "*.c"))):
            prog = os.path.basename(os.path.dirname(f))
            if prog in ("common", "target") or prog in EXCLUDED:
                continue
            try:
                ast = parse_program(f, a.bench_root, stub)
            except Exception:  # noqa: BLE001
                continue
            for e in ast.ext:
                if not isinstance(e, c_ast.FuncDef) or e.decl.name == "main" or e.decl.name in header_fns:
                    continue
                tid = f"bb/{prog}/{e.decl.name}"
                if tid in have:
                    continue
                try:
                    context, ref = slice_function(ast, e.decl.name)
                except SliceError:
                    continue
                have.add(tid)
                extra.append({"id": tid, "func": e.decl.name, "context": context, "reference": ref, "pseudo": None,
                              "task_type": TYPES[int(hashlib.sha256(tid.encode()).hexdigest(), 16) % 2],
                              "source": {"repo": BB_REPO, "commit": bb_commit,
                                         "path": os.path.relpath(f, a.bench_root),
                                         "licence": FILE_LICENCE.get(prog, "Apache-2.0 (repository licence)")}})
        extra.sort(key=lambda t: hashlib.sha256(t["id"].encode()).hexdigest())
        per, picked = {}, []
        for t in extra:
            prog = t["id"].split("/")[1]
            if per.get(prog, 0) < EXTRA_PER_PROGRAM and len(picked) < EXTRA_MAX:
                per[prog] = per.get(prog, 0) + 1
                picked.append(t)
        pool += picked
    for t in pool:
        t["prompt"] = make_prompt(t)
    with open(a.out, "w") as fh:
        for t in pool:
            fh.write(json.dumps(t) + "\n")
    with open(a.out + ".skipped.json", "w") as fh:
        json.dump(skipped, fh, indent=1)
    print(json.dumps({"pool": len(pool), "skipped": len(skipped)}))


def _curate_one(t):
    from grader import grade
    from variants import mutants, rename
    row = {"id": t["id"]}
    try:
        ok_txt, _ = rename(t["context"], t["reference"], t["func"], "one")
        muts = mutants(t["context"], t["reference"], t["func"], seed="curate:" + t["id"], n=2)
    except Exception as e:  # noqa: BLE001
        row.update(keep=False, why=f"variant generation failed: {type(e).__name__}: {str(e)[:100]}")
        return row
    g = grade(t, ok_txt)
    row["correct"] = {k: g[k] for k in ("verdict", "seconds", "backend", "detail")}
    if g["verdict"] not in ("proven", "bounded") or g["seconds"] > CURATE_S:
        row.update(keep=False, why=f"correct variant: {g['verdict']} in {g['seconds']} s")
        return row
    row["mutants"] = []
    for txt, desc in muts:
        m = grade(t, txt)
        row["mutants"].append({"desc": desc, **{k: m[k] for k in ("verdict", "seconds", "backend", "counterexample")}})
        if m["verdict"] == "different" and m["seconds"] <= CURATE_S:
            row.update(keep=True, why="decided both")
            return row
    row.update(keep=False, why="no curation mutant decided different within the limit"
               + ("" if muts else " (no mutation site)"))
    return row


def cmd_curate(a):
    pool = [json.loads(ln) for ln in open(a.pool)]
    done = {}
    if os.path.exists(a.out):
        done = {json.loads(ln)["id"]: 1 for ln in open(a.out)}
    todo = [t for t in pool if t["id"] not in done]
    with cf.ProcessPoolExecutor(a.jobs) as ex, open(a.out, "a") as fh:
        for row in ex.map(_curate_one, todo):
            fh.write(json.dumps(row) + "\n")
            fh.flush()
            print(row["id"], row["keep"], row["why"], flush=True)


def cmd_freeze(a):
    pool = {t["id"]: t for t in (json.loads(ln) for ln in open(a.pool))}
    cur = [json.loads(ln) for ln in open(a.curation)]
    keep = sorted(r["id"] for r in cur if r["keep"] and r["id"] in pool)  # curation rows of dropped pool entries ignored
    tasks = []
    for tid in keep:
        t = dict(pool[tid])
        prog = t["source"]["path"].split("/")[0]
        t["split"] = "test" if int(hashlib.sha256(("split:" + prog).encode()).hexdigest(), 16) % 2 else "dev"
        tasks.append(t)
    path = os.path.join(HERE, "tasks.jsonl")
    with open(path, "w") as fh:
        for t in tasks:
            fh.write(json.dumps(t, sort_keys=True) + "\n")
    h = hashlib.sha256(open(path, "rb").read()).hexdigest()
    with open(os.path.join(HERE, "tasks.sha256"), "w") as fh:
        fh.write(f"{h}  tasks.jsonl\n")
    print(json.dumps({"tasks": len(tasks), "dev": sum(t["split"] == "dev" for t in tasks),
                      "test": sum(t["split"] == "test" for t in tasks), "sha256": h}))


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("pool")
    p.add_argument("--bench-root", required=True)
    p.add_argument("--infer-dir", required=True)
    p.add_argument("--work", default="/tmp/vc_work")
    p.add_argument("--out", default="pool.jsonl")
    p.add_argument("--extra", action="store_true", help="also functions SK2Decompile did not evaluate (rewrite types)")
    c = sub.add_parser("curate")
    c.add_argument("--pool", required=True)
    c.add_argument("--out", required=True)
    c.add_argument("--jobs", type=int, default=2)
    f = sub.add_parser("freeze")
    f.add_argument("--pool", required=True)
    f.add_argument("--curation", required=True)
    a = ap.parse_args(argv)
    {"pool": cmd_pool, "curate": cmd_curate, "freeze": cmd_freeze}[a.cmd](a)


if __name__ == "__main__":
    main()
